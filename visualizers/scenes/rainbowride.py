"""Regenbogenrutsche (Taste 2 im Thema REGENBOGENLAND, Gegenstück zum Navigationscomputer).

Ritt auf dem Einhorn über eine endlose Regenbogenbahn hoch am Himmel. Anders als Neonfahrt und Zeitsprung ist die Bahn
NICHT im Bild: der Shader rechnet sie als Pseudo-3D-Strecke (sieben Farbstreifen, Kurven aus `uCurve`, Kuppen und Senken
aus `uHill`, Glitzerkante, Wolkenpolster), der Hintergrund ist die Platte des Wolkenreichs (assets/rainbow/ride_realm_N.png,
schwenkt mit Kurve und Kuppe). Unten in der Mitte Kopf und Hals des Einhorns von hinten (ride_rider.png 4x1 à 512:
geradeaus, links, rechts, Sprint), es wippt im Galopp, die Mähne weht und wechselt mit der Musik die Farbe.
Tempo = Energie der Musik, jeder Beat rückt die Farbstreifen einen Platz weiter und lässt das Einhorn springen, Bass =
Hufschlag, Höhen = Glitzer. Alles, was auf oder an der Bahn steht, ist ein `Sprite` mit Streckenposition `s` und
Querlage `lat`: Verkehr (ride_traffic.png 8x2 à 192), Bahnrand (ride_side.png 8x2 à 256), Schätze und Hindernisse
(ride_items.png 8x2 à 128, Reihe 0 Schätze, Reihe 1 Hindernisse), der Farbdieb (greyland_thief.png 4x2 à 256x384).
Schätze werden eingesammelt (Zähler STERNE), Hindernisse und Verkehr umritten: der Autopilot wählt die Spur
(`_autopilot`), Knüppel links/rechts überstimmt ihn 4 s. Am Himmel fliegen Ballon, Wal und Zeppelin vorbei
(ride_flyers.png 8x2 à 192).
Die Crew (visualizers/engine/crew.py, crew_body.png 4 Spalten x Mitglieder à 256x384): alle `FANS_EVERY` s steht eine
Gruppe von 1-3 Kumpels winkend/jubelnd am Bahnrand (`KIND_FAN`, Pose wechselt je Beat), etwa jedes vierte Fahrzeug im
Verkehr ist ein Kumpel auf dem Hüpf-Einhorn (`KIND_CREWRIDE`), Ereignis DIE CREW STEHT SPALIER (jeder +1 Stern).
Ohne Crew-Bögen (oder KITT_NO_CREW=1) läuft alles wie ohne Crew.
Alle 70-120 s Ritt taucht die Bahn in eine Wolke (Wolkentor, `GATE_LEN`) und kommt im nächsten Wolkenreich heraus.
Ereignisse alle 30-60 s (`EVENTS`): LOOPING (die Welt dreht sich einmal), DONUT-TOR (ride_donut.png, man fliegt durch
das Loch), BONBONREGEN (candy_bits.png), STERNSCHNUPPEN (viele Sterne auf der Bahn), REGENBOGEN-BOOSTER und selten DER
FARBDIEB (ein Stück Bahn wird grau). Drop = Booster + Looping.
Tasten: ENTER = losreiten bzw. Booster, Kippschalter (SPACE/BACKSPACE) = anhalten/weiter, LINKS/RECHTS = Spur,
OBEN = Konfettikanone, UNTEN = Welt steht kopf (nochmal = zurück, sonst nach `FLIP_SECONDS`).
Test: python -m visualizers.engine rainbowride --test-signal --demo; KITT_RIDE_EVENT=loop|donut|candy|stars|boost|thief|
gate|confetti|flip|stumble|crew|fans|crewride löst nach KITT_RIDE_AT (3) s genau das aus, KITT_RIDE_REALM=0..5 = Startreich.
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

log = logging.getLogger("rainbowride")
ASSETS = Path(__file__).resolve().parents[2] / "assets" / "rainbow"
# Wolkenreiche: Bild, Name, Zeile, Dunstfarbe (Ferne der Bahn, Wolkenpolster), Nacht 0/1
REALMS = [("ride_realm_0.png", "ZUCKERWATTEWOLKEN", "ALLES FLAUSCHIG, ALLES ROSA", (1.0, 0.82, 0.9), 0.0),
          ("ride_realm_1.png", "BONBONGEBIRGE", "NICHT AN DEN GIPFELN LECKEN", (1.0, 0.92, 0.75), 0.0),
          ("ride_realm_2.png", "EISCREMEGLETSCHER", "DREI KUGELN GERADEAUS", (0.85, 1.0, 0.97), 0.0),
          ("ride_realm_3.png", "LUFTBALLONSTADT", "BITTE NICHTS SPITZES MITFÜHREN", (0.85, 0.93, 1.0), 0.0),
          ("ride_realm_4.png", "STERNENMEER", "DER MOND SCHAUT ZU", (0.45, 0.4, 0.85), 1.0),
          ("ride_realm_5.png", "SCHOKOVULKAN", "ES REGNET MARSHMALLOWS", (1.0, 0.72, 0.55), 0.0)]
REALM_EVERY = (70.0, 120.0)           # s Ritt zwischen zwei Wolkenreichen
GATE_LEN = 4.2                        # s Wolkentor (in der Mitte ist alles Wolke: dort wechselt das Reich)
EVENT_EVERY = (30.0, 60.0)
EVENTS = [("LOOPING", 4.0, "FESTHALTEN!", 1.0), ("DONUT-TOR", 6.0, "MITTEN DURCH", 1.0),
          ("BONBONREGEN", 12.0, "MUND AUF", 1.0), ("STERNSCHNUPPEN", 12.0, "WÜNSCH DIR WAS", 1.0),
          ("REGENBOGEN-BOOSTER", 5.0, "HÜ!", 1.0), ("DER FARBDIEB", 12.0, "ER SAUGT DIE BAHN LEER", 0.4),
          ("DIE CREW STEHT SPALIER", 10.0, "ALLE DA. ALLE LAUT.", 0.8)]          # nur mit Crew (Gewicht sonst 0)
EV_LOOP, EV_DONUT, EV_CANDY, EV_STARS, EV_BOOST, EV_THIEF, EV_CREW = range(7)
EVENT_KEYS = {"loop": EV_LOOP, "donut": EV_DONUT, "candy": EV_CANDY, "stars": EV_STARS, "boost": EV_BOOST, "thief": EV_THIEF,
              "crew": EV_CREW}
# Strecke (Welteinheiten: Kamerahöhe über der Bahn = 1)
V = 16.0                              # Einheiten je Sekunde bei Tempo 1
ROAD_W = 1.35                         # halbe Bahnbreite
LANE_W = 0.84                         # Querlage der äußeren Spur (Spur -1..1)
Z_SPAWN = 46.0                        # so weit vorne entstehen Sprites
Z_FAR = 40.0                          # Vorausschau der Kurve (uCurve)
Z_PASS = 2.3                          # hier ist das Einhorn: einsammeln / stolpern
Z_GONE = 0.9
N_SPR = 20                            # Sprites auf der Bahn im Shader (uSpr[i]), sortiert von fern nach nah
MAX_SIDE, MAX_TRAFFIC, MAX_ITEMS = 5, 3, 5
N_FLY = 4
KIND_TRAFFIC, KIND_SIDE, KIND_ITEM, KIND_THIEF, KIND_FAN, KIND_CREWRIDE = range(6)
# Die Crew: Fans am Bahnrand, Kumpel auf dem Hüpf-Einhorn im Verkehr, Spalier
FANS_EVERY = (20.0, 45.0)             # s zwischen zwei Fan-Gruppen am Bahnrand
FAN_LAT = (0.6, 0.9)                  # Abstand der Fans vom Bahnrand (Welteinheiten)
FAN_GAP = 1.9                         # Abstand der Fans einer Gruppe hintereinander
CREW_TRAFFIC = 0.25                   # Anteil des Verkehrs, der ein Kumpel auf dem Hüpf-Einhorn ist
SPALIER_GAP = 3.4                     # Abstand im Spalier (abwechselnd links/rechts)
SPALIER_MAX = 12                      # so viele stehen höchstens Spalier (die Crew zweimal durch)
CHEER_SECONDS = 1.8                   # Einblendung "<NAME> FEUERT AN"
LINE_CHANCE = 0.35                    # so oft statt dessen die Eigenheit ("<NAME> <line>")
LANE_SLOTS = (-1.0, -0.5, 0.0, 0.5, 1.0)
MANUAL_SECONDS = 4.0
AUTO_START = 4.0                      # s bis das Einhorn von selbst losreitet
RESTART_AFTER = 20.0                  # s Pause nach dem Anhalten
LOOP_SECONDS = 3.2
FLIP_SECONDS = 14.0                   # so lange steht die Welt kopf, wenn niemand zurückdreht
BOOST_SECONDS = 5.0
CANDY_SECONDS = 12.0
STARS_SECONDS = 12.0
CONFETTI_SECONDS = 5.0
STUMBLE_SECONDS = 1.2
GREY_BEFORE, GREY_AFTER = 14.0, 24.0  # Graustück der Bahn vor und hinter dem Farbdieb (Welteinheiten)
TREASURE_NAMES = ["STERN", "HERZ", "DONUT", "LOLLI", "JUWEL", "CUPCAKE", "KIRSCHEN", "KRONE"]
TREASURE_VALUE = [1, 2, 3, 3, 5, 5, 2, 10]
OBSTACLE_NAMES = ["GEWITTERWOLKE", "BANANENSCHALE", "KAUGUMMI", "GRUMMELKATZE", "EISKUGEL", "KAKTUS", "BAUKLÖTZE", "GLITZERSCHLEIM"]
TRAFFIC_NAMES = ["TEDDY AUF EINHORN", "FLIEGENDES SCHWEIN", "WOLKENAUTO", "RAKETENSCHNECKE", "AUTOSCOOTER", "ROLLSCHUH-ENTE",
                 "GOLFCART", "LAMA", "SKATEBOARD-SCHAF", "PROPELLER-SCHILDKRÖTE", "QUIETSCHEENTE", "TEPPICHKATZE",
                 "SCHLITTEN-PINGUIN", "CORGI MIT UMHANG", "ROLLER-PANDA", "EINRAD-FROSCH"]


def _load_rgba(path) -> np.ndarray | None:
    """Bild als RGBA (Zeile 0 unten, für GL) aus dem npy-Cache; fehlt die Datei, bleibt die Textur leer."""
    return images.load_rgba(path) if Path(path).exists() else None


class Sprite:
    """Etwas auf oder an der Bahn: Streckenposition s (Welteinheiten), Querlage lat, Art und Zelle im Bogen."""

    def __init__(self, rng: random.Random, kind: int, cell: int, lat: float, s: float):
        self.kind, self.cell, self.lat, self.s = kind, cell, lat, s
        self.seed = rng.random()
        self.v = 0.0                      # Eigentempo (Verkehr reitet mit)
        self.react_z = 12.0               # ab hier weicht der Autopilot aus
        self.passed = False
        self.member = None                # Crew-Mitglied (Fan am Bahnrand, Kumpel im Verkehr)
        self.spalier = False              # Fan steht im Spalier (jubelt durchgehend, +1 Stern)

    def treasure(self) -> bool:
        return self.kind == KIND_ITEM and self.cell < 8

    def threat(self) -> bool:
        return self.kind in (KIND_TRAFFIC, KIND_CREWRIDE) or (self.kind == KIND_ITEM and self.cell >= 8)

    def name(self) -> str:
        if self.kind == KIND_ITEM:
            return OBSTACLE_NAMES[self.cell - 8] if self.cell >= 8 else TREASURE_NAMES[self.cell]
        if self.kind == KIND_CREWRIDE and self.member is not None:
            return f"{self.member.name} AUF DEM HÜPF-EINHORN"
        return TRAFFIC_NAMES[self.cell % len(TRAFFIC_NAMES)]


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        self.realms = [(i, _load_rgba(ASSETS / f)) for i, (f, *_rest) in enumerate(REALMS)]
        self.realms = [(i, img) for i, img in self.realms if img is not None]
        want = os.environ.get("KITT_RIDE_REALM", "")
        self.realm = 0                                   # Index in self.realms
        if want.isdigit():
            self.realm = next((k for k, (i, _) in enumerate(self.realms) if i == int(want)), 0)
        self.scene = self.realms[self.realm][1] if self.realms else None
        self.scene_ver = 1
        self.rider = _load_rgba(ASSETS / "ride_rider.png")
        self.traffic = _load_rgba(ASSETS / "ride_traffic.png")
        self.side = _load_rgba(ASSETS / "ride_side.png")
        self.items = _load_rgba(ASSETS / "ride_items.png")
        self.fly_tex = _load_rgba(ASSETS / "ride_flyers.png")
        self.donut = _load_rgba(ASSETS / "ride_donut.png")
        self.bits = _load_rgba(ASSETS / "candy_bits.png")
        self.thief_tex = _load_rgba(ASSETS / "greyland_thief.png")
        self.crew = crewlib.load()                                       # Marcs Kumpels; leer, solange die Bögen fehlen
        self.crew_on = bool(self.crew.with_body) and self.crew.body is not None
        self.crew_tex = self.crew.body if self.crew_on else None
        self.plate_h = float(scene_cfg.get("horizon", 0.5))             # Horizont in der Platte
        self.screen_h = float(scene_cfg.get("screen_horizon", 0.54))    # Horizont auf dem Schirm
        self.realm_every = tuple(float(v) for v in scene_cfg.get("realm_every", REALM_EVERY))
        self.auto_start = float(scene_cfg.get("auto_start", AUTO_START))
        self.restart_after = float(scene_cfg.get("restart_after", RESTART_AFTER))
        self.rider_cells = max(1, min(4, int(scene_cfg.get("rider_cells", 4))))   # 1 = nur die Zelle "geradeaus" benutzen
        self.rider_size = float(scene_cfg.get("rider_size", 0.7))       # Zellenhöhe des Einhorns in Bildhöhen
        self.seed = self.rng.uniform(1.0, 100.0)
        now = time.monotonic()
        self.last = now
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.beat_pulse = 0.0
        self.last_beat = now - 10.0
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.stripe = 0.0                  # Farbstreifen rücken je Beat einen Platz
        self.stripe_target = 0.0
        self.hue = 0.0                     # Mähnenfarbe (wandert mit der Musik)
        self.riding = False
        self.speed = 0.0
        self.dist = 0.0
        self.gallop = 0.0
        self.pan = 0.0                     # Blickrichtung (Platte schwenkt mit der Kurve)
        self.c0 = self.c1 = 0.0
        self.hill = 0.0
        self.lane = 0.0
        self.lane_target = 0.0
        self.lane_vel = 0.0
        self.manual_until = -1.0
        self.ap_next = 0.0
        self.evade_t0 = -10.0
        self.evade_name = ""
        self.sprites: list[Sprite] = []
        self.next_side_s = 8.0
        self.side_flip = 1.0
        self.next_item_s = 30.0
        self.next_traffic_s = 60.0
        self.next_fans_at = now + self.rng.uniform(8.0, 16.0) * (0.4 if demo else 1.0)   # erste Fans früh
        self.fan_side = self.rng.choice((-1.0, 1.0))
        self.fan_last: list = []           # zuletzt gezeigte Mitglieder (nicht gleich wieder dieselben)
        self.fan_pose = 0                  # kippt je Beat: winken <-> jubeln
        self.cheer_t0 = -10.0
        self.cheer_text = ""
        self.cheer_color = (255, 255, 255)
        self.cheer_x = 0.5
        self.overtake_t0 = -10.0
        self.overtake_name = ""
        self.flyers: list[dict | None] = [None] * N_FLY
        self.next_fly_at = now + 2.0
        self.stars = 0
        self.collect_t0 = -10.0
        self.collect_cell = 0
        self.collect_name = ""
        self.stumble_t0 = -10.0
        self.stumble_name = ""
        self.loop_t0 = -10.0
        self.flip = False
        self.flip_k = 0.0
        self.flip_until = 0.0
        self.boost_until = -10.0
        self.boost_k = 0.0
        self.candy_until = -10.0
        self.candy_k = 0.0
        self.stars_until = -10.0
        self.stars_k = 0.0
        self.confetti_t0 = -10.0
        self.donut_s: float | None = None
        self.donut_flash_t0 = -10.0
        self.thief: Sprite | None = None
        self.grey_k = 0.0
        self.gate_t0 = -10.0
        self.grey_seg: tuple[float, float] | None = None
        self.gate_swapped = True
        self.realm_next = self.realm
        self.realm_shown_t0 = -10.0
        self.next_realm_at = now + self.rng.uniform(40.0, 70.0) * (0.3 if demo else 1.0)   # erstes Tor früher
        self.event_name: tuple | None = None
        self.event_t0 = -10.0
        self.next_event_at = 0.0
        self.burst_t0 = -100.0
        self.started_at = 0.0
        self.auto_start_at = now + (0.5 if demo else self.auto_start)
        self.led_back_at: float | None = None
        self.demo_next = now + 5.0
        self.demo_i = 0
        self.forced = os.environ.get("KITT_RIDE_EVENT", "").strip().lower()
        self.forced_at = now + float(os.environ.get("KITT_RIDE_AT", "3") or 3.0)
        if self.forced:
            self.auto_start_at = now + 0.1
        ok = lambda a: "ok" if a is not None else "fehlt"
        log.info("Regenbogenrutsche: %d Wolkenreiche, Einhorn %s, Verkehr %s, Bahnrand %s, Schätze %s, Flieger %s, Donut %s, "
                 "Bonbons %s, Farbdieb %s, Crew %s", len(self.realms), ok(self.rider), ok(self.traffic), ok(self.side),
                 ok(self.items), ok(self.fly_tex), ok(self.donut), ok(self.bits), ok(self.thief_tex),
                 ", ".join(m.name for m in self.crew.with_body) if self.crew_on else "keine")

    # -- Strecke -----------------------------------------------------------
    def _curve(self, s: float) -> float:
        """Krümmung der Bahn an der Streckenposition s (links negativ, rechts positiv)."""
        k = self.seed
        return 0.013 * math.sin(s * 0.021 + k) + 0.009 * math.sin(s * 0.0487 + 1.3 * k) + 0.005 * math.sin(s * 0.093 + 2.1)

    def _hill(self, s: float) -> float:
        """Wölbung der Bahn voraus: positiv = es geht bergauf, negativ = Kuppe (Bahn fällt hinter der Kuppe weg)."""
        k = self.seed
        h = 0.0042 * math.sin(s * 0.017 + 2.0 * k) + 0.0028 * math.sin(s * 0.041 + 0.7 * k)
        return h if h > 0.0 else h * 0.2                                 # Kuppen flach halten: die Kuppe liegt sonst direkt vor der Nase

    # -- Aktionen ----------------------------------------------------------
    def start(self, auto: bool = False) -> None:
        if self.riding:
            return
        self.riding = True
        now = time.monotonic()
        self.started_at = now
        if self.next_event_at <= 0.0:
            self.next_event_at = now + self.rng.uniform(*EVENT_EVERY) * (0.3 if self.demo else 0.6)
        log.info("Losgeritten (%s)", "von selbst" if auto else "Startknopf")

    def stop(self) -> None:
        if not self.riding:
            return
        self.riding = False
        self.auto_start_at = time.monotonic() + self.restart_after
        secs = int(time.monotonic() - self.started_at)
        log.info("Angehalten nach %d:%02d, %d Sterne", secs // 60, secs % 60, self.stars)
        wled.apply_mode_async("rainbowride")

    def change_lane(self, d: float) -> None:
        """Knüppel: halbe Spur je Druck, Autopilot für 4 s aus."""
        self.lane_target = max(-1.0, min(1.0, round((self.lane_target + d * 0.5) * 2.0) / 2.0))
        self.manual_until = time.monotonic() + MANUAL_SECONDS

    def booster(self, now: float | None = None, why: str = "") -> None:
        now = now or time.monotonic()
        self.boost_until = now + BOOST_SECONDS
        self.burst_t0 = now
        self._led_event("rainbowride_boost", now + BOOST_SECONDS)
        log.info("Regenbogen-Booster%s", f" ({why})" if why else "")

    def loop(self, now: float | None = None) -> None:
        now = now or time.monotonic()
        if now - self.loop_t0 < LOOP_SECONDS + 1.0:
            return
        self.loop_t0 = now
        self.burst_t0 = now
        self._led_event("rainbowride_loop", now + LOOP_SECONDS + 0.8)
        log.info("Looping")

    def toggle_flip(self) -> None:
        self.flip = not self.flip
        self.flip_until = time.monotonic() + FLIP_SECONDS
        log.info("Welt steht %s", "kopf" if self.flip else "wieder richtig")

    def confetti(self) -> None:
        self.confetti_t0 = time.monotonic()
        self.burst_t0 = self.confetti_t0
        log.info("Konfettikanone")

    def donut_gate(self) -> None:
        if self.donut_s is None:
            self.donut_s = self.dist + Z_SPAWN
            log.info("Donut-Tor voraus")

    def candy_rain(self) -> None:
        self.candy_until = time.monotonic() + CANDY_SECONDS
        log.info("Bonbonregen")

    def shooting_stars(self) -> None:
        self.stars_until = time.monotonic() + STARS_SECONDS
        self.next_item_s = min(self.next_item_s, self.dist + Z_SPAWN)
        log.info("Sternschnuppen")

    def thief_comes(self) -> None:
        """Der Farbdieb steht am Bahnrand und saugt: das Stück Bahn um ihn ist grau."""
        if self.thief is not None:
            return
        side = self.rng.choice((-1.0, 1.0))
        self.thief = Sprite(self.rng, KIND_THIEF, 3, side * (ROAD_W + 0.75), self.dist + Z_SPAWN)
        self.sprites.append(self.thief)
        self._led_event("rainbowride_grey", time.monotonic() + 10.0)
        log.info("Der Farbdieb steht am Bahnrand (%s)", "links" if side < 0 else "rechts")

    # -- Die Crew ----------------------------------------------------------
    def _fan(self, member, lat: float, s: float, spalier: bool = False) -> Sprite:
        sp = Sprite(self.rng, KIND_FAN, member.body(crewlib.B_CHEER if spalier else crewlib.B_WAVE), lat, s)
        sp.member, sp.spalier = member, spalier
        self.sprites.append(sp)
        return sp

    def fans(self, n: int | None = None) -> None:
        """Eine Gruppe von 1-3 Kumpels steht hintereinander am Bahnrand und feuert an (Seite wechselt je Gruppe)."""
        if not self.crew_on:
            return
        self.fan_side = -self.fan_side
        n = n or self.rng.choice((1, 1, 2, 2, 3))
        group = []
        for k in range(min(n, len(self.crew.with_body))):
            m = self.crew.pick(self.rng, avoid=group + self.fan_last, body=True)
            if m is None or m in group:
                break
            group.append(m)
            self._fan(m, self.fan_side * (ROAD_W + self.rng.uniform(*FAN_LAT)), self.dist + Z_SPAWN + FAN_GAP * k)
        self.fan_last = group
        log.info("Fans am Bahnrand (%s): %s", "links" if self.fan_side < 0 else "rechts", ", ".join(m.name for m in group))

    def crew_spalier(self) -> None:
        """Ereignis: alle Kumpels stehen links und rechts im Wechsel Spalier und jubeln, jeder passierte +1 Stern."""
        if not self.crew_on:
            return
        pool = list(self.crew.with_body)
        self.rng.shuffle(pool)
        n = min(SPALIER_MAX, max(6, 2 * len(pool)))
        side = self.rng.choice((-1.0, 1.0))
        for k in range(n):
            self._fan(pool[k % len(pool)], side * (ROAD_W + 0.7), self.dist + Z_SPAWN + SPALIER_GAP * k, spalier=True)
            side = -side
        self.next_fans_at = max(self.next_fans_at, time.monotonic() + 25.0)
        log.info("Die Crew steht Spalier (%d Plätze, %d Mitglieder)", n, len(pool))

    def crew_rider(self, s: float | None = None) -> Sprite | None:
        """Ein Kumpel reitet auf dem Hüpf-Einhorn voraus (Verkehr): der Autopilot überholt ihn."""
        m = self.crew.pick(self.rng, body=True) if self.crew_on else None
        if m is None:
            return None
        sp = Sprite(self.rng, KIND_CREWRIDE, m.body(crewlib.B_RIDE), self.rng.choice((-1.0, 0.0, 1.0)) * LANE_W,
                    s if s is not None else self.dist + Z_SPAWN)
        sp.member = m
        sp.v = self.rng.uniform(0.25, 0.45)
        self._arm_reaction(sp)
        self.sprites.append(sp)
        log.info("%s reitet auf dem Hüpf-Einhorn voraus", m.name)
        return sp

    def _cheer(self, sp: Sprite, now: float) -> None:
        m = sp.member
        if sp.spalier:
            self.stars += 1
            self.cheer_text = f"+1  {m.name}"
        elif m.line and self.rng.random() < LINE_CHANCE:
            self.cheer_text = f"{m.name} {m.line.upper()}"
        else:
            self.cheer_text = f"{m.name} FEUERT AN"
        self.cheer_t0, self.cheer_color = now, m.color
        self.cheer_x = 0.3 if sp.lat < 0.0 else 0.7

    def gate(self, now: float | None = None) -> None:
        """Wolkentor in ein anderes Wolkenreich (nie dasselbe), wenn mehr als eines vorhanden ist."""
        now = now or time.monotonic()
        if now - self.gate_t0 < GATE_LEN + 2.0:
            return
        if len(self.realms) > 1:
            self.realm_next = self.rng.choice([k for k in range(len(self.realms)) if k != self.realm])
        self.gate_t0 = now
        self.gate_swapped = False
        self._led_event("rainbowride_gate", now + GATE_LEN)
        log.info("Wolkentor: %s -> %s", self._realm_name(self.realm), self._realm_name(self.realm_next))

    def _realm_name(self, k: int) -> str:
        return REALMS[self.realms[k][0]][1] if self.realms else "WOLKEN"

    def _event(self, kind: int, now: float) -> None:
        if kind == EV_CREW and not self.crew_on:
            return
        self.event_name = EVENTS[kind]
        self.event_t0 = now
        {EV_LOOP: lambda: self.loop(now), EV_DONUT: self.donut_gate, EV_CANDY: self.candy_rain, EV_STARS: self.shooting_stars,
         EV_BOOST: lambda: self.booster(now, "Ereignis"), EV_THIEF: self.thief_comes, EV_CREW: self.crew_spalier}[kind]()

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _drop(self, now: float) -> None:
        self.booster(now, "Drop")
        self.loop(now)
        self.stripe_target += 3.0

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.riding:
                self.booster(why="Startknopf")
            else:
                self.start()
        elif ev.key in (pygame.K_SPACE, pygame.K_BACKSPACE):            # Kippschalter: jede Stellung wechselt
            if self.riding:
                self.stop()
            else:
                self.start()
        elif ev.key in (pygame.K_LEFT, pygame.K_a):
            self.change_lane(-1.0)
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.change_lane(1.0)
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.confetti()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.toggle_flip()

    # -- Bahn bevölkern ----------------------------------------------------
    def _count(self, *kinds: int) -> int:
        return sum(1 for sp in self.sprites if sp.kind in kinds)

    def _spawn(self, now: float) -> None:
        ahead = self.dist + Z_SPAWN
        if ahead >= self.next_side_s:                                    # Lollibäume, Zuckerstangen: abwechselnd links/rechts
            if self._count(KIND_SIDE) < MAX_SIDE:
                self.side_flip = -self.side_flip
                lat = self.side_flip * (ROAD_W + self.rng.uniform(0.85, 1.5))
                self.sprites.append(Sprite(self.rng, KIND_SIDE, self.rng.randrange(16), lat, self.next_side_s))
            self.next_side_s += self.rng.uniform(7.0, 12.0)
        if ahead >= self.next_item_s:                                    # Schätze in Reihen, dazwischen Hindernisse
            stars = now < self.stars_until
            free = MAX_ITEMS - self._count(KIND_ITEM)
            lane = self.rng.choice(LANE_SLOTS)
            if stars or self.rng.random() > 0.22 + 0.25 * self.energy:
                n = min(free, 3 if stars else self.rng.choice((1, 2, 3, 3)))
                cell = 0 if stars else self.rng.choice((0, 0, 0, 1, 1, 2, 3, 4, 5, 6, 7))
                for k in range(n):
                    self.sprites.append(Sprite(self.rng, KIND_ITEM, cell, lane * LANE_W, self.next_item_s + 2.4 * k))
                self.next_item_s += 2.4 * max(n, 1) + (self.rng.uniform(3.0, 6.0) if stars else self.rng.uniform(6.0, 13.0))
            else:
                if free > 0:
                    sp = Sprite(self.rng, KIND_ITEM, 8 + self.rng.randrange(8), lane * LANE_W, self.next_item_s)
                    self._arm_reaction(sp)
                    self.sprites.append(sp)
                self.next_item_s += self.rng.uniform(7.0, 14.0)
        if ahead >= self.next_traffic_s:                                 # Verkehr reitet in dieselbe Richtung, wir überholen
            if self._count(KIND_TRAFFIC, KIND_CREWRIDE) < MAX_TRAFFIC:
                if self.crew_on and self.rng.random() < CREW_TRAFFIC:   # etwa jedes vierte: ein Kumpel auf dem Hüpf-Einhorn
                    self.crew_rider(self.next_traffic_s)
                else:
                    sp = Sprite(self.rng, KIND_TRAFFIC, self.rng.randrange(16), self.rng.choice((-1.0, 0.0, 1.0)) * LANE_W, self.next_traffic_s)
                    sp.v = self.rng.uniform(0.25, 0.5)
                    self._arm_reaction(sp)
                    self.sprites.append(sp)
            self.next_traffic_s += self.rng.uniform(26.0, 48.0)
        if self.crew_on and now >= self.next_fans_at:                    # Fans: eine Gruppe am Bahnrand
            if self._count(KIND_FAN) == 0:
                self.fans()
            self.next_fans_at = now + self.rng.uniform(*FANS_EVERY) * (0.4 if self.demo else 1.0)
        if now >= self.next_fly_at:                                      # Himmel: Ballon, Wal, Zeppelin ziehen vorbei
            i = next((k for k, fl in enumerate(self.flyers) if fl is None), None)
            if i is not None:
                self.flyers[i] = {"cell": self.rng.randrange(16), "x": self.rng.uniform(-0.75, 0.75), "y": self.rng.uniform(0.06, 0.3),
                                  "k": 0.0, "v": self.rng.uniform(0.05, 0.1)}
            self.next_fly_at = now + self.rng.uniform(4.0, 9.0)

    def _arm_reaction(self, sp: Sprite) -> None:
        """Wann der Autopilot auf dieses Hindernis reagiert; bei hohem Tempo gelegentlich zu spät (Stolpern)."""
        late = self.speed > 0.7 and time.monotonic() - self.stumble_t0 > 30.0 and self.rng.random() < 0.1
        sp.react_z = self.rng.uniform(2.6, 3.4) if late else self.rng.uniform(9.0, 14.0)

    def _advance(self, dt: float, now: float) -> None:
        cam = self.lane * LANE_W
        keep = []
        for sp in self.sprites:
            if sp.kind in (KIND_TRAFFIC, KIND_CREWRIDE):
                sp.s += dt * min(sp.v * V, 0.75 * self.speed * V)        # nie schneller als wir: er kommt immer näher
            z = sp.s - self.dist
            if not sp.passed and z <= Z_PASS + 1.2 and sp.kind == KIND_FAN:
                sp.passed = True
                self._cheer(sp, now)
            if not sp.passed and z <= Z_PASS and sp.kind in (KIND_ITEM, KIND_TRAFFIC, KIND_CREWRIDE):
                sp.passed = True
                if sp.kind == KIND_CREWRIDE and abs(sp.lat - cam) >= 0.38:
                    self.overtake_t0, self.overtake_name = now, sp.member.name
                if abs(sp.lat - cam) < 0.38:
                    if sp.treasure():
                        self.stars += TREASURE_VALUE[sp.cell]
                        self.collect_t0, self.collect_cell = now, sp.cell
                        self.collect_name = TREASURE_NAMES[sp.cell]
                        continue                                         # eingesammelt: weg
                    self.stumble_t0 = now
                    self.stumble_name = sp.name()
                    lost = min(self.stars, 3)
                    self.stars -= lost
                    log.info("Gestolpert über %s (%d Sterne verloren)", self.stumble_name, lost)
            if z < Z_GONE:
                if sp is self.thief:
                    self.thief = None
                    log.info("Der Farbdieb ist vorbei")
                continue
            keep.append(sp)
        self.sprites = keep
        # Donut-Tor und Farbdieb kommen auch im Schritttempo (Stille) in ein paar Sekunden heran
        crawl = max(0.0, 6.5 - self.speed * V) * dt * (1.0 if self.riding else 0.0)
        if self.donut_s is not None:
            self.donut_s -= crawl
        if self.thief is not None:                                       # näher = er zielt mit dem Trichter auf uns
            self.thief.s -= 0.6 * crawl
            z = self.thief.s - self.dist
            self.thief.cell = 3 if z > 16.0 else (4 if z > 6.0 else 5)
        for i, fl in enumerate(self.flyers):
            if fl is None:
                continue
            fl["k"] += dt * fl["v"] * (0.4 + 1.2 * self.speed)
            if fl["k"] >= 1.0:
                self.flyers[i] = None
        if self.donut_s is not None and self.donut_s - self.dist < 0.25:
            self.donut_s = None
            self.donut_flash_t0 = now
            self.burst_t0 = now
            self.stars += 5
            log.info("Durch das Donut-Tor")

    # -- Autopilot ---------------------------------------------------------
    def _autopilot(self, now: float) -> None:
        if now < self.manual_until or now < self.ap_next:
            return
        self.ap_next = now + 0.2
        best, best_score, danger = self.lane_target, -1e9, ""
        scores = {}
        for c in LANE_SLOTS:
            score = -0.22 * abs(c - self.lane_target) - 0.05 * abs(c)
            for sp in self.sprites:
                z = sp.s - self.dist
                if z < 1.6 or sp.kind in (KIND_SIDE, KIND_THIEF, KIND_FAN):
                    continue
                dl = abs(sp.lat / LANE_W - c)
                if sp.treasure():
                    if z < 20.0 and dl < 0.3:
                        score += 1.0 * (1.0 - z / 20.0)
                elif z < sp.react_z and dl < 0.6:
                    score -= 3.0 + 3.0 * (1.0 - z / (sp.react_z + 1.0))
            scores[c] = score
            if score > best_score:
                best, best_score = c, score
        if best != self.lane_target:
            cur = scores.get(self.lane_target, 0.0)
            if cur < -2.0:                                               # Spurwechsel wegen eines Hindernisses: ansagen
                for sp in self.sprites:
                    z = sp.s - self.dist
                    if sp.threat() and 1.6 <= z < sp.react_z and abs(sp.lat / LANE_W - self.lane_target) < 0.6:
                        danger = sp.name()
                        break
            if danger:
                self.evade_t0, self.evade_name = now, danger
            self.lane_target = best

    # -- Engine ------------------------------------------------------------
    def images(self) -> dict:
        b = self.blank
        tex = lambda a: a if a is not None else b
        return {"uSceneTex": (tex(self.scene), self.scene_ver), "uRiderTex": (tex(self.rider), 1),
                "uTrafficTex": (tex(self.traffic), 1), "uSideTex": (tex(self.side), 1), "uItemsTex": (tex(self.items), 1),
                "uFlyTex": (tex(self.fly_tex), 1), "uDonutTex": (tex(self.donut), 1), "uBitsTex": (tex(self.bits), 1),
                "uThiefTex": (tex(self.thief_tex), 1), "uCrewTex": (tex(self.crew_tex), 1)}

    def led_state(self) -> dict:
        """LED-Board, Programm "candy": der Regenbogen wandert mit der gerittenen Strecke, Glitzer mit den Höhen,
        beim Farbdieb verliert die Kette Farbe, große Ereignisse (Booster, Looping, Tor, Donut, Konfetti) als Welle."""
        return {"flow": float(self.dist / 60.0), "sat": float(1.0 - 0.85 * self.grey_k),
                "level": float(0.45 + 0.4 * self.live_s + 0.15 * self.boost_k) * (1.0 if self.riding else 0.6),
                "sparkle": float(min(1.0, self.high_s * 1.4 + 0.5 * self.stars_k)), "burst_t0": float(self.burst_t0),
                "hue": float((self.stripe / 7.0) % 1.0), "speed": float(self.speed)}

    def uniform_names(self):
        names = ["uSceneTex", "uRiderTex", "uTrafficTex", "uSideTex", "uItemsTex", "uFlyTex", "uDonutTex", "uBitsTex", "uThiefTex",
                 "uCrewTex", "uCrewSize", "uCrewRows",
                 "uSceneSize", "uRiderSize", "uTrafficSize", "uSideSize", "uItemsSize", "uFlySize", "uDonutSize", "uBitsSize",
                 "uThiefSize", "uSeed", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse", "uBeatAge", "uStripe",
                 "uHue", "uSpeed", "uDist", "uGallop", "uRiding", "uCurve", "uHill", "uPan", "uCamX", "uLaneVel", "uRoll",
                 "uHorizon", "uPlateH", "uHaze", "uNight", "uRider", "uCollect", "uStumbleT", "uBoostK", "uCandyK", "uStarsK",
                 "uConfT", "uDonutZ", "uDonutFlash", "uGrey", "uGreyK", "uGateT", "uGateLen"]
        names += [f"uSpr[{i}]" for i in range(N_SPR)]
        names += [f"uFly[{i}]" for i in range(N_FLY)]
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
        self.bass_s += (bass - self.bass_s) * min(1.0, dt / 0.12)
        self.mid_s += (mid - self.mid_s) * min(1.0, dt / 0.35)
        self.high_s += (high - self.high_s) * min(1.0, dt / 0.1)
        self.live_s += (live - self.live_s) * min(1.0, dt / (0.5 if live else 3.0))
        e_fast = self.energy + (rms - self.energy) * min(1.0, dt / 0.3)
        self.energy += (rms - self.energy) * min(1.0, dt / 2.5)
        if beat > 0.5 and now - self.last_beat > 0.25:
            self.last_beat = now
            self.beat_pulse = 1.0
            self.stripe_target += 1.0                                    # jeder Beat rückt die Farbstreifen weiter
            self.fan_pose ^= 1                                           # Fans: winken <-> jubeln
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.4)
        self.stripe += (self.stripe_target - self.stripe) * min(1.0, dt / 0.16)
        if self.stripe > 700.0:
            self.stripe -= 700.0
            self.stripe_target -= 700.0
        self.hue = (self.hue + dt * (0.02 + 0.12 * self.mid_s + 0.2 * self.energy)) % 1.0
        if live and self.energy > 0.03 and e_fast < 0.5 * self.energy:
            self.quiet_since = self.quiet_since or now
            if now - self.quiet_since > 0.4:
                self.drop_armed = True
        else:
            self.quiet_since = None
        if self.drop_armed and beat > 0.5 and e_fast > 1.05 * self.energy and now - self.last_drop > 12.0 and self.riding:
            self.drop_armed = False
            self.last_drop = now
            log.info("Drop: Booster und Looping")
            self._drop(now)
        # Zustände weich nachführen
        ease = lambda cur, on, tau_in, tau_out: cur + ((1.0 if on else 0.0) - cur) * min(1.0, dt / (tau_in if on else tau_out))
        self.boost_k = ease(self.boost_k, now < self.boost_until, 0.3, 1.2)
        self.candy_k = ease(self.candy_k, now < self.candy_until, 0.8, 1.5)
        self.stars_k = ease(self.stars_k, now < self.stars_until, 0.8, 1.5)
        if self.flip and now >= self.flip_until:
            self.flip = False
        self.flip_k += ((1.0 if self.flip else 0.0) - self.flip_k) * min(1.0, dt / 0.5)
        # Losreiten von selbst (bzw. nach der Pause wieder)
        if not self.riding and now >= self.auto_start_at:
            self.start(auto=True)
        # Tempo: Energie der Musik, Beat-Schub, Booster; Stille = Schritt, nie ganz stehen
        if self.riding:
            target = 0.22 + 0.62 * self.energy + 0.08 * self.beat_pulse + 0.7 * self.boost_k
            if live < 0.5:
                target = 0.14 + 0.7 * self.boost_k
        else:
            target = 0.0
        self.speed += (target - self.speed) * min(1.0, dt / (1.0 if target > self.speed else 2.2))
        step = dt * self.speed * V
        self.dist += step
        self.gallop += dt * (1.5 + 6.0 * self.speed) * (1.0 if self.riding else 0.0)
        self.c0, self.c1, self.hill = self._curve(self.dist), self._curve(self.dist + Z_FAR), self._hill(self.dist + 12.0)
        self.pan += self.c0 * step
        if self.riding:
            self._spawn(now)
            self._autopilot(now)
        self._advance(dt, now)
        lane_prev = self.lane
        self.lane += (self.lane_target - self.lane) * min(1.0, dt / 0.4)
        vel = (self.lane - lane_prev) / max(dt, 1e-3)
        self.lane_vel += (vel - self.lane_vel) * min(1.0, dt / 0.15)
        # Farbdieb: Graustück der Bahn (relativ zur Kamera), Sättigung für die LEDs
        # Das Graustück bleibt liegen, auch wenn der Dieb schon hinter uns ist, bis wir darüber hinweg sind
        if self.thief is not None:
            self.grey_seg = (self.thief.s - GREY_BEFORE, self.thief.s + GREY_AFTER)
        grey = (0.0, -1.0)
        if self.grey_seg is not None:
            grey = (self.grey_seg[0] - self.dist, self.grey_seg[1] - self.dist)
            if grey[1] < 0.0:
                self.grey_seg, grey = None, (0.0, -1.0)
        self.grey_k += ((1.0 if self.grey_seg is not None and grey[0] < 8.0 else 0.0) - self.grey_k) * min(1.0, dt / 1.0)
        # Ereignisse
        if self.riding and now >= self.next_event_at and now - self.gate_t0 > GATE_LEN + 3.0:
            kinds = list(range(len(EVENTS)))
            kind = self.rng.choices(kinds, weights=[e[3] if (k != EV_CREW or self.crew_on) else 0.0 for k, e in enumerate(EVENTS)])[0]
            self._event(kind, now)
            self.next_event_at = now + EVENTS[kind][1] + self.rng.uniform(*EVENT_EVERY) * (0.25 if self.demo else 1.0)
        # Wolkentor: in der Mitte ist alles Wolke, dort wird die Platte getauscht
        gk = now - self.gate_t0
        if not self.gate_swapped and gk >= GATE_LEN * 0.5:
            self.gate_swapped = True
            if self.realms and self.realm_next != self.realm:
                self.realm = self.realm_next
                self.scene = self.realms[self.realm][1]
                self.scene_ver += 1
            self.realm_shown_t0 = now
            self.burst_t0 = now
        if self.riding and now >= self.next_realm_at:
            self.next_realm_at = now + self.rng.uniform(*self.realm_every) * (0.3 if self.demo else 1.0)
            self.gate(now)
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async("rainbowride")
        # Tests: ein bestimmtes Ereignis erzwingen bzw. im Demo-Lauf alles der Reihe nach
        if self.forced and now >= self.forced_at:
            name, self.forced = self.forced, ""
            if name in EVENT_KEYS:
                self._event(EVENT_KEYS[name], now)
            else:
                {"gate": lambda: self.gate(now), "confetti": self.confetti, "flip": self.toggle_flip,
                 "stumble": lambda: setattr(self, "stumble_t0", now), "fans": lambda: self.fans(3),
                 "crewride": self.crew_rider}.get(name, lambda: None)()
        if self.demo and self.riding and now >= self.demo_next:
            seq = ("confetti", "boost", "left", "donut", "candy", "right", "loop", "stars", "thief", "flip", "gate", "drop")
            if self.crew_on:
                seq = seq[:3] + ("crew",) + seq[3:]
            pick = seq[self.demo_i % len(seq)]
            self.demo_i += 1
            if pick in EVENT_KEYS:
                self._event(EVENT_KEYS[pick], now)
            else:
                {"confetti": self.confetti, "left": lambda: self.change_lane(-1.0), "right": lambda: self.change_lane(1.0),
                 "flip": self.toggle_flip, "gate": lambda: self.gate(now), "drop": lambda: self._drop(now)}[pick]()
            self.demo_next = now + 6.0
        # Blickwinkel: Schräglage in der Kurve und beim Spurwechsel, Looping (eine ganze Drehung), Welt steht kopf
        roll = -self.c0 * 5.0 * min(1.0, self.speed * 2.0) - 0.035 * max(-1.5, min(1.5, self.lane_vel))
        lk = (now - self.loop_t0) / LOOP_SECONDS
        if 0.0 <= lk < 1.0:
            roll += 2.0 * math.pi * (lk * lk * (3.0 - 2.0 * lk))
        roll += math.pi * self.flip_k
        # Einhorn: Zelle nach Spurwechsel und Tempo (nur so viele Zellen, wie der Bogen sauber hergibt)
        cell = 0.0
        if self.rider_cells >= 3 and abs(self.lane_vel) > 0.35:
            cell = 1.0 if self.lane_vel < 0.0 else 2.0
        elif self.rider_cells >= 4 and self.boost_k > 0.5:
            cell = 3.0
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        haze, night = (1.0, 0.85, 0.92), 0.0
        if self.realms:
            haze, night = REALMS[self.realms[self.realm][0]][3], REALMS[self.realms[self.realm][0]][4]
        out = {
            "uSceneSize": size(self.scene), "uRiderSize": size(self.rider), "uTrafficSize": size(self.traffic),
            "uSideSize": size(self.side), "uItemsSize": size(self.items), "uFlySize": size(self.fly_tex),
            "uDonutSize": size(self.donut), "uBitsSize": size(self.bits), "uThiefSize": size(self.thief_tex),
            "uCrewSize": size(self.crew_tex), "uCrewRows": float(self.crew.rows),
            "uSeed": self.seed, "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy,
            "uLive": self.live_s, "uBeatPulse": self.beat_pulse, "uBeatAge": min(9.0, now - self.last_beat),
            "uStripe": self.stripe % 7.0, "uHue": self.hue, "uSpeed": self.speed, "uDist": self.dist % 16000.0,
            "uGallop": self.gallop % (200.0 * math.pi), "uRiding": 1.0 if self.riding else 0.0,
            "uCurve": (self.c0 * 0.5, (self.c1 - self.c0) / (6.0 * Z_FAR)), "uHill": self.hill, "uPan": self.pan % 1000.0,
            "uCamX": self.lane * LANE_W, "uLaneVel": self.lane_vel, "uRoll": roll,
            "uHorizon": self.screen_h, "uPlateH": self.plate_h, "uHaze": haze, "uNight": night,
            "uRider": (cell, self.rider_size),
            "uCollect": ((now - self.collect_t0) if now - self.collect_t0 < 0.8 else -1.0, float(self.collect_cell)),
            "uStumbleT": (now - self.stumble_t0) if now - self.stumble_t0 < STUMBLE_SECONDS else -1.0,
            "uBoostK": self.boost_k, "uCandyK": self.candy_k, "uStarsK": self.stars_k,
            "uConfT": (now - self.confetti_t0) if now - self.confetti_t0 < CONFETTI_SECONDS else -1.0,
            "uDonutZ": (self.donut_s - self.dist) if self.donut_s is not None else -1.0,
            "uDonutFlash": (now - self.donut_flash_t0) if now - self.donut_flash_t0 < 1.5 else -1.0,
            "uGrey": grey, "uGreyK": self.grey_k,
            "uGateT": gk if gk < GATE_LEN else -1.0, "uGateLen": GATE_LEN,
        }
        # Sprites von fern nach nah (der Shader malt in dieser Reihenfolge), die nächsten N_SPR
        vis = sorted(((sp.s - self.dist, sp) for sp in self.sprites), key=lambda p: -p[0])[-N_SPR:]
        for i in range(N_SPR):
            if i < len(vis):
                z, sp = vis[i]
                if sp.kind == KIND_FAN and not sp.spalier:               # Fans: je Beat winken <-> jubeln, versetzt
                    odd = (self.fan_pose + int(sp.seed * 8.0)) & 1
                    sp.cell = sp.member.body(crewlib.B_CHEER if odd else crewlib.B_WAVE)
                out[f"uSpr[{i}]"] = (float(sp.kind * 100 + sp.cell), sp.lat, z, sp.seed)
            else:
                out[f"uSpr[{i}]"] = (0.0, 0.0, -1.0, 0.0)
        for i, fl in enumerate(self.flyers):
            out[f"uFly[{i}]"] = (float(fl["cell"]), fl["x"], fl["y"], fl["k"]) if fl is not None else (0.0, 0.0, 0.0, -1.0)
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        out = []
        sky, gold = (140, 225, 255), (255, 225, 110)
        if not self.riding:
            out.append(("R E G E N B O G E N R U T S C H E", 0.05, 0.5, 0.66, (255, 255, 255), 0.8 + 0.2 * np.sin(t * 2.0)))
            out.append(("STARTKNOPF = LOSREITEN      KIPPSCHALTER = ANHALTEN", 0.02, 0.5, 0.59, (255, 255, 255), 0.8))
            wait = self.auto_start_at - now
            if 0.0 < wait < 6.0:
                out.append((f"DAS EINHORN SCHARRT: NOCH {int(wait) + 1} S", 0.022, 0.5, 0.53, gold, 0.6 + 0.3 * np.sin(t * 6.0)))
            return out
        out.append((f"STERNE  {self.stars}", 0.03, 0.12, 0.93, gold, 0.9))
        kmh = int(12 + 110 * self.speed)
        out.append((f"{kmh} WOLKEN PRO STUNDE", 0.018, 0.12, 0.895, (255, 255, 255), 0.6))
        rest = self.manual_until - now
        if rest > 0.0:
            out.append((f"DU LENKST ({int(rest) + 1} S)", 0.018, 0.88, 0.93, gold, 0.8))
        else:
            out.append(("DAS EINHORN LENKT", 0.018, 0.88, 0.93, sky, 0.5 + 0.15 * np.sin(t * 3.0)))
        ct = now - self.collect_t0
        if ct < 1.0:
            out.append((f"+{TREASURE_VALUE[self.collect_cell]}  {self.collect_name}", 0.03, 0.5, 0.44 + 0.08 * ct, gold, 1.0 - ct))
        rk = now - self.realm_shown_t0
        if rk < 4.5 and self.realms:
            name, line = REALMS[self.realms[self.realm][0]][1:3]
            a = min(1.0, max(0.0, (rk - 0.6) * 1.5)) * min(1.0, (4.5 - rk) / 1.0)
            out.append((name, 0.045, 0.5, 0.8, (255, 255, 255), 0.95 * a))
            out.append((line, 0.02, 0.5, 0.75, gold, 0.85 * a))
        elif self.event_name is not None and now - self.event_t0 < min(4.0, self.event_name[1]):
            name, length, line, _w = self.event_name
            k = (now - self.event_t0) / min(4.0, length)
            a = min(1.0, k * 6.0) * min(1.0, (1.0 - k) * 4.0)
            out.append((name, 0.04, 0.5, 0.8, (255, 255, 255), 0.95 * a))       # Weiß: Rosa auf dem rosa Himmel liest keiner
            out.append((line, 0.02, 0.5, 0.75, gold, 0.85 * a))
        et = now - self.evade_t0
        if et < 1.4:
            out.append((f"VORSICHT: {self.evade_name}", 0.024, 0.5, 0.36, gold, min(1.0, (1.4 - et) * 2.0)))
        ch = now - self.cheer_t0
        if ch < CHEER_SECONDS:
            a = min(1.0, ch * 8.0) * min(1.0, (CHEER_SECONDS - ch) * 2.0)
            out.append((self.cheer_text, 0.024, self.cheer_x, 0.42 + 0.05 * ch, self.cheer_color, 0.95 * a))
        ot = now - self.overtake_t0
        if ot < 1.6:
            out.append((f"ÜBERHOLT: {self.overtake_name}", 0.024, 0.5, 0.3, gold, min(1.0, (1.6 - ot) * 2.0)))
        st = now - self.stumble_t0
        if st < STUMBLE_SECONDS:
            out.append((f"AUTSCH!  {self.stumble_name}", 0.04, 0.5, 0.5, (255, 90, 90), (1.0 - st / STUMBLE_SECONDS) * (0.6 + 0.4 * np.sin(t * 25.0))))
        if self.boost_k > 0.3:
            out.append(("H Ü Ü Ü !", 0.055, 0.5, 0.6, (255, 255, 160), self.boost_k * (0.5 + 0.5 * np.sin(t * 18.0))))
        if self.flip_k > 0.5:
            out.append(("DIE WELT STEHT KOPF", 0.022, 0.5, 0.06, sky, 0.7))
        if now - self.donut_flash_t0 < 1.5:
            out.append(("MITTEN DURCH!  +5", 0.035, 0.5, 0.5, (255, 255, 255), 1.0 - (now - self.donut_flash_t0) / 1.5))
        if self.grey_k > 0.3:
            out.append(("DER FARBDIEB SAUGT DIE BAHN LEER", 0.022, 0.5, 0.12, (255, 255, 255), 0.85 * self.grey_k))
        return out
