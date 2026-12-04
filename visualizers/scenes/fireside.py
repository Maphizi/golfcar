"""Kaminzimmer (Taste 6 im Thema WEIHNACHTEN, Gegenstück zum Lagerfeuer). Das ruhige Programm.

Heiligabend im Wohnzimmer. Dasselbe Zimmer in vier deckungsgleichen Lichtstimmungen (assets/xmas/fireside_day|dusk|eve|
night.png: links ein Kamin mit Glut OHNE Flammen, in der Mitte ein Fenster, rechts der Christbaum mit Lichterkette und
Stern AUS, vorn ein leeres Sofa); die Stimmung `day` 0..4 läuft fließend (0 NACHMITTAG, 1 DÄMMERUNG, 2 HEILIGABEND,
3 NACHT), je Stimmung cycle_minutes, davon die zweite Hälfte als weiche Überblendung ins nächste Bild.
Der Shader zeichnet alles, was lebt: das Kaminfeuer in der Kaminöffnung `fire` (Flammenzungen, Glutbett, Funken; die
Feuerstufe folgt der Energie träge, Stille = nur Glut, Bass lässt es auflodern) samt Feuerschein im Raum, die Lichterkette
am Baum `tree` (acht Reihen von unten nach oben = acht Spektrumbänder, Farben rücken je Beat, vier Programme) mit dem
Stern auf der Spitze (strahlt mit den Höhen), Schnee und Eisblumen im Fenster `window`, Kerzen `candles`.
Figuren aus assets/xmas/fireside_things.png (8x3 à 192): Geschenke sammeln sich unter dem Baum (0-7, von selbst alle
40-90 s, OBEN = eins dazu), die Katze (8 schläft, 9 sitzt, 10 streckt sich, 11 springt) liegt bei Stille vor dem Kamin
und geht mit der Musik zum Baum, die Eisenbahn (12 Lok, 13/14 Wagen) fährt auf `track` um den Baum (Tempo mit der
Energie, UNTEN = eine schnelle Runde mit Pfiff), vor dem Fenster schauen Gäste herein (16 Rentier, 17 Schneemann,
18 Laterne, 19 Rotkehlchen, 20 Schlitten, 21 Mond, 22 Sternschnuppe), nachts kommt selten der Weihnachtsmann (23) aus dem
Kamin, legt ein Geschenk ab und isst ein Plätzchen (15 = Teller).
LINKS/RECHTS = Windböe (Schnee treibt quer, das Feuer duckt sich), ENTER = der Baum geht an (Lichter wachsen von unten
zur Spitze, der Stern zündet), nochmal = nächstes Farbprogramm, SPACE/BACKSPACE = näher ans Feuer und zurück.
Drop (höchstens alle 20 s) = Funkenstoß aus dem Kamin, alle Lichter voll, Stern blitzt. Kein Blitz, kein Stroboskop.
Auf dem Sofa `sofa` sitzt die Crew (visualizers/engine/crew.py, Körperbogen Spalte 2 = sitzt mit Tasse): zwei bis drei
Kumpels wippen im Beat, wechseln alle paar Minuten, jubeln beim Drop, winken bei ENTER. Ohne Crew bleibt das Sofa leer.
Test: python -m visualizers.engine fireside --test-signal --demo   (KITT_FIRESIDE_DAY=0..3 hält die Stimmung fest;
      KITT_FIRESIDE_EVENT=tree|gift|train|santa|drop|gust|crew|guest|cat|zoom, auch als Liste mit Komma: das erste nach
      KITT_FIRESIDE_AT 3 s, dann alle 3 s; KITT_FIRESIDE_CAL=1 zeichnet alle Zonen zum Einmessen;
      KITT_FIRESIDE_CANDLES="x,y;x,y" setzt Kerzenpunkte ohne Konfig)
"""
from __future__ import annotations

import logging
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import pygame

from visualizers.engine import crew as crewlib
from visualizers.engine import images

from launcher import wled

log = logging.getLogger("fireside")
ASSETS = Path(os.environ.get("KITT_FIRESIDE_ASSETS", "") or Path(__file__).resolve().parents[2] / "assets" / "xmas")   # Umgebungsvariable nur für Tests
DAY_FILES = ["day", "dusk", "eve", "night"]
DAY_NAMES = ["NACHMITTAG", "DÄMMERUNG", "HEILIGABEND", "NACHT"]
DAY_LINES = ["ES SCHNEIT. SONST PASSIERT NICHTS.", "GLEICH IST ES SO WEIT.", "ALLE DA. KEINER MUSS WAS SAGEN.", "ALLE SCHLAFEN. FAST ALLE."]
DAY_LED = ["fireside_day", "fireside_dusk", "fireside_eve", "fireside_night"]
DAY_HOLD = 0.45                       # Anteil der Stimmung, in dem das Bild steht, danach weiche Überblendung
DEMO_CYCLE = 12.0                     # Sekunden je Stimmung in der Demo
AMBIENT = [(1.0, 1.0, 1.0), (0.56, 0.6, 0.82), (1.0, 0.84, 0.66), (0.3, 0.34, 0.56)]     # Raumlicht auf den Figuren
OUTSIDE = [(1.0, 1.0, 1.0), (0.5, 0.62, 1.0), (0.66, 0.74, 1.0), (0.48, 0.58, 0.92)]     # Licht draußen (Schnee, Gäste)
FIRE_SHOW = [0.3, 0.7, 0.85, 1.0]     # wie stark der Feuerschein im Raum je Stimmung zu sehen ist
TREE_SHOW = [0.35, 0.8, 1.0, 1.0]     # dasselbe für den Schein des Baums
CANDLE_ON = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0)]   # Kerzen: (die ersten zwei, alle übrigen) je Stimmung
# Feuer
FIRE_RISE, FIRE_FALL = 4.0, 6.0       # so träge folgt die Feuerstufe der Energie (Sekunden)
FIRE_IDLE = 0.03                      # Stille: nur Glut und ein Züngeln
BURST_SECONDS = 2.8                   # Funkenstoß beim Drop
GLOW_DECAY = 6.0                      # der Drop klingt ab
# Baum
N_ROWS = 8                            # Reihen der Lichterkette = Spektrumbänder
TREE_GROW = 3.4                       # Sekunden: die Lichter wachsen von unten zur Spitze
TREE_FADE = 2.5
STAR_FLASH = 1.8                      # Strahlenkranz beim Zünden des Sterns
PROG_NAMES = ["BUNT", "WARMWEISS", "ROT-GRÜN", "LAUFLICHT"]
TREE_AUTO_AFTER = 5.0                 # so lange nach Beginn der Dämmerung geht der Baum von selbst an
# Figuren (uS0..uS15 = x, y, Zelle, halbe Höhe; uSP0..15 = Drehung, Spiegel/Stauchung, Deckkraft, Art)
N_SPR = 16
SL_WIN, N_WIN = 0, 2                  # Gäste vor dem Fenster
SL_ROOM = 2                           # ab hier die Figuren im Zimmer, von hinten nach vorn sortiert
M_ROOM, M_BEHIND, M_WIN, M_SANTA, M_LAMP, M_SKY = 0.0, 1.0, 2.0, 3.0, 4.0, 5.0   # Art: Zimmer, hinter dem Baum, draußen, Weihnachtsmann, Laterne, Himmel
FOOT = 0.7                            # Fußlinie eines Objekts im Bogen: so weit unter der Zellenmitte (halbe Zellenhöhen)
N_GIFTS = 8
GIFT_AUTO = (40.0, 90.0)              # ein Geschenk von selbst (nur mit Musik)
GIFT_NAMES = ["EIN ROTES", "EIN GRÜNES", "EIN BLAUES MIT STERNEN", "EIN LANGES. SKIER ODER SALAMI.", "EIN KLEINES. DIE SIND DIE TEUREN.",
              "EINE HUTSCHACHTEL", "EIN TEDDY. UNVERPACKT.", "EIN SCHAUKELPFERD. PASST IN KEIN PAPIER."]
GIFT_LINES = ["NICHT SCHÜTTELN", "SOCKEN. BESTIMMT SOCKEN.", "FÜR WEN IST DAS DENN", "NOCH EINS"]
CELL_CAT_SLEEP, CELL_CAT_SIT, CELL_CAT_STRETCH, CELL_CAT_JUMP = 8, 9, 10, 11
CELL_LOCO, CELL_WAGON, CELL_CABOOSE, CELL_PLATE = 12, 13, 14, 15
CELL_REINDEER, CELL_SNOWMAN, CELL_LANTERN, CELL_ROBIN, CELL_SLEIGH, CELL_MOON, CELL_SHOOT, CELL_SANTA = 16, 17, 18, 19, 20, 21, 22, 23
WINDOW_EVERY = (35.0, 80.0)           # Gäste vor dem Fenster
WINDOW_POOL = [[CELL_ROBIN, CELL_SNOWMAN, CELL_REINDEER, CELL_ROBIN],                      # je Stimmung
               [CELL_LANTERN, CELL_REINDEER, CELL_ROBIN, CELL_SNOWMAN, CELL_LANTERN],
               [CELL_LANTERN, CELL_REINDEER, CELL_SNOWMAN, CELL_SLEIGH, CELL_SHOOT],
               [CELL_MOON, CELL_SHOOT, CELL_SLEIGH, CELL_REINDEER, CELL_SHOOT]]
