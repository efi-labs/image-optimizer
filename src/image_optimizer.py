# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10"]
# ///
"""Analyse et optimise des images (cœur partagé par la ligne de commande, l'interface et les agents).

Ligne de commande (uv installe Pillow tout seul) :
  uv run image_optimizer.py analyze IMG [IMG ...]
  uv run image_optimizer.py process IMG [IMG ...] (--preset hd | --width 1000) --out DIR
        [--format webp|keep] [--name NOM] [--originals DIR [--keep-days N]] [--manifest FICHIER]
        [--object ID] [--note TEXTE]

- `analyze` : format, dimensions, poids, transparence, animation, `needs_work`
  (pas webp, > 1920 px de large ou > 300 Ko).
- `process` : image optimisée à la largeur du preset (jamais agrandie), transparence
  conservée. GIF animé : cadence plafonnée à 15 images/s, en webp animé (`--format webp`)
  ou en GIF réduit (`--format keep`). Avec `--originals`, garde aussi une copie « HD »
  en webp haute qualité, à la taille d'origine plafonnée à 1920 px de large.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps, ImageSequence

PRESETS = {
    "icon": 128,
    "logo": 300,
    "classic": 800,
    "hd": 1280,
    "semi-hd": 1400,
    "full-hd": 1920,
}
PRESET_LABELS = {
    "icon": "Icon (128px)",
    "logo": "Logo (300px)",
    "classic": "Classic (800px)",
    "hd": "HD (1280px)",
    "semi-hd": "Semi HD (1400px)",
    "full-hd": "Full HD (1920px)",
}
MAX_WIDTH = 1920
WEIGHT_LIMIT_KB = 300
WEBP_QUALITY = 80
JPEG_QUALITY = 85
ORIGINAL_QUALITY = 92
MAX_FPS = 15
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"}


def has_alpha(img: Image.Image) -> bool:
    if img.mode in ("RGBA", "LA"):
        return img.getchannel("A").getextrema()[0] < 255
    if img.mode == "P" and "transparency" in img.info:
        return True
    return False


def oriented_size(img: Image.Image) -> tuple[int, int]:
    """Taille une fois l'orientation EXIF appliquée (5 à 8 : photo tournée d'un quart de tour)."""
    return img.size[::-1] if img.getexif().get(0x0112) in (5, 6, 7, 8) else img.size


def analyze(path: Path) -> dict:
    with Image.open(path) as img:
        n_frames = getattr(img, "n_frames", 1) if img.format != "MPO" else 1  # MPO (téléphone) : la photo, pas la 2e vue
        size_kb = round(path.stat().st_size / 1024, 1)
        w, h = oriented_size(img)
        info = {
            "path": str(path), "format": img.format, "width": w, "height": h,
            "size_kb": size_kb, "mode": img.mode, "alpha": has_alpha(img),
            "animated": n_frames > 1, "frames": n_frames,
        }
        if n_frames > 1:
            durations = [f.info.get("duration", 100) or 100 for f in ImageSequence.Iterator(img)]
            info["fps"] = round(1000 / (sum(durations) / len(durations)), 1)
        info["needs_work"] = img.format != "WEBP" or w > MAX_WIDTH or size_kb > WEIGHT_LIMIT_KB
    return info


def target_size(w: int, h: int, max_w: int) -> tuple[int, int]:
    if w <= max_w:
        return w, h
    return max_w, max(1, round(h * max_w / w))


def _resized(frame: Image.Image, max_w: int) -> Image.Image:
    size = target_size(frame.width, frame.height, max_w)
    return frame if size == frame.size else frame.resize(size, Image.LANCZOS)


def upright(img: Image.Image) -> Image.Image:
    """Orientation EXIF appliquée ; sans orientation, l'image telle quelle (pas de copie)."""
    return ImageOps.exif_transpose(img) if img.getexif().get(0x0112, 1) != 1 else img


