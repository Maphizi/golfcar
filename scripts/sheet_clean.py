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
  - dunkelgraue Felder statt Schwarz werden auf Schwarz gezogen, Zierrahmen um die Zellen entfernt
line: einzelne waagerechte Störzeilen in einem Vollbild (Naht des Generators) aus den Nachbarzeilen auffüllen.

    .venv/bin/python scripts/sheet_clean.py objects EIN.png AUS.png SPALTEN REIHEN
    .venv/bin/python scripts/sheet_clean.py retile  EIN.png AUS.png SPALTEN REIHEN ZIELSPALTEN ZIELREIHEN
objects: Bogen mit falschem Raster (z. B. 7 Spalten statt 8, Teile zwischen den Reihen): Linien löschen, die
SPALTEN x REIHEN größten Objekte suchen und in Lesereihenfolge in ein sauberes Raster setzen.
retile: gesäuberten Bogen SPALTEN x REIHEN zellenweise in ein anderes Raster umsetzen (die ersten Zellen, z. B. 5x2 -> 8x1).

    .venv/bin/python scripts/sheet_clean.py pick EIN.png AUS.png SPALTEN REIHEN LISTE [MINFLÄCHE] [NAH] [KERN] [c|b]
pick: wie objects, aber die Auswahl bestimmt LISTE: alle Objekte ab MINFLÄCHE (Standard 900 Pixel) werden gesucht, nach
Reihen (Lücken in der Höhe) und darin von links nach rechts nummeriert und ausgegeben; LISTE = "all" oder Nummern mit
Komma in der Reihenfolge der Zielzellen (doppelt erlaubt, "-" = leere Zelle). NAH (Standard 0) = Teile, die höchstens so
viele Pixel neben einem größeren Objekt liegen, gehören dazu (Dampf über der Kanne, Briefe über dem Schlitten).
KERN (Standard 26) = Helligkeit, ab der ein Pixel zum Kern eines Objekts zählt: höher (z. B. 90) trennt Objekte, deren
Leuchthöfe sich berühren; der Hof geht an den nächsten Kern. c|b = in der Zelle mittig (Standard) oder unten bündig.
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


def _black_level(a: np.ndarray) -> None:
    """Dunkelgraue Felder (der Generator malt den Grund gern als #1c1c1c) auf reines Schwarz ziehen."""
    ai = a.astype(int)
    lum, lo = ai.max(axis=2), ai.min(axis=2)
    hist = np.bincount(lum.ravel(), minlength=256)[:70]
    mode = int(hist.argmax())
    if mode > 10 and hist[max(0, mode - 3):mode + 4].sum() > 0.2 * lum.size:
        a[(lum <= mode + 9) & (lum - lo < 14)] = 0
    a[a.max(axis=2) < 14] = 0


def _thin_lines(a: np.ndarray) -> None:
    """Dünne durchgehende Linien irgendwo im Bogen löschen, aber nur dort, wo ober- und unterhalb (bzw. links und
    rechts) Schwarz ist: ein Objekt, durch das die Linie läuft, bleibt heil."""
    lum = a.astype(int).max(axis=2)
    H, W = lum.shape
    lit = lum > 18
    g = 5
    for y in np.where(lit.mean(axis=1) > 0.5)[0]:
        up, dn = lum[max(0, y - g)], lum[min(H - 1, y + g)]
        a[y, (up < 18) & (dn < 18)] = 0
    for x in np.where(lit.mean(axis=0) > 0.5)[0]:
        le, ri = lum[:, max(0, x - g)], lum[:, min(W - 1, x + g)]
        a[(le < 18) & (ri < 18), x] = 0


