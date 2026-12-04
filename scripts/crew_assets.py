#!/usr/bin/env python3
"""Bögen der Crew (Regenbogenland, Runde 2) aus den Rohbildern des Bots bauen. Nur zum Erzeugen, braucht scipy.

    .venv/bin/python scripts/crew_assets.py            Bögen + Casino-Bogen
    .venv/bin/python scripts/crew_assets.py --slots    nur den Casino-Bogen aus dem vorhandenen crew_heads.png

Rohbilder je Mitglied (id aus config/crew.toml): assets/rainbow/raw/crew_<id>_heads.png und crew_<id>_body.png, jeweils
vier Bilder nebeneinander auf Schwarz (Reihenfolge siehe visualizers/engine/crew.py). Ergebnis:
  assets/rainbow/crew_heads.png   4 Spalten x Mitglieder, Zellen 256x256, Kopf eingepasst und zentriert
  assets/rainbow/crew_body.png    4 Spalten x Mitglieder, Zellen 256x384, Figur eingepasst, Fußpunkt unten
  assets/slots/candy_crew.png     768x510 (3x3 à 256x170, Schwarz = frei): Köpfe der Crew, aufgefüllt mit Golfcart, Donut
                                  und Krone aus den Bögen der Rutsche, letzte Kachel = alle zusammen (Jackpot)
Fehlt ein Rohbild, bleibt die Reihe leer (das Mitglied zählt dann nicht). Gibt es gar kein Rohbild, bleiben vorhandene
Bögen (Platzhalter) unberührt.
"""
from __future__ import annotations

import os
import sys
import tempfile
import tomllib
from pathlib import Path

import numpy as np
import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet_clean  # noqa: E402
from trip_assets import fill_alpha, punch_holes  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "assets" / "rainbow" / "raw"
OUT = ROOT / "assets" / "rainbow"
SLOTS = ROOT / "assets" / "slots"
COLS = 4
HEAD = 256
BW, BH = 256, 384
TW, TH = 256, 170                   # Kachel im Casino-Bogen


def _raw(name: str) -> Path | None:
    for ext in (".png", ".webp", ".jpg", ".jpeg"):
        p = RAW / f"{name}{ext}"
        if p.exists() and p.stat().st_size > 0:
            return p
    return None


def _rgba(rgb: np.ndarray, alpha: np.ndarray) -> pygame.Surface:
    img = np.ascontiguousarray(np.dstack([rgb, alpha]).astype(np.uint8))
    return pygame.image.frombuffer(img.tobytes(), (img.shape[1], img.shape[0]), "RGBA").copy()


def _cells(path: Path, tmp: str) -> list[pygame.Surface | None]:
    """Vier freigestellte, auf den Inhalt beschnittene Figuren aus einem 4x1-Bogen."""
    clean = os.path.join(tmp, path.stem + ".png")
    try:
        sheet_clean.grid(str(path), clean, COLS, 1, 1)
    except SystemExit as exc:
        print(f"  {path.name}: {exc} (nehme das Rohbild)")
        clean = str(path)
    a = pygame.surfarray.array3d(pygame.image.load(clean)).transpose(1, 0, 2).copy()
    W = a.shape[1]
    out = []
    for c in range(COLS):
        rgb = a[:, int(c * W / COLS):int((c + 1) * W / COLS)]
        alpha = punch_holes(rgb, fill_alpha(rgb), min_area=60)
        ys, xs = np.where(alpha > 16)
        if len(ys) < 200:
            out.append(None)
            continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out.append(_rgba(rgb[y0:y1, x0:x1], alpha[y0:y1, x0:x1]))
    return out


def _fit(surf: pygame.Surface, w: int, h: int, pad: int = 4) -> pygame.Surface:
    sc = min((w - pad) / surf.get_width(), (h - pad) / surf.get_height())
    return pygame.transform.smoothscale(surf, (max(1, int(surf.get_width() * sc)), max(1, int(surf.get_height() * sc))))