def apply_edit(frame: Image.Image, edit: dict | None) -> Image.Image:
    """Retouche de l'interface : rotation en degrés dans le sens horaire, puis cadre en fractions (x0, y0, x1, y1)
    de l'image tournée. Rotation libre : l'image grandit pour tout garder, les coins vides sont transparents
    (blancs en JPEG, voir save_still)."""
    if not edit:
        return frame
    rot = round(float(edit.get("rotate", 0)), 2) % 360  # 89.9999 (arrondi) : un vrai quart de tour
    opaque = not has_alpha(frame)
    if rot:
        quarter = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}
        if rot in quarter:  # quart de tour : exact, sans coins ni flou
            frame = frame.transpose(quarter[rot])
        else:
            frame = frame.convert("RGBA").rotate(-rot, Image.BICUBIC, expand=True, fillcolor=(0, 0, 0, 0))
    if edit.get("crop"):
        x0, x1 = sorted(min(max(float(v), 0.0), 1.0) for v in edit["crop"][0::2])  # borné à l'image, remis dans l'ordre
        y0, y1 = sorted(min(max(float(v), 0.0), 1.0) for v in edit["crop"][1::2])
        w, h = frame.size
        box = (round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h))
        if box[2] - box[0] < 8 or box[3] - box[1] < 8:
            raise ValueError("crop too small (under 8 px)")
        frame = frame.crop(box)
        if opaque and frame.mode == "RGBA":  # cadre pris dans l'image tournée : un liseré de coin n'en fait pas une image transparente
            hist = frame.getchannel("A").histogram()
            if hist[255] >= 0.999 * frame.width * frame.height:
                frame = frame.convert("RGB")
    return frame


def save_still(img: Image.Image, dest: Path, max_w: int, fmt: str, quality: int, edit: dict | None = None) -> None:
    img = apply_edit(upright(img), edit)  # photo de téléphone : redressée avant tout
    alpha = has_alpha(img)
    frame = _resized(img.convert("RGBA" if alpha else "RGB"), max_w)
    if fmt == "WEBP":
        frame.save(dest, "WEBP", quality=quality, method=6)
    elif fmt == "PNG":
        frame.save(dest, "PNG", optimize=True)
    elif fmt == "JPEG":
        if alpha:  # JPEG sans transparence : coins vides (rotation libre) et zones transparentes en blanc
            flat = Image.new("RGB", frame.size, (255, 255, 255))
            flat.paste(frame, mask=frame.getchannel("A"))
            frame = flat
        frame.convert("RGB").save(dest, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    else:
        frame.save(dest, fmt)


def save_animated(img: Image.Image, dest: Path, max_w: int, fmt: str, quality: int, cap_fps: bool,
                  edit: dict | None = None) -> dict:
    frames, durations = [], []
    for f in ImageSequence.Iterator(img):
        frames.append(apply_edit(upright(f).convert("RGBA"), edit))
        durations.append(f.info.get("duration", 100) or 100)
    step = 1
    if cap_fps:
        fps = 1000 / (sum(durations) / len(durations))
        step = max(1, math.ceil(fps / MAX_FPS))
    kept = [_resized(frames[i], max_w) for i in range(0, len(frames), step)]
    kept_d = [sum(durations[i:i + step]) for i in range(0, len(frames), step)]
    loop = img.info.get("loop", 0)
    if fmt == "WEBP":
        kept[0].save(dest, "WEBP", save_all=True, append_images=kept[1:], duration=kept_d,
                     loop=loop, quality=quality, method=6)
    else:
        pal = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=255) for f in kept]
        pal[0].save(dest, "GIF", save_all=True, append_images=pal[1:], duration=kept_d,
                    loop=loop, optimize=True, disposal=2)
    return {"frames_before": len(frames), "frames_after": len(kept)}


def output_format(src_format: str | None, mode: str) -> tuple[str, str]:
    """(format Pillow, extension) selon le mode 'webp' ou 'keep'."""
    if mode == "webp":
        return "WEBP", ".webp"
    table = {"JPEG": ("JPEG", ".jpg"), "PNG": ("PNG", ".png"), "GIF": ("GIF", ".gif"), "WEBP": ("WEBP", ".webp")}
    return table.get(src_format or "", ("WEBP", ".webp"))