def _frames(a: np.ndarray, cols: int, rows: int) -> None:
    """Zierrahmen je Zelle entfernen: ein Teil, das fast die ganze Zelle umspannt, aber kaum Fläche hat."""
    H, W = a.shape[:2]
    for r in range(rows):
        for c in range(cols):
            y0, y1, x0, x1 = round(r * H / rows), round((r + 1) * H / rows), round(c * W / cols), round((c + 1) * W / cols)
            cell = a[y0:y1, x0:x1]
            _thin_lines(cell)
            lab, n = ndimage.label(cell.max(axis=2) > 18)
            for i, sl in enumerate(ndimage.find_objects(lab), start=1):
                h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if h > 0.78 * (y1 - y0) and w > 0.78 * (x1 - x0) and (lab[sl] == i).mean() < 0.3:
                    cell[lab == i] = 0
            # Rahmenreste (blass, in Stücken): liegt im Randstreifen noch etwas, bleibt nur das Feld um die hellen Teile
            lum = cell.astype(int).max(axis=2)
            by, bx = max(2, int(0.07 * (y1 - y0))), max(2, int(0.07 * (x1 - x0)))
            edge = np.ones_like(lum, dtype=bool)
            edge[by:-by, bx:-bx] = False
            if (lum[edge] > 18).mean() > 0.002:
                ys, xs = np.where(ndimage.binary_opening(lum > 70, iterations=2))
                if len(ys):
                    my, mx = int(0.05 * (y1 - y0)), int(0.05 * (x1 - x0))
                    keep = np.zeros_like(edge)
                    keep[max(0, ys.min() - my):ys.max() + my + 1, max(0, xs.min() - mx):xs.max() + mx + 1] = True
                    cell[~keep] = 0


