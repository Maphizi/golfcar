#!/usr/bin/env python3
"""Bögen der Crew (Regenbogenland, Runde 2) aus den Rohbildern des Bots bauen. Nur zum Erzeugen, braucht scipy.

    .venv/bin/python scripts/crew_assets.py            Bögen + Casino-Bogen
    .venv/bin/python scripts/crew_assets.py --slots    nur den Casino-Bogen aus dem vorhandenen crew_heads.png

Rohbilder je Mitglied (id aus config/crew.toml): assets/rainbow/raw/crew_<id>_heads.png und crew_<id>_body.png, jeweils
vier Bilder nebeneinander auf Schwarz (Reihenfolge siehe visualizers/engine/crew.py); die Figuren werden als
zusammenhängende Flächen gesucht (kein festes Raster), Köpfe unter dem Hals weich abgeschnitten. Ergebnis:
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
import tomllib
from pathlib import Path

import numpy as np
import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy import ndimage  # noqa: E402
from trip_assets import punch_holes  # noqa: E402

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


def _mask(a: np.ndarray) -> np.ndarray:
    """Alles, was nicht Schwarz ist, Lücken gefüllt; dünne Trennlinien des Generators (senkrecht oder waagerecht über
    mehr als ein Drittel des Bogens) fallen vorher weg, sonst hängen zwei Figuren daran zusammen."""
    m = ndimage.binary_closing(a.max(axis=2) > 8, iterations=3)
    H, W = m.shape
    for st, axis, full in ((np.ones((1, 9), dtype=bool), 0, H), (np.ones((9, 1), dtype=bool), 1, W)):
        thin = m & ~ndimage.binary_opening(m, structure=st)
        lab, _ = ndimage.label(thin)
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            if sl[axis].stop - sl[axis].start > 0.35 * full:
                m[sl] &= lab[sl] != i
    full = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(full & ~m)                # eingeschlossenes Schwarz: kleine Flächen (Pupillen, Haar) bleiben
    if n:                                            # gefüllt, große sind Hintergrund (zwischen Hals und Feldrand)
        area = ndimage.sum(full, lab, index=np.arange(1, n + 1))
        full &= ~np.isin(lab, 1 + np.where(area >= 2500)[0])
    return full


def _split(m: np.ndarray) -> list[np.ndarray] | None:
    """Die COLS Figuren eines Bogens als Masken, von links nach rechts. Statt den Bogen in gleiche Viertel zu teilen
    (schnitt jubelnden Figuren die Fäuste ab, die Reste landeten in der Nachbarzelle) werden die größten
    zusammenhängenden Flächen gesucht; lose Teile (Schweif, Konfetti) gehen an die nächste Figur, dünne Störlinien fallen weg."""
    lab, n = ndimage.label(m)
    if n < COLS:
        return None
    idx = np.arange(1, n + 1)
    area = ndimage.sum(m, lab, index=idx)
    order = np.argsort(area)[::-1]
    main = [int(idx[k]) for k in order[:COLS]]
    if area[order[COLS - 1]] < 0.15 * area[order[0]]:
        return None                                  # zwei Figuren berühren sich: besser das alte Raster
    boxes = ndimage.find_objects(lab)
    main.sort(key=lambda i: (boxes[i - 1][1].start + boxes[i - 1][1].stop) / 2)
    masks = [lab == i for i in main]
    for k in order[COLS:]:
        i = int(idx[k])
        ys, xs = boxes[i - 1]
        if area[k] < 200 or min(ys.stop - ys.start, xs.stop - xs.start) < 8:
            continue
        best, gap = -1, 36.0                         # Abstand der Hüllrechtecke in Pixeln
        for j, mi in enumerate(main):
            by, bx = boxes[mi - 1]
            dx = max(0, xs.start - bx.stop, bx.start - xs.stop)
            dy = max(0, ys.start - by.stop, by.start - ys.stop)
            d = float(np.hypot(dx, dy))
            if d < gap:
                best, gap = j, d
        if best >= 0:
            masks[best] |= lab == i
    return masks


def _trim_halo(rgb: np.ndarray, m: np.ndarray, dark: int, reach: int) -> np.ndarray:
    """Dunklen Leuchthof am Rand der Silhouette wegnehmen: fast schwarze Pixel, die am Hintergrund hängen und höchstens
    reach Pixel tief in der Figur liegen. Dunkles im Inneren (Haar, Schatten) bleibt."""
    lum = rgb.max(axis=2)
    cand = (m & (lum < dark) & (ndimage.distance_transform_edt(m) <= reach)) | ~m
    lab, _ = ndimage.label(cand)
    ids = np.unique(lab[~m])
    return m & ~np.isin(lab, ids[ids > 0])


def _bleed(rgb: np.ndarray, alpha: np.ndarray) -> None:
    """Farbe der Figur in die durchsichtige Umgebung ziehen (an Ort und Stelle): beim Verkleinern und beim Filtern der
    Textur mischt sich sonst das Schwarz des Hintergrunds in den Rand = dunkle Kontur um jede Figur."""
    solid = alpha >= 200
    if not solid.any():
        return
    dist, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
    near = ~solid & (dist <= 24)                     # nur ein Saum: weiter draußen bleibt Schwarz (kleinere PNG-Datei)
    rgb[near] = rgb[iy[near], ix[near]]
    rgb[~solid & ~near] = 0


def _neck_cut(alpha: np.ndarray) -> np.ndarray:
    """Büste -> Kopf: unterhalb des Halses weich ausblenden (die Rohbilder enden unten mit einer harten Kante quer durch
    Pullover oder Hemd). Hals = schmalste Zeile der Silhouette in der unteren Hälfte; ohne erkennbaren Hals (Kapuze)
    bleibt der Kopf bis 82 % der Höhe. Die Schnittlinie hängt in der Mitte durch (Bogen), der Rand läuft weich aus."""
    H, W = alpha.shape
    solid = alpha > 96
    w = solid.sum(axis=1).astype(np.float32)
    w = np.convolve(w, np.ones(9, dtype=np.float32) / 9.0, mode="same")
    wmax = float(w[:int(H * 0.6)].max())
    y0, y1 = int(H * 0.5), int(H * 0.93)
    yn = y0 + int(np.argmin(w[y0:y1]))
    if w[yn] < 0.8 * wmax and yn < y1 - 2:
        cut = yn + 0.035 * H
    else:
        cut = 0.82 * H
    row = np.where(solid[min(H - 1, int(cut))])[0]
    cx, hw = ((row.min() + row.max()) / 2.0, max(8.0, (row.max() - row.min()) / 2.0)) if len(row) else (W / 2.0, W / 2.0)
    u = np.clip((np.arange(W, dtype=np.float32) - cx) / hw, -1.0, 1.0)
    line = cut + 0.05 * H * (1.0 - u * u)            # Bogen: in der Mitte tiefer
    fade = max(4.0, 0.06 * H)
    yy = np.arange(H, dtype=np.float32)[:, None]
    k = np.clip((line[None, :] + fade - yy) / fade, 0.0, 1.0)
    k = k * k * (3.0 - 2.0 * k)
    return (alpha.astype(np.float32) * k).astype(np.uint8)


def _cells(path: Path, heads: bool) -> list[pygame.Surface | None]:
    """Vier freigestellte, auf den Inhalt beschnittene Figuren aus einem 4x1-Bogen."""
    a = pygame.surfarray.array3d(pygame.image.load(str(path))).transpose(1, 0, 2).copy()
    H, W = a.shape[:2]
    masks = _split(_mask(a))
    feather = None
    if masks is None:
        # Die Bilder füllen ihre Felder ganz (Haar und Pullover stoßen an die Nachbarn): jedes Viertel für sich, darin
        # die größte Fläche; die am Feldrand abgeschnittene Kante läuft weich aus
        print(f"  {path.name}: Figuren berühren sich, nehme die {COLS} Felder einzeln")
        masks = []
        feather = np.ones((H, W), dtype=np.float32)
        for c in range(COLS):
            x0, x1 = int(c * W / COLS), int((c + 1) * W / COLS)
            sub = _mask(a[:, x0:x1])
            lab, n = ndimage.label(sub)
            mk = np.zeros((H, W), dtype=bool)
            if n:
                big = 1 + int(np.argmax(ndimage.sum(sub, lab, index=np.arange(1, n + 1))))
                mk[:, x0:x1] = lab == big
            masks.append(mk)
            xs = np.arange(x1 - x0, dtype=np.float32)
            feather[:, x0:x1] = np.clip(np.minimum(xs, x1 - x0 - 1 - xs) / 16.0, 0.0, 1.0)[None, :]
    out = []
    for mk in masks:
        ys, xs = np.where(mk)
        if len(ys) < 200:
            out.append(None)
            continue
        y0, y1 = max(0, ys.min() - 4), min(H, ys.max() + 5)
        x0, x1 = max(0, xs.min() - 4), min(W, xs.max() + 5)
        rgb = a[y0:y1, x0:x1].copy()
        m = _trim_halo(rgb, mk[y0:y1, x0:x1], 16 if heads else 28, 10 if heads else 16)
        m = ndimage.binary_erosion(ndimage.binary_opening(m, iterations=1), iterations=1)
        soft = np.clip(ndimage.gaussian_filter(m.astype(np.float32), 0.8), 0.0, 1.0)
        if feather is not None:
            soft *= feather[y0:y1, x0:x1]
        alpha = (soft * 255).astype(np.uint8)
        if heads:
            alpha = _neck_cut(alpha)                 # kein punch_holes: schwarzes Haar und dunkle Kleidung blieben löchrig
        else:
            alpha = punch_holes(rgb, alpha, min_area=60)     # Lücke zwischen Arm und Körper wieder durchsichtig
        _bleed(rgb, alpha)
        ys, xs = np.where(alpha > 16)
        if len(ys) < 200:
            out.append(None)
            continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out.append(_rgba(rgb[y0:y1, x0:x1], alpha[y0:y1, x0:x1]))
    return out


def _scale(surf: pygame.Surface, w: int, h: int, pad: int = 4) -> float:
    return min((w - pad) / surf.get_width(), (h - pad) / surf.get_height())


def _scaled(surf: pygame.Surface, sc: float) -> pygame.Surface:
    return pygame.transform.smoothscale(surf, (max(1, int(surf.get_width() * sc)), max(1, int(surf.get_height() * sc))))


def _fit(surf: pygame.Surface, w: int, h: int, pad: int = 4) -> pygame.Surface:
    return _scaled(surf, _scale(surf, w, h, pad))


def _paste(dst: pygame.Surface, s: pygame.Surface, pos: tuple[int, int]) -> None:
    """Kopiert Farbe UND Alpha (blit würde auf durchsichtigem Grund mischen und den Rand abdunkeln)."""
    dst.blit(s, pos, special_flags=pygame.BLEND_RGBA_MAX)


def _body_row(body: pygame.Surface, row: int, bp: Path) -> None:
    cells = _cells(bp, False)
    pair = [s for s in cells[:2] if s is not None]          # winken und jubeln wechseln im Takt: gleicher Maßstab
    sc2 = min(_scale(s, BW, BH) for s in pair) if pair else 1.0
    for c, s in enumerate(cells):
        if s is not None:
            s = _scaled(s, sc2) if c < 2 else _fit(s, BW, BH)
            _paste(body, s, (c * BW + (BW - s.get_width()) // 2, row * BH + BH - s.get_height() - 2))


def bodies(entries: list[dict], raw_dir: Path, out: Path) -> bool:
    """Nur der Körperbogen eines anderen Themas (--bodies ROHORDNER ZIEL; Weihnachten: die Crew im Kostüm aus
    assets/xmas/raw/crew_<id>_body.png -> assets/xmas/crew_body.png). Gleiche vier Posen, gleiche Zellen."""
    global RAW
    keep, RAW = RAW, raw_dir
    try:
        body = pygame.Surface((COLS * BW, len(entries) * BH), pygame.SRCALPHA)
        found = 0
        for row, e in enumerate(entries):
            bp = _raw(f"crew_{e.get('id', row + 1)}_body")
            if bp:
                found += 1
                _body_row(body, row, bp)
    finally:
        RAW = keep
    if not found:
        print(f"  keine Körperbilder der Crew in {raw_dir}")
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(body, str(out))
    print(f"Crew {out}: {found} von {len(entries)} Figuren, {COLS} Posen à {BW}x{BH}")
    return True


def build(entries: list[dict]) -> bool:
    rows = len(entries)
    heads = pygame.Surface((COLS * HEAD, rows * HEAD), pygame.SRCALPHA)
    body = pygame.Surface((COLS * BW, rows * BH), pygame.SRCALPHA)
    found = False
    for row, e in enumerate(entries):
        i = e.get("id", row + 1)
        hp, bp = _raw(f"crew_{i}_heads"), _raw(f"crew_{i}_body")
        if hp:
            found = True
            cells = _cells(hp, True)
            # ein Maßstab für alle vier Ausdrücke, Scheitel auf gleicher Höhe: der Kopf springt beim Wechsel nicht
            ok = [s for s in cells if s is not None]
            if ok:
                sc = min(_scale(s, HEAD, HEAD) for s in ok)
                top = (HEAD - max(int(s.get_height() * sc) for s in ok)) // 2
                for c, s in enumerate(cells):
                    if s is not None:
                        s = _scaled(s, sc)
                        _paste(heads, s, (c * HEAD + (HEAD - s.get_width()) // 2, row * HEAD + top))
        if bp:
            found = True
            _body_row(body, row, bp)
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
    if "--bodies" in sys.argv:
        i = sys.argv.index("--bodies")
        return 0 if bodies(entries, ROOT / sys.argv[i + 1], ROOT / sys.argv[i + 2]) else 1
    if "--slots" not in sys.argv:
        build(entries)
    slots(entries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
