# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10", "PySide6-Essentials>=6.8"]
# ///
"""Interface de image_optimizer : une seule fenêtre de la famille Video Clip (compilée en ../ImageOptimizer.exe)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QObject, QRectF, QRunnable, QSize, Qt, QThreadPool, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSizePolicy,
                               QStackedWidget, QVBoxLayout, QWidget)

import image_optimizer as core

HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))  # dans l'exe : dossier extrait
# Dossier de l'app : celui de ImageOptimizer.exe, ou la racine du dépôt quand on lance le script.
APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
ORIGINALS = APP_DIR / "originals"
KEEP_DAYS = 7
SETTINGS = Path(os.environ.get("APPDATA") or Path.home()) / "ImageOptimizer" / "settings.json"
SIZE_NAMES = {k: v.split(" (")[0] for k, v in core.PRESET_LABELS.items()}  # « HD (1280px) » -> « HD »
# Couleurs de docs/propositions-interface.html (objet C) : sombre « Ardoise » et clair, comme Video Clip.
THEMES = {
    "ardoise": {"bg": "#10141c", "pn": "#161b25", "dk": "#0b0e14", "ln": "#253041", "mu": "#8b97ab",
                "ac": "#3fb6ff", "on": "#0b0e14", "tx": "#e6edf7", "g": "#ffb547", "ok": "#4fd1a5"},
    "clair": {"bg": "#f5f5f7", "pn": "#ffffff", "dk": "#e6e6eb", "ln": "#dcdce2", "mu": "#62626a",
              "ac": "#2f6fed", "on": "#ffffff", "tx": "#1a1a1c", "g": "#e5484d", "ok": "#16875c"},
}
T = dict(THEMES["ardoise"])  # thème en cours, lu par les widgets dessinés à la main
DEFAULTS = {"theme": None, "preset": "hd", "width": 1000, "format": "webp", "out": "", "keep_orig": False}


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
    }
    return {k: data[k] if ok[k] else v for k, v in DEFAULTS.items()}


def save_settings(data: dict) -> None:
    try:
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass  # un réglage non gardé ne bloque pas le traitement


def kb0(kb: float) -> str:
    return f"{round(kb):,} Ko".replace(",", " ")


def gain(before: float, after: float) -> str:
    if not before:
        return ""
    g = round((1 - after / before) * 100)
    return f"−{g} %" if g >= 0 else f"+{-g} %"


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
            selection-background-color: {c['ac']}; selection-color: {c['on']}; }}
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
QScrollArea, #queue_in {{ background: transparent; border: none; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {c['ln']}; border-radius: 4px; min-width: 40px; }}
QScrollBar::handle:horizontal:hover {{ background: {c['mu']}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}
QPushButton#go {{ background: {c['ac']}; color: {c['on']}; font-weight: 700; border: 2px solid {c['ac']}; padding: 7px; }}
QPushButton#go:focus {{ border-color: {c['tx']}; }}
QPushButton#go:disabled {{ background: {c['ln']}; color: {c['mu']}; border-color: {c['ln']}; }}
QProgressBar {{ background: {c['ln']}; border: none; border-radius: 2px; max-height: 4px; min-height: 4px; }}
QProgressBar::chunk {{ background: {c['ac']}; border-radius: 2px; }}
QToolTip {{ background: {c['pn']}; color: {c['tx']}; border: 1px solid {c['ln']}; padding: 4px 6px; }}
"""


# --- travail en fond --------------------------------------------------------------------------------------------
class _Sig(QObject):
    step = Signal(int, str, object)  # rang de l'image, « now » / « done » / « error », résultat ou message
    end = Signal()
    thumb = Signal(object, object)  # Item, (QImage, largeur, hauteur) ou message d'erreur


class Batch(QRunnable):
    """Le lot, image par image, avec les noms calculés une fois pour tout le lot ; parle par signaux."""

    def __init__(self, files: list[Path], out: Path | None, originals: Path | None, max_w: int, mode: str) -> None:
        super().__init__()
        self.files, self.out, self.originals, self.max_w, self.mode = files, out, originals, max_w, mode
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
                                                                 p["original"]))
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
                w, h = img.size
                img.draft("RGB", (192, 192))  # JPEG : décodé petit, bien plus vite
                img.thumbnail((96, 96))
                self.sig.thumb.emit(self.item, (to_qimage(img), w, h))
        except Exception as e:
            self.sig.thumb.emit(self.item, str(e) or type(e).__name__)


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
        p.setBrush(QColor(T["on"] if on else "#ffffff"))
        p.drawEllipse(QRectF(x + (16 if on else 2), y + 2, 12, 12))


