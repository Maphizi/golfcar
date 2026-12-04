"""Wolkenwiese (Taste 6 im Thema REGENBOGENLAND, Gegenstück zum Lagerfeuer). Das ruhige Programm.

Picknick auf einer Wolkenwiese hoch über dem Regenbogenland. Dieselbe Szene in vier Tageszeiten
(assets/rainbow/meadow_dawn|day|sunset|night.png, deckungsgleich); die Tageszeit `day` 0..4 läuft fließend (0 Morgen,
1 Tag, 2 Abend, 3 Nacht), je Tageszeit cycle_minutes, davon die zweite Hälfte als weiche Überblendung ins nächste Bild.
Im Shader: Regenbogen über dem Horizont (sieben Bänder, wird mit der Energie heller und breiter, bei Stille fast weg),
treibende Wolken (Tempo mit den Mitten und dem Wind), Sonnenstrahlen am Tag, nachts funkelnde Sterne (Höhen), Mondschein,
Glühwürmchen und Sternschnuppen, Gras und Blumen wippen sanft auf den Beat. Himmel und Wiese kommen aus einer kleinen
Maske, die beim Start aus dem Tagbild gerechnet wird (R = Himmel, G = Grün; im Bild-Cache).
Figuren aus assets/rainbow/meadow_things.png (8x3 à 192): Ballons steigen auf (OBEN, von selbst selten, beim Drop alle),
ein Schaf hüpft im Takt hinter der Decke über die Wiese (UNTEN), Schmetterlinge am Tag (Anzahl mit den Höhen) und eine
Hummel, Vögel, ein Drachen steigt bei Wind (LINKS/RECHTS = Wind: Wolken, Ballons, Drachen treiben), von selbst ziehen
Heißluftballon, Zeppelin, Papierflieger und Wolken mit Gesicht durch den Himmel, nachts selten das Einhorn
(assets/rainbow/hero_unicorn.png, 8x1 à 256, Galopp) mit Regenbogenschweif. ENTER = ein zweiter Regenbogen wächst von
links nach rechts, SPACE/BACKSPACE = Blick in den Himmel und zurück. Kein Blitz, kein Stroboskop: alles weich.
Auf der Picknickdecke (blanket) sitzt die Crew (visualizers/engine/crew.py, Bogen crew_body.png): zwei bis drei
Kumpels (Spalte 2 = sitzt) wippen im Beat, bekommen das Licht der Tageszeit und nachts warmen Laternenschein, die
Besetzung wechselt alle paar Minuten (einer steht auf und winkt, ein anderer setzt sich dazu). Drop = alle springen auf
und jubeln, ENTER = alle winken, OBEN = einer jubelt. Selten reitet einer auf dem Hüpf-Einhorn (Spalte 3) im Takt quer
über die Wiese. Ohne Crew-Bögen (oder KITT_NO_CREW=1) bleibt die Decke leer.
Test: python -m visualizers.engine cloudmeadow --test-signal --demo   (KITT_MEADOW_DAY=3 hält die Tageszeit fest;
      KITT_MEADOW_EVENT=crew|drop|enter|up|swap löst nach KITT_MEADOW_AT 3 s den Ausritt bzw. die Taste aus)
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

from visualizers.engine import blobs, images
from visualizers.engine import crew as crewlib

from launcher import wled

log = logging.getLogger("cloudmeadow")
ASSETS = Path(os.environ.get("KITT_MEADOW_ASSETS", "") or Path(__file__).resolve().parents[2] / "assets" / "rainbow")   # Umgebungsvariable nur für Tests
DAY_FILES = ["dawn", "day", "sunset", "night"]
DAY_NAMES = ["MORGEN", "TAG", "ABEND", "NACHT"]
DAY_LED = ["cloudmeadow_dawn", "cloudmeadow_day", "cloudmeadow_sunset", "cloudmeadow_night"]
DAY_HOLD = 0.45                       # Anteil der Tageszeit, in dem das Bild steht, danach weiche Überblendung
DEMO_CYCLE = 12.0                     # Sekunden je Tageszeit in der Demo
AMBIENT = [(1.0, 0.88, 0.84), (1.0, 1.0, 1.0), (1.0, 0.8, 0.68), (0.4, 0.48, 0.8)]       # Licht auf den Figuren
CLOUD_COL = [(1.0, 0.84, 0.8), (1.0, 1.0, 1.0), (1.0, 0.68, 0.55), (0.26, 0.31, 0.52)]   # Farbe der treibenden Wolken
MASK_W, MASK_H = 320, 180
# Slots der Figuren im Shader (uS0..uS20 = x, y, Zelle, halbe Höhe; uSP0..20 = Drehung, Spiegel, Deckkraft, hinter Vordergrund)
N_SPR = 21
SL_SKY, SL_BIRD, SL_KITE, SL_BALLOON, SL_FLY, SL_SHEEP = 0, 2, 4, 5, 15, 20
N_BALLOONS, N_FLYERS, N_BIRDS, N_TRAVEL = 10, 5, 2, 2
CELL_SHEEP, CELL_SHEEP_JUMP, CELL_FLY_OPEN, CELL_FLY_SHUT, CELL_BEE, CELL_BIRD, CELL_KITE = 8, 9, 10, 11, 12, 13, 14
CELL_HOTAIR, CELL_ZEPPELIN, CELL_PLANE, CELL_CLOUD, CELL_CLOUD_SLEEP, CELL_SUN, CELL_MOON, CELL_STAR = 16, 17, 18, 19, 20, 21, 22, 23
BALLOON_AUTO = (35.0, 80.0)           # Ballons steigen von selbst (nur mit Musik)
SHEEP_AUTO = (70.0, 160.0)
TRAVEL_EVERY = (30.0, 70.0)           # Heißluftballon, Zeppelin, Papierflieger, Wolken mit Gesicht
BIRD_EVERY = (18.0, 45.0)
GUST_EVERY = (25.0, 60.0)             # Böen von selbst
SHOOT_EVERY = (12.0, 35.0)            # Sternschnuppen (nachts)
UNICORN_EVERY = (140.0, 300.0)        # das Einhorn galoppiert über den Nachthimmel
UNICORN_SECONDS = 10.0
WIND_SECONDS = 7.0                    # so lange hält der Knüppel-Wind
BOW2_GROW, BOW2_HOLD, BOW2_FADE = 6.0, 14.0, 6.0
HOP_SECONDS, HOP_REST = 0.75, 0.3
GLOW_DECAY = 9.0                      # Regenbogen-Aufheller nach dem Drop klingt ab
# Crew: Picknickgäste auf der Decke und der Ausritt auf dem Hüpf-Einhorn (uC0..3 / uCP0..3 im Shader)
N_CREW = 4                            # höchstens drei Gäste und ein Reiter gleichzeitig
CREW_SEATS = [[-0.3, 0.035, 0.94], [0.02, 0.0, 1.0], [0.31, 0.045, 0.9]]   # Plätze: dx (Deckenbreiten), dy (Bildhöhen), Größe
CREW_SIZE = 0.3                       # Zellenhöhe einer Figur auf der Decke in Bildhöhen
CREW_SWAP = (60.0, 150.0)             # so oft wechselt ein Gast
CREW_COME, CREW_LEAVE = 2.4, 2.8      # Sekunden: kommen (winkt, setzt sich) und gehen (steht auf, winkt, blendet aus)
CREW_CHEER, CREW_WAVE, CREW_ONE = 4.0, 3.0, 2.5   # Jubel beim Drop, Winken bei ENTER, einer jubelt bei OBEN
CREW_RIDE_EVERY = (120.0, 240.0)      # Ausritt auf dem Hüpf-Einhorn
CREW_RIDE_SIZE = 0.15                 # Zellenhöhe des Reiters am Horizont
CREW_RIDE_HOP, CREW_RIDE_REST, CREW_RIDE_STEP = 0.5, 0.22, 0.085


def _smooth(a: float, b: float, x: float) -> float:
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3.0 - 2.0 * x)


def _resize(a: np.ndarray, w: int, h: int) -> np.ndarray:
    """Nächster-Nachbar-Verkleinerung über Mittelwerte von Blöcken (ohne scipy)."""
    ys = np.linspace(0, a.shape[0], h + 1).astype(int)
    xs = np.linspace(0, a.shape[1], w + 1).astype(int)
    out = np.add.reduceat(np.add.reduceat(a.astype(np.float32), ys[:-1], axis=0), xs[:-1], axis=1)
    cnt = np.maximum(1, np.diff(ys))[:, None] * np.maximum(1, np.diff(xs))[None, :]
    return out / (cnt[..., None] if a.ndim == 3 else cnt)


def sky_mask(day: np.ndarray, horizon: float) -> np.ndarray:
    """Maske 320x180 RGBA aus dem Tagbild (Zeile 0 unten): R = Himmel (alles Blaue und Weiße oberhalb des Horizonts, das
    mit dem oberen Rand zusammenhängt; Baum, Wegweiser bleiben frei), G = Grün unterhalb des Horizonts (Gras wippt)."""
    small = _resize(day[..., :3], MASK_W, MASK_H) / 255.0
    r, g, b = small[..., 0], small[..., 1], small[..., 2]
    mx, mn = small.max(axis=2), small.min(axis=2)
    ys = (np.arange(MASK_H) + 0.5) / MASK_H
    above = (ys > horizon - 0.02)[:, None]
    blue = (b >= r - 0.02) & (b >= g - 0.04) & (mx > 0.25)
    white = (mn > 0.72) & (mx - mn < 0.2)
    cand = (blue | white) & above
    lab, n = blobs.label(cand)
    sky = np.zeros_like(cand)
    if n:
        top = np.unique(lab[-3:, :])                       # Zeile 0 ist unten: die obersten Zeilen sind die letzten
        sky = np.isin(lab, top[top > 0])
    if sky.mean() < 0.08:                                  # nichts erkannt (z. B. Abendbild als Vorlage): alles über dem Horizont
        sky = np.broadcast_to(above, cand.shape).copy()
    grass = (g > r + 0.03) & (g > b + 0.03) & ~np.broadcast_to(above, cand.shape)
    out = np.zeros((MASK_H, MASK_W, 4), dtype=np.float32)
    out[..., 0] = blobs.blur3(blobs.blur3(sky.astype(np.float32)))
    out[..., 1] = blobs.blur3(blobs.blur3(grass.astype(np.float32)))
    out[..., 3] = 1.0
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


class Balloon:
    __slots__ = ("x", "y", "vy", "cell", "size", "phase")

    def __init__(self, rng: random.Random, x: float, y: float):
        self.x, self.y = x, y
        self.vy = rng.uniform(0.032, 0.058)
        self.cell = rng.randrange(8)
        self.size = rng.uniform(0.07, 0.105)
        self.phase = rng.uniform(0.0, 6.28)


class Traveller:
    """Etwas, das langsam durch den Himmel zieht (Heißluftballon, Zeppelin, Papierflieger, Wolke mit Gesicht ...)."""
    __slots__ = ("cell", "t0", "dur", "dir", "y", "size", "bob", "phase")

    def __init__(self, rng: random.Random, cell: int, now: float):
        self.cell = cell
        self.t0 = now
        self.dir = rng.choice((-1.0, 1.0))
        self.phase = rng.uniform(0.0, 6.28)
        self.y = rng.uniform(0.66, 0.88)
        if cell == CELL_PLANE:
            self.dur, self.size, self.bob = rng.uniform(13.0, 18.0), 0.034, 0.05
        elif cell == CELL_STAR:
            self.dur, self.size, self.bob = rng.uniform(16.0, 22.0), 0.04, 0.015
        elif cell in (CELL_CLOUD, CELL_CLOUD_SLEEP, CELL_SUN, CELL_MOON):
            self.dur, self.size, self.bob = rng.uniform(70.0, 100.0), 0.085, 0.012
        else:
            self.dur, self.size, self.bob = rng.uniform(50.0, 75.0), 0.085, 0.018


class Guest:
    """Ein Picknickgast auf der Decke: kommt (winkt, setzt sich), sitzt, geht (steht auf, winkt, blendet aus)."""
    __slots__ = ("m", "seat", "state", "t0", "phase", "cheer_until")

    def __init__(self, member, seat: int, now: float, phase: float):
        self.m, self.seat, self.state, self.t0, self.phase = member, seat, "come", now, phase
        self.cheer_until = 0.0


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        loaded = [images.load_rgba(ASSETS / f"meadow_{n}.png") if (ASSETS / f"meadow_{n}.png").exists() else None for n in DAY_FILES]
        have = [i for i, img in enumerate(loaded) if img is not None]
        self.plates: list[np.ndarray | None] = []
        for i, img in enumerate(loaded):
            if img is None and have:
                j = min(have, key=lambda k: (min((k - i) % 4, (i - k) % 4), k))   # nächste vorhandene Tageszeit
                log.info("Tageszeit %s fehlt, nehme %s", DAY_FILES[i], DAY_FILES[j])
                img = loaded[j]
            self.plates.append(img)
        self.things = images.load_rgba(ASSETS / "meadow_things.png") if (ASSETS / "meadow_things.png").exists() else None
        self.hero = images.load_rgba(ASSETS / "hero_unicorn.png") if (ASSETS / "hero_unicorn.png").exists() else None
        self.horizon = float(scene_cfg.get("horizon", 0.5))
        bl = [float(v) for v in scene_cfg.get("blanket", [0.5, 0.2, 0.3])][:3]
        self.blanket = (bl[0], bl[1], bl[2])
        self.blanket_top = bl[1] + 0.22 * bl[2] * 16.0 / 9.0 * 0.6 + 0.04            # Oberkante der Decke (geschätzt aus der Breite)
        self.cycle = max(10.0, float(scene_cfg.get("cycle_minutes", 3.0)) * 60.0)
        if demo:
            self.cycle = DEMO_CYCLE
        rb = [float(v) for v in scene_cfg.get("rainbow", [0.5, self.horizon - 0.12, 0.5])][:3]
        self.rainbow_geo = (rb[0], rb[1], rb[2])                                       # Mitte x, y und Radius (Bildhöhen)
        # Sonne je Tageszeit (Morgen tief links, Tag über dem Bild, Abend tief rechts): von dort kommen die Strahlen
        suns = scene_cfg.get("suns", [[0.12, self.horizon + 0.04], [0.3, 1.12], [0.88, self.horizon + 0.04]])
        self.suns = [tuple(float(v) for v in suns[i])[:2] if i < len(suns) else (0.3, 1.12) for i in range(3)]
        self.moon = tuple(float(v) for v in scene_cfg.get("moon", [0.82, 0.82]))[:2]   # Mond im Nachtbild (Schein)
        self.sheep_y = float(scene_cfg.get("sheep_y", min(self.horizon - 0.07, max(self.blanket_top + 0.04, self.horizon - 0.15))))
        self.sheep_right = bool(scene_cfg.get("sheep_right", True))                    # schaut das Schaf im Bogen nach rechts?
        self.bird_right = bool(scene_cfg.get("bird_right", True))
        # Himmel-/Grasmaske aus dem Tagbild (oder dem ersten vorhandenen), im Bild-Cache
        self.mask = self.blank
        src = next((n for n in ("day", "dawn", "sunset", "night") if (ASSETS / f"meadow_{n}.png").exists()), None)
        if src is not None:
            plate = self.plates[DAY_FILES.index(src)]
            try:
                self.mask = images.derived("meadow_mask", ASSETS / f"meadow_{src}.png", f"h{self.horizon:.3f}v2",
                                           lambda: {"mask": sky_mask(plate, self.horizon)})["mask"]
            except Exception:
                log.exception("Himmelsmaske nicht berechnet, nehme alles über dem Horizont")
        env = os.environ.get("KITT_MEADOW_DAY", "")
        self.day_fixed = None
        try:
            self.day_fixed = float(env) % 4.0 if env else None
        except ValueError:
            pass
        self.day = self.day_fixed if self.day_fixed is not None else float(scene_cfg.get("start_day", self.rng.choice([0.0, 1.0, 1.0, 2.0])))
        self.day_led = -1
        self.day_shown_t0 = -100.0
        now = time.monotonic()
        self.seed = self.rng.uniform(1.0, 100.0)
        self.last = now
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.energy_slow = 0.0
        self.live_s = 0.0
        self.beat_pulse = 0.0
        self.last_beat = 0.0
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.glow = 0.0
        self.bow = 0.15
        self.wind = 0.0
        self.wind_target = 0.0
        self.wind_until = 0.0
        self.gust_at = now + self.rng.uniform(*GUST_EVERY)
        self.cloud_t = self.rng.uniform(0.0, 50.0)
        self.sway_t = 0.0
        self.flow = 0.0
        self.look = 0.0
        self.look_target = 0.0
        self.balloons: list[Balloon] = []
        self.balloon_at = now + self.rng.uniform(*BALLOON_AUTO) * 0.4
        self.sheep_t0: float | None = None
        self.sheep_dir = 1.0
        self.sheep_x = -0.1
        self.sheep_hop_t0: float | None = None
        self.sheep_hop_from = 0.0
        self.sheep_rest_until = 0.0
        self.sheep_at = now + self.rng.uniform(*SHEEP_AUTO) * 0.5
        self.flyers = [self._new_flyer(i) for i in range(N_FLYERS)]
        self.birds: list[dict | None] = [None] * N_BIRDS
        self.bird_at = now + self.rng.uniform(4.0, 15.0)
        self.kite = 0.0
        self.kite_x = 0.7
        self.travellers: list[Traveller | None] = [None] * N_TRAVEL
        self.travel_at = now + self.rng.uniform(6.0, 20.0)
        self.shoot = (0.0, 0.0, -1.0, 0.0)
        self.shoot_t0 = -100.0
        self.shoot_at = now + self.rng.uniform(*SHOOT_EVERY) * 0.5
        self.unicorn_t0 = -100.0
        self.unicorn_y = (0.72, 0.1)
        self.unicorn_at = now + self.rng.uniform(*UNICORN_EVERY) * (1.0 if demo else 0.5)   # Demo: nur über die Demo-Folge
        self.bow2_t0 = -100.0
        self.burst_t0 = -100.0
        self.label = ""
        self.label_t0 = -100.0
        self.led_back_at: float | None = None
        self.demo_next = now + 2.5
        self.demo_seq = ["balloons", "sheep", "bow2", "right", "look", "drop", "left", "back", "unicorn", "balloons"]
        self.demo_i = 0
        # ---- Crew: Gäste auf der Decke, Ausritt
        self.crew = crewlib.load()
        self.crew_tex = self.crew.body if self.crew.with_body else None
        self.crew_size = float(scene_cfg.get("crew_size", CREW_SIZE))
        seats = scene_cfg.get("crew_seats", CREW_SEATS)
        self.crew_seats = [tuple(float(v) for v in (list(st) + [1.0])[:3]) for st in seats][:N_CREW - 1]
        self.crew_ride_y = float(scene_cfg.get("crew_ride_y", min(self.horizon - 0.035, self.sheep_y + 0.035)))
        self.crew_ride_right = bool(scene_cfg.get("crew_ride_right", True))            # schaut der Reiter im Bogen nach rechts?
        self.guests: list[Guest] = []
        self.guest_want = 0
        self.guest_next = now + 1.5                                                    # der erste Gast kommt gleich
        self.guest_swap_at = now + self.rng.uniform(*CREW_SWAP) * (0.12 if demo else 1.0)
        self.guest_left = None                                                         # wer zuletzt gegangen ist
        self.crew_cheer_until = 0.0
        self.crew_wave_until = 0.0
        self.rider: dict | None = None
        self.ride_at = now + self.rng.uniform(*CREW_RIDE_EVERY) * (0.1 if demo else 0.6)
        self.say_later: tuple[float, str, tuple] | None = None
        self.label_col = (255, 235, 245)
        if self.crew_tex is not None and self.crew_seats:
            self.guest_want = min(len(self.crew_seats), max(1, len(self.crew.with_body) - 1), self.rng.randint(2, 3))
            self.demo_seq = self.demo_seq + ["crew"]
        self.test_event = os.environ.get("KITT_MEADOW_EVENT", "").strip().lower()
        try:
            self.test_at = now + float(os.environ.get("KITT_MEADOW_AT", "3"))
        except ValueError:
            self.test_at = now + 3.0
        log.info("Crew auf der Wiese: %s", ", ".join(m.name for m in self.crew.with_body) if self.crew_tex is not None else "keine")
        log.info("Wolkenwiese: Tageszeiten %s, Figuren %s, Einhorn %s, Maske Himmel %.0f %% Gras %.0f %%, Start %s",
                 " ".join(f"{n}:{'ok' if loaded[i] is not None else 'fehlt'}" for i, n in enumerate(DAY_FILES)),
                 "ok" if self.things is not None else "fehlt", "ok" if self.hero is not None else "fehlt",
                 100.0 * float(self.mask[..., 0].mean()) / 255.0, 100.0 * float(self.mask[..., 1].mean()) / 255.0,
                 DAY_NAMES[int(self.day) % 4])

    # -- Hilfen ------------------------------------------------------------
    def _free_x(self) -> float:
        """Zufälliges x links oder rechts neben der Picknickdecke."""
        bx, _, bw = self.blanket
        left, right = (0.05, max(0.08, bx - bw * 0.5 - 0.07)), (min(0.92, bx + bw * 0.5 + 0.07), 0.95)
        lo, hi = left if self.rng.random() < 0.5 else right
        return self.rng.uniform(lo, hi) if hi > lo else self.rng.uniform(0.05, 0.95)

    def _new_flyer(self, i: int) -> dict:
        bee = i == N_FLYERS - 1
        return {"ax": self._free_x(), "ay": self.rng.uniform(0.1, self.horizon + 0.06), "p": [self.rng.uniform(0.0, 6.28) for _ in range(4)],
                "sp": self.rng.uniform(0.9, 1.5) if bee else self.rng.uniform(0.35, 0.7), "bee": bee,
                "size": 0.02 if bee else self.rng.uniform(0.028, 0.04), "flap": self.rng.uniform(6.0, 9.0), "a": 0.0, "x": 0.0, "px": 0.0}

    def _weights(self) -> tuple[int, int, float, list[float]]:
        a = int(self.day) % 4
        b = (a + 1) % 4
        mix = _smooth(DAY_HOLD, 1.0, self.day - math.floor(self.day))
        w = [0.0] * 4
        w[a] += 1.0 - mix
        w[b] += mix
        return a, b, mix, w

    def _say(self, text: str, color: tuple = (255, 235, 245)) -> None:
        self.label, self.label_t0, self.label_col = text, time.monotonic(), color

    # -- Crew --------------------------------------------------------------
    def _guest_come(self, now: float, seat: int) -> None:
        seated = [g.m for g in self.guests]
        riding = [self.rider["m"]] if self.rider else []
        m = self.crew.pick(self.rng, avoid=seated + riding + ([self.guest_left] if self.guest_left else []), body=True)
        if m is None or m in seated:
            m = self.guest_left if (self.guest_left is not None and self.guest_left not in seated) else None
        if m is None:
            return
        back = m is self.guest_left
        self.guests.append(Guest(m, seat, now, self.rng.uniform(0.0, 6.28)))
        self._say(f"{m.name} IST WIEDER DA" if back else f"{m.name} SETZT SICH DAZU", m.color)
        if m.line and self.rng.random() < 0.6:
            self.say_later = (now + 4.0, f"{m.name} {m.line.upper()}", m.color)
        log.info("%s setzt sich auf die Decke (Platz %d)", m.name, seat)

    def crew_swap(self) -> None:
        """Ein Gast steht auf, winkt und geht; sein Platz wird danach neu besetzt."""
        now = time.monotonic()
        sitting = [g for g in self.guests if g.state == "sit"]
        if not sitting or any(g.state == "leave" for g in self.guests):
            return
        g = self.rng.choice(sitting)
        g.state, g.t0 = "leave", now
        self._say(f"{g.m.name} MUSS MAL KURZ WEG", g.m.color)
        log.info("%s steht auf", g.m.name)

    def crew_ride(self, auto: bool = False) -> None:
        """Ein Crew-Mitglied hüpft auf dem Hüpf-Einhorn quer über die Wiese."""
        now = time.monotonic()
        if self.crew_tex is None or self.rider is not None:
            return
        m = self.crew.pick(self.rng, avoid=[g.m for g in self.guests], body=True)
        if m is None:
            return
        d = self.rng.choice((-1.0, 1.0))
        self.rider = {"m": m, "dir": d, "x": -0.07 if d > 0 else 1.07, "hop_t0": None, "from": 0.0, "rest": now, "t0": now}
        self.ride_at = now + self.rng.uniform(*CREW_RIDE_EVERY)
        self._say(f"{m.name} REITET AUS", m.color)
        log.info("%s reitet aus%s", m.name, " (von selbst)" if auto else "")

    def _crew_tick(self, now: float, dt: float, live: float, new_beat: bool, night: float):
        """Zustand der Gäste und des Reiters -> Listen für uC0..3 / uCP0..3 (von hinten nach vorn sortiert)."""
        out = []
        if self.crew_tex is None:
            return out
        if self.say_later is not None and now >= self.say_later[0]:
            self._say(self.say_later[1], self.say_later[2])
            self.say_later = None
        bx, by, bw = self.blanket
        # ---- Besetzung: Plätze füllen, ab und zu wechselt einer
        free = [i for i in range(len(self.crew_seats)) if all(g.seat != i for g in self.guests)]
        if len(self.guests) < self.guest_want and free and now >= self.guest_next:
            self._guest_come(now, self.rng.choice(free))
            self.guest_next = now + self.rng.uniform(1.6, 3.0)
        if now >= self.guest_swap_at:
            self.crew_swap()
            self.guest_swap_at = now + self.rng.uniform(*CREW_SWAP) * (0.12 if self.demo else 1.0)
        cheer_all = now < self.crew_cheer_until
        wave_all = now < self.crew_wave_until
        keep = []
        for g in self.guests:
            age = now - g.t0
            dx, dy, sc = self.crew_seats[g.seat]
            x, y, h = bx + dx * bw, by + dy, self.crew_size * sc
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
                if cheer_all or now < g.cheer_until:                  # aufspringen und jubeln, kleine Hüpfer
                    col = crewlib.B_CHEER
                    hop = 0.035 * abs(math.sin((now * 5.2) + g.phase))
                    tilt = 0.05 * math.sin(now * 5.2 + g.phase)
                elif wave_all:
                    col = crewlib.B_WAVE
                    tilt = 0.06 * math.sin(now * 4.5 + g.phase)
                else:                                                   # sitzt: wippt sanft im Beat, bei Stille ruhig
                    tilt = (0.012 + 0.03 * live * min(1.0, self.energy * 2.5)) * math.sin(self.sway_t * 1.6 + g.phase)
                    h *= 1.0 + 0.03 * self.beat_pulse * live
            keep.append(g)
            out.append(((x, y, float(g.m.body(col)), h), (tilt, 1.0, alpha, hop)))
        self.guests = keep
        # ---- Ausritt: jeder Hüpfer beginnt auf einem Beat (oder nach kurzer Pause), wie beim Schaf
        if now >= self.ride_at:
            if night < 0.6 or self.demo:
                self.crew_ride(auto=True)
            else:
                self.ride_at = now + 20.0
        r = self.rider
        if r is not None:
            hop, tilt = 0.0, 0.0
            if r["hop_t0"] is None:
                waited = now - r["rest"]
                if waited >= 0.0 and (new_beat or waited > 0.5):
                    r["hop_t0"], r["from"] = now, r["x"]
            if r["hop_t0"] is not None:
                hp = (now - r["hop_t0"]) / CREW_RIDE_HOP
                if hp >= 1.0:
                    r["x"] = r["from"] + CREW_RIDE_STEP * r["dir"]
                    r["hop_t0"], r["rest"] = None, now + CREW_RIDE_REST
                else:
                    r["x"] = r["from"] + CREW_RIDE_STEP * r["dir"] * hp
                    hop = 0.045 * math.sin(math.pi * hp)
                    tilt = -0.16 * math.cos(math.pi * hp) * r["dir"]
            if not -0.1 < r["x"] < 1.1:
                self.rider = None
            else:
                flip = r["dir"] * (1.0 if self.crew_ride_right else -1.0)
                out.append(((r["x"], self.crew_ride_y, float(r["m"].body(crewlib.B_RIDE)), CREW_RIDE_SIZE), (tilt, flip, 1.0, hop)))
        out.sort(key=lambda e: -e[0][1])                                # hinten (weiter oben) zuerst
        return out[:N_CREW]

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    # -- Aktionen ----------------------------------------------------------
    def launch_balloons(self, n: int = 0, auto: bool = False) -> None:
        now = time.monotonic()
        n = n or self.rng.randint(3, 5)
        made = 0
        for _ in range(n):
            if len(self.balloons) >= N_BALLOONS:
                break
            self.balloons.append(Balloon(self.rng, self._free_x(), self.rng.uniform(-0.3, -0.1)))
            made += 1
        if not made:
            return
        self.balloon_at = now + self.rng.uniform(*BALLOON_AUTO)
        if not auto:
            self.burst_t0 = now
            self._say("LUFTBALLONS")
            sitting = [g for g in self.guests if g.state == "sit"]
            if sitting:                                                  # einer der Gäste jubelt den Ballons nach
                self.rng.choice(sitting).cheer_until = now + CREW_ONE
        if made >= 3:
            self._led_event("cloudmeadow_balloons", now + 5.0)
        log.info("%d Ballons steigen auf%s", made, " (von selbst)" if auto else "")

    def sheep(self, auto: bool = False) -> None:
        now = time.monotonic()
        if self.sheep_t0 is not None:
            return
        self.sheep_t0 = now
        self.sheep_dir = self.rng.choice((-1.0, 1.0))
        self.sheep_x = -0.08 if self.sheep_dir > 0 else 1.08
        self.sheep_hop_t0 = None
        self.sheep_rest_until = now
        self.sheep_at = now + self.rng.uniform(*SHEEP_AUTO)
        if not auto:
            self._say("SCHAF NUMMER 12")
        log.info("Das Schaf hüpft über die Wiese%s", " (von selbst)" if auto else "")

    def gust(self, direction: float, auto: bool = False) -> None:
        now = time.monotonic()
        self.wind_target = direction * (0.4 if auto else 1.0)
        self.wind_until = now + (5.0 if auto else WIND_SECONDS)
        self.gust_at = now + self.rng.uniform(*GUST_EVERY)
        if not auto:
            self._say("WIND VON WEST" if direction > 0 else "WIND VON OST")
            log.info("Wind nach %s", "rechts" if direction > 0 else "links")

    def second_rainbow(self) -> None:
        now = time.monotonic()
        if now - self.bow2_t0 < BOW2_GROW:
            return
        self.bow2_t0 = now
        self.burst_t0 = now
        self.crew_wave_until = now + CREW_WAVE                           # die Gäste winken dem Regenbogen
        self._say("DOPPELTER REGENBOGEN")
        self._led_event("cloudmeadow_rainbow", now + 6.0)
        log.info("Zweiter Regenbogen wächst")

    def unicorn(self, auto: bool = False) -> None:
        now = time.monotonic()
        if now - self.unicorn_t0 < UNICORN_SECONDS or self.hero is None:
            return
        self.unicorn_t0 = now
        self.unicorn_y = (self.rng.uniform(0.66, 0.76), self.rng.uniform(0.07, 0.12))
        self.unicorn_at = now + self.rng.uniform(*UNICORN_EVERY)
        self.burst_t0 = now
        log.info("Das Einhorn galoppiert über den Himmel%s", " (von selbst)" if auto else "")

    def _drop(self, now: float) -> None:
        self.glow = 1.0
        self.burst_t0 = now
        self.crew_cheer_until = now + CREW_CHEER                         # alle Gäste springen auf und jubeln
        self.launch_balloons(N_BALLOONS, auto=True)
        if self._weights()[3][3] > 0.6:
            self.unicorn(auto=True)
        log.info("Drop: alle Ballons, Regenbogen hell")

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.gust(-1.0)
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.gust(1.0)
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.launch_balloons()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.sheep()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.second_rainbow()
        elif ev.key == pygame.K_SPACE:
            self.look_target = 1.0
        elif ev.key == pygame.K_BACKSPACE:
            self.look_target = 0.0

    # -- Engine ------------------------------------------------------------
    def images(self) -> dict:
        out = {f"uDay{i}Tex": (img if img is not None else self.blank, 1) for i, img in enumerate(self.plates)}
        out["uThingTex"] = (self.things if self.things is not None else self.blank, 1)
        out["uHeroTex"] = (self.hero if self.hero is not None else self.blank, 1)
        out["uMaskTex"] = (self.mask, 1)
        out["uCrewTex"] = (self.crew_tex if self.crew_tex is not None else self.blank, 1)
        return out

    def led_state(self) -> dict:
        """Für das LED-Programm "candy" (launcher/ledstream.py, SCENE_BASE): sehr ruhig, nachts dunkler. Kein "program"
        im Zustand, sonst überstimmt er das Grundprogramm der Szene."""
        night = self._weights()[3][3]
        return {"flow": self.flow, "sat": 1.0, "level": 1.0 - 0.55 * night,
                "sparkle": min(1.0, self.high_s * (0.4 + 0.6 * night)), "burst_t0": self.burst_t0, "night": night,
                "day": self.day % 4.0, "rainbow": min(1.0, self.bow)}

    def uniform_names(self):
        names = ["uDay0Tex", "uDay1Tex", "uDay2Tex", "uDay3Tex", "uThingTex", "uHeroTex", "uMaskTex", "uDay0Size", "uDay1Size",
                 "uDay2Size", "uDay3Size", "uThingSize", "uHeroSize", "uMaskSize", "uSeed", "uHorizon", "uBlanket", "uDayA",
                 "uDayB", "uDayMix", "uAmb", "uCloudCol", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse",
                 "uBow", "uBowGeo", "uBow2", "uWind", "uCloudT", "uSwayT", "uSun", "uMoon", "uLook", "uShoot", "uUni", "uUniP",
                 "uSprBox", "uGlow", "uCrewTex", "uCrewSize", "uCrewRows", "uCrewBox", "uCrewLamp"]
        names += [f"uS{i}" for i in range(N_SPR)] + [f"uSP{i}" for i in range(N_SPR)]
        names += [f"uC{i}" for i in range(N_CREW)] + [f"uCP{i}" for i in range(N_CREW)]
        return tuple(names)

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
        self.energy_slow += (rms - self.energy_slow) * min(1.0, dt / 5.0)
        new_beat = beat > 0.5 and now - self.last_beat > 0.25
        if new_beat:
            self.last_beat = now
            self.beat_pulse = 1.0
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.6)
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
        # ---- Tageszeit: läuft fließend, Zustandsprofil der LEDs beim Wechsel der vorherrschenden Tageszeit
        if self.day_fixed is None:
            self.day = (self.day + dt / self.cycle) % 4.0
        da, db, mix, w = self._weights()
        night = w[3]
        dom = db if mix > 0.5 else da
        if dom != self.day_led:
            first = self.day_led < 0
            self.day_led = dom
            wled.apply_mode_async(DAY_LED[dom])
            self.led_back_at = None
            if not first:
                self.day_shown_t0 = now
                log.info("Tageszeit: %s", DAY_NAMES[dom])
        # ---- Regenbogen: Stärke und Breite mit der Energie, nachts ein blasser Mondbogen
        bow_target = (0.14 + 0.75 * min(1.0, self.energy_slow * 1.6) * live + 0.6 * self.glow) * (1.0 - 0.7 * night)
        self.bow += (bow_target - self.bow) * min(1.0, dt / 2.5)
        # ---- Wind: Knüppel, Böen von selbst, sonst ein Hauch
        if now >= self.wind_until:
            self.wind_target = 0.06 * math.sin(now * 0.05 + self.seed)
            if now >= self.gust_at:
                self.gust(self.rng.choice((-1.0, 1.0)), auto=True)
        self.wind += (self.wind_target - self.wind) * min(1.0, dt / 1.6)
        self.cloud_t += dt * (0.006 + 0.03 * self.mid_s + 0.085 * self.wind)
        self.sway_t += dt * (1.2 + 1.5 * abs(self.wind) + 0.8 * self.energy)
        self.flow += dt * (0.004 + 0.03 * self.wind)
        self.look += (self.look_target - self.look) * min(1.0, dt / 2.2)
        # ---- Automatik
        if now >= self.balloon_at:
            if live and self.energy > 0.15:
                self.launch_balloons(self.rng.randint(1, 2), auto=True)
            else:
                self.balloon_at = now + 5.0
        if now >= self.sheep_at:
            self.sheep(auto=True)
        if self.demo and now >= self.demo_next:
            pick = self.demo_seq[self.demo_i % len(self.demo_seq)]
            self.demo_i += 1
            {"balloons": self.launch_balloons, "sheep": self.sheep, "bow2": self.second_rainbow, "left": lambda: self.gust(-1.0),
             "right": lambda: self.gust(1.0), "look": lambda: setattr(self, "look_target", 1.0),
             "back": lambda: setattr(self, "look_target", 0.0), "drop": lambda: self._drop(now), "unicorn": self.unicorn,
             "crew": self.crew_ride}[pick]()
            self.demo_next = now + 3.0
        if self.test_event and now >= self.test_at:                          # KITT_MEADOW_EVENT: einmal auslösen
            ev, self.test_event = self.test_event, ""
            {"crew": self.crew_ride, "drop": lambda: self._drop(now), "enter": self.second_rainbow, "up": self.launch_balloons,
             "swap": self.crew_swap}.get(ev, lambda: log.warning("KITT_MEADOW_EVENT=%s unbekannt", ev))()
        spr = [(0.0, -9.0, 0.0, 0.0)] * N_SPR
        par = [(0.0, 1.0, 0.0, 0.0)] * N_SPR
        # ---- Himmelsgäste (hinter Baum und Wegweiser): Heißluftballon, Zeppelin, Papierflieger, Wolken mit Gesicht
        if now >= self.travel_at:
            slot = next((i for i, tr in enumerate(self.travellers) if tr is None), None)
            if slot is not None:
                pool = [CELL_CLOUD_SLEEP, CELL_MOON, CELL_STAR, CELL_ZEPPELIN] if night > 0.5 else \
                    [CELL_HOTAIR, CELL_ZEPPELIN, CELL_PLANE, CELL_CLOUD, CELL_HOTAIR, CELL_PLANE] + ([CELL_SUN] if w[1] > 0.6 else [])
                busy = {tr.cell for tr in self.travellers if tr is not None}
                pool = [c for c in pool if c not in busy] or pool
                self.travellers[slot] = Traveller(self.rng, self.rng.choice(pool), now)
            self.travel_at = now + self.rng.uniform(*TRAVEL_EVERY) * (0.25 if self.demo else 1.0)
        for i, tr in enumerate(self.travellers):
            if tr is None:
                continue
            p = (now - tr.t0) / tr.dur
            if p >= 1.0:
                self.travellers[i] = None
                continue
            x = -0.15 + 1.3 * p if tr.dir > 0 else 1.15 - 1.3 * p
            ph = tr.phase + (now - tr.t0) * (1.6 if tr.cell == CELL_PLANE else 0.5)
            y = tr.y + tr.bob * math.sin(ph)
            rot = 0.0
            if tr.cell == CELL_PLANE:
                rot = -0.5 * math.cos(ph) * tr.dir                       # Nase folgt der Wellenbahn
            elif tr.cell in (CELL_HOTAIR, CELL_ZEPPELIN):
                rot = 0.04 * math.sin(ph * 0.7)
            flip = 1.0 if (tr.dir > 0 or tr.cell in (CELL_HOTAIR, CELL_CLOUD, CELL_CLOUD_SLEEP, CELL_SUN, CELL_MOON)) else -1.0
            spr[SL_SKY + i] = (x, y, float(tr.cell), tr.size)
            par[SL_SKY + i] = (rot, flip, min(1.0, p * 12.0, (1.0 - p) * 12.0), 1.0)
        # ---- Vögel am Tag (hinter dem Vordergrund)
        if now >= self.bird_at:
            slot = next((i for i, b in enumerate(self.birds) if b is None), None)
            if slot is not None and night < 0.5:
                self.birds[slot] = {"t0": now, "dur": self.rng.uniform(9.0, 14.0), "dir": self.rng.choice((-1.0, 1.0)),
                                    "y": self.rng.uniform(0.6, 0.9), "ph": self.rng.uniform(0.0, 6.28)}
            self.bird_at = now + self.rng.uniform(*BIRD_EVERY) * (0.3 if self.demo else 1.0)
        for i, b in enumerate(self.birds):
            if b is None:
                continue
            p = (now - b["t0"]) / b["dur"]
            if p >= 1.0:
                self.birds[i] = None
                continue
            x = -0.08 + 1.16 * p if b["dir"] > 0 else 1.08 - 1.16 * p
            y = b["y"] + 0.03 * math.sin(b["ph"] + p * 9.0) + 0.006 * math.sin(now * 9.0)
            spr[SL_BIRD + i] = (x, y, float(CELL_BIRD), 0.028)
            par[SL_BIRD + i] = (0.12 * math.cos(b["ph"] + p * 9.0) * b["dir"], b["dir"] * (1.0 if self.bird_right else -1.0),
                                min(1.0, p * 10.0, (1.0 - p) * 10.0) * (1.0 - night), 1.0)
        # ---- Drachen: steigt, wenn Wind weht
        kite_target = min(1.0, max(0.0, (abs(self.wind) - 0.2) / 0.3))
        if kite_target > self.kite and self.kite < 0.02:
            self.kite_x = self.rng.uniform(0.62, 0.86) if self.rng.random() < 0.5 else self.rng.uniform(0.14, 0.38)
        self.kite += (kite_target - self.kite) * min(1.0, dt / (1.5 if kite_target > self.kite else 3.5))
        if self.kite > 0.01:
            kx = self.kite_x + 0.1 * self.wind + 0.015 * math.sin(now * 1.3)
            ky = self.horizon - 0.05 + 0.34 * _smooth(0.0, 1.0, self.kite) + 0.02 * math.sin(now * 1.9 + 1.0)
            spr[SL_KITE] = (kx, ky, float(CELL_KITE), 0.075)
            par[SL_KITE] = (-0.45 * self.wind + 0.12 * math.sin(now * 2.3), 1.0, min(1.0, self.kite * 3.0), 0.0)
        # ---- Ballons: steigen, schaukeln, treiben mit dem Wind; über der Decke weichen sie zur Seite aus
        bx, _, bw = self.blanket
        keep = []
        for bl in self.balloons:
            bl.y += bl.vy * dt * (1.0 + 0.4 * self.energy)
            bl.x += (0.055 * self.wind + 0.012 * math.sin(bl.phase + now * 0.7)) * dt
            if bl.y < self.blanket_top + bl.size:                          # Decke frei halten
                half = bw * 0.5 + 0.05
                if abs(bl.x - bx) < half:
                    bl.x = bx + half * (1.0 if bl.x >= bx else -1.0)
            if bl.y < 1.25 and -0.2 < bl.x < 1.2:
                keep.append(bl)
        self.balloons = keep
        for i, bl in enumerate(self.balloons[:N_BALLOONS]):
            size = bl.size * (1.0 - 0.3 * max(0.0, bl.y))
            spr[SL_BALLOON + i] = (bl.x, bl.y, float(bl.cell), size)
            par[SL_BALLOON + i] = (0.13 * math.sin(bl.phase + now * 1.1) - 0.3 * self.wind, 1.0, 1.0, 0.0)
        # ---- Schmetterlinge (Anzahl mit den Höhen) und Hummel: nur am Tag
        want = 1 + int(round(3.0 * min(1.0, self.high_s * 1.8))) if live else 1
        for i, fl in enumerate(self.flyers):
            on = (1.0 if (fl["bee"] or i < want) else 0.0) * (1.0 - _smooth(0.3, 0.7, night))
            fl["a"] += (on - fl["a"]) * min(1.0, dt / 1.5)
            if fl["a"] < 0.01:
                if on == 0.0 and self.rng.random() < dt * 0.1:              # neuer Platz für das nächste Mal
                    self.flyers[i] = self._new_flyer(i)
                continue
            tt = now * fl["sp"]
            p = fl["p"]
            k = 0.5 if fl["bee"] else 1.0
            x = fl["ax"] + k * (0.05 * math.sin(tt + p[0]) + 0.025 * math.sin(2.3 * tt + p[1])) + 0.03 * self.wind
            y = fl["ay"] + k * (0.035 * math.sin(1.7 * tt + p[2]) + 0.018 * math.sin(3.1 * tt + p[3]))
            dx = x - fl["px"]
            fl["px"] = x
            if abs(dx) > 1e-5:
                fl["x"] += ((1.0 if dx > 0 else -1.0) - fl["x"]) * min(1.0, dt / 0.3)
            cell = CELL_BEE if fl["bee"] else (CELL_FLY_OPEN if int(now * fl["flap"] + p[0]) % 2 == 0 else CELL_FLY_SHUT)
            spr[SL_FLY + i] = (x, y, float(cell), fl["size"])
            par[SL_FLY + i] = (0.15 * math.sin(tt * 2.0 + p[1]), 1.0 if fl["x"] >= 0.0 else -1.0, fl["a"], 0.0)
        # ---- Schaf: hüpft in Bögen hinter der Decke über die Wiese, jeder Sprung beginnt auf einem Beat (oder nach kurzer Pause)
        if self.sheep_t0 is not None:
            cell, hop_y, tilt = CELL_SHEEP, 0.0, 0.0
            if self.sheep_hop_t0 is None:
                waited = now - self.sheep_rest_until
                if waited >= 0.0 and (new_beat or waited > 0.55):
                    self.sheep_hop_t0 = now
                    self.sheep_hop_from = self.sheep_x
            if self.sheep_hop_t0 is not None:
                hp = (now - self.sheep_hop_t0) / HOP_SECONDS
                if hp >= 1.0:
                    self.sheep_x = self.sheep_hop_from + 0.13 * self.sheep_dir
                    self.sheep_hop_t0 = None
                    self.sheep_rest_until = now + HOP_REST
                else:
                    self.sheep_x = self.sheep_hop_from + 0.13 * self.sheep_dir * hp
                    hop_y = 0.075 * math.sin(math.pi * hp)
                    tilt = -0.25 * math.cos(math.pi * hp) * self.sheep_dir
                    cell = CELL_SHEEP_JUMP
            if not -0.12 < self.sheep_x < 1.12:
                self.sheep_t0 = None
            else:
                squash = 0.058 if cell == CELL_SHEEP else 0.062
                spr[SL_SHEEP] = (self.sheep_x, self.sheep_y + squash + hop_y, float(cell), squash)
                par[SL_SHEEP] = (tilt, self.sheep_dir * (1.0 if self.sheep_right else -1.0), 1.0, 0.0)
        # ---- Nacht: Sternschnuppen, selten das Einhorn
        if night > 0.5 and now >= self.shoot_at:
            self.shoot_t0 = now
            self.shoot = (self.rng.uniform(0.15, 0.85), self.rng.uniform(0.7, 0.95), 0.0, self.rng.uniform(1.0, 100.0))
            self.shoot_at = now + self.rng.uniform(*SHOOT_EVERY) * (1.0 - 0.5 * min(1.0, self.high_s * 2.0))
        st = now - self.shoot_t0
        shoot = (self.shoot[0], self.shoot[1], st if st < 1.3 else -1.0, self.shoot[3])
        if night > 0.7 and now >= self.unicorn_at:
            self.unicorn(auto=True)
        elif now >= self.unicorn_at and night <= 0.7:
            self.unicorn_at = now + 10.0
        ut = now - self.unicorn_t0
        uni = (0.0, -9.0, 0.0, 0.0)
        if 0.0 <= ut < UNICORN_SECONDS:
            p = ut / UNICORN_SECONDS
            ux = -0.18 + 1.36 * p
            uy = self.unicorn_y[0] + self.unicorn_y[1] * math.sin(math.pi * p) + 0.008 * math.sin(now * 11.0)
            uni = (ux, uy, float(int(now * 12.0) % 8), 0.085)
        # ---- zweiter Regenbogen: wächst von links nach rechts, steht, verblasst
        b2 = now - self.bow2_t0
        bow2 = (0.0, 0.0, 0.0, 0.0)
        if 0.0 <= b2 < BOW2_GROW + BOW2_HOLD + BOW2_FADE:
            bow2 = (min(1.0, b2 / BOW2_GROW), min(1.0, (BOW2_GROW + BOW2_HOLD + BOW2_FADE - b2) / BOW2_FADE), b2, 0.0)
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async(DAY_LED[self.day_led])
        # Hüllrechteck aller Figuren (Shader überspringt die Schleife außerhalb)
        box = [9.0, 9.0, -9.0, -9.0]
        for s in spr:
            if s[3] > 0.0:
                m = s[3] * 1.5
                box = [min(box[0], s[0] - m), min(box[1], s[1] - m), max(box[2], s[0] + m), max(box[3], s[1] + m)]
        # ---- Crew: Gäste auf der Decke, Reiter; eigenes Hüllrechteck
        crew_spr = self._crew_tick(now, dt, live, new_beat, night)
        cbox = [9.0, 9.0, -9.0, -9.0]
        for (cx, cy, _, ch), (_, _, _, hop) in crew_spr:
            hw = ch * 0.8 / (16.0 / 9.0)                                      # großzügig: Neigung und schmale Schirme
            cbox = [min(cbox[0], cx - hw), min(cbox[1], cy - 0.14 * ch), max(cbox[2], cx + hw), max(cbox[3], cy + hop + 1.2 * ch)]
        lamp = min(1.0, sum(p[2] for s_, p in crew_spr if s_[1] < self.blanket_top) / 2.0) if crew_spr else 0.0
        amb = tuple(sum(w[i] * AMBIENT[i][c] for i in range(4)) for c in range(3))
        wd = max(1e-3, w[0] + w[1] + w[2])
        sun = tuple(sum(w[i] * self.suns[i][c] for i in range(3)) / wd for c in range(2))   # die Sonne wandert mit der Tageszeit
        ccol = tuple(sum(w[i] * CLOUD_COL[i][c] for i in range(4)) for c in range(3))
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        out = {
            "uThingSize": size(self.things), "uHeroSize": size(self.hero), "uMaskSize": size(self.mask), "uSeed": self.seed,
            "uHorizon": self.horizon, "uBlanket": self.blanket, "uDayA": float(da), "uDayB": float(db), "uDayMix": mix,
            "uAmb": amb, "uCloudCol": ccol, "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s,
            "uEnergy": self.energy, "uLive": self.live_s, "uBeatPulse": self.beat_pulse,
            "uBow": (self.bow, 0.05 + 0.055 * min(1.0, self.energy_slow * 1.6) + 0.02 * self.glow),
            "uBowGeo": self.rainbow_geo, "uBow2": bow2, "uWind": self.wind, "uCloudT": self.cloud_t % 1000.0,
            "uSwayT": self.sway_t % 1000.0, "uSun": sun, "uMoon": self.moon, "uLook": self.look, "uShoot": shoot,
            "uUni": uni, "uUniP": (self.unicorn_y[0], self.unicorn_y[1], ut if 0.0 <= ut < UNICORN_SECONDS else -1.0, UNICORN_SECONDS),
            "uSprBox": tuple(box), "uGlow": self.glow,
            "uCrewSize": size(self.crew_tex), "uCrewRows": float(self.crew.rows), "uCrewBox": tuple(cbox),
            "uCrewLamp": (self.blanket[0], self.blanket[1] + 0.06, lamp),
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
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        out = []
        dt_ = now - self.day_shown_t0
        if dt_ < 5.0:
            a = min(1.0, dt_ / 1.5) * min(1.0, (5.0 - dt_) / 2.0)
            out.append((DAY_NAMES[self.day_led], 0.05, 0.5, 0.8, (255, 245, 230), 0.7 * a))
        out.append(("W O L K E N W I E S E", 0.02, 0.5, 0.955, (255, 240, 250), 0.35))
        lt = now - self.label_t0
        if lt < 3.0:
            a = min(1.0, lt / 0.5) * min(1.0, (3.0 - lt) / 1.2)
            out.append((self.label, 0.026, 0.5, 0.905, self.label_col, 0.7 * a))
        return out