def build(entries: list[dict]) -> bool:
    rows = len(entries)
    heads = pygame.Surface((COLS * HEAD, rows * HEAD), pygame.SRCALPHA)
    body = pygame.Surface((COLS * BW, rows * BH), pygame.SRCALPHA)
    found = False
    with tempfile.TemporaryDirectory() as tmp:
        for row, e in enumerate(entries):
            i = e.get("id", row + 1)
            hp, bp = _raw(f"crew_{i}_heads"), _raw(f"crew_{i}_body")
            if hp:
                found = True
                for c, s in enumerate(_cells(hp, tmp)):
                    if s is not None:
                        s = _fit(s, HEAD, HEAD)
                        heads.blit(s, (c * HEAD + (HEAD - s.get_width()) // 2, row * HEAD + (HEAD - s.get_height()) // 2))
            if bp:
                found = True
                for c, s in enumerate(_cells(bp, tmp)):
                    if s is not None:
                        s = _fit(s, BW, BH)
                        body.blit(s, (c * BW + (BW - s.get_width()) // 2, row * BH + BH - s.get_height() - 2))
            print(f"  Crew {i} ({e.get('name', '?')}): Köpfe {'ok' if hp else 'fehlen'}, Körper {'ok' if bp else 'fehlen'}")
    if not found:
        print("  keine Rohbilder der Crew (crew_<id>_heads.png / crew_<id>_body.png)")
        return False
    pygame.image.save(heads, str(OUT / "crew_heads.png"))
    pygame.image.save(body, str(OUT / "crew_body.png"))
    print(f"Crew {OUT / 'crew_heads.png'}: {COLS}x{rows} à {HEAD}, crew_body.png à {BW}x{BH}")
    return True


def _cell(path: Path, cols: int, rows: int, idx: int) -> pygame.Surface | None:
    if not path.exists():
        return None
    s = pygame.image.load(str(path)).convert_alpha()
    cw, ch = s.get_width() // cols, s.get_height() // rows
    return s.subsurface((idx % cols * cw, idx // cols * ch, cw, ch)).copy()


def slots(entries: list[dict]) -> None:
    hp = OUT / "crew_heads.png"
    if not hp.exists():
        return
    src = pygame.image.load(str(hp)).convert_alpha()
    rows = max(1, len(entries))
    faces = []
    for row in range(rows):
        f = src.subsurface((0, row * HEAD, HEAD, HEAD)).copy()
        if pygame.surfarray.array_alpha(f).max() > 40:
            faces.append(f)
    if not faces:
        return
    fill = [_cell(OUT / "ride_traffic.png", 8, 2, 6), _cell(OUT / "ride_items.png", 8, 2, 2), _cell(OUT / "ride_items.png", 8, 2, 7),
            _cell(OUT / "ride_items.png", 8, 2, 0), _cell(OUT / "ride_items.png", 8, 2, 4), _cell(OUT / "ride_items.png", 8, 2, 5),
            _cell(OUT / "ride_items.png", 8, 2, 3), _cell(OUT / "ride_items.png", 8, 2, 1)]
    tiles = (faces[:8] + [f for f in fill if f is not None])[:8]
    sheet = pygame.Surface((3 * TW, 3 * TH))
    sheet.fill((0, 0, 0))
    for i, t in enumerate(tiles):
        t = _fit(t, TW, TH, 14)
        sheet.blit(t, (i % 3 * TW + (TW - t.get_width()) // 2, i // 3 * TH + (TH - t.get_height()) // 2))
    # Jackpot: alle zusammen, in zwei Reihen versetzt
    n = len(faces)
    top = faces[:(n + 1) // 2] if n > 3 else faces
    bot = faces[(n + 1) // 2:] if n > 3 else []
    size = int(min(TH * (0.6 if bot else 0.9), (TW - 10) / max(1, len(top)) * 1.25))
    for line, grp in enumerate((top, bot)):
        if not grp:
            continue
        step = min(size * 0.8, (TW - 10 - size) / max(1, len(grp) - 1)) if len(grp) > 1 else 0
        x0 = 2 * TW + (TW - (size + step * (len(grp) - 1))) / 2
        y = 2 * TH + (4 if bot else (TH - size) // 2) + line * int(TH * 0.38)
        for k, f in enumerate(grp):
            sheet.blit(pygame.transform.smoothscale(f, (size, size)), (int(x0 + k * step), y))
    pygame.image.save(sheet, str(SLOTS / "candy_crew.png"))
    print(f"Casino {SLOTS / 'candy_crew.png'}: {len(faces)} Köpfe, {len(tiles) - min(8, len(faces))} Füller, Jackpot = alle")


def main() -> int:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    pygame.display.set_mode((8, 8))
    with open(ROOT / "config" / "crew.toml", "rb") as fh:
        entries = list(tomllib.load(fh).get("crew", []))[:8]
    if "--slots" not in sys.argv:
        build(entries)
    slots(entries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