WINDOW_SAY = {CELL_REINDEER: "DRAUSSEN GUCKT EINER", CELL_SNOWMAN: "DER SCHNEEMANN WINKT", CELL_LANTERN: "STERNSINGER. LICHT AUS, KEINER DA."}
TRAIN_IDLE, TRAIN_ENERGY = 0.08, 0.9  # Winkelgeschwindigkeit (rad/s): Schleichfahrt bei Stille, Zuschlag bei voller Energie
TRAIN_LAP = 3.6                       # Sekunden für die schnelle Runde (UNTEN)
N_PUFF = 4
CAT_WAKE, CAT_GO, CAT_HOME, CAT_SLEEP = 6.0, 15.0, 15.0, 12.0   # Sekunden Musik bis zum Strecken / Gang zum Baum, Ruhe bis zurück / Schlaf
CAT_JUMP_CHANCE, CAT_JUMP_GAP, CAT_JUMP_SECONDS = 0.07, 7.0, 0.5
CAT_STRETCH = 1.8
GUST_EVERY = (25.0, 60.0)             # Böen von selbst
WIND_SECONDS = 6.0                    # so lange hält der Knüppel-Wind
SANTA_CHANCE = 0.6                    # so wahrscheinlich kommt er in einer Nacht
SANTA_FIXED = (150.0, 320.0)          # mit festgehaltener Nacht (KITT_FIRESIDE_DAY=3): so oft
SANTA_SECONDS = 14.6
SANTA_MIN_NIGHT = 0.7
# Crew: Gäste auf dem Sofa (uC0..2 / uCP0..2 im Shader)
N_CREW = 3
CREW_SEATS = [[-0.29, 0.0, 1.0], [0.02, 0.012, 1.0], [0.31, 0.0, 0.96]]   # Plätze: dx (Sofabreiten), dy (Bildhöhen), Größe
CREW_SIZE = 0.36                      # Zellenhöhe einer Figur auf dem Sofa in Bildhöhen
CREW_SWAP = (60.0, 150.0)             # so oft wechselt ein Gast
CREW_COME, CREW_LEAVE = 2.4, 2.8      # Sekunden: kommen (winkt, setzt sich) und gehen (steht auf, winkt, blendet aus)
CREW_CHEER, CREW_WAVE, CREW_ONE = 4.0, 2.6, 2.5   # Jubel beim Drop, Winken bei ENTER, einer jubelt bei OBEN
ZOOM_TAU = 2.2


def _smooth(a: float, b: float, x: float) -> float:
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3.0 - 2.0 * x)


def _vals(cfg: dict, key: str, default: list, n: int) -> tuple:
    """Konfigwert als n Zahlen; zu kurze oder kaputte Listen fallen auf den Standard zurück."""
    try:
        v = [float(x) for x in cfg.get(key, default)]
    except (TypeError, ValueError):
        v = []
    if len(v) < n:
        if key in cfg:
            log.warning("[scenes.fireside] %s braucht %d Zahlen, nehme den Standard", key, n)
        v = [float(x) for x in default]
    return tuple(v[:n])


class Gift:
    __slots__ = ("place", "cell", "t0")

    def __init__(self, place: int, cell: int, now: float):
        self.place, self.cell, self.t0 = place, cell, now


class WinGuest:
    """Etwas vor dem Fenster: schaut von unten herein, zieht vorbei, sitzt auf dem Sims oder zieht über den Himmel."""
    __slots__ = ("cell", "kind", "t0", "dur", "x", "dir", "seed", "hops")

    def __init__(self, rng: random.Random, cell: int, now: float, x: float):
        self.cell, self.t0, self.x = cell, now, x
        self.dir = rng.choice((-1.0, 1.0))
        self.seed = rng.uniform(0.0, 6.28)
        self.hops = 0.0
        if cell in (CELL_REINDEER, CELL_SNOWMAN):
            self.kind, self.dur = "peek", rng.uniform(8.0, 12.0)
        elif cell == CELL_LANTERN:
            self.kind, self.dur = "walk", rng.uniform(13.0, 18.0)
        elif cell == CELL_ROBIN:
            self.kind, self.dur = "perch", rng.uniform(10.0, 14.0)
        elif cell == CELL_SLEIGH:
            self.kind, self.dur = "sky", rng.uniform(9.0, 12.0)
        elif cell == CELL_MOON:
            self.kind, self.dur = "moon", rng.uniform(45.0, 65.0)
        else:
            self.kind, self.dur = "shoot", rng.uniform(1.4, 1.9)