def _atomic(dest: Path, write: Callable[[Path], None]) -> None:
    """Écrit sous un nom temporaire du même dossier puis renomme : jamais de fichier à moitié écrit."""
    tmp = dest.with_name(f"{dest.name}.{os.getpid()}.tmp")  # format Pillow toujours donné à save
    try:
        write(tmp)
        os.replace(tmp, dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_one(src: Path, dest: Path, max_w: int, mode: str = "webp", original: Path | None = None,
              edit: dict | None = None) -> dict:
    """Optimise `src` vers `dest` (et sa copie HD vers `original`), chemins déjà choisis par plan_names ;
    `edit` (rotation, cadre : voir apply_edit) vaut pour les deux."""
    before = analyze(src)
    fmt, _ = output_format(before["format"], mode)
    result = {"source": str(src), "before": before, "max_width": max_w}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as img:
        if before["animated"]:
            _atomic(dest, lambda t: result.update(save_animated(img, t, max_w, fmt, WEBP_QUALITY, cap_fps=True,
                                                               edit=edit)))
        else:
            _atomic(dest, lambda t: save_still(img, t, max_w, fmt, WEBP_QUALITY, edit))
        if original:
            original.parent.mkdir(parents=True, exist_ok=True)
            img.seek(0)
            if before["animated"]:
                _atomic(original, lambda t: save_animated(img, t, MAX_WIDTH, "WEBP", ORIGINAL_QUALITY, cap_fps=False,
                                                          edit=edit))
            else:
                _atomic(original, lambda t: save_still(img, t, MAX_WIDTH, "WEBP", ORIGINAL_QUALITY, edit))
            result["original"] = str(original)
            result["original_kb"] = round(original.stat().st_size / 1024, 1)
    with Image.open(dest) as out:
        result["width"], result["height"] = out.size
    result["output"] = str(dest)
    result["size_kb"] = round(dest.stat().st_size / 1024, 1)
    return result


def process_one(src: Path, out_dir: Path, max_w: int, mode: str = "webp", name: str | None = None,
                originals: Path | None = None) -> dict:
    """Ancienne signature, gardée pour les scripts qui l'appellent (claude-env)."""
    with Image.open(src) as img:
        _, ext = output_format(img.format, mode)
    stem = name or src.stem
    return write_one(src, out_dir / f"{stem}{ext}", max_w, mode, originals / f"{stem}.webp" if originals else None)


def _key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def plan_names(files: list[Path], out: Path | None, originals: Path | None, mode: str,
               name: str | None = None) -> list[dict]:
    """Pour chaque image : {"source", "output", "original"} ou {"source", "error"}.

    Sortie None = dossier de l'original et suffixe `_optimized`. Deux images qui donneraient le même
    fichier (casse ignorée) : la 2e reçoit `-2`, `-3`… sans tomber sur un autre nom du lot.
    `name` remplace le nom d'une image seule (--name de la CLI).
    """
    plans: list[dict] = []
    for f in files:
        try:
            with Image.open(f) as img:
                _, ext = output_format(img.format, mode)
        except Exception as exc:  # illisible : en erreur, le reste du lot continue
            plans.append({"source": f, "error": str(exc) or type(exc).__name__})
            continue
        stem = name if name and len(files) == 1 else f.stem
        plans.append({"source": f,
                      "output": ((out or f.parent), stem if out else f"{stem}_optimized", ext),
                      "original": (originals, stem, ".webp") if originals else None})
    for field in ("output", "original"):
        wanted = {_key(p[field][0] / (p[field][1] + p[field][2])) for p in plans if p.get(field)}
        taken: set[str] = set()
        for p in plans:
            if not p.get(field):
                if "error" not in p:
                    p[field] = None
                continue
            folder, stem, ext = p[field]
            path = folder / f"{stem}{ext}"
            n = 1
            while _key(path) in taken or (n > 1 and _key(path) in wanted):
                n += 1
                path = folder / f"{stem}-{n}{ext}"
            taken.add(_key(path))
            p[field] = path
    return plans


def check_dirs(files: list[Path], out: Path | None, originals: Path | None, mode: str) -> str | None:
    """Message des garde-fous (un fichier du lot serait écrasé), ou None."""
    if out and originals and _key(out) == _key(originals):
        return "The originals folder cannot be the output folder."
    sources = {_key(f) for f in files}
    plans = plan_names(files, out, originals, mode)
    outputs = {_key(p["output"]) for p in plans if p.get("output")}
    for p in plans:
        for field in ("output", "original"):
            if p.get(field) and _key(p[field]) in sources:
                return f"{p[field].name} is an image of the batch: it would be overwritten. Choose another folder."
        if p.get("original") and _key(p["original"]) in outputs:
            return f"{p['original'].name} would be both an optimized image and an original. Choose another folder."
    return None


def purge_old(folder: Path, days: int, now: float | None = None, keep: set | None = None) -> list[Path]:
    """Efface les .webp de `folder` (sans sous-dossier) modifiés il y a plus de `days` jours, sauf ceux de `keep` (_key)."""
    limit = (time.time() if now is None else now) - days * 86400
    gone = []
    if folder.is_dir():
        for f in folder.iterdir():
            try:
                if f.is_file() and f.suffix.lower() == ".webp" and f.stat().st_mtime < limit and not (keep and _key(f) in keep):
                    f.unlink()
                    gone.append(f)
            except OSError:  # fichier verrouillé : on passe au suivant
                pass
    return gone


def append_manifest(manifest: Path, result: dict, name: str, preset: str, obj: str = "", note: str = "") -> None:
    new = not manifest.exists()
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        if new:
            w.writerow(["date", "name", "object", "preset", "width", "kb_before", "kb_after", "original", "note"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), name, obj, preset, result["width"],
                    result["before"]["size_kb"], result["size_kb"], result.get("original", ""), note])


