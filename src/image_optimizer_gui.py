# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10", "PySide6-Essentials>=6.8"]
# ///
"""Interface de image_optimizer : une seule fenêtre de la famille Video Clip (compilée en ../ImageOptimizer.exe)."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageOps
from PySide6.QtCore import QObject, QPointF, QRectF, QRunnable, QSize, Qt, QThreadPool, Signal
from PySide6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap,
                           QRegion, QTransform)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSlider, QStyle, QStyleOptionSlider,
                               QSpinBox,
                               QStackedWidget, QVBoxLayout, QWidget)

import image_optimizer as core

HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))  # dans l'exe : dossier extrait
# Dossier de l'app : celui de ImageOptimizer.exe, ou la racine du dépôt quand on lance le script.
APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
ORIGINALS = APP_DIR / "originals"
KEEP_DAYS = 7
SETTINGS = Path(os.environ.get("APPDATA") or Path.home()) / "ImageOptimizer" / "settings.json"
SIZE_NAMES = {k: v.split(" (")[0] for k, v in core.PRESET_LABELS.items()}  # « HD (1280px) » -> « HD »
# Couleurs de la maquette retenue : sombre « Ardoise » et clair, comme Video Clip.
THEMES = {
    "ardoise": {"bg": "#10141c", "pn": "#161b25", "dk": "#0b0e14", "ln": "#253041", "mu": "#8b97ab",
                "ac": "#3fb6ff", "on": "#0b0e14", "tx": "#e6edf7", "g": "#ffb547", "ok": "#4fd1a5",
                "at": "#3fb6ff"},
    "clair": {"bg": "#f5f5f7", "pn": "#ffffff", "dk": "#e6e6eb", "ln": "#dcdce2", "mu": "#62626a",
              "ac": "#2f6fed", "on": "#ffffff", "tx": "#1a1a1c", "g": "#b7393d", "ok": "#12744f",
              "at": "#285fcb"},  # g, ok, at : assombris pour 4,5:1 sur le fond gris (page : #e5484d, #16875c)
}
T = dict(THEMES["ardoise"])  # thème en cours, lu par les widgets dessinés à la main
DEFAULTS = {"theme": None, "preset": "hd", "width": 1000, "format": "webp", "out": "", "keep_orig": False,
            "last_dir": ""}


def load_settings() -> dict:
    """Réglages validés clé par clé : valeur de mauvais type ou inconnue = valeur par défaut."""
    try:
        data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    ok = {
        "theme": isinstance(data.get("theme"), str) and data["theme"] in THEMES,
        "preset": isinstance(data.get("preset"), str) and data["preset"] in (*core.PRESETS, "custom"),
        "width": type(data.get("width")) is int and data.get("width") > 0,
        "format": isinstance(data.get("format"), str) and data["format"] in ("webp", "keep"),
        "out": isinstance(data.get("out"), str) and (not data["out"] or Path(data["out"]).is_absolute()),
        "keep_orig": isinstance(data.get("keep_orig"), bool),
        "last_dir": isinstance(data.get("last_dir"), str) and (not data["last_dir"] or Path(data["last_dir"]).is_absolute()),
    }
    return {k: data[k] if ok[k] else v for k, v in DEFAULTS.items()}


def save_settings(data: dict) -> None:
    try:
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass  # un réglage non gardé ne bloque pas le traitement


def kb0(kb: float) -> str:
    return f"{round(kb):,} KB"


def n_(count: int, word: str, plural: str | None = None) -> str:
    """« 1 image », « 3 images » (anglais : le pluriel vaut aussi pour 0)."""
    return f"{count} {word if count == 1 else plural or word + 's'}"


def gain(before: float, after: float) -> str:
    if not before:
        return ""
    g = round((1 - after / before) * 100)
    return f"−{g}%" if g >= 0 else f"+{-g}%"


def nice_error(msg: str) -> str:
    """Message de Pillow lisible : « cannot identify image file '<chemin>' » -> « unreadable or damaged image »."""
    return "unreadable or damaged image" if msg.startswith("cannot identify image file") else msg


def key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


_icons: dict = {}


def icon(name: str, color: str, size: int = 16) -> QIcon:
    """Icône Tabler (icons/, MIT) teinte dans la couleur demandée, dessinée en 2x pour les écrans nets."""
    k = (name, color, size)
    if k not in _icons:
        svg = (HERE / "icons" / f"{name}.svg").read_bytes().replace(b"currentColor", color.encode())
        pm = QPixmap(size * 2, size * 2)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        QSvgRenderer(svg).render(p)
        p.end()
        pm.setDevicePixelRatio(2)
        _icons[k] = QIcon(pm)
    return _icons[k]


def qss(c: dict) -> str:
    return f"""
* {{ font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 13px; color: {c['tx']}; }}
#root {{ background: {c['bg']}; }}
#bar {{ background: {c['pn']}; border-bottom: 1px solid {c['ln']}; }}
#center {{ background: {c['dk']}; }}
#insp {{ background: {c['pn']}; border-left: 1px solid {c['ln']}; }}
#foot {{ background: {c['pn']}; border-top: 1px solid {c['ln']}; }}
QLabel {{ background: transparent; }}
QLabel[muted="true"] {{ color: {c['mu']}; font-size: 12px; }}
QLabel[warn="true"] {{ color: {c['tx']}; background: {c['dk']}; border-left: 3px solid {c['g']}; padding: 4px 6px;
                      font-size: 12px; }}
QLabel#qtitle {{ font-weight: 600; font-size: 12px; }}
QLabel#qempty {{ color: {c['mu']}; font-size: 12px; border: 1px dashed {c['ln']}; border-radius: 6px; }}
QLineEdit {{ background: {c['dk']}; border: 1px solid {c['ln']}; border-radius: 6px; padding: 6px 8px;
            selection-background-color: {c['ac']}; selection-color: {c['on']}; placeholder-text-color: {c['mu']}; }}