class DropZone(QWidget):
    """Zone de dépôt (propositions n°6 et 13) : cadre pointillé, icône, deux lignes."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(320, 220)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = min(self.width() - 40, 620), min(self.height() - 40, 360)
        r = QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)
        tint = QColor(T["ac"])
        tint.setAlphaF(0.06)
        pen = QPen(QColor(T["ac"]), 2, Qt.DashLine)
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
        p.drawText(QRectF(r.left(), cy - 10, r.width(), 24), Qt.AlignCenter, "Dépose des images ou un dossier")
        f.setPixelSize(12)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor(T["mu"]))
        p.drawText(QRectF(r.left(), cy + 16, r.width(), 20), Qt.AlignCenter,
                   "JPG, PNG, WebP, GIF, BMP, TIFF · ou colle des chemins dans la barre")


STATES = {"wait": ("clock", "mu", "en attente"), "now": ("loader-2", "ac", "en cours"),
          "done": ("circle-check", "ok", ""), "error": ("alert-triangle", "g", "erreur")}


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
        self.name.setText(out)
        self.name.setToolTip(f"{it.path}\n→ {r['output']}" if r.get("output") else str(it.path))
        self.setAccessibleName(out)
        if it.state == "done":
            self.sizes.setText(f"{kb0(it.kb)} → {kb0(r['size_kb'])}")
        else:
            self.sizes.setText(kb0(it.kb) + (f" · {it.w}×{it.h}" if it.w else ""))
        ic, color, text = STATES[it.state]
        self.sicon.setPixmap(icon(ic, T[color], 12).pixmap(12, 12))
        self.state.setText(gain(it.kb, r["size_kb"]) if it.state == "done" else text)
        self.state.setStyleSheet(f"color: {T[color]}; font-weight: 700" if it.state in ("done", "now") else "")
        self.setToolTip(it.error if it.state == "error" else "")
        self.setAccessibleDescription(f"erreur : {it.error}" if it.state == "error" else self.state.text())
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
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)  # le lot
        self.thumbs = QThreadPool(self)
        self.thumbs.setMaxThreadCount(2)
        self.sig = _Sig()
        self.sig.thumb.connect(self._thumb_done)
        self.themed: list = []  # (bouton, icône) à reteindre quand le thème change

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        # barre d'entrée
        bar = self._panel("bar", QHBoxLayout(), (12, 10, 12, 10))
        self.paths = QLineEdit(placeholderText="Colle un chemin, ou choisis des fichiers ou un dossier")
        self.paths.setAccessibleName("Chemins d'images ou de dossiers, séparés par ;")
        self.paths_icon = self.paths.addAction(QIcon(), QLineEdit.LeadingPosition)
        self.paths.returnPressed.connect(self.add_typed)
        self.files_btn = self._button("Fichiers", "photo-plus", self.pick_files)
        self.folder_btn = self._button("Dossier", "folder-plus", self.pick_folder)
        self.theme_btn = self._button("", None, self.toggle_theme)
        self.theme_btn.setFixedWidth(36)
        self.theme_btn.setToolTip("Mode clair / sombre")
        self.theme_btn.setAccessibleName("Mode clair ou sombre")
        for w in (self.paths, self.files_btn, self.folder_btn, self.theme_btn):
            bar.layout().addWidget(w)
        bar.layout().setStretch(0, 1)
        root.addWidget(bar)

        mid = QHBoxLayout()
        mid.setSpacing(0)
        center = self._panel("center", QVBoxLayout(), (14, 14, 14, 14))
        self.stack = QStackedWidget()
        self.drop = DropZone()
        self.stack.addWidget(self.drop)
        center.layout().addWidget(self.stack)
        mid.addWidget(center, 1)
        mid.addWidget(self._inspector())
        root.addLayout(mid, 1)

        # file des images
        queue = self._panel("foot", QVBoxLayout(), (12, 8, 12, 10))
        head = QHBoxLayout()
        head.setSpacing(10)
        self.qtitle = QLabel("File · vide", objectName="qtitle")
        self.qsum = self._muted("")
        self.clear_btn = self._button("Vider", "trash", self.clear)
        self.clear_btn.setProperty("flat", True)
        self.clear_btn.setToolTip("Vider la file (les fichiers ne sont pas touchés)")
        head.addWidget(self.qtitle)
        head.addWidget(self.qsum)
        head.addStretch(1)
        head.addWidget(self.clear_btn)
        queue.layout().addLayout(head)
        self.qstack = QStackedWidget()
        self.qstack.setFixedHeight(76)  # cartes de 62 px et la barre de défilement
        self.qempty = QLabel("Les images ajoutées s'affichent ici, avec leur poids avant et après.",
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
            self.say(f"{len(purged)} original(aux) HD de plus de {KEEP_DAYS} jours effacé(s).")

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

    def _inspector(self) -> QWidget:
        insp = self._panel("insp", QVBoxLayout(), (12, 12, 12, 12))
        insp.setFixedWidth(228)
        lay = insp.layout()
        lay.setSpacing(6)
        lay.addWidget(self._muted("Taille max"))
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
        custom = QPushButton("Personnalisée…", checkable=True, cursor=Qt.PointingHandCursor)
        custom.setProperty("pill", True)
        custom.setProperty("custom", True)
        custom.setProperty("key", "custom")
        self.sizes.addButton(custom)
        grid.addWidget(custom, 3, 0, 1, 2)
        lay.addLayout(grid)
        for b in self.sizes.buttons():
            b.setChecked(b.property("key") == self.conf["preset"])
        self.sizes.buttonClicked.connect(self._size_changed)
        self.width_edit = QLineEdit(str(self.conf["width"]), placeholderText="largeur en px")
        self.width_edit.setAccessibleName("Largeur personnalisée en pixels")
        self.width_edit.textChanged.connect(self._width_changed)
        lay.addWidget(self.width_edit)

        lay.addSpacing(4)
        lay.addWidget(self._muted("Format"))
        seg = QHBoxLayout()
        seg.setSpacing(4)
        self.fmt = QButtonGroup(self)
        for text, k in (("WebP", "webp"), ("D'origine", "keep")):
            b = QPushButton(text, checkable=True, cursor=Qt.PointingHandCursor)
            b.setProperty("seg", True)
            b.setProperty("key", k)
            b.setChecked(k == self.conf["format"])
            self.fmt.addButton(b)
            seg.addWidget(b)
        self.fmt.buttonClicked.connect(lambda b: self._set("format", b.property("key")))
        lay.addLayout(seg)

        lay.addSpacing(4)
        lay.addWidget(self._muted("Sortie"))
        out_row = QHBoxLayout()
        out_row.setSpacing(4)
        self.out_btn = self._button("", "folder", self.pick_out)
        self.out_btn.setStyleSheet("text-align: left")
        self.out_btn.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.out_clear = self._button("", "x", lambda: self._set("out", ""))
        self.out_clear.setProperty("flat", True)
        self.out_clear.setToolTip("Sortie à côté de chaque image, avec _optimized dans le nom")
        self.out_clear.setAccessibleName("Sortie à côté des images")
        out_row.addWidget(self.out_btn, 1)
        out_row.addWidget(self.out_clear)
        lay.addLayout(out_row)

        lay.addSpacing(4)
        self.keep = Switch("Original HD", "photo-star")
        self.keep.setChecked(self.conf["keep_orig"])
        self.keep.setToolTip("Garder aussi une copie WebP haute qualité (max 1920 px), pour refaire plus grand")
        self.keep.toggled.connect(lambda on: self._set("keep_orig", on))
        lay.addWidget(self.keep)
        orow = QHBoxLayout()
        orow.setSpacing(4)
        orow.addWidget(self._muted(f"Gardés {KEEP_DAYS} jours"))
        orow.addStretch(1)
        self.orig_btn = self._button("Ouvrir", "folder-open", self.open_originals)
        self.orig_btn.setProperty("flat", True)
        self.orig_btn.setToolTip(f"Ouvrir le dossier des originaux HD : {ORIGINALS}")
        orow.addWidget(self.orig_btn)
        lay.addLayout(orow)
        rules = self._muted("Jamais agrandie · transparence gardée · GIF 15 i/s")
        rules.setWordWrap(True)
        lay.addWidget(rules)
        self.warn = QLabel(wordWrap=True)
        self.warn.setProperty("warn", True)
        lay.addWidget(self.warn)
        lay.addStretch(1)
        self.go = self._button("Optimiser", "wand", self.run)
        self.go.setObjectName("go")
        lay.addWidget(self.go)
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
            return (f"Le dossier des originaux HD est vidé après {KEEP_DAYS} jours : choisis une sortie ailleurs "
                    "(ou retire les images qui en viennent).")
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
        self.out_btn.setText(out.name or str(out) if out else "à côté (_optimized)")
        self.out_btn.setToolTip(str(out) if out else "Chaque image optimisée va dans le dossier de son original, "
                                "avec _optimized à la fin du nom")
        self.out_clear.setVisible(bool(out))
        # garde-fous ; shortcut: check_dirs relit l'en-tête de chaque image, à mettre en fond si la file devient très longue
        problem = None
        if custom and not self._custom_width():
            problem = "Largeur personnalisée : un nombre entier de pixels, plus grand que 0."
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
            self.go.setText(f"Optimisation · {done} / {len(self.batch_items)}")
        else:
            self.go.setText(f"Optimiser {n} image{'s' * (n > 1)}" if n else "Optimiser")
        self.progress.setVisible(busy)
        self.progress.setRange(0, max(1, len(self.batch_items)))
        self.progress.setValue(done)
        # file
        self.qstack.setCurrentIndex(1 if n else 0)
        total = sum(it.kb for it in self.items)
        self.qtitle.setText(f"File · {n} image{'s' * (n > 1)}" if n else "File · vide")
        finished = [it for it in self.batch_items if it.state == "done"]
        if finished:
            b, a = sum(it.kb for it in finished), sum(it.result["size_kb"] for it in finished)
            head = f"{done} / {len(self.batch_items)} · {kb0(b)} → {kb0(a)}"
            self.qsum.setText(head + (" jusqu'ici" if busy else f" · {gain(b, a)}"))
        else:
            self.qsum.setText(f"{kb0(total)} au total" if n else "")
        self.apply_icons()

    def apply_icons(self) -> None:
        for b, name in self.themed:
            col = T["on"] if b is self.go and b.isEnabled() else T["mu"] if (b.property("flat") or not b.isEnabled()) else T["tx"]
            b.setIcon(icon(name, col))

    # --- entrées -------------------------------------------------------------------------------------------
    def pick_files(self) -> None:
        exts = " ".join(f"*{e}" for e in sorted(core.IMAGE_EXT))
        files, _ = QFileDialog.getOpenFileNames(self, "Images", "", f"Images ({exts})")
        self.add_paths(files)

    def pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Dossier d'images")
        if folder:
            self.add_paths([folder])

    def pick_out(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Dossier de sortie", self.conf["out"])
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
        msg = [f"{len(added)} image{'s' * (len(added) > 1)} ajoutée{'s' * (len(added) > 1)}"]
        if twice:
            msg.append(f"{twice} déjà dans la file")
        if skipped:
            msg.append(f"{len(skipped)} fichier{'s' * (len(skipped) > 1)} *_optimized laissé{'s' * (len(skipped) > 1)} de côté")
        if other:
            msg.append(f"format non lu : {', '.join(other)}")
        if missing:
            msg.append(f"introuvable : {', '.join(missing)}")
        if unread:
            msg.append(f"dossier illisible : {', '.join(unread)}")
        self.say(" · ".join(msg))
        if added:
            self.batch_items = []  # nouvelle file : l'ancien bilan ne vaut plus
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
            self.say("Seuls les fichiers et dossiers du PC s'ajoutent : enregistre d'abord l'image.")

    def select(self, item: Item) -> None:
        self.current = item
        for it in self.items:
            it.card.refresh()

    def clear(self) -> None:
        if self.busy():
            return
        for it in self.items:
            it.card.deleteLater()
        self.items, self.batch_items, self.current = [], [], None
        self.say("File vidée.")
        self._sync()

    # --- lot -----------------------------------------------------------------------------------------------
    def run(self) -> None:
        max_w = self.max_width()
        if self.busy() or not self.items or not max_w or self.check():
            return
        self.batch_items = list(self.items)
        for it in self.batch_items:
            it.state, it.result, it.error = "wait", {}, ""
            it.card.refresh()
        b = Batch([it.path for it in self.batch_items], self.out_dir(), self.originals(), max_w, self.conf["format"])
        b.sig.step.connect(self._step)
        b.sig.end.connect(self._end)
        self.batch = b
        self.say("Optimisation en cours…")
        self._sync()
        self.pool.start(b)

    def _step(self, i: int, kind: str, value) -> None:
        it = self.batch_items[i]
        it.state = kind
        if kind == "done":
            it.result = value
        elif kind == "error":
            it.error = value
        it.card.refresh()
        if kind == "now":
            self.scroll.ensureWidgetVisible(it.card)
        self._sync()

    def _end(self) -> None:
        self.batch = None
        ok = sum(it.state == "done" for it in self.batch_items)
        err = sum(it.state == "error" for it in self.batch_items)
        self.say(f"Terminé : {ok} image{'s' * (ok > 1)}" + (f", {err} erreur{'s' * (err > 1)}" if err else "") + ".")
        self._sync()

    # --- fermeture -----------------------------------------------------------------------------------------
    def closeEvent(self, e) -> None:
        if self.batch:
            if QMessageBox.question(self, "Image Optimizer", "Un lot est en cours. L'image en cours se termine, "
                                    "puis l'app se ferme. Quitter ?") != QMessageBox.Yes:
                e.ignore()
                return
            if self.batch:  # le lot a pu finir pendant la question
                self.batch.stop = True
            self.pool.waitForDone()  # l'image en cours finit (ou son fichier temporaire est effacé)
        self.thumbs.clear()
        self.thumbs.waitForDone()
        e.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = App()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