OPTIMIZED = re.compile(r"_optimized(-\d+)?$", re.IGNORECASE)


def collect(paths: list[str], skipped: list[Path] | None = None) -> list[Path]:
    """Images des chemins donnés. Dans un dossier, les `*_optimized.*` d'un lot précédent sont laissés
    de côté (ajoutés à `skipped`) ; choisis un par un, ils sont acceptés."""
    files: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            for f in sorted(f for f in p.iterdir() if f.suffix.lower() in IMAGE_EXT):
                if OPTIMIZED.search(f.stem):
                    if skipped is not None:
                        skipped.append(f)
                else:
                    files.append(f)
        elif p.is_file():
            files.append(p)
    unique: dict[str, Path] = {}
    for f in files:
        unique.setdefault(_key(f), f)  # sans doublon, premier gardé
    return list(unique.values())


def run_batch(files: list[Path], out_dir: Path | None, max_w: int, mode: str, originals: Path | None,
              progress: Callable[[int, int, dict | Exception, Path], None] | None = None) -> list[dict]:
    """Sortie None = à côté de chaque original, avec `_optimized`. Refus des garde-fous : ValueError."""
    refused = check_dirs(files, out_dir, originals, mode)
    if refused:
        raise ValueError(refused)
    results = []
    plans = plan_names(files, out_dir, originals, mode)
    for i, p in enumerate(plans, 1):
        f = p["source"]
        try:
            if "error" in p:
                raise ValueError(p["error"])
            r = write_one(f, p["output"], max_w, mode, p["original"])
            results.append(r)
            if progress:
                progress(i, len(files), r, f)
        except Exception as exc:  # une image illisible ne doit pas arrêter le lot
            if progress:
                progress(i, len(files), exc, f)
    return results