QLineEdit:focus {{ border-color: {c['ac']}; }}
QLineEdit:disabled {{ color: {c['mu']}; }}
QPushButton {{ background: transparent; border: 1px solid {c['ln']}; border-radius: 6px; padding: 6px 12px; }}
QPushButton:hover, QPushButton:focus {{ border-color: {c['ac']}; }}
QPushButton:disabled {{ color: {c['mu']}; }}
QPushButton[seg="true"] {{ color: {c['mu']}; border-radius: 4px; padding: 4px 6px; }}
QPushButton[seg="true"]:checked {{ background: {c['ac']}; color: {c['on']}; font-weight: 700; border-color: {c['ac']}; }}
QPushButton[pill="true"] {{ color: {c['mu']}; border-radius: 4px; padding: 3px 2px; font-size: 12px; }}
QPushButton[pill="true"]:checked {{ background: {c['ac']}; color: {c['on']}; font-weight: 700; border-color: {c['ac']}; }}
QPushButton[custom="true"] {{ border-style: dashed; }}
QPushButton[custom="true"]:checked {{ border-style: solid; }}
QFrame#card {{ background: transparent; border: 1px solid {c['ln']}; border-radius: 6px; }}
QFrame#card[current="true"] {{ background: {c['dk']}; border-color: {c['ac']}; }}
QFrame#card:focus {{ border: 2px solid {c['tx']}; }}
QPushButton[pill="true"]:checked:focus, QPushButton[seg="true"]:checked:focus {{ border: 2px solid {c['tx']}; }}
QLabel#thumb {{ background: {c['ln']}; border-radius: 4px; }}
QPushButton[flat="true"] {{ border: none; padding: 3px 6px; border-radius: 4px; color: {c['mu']}; font-size: 12px; }}
QPushButton[flat="true"]:hover, QPushButton[flat="true"]:focus {{ background: {c['dk']}; color: {c['tx']}; }}
QScrollArea, #queue_in, #bars {{ background: transparent; border: none; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {c['ln']}; border-radius: 4px; min-width: 40px; }}
QScrollBar::handle:horizontal:hover {{ background: {c['mu']}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {c['ln']}; border-radius: 4px; min-height: 40px; }}
QScrollBar::handle:vertical:hover {{ background: {c['mu']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
QPushButton#go {{ background: {c['ac']}; color: {c['on']}; font-weight: 700; border: 2px solid {c['ac']}; padding: 7px; }}
QPushButton#go:focus {{ border-color: {c['tx']}; }}
QPushButton#go:disabled {{ background: {c['ln']}; color: {c['mu']}; border-color: {c['ln']}; }}
QSlider::groove:horizontal {{ background: {c['ln']}; height: 4px; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {c['ac']}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {c['ac']}; width: 14px; margin: -5px 0; border-radius: 7px; }}
QSlider::handle:horizontal:disabled, QSlider::sub-page:horizontal:disabled {{ background: {c['mu']}; }}
QSpinBox {{ background: {c['dk']}; border: 1px solid {c['ln']}; border-radius: 6px; padding: 4px 6px; }}
QSpinBox:focus {{ border-color: {c['ac']}; }}
QSpinBox:disabled {{ color: {c['mu']}; }}
QProgressBar {{ background: {c['ln']}; border: none; border-radius: 2px; max-height: 4px; min-height: 4px; }}
QProgressBar::chunk {{ background: {c['ac']}; border-radius: 2px; }}
QToolTip {{ background: {c['pn']}; color: {c['tx']}; border: 1px solid {c['ln']}; padding: 4px 6px; }}
"""


# --- travail en fond --------------------------------------------------------------------------------------------
class _Sig(QObject):
    step = Signal(int, str, object)  # rang de l'image, « now » / « done » / « error », résultat ou message
    end = Signal()
    thumb = Signal(object, object)  # Item, (QImage, largeur, hauteur) ou message d'erreur
    preview = Signal(object, object)  # clé (Item.key, "src" ou "out"), QImage ou message d'erreur


class Batch(QRunnable):
    """Le lot, image par image, avec les noms calculés une fois pour tout le lot ; parle par signaux."""

    def __init__(self, files: list[Path], out: Path | None, originals: Path | None, max_w: int, mode: str,
                 edits: list[dict | None] | None = None) -> None:
        super().__init__()
        self.files, self.out, self.originals, self.max_w, self.mode = files, out, originals, max_w, mode
        self.edits = edits or [None] * len(files)  # rotation et cadre de chaque image, figés au lancement
        self.sig, self.stop = _Sig(), False

    def run(self) -> None:
        try:
            plans = core.plan_names(self.files, self.out, self.originals, self.mode)
            for i, p in enumerate(plans):
                if self.stop:  # fermeture : lu entre deux images
                    break
                self.sig.step.emit(i, "now", p.get("output"))
                if "error" in p:
                    self.sig.step.emit(i, "error", p["error"])
                    continue
                try:
                    self.sig.step.emit(i, "done", core.write_one(p["source"], p["output"], self.max_w, self.mode,
                                                                 p["original"], self.edits[i]))
                except Exception as e:  # une image illisible n'arrête pas le lot
                    self.sig.step.emit(i, "error", str(e) or type(e).__name__)
        finally:
            self.sig.end.emit()


def to_qimage(img: Image.Image) -> QImage:
    rgba = img.convert("RGBA")
    return QImage(rgba.tobytes(), rgba.width, rgba.height, QImage.Format_RGBA8888).copy()


class Thumb(QRunnable):
    """Vignette 96 px faite avec Pillow, jamais dans le fil de l'interface."""

    def __init__(self, item: Item, sig: _Sig) -> None:
        super().__init__()
        self.item, self.sig = item, sig

    def run(self) -> None:
        try:
            with Image.open(self.item.path) as img:
                w, h = core.oriented_size(img)
                img.draft("RGB", (192, 192))  # JPEG : décodé petit, bien plus vite
                img.thumbnail((96, 96))
                self.sig.thumb.emit(self.item, (to_qimage(ImageOps.exif_transpose(img)), w, h))
        except Exception as e:
            self.sig.thumb.emit(self.item, str(e) or type(e).__name__)


class Preview(QRunnable):
    """Une image du centre (l'original ou l'image obtenue), réduite à 1600 px par Pillow en fond
    (une capture de 3440 px ne gèle pas la fenêtre)."""

    def __init__(self, k: tuple, path: Path, sig: _Sig) -> None:
        super().__init__()
        self.k, self.path, self.sig = k, path, sig

    def run(self) -> None:
        try:
            with Image.open(self.path) as img:
                img.draft("RGB", (1600, 1600))
                img.thumbnail((1600, 1600))
                self.sig.preview.emit(self.k, to_qimage(ImageOps.exif_transpose(img)))
        except Exception as e:
            self.sig.preview.emit(self.k, nice_error(str(e) or type(e).__name__))


class Item:
    """Une image de la file."""

    def __init__(self, path: Path) -> None:
        self.path, self.key = path, key(path)
        self.kb = path.stat().st_size / 1024
        self.w = self.h = 0
        self.thumb: QImage | None = None
        self.state = "wait"  # wait, now, done, error
        self.result: dict = {}
        self.error = ""
        self.card: Card | None = None
        self.turns = 0  # quarts de tour horaires (boutons 90°)
        self.angle = 0  # rotation libre en degrés, horaire, −45…45
        self.crop: tuple | None = None  # cadre en fractions de l'image tournée (x0, y0, x1, y1)
        self.done_edit: dict | None = None  # retouche du dernier lot (celle de l'image obtenue)
        self.last_crop: tuple | None = None  # cadre retiré par Full, que Crop remet

    def rotation(self) -> float:
        return self.turns * 90 + self.angle

    def total(self) -> int:
        """Rotation totale affichée dans le champ des degrés, de −179 à 180."""
        r = round(self.rotation()) % 360
        return r - 360 if r > 180 else r

    def edit(self) -> dict | None:
        """Retouche passée au moteur (core.apply_edit), ou None."""
        rot = self.rotation() % 360
        return {"rotate": rot, "crop": self.crop} if rot or self.crop else None

    def edit_text(self) -> str:
        parts = [f"rotated {self.total()}°".replace("-", "−")] if self.total() else []  # comme le champ des degrés
        return " · ".join(parts + (["cropped"] if self.crop else []))


# --- widgets dessinés --------------------------------------------------------------------------------------------
class Switch(QCheckBox):
    """Interrupteur de la maquette : icône, libellé, pastille à droite (reste une case à cocher pour le clavier)."""

    def __init__(self, text: str, icon_name: str) -> None:
        super().__init__(text)
        self.icon_name = icon_name
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self) -> QSize:
        return QSize(160, 26)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        col = T["tx"] if self.isEnabled() else T["mu"]
        icon(self.icon_name, col).paint(p, 0, (self.height() - 16) // 2, 16, 16)
        p.setPen(QColor(col))
        p.drawText(QRectF(24, 0, self.width() - 60, self.height()), Qt.AlignVCenter, self.text())
        on = self.isChecked()
        x, y = self.width() - 32, (self.height() - 16) / 2
        if self.hasFocus():
            p.setPen(QPen(QColor(T["ac"]), 1.5))
            p.drawRoundedRect(QRectF(x - 2.5, y - 2.5, 35, 21), 10, 10)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T["ac"] if on else T["ln"]))
        p.drawRoundedRect(QRectF(x, y, 30, 16), 8, 8)
        p.setBrush(QColor(T["on"] if on else T["mu"]))
        p.drawEllipse(QRectF(x + (16 if on else 2), y + 2, 12, 12))


class DropZone(QWidget):
    """Zone de dépôt (propositions n°6 et 13) : cadre pointillé, icône, deux lignes ; un clic ouvre le choix de
    fichiers, comme Files."""
    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(320, 220)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("Drop images or a folder, or click to choose files")

    def mousePressEvent(self, e) -> None:
        self.pressed = e.button() == Qt.LeftButton

    def mouseReleaseEvent(self, e) -> None:
        if getattr(self, "pressed", False) and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()  # un relâchement sans appui ici (dialogue qui se ferme) ne compte pas
        self.pressed = False

    def focusInEvent(self, e) -> None:
        self.update()
        super().focusInEvent(e)

    def focusOutEvent(self, e) -> None:
        self.update()
        super().focusOutEvent(e)

    def keyPressEvent(self, e) -> None:
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = min(self.width() - 40, 620), min(self.height() - 40, 360)
        r = QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)
        tint = QColor(T["ac"])
        tint.setAlphaF(0.06)
        pen = QPen(QColor(T["tx"] if self.hasFocus() else T["ac"]), 2, Qt.DashLine)  # focus clavier visible
        p.setPen(pen)
        p.setBrush(tint)
        p.drawRoundedRect(r, 12, 12)
        cy = r.center().y()
        icon("photo-down", T["ac"], 40).paint(p, int(r.center().x() - 20), int(cy - 58), 40, 40)
        f = QFont(self.font())
        f.setPixelSize(15)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(T["tx"]))
        p.drawText(QRectF(r.left(), cy - 10, r.width(), 24), Qt.AlignCenter, "Drop images or a folder")
        f.setPixelSize(12)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor(T["mu"]))
        p.drawText(QRectF(r.left(), cy + 16, r.width(), 20), Qt.AlignCenter,
                   "JPG, PNG, WebP, GIF, BMP, TIFF · click to choose files, or paste paths in the bar")


def fit(img: QImage, w: float, h: float) -> QRectF:
    """Rectangle de l'image ajustée à la place (w × h), centrée, sans agrandir au-delà de 2x."""
    s = min(w / img.width(), h / img.height(), 2.0)
    return QRectF((w - img.width() * s) / 2, (h - img.height() * s) / 2, img.width() * s, img.height() * s)


def tag(p: QPainter, text: str, x: float, y: float, right: bool = False) -> None:
    """Étiquette posée sur l'image (n°7) : texte blanc gras sur noir à 60 %."""
    f = QFont(p.font())
    f.setPixelSize(12)
    f.setBold(True)
    p.setFont(f)
    w = QFontMetrics(f).horizontalAdvance(text) + 12
    r = QRectF(x - w if right else x, y, w, 20)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 153))
    p.drawRoundedRect(r, 4, 4)
    p.setPen(QColor("#ffffff"))
    p.drawText(r, Qt.AlignCenter, text)


class Curtain(QWidget):
    """Onglet Compare (n°7) : l'original à gauche du rideau, l'image obtenue à droite, rideau à faire glisser
    (souris, ou flèches gauche / droite au clavier)."""

    def __init__(self) -> None:
        super().__init__()
        self.before: QImage | None = None
        self.after: QImage | None = None
        self.labels = ("", "")
        self.text = ""
        self.split = 0.5
        self.setMinimumSize(200, 160)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.SizeHorCursor)
        self.setAccessibleName("Before and after comparison, use left and right arrows to move the divider")

    def show_pair(self, before, after, labels: tuple[str, str], text: str = "") -> None:
        self.before, self.after, self.labels, self.text = before, after, labels, text
        self.setFocusPolicy(Qt.StrongFocus if after else Qt.NoFocus)  # rien à faire glisser : pas d'arrêt au clavier
        self.update()

    def _rect(self) -> QRectF | None:
        return fit(self.before, self.width(), self.height()) if self.before and not self.before.isNull() else None

    def _move(self, x: float) -> None:
        r = self._rect()
        if r:
            self.split = min(1.0, max(0.0, (x - r.left()) / r.width()))
            self.update()

    def mousePressEvent(self, e) -> None:
        self._move(e.position().x())

    def mouseMoveEvent(self, e) -> None:
        self._move(e.position().x())

    def keyPressEvent(self, e) -> None:
        step = {Qt.Key_Left: -0.05, Qt.Key_Right: 0.05}.get(e.key())
        if step is None:
            return super().keyPressEvent(e)
        self.split = min(1.0, max(0.0, self.split + step))
        self.update()

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        r = self._rect()
        if not r:
            p.setPen(QColor(T["mu"]))
            p.drawText(self.rect(), Qt.AlignCenter | Qt.TextWordWrap, self.text)
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setRenderHint(QPainter.Antialiasing)
        has_after = bool(self.after and not self.after.isNull())
        x = r.left() + r.width() * (self.split if has_after else 1.0)
        p.save()
        p.setClipRect(QRectF(r.left(), r.top(), x - r.left(), r.height()))
        p.drawImage(r, self.before)
        p.restore()
        if has_after:
            p.save()
            p.setClipRect(QRectF(x, r.top(), r.right() - x, r.height()))
            p.drawImage(r, self.after)  # même cadre : l'image obtenue, plus petite, est mise à l'échelle de l'original
            p.restore()
            p.setPen(QPen(QColor(T["g"]), 2))
            p.drawLine(QPointF(x, r.top() - 6), QPointF(x, r.bottom() + 6))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T["g"]))
            p.drawEllipse(QPointF(x, r.center().y()), 13, 13)
            icon("arrows-horizontal", T["on"]).paint(p, int(x - 8), int(r.center().y() - 8), 16, 16)
            if self.hasFocus():
                p.setPen(QPen(QColor(T["tx"]), 2))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(x, r.center().y()), 16, 16)
        tag(p, self.labels[0], r.left() + 8, r.top() + 8)
        if has_after:
            tag(p, self.labels[1], r.right() - 8, r.top() + 8, right=True)


