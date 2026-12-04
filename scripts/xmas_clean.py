#!/usr/bin/env python3
"""Rohbilder des Themas WEIHNACHTEN vorbereiten, die der Generator NICHT auf Schwarz geliefert hat (nur zum Erzeugen,
braucht scipy; aufgerufen von scripts/xmas_assets.sh). Ergebnis ist jeweils ein Bild auf reinem Schwarz, das
`sheet_clean.py pick` und `trip_assets.py cut/slice` wie gewohnt weiterverarbeiten.

    .venv/bin/python scripts/xmas_clean.py rider    EIN.png AUS.png   Gespann vor Nachtblau: Blau/Weiß vom Rand her weg
    .venv/bin/python scripts/xmas_clean.py flyers   EIN.png AUS.png   Flieger in blauen Kästen auf Weiß: Kästen und Stege weg
    .venv/bin/python scripts/xmas_clean.py costumes EIN.png AUS.png   Kostümteile auf Weiß (teils mit Kerze und Schnee)
    .venv/bin/python scripts/xmas_clean.py santa    EIN.png AUS.png SPALTEN REIHEN   Köpfe: Kerzen/Lichter hinter der Figur weg
    .venv/bin/python scripts/xmas_clean.py still    EIN.png AUS.png SPALTEN N       ein Objekt N-mal nebeneinander (Ersatzbogen)
    .venv/bin/python scripts/xmas_clean.py bits     EIN.png AUS.png   Gebäck 8x4 mit Rasterlinien -> 8x2 auf Schwarz (Kipferl und
                                                                      Schneekristall aus ihren Kästen mit Kerze/Lichtern gelöst)
    .venv/bin/python scripts/xmas_clean.py things   EIN.png AUS.png   Kaminzimmer: Rentier aus dem Fensterrahmen, Schlitten am
                                                                      Nachthimmel als Silhouette auf Schwarz
    .venv/bin/python scripts/xmas_clean.py hero     EIN.png AUS.png   Schlitten im Galopp: 2x4 Szenenbilder (Dorf, Schnee, Mond)
                                                                      -> acht Gespanne in einer Reihe auf Schwarz
    .venv/bin/python scripts/xmas_clean.py badge    EIN.png AUS.png   Missionslogo vor unscharfem Zimmer -> nur das scharfe Abzeichen
    .venv/bin/python scripts/xmas_clean.py driver   SZENE.png KÖPFE.png AUS.png   vorläufiges Fahrerbild: Weihnachtsmann (Zelle 0
                                                                      des fertigen Kopfbogens) vor der Werkstatt, 1024x1024
    .venv/bin/python scripts/xmas_clean.py stack    AUS.png EIN[:ANTEIL] ...     Bilder auf gleiche Breite bringen und
                                                                      untereinander setzen (ANTEIL = nur der obere Teil, z. B. 0.5)
    .venv/bin/python scripts/xmas_clean.py black    EIN.png AUS.png x0,y0,x1,y1 [...]   Rechtecke schwärzen (zwei
                                                                      zusammengewachsene Objekte trennen)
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


def _flood(seed: np.ndarray, passable: np.ndarray) -> np.ndarray:
    """Alle `passable`-Pixel, die mit einem `seed`-Pixel zusammenhängen."""
    lab, n = ndimage.label(passable)
    hit = np.unique(lab[seed & passable])
    return np.isin(lab, hit[hit > 0])


def _border(shape, w: int = 2) -> np.ndarray:
    b = np.zeros(shape, dtype=bool)
    b[:w], b[-w:], b[:, :w], b[:, -w:] = True, True, True, True
    return b


def rider(src: str, dst: str) -> None:
    """Vier Zellen in der unteren Bildhälfte, Gespann (braun, rot, gold) vor Nachtblau mit Schnee. Hintergrund = alles
    Bläuliche/Neutrale, das vom Zellenrand her erreichbar ist; die untere Kante (Schlitten) ist kein Rand."""
    a = _load(src)
    ai = a.astype(int)
    r, g, b = ai[..., 0], ai[..., 1], ai[..., 2]
    lum = ai.max(axis=2)
    rows = np.where((lum > 20).mean(axis=1) > 0.1)[0]
    y0 = int(rows[0])
    H, W = lum.shape
    out = np.zeros_like(a)
    cw = W // 4
    for c in range(4):
        x0, x1 = c * cw, (c + 1) * cw
        rr, gg, bb, ll = r[y0:, x0:x1], g[y0:, x0:x1], b[y0:, x0:x1], lum[y0:, x0:x1]
        warm = (rr > bb + 10) & (ll > 34)                               # Fell, Geschirr, Schlitten, Lichter, rote Nase
        bgable = ~ndimage.binary_closing(warm, iterations=2)
        seed = np.zeros_like(bgable)
        seed[:3], seed[:, :3], seed[:, -3:] = True, True, True          # oben, links, rechts (unten sitzt der Schlitten)
        seed |= ndimage.binary_opening((bb > rr + 18) & (ll > 40), iterations=2)   # Nachtblau, auch zwischen den Tieren
        bg = _flood(seed, bgable)
        fg = ~bg
        fg = ndimage.binary_opening(fg, iterations=1)
        lab, n = ndimage.label(fg)
        if n:
            area = ndimage.sum(fg, lab, index=np.arange(1, n + 1))
            fg = np.isin(lab, 1 + np.where(area > 0.02 * area.max())[0])   # Krümel weg, Nase und Gespann bleiben
        fg = ndimage.binary_erosion(fg, iterations=1)
        cell = a[y0:, x0:x1].copy()
        cell[~fg] = 0
        cell[fg & (cell.max(axis=2) < 6)] = 6                           # reines Schwarz in der Figur bleibt deckend
        out[y0:, x0:x1] = cell
    _save(dst, out[y0:])
    print(f"Gespann {dst}: 4 Zellen à {cw}x{H - y0}")


def flyers(src: str, dst: str) -> None:
    """Objekte in blaugrauen Kästen, dazwischen weiße Stege. Kastengrund = bläulich (B deutlich über R) und vom
    Kastenrand her erreichbar; Stege = das weiße Netz, das den Bildrand berührt."""
    a = _load(src)
    ai = a.astype(int)
    r, g, b = ai[..., 0], ai[..., 1], ai[..., 2]
    blue = (b - r > 22) & (b >= g - 4)
    smooth = ndimage.gaussian_gradient_magnitude(ai.sum(axis=2).astype(float), 1.0) < 26
    core = ndimage.binary_opening(blue & smooth & (b - r > 30), iterations=3)   # sicher Kastengrund: große ruhige Flächen
    bg = _flood(core, blue)
    rest = ~bg
    lab, n = ndimage.label(rest)
    H, W = rest.shape
    keep = np.zeros_like(rest)
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        m = lab[sl] == i
        fill = m.mean()
        touches = sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == H or sl[1].stop == W
        if touches or m.sum() < 500 or (max(h, w) > 0.4 * W and fill < 0.25) or (fill < 0.12):
            continue                                                    # Stege, Rahmen, Krümel
        keep[sl] |= m
    keep = ndimage.binary_fill_holes(keep)
    keep = ndimage.binary_erosion(keep, iterations=1)
    out = a.copy()
    out[~keep] = 0
    out[keep & (out.max(axis=2) < 6)] = 6
    _save(dst, out)
    print(f"Flieger {dst}: {ndimage.label(keep)[1]} Objekte")


def costumes(src: str, dst: str, cols: int = 6, rows: int = 4) -> None:
    """Kostümteile auf reinem Weiß, in manchen Zellen links eine Kerze und unten eine Schneewehe. Grund = fast reines
    Weiß, vom Bildrand her erreichbar (hellgraue Teile wie Kochmütze und Kappe bleiben so ganz); Schnee (bläulich) nur
    im unteren Viertel der Zelle, Kerzenschein nur im linken Viertel."""
    a = _load(src)
    ai = a.astype(int)
    r, g, b = ai[..., 0], ai[..., 1], ai[..., 2]
    lo, hi = ai.min(axis=2), ai.max(axis=2)
    grad = ndimage.gaussian_gradient_magnitude(ai.sum(axis=2).astype(float), 1.2)
    H, W = lo.shape
    passable = (lo > 228) & (grad < 30)
    low = np.zeros_like(passable)
    left = np.zeros_like(passable)
    for rr in range(rows):
        for c in range(cols):
            y0, y1, x0, x1 = round(rr * H / rows), round((rr + 1) * H / rows), round(c * W / cols), round((c + 1) * W / cols)
            low[y1 - int(0.27 * (y1 - y0)):y1, x0:x1] = True
            left[y0:y1, x0:x0 + int(0.24 * (x1 - x0))] = True
    passable |= low & (b - r > 8) & (lo > 140) & (hi > 185)             # Schneewehe
    passable |= left & (r > 215) & (g > 170) & (lo > 110)               # Kerzenschein und Kerze
    passable |= low & left & (lo > 120)
    bg = _flood(_border(passable.shape, 3), passable)
    fg = ndimage.binary_fill_holes(~ndimage.binary_dilation(bg, iterations=1))
    fg = ndimage.binary_opening(fg, iterations=2)
    lab, n = ndimage.label(fg)
    keep = np.zeros_like(fg)
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = lab[sl] == i
        if m.sum() < 1200:
            continue
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if left[sl].mean() > 0.6 and w < 70:                            # Kerzenrest am linken Zellenrand
            continue
        keep[sl] |= m
    # eingeschlossenes reines Weiß in einem farbigen Rahmen ist Hintergrund (Loch im Heiligenschein, Gläser der
    # Sternenbrille); helle Stellen in hellen Teilen (Kochmütze, Kappe) haben keinen farbigen Rand und bleiben
    sat = a.astype(int).max(axis=2) - lo
    wl, wn = ndimage.label(keep & (lo > 236))
    for i, sl in enumerate(ndimage.find_objects(wl), start=1):
        m = wl[sl] == i
        if m.sum() < 500:
            continue
        g = (slice(max(0, sl[0].start - 4), sl[0].stop + 4), slice(max(0, sl[1].start - 4), sl[1].stop + 4))
        mm = wl[g] == i
        ring = ndimage.binary_dilation(mm, iterations=4) & ~ndimage.binary_dilation(mm, iterations=1)
        if ring.any() and (sat[g][ring] > 60).mean() > 0.6:
            keep[g] &= ~ndimage.binary_dilation(mm, iterations=1)
    out = a.copy()
    out[~keep] = 0
    out[keep & (out.max(axis=2) < 6)] = 6
    _save(dst, out)
    print(f"Kostüme {dst}: {ndimage.label(keep)[1]} Teile")


def santa(src: str, dst: str, cols: int, rows: int) -> None:
    """Köpfe füllen ihre Zellen; in manchen Zellen stehen am linken Rand Kerze, Baum und Lichtpunkte dahinter. Nur im
    linken Viertel der Zelle: was dort weder Weiß (Pelz, Bart) noch Rot (Mütze, Mantel) noch Haut ist und vom linken
    Rand her erreichbar, wird Schwarz. Saubere Zellen bleiben unverändert."""
    a = _load(src)
    ai = a.astype(int)
    r, g, b = ai[..., 0], ai[..., 1], ai[..., 2]
    hi, lo = ai.max(axis=2), ai.min(axis=2)
    white = (lo > 120) & (hi - lo < 70)
    red = (r > 60) & (r > 1.7 * g) & (r > 1.5 * b)
    skin = (r > 150) & (g > 90) & (b > 70) & (r > g + 15) & (g >= b - 12) & (g < 0.8 * r)
    fig = ndimage.binary_closing(white | red | skin, iterations=3)
    H, W = hi.shape
    out = a.copy()
    done = 0
    for rr in range(rows):
        for c in range(cols):
            y0, y1, x0, x1 = round(rr * H / rows), round((rr + 1) * H / rows), round(c * W / cols), round((c + 1) * W / cols)
            xm = x0 + int(0.27 * (x1 - x0))
            if (hi[y0:y1, x0:x0 + 6] > 40).mean() < 0.08:               # linker Rand schwarz: nichts zu tun
                continue
            f = fig[y0:y1, x0:xm]
            seed = np.zeros_like(f)
            seed[:, :2] = True
            seed[:2] = True
            bg = _flood(seed, ~f)
            bg = ndimage.binary_dilation(bg, iterations=2) & ~ndimage.binary_erosion(f, iterations=2)
            cell = out[y0:y1, x0:xm]
            cell[bg] = 0
            whole = out[y0:y1, x0:x1]
            lab, n = ndimage.label(whole.max(axis=2) > 12)
            if n > 1:                                                   # Flammen- und Zweigreste: nur die Figur bleibt
                area = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
                whole[~np.isin(lab, 1 + np.where(area > 0.2 * area.max())[0])] = 0
            done += 1
    _save(dst, out)
    print(f"Köpfe {dst}: {cols}x{rows}, {done} Zellen gesäubert")


def still(src: str, dst: str, cols: int, n: int) -> None:
    """Ersatzbogen: Zelle N (von SPALTEN in einer Reihe... beliebig vielen Reihen) achtmal nebeneinander."""
    a = _load(src)
    H, W = a.shape[:2]
    cw = W // cols
    rows = max(1, round(H / cw)) if H >= cw else 1
    ch = H // rows
    cell = a[(n // cols) * ch:(n // cols + 1) * ch, (n % cols) * cw:(n % cols + 1) * cw]
    _save(dst, np.concatenate([cell] * 8, axis=1))
    print(f"Ersatz {dst}: Zelle {n} achtmal")


def _largest(mask: np.ndarray, erode: int = 0) -> np.ndarray:
    """Größte zusammenhängende Fläche der Maske (optional erst nach Erosion bestimmt, damit dünne Brücken nicht zählen)."""
    core = ndimage.binary_erosion(mask, iterations=erode) if erode else mask
    lab, n = ndimage.label(core)
    if n == 0:
        return np.zeros_like(mask)
    ar = ndimage.sum(core, lab, range(1, n + 1))
    keep = lab == (int(np.argmax(ar)) + 1)
    if erode:
        keep = ndimage.binary_dilation(keep, iterations=erode + 1) & mask
    return keep


def bits(src: str, dst: str) -> None:
    """Gebäck und Kleinkram: der Generator liefert 8 Spalten x 4 Reihen mit dünnen Rasterlinien, die Reihen 1-3 zeigen
    dreimal dieselben acht Teile, manche in einem Kasten mit Kerze, Lichterkette oder Bokeh. Ergebnis: 8x2 auf Schwarz,
    Reihe 0 wie geliefert, Reihe 1 = Reihe 2 des Rohbilds (dort ist das meiste sauber); im Kipferl- und im
    Schneekristall-Feld bleibt nur das größte helle Objekt."""
    a = _load(src)
    H, W = a.shape[:2]
    cw, ch, m = W // 8, H // 4, 4
    out = np.zeros((ch * 2, cw * 8, 3), dtype=np.uint8)
    for row, srow in ((0, 0), (1, 2)):
        for c in range(8):
            cell = a[srow * ch + m:(srow + 1) * ch - m, c * cw + m:(c + 1) * cw - m].copy()
            ci = cell.astype(int)
            r, g, b = ci[..., 0], ci[..., 1], ci[..., 2]
            lum = ci.max(axis=2)
            if row == 1 and c == 0:                                     # Vanillekipferl: cremefarben, Kerze und Lichter weg
                fg = (r > 150) & (g > 115) & (b > 70) & (r >= b)
                keep = _largest(fg, erode=3)
                keep = ndimage.binary_dilation(keep, iterations=2) & (lum > 70) & (r >= b - 6)
                cell[~keep] = 0
            elif row == 1 and c == 7:                                   # Schneekristall: hell, Bokeh-Punkte sind einzelne Flecken
                fg = lum > 140
                keep = _largest(ndimage.binary_closing(fg, iterations=2))
                keep = ndimage.binary_dilation(keep, iterations=2) & (lum > 95)
                cell[~keep] = 0
            else:
                cell[lum < 14] = 0
            out[row * ch + m:(row + 1) * ch - m, c * cw + m:(c + 1) * cw - m] = cell
    _save(dst, out)
    print(f"Gebäck {dst}: 8x2 à {cw}x{ch}")


def things(src: str, dst: str) -> None:
    """Figuren des Kaminzimmers (auf Schwarz, nur zwei Felder nicht): das Rentier steckt in einem Fensterrahmen mit
    Eisblumen -> Rahmen und Blau weg, nur das Tier bleibt; der Schlitten am Himmel ist eine schwarze Silhouette in einem
    nachtblauen Kasten -> Kasten weg, Silhouette in Schieferblau (reines Schwarz wäre beim Schneiden durchsichtig)."""
    a = _load(src)
    ai = a.astype(int)
    r, g, b = ai[..., 0], ai[..., 1], ai[..., 2]
    lum = ai.max(axis=2)
    blue = (b > r + 12) & (b > 35)
    lab, n = ndimage.label(blue)
    ar = ndimage.sum(blue, lab, range(1, n + 1))
    sl = ndimage.find_objects(lab)
    out = a.copy()
    done = []
    for i in np.argsort(ar)[::-1][:6]:
        if ar[i] < 12000:
            continue
        ys, xs = sl[i]
        comp = lab[ys, xs] == i + 1
        full = np.where(comp.sum(axis=0) > 0.8 * comp.shape[0])[0]      # Spalten, die der Kasten ganz füllt
        if len(full) < 40:
            continue
        x0, x1 = xs.start + int(full[0]), xs.start + int(full[-1]) + 1
        y0, y1 = ys.start, ys.stop
        box = (slice(y0, y1), slice(x0, x1))
        warm = ((r > b + 20) & (lum > 60))[box].mean()
        if warm > 0.1:                                                  # Rentier am Fenster: Rahmen ab, Eisblumen weg
            fr = 12
            inner = np.zeros_like(blue)
            inner[y0 + fr:y1 - fr, x0 + fr:x1 - fr] = True
            fg = inner & ~((b > r + 6) & (lum > 30)) & (lum > 24)
            keep = _largest(fg, erode=2)
            keep = ndimage.binary_fill_holes(ndimage.binary_closing(keep, iterations=3)) & inner
            pad = (slice(max(0, y0 - 6), y1 + 6), slice(max(0, x0 - 6), x1 + 6))
            cut = np.zeros_like(blue)
            cut[pad] = True
            out[cut & ~keep] = 0
            done.append("Rentier")
        elif np.median(lum[box]) < 100:                                 # Nachthimmel (dunkel): nur die Silhouette bleibt
            inner = np.zeros_like(blue)
            inner[y0 + 5:y1 - 5, x0 + 5:x1 - 5] = True
            sil = inner & (lum < 30)
            sil = ndimage.binary_opening(sil, iterations=1)
            soft = ndimage.gaussian_filter(sil.astype(float), 0.7)
            haze = np.clip(ndimage.gaussian_filter(sil.astype(float), 7.0) * 3.0, 0.0, 1.0)   # verbindet Schlitten und Tiere
            soft = np.maximum(soft, haze * 0.42)
            out[box] = 0
            out[inner] = (soft[inner][:, None] * np.array([92, 104, 150])).astype(np.uint8)
            done.append("Schlitten am Himmel")
    _save(dst, out)
    print(f"Kaminzimmer-Figuren {dst}: {', '.join(done) or 'nichts zu tun'}")


def hero(src: str, dst: str, cols: int = 2, rows: int = 4) -> None:
    """Der Schlitten kam zuerst nicht als Figurenbogen, sondern als acht kleine Szenen (Dorf im Schnee); die
    Nachlieferung steht auf Schwarz (2x4) und wird nur umgelegt. Für die Szenen: Gespann = die warmen
    Farbflächen (Fell braun, Schlitten und Mantel rot, Gold) plus der grüne Sack; die drei Rentiere und der Schlitten
    sind die vier größten Flächen. Fenster der Häuser dahinter (blassgelb) zählen außerhalb des Schlittens nicht; am
    Schlitten kommt das Weiße (Bart, Pelz) dazu, das von den Farbflächen umschlossen wird."""
    a = _load(src)
    ai = a.astype(int)
    r, g, b = ai[..., 0], ai[..., 1], ai[..., 2]
    lum, lo = ai.max(axis=2), ai.min(axis=2)
    H, W = lum.shape
    ch, cw, m = H // rows, W // cols, 3
    out = np.zeros((ch, cw * cols * rows, 3), dtype=np.uint8)
    k = 0
    if (lum < 12).mean() > 0.5:                      # Nachlieferung: Gespanne schon auf Schwarz, nur in eine Reihe legen
        for row in range(rows):
            for c in range(cols):
                cell = a[row * ch:(row + 1) * ch, c * cw:(c + 1) * cw].copy()
                cell[cell.max(axis=2) < 12] = 0
                out[:, k * cw:(k + 1) * cw] = cell
                k += 1
        _save(dst, out)
        print(f"Schlitten {dst}: {k} Phasen (auf Schwarz) in einer Reihe à {cw}x{ch}")
        return
    for row in range(rows):
        for c in range(cols):
            s = (slice(row * ch + m, (row + 1) * ch - m), slice(c * cw + m, (c + 1) * cw - m))
            rr, gg, bb, ll, lw = r[s], g[s], b[s], lum[s], lo[s]
            warm = (rr > bb + 22) & (rr > 80)
            green = (gg > rr + 12) & (gg > bb + 6) & (ll > 40)
            window = (rr > 185) & (gg > 0.7 * rr) & (bb > 70)            # Fensterlicht, Kerzen
            first = ndimage.binary_opening(warm | green, iterations=1)
            lab, n = ndimage.label(ndimage.binary_closing(first, iterations=3))
            ar = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
            sl = ndimage.find_objects(lab)
            bigs = [i for i in np.argsort(ar)[::-1][:6] if ar[i] > 2500 and sl[i][0].start < 0.8 * ch]
            if not bigs:
                k += 1
                continue
            sy, sx = sl[min(bigs, key=lambda i: sl[i][1].start)]        # der Schlitten steht links
            z = np.zeros_like(first)
            z[max(0, sy.start - 55):sy.stop + 4, max(0, sx.start - 12):sx.stop + 8] = True
            fg = first & (z | ~window)
            lab, n = ndimage.label(ndimage.binary_closing(fg, iterations=2))
            ar = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
            sl = ndimage.find_objects(lab)
            keep = np.zeros_like(fg)
            for i in range(n):
                yy, xx = sl[i]
                inz = z[yy, xx].all()
                if (ar[i] > 2500 and yy.start < 0.8 * ch) or (inz and ar[i] > 60):
                    keep |= lab == i + 1
            kz = ndimage.binary_closing(keep & z, iterations=7)
            kz |= ndimage.binary_dilation(keep & z, iterations=5) & (lw > 150) & z
            keep |= ndimage.binary_fill_holes(kz) & z
            keep = ndimage.binary_fill_holes(keep)
            cell = a[s].copy()
            cell[~keep] = 0
            out[m:ch - m, k * cw + m:(k + 1) * cw - m] = cell
            k += 1
    _save(dst, out)
    print(f"Schlitten {dst}: {k} Phasen in einer Reihe à {cw}x{ch}")


def badge(src: str, dst: str) -> None:
    """Das Abzeichen ist scharf, das Zimmer dahinter unscharf (Kaminfeuer, Lichterkette als Bokeh): scharf = viel feine
    Struktur. Größte scharfe Fläche, Löcher gefüllt, Rest schwarz."""
    a = _load(src)
    grey = a.astype(float).mean(axis=2)
    fine = np.abs(grey - ndimage.gaussian_filter(grey, 1.5))
    sharp = ndimage.gaussian_filter(fine, 4.0) > 2.2
    keep = _largest(ndimage.binary_closing(sharp, iterations=6))
    keep = ndimage.binary_fill_holes(keep)
    keep = ndimage.binary_erosion(keep, iterations=5)                   # der Weichzeichner oben macht die Maske zu breit
    edge = ndimage.gaussian_filter(keep.astype(float), 1.2)
    out = (a.astype(float) * edge[..., None]).astype(np.uint8)
    _save(dst, out)
    print(f"Abzeichen {dst}: {int(keep.sum())} px")


def driver(scene: str, heads: str, dst: str) -> None:
    """Vorläufiges Fahrerbild, solange der Generator keins geliefert hat: der Weihnachtsmann (Geste 0 des fertigen
    Kopfbogens, 8x4 Zellen, RGBA) groß vor dem Sessel der Werkstatt. Der Kopf ist dafür stark vergrößert (weich)."""
    bg = pygame.image.load(scene).convert()
    w, h = bg.get_size()
    side = h
    x0 = int(min(max(0.512 * w - side / 2, 0), w - side))
    out = pygame.transform.smoothscale(bg.subsurface((x0, 0, side, side)), (1024, 1024))
    veil = pygame.Surface((1024, 1024))
    veil.set_alpha(70)
    out.blit(veil, (0, 0))                                              # Hintergrund etwas zurücknehmen
    sheet = pygame.image.load(heads).convert_alpha()
    cw, ch = sheet.get_width() // 8, sheet.get_height() // 4
    head = pygame.transform.smoothscale(sheet.subsurface((0, 0, cw, ch)), (800, int(800 * ch / cw)))
    out.blit(head, (512 - 400, 1024 - head.get_height() + 30))
    pygame.image.save(out, dst)
    print(f"Fahrerbild (vorläufig) {dst}: 1024x1024")


def stack(dst: str, parts: list[str]) -> None:
    rows = []
    for p in parts:
        path, _, frac = p.partition(":")
        a = _load(path)
        if frac:
            a = a[:int(a.shape[0] * float(frac))]
        rows.append(a)
    w = max(a.shape[1] for a in rows)
    out = []
    for a in rows:
        if a.shape[1] != w:
            sf = pygame.image.frombuffer(np.ascontiguousarray(a).tobytes(), (a.shape[1], a.shape[0]), "RGB")
            sf = pygame.transform.smoothscale(sf, (w, int(a.shape[0] * w / a.shape[1])))
            a = pygame.surfarray.array3d(sf).transpose(1, 0, 2)
        out.append(a)
    _save(dst, np.concatenate(out, axis=0))
    print(f"Gestapelt {dst}: {len(out)} Bilder")


def black(src: str, dst: str, rects: list[str]) -> None:
    a = _load(src)
    for rc in rects:
        x0, y0, x1, y1 = (int(v) for v in rc.split(","))
        a[y0:y1, x0:x1] = 0
    _save(dst, a)
    print(f"Geschwärzt {dst}: {len(rects)} Rechteck(e)")


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    pygame.init()
    cmd = sys.argv[1]
    if cmd == "rider":
        rider(sys.argv[2], sys.argv[3])
    elif cmd == "flyers":
        flyers(sys.argv[2], sys.argv[3])
    elif cmd == "costumes":
        costumes(sys.argv[2], sys.argv[3], *[int(v) for v in sys.argv[4:6]])
    elif cmd == "santa":
        santa(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif cmd == "still":
        still(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif cmd == "badge":
        badge(sys.argv[2], sys.argv[3])
    elif cmd == "driver" and len(sys.argv) > 4:
        pygame.display.set_mode((8, 8))
        driver(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "stack":
        stack(sys.argv[2], sys.argv[3:])
    elif cmd == "hero":
        hero(sys.argv[2], sys.argv[3])
    elif cmd == "bits":
        bits(sys.argv[2], sys.argv[3])
    elif cmd == "things":
        things(sys.argv[2], sys.argv[3])
    elif cmd == "black":
        black(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