def selftest() -> int:
    """Vérifie les règles du moteur sur des images fabriquées dans un dossier temporaire."""
    import tempfile
    fails: list[str] = []

    def check(name: str, ok: bool) -> None:
        print(("ok    " if ok else "ECHEC ") + name)
        if not ok:
            fails.append(name)

    def img(path: Path, size=(400, 200), color=(200, 30, 30), mode="RGB", fmt=None) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new(mode, size, color).save(path, fmt)
        return path

    def names(plans, field="output"):
        return [p[field].name if p.get(field) else None for p in plans]

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        out, orig = t / "out", t / "orig"
        c1, c2 = img(t / "d1" / "cover.png"), img(t / "d2" / "Cover.png")
        pl = plan_names([c1, c2], out, orig, "webp")
        check("deux cover.png de deux dossiers -> cover / Cover-2 (sortie et originaux)",
              names(pl) == ["cover.webp", "Cover-2.webp"] and names(pl, "original") == ["cover.webp", "Cover-2.webp"])
        a_jpg, a_png, a2 = img(t / "s" / "a.jpg"), img(t / "s" / "a.png"), img(t / "s" / "a-2.png")
        check("a.jpg + a.png + a-2.png -> a, a-3, a-2 (aucun autre nom du lot)",
              names(plan_names([a_jpg, a_png, a2], out, None, "webp")) == ["a.webp", "a-3.webp", "a-2.webp"])
        a_jpeg = img(t / "s" / "a.jpeg")
        check("a.jpg + a.jpeg en D'origine -> a.jpg, a-2.jpg",
              names(plan_names([a_jpg, a_jpeg], out, None, "keep")) == ["a.jpg", "a-2.jpg"])
        check("sortie vide : cover.png -> cover_optimized.webp dans son dossier",
              plan_names([c1], None, None, "webp")[0]["output"] == c1.parent / "cover_optimized.webp")
        check("sortie vide : a.jpg + a.png -> a_optimized, a_optimized-2",
              names(plan_names([a_jpg, a_png], None, None, "webp")) == ["a_optimized.webp", "a_optimized-2.webp"])

        small = img(t / "small.png", (100, 50))
        r = write_one(small, out / "small.webp", 1280)
        check("jamais agrandie", (r["width"], r["height"]) == (100, 50))
        big = write_one(img(t / "big.jpg", (2000, 1000)), out / "big.webp", 1280)
        check("réduite à la largeur demandée", (big["width"], big["height"]) == (1280, 640))
        alpha = img(t / "alpha.png", color=(0, 0, 255, 0), mode="RGBA")
        r = write_one(alpha, out / "alpha.webp", 1280)
        with Image.open(r["output"]) as o:
            check("transparence gardée", has_alpha(o))

        gif = t / "anim.gif"
        frames = [Image.new("RGB", (64, 64), c) for c in [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)] * 3]
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=33, loop=0)
        r = write_one(gif, out / "anim.webp", 1280)
        with Image.open(r["output"]) as o:
            fps = o.n_frames / (len(frames) * 0.030)  # durée totale gardée (30 ms par image dans le GIF)
            o.seek(0)
            first = o.convert("RGB").getpixel((32, 32))
        check("GIF 30 i/s -> 15 i/s au plus, image 0 gardée", fps <= MAX_FPS + 0.5 and first[0] > 200 and first[1] < 60)

        exif = Image.Exif()
        exif[0x0112] = 6  # photo de téléphone tenue droite : pixels couchés, à tourner d'un quart de tour horaire
        phone = t / "phone.jpg"
        pic = Image.new("RGB", (400, 200), (0, 0, 255))
        pic.paste((255, 0, 0), (0, 0, 40, 200))  # bande rouge à gauche des pixels : en haut une fois redressée
        pic.save(phone, exif=exif)
        r = write_one(phone, out / "phone.webp", 1280)
        with Image.open(r["output"]) as o:
            top = o.convert("RGB").getpixel((100, 5))
        check("orientation EXIF 6 : redressée (200×400, bande rouge en haut), analyze aussi",
              (r["width"], r["height"]) == (200, 400) and top[0] > 200 and top[2] < 60
              and (r["before"]["width"], r["before"]["height"]) == (200, 400))
        anim = t / "phone.webp"
        sides = [pic, Image.new("RGB", (400, 200), (0, 255, 0))]  # deux images différentes : vraiment animé
        sides[0].save(anim, save_all=True, append_images=sides[1:], duration=100, exif=exif)
        r = write_one(anim, out / "phone-anim.webp", 1280)
        check("WebP animé avec orientation 6 : redressé comme analyze le dit",
              (r["width"], r["height"]) == (200, 400) == (r["before"]["width"], r["before"]["height"]))
        striped = t / "rot.png"
        pic.save(striped)  # bande rouge à gauche
        r = write_one(striped, out / "rot.webp", 1280, edit={"rotate": 90})
        with Image.open(r["output"]) as o:
            top = o.convert("RGB").getpixel((100, 5))
        check("rotation 90° horaire : 200×400, bande de gauche en haut, sans transparence",
              (r["width"], r["height"]) == (200, 400) and top[0] > 200 and not analyze(Path(r["output"]))["alpha"])
        r = write_one(striped, out / "rot45.webp", 1280, edit={"rotate": 45})
        with Image.open(r["output"]) as o:
            o = o.convert("RGBA")
            cx, cy = o.width / 2, o.height / 2
            corner, left = o.getpixel((0, 0)), o.getpixel((round(cx - 127), round(cy - 127)))
        check("rotation libre 45° horaire : agrandie, coins transparents, bande de gauche vers le haut",
              r["width"] > 400 and r["height"] > 200 and corner[3] == 0 and left[0] > 200 and left[2] < 60)
        r = write_one(img(t / "rot.jpg", (400, 200)), out / "rot30.jpg", 1280, "keep", edit={"rotate": 30})
        with Image.open(r["output"]) as o:
            corner = o.convert("RGB").getpixel((0, 0))
        check("rotation libre 30° en JPEG : coins blancs (pas noirs)", min(corner) > 240)
        r = write_one(striped, out / "rot-near.webp", 1280, edit={"rotate": 89.9999})
        check("angle presque droit (89.9999) : quart de tour exact, sans transparence",
              (r["width"], r["height"]) == (200, 400) and not analyze(Path(r["output"]))["alpha"])
        r = write_one(striped, out / "crop-out.webp", 1280, edit={"crop": (1.2, -0.5, 0.2, 1.5)})
        check("cadre hors de l'image et à l'envers : borné et remis dans l'ordre (320×200)",
              (r["width"], r["height"]) == (320, 200))
        try:
            write_one(striped, out / "crop-tiny.webp", 1280, edit={"crop": (0, 0, 1e-4, 1e-4)})
            tiny = False
        except ValueError as e:
            tiny = "too small" in str(e)
        check("cadre minuscule : refusé", tiny)
        r = write_one(striped, out / "crop-in.webp", 1280, edit={"rotate": 30, "crop": (0.314, 0.314, 0.686, 0.686)})
        check("rotation libre, cadre qui frôle un coin vide (liseré de 0,05 %) : sans transparence", not analyze(Path(r["output"]))["alpha"])
        r = write_one(img(t / "crop.png", (400, 200)), out / "crop.webp", 1280,
                      edit={"rotate": 90, "crop": (0, 0.5, 1, 1)})
        check("cadre après rotation : moitié basse de l'image tournée (200×200)", (r["width"], r["height"]) == (200, 200))
        hd = write_one(img(t / "crophd.png", (400, 200)), out / "crophd.webp", 100, original=orig / "crophd.webp",
                       edit={"crop": (0, 0, 0.5, 1)})
        with Image.open(hd["original"]) as o:
            check("original HD : même cadre que l'image optimisée", o.size == (200, 200) and hd["width"] == 100)

        src_webp = img(out / "a.webp", fmt="WEBP")
        check("source a.webp dans le dossier de sortie : refusé (WebP)", check_dirs([src_webp], out, None, "webp") is not None)
        check("source a.webp dans le dossier de sortie : refusé (D'origine)", check_dirs([src_webp], out, None, "keep") is not None)
        check("dossier des originaux = sortie : refusé", check_dirs([c1], out, out, "keep") is not None)
        check("lot sans conflit : accepté", check_dirs([c1, c2], out, orig, "webp") is None)
        c_opt = img(t / "d1" / "cover_optimized.png")
        check("sortie vide : une sortie = l'original d'une autre image : refusé",
              check_dirs([c1, c_opt], None, c1.parent, "webp") is not None)
        here = Path.cwd()
        os.chdir(t)
        try:
            rel_names = names(plan_names([a_jpg.resolve(), Path("s/a.png")], None, None, "webp"))
        finally:
            os.chdir(here)
        check("même dossier en relatif et en absolu : -2 quand même",
              rel_names == ["a_optimized.webp", "a_optimized-2.webp"])
        check("collect : un fichier donné deux fois n'est pris qu'une fois",
              collect([str(a_jpg), str(a_jpg.parent), str(a_jpg)]) == [a_jpg, a_jpg.parent / "a-2.png", a_jpeg, a_png])
        hd = write_one(img(t / "huge.png", (2400, 1200)), out / "huge.webp", 800, original=orig / "huge.webp")
        with Image.open(hd["original"]) as o:
            check("original HD : écrit, plafonné à 1920 px", o.size == (1920, 960) and hd["width"] == 800)

        folder = t / "dossier"
        keep, done = img(folder / "photo.jpg"), img(folder / "photo_optimized.webp", fmt="WEBP")
        img(folder / "photo_optimized-2.webp", fmt="WEBP")
        skipped: list[Path] = []
        got = collect([str(folder)], skipped)
        check("dossier : *_optimized laissés de côté et comptés", got == [keep] and len(skipped) == 2)
        check("*_optimized choisi seul : accepté", collect([str(done)]) == [done])

        pf = t / "purge"
        old, new = img(pf / "old.webp", fmt="WEBP"), img(pf / "new.webp", fmt="WEBP")
        txt = pf / "old.txt"
        txt.write_text("x")
        sub = img(pf / "sous" / "old.webp", fmt="WEBP")
        now = time.time()
        for f in (old, txt, sub):
            os.utime(f, (now - 8 * 86400, now - 8 * 86400))
        os.utime(new, (now - 6 * 86400, now - 6 * 86400))
        gone = purge_old(pf, 7, now)
        check("purge_old : vieux .webp effacé, récent, .txt et sous-dossier gardés",
              gone == [old] and not old.exists() and new.exists() and txt.exists() and sub.exists())

        empty = t / "lot" / "vide.jpg"
        empty.parent.mkdir()
        empty.write_bytes(b"")
        good = img(t / "lot" / "bonne.png")
        seen: list = []
        res = run_batch([empty, good], t / "lot-out", 1280, "webp", None, lambda i, n, r, f: seen.append(r))
        check(".jpg vide en erreur, le lot continue",
              len(res) == 1 and isinstance(seen[0], Exception) and (t / "lot-out" / "bonne.webp").exists())

        def broken(img_, dest, *a, **k):
            Path(dest).write_bytes(b"debut")
            raise OSError("disque plein (simulé)")
        global save_still
        saved, save_still = save_still, broken
        crash = t / "crash"
        try:
            write_one(good, crash / "bonne.webp", 1280)
            raised = False
        except OSError:
            raised = True
        finally:
            save_still = saved
        check("erreur pendant l'écriture : ni fichier à moitié écrit ni temporaire",
              raised and not any(crash.iterdir()))

        argv = sys.argv
        try:
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                sys.argv = ["x", "process", str(empty), "--preset", "hd", "--out", str(t / "cli")]
                code_err = main()
                sys.argv = ["x", "process", str(src_webp), "--preset", "hd", "--out", str(out)]
                code_refus = main()
                sys.argv = ["x", "process", str(good), "--preset", "hd", "--out", str(t / "cli"), "--name", "nom"]
                code_ok = main()
        finally:
            sys.argv = argv
        check("CLI : image illisible -> code 1 ; refus -> code 1 ; --name -> nom.webp, code 0",
              code_err == 1 and code_refus == 1 and code_ok == 0 and (t / "cli" / "nom.webp").exists())

    print(f"\n{'ÉCHEC' if fails else 'OK'} : {len(fails)} test(s) en échec")
    return 1 if fails else 0


