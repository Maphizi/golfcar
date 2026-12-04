#!/usr/bin/env python3
"""Platzhalter-Bilder für das Thema REGENBOGENLAND, nur zum Testen der Szenen, solange die Bilder des Bots fehlen.

    SDL_VIDEODRIVER=dummy .venv/bin/python scripts/rainbow_placeholders.py [--force]
Schreibt nach assets/rainbow/ (und assets/slots/candy_*.png, assets/taxi/rainbow/) einfache Formen in denselben Formaten,
die scripts/rainbow_assets.sh liefert. Vorhandene Dateien bleiben (ohne --force). NICHT committen.
"""
from __future__ import annotations

import colorsys
import math
import sys
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "rainbow"
FORCE = "--force" in sys.argv


def hue(i: int, n: int, s: float = 0.75, v: float = 1.0):
    r, g, b = colorsys.hsv_to_rgb((i / max(1, n)) % 1.0, s, v)
    return int(r * 255), int(g * 255), int(b * 255)


def save(surf, path: Path) -> None:
    if path.exists() and not FORCE:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(surf, str(path))
    print(path.relative_to(ROOT), surf.get_size())


def plate(name: str, top, bottom, label: str, deco=None, path: Path | None = None) -> None:
    w, h = 1600, 900
    s = pygame.Surface((w, h))
    for y in range(h):
        k = y / (h - 1)
        k2 = min(1.0, k * 2.0) if k < 0.5 else 1.0
        col = [int(top[i] + (bottom[i] - top[i]) * (k2 if k < 0.5 else 1.0)) for i in range(3)]
        if k >= 0.5:
            col = [int(bottom[i] * (1.0 - 0.35 * (k - 0.5) * 2.0)) for i in range(3)]
        pygame.draw.line(s, col, (0, y), (w, y))
    for i in range(14):                                   # Wolkenflecken
        x, y = (i * 263) % w, 80 + (i * 149) % (h - 160)
        pygame.draw.ellipse(s, [min(255, c + 40) for c in (top if y < h // 2 else bottom)], (x - 120, y - 30, 240, 60))
    if deco:
        deco(s, w, h)
    font = pygame.font.Font(None, 54)
    s.blit(font.render(label, True, (255, 255, 255)), (30, 24))
    save(s, path or OUT / f"{name}.png")


def sheet(name: str, cols: int, rows: int, cw: int, ch: int | None = None, shape: str = "blob", path: Path | None = None,
          grey: bool = False, foot: bool = False) -> None:
    ch = ch or cw
    s = pygame.Surface((cols * cw, rows * ch), pygame.SRCALPHA)
    font = pygame.font.Font(None, max(18, cw // 5))
    n = cols * rows
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            col = hue(i, n, 0.0 if grey else 0.7, 0.75 if grey else 1.0)
            cx, cy = c * cw + cw // 2, r * ch + ch // 2
            rad = int(min(cw, ch) * 0.36)
            if foot:
                cy = r * ch + ch - rad - 4
            if shape == "head":                           # Kopf mit Augen und Mund, Mund je Zelle anders offen
                pygame.draw.ellipse(s, (250, 250, 255, 255), (cx - rad, cy - int(rad * 1.15), rad * 2, int(rad * 2.3)))
                pygame.draw.polygon(s, (255, 205, 70, 255), [(cx - rad // 6, cy - int(rad * 1.05)), (cx + rad // 6, cy - int(rad * 1.05)), (cx, cy - int(rad * 1.7))])
                pygame.draw.ellipse(s, col + (255,), (cx - rad - 8, cy - rad, rad // 2, int(rad * 1.8)))
                ex = (i % 5 - 2) * 3
                for dx in (-rad // 3, rad // 3):
                    pygame.draw.circle(s, (40, 30, 60, 255), (cx + dx + ex, cy - rad // 5), max(3, rad // 7))
                mo = 2 + (i * 7) % (rad // 2)
                pygame.draw.ellipse(s, (200, 60, 110, 255), (cx - rad // 4, cy + rad // 2, rad // 2, mo))
            elif shape == "ring":
                pygame.draw.circle(s, (255, 120, 190, 255), (cx, cy), int(min(cw, ch) * 0.47))
                pygame.draw.circle(s, (0, 0, 0, 0), (cx, cy), int(min(cw, ch) * 0.2))
            elif shape == "tall":
                pygame.draw.rect(s, (240, 240, 240, 255), (cx - rad // 8, r * ch + ch // 2, rad // 4, ch // 2 - 2))
                pygame.draw.circle(s, col + (255,), (cx, r * ch + ch // 3), rad)
            elif shape == "back":                         # Hals und Kopf von hinten, untere Zellenhälfte
                pygame.draw.polygon(s, (250, 250, 255, 255), [(cx - rad, r * ch + ch), (cx + rad, r * ch + ch), (cx + rad // 2, r * ch + ch // 2), (cx - rad // 2, r * ch + ch // 2)])
                off = (0, -rad // 3, rad // 3, 0)[i % 4]
                pygame.draw.ellipse(s, (250, 250, 255, 255), (cx - rad // 2 + off, r * ch + int(ch * 0.42), rad, int(rad * 0.9)))
                pygame.draw.polygon(s, (255, 205, 70, 255), [(cx - 8 + off, r * ch + int(ch * 0.45)), (cx + 8 + off, r * ch + int(ch * 0.45)), (cx + off, r * ch + int(ch * 0.3))])
                for k in range(7):
                    pygame.draw.line(s, hue(k, 7) + (255,), (cx - rad // 2 + k * rad // 7, r * ch + int(ch * 0.55)), (cx - rad // 2 + k * rad // 7 - 10, r * ch + ch - 6), 9)
            elif shape == "side":                         # Einhorn von der Seite, Beine je Phase
                pygame.draw.ellipse(s, (250, 250, 255, 255), (cx - rad, cy - rad // 3, rad * 2, int(rad * 0.8)))
                pygame.draw.circle(s, (250, 250, 255, 255), (cx + rad, cy - rad // 2), rad // 3)
                pygame.draw.line(s, (255, 205, 70, 255), (cx + rad + 6, cy - rad // 2 - 6), (cx + rad + rad // 2, cy - rad), 5)
                ph = i / n * math.tau
                for k, bx in enumerate((-rad * 0.7, -rad * 0.4, rad * 0.4, rad * 0.7)):
                    a = math.sin(ph + k * 1.6) * 0.8
                    pygame.draw.line(s, (235, 235, 245, 255), (cx + int(bx), cy + rad // 3), (cx + int(bx + math.sin(a) * rad * 0.6), cy + rad // 3 + int(math.cos(a) * rad * 0.6)), 7)
                for k in range(7):
                    pygame.draw.line(s, hue(k, 7) + (255,), (cx - rad, cy - rad // 5 + k * 3), (cx - rad - rad // 2, cy - rad // 4 + k * 4), 4)
            else:
                pygame.draw.circle(s, col + (255,), (cx, cy), rad)
                pygame.draw.circle(s, tuple(min(255, v + 70) for v in col) + (255,), (cx - rad // 3, cy - rad // 3), max(2, rad // 4))
            if shape != "ring":
                t = font.render(str(i), True, (20, 20, 30))
                s.blit(t, (cx - t.get_width() // 2, cy - t.get_height() // 2 + (rad // 2 if shape == "head" else 0)))
    save(s, path or OUT / f"{name}.png")


def crew_sheets(rows: int = 5) -> None:
    """Crew-Platzhalter (visualizers/engine/crew.py): Köpfe 4 x rows à 256 und Figuren 4 x rows à 256x384."""
    skin = (255, 214, 180, 255)
    heads = pygame.Surface((4 * 256, rows * 256), pygame.SRCALPHA)
    body = pygame.Surface((4 * 256, rows * 384), pygame.SRCALPHA)
    font = pygame.font.Font(None, 54)
    for r in range(rows):
        hair = hue(r, rows, 0.6, 0.55) + (255,)
        suit = hue(r * 2 + 1, rows * 2, 0.55, 1.0) + (255,)
        for c in range(4):
            cx, cy = c * 256 + 128, r * 256 + 132
            pygame.draw.ellipse(heads, hair, (cx - 96, cy - 118, 192, 150))
            pygame.draw.ellipse(heads, skin, (cx - 84, cy - 96, 168, 208))
            for k, dx in enumerate((-34, 34)):
                if c == 3 and k == 1:
                    pygame.draw.line(heads, (40, 30, 30, 255), (cx + dx - 14, cy - 18), (cx + dx + 14, cy - 18), 6)
                else:
                    pygame.draw.circle(heads, (255, 255, 255, 255), (cx + dx, cy - 18), 18 if c == 2 else 13)
                    pygame.draw.circle(heads, (40, 30, 30, 255), (cx + dx, cy - 18), 7)
            if c == 0:
                pygame.draw.arc(heads, (170, 50, 70, 255), (cx - 40, cy + 6, 80, 54), math.pi, math.tau, 7)
            else:
                pygame.draw.ellipse(heads, (150, 40, 60, 255), (cx - (36, 22, 26)[c - 1], cy + 30, (72, 44, 52)[c - 1], (50, 58, 22)[c - 1]))
            t = font.render(str(r + 1), True, (30, 30, 40))
            heads.blit(t, (cx - t.get_width() // 2, cy - 92))
            # Figur: Strampler, Kopf, Arme je Pose; Fußpunkt unten
            bx, by = c * 256 + 128, r * 384 + 382
            if c == 2:                                       # sitzt
                pygame.draw.ellipse(body, suit, (bx - 96, by - 110, 192, 108))
                pygame.draw.ellipse(body, suit, (bx - 58, by - 220, 116, 170))
                hy = by - 262
            else:
                for dx in (-34, 12):
                    pygame.draw.rect(body, suit, (bx + dx, by - 130, 24, 128), border_radius=10)
                pygame.draw.ellipse(body, suit, (bx - 62, by - 290, 124, 200))
                hy = by - 326
                arms = {0: ((-58, -250, -104, -330), (58, -250, 96, -180)), 1: ((-58, -250, -100, -344), (58, -250, 100, -344)),
                        3: ((-58, -250, -90, -190), (58, -250, 90, -190))}[c]
                for x0, y0, x1, y1 in arms:
                    pygame.draw.line(body, suit, (bx + x0, by + y0), (bx + x1, by + y1), 22)
                if c == 3:                                   # Hüpf-Einhorn
                    pygame.draw.ellipse(body, (250, 250, 255, 255), (bx - 84, by - 150, 168, 148))
                    pygame.draw.polygon(body, (255, 205, 70, 255), [(bx - 10, by - 160), (bx + 10, by - 160), (bx, by - 215)])
            pygame.draw.circle(body, hair, (bx, hy - 6), 50)
            if c != 3:
                pygame.draw.circle(body, skin, (bx, hy + 4), 42)
                pygame.draw.circle(body, (40, 30, 30, 255), (bx - 14, hy), 5)
                pygame.draw.circle(body, (40, 30, 30, 255), (bx + 14, hy), 5)
            t = font.render(str(r + 1), True, (30, 30, 40))
            body.blit(t, (bx - t.get_width() // 2, by - 230))
    save(heads, OUT / "crew_heads.png")
    save(body, OUT / "crew_body.png")


def main() -> int:
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((8, 8))
    realms = [("ZUCKERWATTEWOLKEN", (255, 190, 220), (255, 150, 200)), ("BONBONGEBIRGE", (120, 200, 255), (255, 170, 90)),
              ("EISCREMEGLETSCHER", (190, 240, 235), (240, 220, 250)), ("LUFTBALLONSTADT", (90, 170, 255), (220, 240, 255)),
              ("STERNENMEER", (20, 20, 70), (50, 40, 120)), ("SCHOKOVULKAN", (255, 150, 90), (120, 70, 50))]
    for i, (n, a, b) in enumerate(realms):
        plate(f"ride_realm_{i}", a, b, f"ride_realm_{i} {n}")
    sheet("ride_rider", 4, 1, 512, shape="back")
    sheet("ride_traffic", 8, 2, 192, foot=True)
    sheet("ride_side", 8, 2, 256, shape="tall")
    sheet("ride_items", 8, 2, 128)
    sheet("ride_flyers", 8, 2, 192)
    sheet("ride_donut", 1, 1, 768, shape="ring")

    def bowl(s, w, h):
        pygame.draw.ellipse(s, (150, 150, 170), (w // 2 - 290, h // 2 - 270, 580, 540))
        pygame.draw.ellipse(s, (255, 190, 220), (w // 2 - 260, h // 2 - 240, 520, 480))
    plate("vortex_scene", (90, 60, 110), (170, 90, 130), "vortex_scene", bowl)
    sheet("vortex_objects", 6, 4, 192)
    sheet("candy_bits", 8, 2, 128)

    def stage(s, w, h):
        pygame.draw.rect(s, (200, 50, 110), (0, 0, w // 6, h))
        pygame.draw.rect(s, (200, 50, 110), (w - w // 6, 0, w // 6, h))
        pygame.draw.ellipse(s, (255, 255, 255), (w // 6, h - 190, w * 2 // 3, 260))
    plate("unicorn_scene", (150, 190, 255), (255, 200, 230), "unicorn_scene", stage)
    sheet("unicorn_main", 8, 4, 256, 288, shape="head")
    sheet("unicorn_costumes", 8, 2, 256)
    sheet("hero_unicorn", 8, 1, 256, shape="side")
    sheet("hero_unicorn_fig", 8, 1, 192, shape="side")
    for n, a, b in (("day", (110, 185, 255), (120, 210, 110)), ("dawn", (255, 190, 170), (150, 200, 130)),
                    ("sunset", (255, 140, 90), (110, 150, 90)), ("night", (15, 20, 70), (30, 60, 60))):
        def meadow(s, w, h):
            pygame.draw.polygon(s, (220, 60, 60), [(w // 2 - 260, h - 150), (w // 2 + 260, h - 150), (w // 2 + 330, h - 40), (w // 2 - 330, h - 40)])
        plate(f"meadow_{n}", a, b, f"meadow_{n}", meadow)
    sheet("meadow_things", 8, 3, 192)

    def village(s, w, h):
        for k in range(7):
            pygame.draw.arc(s, hue(k, 7), (w // 2 - 600 + k * 16, 120 + k * 16, 1200 - k * 32, 900 - k * 32), 0, math.pi, 16)
        for k in range(8):
            pygame.draw.rect(s, hue(k, 8), (120 + k * 180, h // 2 + 40, 110, 130))
            pygame.draw.polygon(s, hue(k + 3, 8), [(110 + k * 180, h // 2 + 40), (240 + k * 180, h // 2 + 40), (175 + k * 180, h // 2 - 40)])
    plate("greyland_scene", (110, 190, 255), (120, 220, 120), "greyland_scene", village)

    def dead(s, w, h):
        village(s, w, h)
        g = pygame.transform.grayscale(s)
        s.blit(g, (0, 0))
        s.fill((120, 120, 125), special_flags=pygame.BLEND_RGB_MULT)
    plate("greyland_dead", (110, 190, 255), (120, 220, 120), "greyland_dead", dead)
    sheet("greyland_thief", 4, 2, 256, 384, grey=True, foot=True)
    sheet("greyland_creatures", 4, 3, 256, grey=True)
    # Casino: Rahmen (Mitte schwarz) und drei Bögen 768x510
    fr = pygame.Surface((1920, 1080))
    for k in range(60):
        pygame.draw.rect(fr, (255, 60, 80) if k % 2 else (255, 255, 255), (k * 32, 0, 32, 1080))
    pygame.draw.rect(fr, (0, 0, 0), (288, 108, 1344, 886), border_radius=40)
    save(fr, ROOT / "assets" / "slots" / "candy_frame.png")
    for n in ("candy_sweets", "candy_stable", "candy_bakery"):
        sh = pygame.Surface((768, 510))
        font = pygame.font.Font(None, 60)
        for i in range(9):
            cx, cy = (i % 3) * 256 + 128, (i // 3) * 170 + 85
            pygame.draw.circle(sh, hue(i, 9) if i < 8 else (255, 255, 255), (cx, cy), 66)
            sh.blit(font.render("J" if i == 8 else str(i), True, (20, 20, 30)), (cx - 12, cy - 20))
        save(sh, ROOT / "assets" / "slots" / f"{n}.png")
    crew_sheets()
    return 0


if __name__ == "__main__":
    sys.exit(main())
