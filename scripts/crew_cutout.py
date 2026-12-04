#!/usr/bin/env python3
"""Crew-Figuren freistellen, wenn der Bildgenerator sie NICHT auf Schwarz geliefert hat (Weihnachtskostüme: Schneeboden,
Kerzen, Tannen und Lichterketten hinter den Figuren).

    scripts/crew_cutout.py ROHBILD ZIEL [--preview BILD]

ROHBILD = vier Figuren nebeneinander (crew_<n>_body.png); ZIEL = dasselbe Bild, alles außer den Figuren reines Schwarz.
Danach schneidet scripts/crew_assets.py wie gewohnt. Je Viertel ein GrabCut (OpenCV) mit Vorwissen: Schwarz und das
dunkelblaue Feld sind sicher Hintergrund, der Feldrand und bläulicher Schnee unten wahrscheinlich, die Mitte der
größten Fläche sicher Figur. Was dann noch hängen bleibt (Kerze direkt hinter dem Arm), nimmt die Tabelle HINTS weg:
Rechtecke je Bild und Feld in Feldanteilen (x0, y0, x1, y1; y von oben), "b" = sicher Hintergrund, "f" = sicher Figur.
Braucht opencv-python-headless und scipy, nur zum Erzeugen (nicht auf dem Pi).
"""
from __future__ import annotations

import re
import sys

import cv2
import numpy as np
from scipy import ndimage

COLS = 4
WORK_W = 344                        # Arbeitsbreite je Feld: GrabCut auf halber Größe, Maske wird hochgerechnet

# (Nummer des Bilds, Feld) -> [(Art, x0, y0, x1, y1), ...]
HINTS: dict[tuple[int, int], list[tuple[str, float, float, float, float]]] = {
    (1, 0): [("b", 0.0, 0.25, 0.2, 0.5), ("b", 0.32, 0.24, 0.375, 0.33), ("b", 0.545, 0.62, 0.59, 0.8)],   # Kerze, Feldreste
    (1, 1): [("b", 0.05, 0.36, 0.40, 0.56), ("b", 0.05, 0.30, 0.22, 0.36), ("b", 0.33, 0.33, 0.41, 0.47)],
    (1, 2): [("b", 0.0, 0.0, 0.44, 0.5), ("b", 0.0, 0.5, 0.1, 0.68), ("b", 0.0, 0.88, 0.11, 1.0),
             ("b", 0.12, 0.62, 0.42, 0.7)],
    (2, 0): [("b", 0.925, 0.40, 1.0, 0.535), ("b", 0.28, 0.25, 0.385, 0.32)],   # Kerze hinter der Manschette, Lichterkette
    (2, 1): [("b", 0.75, 0.34, 0.8, 0.385)],
    (2, 2): [("b", 0.2, 0.2, 0.46, 0.415), ("b", 0.0, 0.3, 0.2, 0.62)],     # Dampfwolke, Kerze
    (2, 3): [("b", 0.0, 0.24, 0.41, 0.30)],                                 # Lichterkette
    (3, 1): [("b", 0.84, 0.52, 1.0, 1.0)],                                  # Kerzen rechts
    (3, 2): [("b", 0.0, 0.45, 0.1, 0.72), ("b", 0.94, 0.36, 1.0, 0.56)],    # Kerze links, Tanne rechts
    (4, 0): [("f", 0.42, 0.06, 0.55, 0.13), ("b", 0.55, 0.69, 0.59, 0.82)],  # schwarzer Zylinder, Spalt der Beine
    (4, 1): [("f", 0.40, 0.065, 0.52, 0.125), ("b", 0.93, 0.3, 1.0, 1.0)],
    (4, 2): [("f", 0.42, 0.2, 0.54, 0.275), ("b", 0.1, 0.35, 0.32, 0.5), ("b", 0.32, 0.44, 0.37, 0.5), ("b", 0.935, 0.64, 1.0, 0.86),
             ("b", 0.0, 0.84, 0.11, 1.0), ("b", 0.76, 0.87, 1.0, 1.0), ("b", 0.0, 0.91, 1.0, 1.0)],
    (4, 3): [("f", 0.56, 0.085, 0.71, 0.14), ("f", 0.6, 0.13, 0.7, 0.16), ("b", 0.805, 0.535, 0.84, 0.6)],
    (5, 1): [("b", 0.8, 0.68, 1.0, 1.0)],                                   # Stiefel des Nachbarn
    (5, 2): [("b", 0.0, 0.0, 0.22, 0.62)],                                  # Faust des Nachbarn
}