class Bars(QWidget):
    """Onglet Weight (n°12) : une barre par image du lot, poids d'origine en trait, poids obtenu en accent,
    hachuré pour l'image en cours ; gain à droite."""

    ROW = 24

    def __init__(self) -> None:
        super().__init__()
        self.items: list[Item] = []

    def show_items(self, items: list[Item]) -> None:
        self.items = items
        self.setFixedHeight(max(1, len(items)) * self.ROW)
        self.update()

    def paintEvent(self, e) -> None:
        if not self.items:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        first, last = e.rect().top() // self.ROW, min(len(self.items), e.rect().bottom() // self.ROW + 1)
        f = QFont(self.font())
        f.setPixelSize(12)
        fm = QFontMetrics(f)
        top = max(max(it.kb, it.result.get("size_kb", 0)) for it in self.items) or 1
        name_w, val_w = 160, 70
        bar_w = max(40, self.width() - name_w - val_w - 16)
        for i in range(first, last):  # seulement les lignes à redessiner (un lot de 500 images défile)
            it = self.items[i]
            y = i * self.ROW
            mid = y + self.ROW / 2
            p.setFont(f)
            p.setPen(QColor(T["tx"]))
            p.drawText(QRectF(0, y, name_w, self.ROW), Qt.AlignVCenter,
                       fm.elidedText(Path(it.result["output"]).name if it.result.get("output") else it.path.name,
                                     Qt.ElideMiddle, name_w - 4))  # même nom que la carte
            x0 = name_w + 8
            p.setPen(QPen(QColor(T["mu"]), 1))
            p.setBrush(QColor(T["ln"]))
            p.drawRoundedRect(QRectF(x0, mid - 7, bar_w * it.kb / top, 14), 3, 3)
            p.setPen(Qt.NoPen)
            if it.state == "done":
                p.setBrush(QColor(T["ac"]))
                p.drawRoundedRect(QRectF(x0, mid - 7, max(2.0, bar_w * it.result["size_kb"] / top), 14), 3, 3)
            elif it.state == "now":
                p.setBrush(QBrush(QColor(T["ac"]), Qt.BDiagPattern))
                p.drawRoundedRect(QRectF(x0, mid - 7, bar_w * it.kb / top * 0.6, 14), 3, 3)
            if it.state == "done":
                grew = it.result["size_kb"] > it.kb
                text, color, bold = gain(it.kb, it.result["size_kb"]), T["g"] if grew else T["ok"], True
            elif it.state == "error":
                text, color, bold = "error", T["g"], True
            else:
                text, color, bold = kb0(it.kb), T["mu"], False
            f2 = QFont(f)
            f2.setBold(bold)
            p.setFont(f2)
            p.setPen(QColor(color))
            p.drawText(QRectF(self.width() - val_w, y, val_w, self.ROW), Qt.AlignVCenter | Qt.AlignRight, text)


# --- cadre : géométrie reprise de Video Clip (video_clip.py : grab, adjust, keep_ratio, drag_rect), sans aimant ---
CURSORS = {"": Qt.CrossCursor, "move": Qt.SizeAllCursor, "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor,
           "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor, "lt": Qt.SizeFDiagCursor, "rb": Qt.SizeFDiagCursor,
           "rt": Qt.SizeBDiagCursor, "lb": Qt.SizeBDiagCursor}


def grab(rect: tuple | None, x: float, y: float, tol: float = 8) -> str:
    """Ce qu'un clic en (x, y) attrape : bords proches ("l", "rt"…), "move" à l'intérieur, "" sinon (nouveau cadre)."""
    if not rect:
        return ""
    x0, y0, x1, y1 = rect
    tx, ty = min(tol, (x1 - x0) / 3), min(tol, (y1 - y0) / 3)  # petit cadre : garder une zone pour le déplacer
    if not (x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol):
        return ""
    edges = ("l" if abs(x - x0) <= tx else "r" if abs(x - x1) <= tx else "") + \
            ("t" if abs(y - y0) <= ty else "b" if abs(y - y1) <= ty else "")
    return edges or "move"


def adjust(rect: tuple, mode: str, dx: float, dy: float, cw: float, ch: float, symmetric: bool = False) -> tuple:
    """Applique un glissé (dx, dy) au cadre de départ selon ce qui a été attrapé ; reste dans l'image cw × ch.
    symmetric : tirer un bord déplace le bord opposé d'autant, en sens inverse (le centre ne bouge pas)."""
    x0, y0, x1, y1 = rect
    if symmetric and mode != "move":
        gx = dx if "r" in mode else -dx if "l" in mode else 0
        gy = dy if "b" in mode else -dy if "t" in mode else 0
        gx = max(min(gx, x0, cw - x1), -(x1 - x0) / 2)
        gy = max(min(gy, y0, ch - y1), -(y1 - y0) / 2)
        return x0 - gx, y0 - gy, x1 + gx, y1 + gy
    if mode == "move":
        dx = min(max(dx, -x0), cw - x1)
        dy = min(max(dy, -y0), ch - y1)
        return x0 + dx, y0 + dy, x1 + dx, y1 + dy
    x0 += dx if "l" in mode else 0
    x1 += dx if "r" in mode else 0
    y0 += dy if "t" in mode else 0
    y1 += dy if "b" in mode else 0
    x0, x1 = sorted((min(max(x0, 0), cw), min(max(x1, 0), cw)))
    y0, y1 = sorted((min(max(y0, 0), ch), min(max(y1, 0), ch)))
    return x0, y0, x1, y1


def keep_ratio(start: tuple, rect: tuple, mode: str, w: float, h: float, centered: bool = False) -> tuple:
    """Maj : rect ramené au rapport de start (carré si start est vide), ancré au bord ou au coin opposé à celui qu'on
    tire, au centre de start avec centered (Alt) ; la plus grande des deux tailles mène, réduite pour rester dans
    l'image."""
    if mode == "move":
        return rect
    sw, sh = start[2] - start[0], start[3] - start[1]
    r = sw / sh if sw > 0 and sh > 0 else 1.0

    def axis(s0: float, s1: float, f0: float, f1: float, lo: str, hi: str, lim: float) -> tuple:
        if centered or not (lo in mode or hi in mode):
            c = (s0 + s1) / 2
            return c, 0, 2 * min(c, lim - c) if centered else lim
        a = s0 if hi in mode else s1
        d = 1 if (f0 + f1) / 2 >= a else -1
        return a, d, lim - a if d > 0 else a

    ax, sx, rx = axis(start[0], start[2], rect[0], rect[2], "l", "r", w)
    ay, sy, ry = axis(start[1], start[3], rect[1], rect[3], "t", "b", h)
    cw = max(rect[2] - rect[0] if "l" in mode or "r" in mode else 0, (rect[3] - rect[1]) * r if "t" in mode or "b" in mode else 0)
    cw = min(cw, rx, ry * r)

    def place(a: float, d: int, size: float) -> tuple:
        return (a - size / 2, a + size / 2) if d == 0 else (a, a + size) if d > 0 else (a - size, a)

    def inside(a: float, b: float, lim: float) -> tuple:
        d = max(0.0, -a) - max(0.0, b - lim)
        return a + d, b + d
    (x0, x1), (y0, y1) = inside(*place(ax, sx, cw), w), inside(*place(ay, sy, cw / r), h)
    return x0, y0, x1, y1


def drag_rect(start: tuple, mode: str, dx: float, dy: float, w: float, h: float, symmetric: bool = False,
              ratio: bool = False) -> tuple:
    """Un glissé complet depuis le cadre start ; symmetric (Alt) : depuis le centre ; ratio (Maj) : rapport gardé."""
    if ratio and mode != "move":
        return keep_ratio(start, drag_rect(start, mode, dx, dy, w, h, symmetric), mode, w, h, symmetric)
    if symmetric and start[0] == start[2] and start[1] == start[3]:
        dx, dy = abs(dx), abs(dy)  # nouveau cadre depuis le centre : il grandit, de quelque côté qu'on tire
    if symmetric and mode != "move":
        x0, y0, x1, y1 = adjust(start, mode, dx, dy, w, h, True)
        cx, cy = (start[0] + start[2]) / 2, (start[1] + start[3]) / 2
        if "l" in mode or "r" in mode:
            k = min(abs((x1 if "r" in mode else x0) - cx), cx, w - cx)
            x0, x1 = cx - k, cx + k
        if "t" in mode or "b" in mode:
            k = min(abs((y1 if "b" in mode else y0) - cy), cy, h - cy)
            y0, y1 = cy - k, cy + k
        return x0, y0, x1, y1
    x0, y0, x1, y1 = adjust(start, mode, dx, dy, w, h)
    return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


def crop_box(it: Item) -> tuple | None:
    """Cadre que pose Crop, en fractions de l'image tournée : 10 % des bords, ou après une rotation libre le plus
    grand rectangle sans coin vide (rentré de 1 %) ; None s'il ferait moins de 8 px (le moteur le refuserait)."""
    w, h = (it.h, it.w) if it.turns % 2 else (it.w, it.h)
    if not (w and h):
        return None
    a = math.radians(abs(it.angle))
    sa, ca = math.sin(a), math.cos(a)
    bw, bh = w * ca + h * sa, w * sa + h * ca  # boîte englobante de l'image tournée
    if not it.angle:
        return (0.1, 0.1, 0.9, 0.9) if min(w, h) * 0.8 >= 8 else None
    else:  # rectangle inscrit (cas du côté court limitant, sinon formule générale)
        long, short = max(w, h), min(w, h)
        if short <= 2 * sa * ca * long:
            x = short / 2
            iw, ih = (x / sa, x / ca) if w >= h else (x / ca, x / sa)
        else:
            c2 = ca * ca - sa * sa
            iw, ih = (w * ca - h * sa) / c2, (h * ca - w * sa) / c2
        fw, fh = 0.99 * iw / bw, 0.99 * ih / bh
    if min(fw * bw, fh * bh) < 8:
        return None
    return (1 - fw) / 2, (1 - fh) / 2, (1 + fw) / 2, (1 + fh) / 2


