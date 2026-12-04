#!/usr/bin/env python3
"""Bögen vom Bildgenerator für das Schneiden vorbereiten (nur zum Erzeugen, braucht scipy).

    .venv/bin/python scripts/sheet_clean.py grid  EIN.png AUS.png SPALTEN REIHEN [BEHALTEN]
    .venv/bin/python scripts/sheet_clean.py line  EIN.png AUS.png

grid: Der Generator zeichnet gern Rasterlinien zwischen die Zellen oder setzt jede Zelle als schwarzen Kasten auf
weißen Grund, manchmal mit einer Reihe zu viel. Ergebnis ist ein Bogen SPALTEN x BEHALTEN auf reinem Schwarz mit
gleich großen Zellen, den `trip_assets.py slice/grid/cut` wie gewohnt schneidet.
  - weißer Grund: die Kästen werden gesucht (Stege = Zeilen/Spalten, die fast ganz weiß sind) und einzeln umgesetzt
  - schwarzer Grund: Linien an den Zellgrenzen (dünne Spalten/Zeilen, die fast durchgehend hell sind) werden gelöscht
SPALTEN/REIHEN = was im Rohbild ist, BEHALTEN = so viele Reihen von oben bleiben (Standard alle).
line: einzelne waagerechte Störzeilen in einem Vollbild (Naht des Generators) aus den Nachbarzeilen auffüllen.
"""
from __future__ import annotations

import sys

import numpy as np
import pygame
from scipy import ndimage


def _load(path: str) -> np.ndarray:
    return pygame.surfarray.array3d(pygame.image.load(path)).transpose(1, 0, 2).copy()


def _save(path: str, a: np.ndarray) -> None:
    a = np.ascontiguousarray(a.astype(np.uint8))
    pygame.image.save(pygame.image.frombuffer(a.tobytes(), (a.shape[1], a.shape[0]), "RGB"), path)


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """Abschnitte (von, bis) mit mask == False zwischen den True-Stegen."""
    out, start = [], None
    for i, v in enumerate(mask):
        if not v and start is None:
            start = i
        if v and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return out


def grid(src: str, dst: str, cols: int, rows: int, keep: int) -> None:
    a = _load(src)
    H, W = a.shape[:2]
    ai = a.astype(int)
    corner = np.concatenate([ai[:6, :6].reshape(-1, 3), ai[-6:, -6:].reshape(-1, 3)]).mean()
    if corner > 200:                                    # schwarze Kästen auf Weiß
        white = ai.min(axis=2) > 225
        cs = [r for r in _runs(white.mean(axis=0) > 0.9) if r[1] - r[0] > W / cols * 0.5]
        rs = [r for r in _runs(white.mean(axis=1) > 0.9) if r[1] - r[0] > H / rows * 0.5]
        if len(cs) != cols or len(rs) != rows:
            raise SystemExit(f"{src}: {len(cs)}x{len(rs)} Kästen gefunden, erwartet {cols}x{rows}")
        cw, ch = max(x1 - x0 for x0, x1 in cs), max(y1 - y0 for y0, y1 in rs)
        out = np.zeros((keep * ch, cols * cw, 3), dtype=np.uint8)
        for r, (y0, y1) in enumerate(rs[:keep]):
            for c, (x0, x1) in enumerate(cs):
                box = a[y0:y1, x0:x1].copy()
                edge = ndimage.binary_dilation(white[y0:y1, x0:x1], iterations=3)      # heller Saum am Kastenrand
                lab, _ = ndimage.label(edge)
                ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
                box[np.isin(lab, list(ids))] = 0
                box[:3], box[-3:], box[:, :3], box[:, -3:] = 0, 0, 0, 0
                box[box.max(axis=2) < 34] = 0                                          # Kastengrund ist nur fast schwarz
                oy, ox = r * ch + (ch - box.shape[0]) // 2, c * cw + (cw - box.shape[1]) // 2
                out[oy:oy + box.shape[0], ox:ox + box.shape[1]] = box
        _save(dst, out)
        print(f"Kästen {dst}: {cols}x{keep} à {cw}x{ch}")
        return
    lum = ai.max(axis=2)
    a[lum < 14] = 0
    band = 9
    for k in range(1, cols):                              # Linien an den Zellgrenzen
        x = round(k * W / cols)
        for xx in range(max(0, x - band), min(W, x + band + 1)):
            if (lum[:, xx] > 18).mean() > 0.55:
                a[:, max(0, xx - 1):xx + 2] = 0
    for k in range(1, rows):
        y = round(k * H / rows)
        for yy in range(max(0, y - band), min(H, y + band + 1)):
            if (lum[yy] > 18).mean() > 0.55:
                a[max(0, yy - 1):yy + 2] = 0
    ch = H // rows
    _save(dst, a[:keep * ch])
    print(f"Linien {dst}: {cols}x{keep}")


def line(src: str, dst: str) -> None:
    a = _load(src).astype(float)
    m = a.sum(axis=2).mean(axis=1)
    med = ndimage.median_filter(m, size=9)
    bad = np.where(np.abs(m - med) > 40)[0]
    for y in bad:
        up = y - 1
        while up in bad:
            up -= 1
        dn = y + 1
        while dn in bad:
            dn += 1
        up, dn = max(0, up), min(a.shape[0] - 1, dn)
        k = (y - up) / max(1, dn - up)
        a[y] = a[up] * (1 - k) + a[dn] * k
    _save(dst, a)
    print(f"Störzeilen {dst}: {list(map(int, bad))}")


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    pygame.display.init()
    if sys.argv[1] == "grid":
        cols, rows = int(sys.argv[4]), int(sys.argv[5])
        grid(sys.argv[2], sys.argv[3], cols, rows, int(sys.argv[6]) if len(sys.argv) > 6 else rows)
    elif sys.argv[1] == "line":
        line(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