# Figuren, die über ihr Viertel hinausragen (Fuß oder Faust im Nachbarfeld): eigenes Feld x0..x1 in Bogenanteilen.
# Die HINTS dieser Felder zählen in dem neuen Feld.
BOUNDS: dict[tuple[int, int], tuple[float, float]] = {
    (1, 2): (0.465, 0.75),
    (2, 2): (0.48, 0.75),
    (4, 1): (0.25, 0.52),
    (5, 2): (0.44, 0.75),
}


def _hints(mask: np.ndarray, key: tuple[int, int]) -> None:
    h, w = mask.shape
    for kind, x0, y0, x1, y1 in HINTS.get(key, []):
        mask[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = cv2.GC_BGD if kind == "b" else cv2.GC_FGD


def _figure(cell: np.ndarray, key: tuple[int, int]) -> np.ndarray:
    """Maske der Figur in einem Feld (RGB, Arbeitsgröße)."""
    h, w = cell.shape[:2]
    ci = cell.astype(int)
    r, g, b = ci[..., 0], ci[..., 1], ci[..., 2]
    lum, sat = ci.max(axis=2), ci.max(axis=2) - ci.min(axis=2)
    dark = lum < 14
    navy = (lum < 64) & (b > r + 3) & (b >= g)
    if navy.mean() > 0.15:                                           # nachtblaues Feld hinter der Figur (Rentier);
        dark |= navy                                                 # sonst sind das dunkle Stiefel
    yy, xx = np.mgrid[0:h, 0:w]
    snow = (sat < 50) & (lum > 135) & (yy > 0.72 * h)                # Schneeboden: nur wahrscheinlich Hintergrund
    band = (xx < 0.04 * w) | (xx > 0.96 * w) | (yy < 0.03 * h) | (yy > 0.97 * h)
    m = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    m[snow | band] = cv2.GC_PR_BGD
    dist = ndimage.distance_transform_edt(~dark)
    core = (dist > 0.05 * w) & (xx > 0.33 * w) & (xx < 0.67 * w) & ~snow & (yy < 0.93 * h)
    m[core] = cv2.GC_FGD
    m[dark] = cv2.GC_BGD
    _hints(m, key)
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(np.ascontiguousarray(cell[..., ::-1]), m, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    k = (m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)
    k = ndimage.binary_opening(k, iterations=2)                       # dünne Stege zu Requisiten kappen
    lab, n = ndimage.label(k)
    if not n:
        return k
    area = ndimage.sum(k, lab, range(1, n + 1))
    big = int(np.argmax(area))
    sl = ndimage.find_objects(lab)
    keep = lab == big + 1
    by, bx = sl[big]
    for i in range(n):                                                # Hut über dem Kopf (schwarzer Spalt dazwischen)
        if i != big and area[i] > 0.004 * area[big]:
            ys, xs = sl[i]
            cx = (xs.start + xs.stop) / 2
            if ys.stop < by.start + 0.04 * h and bx.start < cx < bx.stop and by.start - ys.stop < 0.05 * h:
                keep |= lab == i + 1
    return ndimage.binary_fill_holes(keep)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 1
    src, dst = args[0], args[1]
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    num = re.search(r"crew_(\d+)_", src)
    n = int(num.group(1)) if num else 0
    a = cv2.imread(src, cv2.IMREAD_COLOR)
    if a is None:
        print(f"fehlt: {src}")
        return 1
    a = a[..., ::-1]
    H, W = a.shape[:2]
    out = np.zeros_like(a)
    pv = []
    scale = WORK_W / (W / COLS)
    wh = int(round(H * scale))
    for c in range(COLS):
        f0, f1 = BOUNDS.get((n, c), (c / COLS, (c + 1) / COLS))
        x0, x1 = int(f0 * W), int(f1 * W)
        cell = a[:, x0:x1]
        small = cv2.resize(cell, (int(round((x1 - x0) * scale)), wh), interpolation=cv2.INTER_AREA)
        k = _figure(small, (n, c))
        if prev:
            p = small.copy()
            p[~k] = (255, 0, 255)
            for t in range(1, 10):                                   # Messraster in Zehnteln des Felds
                p[:, int(t * p.shape[1] / 10)] = (0, 0, 0) if t != 5 else (255, 255, 255)
                p[int(t * wh / 10), :] = (0, 0, 0) if t != 5 else (255, 255, 255)
            pv.append(p)
        big = cv2.resize(k.astype(np.float32), (x1 - x0, H), interpolation=cv2.INTER_LINEAR)
        big = cv2.GaussianBlur(big, (0, 0), 1.2) > 0.5
        out[:, x0:x1][big] = cell[big]
    cv2.imwrite(dst, out[..., ::-1])
    if prev:
        cv2.imwrite(prev, np.hstack(pv)[..., ::-1])
    print(f"Crew freigestellt {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