def main() -> int:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("images", nargs="+")
    pr = sub.add_parser("process")
    pr.add_argument("images", nargs="+")
    g = pr.add_mutually_exclusive_group(required=True)
    g.add_argument("--preset", choices=PRESETS)
    g.add_argument("--width", type=int)
    pr.add_argument("--out", required=True)
    pr.add_argument("--format", choices=["webp", "keep"], default="webp")
    pr.add_argument("--name", help="nom de sortie (une seule image)")
    pr.add_argument("--originals")
    pr.add_argument("--manifest")
    pr.add_argument("--object")
    pr.add_argument("--note")
    pr.add_argument("--keep-days", type=int, help="efface les .webp d'--originals plus vieux que N jours (PC de travail)")
    args = p.parse_args()

    if args.cmd == "analyze":
        print(json.dumps([analyze(f) for f in collect(args.images)], ensure_ascii=False, indent=1))
        return 0

    max_w = args.width or PRESETS[args.preset]
    files = collect(args.images)
    originals = Path(args.originals) if args.originals else None
    refused = check_dirs(files, Path(args.out), originals, args.format)
    if refused:
        print(refused, file=sys.stderr)
        return 1
    out = []
    for p in plan_names(files, Path(args.out), originals, args.format, args.name):
        if "error" not in p:
            try:
                r = write_one(p["source"], p["output"], max_w, args.format, p["original"])
            except Exception as exc:  # une image illisible n'arrête pas le lot
                p["error"] = str(exc) or type(exc).__name__
        if "error" in p:
            out.append({"source": str(p["source"]), "error": p["error"]})
            continue
        if args.manifest:
            append_manifest(Path(args.manifest), r, p["output"].stem, args.preset or f"{max_w}px",
                            args.object or "", args.note or "")
        out.append(r)
    if originals and args.keep_days and args.keep_days > 0:  # after the batch: an old original given as input is read first
        inputs = {_key(f) for f in files}
        gone = [g for g in purge_old(originals, args.keep_days, keep=inputs)]
        if gone:
            print(f"{len(gone)} original(s) older than {args.keep_days} days deleted from {originals}", file=sys.stderr)
    print(json.dumps(out if len(out) != 1 else out[0], ensure_ascii=False, indent=1))
    return 1 if any("error" in r for r in out) else 0


if __name__ == "__main__":
    sys.exit(main())
