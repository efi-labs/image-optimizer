# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10", "pyinstaller>=6", "PySide6-Essentials>=6.8"]
# ///
"""Construit ../ImageOptimizer.exe et le raccourci du menu Démarrer.

  uv run src/build_exe.py
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ICON = HERE / "image_optimizer.ico"
LOGO = HERE / "image_optimizer.svg"  # le logo (n°14) fait foi ; l'ICO en est tiré à chaque build
SIZES = (16, 24, 32, 48, 64, 128, 256)
EXE = HERE.parent / "ImageOptimizer.exe"
SHORTCUT = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Image Optimizer.lnk"


def make_icon() -> None:
    """image_optimizer.ico depuis le logo SVG, rendu net à chaque taille (pas réduit du 256)."""
    from PySide6.QtCore import QBuffer, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # pas besoin d'écran pour dessiner
    app = QGuiApplication.instance() or QGuiApplication(["build"])  # noqa: F841 (QPainter en a besoin)
    svg = QSvgRenderer(str(LOGO))
    if not svg.isValid():  # sinon l'icône sortirait transparente sans erreur
        raise SystemExit(f"Logo illisible : {LOGO}")
    imgs = []
    for s in SIZES:
        q = QImage(s, s, QImage.Format.Format_ARGB32)
        q.fill(Qt.GlobalColor.transparent)
        p = QPainter(q)
        svg.render(p)
        p.end()
        buf = QBuffer()
        buf.open(QBuffer.OpenModeFlag.WriteOnly)
        q.save(buf, "PNG")
        imgs.append(Image.open(io.BytesIO(bytes(buf.data()))).convert("RGBA"))
    imgs[-1].save(ICON, format="ICO", sizes=[(s, s) for s in SIZES], append_images=imgs[:-1])


def build() -> None:
    # Fichiers de travail de PyInstaller dans un dossier temporaire : seul l'exe reste.
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
            "--name", "ImageOptimizer", "--icon", str(ICON),
            "--add-data", f"{HERE / 'icons'};icons", "--add-data", f"{LOGO};.",
            "--distpath", str(EXE.parent), "--workpath", tmp, "--specpath", tmp,
            str(HERE / "image_optimizer_gui.py"),
        ], cwd=HERE, check=True)


def shortcut() -> None:
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);"
        "$s.TargetPath=$env:EXE;$s.WorkingDirectory=$env:DIR;$s.IconLocation=$env:EXE+',0';"
        "$s.Description='Image Optimizer';$s.Save()"
    )
    env = {**os.environ, "LNK": str(SHORTCUT), "EXE": str(EXE), "DIR": str(EXE.parent)}
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, check=True)
    subprocess.run(["ie4uinit.exe", "-show"], check=False)  # même chemin d'exe : vide le cache d'icônes de Windows


if __name__ == "__main__":
    make_icon()
    build()
    shortcut()
    print(f"\nOK : {EXE}\nRaccourci : {SHORTCUT}")