def edited(img: QImage, edit: dict) -> QImage:
    """L'aperçu avec une retouche (pour Compare : celle du lot, en face de l'image obtenue)."""
    out = img.transformed(QTransform().rotate(edit["rotate"]), Qt.SmoothTransformation) if edit["rotate"] else img
    if edit.get("crop"):
        x0, y0, x1, y1 = edit["crop"]
        w, h = out.width(), out.height()
        out = out.copy(round(x0 * w), round(y0 * h), max(1, round((x1 - x0) * w)), max(1, round((y1 - y0) * h)))
    return out


class Elided(QLabel):
    """Texte d'une ligne qui finit par « … » quand la place manque (au lieu d'être coupé au milieu d'un mot)."""

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setPen(self.palette().windowText().color())
        p.drawText(self.rect(), Qt.AlignVCenter | Qt.AlignLeft,
                   QFontMetrics(self.font()).elidedText(self.text(), Qt.ElideRight, self.width()))


class Slider(QSlider):
    """Curseur où un clic n'importe où dans son cadre met la poignée sous la souris (puis on glisse), au lieu de
    seulement prendre le focus ou d'avancer d'un pas."""

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            half = 8  # demi-poignée (14 px) + trait de focus
            self.setValue(QStyle.sliderValueFromPosition(self.minimum(), self.maximum(),
                                                          round(e.position().x()) - half, self.width() - 2 * half))
        super().mousePressEvent(e)  # la poignée est maintenant sous la souris : le glissé continue

    def paintEvent(self, e) -> None:
        super().paintEvent(e)
        if self.hasFocus() and self.isEnabled():  # focus clavier : un anneau sur la poignée, pas de cadre autour
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            r = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(T["tx"]), 2))
            p.drawEllipse(QRectF(r).adjusted(1, 1, -1, -1))
            p.end()