def objects(src: str, dst: str, cols: int, rows: int) -> None:
    a = _load(src)
    _black_level(a)
    for _ in range(2):
        _thin_lines(a)
    m = ndimage.binary_closing(a.max(axis=2) > 26, iterations=2)
    lab, n = ndimage.label(m)
    sls = ndimage.find_objects(lab)
    area = ndimage.sum(m, lab, index=np.arange(1, n + 1))
    best = list(np.argsort(area)[::-1][:cols * rows])
    if len(best) < cols * rows:
        raise SystemExit(f"{src}: nur {len(best)} Objekte gefunden, erwartet {cols * rows}")
    # zwei übereinander verschmolzene Objekte (Leuchtsaum berührt sich) an der dünnsten Stelle trennen
    hs = sorted(sls[i][0].stop - sls[i][0].start for i in best)
    med = hs[len(hs) // 2]
    for i in list(best):
        sl = sls[i]
        h = sl[0].stop - sl[0].start
        if h > 1.6 * med:
            rows_lit = (lab[sl] == i + 1).sum(axis=1)
            cut = sl[0].start + int(h * 0.3) + int(np.argmin(rows_lit[int(h * 0.3):int(h * 0.7)]))
            n += 1
            lab[cut:sl[0].stop, sl[1]][lab[cut:sl[0].stop, sl[1]] == i + 1] = n
            lab[cut - 1:cut + 2, sl[1]] = 0
            sls = ndimage.find_objects(lab)
            best.remove(min(best, key=lambda k: area[k]))
            best.append(n - 1)
    best = sorted(best, key=lambda i: (sls[i][0].start + sls[i][0].stop) / 2)
    order = []
    for r in range(rows):                                # je Reihe die nächsten SPALTEN Objekte von oben, dann nach x
        order += sorted(best[r * cols:(r + 1) * cols], key=lambda i: sls[i][1].start)
    cw = max(sls[i][1].stop - sls[i][1].start for i in order) + 16
    ch = max(sls[i][0].stop - sls[i][0].start for i in order) + 16
    out = np.zeros((rows * ch, cols * cw, 3), dtype=np.uint8)
    for k, i in enumerate(order):
        sl = sls[i]
        box = a[sl].copy()
        box[ndimage.binary_dilation(lab[sl] == i + 1, iterations=6) == 0] = 0
        oy, ox = k // cols * ch + (ch - box.shape[0]) // 2, k % cols * cw + (cw - box.shape[1]) // 2
        out[oy:oy + box.shape[0], ox:ox + box.shape[1]] = box
    _save(dst, out)
    print(f"Objekte {dst}: {cols}x{rows} à {cw}x{ch}")


def _long_lines(a: np.ndarray, min_len: int = 120) -> None:
    """Rasterlinien, die nicht durchlaufen (je Reihe andere Spalten): dünne, lange, gerade Stücke löschen."""
    m = a.max(axis=2) > 14
    thin = m & ~ndimage.binary_opening(m, structure=np.ones((7, 7), dtype=bool))
    vert = ndimage.binary_opening(thin, structure=np.ones((min_len, 1), dtype=bool))
    horiz = ndimage.binary_opening(thin, structure=np.ones((1, min_len), dtype=bool))
    a[ndimage.binary_dilation(vert | horiz, structure=np.ones((3, 3), dtype=bool), iterations=2) & thin] = 0


def pick(src: str, dst: str, cols: int, rows: int, want: str, min_area: int = 900, near: int = 0, core_thr: int = 26,
         align: str = "c") -> None:
    a = _load(src)
    _black_level(a)
    for _ in range(2):
        _thin_lines(a)
    _long_lines(a)
    lum = a.max(axis=2)
    m = ndimage.binary_closing(lum > 26, iterations=2)
    core = ndimage.binary_closing(lum > core_thr, iterations=2) if core_thr > 26 else m
    grow = ndimage.binary_dilation(core, iterations=near) if near > 0 else core     # nahe Teile hängen am Objekt
    clab, n = ndimage.label(grow)
    if core_thr > 26:                                    # Leuchthöfe: jedes helle Pixel gehört zum nächsten Kern
        dist, (iy, ix) = ndimage.distance_transform_edt(clab == 0, return_indices=True)
        lab = np.where(m & (dist <= 40), clab[iy, ix], 0)
    else:
        lab = np.where(m, clab, 0)
    sls = ndimage.find_objects(lab)
    area = ndimage.sum(m, lab, index=np.arange(1, n + 1))
    objs = [i for i in range(n) if sls[i] is not None and area[i] >= min_area]
    objs.sort(key=lambda i: (sls[i][0].start + sls[i][0].stop) / 2)
    hs = sorted(sls[i][0].stop - sls[i][0].start for i in objs)
    med = hs[len(hs) // 2] if hs else 1
    lines: list[list[int]] = []
    for i in objs:                                       # Reihen: neue Reihe, wenn die Mitte deutlich tiefer liegt
        cy = (sls[i][0].start + sls[i][0].stop) / 2
        if lines and cy - np.mean([(sls[k][0].start + sls[k][0].stop) / 2 for k in lines[-1]]) < 0.5 * med:
            lines[-1].append(i)
        else:
            lines.append([i])
    order = []
    for ln in lines:
        order += sorted(ln, key=lambda i: sls[i][1].start)
    print(f"{src}: {len(order)} Objekte in Reihen zu {[len(ln) for ln in lines]}")
    if want == "all":
        sel = list(range(len(order)))
    else:
        sel = [None if v.strip() == "-" else int(v) for v in want.split(",")]
    used = [order[k] for k in sel if k is not None]
    cw = max(sls[i][1].stop - sls[i][1].start for i in used) + 16
    ch = max(sls[i][0].stop - sls[i][0].start for i in used) + 16
    out = np.zeros((rows * ch, cols * cw, 3), dtype=np.uint8)
    for k, idx in enumerate(sel[:cols * rows]):
        if idx is None:
            continue
        i = order[idx]
        sl = sls[i]
        box = a[sl].copy()
        box[ndimage.binary_dilation(lab[sl] == i + 1, iterations=3 if core_thr > 26 else 6) == 0] = 0
        oy = k // cols * ch + ((ch - box.shape[0]) - 8 if align == "b" else (ch - box.shape[0]) // 2)
        ox = k % cols * cw + (cw - box.shape[1]) // 2
        out[oy:oy + box.shape[0], ox:ox + box.shape[1]] = box
    _save(dst, out)
    print(f"Auswahl {dst}: {cols}x{rows} à {cw}x{ch}")


def retile(src: str, dst: str, cols: int, rows: int, ocols: int, orows: int) -> None:
    a = _load(src)
    H, W = a.shape[:2]
    cw, ch = W // cols, H // rows
    out = np.zeros((orows * ch, ocols * cw, 3), dtype=np.uint8)
    for k in range(min(cols * rows, ocols * orows)):
        out[k // ocols * ch:(k // ocols + 1) * ch, k % ocols * cw:(k % ocols + 1) * cw] = \
            a[k // cols * ch:(k // cols + 1) * ch, k % cols * cw:(k % cols + 1) * cw]
    _save(dst, out)
    print(f"Raster {dst}: {cols}x{rows} -> {ocols}x{orows}")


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
    _black_level(a)
    _thin_lines(a)
    lum = a.astype(int).max(axis=2)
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
    _frames(a, cols, rows)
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
    elif sys.argv[1] == "objects":
        objects(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif sys.argv[1] == "pick":
        pick(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6],
             int(sys.argv[7]) if len(sys.argv) > 7 else 900, int(sys.argv[8]) if len(sys.argv) > 8 else 0,
             int(sys.argv[9]) if len(sys.argv) > 9 else 26, sys.argv[10] if len(sys.argv) > 10 else "c")
    elif sys.argv[1] == "retile":
        retile(sys.argv[2], sys.argv[3], *[int(v) for v in sys.argv[4:8]])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
