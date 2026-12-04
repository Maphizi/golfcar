#!/usr/bin/env python3
"""Platzhalter-Bilder für das Thema WEIHNACHTEN, nur zum Testen der Szenen, solange die Bilder des Bots fehlen.

    SDL_VIDEODRIVER=dummy .venv/bin/python scripts/xmas_placeholders.py [--force]
Schreibt nach assets/xmas/ (und assets/slots/xmas_*.png) einfache Formen in denselben Formaten, die
scripts/xmas_assets.sh liefert. Vorhandene Dateien bleiben (ohne --force). NICHT committen (lokal in .git/info/exclude).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rainbow_placeholders as rp  # noqa: E402  (plate, sheet, save, hue)

ROOT = rp.ROOT
OUT = ROOT / "assets" / "xmas"


def plate(name, top, bottom, deco=None):
    rp.plate(name, top, bottom, name, deco, path=OUT / f"{name}.png")


def sheet(name, cols, rows, cw, ch=None, **kw):
    rp.sheet(name, cols, rows, cw, ch, path=OUT / f"{name}.png", **kw)


def main() -> int:
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((8, 8))
    realms = [("TANNENWALD", (90, 110, 170), (200, 215, 235)), ("WEIHNACHTSDORF", (20, 30, 90), (120, 110, 150)),
              ("NORDPOL", (150, 200, 255), (235, 245, 255)), ("POLARLICHT", (10, 60, 60), (40, 60, 110)),
              ("DAECHER", (10, 12, 40), (60, 60, 90)), ("LEBKUCHEN", (255, 170, 100), (150, 90, 50))]
    for i, (n, a, b) in enumerate(realms):
        rp.plate(f"sleigh_realm_{i}", a, b, f"sleigh_realm_{i} {n}", path=OUT / f"sleigh_realm_{i}.png")
    sheet("sleigh_rider", 4, 1, 512, shape="back")
    sheet("sleigh_traffic", 8, 2, 192, foot=True)
    sheet("sleigh_side", 8, 2, 256, shape="tall")
    sheet("sleigh_items", 8, 2, 128)
    sheet("sleigh_flyers", 8, 2, 192)
    sheet("sleigh_wreath", 1, 1, 768, shape="ring")
    sheet("xmas_bits", 8, 2, 128)
    sheet("hero_sleigh", 8, 1, 256, shape="side")
    sheet("hero_sleigh_fig", 8, 1, 192, shape="side")

    def kettle(s, w, h):
        pygame.draw.ellipse(s, (170, 100, 50), (w // 2 - 290, h // 2 - 270, 580, 540))
        pygame.draw.ellipse(s, (90, 15, 25), (w // 2 - 260, h // 2 - 240, 520, 480))
    plate("bowle_scene", (15, 20, 50), (90, 60, 50), kettle)
    sheet("bowle_objects", 6, 4, 192)

    def chair(s, w, h):
        pygame.draw.rect(s, (110, 70, 40), (0, 0, w // 6, h))
        pygame.draw.rect(s, (110, 70, 40), (w - w // 6, 0, w // 6, h))
        pygame.draw.rect(s, (150, 25, 30), (w // 2 - 260, h // 2 - 260, 520, 620), border_radius=80)
    plate("santa_scene", (80, 45, 30), (140, 80, 45), chair)
    sheet("santa_main", 8, 4, 256, 288, shape="head")
    sheet("santa_costumes", 8, 2, 256)

    def room(s, w, h):
        pygame.draw.rect(s, (90, 90, 95), (90, h // 2 - 110, 360, 400))                 # Kamin links
        pygame.draw.rect(s, (25, 15, 12), (160, h // 2 + 40, 220, 220))
        pygame.draw.rect(s, (40, 60, 120), (w // 2 - 190, 170, 380, 300))               # Fenster Mitte
        pygame.draw.polygon(s, (20, 90, 45), [(w - 330, 130), (w - 520, h - 190), (w - 140, h - 190)])   # Baum rechts
        pygame.draw.rect(s, (140, 50, 45), (w // 2 - 330, h - 250, 660, 170), border_radius=40)          # Sofa
    for n, a, b in (("eve", (120, 70, 40), (150, 90, 50)), ("day", (200, 205, 215), (190, 170, 150)),
                    ("dusk", (60, 60, 100), (90, 70, 70)), ("night", (12, 14, 35), (30, 22, 30))):
        plate(f"fireside_{n}", a, b, room)
    sheet("fireside_things", 8, 3, 192)

    def village(s, w, h):
        for k in range(8):
            pygame.draw.rect(s, (150, 100, 70), (120 + k * 180, h // 2 + 40, 110, 130))
            pygame.draw.rect(s, (255, 210, 110), (150 + k * 180, h // 2 + 80, 40, 40))
            pygame.draw.polygon(s, (240, 245, 255), [(110 + k * 180, h // 2 + 40), (240 + k * 180, h // 2 + 40), (175 + k * 180, h // 2 - 40)])
        pygame.draw.polygon(s, (20, 110, 50), [(w // 2, 160), (w // 2 - 130, h // 2 + 170), (w // 2 + 130, h // 2 + 170)])
        for k in range(24):
            pygame.draw.circle(s, (255, 220, 120), (w // 2 - 110 + (k * 37) % 220, 260 + (k * 53) % 240), 7)
    plate("krampus_scene", (30, 35, 90), (210, 170, 120), village)

    def dark(s, w, h):
        village(s, w, h)
        g = pygame.transform.grayscale(s)
        s.blit(g, (0, 0))
        s.fill((40, 48, 80), special_flags=pygame.BLEND_RGB_MULT)
        for k in range(6):
            for dx in (0, 14):
                pygame.draw.circle(s, (255, 30, 20), (170 + k * 230 + dx, h // 2 + 98), 4)
    plate("krampus_dark", (30, 35, 90), (210, 170, 120), dark)
    sheet("krampus_fig", 4, 2, 256, 384, grey=True, foot=True)
    sheet("krampus_creatures", 4, 3, 256, grey=True)
    # Casino: Rahmen (Mitte schwarz) und drei Bögen 768x510
    fr = pygame.Surface((1920, 1080))
    for k in range(60):
        pygame.draw.rect(fr, (190, 25, 30) if k % 2 else (20, 110, 50), (k * 32, 0, 32, 1080))
    pygame.draw.rect(fr, (0, 0, 0), (288, 108, 1344, 886), border_radius=40)
    rp.save(fr, ROOT / "assets" / "slots" / "xmas_frame.png")
    for n in ("xmas_cookies", "xmas_toys", "xmas_market"):
        sh = pygame.Surface((768, 510))
        font = pygame.font.Font(None, 60)
        for i in range(9):
            cx, cy = (i % 3) * 256 + 128, (i // 3) * 170 + 85
            pygame.draw.circle(sh, rp.hue(i, 9) if i < 8 else (255, 215, 90), (cx, cy), 66)
            sh.blit(font.render("J" if i == 8 else str(i), True, (20, 20, 30)), (cx - 12, cy - 20))
        rp.save(sh, ROOT / "assets" / "slots" / f"{n}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