class Editor(QWidget):
    """Onglet Preview : l'image tournée en direct (rotation de l'Item) et son cadre à tirer, comme dans Video Clip :
    Maj garde le rapport, Alt tire depuis le centre, le cadre reste dans l'image tournée."""
    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.img: QImage | None = None
        self.text = ""
        self.item: Item | None = None
        self.editable = False
        self.drag = None
        self.rect_v: tuple | None = None  # cadre en pixels de l'aperçu tourné, pendant un glissé
        self.setMouseTracking(True)
        self.setMinimumSize(200, 160)
        # shortcut: cadre à la souris seulement (rotation, Full, Reset au clavier) ; mode clavier si demandé
        self.setFocusPolicy(Qt.ClickFocus)  # Maj / Alt pendant le glissé

    def show_image(self, img: QImage | None, text: str = "", item: Item | None = None, editable: bool = False) -> None:
        if item is not self.item or not editable:  # un glissé commencé sur une autre image ne s'y écrit pas
            self.drag = self.rect_v = None
        self.img, self.text, self.item, self.editable = img, text, item, editable
        self.setAccessibleName("Image preview" + (", drag the frame to crop" if editable and item and item.crop else ""))
        self.update()

    def _size(self) -> tuple[float, float]:
        """Taille de l'aperçu une fois tourné (boîte englobante)."""
        r = QTransform().rotate(self.item.rotation() if self.item else 0).mapRect(QRectF(self.img.rect()))
        return r.width(), r.height()

    def _geo(self) -> tuple[float, float, float, float, float]:
        vw, vh = self._size()
        sc = min(self.width() / vw, self.height() / vh, 2.0)
        return sc, (self.width() - vw * sc) / 2, (self.height() - vh * sc) / 2, vw, vh

    def _crop_v(self) -> tuple | None:
        """Cadre en pixels de l'aperçu tourné (pendant un glissé, ou celui de l'Item)."""
        if self.rect_v:
            return self.rect_v
        if self.item and self.item.crop:
            vw, vh = self._size()
            x0, y0, x1, y1 = self.item.crop
            return x0 * vw, y0 * vh, x1 * vw, y1 * vh
        return None

    def _wrect(self, rv: tuple) -> tuple:
        sc, ox, oy = self._geo()[:3]
        return ox + rv[0] * sc, oy + rv[1] * sc, ox + rv[2] * sc, oy + rv[3] * sc

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        if not self.img or self.img.isNull():
            p.setPen(QColor(T["mu"]))
            p.drawText(self.rect(), Qt.AlignCenter | Qt.TextWordWrap, self.text)
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setRenderHint(QPainter.Antialiasing)
        sc, ox, oy, vw, vh = self._geo()
        p.save()
        p.translate(ox + vw * sc / 2, oy + vh * sc / 2)
        p.rotate(self.item.rotation() if self.item else 0)  # Qt : positif = sens horaire à l'écran, comme le moteur
        p.scale(sc, sc)
        p.drawImage(QRectF(-self.img.width() / 2, -self.img.height() / 2, self.img.width(), self.img.height()), self.img)
        p.restore()
        rv = self._crop_v()
        if not rv:
            return
        x0, y0, x1, y1 = self._wrect(rv)
        box = QRectF(ox, oy, vw * sc, vh * sc)
        sel = QRectF(x0, y0, x1 - x0, y1 - y0)
        p.setClipRegion(QRegion(box.toAlignedRect()) - QRegion(sel.toAlignedRect()))
        p.fillRect(box, QColor(0, 0, 0, 140))  # hors du cadre : assombri
        p.setClipping(False)
        p.setPen(QPen(QColor(T["ac"]), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(sel)
        if self.editable:
            p.setPen(QPen(QColor(T["ac"]), 1.5))
            p.setBrush(QColor(T["pn"]))
            for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                p.drawRect(QRectF(cx - 4, cy - 4, 8, 8))

    def mousePressEvent(self, e) -> None:
        if not (self.editable and self.img and self.item) or e.button() != Qt.LeftButton:
            return
        sc, ox, oy, vw, vh = self._geo()
        x, y = e.position().x(), e.position().y()
        rv = self._crop_v()
        if not rv:
            return  # recadrage pas activé (bouton Crop)
        mode = grab(self._wrect(rv), x, y)
        if mode:
            start = rv
        else:  # un nouveau cadre part du point cliqué (dans l'image)
            vx, vy = min(max((x - ox) / sc, 0), vw), min(max((y - oy) / sc, 0), vh)
            start, mode = (vx, vy, vx, vy), "rb"
            x, y = ox + vx * sc, oy + vy * sc
        self.drag = (mode, start, x, y)

    def mouseMoveEvent(self, e) -> None:
        x, y = e.position().x(), e.position().y()
        if self.drag and e.buttons() & Qt.LeftButton:
            self._drag_to(x, y, e.modifiers())
        elif self.editable and self.img and self.item and self._crop_v():
            self.setCursor(CURSORS[grab(self._wrect(self._crop_v()), x, y)])
        else:
            self.unsetCursor()

    def _drag_to(self, x: float, y: float, keys) -> None:
        if not self.drag:
            return
        mode, start, sx, sy = self.drag
        sc, _, _, vw, vh = self._geo()
        self.rect_v = drag_rect(start, mode, (x - sx) / sc, (y - sy) / sc, vw, vh,
                                bool(keys & Qt.AltModifier), bool(keys & Qt.ShiftModifier))
        self.update()

    def _keys(self, e) -> None:
        """Maj ou Alt appuyé ou lâché pendant un glissé : le cadre suit tout de suite, sans bouger la souris."""
        if self.drag and e.key() in (Qt.Key_Shift, Qt.Key_Alt):
            pos = self.mapFromGlobal(QCursor.pos())
            self._drag_to(pos.x(), pos.y(), e.modifiers())
            e.accept()  # Alt lâché n'ouvre rien
        else:
            e.ignore()

    def keyPressEvent(self, e) -> None:
        self._keys(e)

    def keyReleaseEvent(self, e) -> None:
        self._keys(e)

    def mouseReleaseEvent(self, _) -> None:
        if not self.drag:
            return
        self.drag = None
        rv, self.rect_v = self.rect_v, None
        if rv is None:
            return  # simple clic : le cadre ne change pas
        sc, _, _, vw, vh = self._geo()
        x0, y0, x1, y1 = rv
        k = self.item.w / self.img.width() if self.item.w else 1  # pixels de l'aperçu -> pixels de l'image
        tiny = min(x1 - x0, y1 - y0) * sc < 6 or min(x1 - x0, y1 - y0) * k < 8  # un clic, ou moins que le moteur accepte
        if not tiny:
            self.item.crop = (x0 / vw, y0 / vh, x1 / vw, y1 / vh)  # tiré sur toute l'image : reste un cadre (Full le retire)
        self.update()
        self.changed.emit()


STATES = {"wait": ("clock", "mu", "waiting"), "now": ("loader-2", "at", "working"),
          "done": ("circle-check", "ok", ""), "error": ("alert-triangle", "g", "error")}


class Card(QFrame):
    """Une image de la file : vignette, nom, poids avant → après, état, progression ; clic : au centre."""

    def __init__(self, app: App, item: Item) -> None:
        super().__init__(objectName="card")
        self.app, self.item = app, item
        self.setFixedSize(206, 62)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(8)
        self.thumb = QLabel(objectName="thumb")
        self.thumb.setFixedSize(44, 44)
        col = QVBoxLayout()
        col.setSpacing(0)
        self.name = QLabel()
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.sizes = QLabel()
        self.sizes.setProperty("muted", True)
        line = QHBoxLayout()
        line.setSpacing(4)
        self.sicon = QLabel()
        self.state = QLabel()
        self.state.setProperty("muted", True)
        line.addWidget(self.sicon)
        line.addWidget(self.state, 1)
        self.bar = QProgressBar(textVisible=False)
        self.bar.setRange(0, 0)
        col.addWidget(self.name)
        col.addWidget(self.sizes)
        col.addLayout(line)
        col.addWidget(self.bar)
        lay.addWidget(self.thumb)
        lay.addLayout(col, 1)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self.app.select(self.item)

    def keyPressEvent(self, e) -> None:
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.app.select(self.item)
        else:
            super().keyPressEvent(e)

    def refresh(self) -> None:
        it, r = self.item, self.item.result
        out = Path(r["output"]).name if r.get("output") else it.path.name
        self.name.ensurePolished()  # sinon police d'avant le QSS (12 px) au premier affichage
        self.name.setText(QFontMetrics(self.name.font()).elidedText(out, Qt.ElideMiddle, 130))  # l'extension reste lisible
        self.name.setToolTip(f"{it.path}\n→ {r['output']}" if r.get("output") else str(it.path))
        self.setAccessibleName(out)
        if it.state == "done":
            self.sizes.setText(f"{kb0(it.kb)} → {kb0(r['size_kb'])}")
        else:
            self.sizes.setText(kb0(it.kb) + (f" · {it.w}×{it.h}" if it.w else ""))
        ic, color, text = STATES[it.state]
        self.sicon.setPixmap(icon(ic, T[color], 12).pixmap(12, 12))
        self.state.setText(gain(it.kb, r["size_kb"]) if it.state == "done" else text)
        self.state.setStyleSheet(f"color: {T[color]}; font-weight: 700" if it.state in ("done", "now", "error") else "")
        self.setToolTip(it.error if it.state == "error" else "")
        self.setAccessibleDescription(f"error: {it.error}" if it.state == "error" else self.state.text())
        self.bar.setVisible(it.state == "now")
        if it.thumb and not self.thumb.pixmap().width():
            pm = QPixmap.fromImage(it.thumb).scaled(88, 88, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            pm = pm.copy((pm.width() - 88) // 2, (pm.height() - 88) // 2, 88, 88)
            pm.setDevicePixelRatio(2)
            self.thumb.setPixmap(pm)
        cur = it is self.app.current
        if self.property("current") != cur:
            self.setProperty("current", cur)
            self.style().unpolish(self)
            self.style().polish(self)


# --- fenêtre ---------------------------------------------------------------------------------------------------
class App(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("Image Optimizer")
        self.setWindowIcon(QIcon(str(HERE / "image_optimizer.svg")))
        self.resize(1040, 700)
        self.setMinimumSize(860, 560)
        self.setAcceptDrops(True)
        self.conf = load_settings()
        self.items: list[Item] = []
        self.current: Item | None = None  # l'image au centre
        self.batch: Batch | None = None
        self.batch_items: list[Item] = []
        self.batch_conf: dict = {}  # réglages du dernier lot, pour son bilan
        self.pinned = False  # une carte cliquée pendant le lot : l'aperçu ne suit plus l'image en cours
        self.summary = False  # bilan du lot au centre (n°10)
        self.tab = "preview"  # onglet du centre : preview, compare, weight
        self.pics: dict = {}  # images du centre : (Item.key, "src" ou "out") -> QImage, message, ou None (en cours)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)  # le lot
        self.thumbs = QThreadPool(self)
        self.thumbs.setMaxThreadCount(2)
        self.sig = _Sig()
        self.sig.thumb.connect(self._thumb_done)
        self.sig.preview.connect(self._preview_done)
        self.previews = QThreadPool(self)
        self.previews.setMaxThreadCount(1)
        self.themed: list = []  # (bouton, icône) à reteindre quand le thème change

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        # barre d'entrée
        bar = self._panel("bar", QHBoxLayout(), (12, 10, 12, 10))
        self.paths = QLineEdit(placeholderText="Paste a path, or choose files or a folder")
        self.paths.setAccessibleName("Image or folder paths, separated by ;")
        self.paths_icon = self.paths.addAction(QIcon(), QLineEdit.LeadingPosition)
        self.paths.returnPressed.connect(self.add_typed)
        self.files_btn = self._button("Files", "photo-plus", self.pick_files)
        self.folder_btn = self._button("Folder", "folder-plus", self.pick_folder)
        self.theme_btn = self._button("", None, self.toggle_theme)
        self.theme_btn.setFixedWidth(36)
        self.theme_btn.setToolTip("Light / dark mode")
        self.theme_btn.setAccessibleName("Light or dark mode")
        for w in (self.paths, self.files_btn, self.folder_btn, self.theme_btn):
            bar.layout().addWidget(w)
        bar.layout().setStretch(0, 1)
        root.addWidget(bar)

        mid = QHBoxLayout()
        mid.setSpacing(0)
        center = self._panel("center", QVBoxLayout(), (14, 14, 14, 14))
        center.layout().setSpacing(10)
        tabs = QHBoxLayout()
        tabs.setSpacing(4)
        self.tabs = QButtonGroup(self)
        for text, k in (("Preview", "preview"), ("Compare", "compare"), ("Weight", "weight")):
            b = QPushButton(text, checkable=True, cursor=Qt.PointingHandCursor)
            b.setProperty("seg", True)
            b.setProperty("key", k)
            self.tabs.addButton(b)
            tabs.addWidget(b)
        self.tabs.buttonClicked.connect(self._tab_clicked)
        self.tabs_box = QWidget()
        self.tabs_box.setLayout(tabs)
        tabs.setContentsMargins(0, 0, 0, 0)
        center.layout().addWidget(self.tabs_box)
        center.layout().addWidget(self._edit_bar())
        self.stack = QStackedWidget()
        self.drop = DropZone()
        self.drop.clicked.connect(self.pick_files)
        self.picture = Editor()
        self.picture.changed.connect(self._edited)
        self.curtain = Curtain()
        self.stack.addWidget(self.drop)  # 0
        self.stack.addWidget(self.picture)  # 1 Preview
        self.stack.addWidget(self._summary_page())  # 2 bilan
        self.stack.addWidget(self.curtain)  # 3 Compare
        self.stack.addWidget(self._weight_page())  # 4 Weight
        center.layout().addWidget(self.stack, 1)
        center.layout().addLayout(self._caption_row())
        mid.addWidget(center, 1)
        mid.addWidget(self._inspector())
        root.addLayout(mid, 1)

        # file des images
        queue = self._panel("foot", QVBoxLayout(), (12, 8, 12, 10))
        head = QHBoxLayout()
        head.setSpacing(10)
        self.qtitle = QLabel("Queue · empty", objectName="qtitle")
        self.qsum = self._muted("")
        self.clear_btn = self._button("Clear", "trash", self.clear)
        self.clear_btn.setProperty("flat", True)
        self.clear_btn.setToolTip("Clear the queue (files are not touched)")
        head.addWidget(self.qtitle)
        head.addWidget(self.qsum)
        head.addStretch(1)
        head.addWidget(self.clear_btn)
        queue.layout().addLayout(head)
        self.qstack = QStackedWidget()
        self.qstack.setFixedHeight(76)  # cartes de 62 px et la barre de défilement
        self.qempty = QLabel("Added images show up here, with their weight before and after.",
                             objectName="qempty", alignment=Qt.AlignCenter)
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget(objectName="queue_in")
        self.cards = QHBoxLayout(inner)
        self.cards.setContentsMargins(0, 0, 0, 0)
        self.cards.setSpacing(8)
        self.cards.addStretch(1)
        self.scroll.setWidget(inner)
        self.qstack.addWidget(self.qempty)
        self.qstack.addWidget(self.scroll)
        queue.layout().addWidget(self.qstack)
        root.addWidget(queue)
        # pied : une ligne de messages
        foot = self._panel("foot", QHBoxLayout(), (12, 5, 12, 5))
        self.status = self._muted("")
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)  # un long message n'élargit pas la fenêtre
        foot.layout().addWidget(self.status)
        root.addWidget(foot)

        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        self.theme = self.conf["theme"] or ("ardoise" if dark else "clair")
        self.apply_theme()
        self._sync()
        purged = core.purge_old(ORIGINALS, KEEP_DAYS)
        if purged:
            self.say(f"{n_(len(purged), 'HD original')} older than {KEEP_DAYS} days deleted.")

    # --- construction --------------------------------------------------------------------------------------
    def _panel(self, name: str, lay, margins) -> QWidget:
        w = QWidget(objectName=name)
        w.setAttribute(Qt.WA_StyledBackground)
        lay.setContentsMargins(*margins)
        lay.setSpacing(8)
        w.setLayout(lay)
        return w

    def _button(self, text: str, icon_name: str | None, slot) -> QPushButton:
        b = QPushButton(text)
        b.setCursor(Qt.PointingHandCursor)
        if slot:
            b.clicked.connect(slot)
        if icon_name:
            self.themed.append((b, icon_name))
        return b

    def _muted(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setProperty("muted", True)
        return lab

    def _edit_bar(self) -> QWidget:
        """Retouche de l'image choisie (onglet Preview) : quarts de tour, rotation libre, cadre."""
        self.edit_box = QWidget()
        row = QHBoxLayout(self.edit_box)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.rot_left = self._button("", "rotate", lambda: self._turn(-1))
        self.rot_left.setToolTip("Rotate 90° left")
        self.rot_left.setAccessibleName("Rotate 90 degrees left")
        self.rot_right = self._button("", "rotate-clockwise", lambda: self._turn(1))
        self.rot_right.setToolTip("Rotate 90° right")
        self.rot_right.setAccessibleName("Rotate 90 degrees right")
        self.angle_slider = Slider(Qt.Horizontal, minimum=-179, maximum=180, cursor=Qt.PointingHandCursor)  # rotation totale, comme le champ
        self.angle_slider.setMinimumWidth(140)  # jusqu'à 374 px : un degré par pixel quand la place le permet
        self.angle_slider.setMaximumWidth(374)
        self.angle_slider.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.angle_slider.setPageStep(10)
        self.angle_slider.setAccessibleName("Rotation slider")
        self.angle_slider.setToolTip("Total rotation · arrows: 1° · Page Up / Down: 10°")
        self.angle_spin = QSpinBox(minimum=-179, maximum=180, suffix="°", wrapping=True)  # rotation totale
        self.angle_spin.setButtonSymbols(QSpinBox.NoButtons)  # flèches du clavier et molette
        self.angle_spin.setKeyboardTracking(False)  # valeur tapée prise à Entrée ou en sortant, pas à chaque chiffre
        self.angle_spin.setFixedWidth(64)
        self.angle_spin.setToolTip("Total rotation: the 90° buttons add to it, or type a value")
        self.angle_spin.setAccessibleName("Total rotation in degrees")
        self.angle_slider.valueChanged.connect(self._rotate)
        self.angle_spin.valueChanged.connect(self._rotate)
        self.crop_btn = self._button("Crop", "crop", self._crop)  # bascule : Crop pose un cadre, Full le retire
        self.crop_btn.setToolTip("Drag to crop · Shift: ratio · Alt: from center")
        self.reset_btn = self._button("", "arrow-back-up", lambda: self._rotate(0))
        self.reset_btn.setToolTip("Reset rotation to 0°")
        self.reset_btn.setAccessibleName("Reset rotation to 0 degrees")
        self.crop_hint = Elided("")  # seulement « Editing is off while a batch runs »
        self.crop_hint.setProperty("muted", True)
        self.crop_hint.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        angle = self._muted("Angle")
        for w in (self.rot_left, self.rot_right, angle, self.angle_slider, self.angle_spin, self.reset_btn):
            row.addWidget(w, 3 if w is self.angle_slider else 0)
        row.addSpacing(8)
        row.addWidget(self.crop_hint, 1)
        row.addWidget(self.crop_btn)
        return self.edit_box

    def _editable(self) -> bool:
        it = self.current
        return (bool(it) and it in self.items and not self.busy() and not self.summary and self.tab == "preview"
                and isinstance(self.pics.get((it.key, "src")), QImage))  # pas à l'aveugle (Loading…, illisible)

    def _sync_edit(self) -> None:
        """Barre de retouche d'accord avec l'image choisie."""
        self.edit_box.setVisible(bool(self.items) and not self.summary and self.tab == "preview")
        on, it = self._editable(), self.current
        for w in (self.rot_left, self.rot_right, self.angle_slider, self.angle_spin, self.crop_btn, self.reset_btn):
            w.setEnabled(on)
        for w, v in ((self.angle_slider, it.total() if it else 0), (self.angle_spin, it.total() if it else 0)):
            w.blockSignals(True)
            w.setValue(v)
            w.blockSignals(False)
        cropped = bool(it and it.crop)
        self.crop_btn.setText("Full" if cropped else "Crop")
        fm = self.crop_btn.fontMetrics()  # même place pour les deux textes : la barre ne bouge pas à la bascule
        pad = self.crop_btn.sizeHint().width() - fm.horizontalAdvance(self.crop_btn.text())
        self.crop_btn.setMinimumWidth(pad + max(fm.horizontalAdvance(t) for t in ("Crop", "Full")))
        self.crop_btn.setProperty("icon_name", "arrows-maximize" if cropped else "crop")
        self.crop_btn.setAccessibleName("Back to the full image" if cropped else "Crop the image")
        self.crop_btn.setEnabled(on and (cropped or bool(it.last_crop) or crop_box(it) is not None))  # trop petite : non
        self.reset_btn.setEnabled(on and bool(it and it.rotation() % 360))
        self.crop_hint.setText("Editing is off while a batch runs" if self.busy() else "")
        self.apply_icons()  # icônes grisées ou non, Crop / Full

    def _edited(self) -> None:
        """Rotation ou cadre changé : l'aperçu, la ligne de chiffres et la barre suivent ; un résultat déjà écrit
        ne vaut plus pour cette image tant qu'on n'a pas relancé."""
        it = self.current
        if it and it.state == "done":
            self.say(f"{it.path.name}: the edit applies when you optimize again (Redo).")
        self._center()

    def _turn(self, step: int) -> None:
        if self._editable():
            self._rotate(self.current.total() + 90 * step)

    def _rotate(self, total: int) -> None:
        """Rotation totale, une seule valeur pour le curseur, le champ, les boutons 90° et Reset (−179 à 180) ;
        rangée en quarts de tour exacts + reste (le moteur fait les quarts sans flou). Le cadre, qui ne correspond
        plus à l'image tournée, est retiré et oublié."""
        it = self.current
        if not self._editable():
            return
        q = round(total / 90)
        turns, angle = q % 4, total - q * 90
        if (turns, angle) != (it.turns, it.angle):
            it.turns, it.angle, it.crop, it.last_crop = turns, angle, None, None
            self._edited()
        else:
            self._sync_edit()  # même rotation : curseur et champ remis d'accord

    def _crop(self) -> None:
        """Crop : remet le dernier cadre de l'image, sinon pose le cadre par défaut ; Full : retire le cadre (gardé)."""
        if self._editable():
            it = self.current
            if it.crop:
                it.last_crop, it.crop = it.crop, None
            else:
                it.crop = it.last_crop or crop_box(it)
            self._edited()

    def _caption_row(self) -> QHBoxLayout:
        """Ligne de chiffres sous Preview et Compare : nom, pixels avant → après, poids, gain."""
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addStretch(1)
        self.cap_name = QLabel()
        self.cap_name.setStyleSheet("font-weight: 600")
        self.cap_px, self.cap_kb = self._muted(""), self._muted("")
        self.cap_gain = QLabel()
        self.caption = (self.cap_name, self.cap_px, self.cap_kb, self.cap_gain)
        for w in self.caption:
            row.addWidget(w, 0, Qt.AlignBaseline)  # tailles différentes : même ligne de base
        row.addStretch(1)
        return row

    def _weight_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.bars = Bars()
        self.bars.setObjectName("bars")
        self.bars_area = QScrollArea(widgetResizable=True)
        self.bars_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.bars_area.setFocusPolicy(Qt.NoFocus)  # défile à la molette ; le détail est dans la description accessible
        self.bars.setAccessibleName("Weight of each image, before and after")
        self.bars_area.setWidget(self.bars)
        self.legend = self._muted("")
        lay.addStretch(1)  # barres et légende centrées en hauteur (n°12) ; un long lot défile
        lay.addWidget(self.bars_area, 100)
        lay.addWidget(self.legend)
        lay.addStretch(1)
        return page

    def _summary_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setSpacing(4)
        lay.addStretch(1)
        self.sum_icon = QLabel(alignment=Qt.AlignCenter)
        self.sum_big = QLabel(alignment=Qt.AlignCenter)
        self.sum_big.setStyleSheet("font-size: 30px; font-weight: 700")
        self.sum_gain = QLabel(alignment=Qt.AlignCenter)
        self.sum_detail = self._muted("")
        self.sum_detail.setAlignment(Qt.AlignCenter)
        self.sum_detail.setWordWrap(True)
        self.sum_folder = self._muted("")
        self.sum_folder.setAlignment(Qt.AlignCenter)
        self.sum_errors = self._muted("")  # liste à gauche (pas de paragraphe centré), bloc centré
        for w in (self.sum_icon, self.sum_big, self.sum_gain, self.sum_detail, self.sum_folder):
            lay.addWidget(w)
        lay.addWidget(self.sum_errors, 0, Qt.AlignHCenter)
        lay.insertSpacing(4, 6)
        lay.addStretch(1)
        return page

    def _inspector(self) -> QWidget:
        insp = self._panel("insp", QVBoxLayout(), (12, 12, 12, 12))
        insp.setFixedWidth(228)
        lay = insp.layout()
        lay.setSpacing(6)
        lay.addWidget(self._muted("Max width"))
        grid = QGridLayout()
        grid.setSpacing(4)
        self.sizes = QButtonGroup(self)
        for i, (k, w) in enumerate(core.PRESETS.items()):
            b = QPushButton(f"{SIZE_NAMES[k]}  {w}", checkable=True, cursor=Qt.PointingHandCursor)
            b.setProperty("pill", True)
            b.setProperty("key", k)
            b.setToolTip(core.PRESET_LABELS[k])
            self.sizes.addButton(b)
            grid.addWidget(b, i // 2, i % 2)
        custom = QPushButton("Custom…", checkable=True, cursor=Qt.PointingHandCursor)
        custom.setProperty("pill", True)
        custom.setProperty("custom", True)
        custom.setProperty("key", "custom")
        self.sizes.addButton(custom)
        grid.addWidget(custom, 3, 0, 1, 2)
        lay.addLayout(grid)
        for b in self.sizes.buttons():
            b.setChecked(b.property("key") == self.conf["preset"])
        self.sizes.buttonClicked.connect(self._size_changed)
        self.width_edit = QLineEdit(str(self.conf["width"]), placeholderText="width in px")
        self.width_edit.setAccessibleName("Custom width in pixels")
        self.width_edit.textChanged.connect(self._width_changed)
        lay.addWidget(self.width_edit)

        lay.addSpacing(4)
        lay.addWidget(self._muted("Format"))
        seg = QHBoxLayout()
        seg.setSpacing(4)
        self.fmt = QButtonGroup(self)
        for text, k in (("WebP", "webp"), ("Keep", "keep")):
            b = QPushButton(text, checkable=True, cursor=Qt.PointingHandCursor)
            b.setProperty("seg", True)
            b.setProperty("key", k)
            b.setChecked(k == self.conf["format"])
            self.fmt.addButton(b)
            seg.addWidget(b)
        self.fmt.buttonClicked.connect(lambda b: self._set("format", b.property("key")))
        lay.addLayout(seg)

        lay.addSpacing(4)
        lay.addWidget(self._muted("Output"))
        out_row = QHBoxLayout()
        out_row.setSpacing(4)
        self.out_btn = self._button("", "folder", self.pick_out)
        self.out_btn.setStyleSheet("text-align: left")
        self.out_btn.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.out_clear = self._button("", "x", lambda: self._set("out", ""))
        self.out_clear.setProperty("flat", True)
        self.out_clear.setToolTip("Output next to each image, with _optimized in the name")
        self.out_clear.setAccessibleName("Output next to the images")
        out_row.addWidget(self.out_btn, 1)
        out_row.addWidget(self.out_clear)
        lay.addLayout(out_row)

        lay.addSpacing(4)
        self.keep = Switch("Original HD", "photo-star")
        self.keep.setChecked(self.conf["keep_orig"])
        self.keep.setToolTip("Also keep a high-quality WebP copy (max 1920 px), to redo it larger later")
        self.keep.toggled.connect(lambda on: self._set("keep_orig", on))
        lay.addWidget(self.keep)
        orow = QHBoxLayout()
        orow.setSpacing(4)
        orow.addWidget(self._muted(f"Kept {KEEP_DAYS} days"))
        orow.addStretch(1)
        self.orig_btn = self._button("Open", "folder-open", self.open_originals)
        self.orig_btn.setProperty("flat", True)
        self.orig_btn.setToolTip(f"Open the HD originals folder: {ORIGINALS}")
        orow.addWidget(self.orig_btn)
        lay.addLayout(orow)
        rules = self._muted("Never enlarged · transparency kept · GIF 15 fps")
        rules.setWordWrap(True)
        lay.addWidget(rules)
        self.warn = QLabel(wordWrap=True)
        self.warn.setProperty("warn", True)
        lay.addWidget(self.warn)
        lay.addStretch(1)
        self.go = self._button("Optimize", "wand", self.run)
        self.go.setObjectName("go")
        lay.addWidget(self.go)
        self.open_btn = self._button("Open folder", "folder-open", self.open_out)
        self.open_btn.setObjectName("go")
        self.redo_btn = self._button("Redo", "refresh", self.run)
        self.redo_btn.setToolTip("Run the whole queue again with the current settings")
        lay.addWidget(self.open_btn)
        lay.addWidget(self.redo_btn)
        self.progress = QProgressBar(textVisible=False)
        lay.addWidget(self.progress)
        return insp

    # --- thème ---------------------------------------------------------------------------------------------
    def apply_theme(self) -> None:
        T.update(THEMES[self.theme])
        QApplication.styleHints().setColorScheme(Qt.ColorScheme.Dark if self.theme == "ardoise" else Qt.ColorScheme.Light)
        QApplication.instance().setStyleSheet(qss(T))
        self.apply_icons()
        self.theme_btn.setIcon(icon("sun" if self.theme == "ardoise" else "moon", T["tx"]))
        self.paths_icon.setIcon(icon("folders", T["mu"]))
        for it in self.items:
            it.card.refresh()
        self._center()
        self.update()

    def toggle_theme(self) -> None:
        self.theme = "clair" if self.theme == "ardoise" else "ardoise"
        self._set("theme", self.theme)
        self.apply_theme()

    # --- réglages ------------------------------------------------------------------------------------------
    def _set(self, k: str, value) -> None:
        self.conf[k] = value
        save_settings(self.conf)
        self._sync()

    def _size_changed(self, b) -> None:
        self._set("preset", b.property("key"))
        if b.property("key") == "custom":
            self.width_edit.setFocus()
            self.width_edit.selectAll()

    def _width_changed(self, text: str) -> None:
        w = self._custom_width()
        if w:
            self.conf["width"] = w
            save_settings(self.conf)
        self._sync()

    def _custom_width(self) -> int | None:
        t = self.width_edit.text().strip()
        return int(t) if t.isascii() and t.isdigit() and int(t) > 0 else None

    def max_width(self) -> int | None:
        k = self.conf["preset"]
        return self._custom_width() if k == "custom" else core.PRESETS[k]

    def out_dir(self) -> Path | None:
        return Path(self.conf["out"]) if self.conf["out"] else None

    def originals(self) -> Path | None:
        return ORIGINALS if self.conf["keep_orig"] else None

    def check(self) -> str | None:
        """Garde-fous du moteur, plus : rien n'est écrit dans originals (vidé après 7 jours) hors des copies HD."""
        files = [it.path for it in self.items]
        dests = [self.out_dir()] if self.out_dir() else [f.parent for f in files]
        if any(key(d) == key(ORIGINALS) for d in dests):
            return (f"The HD originals folder is emptied after {KEEP_DAYS} days: choose another output "
                    "(or remove the images that come from it).")
        return core.check_dirs(files, self.out_dir(), self.originals(), self.conf["format"])

    def say(self, text: str) -> None:
        self.status.setText(text)

    def busy(self) -> bool:
        return self.batch is not None

    def _sync(self) -> None:
        """Remet la fenêtre d'accord avec la file, les réglages et le lot en cours."""
        busy, n = self.busy(), len(self.items)
        custom = self.conf["preset"] == "custom"
        self.width_edit.setVisible(custom)
        out = self.out_dir()
        self.out_btn.setText(out.name or str(out) if out else "next to (_optimized)")
        self.out_btn.setToolTip(str(out) if out else "Each optimized image goes into the folder of its original, "
                                "with _optimized at the end of the name")
        self.out_clear.setVisible(bool(out))
        # garde-fous ; shortcut: check_dirs relit l'en-tête de chaque image, à mettre en fond si la file devient très longue
        problem = None
        if custom and not self._custom_width():
            problem = "Custom width: a whole number of pixels, greater than 0."
        elif n and not busy:
            problem = self.check()
        self.warn.setText(problem or "")
        self.warn.setVisible(bool(problem))
        for w in (self.paths, self.files_btn, self.folder_btn, self.clear_btn, self.width_edit, self.out_btn,
                  self.out_clear, self.keep, *self.sizes.buttons(), *self.fmt.buttons()):
            w.setEnabled(not busy)
        self.clear_btn.setVisible(bool(n))
        self.go.setEnabled(bool(n) and not busy and not problem)
        done = sum(it.state in ("done", "error") for it in self.batch_items)
        if busy:
            self.go.setText(f"Optimizing · {done} / {len(self.batch_items)}")
        else:
            self.go.setText(f"Optimize {n_(n, 'image')}" if n else "Optimize")
        self.progress.setVisible(busy)
        self.progress.setRange(0, max(1, len(self.batch_items)))
        self.progress.setValue(done)
        # file
        self.qstack.setCurrentIndex(1 if n else 0)
        total = sum(it.kb for it in self.items)
        self.qtitle.setText(f"Queue · {n_(n, 'image')}" if n else "Queue · empty")
        finished = [it for it in self.batch_items if it.state == "done"]
        if finished:
            b, a = sum(it.kb for it in finished), sum(it.result["size_kb"] for it in finished)
            head = f"{done} / {len(self.batch_items)} · {kb0(b)} → {kb0(a)}"
            self.qsum.setText(head + (" so far" if busy else f" · {gain(b, a)}"))
        else:
            self.qsum.setText(f"{kb0(total)} in total" if n else "")
        finished = bool(self.batch_items) and not busy
        self.go.setVisible(not finished)
        self.open_btn.setVisible(finished)
        self.redo_btn.setVisible(finished)
        self.redo_btn.setEnabled(finished and not problem)
        self._center()
        self.apply_icons()

    def apply_icons(self) -> None:
        for b, name in self.themed:
            name = b.property("icon_name") or name  # bouton qui change d'icône (Crop / Full)
            col = T["on"] if b.objectName() == "go" and b.isEnabled() else T["mu"] if (b.property("flat") or not b.isEnabled()) else T["tx"]
            b.setIcon(icon(name, col))

    # --- entrées -------------------------------------------------------------------------------------------
    def pick_files(self) -> None:
        exts = " ".join(f"*{e}" for e in sorted(core.IMAGE_EXT))
        files, _ = QFileDialog.getOpenFileNames(self, "Images", self._last_dir(), f"Images ({exts})")
        if files:
            self._remember_dir(Path(files[0]).parent)
        self.add_paths(files)

    def pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Image folder", self._last_dir())
        if folder:
            self._remember_dir(Path(folder))
            self.add_paths([folder])

    def _last_dir(self) -> str:
        """Dernier dossier ouvert par Files ou Folder ; vide (dossier par défaut de Windows) s'il n'existe plus."""
        d = self.conf.get("last_dir", "")
        return d if d and Path(d).is_dir() else ""

    def _remember_dir(self, d: Path) -> None:
        self.conf["last_dir"] = str(d)
        save_settings(self.conf)

    def pick_out(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Output folder", self.conf["out"])
        if folder:
            self._set("out", os.path.normpath(folder))

    def open_originals(self) -> None:
        ORIGINALS.mkdir(parents=True, exist_ok=True)
        os.startfile(ORIGINALS)

    def add_typed(self) -> None:
        text = self.paths.text().replace("\r", ";").replace("\n", ";")  # « Copier en tant que chemin » : une ligne par fichier
        parts = [p.strip().strip('"').strip("'").strip() for p in text.split(";")]
        if self.add_paths([p for p in parts if p]):
            self.paths.clear()

    def add_paths(self, paths: list[str]) -> int:
        """Ajoute images et dossiers ; dit ce qui a été laissé de côté. Rend le nombre d'images ajoutées."""
        if self.busy() or not paths:
            return 0
        have = {it.key for it in self.items}
        added, twice, missing, other, skipped, unread = [], 0, [], [], [], []
        for raw in paths:
            p = Path(raw)
            if p.is_dir():
                try:
                    found = core.collect([str(p)], skipped)
                except OSError:
                    unread.append(p.name or str(p))
                    continue
            elif p.is_file():
                if p.suffix.lower() not in core.IMAGE_EXT:
                    other.append(p.name)
                    continue
                found = [p]
            else:
                missing.append(raw)
                continue
            for f in found:
                k = key(f)
                if k in have:
                    twice += 1
                    continue
                have.add(k)
                added.append(Item(f))
        for it in added:
            it.card = Card(self, it)
            self.items.append(it)
            self.cards.insertWidget(self.cards.count() - 1, it.card)
            it.card.refresh()
            self.thumbs.start(Thumb(it, self.sig))
        msg = [f"{n_(len(added), 'image')} added"]
        if twice:
            msg.append(f"{twice} already in the queue")
        if skipped:
            msg.append(f"{n_(len(skipped), '*_optimized file')} left out")
        if other:
            msg.append(f"format not read: {', '.join(other)}")
        if missing:
            msg.append(f"not found: {', '.join(missing)}")
        if unread:
            msg.append(f"unreadable folder: {', '.join(unread)}")
        self.say(" · ".join(msg))
        if added:
            self.batch_items, self.summary = [], False  # nouvelle file : l'ancien bilan ne vaut plus
        self._sync()
        return len(added)

    def _thumb_done(self, item: Item, res) -> None:
        if isinstance(res, tuple):
            item.thumb, item.w, item.h = res
        if item.card and item in self.items:
            item.card.refresh()

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls() and not self.busy():
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:
        local = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if local:
            self.add_paths(local)
        else:
            self.say("Only files and folders on this PC can be added: save the image first.")

    def select(self, item: Item) -> None:
        self.current, self.summary = item, False
        self.pinned = self.busy()
        self.scroll.ensureWidgetVisible(item.card)
        if self.tab == "weight":  # un clic sur une carte montre l'image
            self.tab = "preview"
        for it in self.items:
            it.card.refresh()
        self._center()

    def _tab_clicked(self, b) -> None:
        self.tab, self.summary = b.property("key"), False
        self._center()

    def _pic(self, it: Item, which: str):
        """Image du centre, chargée en fond la première fois ; les images des autres cartes sont oubliées."""
        k = (it.key, which)
        if k not in self.pics:
            keep = {x: v for x, v in self.pics.items() if x[0] == it.key}
            if len(keep) < len(self.pics):
                self.previews.clear()  # chargements en attente d'une autre image : inutiles
            self.pics = keep
            self.pics[k] = None
            self.previews.start(Preview(k, it.path if which == "src" else Path(it.result["output"]), self.sig))
        return self.pics[k]

    # --- centre : aperçu (n°11) ou bilan (n°10) ------------------------------------------------------------
    def _center(self) -> None:
        self._sync_edit()
        self.tabs_box.setVisible(bool(self.items))
        for w in self.caption:
            w.setVisible(bool(self.items) and not self.summary and self.tab != "weight")
        if not self.items:
            self.stack.setCurrentIndex(0)
            return
        self.tabs.setExclusive(False)  # le bilan n'a pas d'onglet : aucun n'est coché
        for b in self.tabs.buttons():
            b.setChecked(not self.summary and b.property("key") == self.tab)
        self.tabs.setExclusive(True)
        if self.summary:
            self.stack.setCurrentIndex(2)
            self._fill_summary()
            return
        if self.tab == "weight":
            self.stack.setCurrentIndex(4)
            self._fill_weight()
            return
        if self.current not in self.items:  # sans clic : la première image, sa carte marquée
            self.current = self.items[0]
            for k in self.items:
                k.card.refresh()
        it = self.current
        src = self._pic(it, "src")
        wait = "Loading…"
        if self.tab == "compare":
            self.stack.setCurrentIndex(3)
            if it.state == "done":
                out = self._pic(it, "out")
                if isinstance(src, QImage) and it.done_edit:  # l'avant retouché comme au lot, en face de l'image obtenue
                    src = edited(src, it.done_edit)
                self.curtain.show_pair(src if isinstance(src, QImage) else None,
                                       out if isinstance(out, QImage) else None,
                                       (f"Before · {kb0(it.kb)}", f"After · {kb0(it.result['size_kb'])}"),
                                       src if isinstance(src, str) else wait)
            else:
                self.curtain.show_pair(src if isinstance(src, QImage) else None, None, ("Before", ""),
                                       src if isinstance(src, str) else wait)
        else:
            self.stack.setCurrentIndex(1)
            self.picture.show_image(src if isinstance(src, QImage) else None, src if isinstance(src, str) else wait,
                                    it, self._editable())
        r = it.result
        self.cap_name.setText(Path(r["output"]).name if r.get("output") else it.path.name)
        if it.state == "done":
            pending = it.edit_text() + " (Redo to apply)" if it.edit() != it.done_edit else ""
            self.cap_px.setText(" · ".join(x for x in (
                f"{r['before']['width']}×{r['before']['height']} → {r['width']}×{r['height']}",
                pending if it.edit() else "edit removed (Redo to apply)" if pending else "") if x))
            self.cap_kb.setText(f"{kb0(it.kb)} → {kb0(r['size_kb'])}")
            self.cap_gain.setText(gain(it.kb, r["size_kb"]))
            self.cap_gain.setStyleSheet(f"color: {T['ok'] if r['size_kb'] <= it.kb else T['g']}; font-weight: 700")
            out = self.pics.get((it.key, "out"))
            if self.tab == "compare" and isinstance(out, str):  # image obtenue effacée ou illisible
                self.cap_gain.setText(f"optimized image unreadable: {out}")
                self.cap_gain.setStyleSheet(f"color: {T['g']}")
        else:
            self.cap_px.setText(" · ".join(x for x in (f"{it.w}×{it.h}" if it.w else "", it.edit_text()) if x))
            self.cap_kb.setText(kb0(it.kb))
            self.cap_gain.setText(f"error: {it.error}" if it.state == "error" else STATES[it.state][2])
            self.cap_gain.setStyleSheet(f"color: {T['g'] if it.state == 'error' else T['mu']}")
            if self.tab == "compare" and it.state != "error" and not self.busy():
                self.cap_gain.setText("optimize it to compare before and after")

    def _preview_done(self, k: tuple, img) -> None:
        if k in self.pics:  # sinon : une autre image a été choisie entre-temps
            self.pics[k] = img
            self._center()

    def _fill_weight(self) -> None:
        items = self.batch_items or self.items
        self.bars.show_items(items)
        self.bars_area.setMaximumHeight(self.bars.height() + 2)
        done = [it for it in items if it.state == "done"]
        b, a = sum(it.kb for it in done), sum(it.result["size_kb"] for it in done)
        num = f"<b style='color:{T['tx']}'>{kb0(abs(b - a))}</b>"
        pct = f" &nbsp;<b style='color:{T['ok'] if a <= b else T['g']}'>{gain(b, a)}</b>" if done else ""
        saved = ((f"saved so far: {num}" if self.busy() else f"saved: {num}") if a <= b else
                 f"{num} more" + (" so far" if self.busy() else "")) + pct if done else "nothing optimized yet"
        self.bars.setAccessibleDescription("; ".join(
            f"{it.path.name}: {kb0(it.kb)} → {kb0(it.result['size_kb'])}" if it.state == "done" else
            f"{it.path.name}: {kb0(it.kb)}, {STATES[it.state][2] or it.state}" for it in items[:200]))
        self.legend.setText(f"<span style='color:{T['mu']}'>■</span> before &nbsp; "
                            f"<span style='color:{T['ac']}'>■</span> after &nbsp;&nbsp; {saved}")

    def _fill_summary(self) -> None:
        ok = [it for it in self.batch_items if it.state == "done"]
        errs = [it for it in self.batch_items if it.state == "error"]
        conf = self.batch_conf
        self.sum_icon.setPixmap(icon("circle-check" if ok else "alert-triangle", T["ok"] if ok else T["g"], 34).pixmap(34, 34))
        if ok:
            b, a = sum(it.kb for it in ok), sum(it.result["size_kb"] for it in ok)
            self.sum_big.setText(f"{kb0(b)} → {kb0(a)}")
            self.sum_gain.setText(f"{gain(b, a)} · {kb0(b - a)} saved" if a <= b else f"{gain(b, a)} · {kb0(a - b)} more")
            self.sum_gain.setStyleSheet(f"color: {T['ok'] if a <= b else T['g']}; font-size: 16px; font-weight: 700")
            fmt = "to WebP" if conf["mode"] == "webp" else "in their original format"
            parts = [f"{n_(len(ok), 'image')} {fmt}"]
            small = sum(it.result["width"] < it.result["before"]["width"] for it in ok)
            if small:
                parts[0] += f", {small} reduced to {conf['max_w']} px"
            if errs:
                parts.append(n_(len(errs), "error"))
            if conf["originals"]:
                parts.append(f"{n_(len(ok), 'HD original')} kept {KEEP_DAYS} days")
            self.sum_detail.setText(" · ".join(parts))
        else:
            self.sum_big.setText("No image processed")
            self.sum_gain.setText(n_(len(errs), "error"))
            self.sum_gain.setStyleSheet(f"color: {T['g']}; font-size: 16px; font-weight: 700")
            self.sum_detail.setText("")
        self.sum_errors.setText("\n".join(f"{it.path.name}: {it.error}" for it in errs[:6])
                                + (f"\n… and {len(errs) - 6} more" if len(errs) > 6 else ""))
        self.sum_errors.setVisible(bool(errs))
        folder, more = self.out_folder()
        self.sum_folder.setText(f"Folder: {folder}" + (f" + {n_(more, 'folder')}" if more else ""))

    def out_folder(self) -> tuple[Path, int]:
        """Dossier du bilan : la sortie choisie, sinon celui de la première image (+ le nombre d'autres)."""
        if self.batch_conf.get("out"):
            return self.batch_conf["out"], 0
        ok = [it for it in self.batch_items if it.state == "done"] or self.batch_items
        parents = list(dict.fromkeys(key(it.path.parent) for it in ok))
        return ok[0].path.parent, len(parents) - 1

    def open_out(self) -> None:
        folder, _ = self.out_folder()
        if folder.is_dir():
            os.startfile(folder)
        else:
            self.say(f"Folder not found: {folder}")

    def clear(self) -> None:
        if self.busy():
            return
        for it in self.items:
            it.card.setParent(None)  # retirée tout de suite de la file
            it.card.deleteLater()
        self.items, self.batch_items, self.current, self.summary, self.pics = [], [], None, False, {}
        self.say("Queue cleared.")
        self._sync()

    # --- lot -----------------------------------------------------------------------------------------------
    def run(self) -> None:
        max_w = self.max_width()
        if self.busy() or not self.items or not max_w or self.check():
            return
        self.batch_items = list(self.items)
        self.batch_conf = {"max_w": max_w, "mode": self.conf["format"], "out": self.out_dir(),
                           "originals": self.originals()}
        self.summary, self.pinned = False, False
        self.pics = {k: v for k, v in self.pics.items() if k[1] == "src"}  # les images obtenues vont être réécrites
        for it in self.batch_items:
            it.state, it.result, it.error = "wait", {}, ""
            it.card.refresh()
        b = Batch([it.path for it in self.batch_items], self.out_dir(), self.originals(), max_w, self.conf["format"],
                  [it.edit() for it in self.batch_items])
        for it in self.batch_items:
            it.done_edit = it.edit()
        b.sig.step.connect(self._step)
        b.sig.end.connect(self._end)
        self.batch = b
        self.say("Optimizing…")
        self._sync()
        self.previews.clear()
        self.previews.waitForDone()  # un aperçu garde son fichier ouvert : os.replace échouerait (WinError 5)
        self.pool.start(b)

    def _step(self, i: int, kind: str, value) -> None:
        it = self.batch_items[i]
        it.state = kind
        if kind == "done":
            it.result = value
        elif kind == "error":
            it.error = nice_error(value)
        it.card.refresh()
        if kind == "now":
            self.scroll.ensureWidgetVisible(it.card)
            if not self.pinned:
                self.current = it
                for k in self.batch_items:
                    k.card.refresh()
        self._sync()

    def _end(self) -> None:
        self.batch = None
        self.summary = True
        ok = sum(it.state == "done" for it in self.batch_items)
        err = sum(it.state == "error" for it in self.batch_items)
        self.say(f"Done: {n_(ok, 'image')}" + (f", {n_(err, 'error')}" if err else "") + ".")
        self._sync()

    # --- fermeture -----------------------------------------------------------------------------------------
    def closeEvent(self, e) -> None:
        if self.batch:
            if QMessageBox.question(self, "Image Optimizer", "A batch is running. The current image finishes, "
                                    "then the app closes. Quit?") != QMessageBox.Yes:
                e.ignore()
                return
            if self.batch:  # le lot a pu finir pendant la question
                self.batch.stop = True
            self.pool.waitForDone()  # l'image en cours finit (ou son fichier temporaire est effacé)
        for pool in (self.thumbs, self.previews):
            pool.clear()
            pool.waitForDone()
        e.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = App()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