class Guest:
    """Ein Gast auf dem Sofa: kommt (winkt, setzt sich), sitzt, geht (steht auf, winkt, blendet aus)."""
    __slots__ = ("m", "seat", "state", "t0", "phase", "cheer_until")

    def __init__(self, member, seat: int, now: float, phase: float):
        self.m, self.seat, self.state, self.t0, self.phase = member, seat, "come", now, phase
        self.cheer_until = 0.0


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        loaded = [images.load_rgba(ASSETS / f"fireside_{n}.png") if (ASSETS / f"fireside_{n}.png").exists() else None for n in DAY_FILES]
        have = [i for i, img in enumerate(loaded) if img is not None]
        self.plates: list[np.ndarray | None] = []
        for i, img in enumerate(loaded):
            if img is None and have:
                j = min(have, key=lambda k: (min((k - i) % 4, (i - k) % 4), k))   # nächste vorhandene Stimmung
                log.info("Stimmung %s fehlt, nehme %s", DAY_FILES[i], DAY_FILES[j])
                img = loaded[j]
            self.plates.append(img)
        self.things = images.load_rgba(ASSETS / "fireside_things.png") if (ASSETS / "fireside_things.png").exists() else None
        # ---- Lagen im Bild (alles Anteile 0..1, y von unten); Standards passen zum Platzhalter
        self.fire = _vals(scene_cfg, "fire", [0.169, 0.211, 0.1375, 0.245], 4)          # Kaminöffnung: Mitte x, Unterkante y, Breite, Höhe
        self.window = _vals(scene_cfg, "window", [0.381, 0.478, 0.619, 0.811], 4)       # Fenster: x0, y0, x1, y1
        self.window_grid = _vals(scene_cfg, "window_grid", [1, 1, 0.0], 3)              # Scheiben quer, hoch, Sprossenbreite (Bildhöhen)
        self.tree = _vals(scene_cfg, "tree", [0.794, 0.856, 0.211, 0.119], 4)           # Baum: Spitze x, y; Fuß y; halbe Breite am Fuß
        self.sofa = _vals(scene_cfg, "sofa", [0.5, 0.15, 0.4125], 3)                    # Sofa: Mitte x, Sitzlinie y, Breite
        self.track = _vals(scene_cfg, "track", [0.794, 0.18, 0.16, 0.045], 4)           # Gleis: Mitte x, y, Radius x, Radius y
        self.cat = _vals(scene_cfg, "cat", [0.13, 0.105, 0.05], 3)                      # Katzenplatz vor dem Kamin: x, Fußlinie, halbe Höhe
        self.cat_tree = _vals(scene_cfg, "cat_tree", [0.745, 0.08, 0.045], 3)           # Katzenplatz am Baum
        self.gift_box = _vals(scene_cfg, "gifts", [0.705, 0.165, 0.885, 0.2], 4)        # Geschenke: x0, Fußlinie vorn, x1, Fußlinie hinten
        self.plate_pos = _vals(scene_cfg, "plate", [0.262, 0.125, 0.036], 3)            # Plätzchenteller: x, Fußlinie, halbe Höhe
        fr = scene_cfg.get("front", [0.294, 0.089, 0.706, 0.278])                       # Vordergrund (Sofa) verdeckt Figuren am Boden; [] = nichts
        self.front = _vals({"front": fr}, "front", [0.0, 0.0, 0.0, 0.0], 4) if fr else (0.0, 0.0, 0.0, 0.0)
        self.gift_size = float(scene_cfg.get("gift_size", 0.045))                        # halbe Zellenhöhe eines Geschenks
        self.train_size = float(scene_cfg.get("train_size", 0.036))
        self.train_right = bool(scene_cfg.get("train_right", True))                      # schaut die Lok im Bogen nach rechts?
        self.guests_right = bool(scene_cfg.get("guests_right", True))                    # Rotkehlchen und Schlitten im Bogen nach rechts?
        self.santa_size = float(scene_cfg.get("santa_size", 0.11))
        self.santa_y = float(scene_cfg.get("santa_y", self.fire[1] - 0.06))             # Fußlinie, auf der er durchs Zimmer schleicht
        self.santa_stop = float(scene_cfg.get("santa_stop", self.gift_box[0] + 0.02))   # dort legt er das Geschenk ab
        self.ember = float(scene_cfg.get("ember", 1.0))                                  # Stärke des gezeichneten Glutbetts (0 = nur das Bild)
        cand = scene_cfg.get("candles", [])
        env_c = os.environ.get("KITT_FIRESIDE_CANDLES", "")
        if env_c:
            try:
                cand = [[float(v) for v in part.split(",")] for part in env_c.split(";") if part.strip()]
            except ValueError:
                log.warning("KITT_FIRESIDE_CANDLES nicht lesbar")
        self.candles = [(float(c[0]), float(c[1])) for c in cand if len(c) >= 2][:6]
        self.cycle = max(10.0, float(scene_cfg.get("cycle_minutes", 3.0)) * 60.0)
        if demo:
            self.cycle = DEMO_CYCLE
        env = os.environ.get("KITT_FIRESIDE_DAY", "")
        self.day_fixed = None
        try:
            self.day_fixed = float(env) % 4.0 if env else None
        except ValueError:
            pass
        self.day = self.day_fixed if self.day_fixed is not None else float(scene_cfg.get("start_day", self.rng.choice([1.0, 2.0, 2.0, 3.0])))
        self.day_led = -1
        self.day_shown_t0 = -100.0
        self.cal = 1.0 if os.environ.get("KITT_FIRESIDE_CAL", "") not in ("", "0") else 0.0
        now = time.monotonic()
        self.seed = self.rng.uniform(1.0, 100.0)
        self.last = now
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.bands = [0.0] * N_ROWS
        self.beat_pulse = 0.0
        self.last_beat = 0.0
        self.step = 0
        self.step_t0 = now
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.glow = 0.0
        self.burst_t0 = -100.0                  # Goldstoß für die LEDs
        self.spark_t0 = -100.0                  # Funkenstoß aus dem Kamin
        self.spark_seed = 1.0
        # Feuer, Wind, Schnee
        self.fire_lvl = 0.15
        self.fire_t = self.rng.uniform(0.0, 50.0)
        self.wind = 0.0
        self.wind_target = 0.0
        self.wind_until = 0.0
        self.gust_at = now + self.rng.uniform(*GUST_EVERY)
        self.snow_t = self.rng.uniform(0.0, 50.0)
        self.snow_x = 0.0
        self.zoom = 0.0
        self.zoom_target = 0.0
        # Baum
        a0, b0, mix0, _ = self._weights()
        self.tree_want = (b0 if mix0 > 0.5 else a0) >= 1         # tagsüber aus, ab der Dämmerung an
        self.tree_k = 1.0 if self.tree_want else 0.0
        self.tree_grow = 1.0 if self.tree_want else 0.0
        self.tree_prog = 0
        self.star = 1.0 if self.tree_want else 0.0
        self.star_t0 = -100.0
        self.tree_auto_at: float | None = None
        # Geschenke
        self.gifts: list[Gift] = []
        self.gifts_out_t0: float | None = None
        self.gift_at = now + self.rng.uniform(*GIFT_AUTO) * (0.3 if not demo else 1.0)
        self.plop = (0.0, 0.0, -100.0, 0.0)     # x, y, Zeitpunkt, Seed
        gx0, gy0, gx1, gy1 = self.gift_box
        self.gift_places = [(gx0 + (gx1 - gx0) * fx, gy1, 0.86) for fx in (0.1, 0.37, 0.63, 0.9)] + \
                           [(gx0 + (gx1 - gx0) * fx, gy0, 1.0) for fx in (0.0, 0.28, 0.72, 1.0)]
        # Eisenbahn
        self.train_a = self.rng.uniform(0.0, 6.28)
        self.train_v = TRAIN_IDLE
        self.train_fast = 0.0                   # Rest der schnellen Runde (rad)
        self.puffs: list[dict] = []
        self.puff_at = now
        self.whistle = 0                        # so viele große Pfeif-Wölkchen stehen noch aus
        # Katze
        self.cat_place = 0                      # 0 vor dem Kamin, 1 am Baum
        self.cat_state = "sleep"
        self.cat_t0 = now
        self.cat_alpha = 1.0
        self.cat_moving: float | None = None    # Zeitpunkt, seit dem sie den Platz wechselt
        self.cat_swapped = False
        self.cat_jump_t0 = -100.0
        self.music_since: float | None = None
        self.calm_since: float | None = now
        # Fenster
        self.win_guests: list[WinGuest | None] = [None] * N_WIN
        self.win_at = now + self.rng.uniform(8.0, 25.0)
        # Weihnachtsmann
        self.santa_t0: float | None = None
        self.santa_at: float | None = None
        self.santa_gift_done = False
        self.santa_bite_done = False
        self.cookie_gone = False
        if self.day_fixed is not None and int(self.day_fixed + 0.5) % 4 == 3:
            self.santa_at = now + self.rng.uniform(*SANTA_FIXED) * 0.5
        self.label = ""
        self.label_t0 = -100.0
        self.label_col = (255, 236, 205)
        self.say_later: tuple[float, str, tuple] | None = None
        self.led_back_at: float | None = None
        self.demo_next = now + 2.5
        self.demo_seq = ["tree", "gift", "train", "right", "gift", "zoom", "drop", "guest", "left", "back", "tree", "santa", "gift", "cat"]
        self.demo_i = 0
        # ---- Crew auf dem Sofa
        self.crew = crewlib.load("xmas")
        self.crew_tex = self.crew.body if self.crew.with_body else None
        self.crew_size = float(scene_cfg.get("crew_size", CREW_SIZE))
        seats = scene_cfg.get("crew_seats", CREW_SEATS)
        self.crew_seats = [tuple(float(v) for v in (list(st) + [0.0, 1.0])[:3]) if len(st) >= 3 else (float(st[0]), 0.0, 1.0)
                           for st in seats if len(st) >= 1][:N_CREW]
        self.guests: list[Guest] = []
        self.guest_want = 0
        self.guest_next = now + 1.5                                                    # der erste Gast kommt gleich
        self.guest_swap_at = now + self.rng.uniform(*CREW_SWAP) * (0.12 if demo else 1.0)
        self.guest_left = None                                                         # wer zuletzt gegangen ist
        self.crew_cheer_until = 0.0
        self.crew_wave_until = 0.0
        if self.crew_tex is not None and self.crew_seats:
            self.guest_want = min(len(self.crew_seats), max(1, len(self.crew.with_body) - 1), self.rng.randint(2, 3))
            self.demo_seq = self.demo_seq + ["crew"]
        self.test_events = [e.strip().lower() for e in os.environ.get("KITT_FIRESIDE_EVENT", "").split(",") if e.strip()]
        try:
            self.test_at = now + float(os.environ.get("KITT_FIRESIDE_AT", "3"))
        except ValueError:
            self.test_at = now + 3.0
        log.info("Crew am Kamin: %s", ", ".join(m.name for m in self.crew.with_body) if self.crew_tex is not None else "keine")
        log.info("Kaminzimmer: Stimmungen %s, Figuren %s, Kerzen %d, Start %s, Baum %s",
                 " ".join(f"{n}:{'ok' if loaded[i] is not None else 'fehlt'}" for i, n in enumerate(DAY_FILES)),
                 "ok" if self.things is not None else "fehlt", len(self.candles), DAY_NAMES[int(self.day) % 4],
                 "an" if self.tree_want else "aus")

    # -- Hilfen ------------------------------------------------------------
    def _weights(self) -> tuple[int, int, float, list[float]]:
        a = int(self.day) % 4
        b = (a + 1) % 4
        mix = _smooth(DAY_HOLD, 1.0, self.day - math.floor(self.day))
        w = [0.0] * 4
        w[a] += 1.0 - mix
        w[b] += mix
        return a, b, mix, w

    def _say(self, text: str, color: tuple = (255, 236, 205)) -> None:
        self.label, self.label_t0, self.label_col = text, time.monotonic(), color

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _one_cheers(self, now: float) -> None:
        sitting = [g for g in self.guests if g.state == "sit"]
        if sitting:
            self.rng.choice(sitting).cheer_until = now + CREW_ONE

    # -- Crew --------------------------------------------------------------
    def _guest_come(self, now: float, seat: int) -> None:
        seated = [g.m for g in self.guests]
        m = self.crew.pick(self.rng, avoid=seated + ([self.guest_left] if self.guest_left else []), body=True)
        if m is None or m in seated:
            m = self.guest_left if (self.guest_left is not None and self.guest_left not in seated) else None
        if m is None:
            return
        back = m is self.guest_left
        self.guests.append(Guest(m, seat, now, self.rng.uniform(0.0, 6.28)))
        self._say(f"{m.name} IST WIEDER DA. MIT GLÜHWEIN." if back else f"{m.name} SETZT SICH DAZU", m.color)
        if m.line and self.rng.random() < 0.6:
            self.say_later = (now + 4.0, f"{m.name} {m.line.upper()}", m.color)
        log.info("%s setzt sich aufs Sofa (Platz %d)", m.name, seat)

    def crew_swap(self) -> None:
        """Ein Gast steht auf, winkt und geht; sein Platz wird danach neu besetzt."""
        now = time.monotonic()
        sitting = [g for g in self.guests if g.state == "sit"]
        if not sitting or any(g.state == "leave" for g in self.guests):
            return
        g = self.rng.choice(sitting)
        g.state, g.t0 = "leave", now
        self._say(f"{g.m.name} HOLT NOCH GLÜHWEIN", g.m.color)
        log.info("%s steht auf", g.m.name)

    def _crew_tick(self, now: float, live: float):
        """Zustand der Gäste -> Liste für uC0..2 / uCP0..2."""
        out = []
        if self.crew_tex is None:
            return out
        sx, sy, sw = self.sofa
        free = [i for i in range(len(self.crew_seats)) if all(g.seat != i for g in self.guests)]
        if len(self.guests) < self.guest_want and free and now >= self.guest_next:
            self._guest_come(now, self.rng.choice(free))
            self.guest_next = now + self.rng.uniform(1.6, 3.0)
        if now >= self.guest_swap_at:
            if self.santa_t0 is None:                                   # solange der Weihnachtsmann da ist, rührt sich keiner
                self.crew_swap()
            self.guest_swap_at = now + self.rng.uniform(*CREW_SWAP) * (0.12 if self.demo else 1.0)
        cheer_all = now < self.crew_cheer_until
        wave_all = now < self.crew_wave_until
        keep = []
        for g in self.guests:
            age = now - g.t0
            dx, dy, sc = self.crew_seats[g.seat]
            x, y, h = sx + dx * sw, sy + dy, self.crew_size * sc
            col, alpha, hop, tilt = crewlib.B_SIT, 1.0, 0.0, 0.0
            if g.state == "come":
                alpha = min(1.0, age / 0.8)
                col = crewlib.B_WAVE if age < CREW_COME - 0.6 else crewlib.B_SIT
                tilt = 0.05 * math.sin(age * 5.0)
                if age >= CREW_COME:
                    g.state = "sit"
            elif g.state == "leave":
                col = crewlib.B_WAVE
                tilt = 0.06 * math.sin(age * 5.0)
                alpha = min(1.0, max(0.0, (CREW_LEAVE - age) / 1.0))
                if age >= CREW_LEAVE:
                    self.guest_left = g.m
                    self.guest_next = now + self.rng.uniform(2.0, 5.0)
                    continue
            if g.state == "sit":
                if cheer_all or now < g.cheer_until:                    # aufspringen und jubeln, kleine Hüpfer
                    col = crewlib.B_CHEER
                    hop = 0.03 * abs(math.sin((now * 5.2) + g.phase))
                    tilt = 0.05 * math.sin(now * 5.2 + g.phase)
                elif wave_all:
                    col = crewlib.B_WAVE
                    tilt = 0.06 * math.sin(now * 4.5 + g.phase)
                else:                                                   # sitzt: wippt sanft im Beat, bei Stille ruhig
                    tilt = (0.008 + 0.028 * live * min(1.0, self.energy * 2.5)) * math.sin(now * 1.9 + g.phase)
                    h *= 1.0 + 0.025 * self.beat_pulse * live
            keep.append(g)
            out.append(((x, y, float(g.m.body(col)), h), (tilt, 1.0, alpha, hop)))
        self.guests = keep
        out.sort(key=lambda e: -e[0][1])                                # hinten (weiter oben) zuerst
        return out[:N_CREW]

    # -- Aktionen ----------------------------------------------------------
    def tree_light(self, auto: bool = False) -> None:
        """ENTER: der Baum geht an (Lichter wachsen von unten zur Spitze, dann zündet der Stern); brennt er schon,
        wechselt das Farbprogramm."""
        now = time.monotonic()
        if not self.tree_want or self.tree_k < 0.3:
            self.tree_want = True
            self.tree_grow = 0.0
            self.star = 0.0
            self.tree_auto_at = None
            self._say("DER BAUM GEHT AN")
            self._led_event("fireside_tree", now + TREE_GROW + 3.0)
            log.info("Der Baum geht an%s", " (von selbst)" if auto else "")
        elif self.tree_grow < 1.0:
            return
        else:
            self.tree_prog = (self.tree_prog + 1) % len(PROG_NAMES)
            self._say(f"LICHTERKETTE: {PROG_NAMES[self.tree_prog]}")
            log.info("Lichterkette: %s", PROG_NAMES[self.tree_prog])
        if not auto:
            self.crew_wave_until = now + CREW_WAVE

    def add_gift(self, auto: bool = False, santa: bool = False) -> None:
        now = time.monotonic()
        if self.gifts_out_t0 is not None:
            return
        used = {g.place for g in self.gifts}
        free = [i for i in range(len(self.gift_places)) if i not in used]
        full = not free
        if full:
            if auto:
                self.gift_at = now + self.rng.uniform(*GIFT_AUTO)
                return
            old = min(self.gifts, key=lambda g: g.t0)                   # kein Platz mehr: das älteste muss weg
            self.gifts.remove(old)
            free = [old.place]
        back = [i for i in free if i < 4]
        place = self.rng.choice(back if back and self.rng.random() < 0.65 else free)   # erst hinten füllen
        have = {g.cell for g in self.gifts}
        cells = [c for c in range(N_GIFTS) if c not in have] or list(range(N_GIFTS))
        cell = self.rng.choice(cells)
        self.gifts.append(Gift(place, cell, now))
        px, py, sc = self.gift_places[place]
        self.plop = (px, py + self.gift_size * sc * FOOT, now, self.rng.uniform(0.0, 6.28))
        self.gift_at = now + self.rng.uniform(*GIFT_AUTO)
        if santa:
            pass                                                         # er sagt nichts
        elif full:
            self._say("KEIN PLATZ MEHR. EINS MUSSTE WEG.")
        elif not auto:
            self._say(GIFT_NAMES[cell] if self.rng.random() < 0.6 else self.rng.choice(GIFT_LINES))
            self._one_cheers(now)
        log.info("Geschenk %d auf Platz %d%s", cell, place, " (von selbst)" if auto else (" (Weihnachtsmann)" if santa else ""))

    def train_lap(self) -> None:
        now = time.monotonic()
        if self.train_fast > 0.0:
            return
        self.train_fast = 2.0 * math.pi
        self.puff_at = now
        self._say("TUUUT.")
        self.whistle = 2                                                 # zwei große Wölkchen
        log.info("Die Eisenbahn dreht eine schnelle Runde")

    def gust(self, direction: float, auto: bool = False) -> None:
        now = time.monotonic()
        self.wind_target = direction * (0.4 if auto else 1.0)
        self.wind_until = now + (5.0 if auto else WIND_SECONDS)
        self.gust_at = now + self.rng.uniform(*GUST_EVERY)
        if not auto:
            self._say("ES ZIEHT. VON LINKS." if direction > 0 else "ES ZIEHT. VON RECHTS.")
            log.info("Windböe nach %s", "rechts" if direction > 0 else "links")

    def window_guest(self, cell: int | None = None) -> None:
        now = time.monotonic()
        slot = next((i for i, g in enumerate(self.win_guests) if g is None), None)
        if slot is None:
            return
        dom = self.day_led if self.day_led >= 0 else int(self.day) % 4
        busy = {g.cell for g in self.win_guests if g is not None}
        if cell is None:
            pool = [c for c in WINDOW_POOL[dom] if c not in busy] or WINDOW_POOL[dom]
            cell = self.rng.choice(pool)
        x0, _, x1, _ = self.window
        cols = max(1, int(round(self.window_grid[0])))
        pane = self.rng.randrange(cols)
        x = x0 + (x1 - x0) * (pane + self.rng.uniform(0.35, 0.65)) / cols     # Mitte einer Scheibe
        g = WinGuest(self.rng, cell, now, x)
        self.win_guests[slot] = g
        if cell in WINDOW_SAY and self.rng.random() < 0.7:
            self.say_later = (now + 1.5, WINDOW_SAY[cell], (225, 235, 255))
        log.info("Vor dem Fenster: Zelle %d (%s)", cell, g.kind)

    def santa(self, auto: bool = False) -> None:
        now = time.monotonic()
        if self.santa_t0 is not None or self.things is None:
            return
        self.santa_t0 = now
        self.santa_gift_done = self.santa_bite_done = False
        self.santa_at = None
        self._say("PSST.", (255, 225, 150))
        self._led_event("fireside_santa", now + SANTA_SECONDS)
        log.info("Der Weihnachtsmann kommt aus dem Kamin%s", " (von selbst)" if auto else "")

    def cat_jump(self) -> None:
        now = time.monotonic()
        if self.cat_state in ("sleep", "stretch") or self.cat_moving is not None or now - self.cat_jump_t0 < CAT_JUMP_SECONDS:
            self.cat_state, self.cat_t0 = "sit", now                    # erst aufwachen
        self.cat_jump_t0 = now

    def _drop(self, now: float) -> None:
        self.glow = 1.0
        self.burst_t0 = now
        self.spark_t0 = now
        self.spark_seed = self.rng.uniform(1.0, 90.0)
        self.star_t0 = now if self.star > 0.5 else self.star_t0
        self.crew_cheer_until = now + CREW_CHEER                         # alle auf dem Sofa jubeln
        if self.cat_state == "sleep":
            self.cat_state, self.cat_t0 = "stretch", now                 # die Katze wird wach
        log.info("Drop: Funken aus dem Kamin, alle Lichter voll")

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.gust(-1.0)
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.gust(1.0)
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.add_gift()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.train_lap()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.tree_light()
        elif ev.key == pygame.K_SPACE:
            self.zoom_target = 1.0
        elif ev.key == pygame.K_BACKSPACE:
            self.zoom_target = 0.0

    # -- Engine ------------------------------------------------------------
    def images(self) -> dict:
        out = {f"uDay{i}Tex": (img if img is not None else self.blank, 1) for i, img in enumerate(self.plates)}
        out["uThingTex"] = (self.things if self.things is not None else self.blank, 1)
        out["uCrewTex"] = (self.crew_tex if self.crew_tex is not None else self.blank, 1)
        return out

    def _tree_level(self) -> float:
        return max(self.tree_k * min(1.0, self.tree_grow), 0.8 * self.glow)

    def led_state(self) -> dict:
        """Für das LED-Programm "xmas" (launcher/ledstream.py): warmes Glutlicht mit der Feuerstufe, bunte Baumlichter,
        nachts dunkler, Schnee treibt mit dem Wind. Kein "program" im Zustand."""
        night = self._weights()[3][3]
        fire = min(1.0, self.fire_lvl + 0.25 * self.bass_s * self.live_s + 0.3 * self.glow)
        return {"fire": fire, "tree": min(1.0, self._tree_level()), "bands": list(self.bands), "night": night,
                "snow": min(1.0, 0.3 + 0.7 * abs(self.wind)), "level": 1.0 - 0.45 * night,
                "sparkle": min(1.0, self.high_s * (0.4 + 0.6 * night) + 0.5 * self.star * self.high_s),
                "burst_t0": self.burst_t0}

    def uniform_names(self):
        names = ["uDay0Tex", "uDay1Tex", "uDay2Tex", "uDay3Tex", "uThingTex", "uCrewTex", "uDay0Size", "uDay1Size", "uDay2Size",
                 "uDay3Size", "uThingSize", "uCrewSize", "uCrewRows", "uSeed", "uDayA", "uDayB", "uDayMix", "uAmb", "uOut",
                 "uLight", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse", "uZoom", "uGlow", "uCal", "uFire",
                 "uWin", "uWinGrid", "uTree", "uSofa", "uTrack", "uFront", "uGifts", "uSeats", "uFireK", "uFireT", "uEmber",
                 "uBurst", "uTreeK", "uTreeK2", "uBands0", "uBands1", "uSnow", "uSprBox", "uPlop", "uSanta", "uCan0", "uCan1",
                 "uCan2", "uCanK", "uCanBox", "uCrewBox", "uCalA", "uCalB"]
        names += [f"uS{i}" for i in range(N_SPR)] + [f"uSP{i}" for i in range(N_SPR)]
        names += [f"uPuff{i}" for i in range(N_PUFF)]
        names += [f"uC{i}" for i in range(N_CREW)] + [f"uCP{i}" for i in range(N_CREW)]
        return tuple(names)

    def _mood_changed(self, dom: int, first: bool, now: float) -> None:
        self.day_led = dom
        wled.apply_mode_async(DAY_LED[dom])
        self.led_back_at = None
        if first:
            return
        self.day_shown_t0 = now
        log.info("Stimmung: %s", DAY_NAMES[dom])
        if dom == 0:                                                     # ein neuer Tag: Baum aus, die Geschenke sind ausgepackt
            self.tree_want = False
            self.cookie_gone = False
            if self.gifts:
                self.gifts_out_t0 = now
                self.say_later = (now + 5.5, "ALLES AUSGEPACKT. VON VORN.", (255, 236, 205))
        elif dom == 1 and not self.tree_want:
            self.tree_auto_at = now + (2.0 if self.demo else TREE_AUTO_AFTER)
        elif dom == 3 and self.santa_t0 is None and not self.demo and self.rng.random() < SANTA_CHANCE:
            self.santa_at = now + self.rng.uniform(20.0, max(30.0, 0.5 * self.cycle))

    def _fire_event(self, name: str, now: float) -> None:
        acts = {"tree": self.tree_light, "gift": self.add_gift, "train": self.train_lap, "santa": self.santa,
                "drop": lambda: self._drop(now), "gust": lambda: self.gust(self.rng.choice((-1.0, 1.0))),
                "left": lambda: self.gust(-1.0), "right": lambda: self.gust(1.0), "crew": self.crew_swap,
                "guest": self.window_guest, "cat": self.cat_jump, "zoom": lambda: setattr(self, "zoom_target", 1.0),
                "back": lambda: setattr(self, "zoom_target", 0.0)}
        acts.get(name, lambda: log.warning("Ereignis %s unbekannt", name))()

    def _santa_pose(self, age: float, now: float):
        """Ablauf des Besuchs -> (x, Fußlinie y, Größe, Neigung, Deckkraft, Glitzer im Kamin, Glitzer um ihn)."""
        fx, fy, fw, fh = self.fire
        stop_x, plate_x = self.santa_stop, self.plate_pos[0] + 0.035
        out_x = fx + 0.5 * fw + 0.02                                    # neben der Kaminöffnung
        tip = lambda k: (0.012 * abs(math.sin(now * 7.0)) * k, 0.05 * math.sin(now * 7.0) * k)   # Schleichen: kleine Hüpfer, Wackeln
        if age < 1.4:                                                    # Goldglitzer im Kamin
            return fx, fy + 0.02, 0.7, 0.0, 0.0, _smooth(0.0, 1.2, age), 0.0
        if age < 2.6:                                                    # er erscheint in der Öffnung und steigt heraus
            k = _smooth(1.4, 2.6, age)
            return fx + (out_x - fx) * k, fy + 0.02 + (self.santa_y - fy - 0.02) * k, 0.7 + 0.3 * k, 0.0, min(1.0, (age - 1.4) / 0.6), 1.0 - 0.6 * k, 0.9
        if age < 6.0:                                                    # schleicht zum Baum
            k = _smooth(2.6, 6.0, age)
            hop, tilt = tip(1.0)
            return out_x + (stop_x - out_x) * k, self.santa_y + hop, 1.0, tilt, 1.0, 0.25, 0.45
        if age < 7.6:                                                    # beugt sich vor, legt das Geschenk ab
            k = math.sin(math.pi * (age - 6.0) / 1.6)
            return stop_x, self.santa_y, 1.0, -0.28 * k, 1.0, 0.2, 0.7
        if age < 10.4:                                                   # zurück zum Teller
            k = _smooth(7.6, 10.4, age)
            hop, tilt = tip(1.0)
            return stop_x + (plate_x - stop_x) * k, self.santa_y + hop, 1.0, tilt, 1.0, 0.25, 0.45
        if age < 12.0:                                                   # isst ein Plätzchen (nickt)
            return plate_x, self.santa_y, 1.0, 0.1 * math.sin((age - 10.4) * 9.0), 1.0, 0.3, 0.5
        if age < 13.0:                                                   # zum Kamin
            k = _smooth(12.0, 13.0, age)
            hop, tilt = tip(1.0 - k)
            return plate_x + (out_x - plate_x) * k, self.santa_y + hop, 1.0, tilt, 1.0, 0.5 + 0.5 * k, 0.6
        k = _smooth(13.0, SANTA_SECONDS - 0.2, age)                      # und den Schornstein hinauf
        return out_x + (fx - out_x) * k, self.santa_y + (fy + 0.3 * fh - self.santa_y) * k, 1.0 - 0.35 * k, 0.0, 1.0 - _smooth(0.45, 1.0, k), 1.0 - 0.5 * k, 1.0 - k

    def _win_pose(self, g: WinGuest, now: float, new_beat: bool):
        """Lage eines Fenstergasts -> ((x, y, Zelle, halbe Höhe), (Drehung, Spiegel, Deckkraft, Art)) oder None, wenn er weg ist."""
        x0, y0, x1, y1 = self.window
        ww, wh = x1 - x0, y1 - y0
        p = (now - g.t0) / g.dur
        if p >= 1.0:
            return None
        face = 1.0 if self.guests_right else -1.0
        if g.kind == "peek":                                             # taucht von unten auf, schaut herein, duckt sich wieder
            half = wh * 0.3
            k = _smooth(0.0, 0.14, p) * (1.0 - _smooth(0.86, 1.0, p))
            y = y0 + half * (-1.05 + 1.75 * k) + 0.006 * math.sin(now * 1.7 + g.seed)
            rot = (0.13 * math.sin(now * 5.0) if g.cell == CELL_SNOWMAN else 0.06 * math.sin(now * 1.1 + g.seed)) * k
            return (g.x, y, float(g.cell), half), (rot, 1.0, 1.0, M_WIN)
        if g.kind == "walk":                                             # die Laterne wird unten am Fenster vorbeigetragen
            half = wh * 0.2
            x = (x0 - 0.06 + (ww + 0.12) * p) if g.dir > 0 else (x1 + 0.06 - (ww + 0.12) * p)
            y = y0 + half * 0.5 + 0.012 * abs(math.sin(now * 3.2 + g.seed))
            return (x, y, float(g.cell), half), (0.16 * math.sin(now * 2.4 + g.seed), 1.0, 1.0, M_LAMP)
        if g.kind == "perch":                                            # das Rotkehlchen landet auf dem Sims, hüpft, fliegt weiter
            half = wh * 0.1
            sill = y0 + half * FOOT
            if p < 0.15:
                k = _smooth(0.0, 0.15, p)
                x, y = g.x - g.dir * 0.14 * (1.0 - k), sill + 0.2 * (1.0 - k) * (1.0 - k) + 0.01 * math.sin(now * 22.0)
                return (x, y, float(g.cell), half), (0.25 * math.sin(now * 22.0), g.dir * face, min(1.0, p * 20.0), M_WIN)
            if p > 0.85:
                k = _smooth(0.85, 1.0, p)
                x, y = g.x + g.dir * 0.16 * k, sill + 0.24 * k * k + 0.01 * math.sin(now * 22.0)
                return (x, y, float(g.cell), half), (0.25 * math.sin(now * 22.0), g.dir * face, min(1.0, (1.0 - p) * 20.0), M_WIN)
            if new_beat and self.rng.random() < 0.35:
                g.hops = now
            hp = (now - g.hops) / 0.28
            hop = 0.02 * math.sin(math.pi * hp) if 0.0 <= hp < 1.0 else 0.0
            look = 1.0 if math.sin(now * 0.9 + g.seed) > 0.0 else -1.0  # dreht das Köpfchen
            return (g.x, sill + hop, float(g.cell), half), (0.0, look * face, 1.0, M_WIN)
        if g.kind == "sky":                                              # der Schlitten zieht in einem Bogen über den Himmel
            half = wh * 0.13
            x = (x0 - 0.05 + (ww + 0.1) * p) if g.dir > 0 else (x1 + 0.05 - (ww + 0.1) * p)
            y = y0 + wh * (0.6 + 0.2 * math.sin(math.pi * p))
            return (x, y, float(g.cell), half), (-0.3 * math.cos(math.pi * p) * g.dir, g.dir * face, 1.0, M_WIN)
        if g.kind == "moon":                                             # der Mond mit der Schlafmütze wandert langsam durchs Fenster
            half = wh * 0.16
            x = x0 + ww * (0.18 + 0.64 * (p if g.dir > 0 else 1.0 - p))
            y = y0 + wh * (0.68 + 0.12 * math.sin(math.pi * p))
            return (x, y, float(g.cell), half), (0.06 * math.sin(now * 0.5 + g.seed), 1.0, min(1.0, p * 10.0, (1.0 - p) * 10.0), M_SKY)
        half = wh * 0.1                                                  # Sternschnuppe: schräg durch den oberen Teil
        sx = x0 + ww * (0.5 + (0.3 - 0.55 * p) * g.dir + 0.1 * math.sin(g.seed))
        sy = y0 + wh * (0.9 - 0.3 * p)
        return (sx, sy, float(g.cell), half), (0.0, -g.dir * face, math.sin(math.pi * p), M_SKY)

    def uniforms(self, t: float, f) -> dict:
        now = time.monotonic()
        dt = min(0.1, now - self.last)
        self.last = now
        silent = bool(getattr(f, "silent", True))
        live = 0.0 if silent else 1.0
        bass = float(getattr(f, "bass", 0.0)) * live
        mid = float(getattr(f, "mid", 0.0)) * live
        high = float(getattr(f, "high", 0.0)) * live
        beat = float(getattr(f, "beat", 0.0)) * live
        rms = float(getattr(f, "rms", 0.0)) * live
        self.bass_s += (bass - self.bass_s) * min(1.0, dt / 0.25)
        self.mid_s += (mid - self.mid_s) * min(1.0, dt / 0.5)
        self.high_s += (high - self.high_s) * min(1.0, dt / 0.25)
        self.live_s += (live - self.live_s) * min(1.0, dt / (0.8 if live else 3.0))
        e_fast = self.energy + (rms - self.energy) * min(1.0, dt / 0.3)
        self.energy += (rms - self.energy) * min(1.0, dt / 2.5)
        spec = getattr(f, "spectrum", None)
        if spec is not None and len(spec) >= N_ROWS and live:
            n = len(spec) // N_ROWS
            for i in range(N_ROWS):
                v = min(1.0, float(np.mean(spec[i * n:(i + 1) * n])) * (1.15 + 0.1 * i))
                rate = 0.06 if v > self.bands[i] else 0.35
                self.bands[i] += (v - self.bands[i]) * min(1.0, dt / rate)
        else:
            for i in range(N_ROWS):
                self.bands[i] += (0.0 - self.bands[i]) * min(1.0, dt / 0.6)
        new_beat = beat > 0.5 and now - self.last_beat > 0.25
        if new_beat:
            self.last_beat = now
            self.beat_pulse = 1.0
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.6)
        # Schritt der Lichterkette: je Beat, ohne erkannten Beat gemächlich von selbst
        if new_beat or now - self.step_t0 > (1.2 if live else 2.4):
            self.step = (self.step + 1) % 240
            self.step_t0 = now
        if live and self.energy > 0.03 and e_fast < 0.5 * self.energy:
            self.quiet_since = self.quiet_since or now
            if now - self.quiet_since > 0.4:
                self.drop_armed = True
        else:
            self.quiet_since = None
        if self.drop_armed and beat > 0.5 and e_fast > 1.05 * self.energy and now - self.last_drop > 20.0:
            self.drop_armed = False
            self.last_drop = now
            self._drop(now)
        self.glow = max(0.0, self.glow - dt / GLOW_DECAY)
        # ---- Stimmung: läuft fließend, Zustandsprofil der LEDs beim Wechsel der vorherrschenden Stimmung
        if self.day_fixed is None:
            self.day = (self.day + dt / self.cycle) % 4.0
        da, db, mix, w = self._weights()
        night = w[3]
        dom = db if mix > 0.5 else da
        if dom != self.day_led:
            self._mood_changed(dom, self.day_led < 0, now)
        if self.say_later is not None and now >= self.say_later[0]:
            self._say(self.say_later[1], self.say_later[2])
            self.say_later = None
        # ---- Wind: Knüppel, Böen von selbst, sonst ein Hauch
        if now >= self.wind_until:
            self.wind_target = 0.07 * math.sin(now * 0.05 + self.seed)
            if now >= self.gust_at:
                self.gust(self.rng.choice((-1.0, 1.0)), auto=True)
        self.wind += (self.wind_target - self.wind) * min(1.0, dt / 1.4)
        self.snow_t += dt * (0.055 + 0.03 * abs(self.wind) + 0.012 * self.mid_s)
        self.snow_x += dt * 0.22 * self.wind
        self.zoom += (self.zoom_target - self.zoom) * min(1.0, dt / ZOOM_TAU)
        # ---- Ereignisse: Demo, Testhaken, Automatik
        if self.demo and now >= self.demo_next:
            self._fire_event(self.demo_seq[self.demo_i % len(self.demo_seq)], now)
            self.demo_i += 1
            self.demo_next = now + 3.0
        if self.test_events and now >= self.test_at:                     # KITT_FIRESIDE_EVENT: der Reihe nach auslösen
            self._fire_event(self.test_events.pop(0), now)
            self.test_at = now + 3.0
        if self.tree_auto_at is not None and now >= self.tree_auto_at:
            self.tree_auto_at = None
            if not self.tree_want:
                self.tree_light(auto=True)
        if now >= self.gift_at:
            if live and self.energy > 0.12 and self.santa_t0 is None:
                self.add_gift(auto=True)
            else:
                self.gift_at = now + 5.0
        if now >= self.win_at:
            self.window_guest()
            self.win_at = now + self.rng.uniform(*WINDOW_EVERY) * (0.25 if self.demo else 1.0)
        if self.santa_at is not None and now >= self.santa_at:
            if night > SANTA_MIN_NIGHT:
                self.santa(auto=True)
                if self.day_fixed is not None:
                    self.santa_at = now + self.rng.uniform(*SANTA_FIXED)
            else:
                self.santa_at = None
        # ---- Weihnachtsmann
        santa_spr = None
        santa_fx = (0.0, -9.0, 0.0, 0.0)
        chimney_glitter = 0.0
        if self.santa_t0 is not None:
            age = now - self.santa_t0
            if age >= SANTA_SECONDS:
                self.santa_t0 = None
                self.say_later = (now + 1.5, "EIN PLÄTZCHEN FEHLT.", (255, 236, 205))
            else:
                sx, sy, sc, tilt, alpha, chimney_glitter, around = self._santa_pose(age, now)
                half = self.santa_size * sc
                if alpha > 0.0:
                    santa_spr = (sy, (sx, sy + half * 0.92, float(CELL_SANTA), half), (tilt, 1.0, alpha, M_SANTA))
                santa_fx = (sx, sy + half * 0.92, around * min(1.0, alpha * 2.0 + 0.2), half)
                if age >= 6.8 and not self.santa_gift_done:
                    self.santa_gift_done = True
                    self.add_gift(santa=True)
                if age >= 11.2 and not self.santa_bite_done:
                    self.santa_bite_done = True
                    self.cookie_gone = True
                    px, py, ps = self.plate_pos
                    self.plop = (px, py + ps * FOOT, now, self.rng.uniform(0.0, 6.28))   # Krümel
        # ---- Feuer: Stufe folgt der Energie träge, Stille = nur Glut; beim Besuch duckt es sich ganz
        target = FIRE_IDLE + live * (0.17 + 0.8 * min(1.0, self.energy * 1.5))
        tau = FIRE_RISE if target > self.fire_lvl else FIRE_FALL
        if self.santa_t0 is not None:
            target, tau = 0.0, 0.7
        self.fire_lvl += (target - self.fire_lvl) * min(1.0, dt / tau)
        lvl = min(1.0, self.fire_lvl + 0.3 * self.glow * (0.0 if self.santa_t0 is not None else 1.0)) * (1.0 - 0.3 * abs(self.wind))
        flare = self.bass_s * self.live_s * (0.0 if self.santa_t0 is not None else 1.0)
        self.fire_t += dt * (0.8 + 0.7 * lvl)
        # ---- Baum: an/aus, Wuchs von unten nach oben, dann zündet der Stern
        if self.tree_want:
            self.tree_k += (1.0 - self.tree_k) * min(1.0, dt / 0.3)
            if self.tree_grow < 1.0:
                self.tree_grow = min(1.0, self.tree_grow + dt / TREE_GROW)
                if self.tree_grow >= 1.0:
                    self.star_t0 = now
                    self.burst_t0 = now
                    log.info("Der Stern zündet")
            if self.tree_grow >= 1.0:
                self.star += (1.0 - self.star) * min(1.0, dt / 0.35)
        else:
            self.tree_k = max(0.0, self.tree_k - dt / TREE_FADE)
            self.star = max(0.0, self.star - dt / (TREE_FADE * 0.6))
            if self.tree_k <= 0.0:
                self.tree_grow = 0.0
        star_age = now - self.star_t0
        row = [(1.0 - self.live_s) * 0.6 + self.live_s * (0.32 + 0.9 * b) for b in self.bands]
        row = [min(1.25, max(r, 1.2 * self.glow)) for r in row]
        # ---- Figuren
        spr = [(0.0, -9.0, 0.0, 0.0)] * N_SPR
        par = [(0.0, 1.0, 0.0, 0.0)] * N_SPR
        room: list[tuple] = []                                           # (Fußlinie, (x, y, Zelle, halbe Höhe), (Drehung, Spiegel, Deckkraft, Art))
        # Gäste vor dem Fenster
        for i, g in enumerate(self.win_guests):
            if g is None:
                continue
            pose = self._win_pose(g, now, new_beat)
            if pose is None:
                self.win_guests[i] = None
                continue
            spr[SL_WIN + i], par[SL_WIN + i] = pose
        # Geschenke: ploppen mit Federn auf, am neuen Tag verschwinden sie
        gone = 1.0
        if self.gifts_out_t0 is not None:
            gone = 1.0 - (now - self.gifts_out_t0) / 3.0
            if gone <= 0.0:
                self.gifts, self.gifts_out_t0, gone = [], None, 0.0
        for g in self.gifts:
            px, py, sc = self.gift_places[g.place]
            a = now - g.t0
            pop = max(0.0, 1.0 - math.exp(-a * 9.0) * math.cos(a * 15.0))
            half = self.gift_size * sc * pop
            if half > 0.001:
                room.append((py, (px, py + half * FOOT, float(g.cell), half), (0.05 * math.exp(-a * 4.0) * math.sin(a * 20.0), 1.0, gone, M_ROOM)))
        # Plätzchenteller: steht ab Heiligabend da
        plate_a = min(1.0, w[2] + w[3]) * (0.55 if self.cookie_gone else 1.0)
        if plate_a > 0.01:
            px, py, ps = self.plate_pos
            room.append((py, (px, py + ps * FOOT, float(CELL_PLATE), ps), (0.0, 1.0, plate_a, M_ROOM)))
        # Eisenbahn: drei Wagen auf der Gleis-Ellipse, hinten hinter dem Baum; Tempo mit der Energie
        v_target = TRAIN_IDLE + self.live_s * (0.2 + TRAIN_ENERGY * min(1.0, self.energy * 1.4))
        if self.train_fast > 0.0:
            v_target = 2.0 * math.pi / TRAIN_LAP
        self.train_v += (v_target - self.train_v) * min(1.0, dt / 0.6)
        da_ = self.train_v * dt
        self.train_a = (self.train_a + da_) % (2.0 * math.pi)
        if self.train_fast > 0.0:
            self.train_fast = max(0.0, self.train_fast - da_)
        tcx, tcy, trx, try_ = self.track
        gap = 2.25 * self.train_size / ((16.0 / 9.0) * max(0.02, trx))
        loco_top = (tcx, tcy)
        for k, cell in enumerate((CELL_LOCO, CELL_WAGON, CELL_CABOOSE)):
            a = self.train_a - k * gap
            sn, cs = math.sin(a), math.cos(a)
            half = self.train_size * (1.0 - 0.16 * sn)
            foot = tcy + try_ * sn
            x = tcx + trx * cs
            heading = (1.0 if sn < 0.0 else -1.0) * (1.0 if self.train_right else -1.0)   # vorn fährt sie nach rechts
            squash = 1.0 / max(0.38, abs(sn))                                             # in den Kurven von vorn/hinten: schmaler
            room.append((foot, (x, foot + half * FOOT, float(cell), half), (0.0, heading * squash, 1.0, M_BEHIND if sn > 0.0 else M_ROOM)))
            if k == 0:
                loco_top = (x, foot + half * 1.55)
        # Dampfwölkchen der Lok
        if self.train_v > 0.14 and now >= self.puff_at:
            fast = self.train_fast > 0.0
            big = fast and self.whistle > 0
            if big:
                self.whistle -= 1
            self.puffs.append({"x": loco_top[0], "y": loco_top[1], "t0": now, "size": 0.03 if big else (0.016 if fast else 0.011),
                               "life": 1.6 if big else 1.2})
            self.puffs = self.puffs[-N_PUFF:]
            self.puff_at = now + (0.3 if fast else 1.5 / max(0.3, self.train_v * 2.0))
        self.puffs = [p for p in self.puffs if now - p["t0"] < p["life"]]
        # Katze: schläft bei Stille vor dem Kamin, mit der Musik geht sie zum Baum und springt selten nach einer Kugel
        lively = live > 0.5 and self.energy > 0.2
        if lively:
            self.music_since = self.music_since or now
            self.calm_since = None
        elif not live or self.energy < 0.12:
            self.calm_since = self.calm_since or now
            self.music_since = None
        music_for = now - self.music_since if self.music_since else 0.0
        calm_for = now - self.calm_since if self.calm_since else 0.0
        k_time = 0.25 if self.demo else 1.0
        if self.cat_moving is not None:                                  # Platzwechsel: ausblenden, drüben einblenden
            mt = now - self.cat_moving
            if mt < 0.8:
                self.cat_alpha = 1.0 - mt / 0.8
            else:
                if not self.cat_swapped:
                    self.cat_place = 1 - self.cat_place
                    self.cat_swapped = True
                self.cat_alpha = min(1.0, (mt - 0.8) / 0.8)
                if mt >= 1.6:
                    self.cat_moving = None
                    self.cat_swapped = False
                    self.cat_state, self.cat_t0 = "sit", now
        elif self.cat_state == "sleep":
            if music_for > CAT_WAKE * k_time:
                self.cat_state, self.cat_t0 = "stretch", now
        elif self.cat_state == "stretch":
            if now - self.cat_t0 > CAT_STRETCH:
                self.cat_state, self.cat_t0 = "sit", now
        elif self.cat_state == "sit":
            if self.cat_place == 0:
                if music_for > CAT_GO * k_time and now - self.cat_t0 > 3.0 and self.santa_t0 is None:
                    self.cat_moving = now
                elif calm_for > CAT_SLEEP and now - self.cat_t0 > 4.0:
                    self.cat_state, self.cat_t0 = "sleep", now
            else:
                if calm_for > CAT_HOME:
                    self.cat_moving = now
                elif new_beat and self.energy > 0.3 and now - self.cat_jump_t0 > CAT_JUMP_GAP and \
                        self.rng.random() < CAT_JUMP_CHANCE * (3.0 if self.demo else 1.0):
                    self.cat_jump_t0 = now
                    if self.rng.random() < 0.3:
                        self._say("DIE KATZE HAT ES AUF DIE KUGEL ABGESEHEN")
        cx_, cy_, ch_ = self.cat if self.cat_place == 0 else self.cat_tree
        jp = (now - self.cat_jump_t0) / CAT_JUMP_SECONDS
        cat_cell, cat_hop, cat_rot = {"sleep": CELL_CAT_SLEEP, "stretch": CELL_CAT_STRETCH}.get(self.cat_state, CELL_CAT_SIT), 0.0, 0.0
        cat_h = ch_
        if self.cat_state == "sleep":
            cat_h = ch_ * (1.0 + 0.025 * math.sin(now * 1.4))            # atmet
        if 0.0 <= jp < 1.0 and self.cat_state == "sit" and self.cat_moving is None:
            cat_cell, cat_hop = CELL_CAT_JUMP, 0.075 * math.sin(math.pi * jp)
            cat_rot = 0.18 * math.cos(math.pi * jp)
        room.append((cy_, (cx_, cy_ + cat_h * FOOT + cat_hop, float(cat_cell), cat_h), (cat_rot, 1.0, self.cat_alpha, M_ROOM)))
        if santa_spr is not None:
            room.append(santa_spr)
        room.sort(key=lambda e: -e[0])                                   # hinten (Fußlinie weiter oben) zuerst
        for i, (_, s_, p_) in enumerate(room[:N_SPR - SL_ROOM]):
            spr[SL_ROOM + i], par[SL_ROOM + i] = s_, p_
        # Hüllrechteck der Figuren im Zimmer samt Dampf und Glitzer (der Shader überspringt die Schleife außerhalb)
        asp = 16.0 / 9.0
        box = [9.0, 9.0, -9.0, -9.0]
        for s_ in spr[SL_ROOM:]:
            if s_[3] > 0.0:
                my = s_[3] * 1.5
                mx = my / asp * 1.9
                box = [min(box[0], s_[0] - mx), min(box[1], s_[1] - my), max(box[2], s_[0] + mx), max(box[3], s_[1] + my)]
        puffs = []
        for p in self.puffs:
            k = (now - p["t0"]) / p["life"]
            py = p["y"] + 0.07 * k
            px = p["x"] + 0.02 * self.wind * k
            r = p["size"] * 2.6
            puffs.append((px, py, k, p["size"]))
            box = [min(box[0], px - r / asp), min(box[1], py - r), max(box[2], px + r / asp), max(box[3], py + r)]
        while len(puffs) < N_PUFF:
            puffs.append((0.0, -9.0, -1.0, 0.0))
        plop_age = now - self.plop[2]
        plop = (self.plop[0], self.plop[1], plop_age if 0.0 <= plop_age < 0.9 else -1.0, self.plop[3])
        # ---- Crew auf dem Sofa, eigenes Hüllrechteck
        crew_spr = self._crew_tick(now, live)
        cbox = [9.0, 9.0, -9.0, -9.0]
        for (cx, cy, _, ch), (_, _, _, hop) in crew_spr:
            hw = ch * 0.8 / asp
            cbox = [min(cbox[0], cx - hw), min(cbox[1], cy - 0.14 * ch), max(cbox[2], cx + hw), max(cbox[3], cy + hop + 1.2 * ch)]
        # ---- Licht der Stimmung
        mixc = lambda tab: tuple(sum(w[i] * tab[i][c] for i in range(4)) for c in range(len(tab[0])))
        amb, outc, can_on = mixc(AMBIENT), mixc(OUTSIDE), mixc(CANDLE_ON)
        fire_show = sum(w[i] * FIRE_SHOW[i] for i in range(4))
        tree_show = sum(w[i] * TREE_SHOW[i] for i in range(4))
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async(DAY_LED[self.day_led])
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        spark_age = now - self.spark_t0
        can = [c for xy in self.candles for c in xy] + [0.0, -9.0] * (6 - len(self.candles))
        cbx = [9.0, 9.0, -9.0, -9.0]
        for cx, cy in self.candles:
            cbx = [min(cbx[0], cx - 0.07), min(cbx[1], cy - 0.1), max(cbx[2], cx + 0.07), max(cbx[3], cy + 0.14)]
        seats = [self.crew_seats[i][0] if i < len(self.crew_seats) else 9.0 for i in range(3)]
        out = {
            "uThingSize": size(self.things), "uCrewSize": size(self.crew_tex), "uCrewRows": float(self.crew.rows),
            "uSeed": self.seed, "uDayA": float(da), "uDayB": float(db), "uDayMix": mix, "uAmb": amb, "uOut": outc,
            "uLight": (fire_show, tree_show), "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s,
            "uEnergy": self.energy, "uLive": self.live_s, "uBeatPulse": self.beat_pulse, "uZoom": self.zoom,
            "uGlow": self.glow, "uCal": self.cal, "uFire": self.fire, "uWin": self.window, "uWinGrid": self.window_grid,
            "uTree": self.tree, "uSofa": self.sofa, "uTrack": self.track, "uFront": self.front, "uGifts": self.gift_box,
            "uSeats": tuple(seats), "uFireK": (lvl, flare, self.wind, chimney_glitter), "uFireT": self.fire_t % 1000.0,
            "uEmber": self.ember,
            "uBurst": (spark_age if 0.0 <= spark_age < BURST_SECONDS else -1.0, self.spark_seed, 1.0, 0.0),
            "uTreeK": (self.tree_k, self.tree_grow, float(self.tree_prog), float(self.step)),
            "uTreeK2": (now - self.step_t0, min(1.0, 1.2 * self.glow), self.star,
                        star_age if 0.0 <= star_age < STAR_FLASH else -1.0),
            "uBands0": tuple(row[0:4]), "uBands1": tuple(row[4:8]),
            "uSnow": (self.snow_t % 500.0, self.snow_x % 500.0, 0.5 + 0.3 * min(1.0, abs(self.wind)), self.wind),
            "uSprBox": tuple(box), "uPlop": plop, "uSanta": santa_fx,
            "uCan0": tuple(can[0:4]), "uCan1": tuple(can[4:8]), "uCan2": tuple(can[8:12]),
            "uCanK": (float(len(self.candles)), can_on[0], can_on[1], 0.0), "uCanBox": tuple(cbx),
            "uCrewBox": tuple(cbox),
            "uCalA": (self.cat[0], self.cat[1], self.cat_tree[0], self.cat_tree[1]),
            "uCalB": (self.plate_pos[0], self.plate_pos[1], self.santa_y, self.santa_stop),
        }
        for i in range(N_CREW):
            sp_, pp_ = crew_spr[i] if i < len(crew_spr) else ((0.0, -9.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0))
            out[f"uC{i}"] = sp_
            out[f"uCP{i}"] = pp_
        for i, img in enumerate(self.plates):
            out[f"uDay{i}Size"] = size(img)
        for i in range(N_SPR):
            out[f"uS{i}"] = spr[i]
            out[f"uSP{i}"] = par[i]
        for i in range(N_PUFF):
            out[f"uPuff{i}"] = puffs[i]
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        out = []
        dt_ = now - self.day_shown_t0
        if dt_ < 6.0:
            a = min(1.0, dt_ / 1.5) * min(1.0, (6.0 - dt_) / 2.0)
            out.append((DAY_NAMES[self.day_led], 0.05, 0.5, 0.845, (255, 240, 215), 0.7 * a))
            out.append((DAY_LINES[self.day_led], 0.022, 0.5, 0.805, (255, 240, 215), 0.55 * a))
        out.append(("K A M I N Z I M M E R", 0.02, 0.5, 0.955, (255, 232, 200), 0.35))
        lt = now - self.label_t0
        if lt < 3.2:
            a = min(1.0, lt / 0.5) * min(1.0, (3.2 - lt) / 1.2)
            out.append((self.label, 0.026, 0.5, 0.905, self.label_col, 0.7 * a))
        return out
