"""Schlittenfahrt (Taste 2 im Thema WEIHNACHTEN, Gegenstück zum Navigationscomputer).

Fahrt im Rentierschlitten über eine endlose Eisbahn hoch über dem Winterland. Technik der Regenbogenrutsche: die Bahn ist
NICHT im Bild, der Shader rechnet sie als Pseudo-3D-Strecke (Kurven aus `uCurve`, Kuppen und Senken aus `uHill`), hier als
blauweißes Spiegeleis mit Kufenspuren und Querrillen, Zuckerstangen-Bande, Schneebanden und einer Lichterkette an beiden
Rändern (Birnen in Rot/Grün/Gold/Blau alle `BULB_GAP` Einheiten, das Lauflicht rückt je Beat einen Platz, Bass lässt sie
glühen, sie spiegeln sich im Eis). Hintergrund ist die Platte des Winterreichs (assets/xmas/sleigh_realm_N.png, schwenkt
mit Kurve und Kuppe). Unten in der Mitte das Rentiergespann von hinten mit der Schlittenkante (sleigh_rider.png 4x1 à 512:
geradeaus, links, rechts, Sprint); die rote Nase des linken Leittiers glüht mit dem Bass (`nose` in der Konfiguration).
Schnee fliegt der Kamera entgegen (mit dem Tempo zu Streifen gezogen), im Stand rieselt er.
Tempo = Energie der Musik, jeder Beat rückt das Lauflicht weiter und lässt das Gespann springen, Höhen = Glitzer im Eis.
Alles, was auf oder an der Bahn steht, ist ein `Sprite` mit Streckenposition `s` und Querlage `lat`: Verkehr
(sleigh_traffic.png 8x2 à 192), Bahnrand (sleigh_side.png 8x2 à 256), Schätze und Hindernisse (sleigh_items.png 8x2 à 128,
Reihe 0 Schätze, Reihe 1 Hindernisse), der Krampus (krampus_fig.png 4x2 à 256x384). Schätze werden eingesammelt (Zähler
GESCHENKE), Hindernisse und Verkehr umfahren: der Autopilot wählt die Spur (`_autopilot`), Knüppel links/rechts überstimmt
ihn 4 s. Am Himmel ziehen Ballon, Engel und Eule vorbei (sleigh_flyers.png 8x2 à 192).
Die Crew (visualizers/engine/crew.py, Körperbogen 4 Spalten x Mitglieder à 256x384): alle `FANS_EVERY` s steht eine Gruppe
von 1-3 Kumpels winkend/jubelnd auf der Schneebande (`KIND_FAN`, Pose wechselt je Beat), etwa jedes vierte Fahrzeug im
Verkehr ist ein Kumpel auf dem Rodel (`KIND_CREWRIDE`, Spalte 3), Ereignis DIE CREW STEHT SPALIER (jeder +1 Geschenk).
Ohne Crew-Bögen (oder KITT_NO_CREW=1) läuft alles wie ohne Crew.
Alle 70-120 s Fahrt taucht die Bahn in eine Schneewolke (Schneewolken-Tor, `GATE_LEN`) und kommt im nächsten Winterreich
heraus. Ereignisse alle 30-60 s (`EVENTS`): SALTO (die Welt dreht sich einmal), KRANZ-TOR (sleigh_wreath.png, Flug durch
den Adventskranz, +5), GESCHENKEREGEN (xmas_bits.png 8x2 à 128), STERNSCHNUPPEN (Sterne in Reihen auf der Bahn),
POLARLICHT-BOOSTER (grün-violette Bänder am Himmel + Schub), SCHNEESTURM (`STORM_SECONDS`: die Sicht wird weiß, Flocken
quer, Tempo runter, der Autopilot fährt auf Sicht, dann reißt es auf) und selten DER KRAMPUS am Bahnrand: auf einem Stück
Bahn (`DARK_BEFORE`/`DARK_AFTER`) sind alle Lichter aus, alles ist dunkel und blau, nur die rote Nase und seine roten
Augen leuchten; dahinter gehen die Lichter mit einem Stoß wieder an. Drop = Polarlicht-Booster + Salto.
Tasten: ENTER = losfahren bzw. Glöckchen-Booster, Kippschalter (SPACE/BACKSPACE) = anhalten/weiter, LINKS/RECHTS = Spur,
OBEN = Schneekanone, UNTEN = Welt steht kopf (nochmal = zurück, sonst nach `FLIP_SECONDS`).
Test: python -m visualizers.engine sleighride --test-signal --demo; KITT_SLEIGH_EVENT=salto|wreath|gifts|stars|boost|storm|
krampus|crew|fans|crewride|gate|cannon|flip|stumble|bells|drop löst nach KITT_SLEIGH_AT (3) s genau das aus (mehrere mit
Komma: alle 7 s das nächste), KITT_SLEIGH_REALM=0..5 = Startreich.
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

log = logging.getLogger("sleighride")
ASSETS = Path(__file__).resolve().parents[2] / "assets" / "xmas"
# Winterreiche: Bild, Name, Zeile, Dunstfarbe (Ferne der Bahn, Schneewolken), Nacht 0..1, Eisfarbe, LED-Palette, Polarlicht
REALMS = [("sleigh_realm_0.png", "TANNENWALD", "DIE BÄUME GRÜSSEN NICHT ZURÜCK", (0.74, 0.8, 0.96), 0.35, (0.7, 0.86, 1.0), 4, 0.0),
          ("sleigh_realm_1.png", "WEIHNACHTSDORF", "GLÜHWEIN ERST NACH DER LANDUNG", (0.52, 0.6, 0.92), 0.6, (0.66, 0.78, 1.0), 0, 0.0),
          ("sleigh_realm_2.png", "NORDPOL-WERKSTATT", "LIEFERZEIT: EIN JAHR", (0.9, 0.96, 1.0), 0.0, (0.82, 0.95, 1.0), 1, 0.0),
          ("sleigh_realm_3.png", "POLARLICHT-FJORD", "DER HIMMEL HAT DIE LICHTERKETTE AN", (0.3, 0.62, 0.62), 1.0, (0.5, 0.92, 0.84), 3, 1.0),
          ("sleigh_realm_4.png", "ÜBER DEN DÄCHERN", "SCHORNSTEINE NUR ZUM EINSTEIGEN", (0.36, 0.4, 0.74), 1.0, (0.6, 0.7, 1.0), 2, 0.0),
          ("sleigh_realm_5.png", "LEBKUCHENGEBIRGE", "NICHT AN DER BANDE KNABBERN", (1.0, 0.8, 0.62), 0.1, (0.84, 0.86, 1.0), 2, 0.0)]
REALM_EVERY = (70.0, 120.0)           # s Fahrt zwischen zwei Winterreichen
GATE_LEN = 4.2                        # s Schneewolken-Tor (in der Mitte ist alles Wolke: dort wechselt das Reich)
EVENT_EVERY = (30.0, 60.0)
EVENTS = [("SALTO", 4.0, "GESCHENKE FESTHALTEN!", 1.0), ("KRANZ-TOR", 6.0, "MITTEN DURCH, NADELN INKLUSIVE", 1.0),
          ("GESCHENKEREGEN", 12.0, "UMTAUSCH AUSGESCHLOSSEN", 1.0), ("STERNSCHNUPPEN", 12.0, "WUNSCHZETTEL BEREITHALTEN", 1.0),
          ("POLARLICHT-BOOSTER", 5.0, "DER HIMMEL SCHIEBT AN", 1.0), ("SCHNEESTURM", 11.0, "SICHT: BIS ZUM GEWEIH", 0.8),
          ("DER KRAMPUS", 12.0, "ER KNIPST DIE LICHTERKETTE AUS", 0.4),
          ("DIE CREW STEHT SPALIER", 10.0, "ALLE DA. ALLE LAUT. ALLE KALT.", 0.8)]   # nur mit Crew (Gewicht sonst 0)
EV_SALTO, EV_WREATH, EV_GIFTS, EV_STARS, EV_BOOST, EV_STORM, EV_KRAMPUS, EV_CREW = range(8)
EVENT_KEYS = {"salto": EV_SALTO, "loop": EV_SALTO, "wreath": EV_WREATH, "kranz": EV_WREATH, "gifts": EV_GIFTS,
              "stars": EV_STARS, "boost": EV_BOOST, "storm": EV_STORM, "krampus": EV_KRAMPUS, "crew": EV_CREW}
# Strecke (Welteinheiten: Kamerahöhe über der Bahn = 1)
V = 16.0                              # Einheiten je Sekunde bei Tempo 1
ROAD_W = 1.35                         # halbe Bahnbreite (Eis + Zuckerstangen-Bande)
LANE_W = 0.8                          # Querlage der äußeren Spur (Spur -1..1)
BULB_GAP = 2.0                        # Abstand der Birnen der Lichterkette (wie im Shader; uDist läuft in Vielfachen um)
Z_SPAWN = 46.0                        # so weit vorne entstehen Sprites
Z_FAR = 40.0                          # Vorausschau der Kurve (uCurve)
Z_PASS = 2.3                          # hier ist das Gespann: einsammeln / anecken
Z_GONE = 0.9
N_SPR = 20                            # Sprites auf der Bahn im Shader (uSpr[i]), sortiert von fern nach nah
MAX_SIDE, MAX_TRAFFIC, MAX_ITEMS = 5, 3, 5
N_FLY = 4
KIND_TRAFFIC, KIND_SIDE, KIND_ITEM, KIND_KRAMPUS, KIND_FAN, KIND_CREWRIDE = range(6)
# Die Crew: Fans auf der Schneebande, Kumpel auf dem Rodel im Verkehr, Spalier
FANS_EVERY = (20.0, 45.0)             # s zwischen zwei Fan-Gruppen am Bahnrand
FAN_LAT = (0.55, 0.85)                # Abstand der Fans vom Bahnrand (Welteinheiten, auf der Schneebande)
FAN_GAP = 1.9                         # Abstand der Fans einer Gruppe hintereinander
CREW_TRAFFIC = 0.25                   # Anteil des Verkehrs, der ein Kumpel auf dem Rodel ist
SPALIER_GAP = 3.4                     # Abstand im Spalier (abwechselnd links/rechts)
SPALIER_MAX = 12                      # so viele stehen höchstens Spalier (die Crew zweimal durch)
CHEER_SECONDS = 1.8                   # Einblendung "<NAME> FEUERT AN"
LINE_CHANCE = 0.35                    # so oft statt dessen die Eigenheit ("<NAME> <line>")
LANE_SLOTS = (-1.0, -0.5, 0.0, 0.5, 1.0)
MANUAL_SECONDS = 4.0
AUTO_START = 4.0                      # s bis das Gespann von selbst losfährt
RESTART_AFTER = 20.0                  # s Pause nach dem Anhalten
LOOP_SECONDS = 3.2                    # Salto
FLIP_SECONDS = 14.0                   # so lange steht die Welt kopf, wenn niemand zurückdreht
BOOST_SECONDS = 5.0
GIFTS_SECONDS = 12.0
STARS_SECONDS = 12.0
CANNON_SECONDS = 5.0                  # Schneekanone
STORM_SECONDS = 9.0                   # Schneesturm (danach reißt es in ~1,5 s auf)
STORM_SLOW = 0.58                     # so viel Tempo nimmt der Sturm weg
STUMBLE_SECONDS = 1.2
DARK_BEFORE, DARK_AFTER = 14.0, 22.0  # dunkles Stück der Bahn vor und hinter dem Krampus (Welteinheiten)
RELIGHT_PAST = 4.0                    # so weit hinter dem Krampus gehen die Lichter wieder an
RELIGHT_V = 34.0                      # Einheiten je Sekunde: die Welle zündet Birne um Birne nach vorn
RELIGHT_SECONDS = 2.0                 # so lange klingt der Lichtstoß nach
TREASURE_NAMES = ["GESCHENK", "STERN", "LEBKUCHENHERZ", "GLOCKE", "KUGEL", "ZUCKERSTANGE", "MANDARINE", "KRONE"]
TREASURE_VALUE = [1, 2, 2, 3, 3, 2, 1, 10]
TREASURE_PICK = (0, 0, 0, 0, 1, 2, 2, 3, 4, 5, 6, 6, 7)
CELL_STAR = 1                         # Sternschnuppen legen Sterne auf die Bahn
OBSTACLE_NAMES = ["GRANTIGER SCHNEEMANN", "SCHNEEWEHE", "UMGESTÜRZTE TANNE", "VERWIRRTER PINGUIN", "EISBROCKEN", "KOHLENSACK",
                  "RODEL OHNE FAHRER", "GLÜHWEINPFÜTZE"]
TRAFFIC_NAMES = ["WICHTEL AUF DEM HOLZSCHLITTEN", "ELCH AUF SKIERN", "PINGUIN IM SCHNEEREIFEN", "SCHNEEMANN AUF DEM SCHNEEMOBIL",
                 "EISBÄR AUF DEM RODEL", "GOLFCART MIT DACKELSCHLITTEN", "GOLFCART MIT TANNE", "NUSSKNACKER AUF DEM SCHAUKELPFERD",
                 "LEBKUCHENMANN AUF DEM BACKBLECH", "FUCHS AUF DEM SNOWBOARD", "WALROSS AUF DER EISSCHOLLE", "PAKET-EULE",
                 "POSTSCHLITTEN", "YETI AUF DEM DREIRAD", "TEEKANNEN-SCHNEEPFLUG", "WICHTEL-BOB"]
# Krampus: Zellen in krampus_fig.png (0 steht, 1 schleicht links, 2 schleicht rechts, 3 greift nach oben, 4 zeigt auf den
# Betrachter, 5 beugt sich vor und grinst, 6 erschrocken, 7 rennt weg)
K_STAND, K_LEFT, K_RIGHT, K_UP, K_POINT, K_GRIN, K_SCARED, K_RUN = range(8)


def _load_rgba(path) -> np.ndarray | None:
    """Bild als RGBA (Zeile 0 unten, für GL) aus dem npy-Cache; fehlt die Datei, bleibt die Textur leer."""
    return images.load_rgba(path) if Path(path).exists() else None


def _pairs(val, default, n: int = 4) -> list[tuple[float, float]]:
    """Konfigwert als n Paare: entweder ein Paar [x, y] für alle Zellen oder eine Liste von Paaren (je Zelle eines)."""
    try:
        if val and isinstance(val[0], (list, tuple)):
            out = [(float(p[0]), float(p[1])) for p in val]
        else:
            out = [(float(val[0]), float(val[1]))]
    except (TypeError, ValueError, IndexError):
        out = [default]
    return [out[min(i, len(out) - 1)] for i in range(n)]


class Sprite:
    """Etwas auf oder an der Bahn: Streckenposition s (Welteinheiten), Querlage lat, Art und Zelle im Bogen."""

    def __init__(self, rng: random.Random, kind: int, cell: int, lat: float, s: float):
        self.kind, self.cell, self.lat, self.s = kind, cell, lat, s
        self.seed = rng.random()
        self.v = 0.0                      # Eigentempo (Verkehr fährt mit)
        self.react_z = 12.0               # ab hier weicht der Autopilot aus
        self.passed = False
        self.member = None                # Crew-Mitglied (Fan am Bahnrand, Kumpel im Verkehr)
        self.spalier = False              # Fan steht im Spalier (jubelt durchgehend, +1 Geschenk)

    def treasure(self) -> bool:
        return self.kind == KIND_ITEM and self.cell < 8

    def threat(self) -> bool:
        return self.kind in (KIND_TRAFFIC, KIND_CREWRIDE) or (self.kind == KIND_ITEM and self.cell >= 8)

    def name(self) -> str:
        if self.kind == KIND_ITEM:
            return OBSTACLE_NAMES[self.cell - 8] if self.cell >= 8 else TREASURE_NAMES[self.cell]
        if self.kind == KIND_CREWRIDE and self.member is not None:
            return f"{self.member.name} AUF DEM RODEL"
        return TRAFFIC_NAMES[self.cell % len(TRAFFIC_NAMES)]


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        self.realms = [(i, _load_rgba(ASSETS / r[0])) for i, r in enumerate(REALMS)]
        self.realms = [(i, img) for i, img in self.realms if img is not None]
        want = os.environ.get("KITT_SLEIGH_REALM", "")
        self.realm = 0                                   # Index in self.realms
        if want.isdigit():
            self.realm = next((k for k, (i, _) in enumerate(self.realms) if i == int(want)), 0)
        self.scene = self.realms[self.realm][1] if self.realms else None
        self.scene_ver = 1
        self.rider = _load_rgba(ASSETS / "sleigh_rider.png")
        self.traffic = _load_rgba(ASSETS / "sleigh_traffic.png")
        self.side = _load_rgba(ASSETS / "sleigh_side.png")
        self.items = _load_rgba(ASSETS / "sleigh_items.png")
        self.fly_tex = _load_rgba(ASSETS / "sleigh_flyers.png")
        self.wreath = _load_rgba(ASSETS / "sleigh_wreath.png")
        self.bits = _load_rgba(ASSETS / "xmas_bits.png")
        self.krampus_tex = _load_rgba(ASSETS / "krampus_fig.png")
        self.crew = crewlib.load("xmas")                                 # Marcs Kumpels; leer, solange die Bögen fehlen
        self.crew_on = bool(self.crew.with_body) and self.crew.body is not None
        self.crew_tex = self.crew.body if self.crew_on else None
        self.plate_h = float(scene_cfg.get("horizon", 0.5))             # Horizont in der Platte
        self.screen_h = float(scene_cfg.get("screen_horizon", 0.54))    # Horizont auf dem Schirm
        self.realm_every = tuple(float(v) for v in scene_cfg.get("realm_every", REALM_EVERY))
        self.auto_start = float(scene_cfg.get("auto_start", AUTO_START))
        self.restart_after = float(scene_cfg.get("restart_after", RESTART_AFTER))
        self.rider_cells = max(1, min(4, int(scene_cfg.get("rider_cells", 4))))   # 1 = nur die Zelle "geradeaus" benutzen
        self.rider_size = float(scene_cfg.get("rider_size", 0.8))       # Zellenhöhe des Gespanns in Bildhöhen
        # Rote Nase des linken Leittiers: Lage in der Zelle (x von links, y von unten, 0..1), ein Paar oder je Zelle eines
        self.nose = _pairs(scene_cfg.get("nose", [0.37, 0.43]), (0.37, 0.43))
        self.nose_size = float(scene_cfg.get("nose_size", 0.045))       # Radius des Scheins in Zellenbreiten
        # Rote Augen des Krampus: Lage in seiner Zelle (x, y von unten) und halber Augenabstand, in Zellenbreiten
        eyes = scene_cfg.get("krampus_eyes", [0.5, 0.8, 0.045])
        self.krampus_eyes = (float(eyes[0]), float(eyes[1]), float(eyes[2]))
        self.krampus_size = float(scene_cfg.get("krampus_size", 3.0))   # Höhe des Krampus in Welteinheiten (Kamera = 1)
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
        self.chase = 0.0                   # Lauflicht der Lichterkette rückt je Beat einen Platz
        self.chase_target = 0.0
        self.riding = False
        self.speed = 0.0
        self.dist = 0.0
        self.gallop = 0.0
        self.snow_fly = 0.0                # Flugphase der Flocken (läuft mit der Strecke)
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
        self.gifts = 0                     # Zähler GESCHENKE
        self.collect_t0 = -10.0
        self.collect_cell = 0
        self.collect_name = ""
        self.stumble_t0 = -10.0
        self.stumble_name = ""
        self.stumble_lost = 0
        self.loop_t0 = -10.0
        self.flip = False
        self.flip_k = 0.0
        self.flip_until = 0.0
        self.boost_until = -10.0
        self.boost_k = 0.0
        self.aurora_until = -10.0          # Polarlicht-Booster: Bänder am Himmel
        self.aurora_k = 0.0
        self.bell_until = -10.0            # Glöckchen-Booster (Startknopf)
        self.bell_k = 0.0
        self.rain_until = -10.0            # Geschenkeregen
        self.rain_k = 0.0
        self.stars_until = -10.0
        self.stars_k = 0.0
        self.cannon_t0 = -10.0
        self.storm_until = -10.0
        self.storm_k = 0.0
        self.storm_dir = 1.0
        self.storm_cleared_t0 = -10.0
        self.wreath_s: float | None = None
        self.wreath_flash_t0 = -10.0
        self.krampus: Sprite | None = None
        self.dark_seg: tuple[float, float] | None = None
        self.dark_k = 0.0
        self.dark_on = False
        self.relit = False                 # der Lichtstoß läuft gerade durch das dunkle Stück
        self.relight_t0 = -10.0
        self.gate_t0 = -10.0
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
        self.forced = [k.strip().lower() for k in os.environ.get("KITT_SLEIGH_EVENT", "").split(",") if k.strip()]
        self.forced_at = now + float(os.environ.get("KITT_SLEIGH_AT", "3") or 3.0)
        if self.forced:
            self.auto_start_at = now + 0.1
        ok = lambda a: "ok" if a is not None else "fehlt"
        log.info("Schlittenfahrt: %d Winterreiche, Gespann %s, Verkehr %s, Bahnrand %s, Schätze %s, Flieger %s, Kranz %s, "
                 "Kleinkram %s, Krampus %s, Crew %s%s", len(self.realms), ok(self.rider), ok(self.traffic), ok(self.side),
                 ok(self.items), ok(self.fly_tex), ok(self.wreath), ok(self.bits), ok(self.krampus_tex),
                 ", ".join(m.name for m in self.crew.with_body) if self.crew_on else "keine",
                 " (im Einhorn-Strampler)" if self.crew_on and not getattr(self.crew, "costume", "") else "")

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

    def _realm(self) -> tuple:
        return REALMS[self.realms[self.realm][0]] if self.realms else REALMS[0]

    # -- Aktionen ----------------------------------------------------------
    def start(self, auto: bool = False) -> None:
        if self.riding:
            return
        self.riding = True
        now = time.monotonic()
        self.started_at = now
        if self.next_event_at <= 0.0:
            self.next_event_at = now + self.rng.uniform(*EVENT_EVERY) * (0.3 if self.demo else 0.6)
        log.info("Losgefahren (%s)", "von selbst" if auto else "Startknopf")

    def stop(self) -> None:
        if not self.riding:
            return
        self.riding = False
        self.auto_start_at = time.monotonic() + self.restart_after
        secs = int(time.monotonic() - self.started_at)
        log.info("Angehalten nach %d:%02d, %d Geschenke", secs // 60, secs % 60, self.gifts)
        wled.apply_mode_async("sleighride")

    def change_lane(self, d: float) -> None:
        """Knüppel: halbe Spur je Druck, Autopilot für 4 s aus."""
        self.lane_target = max(-1.0, min(1.0, round((self.lane_target + d * 0.5) * 2.0) / 2.0))
        self.manual_until = time.monotonic() + MANUAL_SECONDS

    def booster(self, now: float | None = None, why: str = "", aurora: bool = True) -> None:
        """Schub. Mit `aurora` der Polarlicht-Booster (Bänder am Himmel), sonst der Glöckchen-Booster (Startknopf)."""
        now = now or time.monotonic()
        self.boost_until = now + BOOST_SECONDS
        if aurora:
            self.aurora_until = now + BOOST_SECONDS + 1.5
        else:
            self.bell_until = now + 1.6
        self.burst_t0 = now
        if not self.dark_on:
            self._led_event("sleighride_boost", now + BOOST_SECONDS)
        log.info("%s%s", "Polarlicht-Booster" if aurora else "Glöckchen-Booster", f" ({why})" if why else "")

    def salto(self, now: float | None = None) -> None:
        now = now or time.monotonic()
        if now - self.loop_t0 < LOOP_SECONDS + 1.0:
            return
        self.loop_t0 = now
        self.burst_t0 = now
        if not self.dark_on:
            self._led_event("sleighride_loop", now + LOOP_SECONDS + 0.8)
        log.info("Salto")

    def toggle_flip(self) -> None:
        self.flip = not self.flip
        self.flip_until = time.monotonic() + FLIP_SECONDS
        log.info("Welt steht %s", "kopf" if self.flip else "wieder richtig")

    def cannon(self) -> None:
        self.cannon_t0 = time.monotonic()
        self.burst_t0 = self.cannon_t0
        log.info("Schneekanone")

    def wreath_gate(self) -> None:
        if self.wreath_s is None:
            self.wreath_s = self.dist + Z_SPAWN
            log.info("Kranz-Tor voraus")

    def gift_rain(self) -> None:
        self.rain_until = time.monotonic() + GIFTS_SECONDS
        log.info("Geschenkeregen")

    def shooting_stars(self) -> None:
        self.stars_until = time.monotonic() + STARS_SECONDS
        self.next_item_s = min(self.next_item_s, self.dist + Z_SPAWN)
        log.info("Sternschnuppen")

    def snowstorm(self, now: float | None = None) -> None:
        """Schneesturm: Sicht weiß, Flocken quer, Tempo runter, der Autopilot fährt auf Sicht; danach reißt es auf."""
        now = now or time.monotonic()
        if now < self.storm_until:
            return
        self.storm_until = now + STORM_SECONDS
        self.storm_dir = self.rng.choice((-1.0, 1.0))
        if not self.dark_on:
            self._led_event("sleighride_storm", now + STORM_SECONDS + 1.0)
        log.info("Schneesturm (von %s)", "links" if self.storm_dir > 0 else "rechts")

    def krampus_comes(self) -> None:
        """Der Krampus steht am Bahnrand: auf dem Stück Bahn um ihn sind alle Lichter aus."""
        if self.krampus is not None or self.dark_seg is not None:
            return
        side = self.rng.choice((-1.0, 1.0))
        self.krampus = Sprite(self.rng, KIND_KRAMPUS, K_RIGHT if side < 0 else K_LEFT, side * (ROAD_W + 0.7), self.dist + Z_SPAWN)
        self.sprites.append(self.krampus)
        log.info("Der Krampus steht am Bahnrand (%s)", "links" if side < 0 else "rechts")

    # -- Die Crew ----------------------------------------------------------
    def _fan(self, member, lat: float, s: float, spalier: bool = False) -> Sprite:
        sp = Sprite(self.rng, KIND_FAN, member.body(crewlib.B_CHEER if spalier else crewlib.B_WAVE), lat, s)
        sp.member, sp.spalier = member, spalier
        self.sprites.append(sp)
        return sp

    def fans(self, n: int | None = None) -> None:
        """Eine Gruppe von 1-3 Kumpels steht hintereinander auf der Schneebande und feuert an (Seite wechselt je Gruppe)."""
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
        """Ereignis: alle Kumpels stehen links und rechts im Wechsel Spalier und jubeln, jeder passierte +1 Geschenk."""
        if not self.crew_on:
            return
        pool = list(self.crew.with_body)
        self.rng.shuffle(pool)
        n = min(SPALIER_MAX, max(6, 2 * len(pool)))
        side = self.rng.choice((-1.0, 1.0))
        for k in range(n):
            self._fan(pool[k % len(pool)], side * (ROAD_W + 0.65), self.dist + Z_SPAWN + SPALIER_GAP * k, spalier=True)
            side = -side
        self.next_fans_at = max(self.next_fans_at, time.monotonic() + 25.0)
        log.info("Die Crew steht Spalier (%d Plätze, %d Mitglieder)", n, len(pool))

    def crew_rider(self, s: float | None = None) -> Sprite | None:
        """Ein Kumpel fährt auf dem Rodel voraus (Verkehr): der Autopilot überholt ihn."""
        m = self.crew.pick(self.rng, body=True) if self.crew_on else None
        if m is None:
            return None
        sp = Sprite(self.rng, KIND_CREWRIDE, m.body(crewlib.B_RIDE), self.rng.choice((-1.0, 0.0, 1.0)) * LANE_W,
                    s if s is not None else self.dist + Z_SPAWN)
        sp.member = m
        sp.v = self.rng.uniform(0.25, 0.45)
        self._arm_reaction(sp)
        self.sprites.append(sp)
        log.info("%s fährt auf dem Rodel voraus", m.name)
        return sp

    def _cheer(self, sp: Sprite, now: float) -> None:
        m = sp.member
        if sp.spalier:
            self.gifts += 1
            self.cheer_text = f"+1  {m.name}"
        elif m.line and self.rng.random() < LINE_CHANCE:
            self.cheer_text = f"{m.name} {m.line.upper()}"
        else:
            self.cheer_text = f"{m.name} FEUERT AN"
        self.cheer_t0, self.cheer_color = now, m.color
        self.cheer_x = 0.3 if sp.lat < 0.0 else 0.7

    def gate(self, now: float | None = None) -> None:
        """Schneewolken-Tor in ein anderes Winterreich (nie dasselbe), wenn mehr als eines vorhanden ist."""
        now = now or time.monotonic()
        if now - self.gate_t0 < GATE_LEN + 2.0:
            return
        if len(self.realms) > 1:
            self.realm_next = self.rng.choice([k for k in range(len(self.realms)) if k != self.realm])
        self.gate_t0 = now
        self.gate_swapped = False
        if not self.dark_on:
            self._led_event("sleighride_gate", now + GATE_LEN)
        log.info("Schneewolken-Tor: %s -> %s", self._realm_name(self.realm), self._realm_name(self.realm_next))

    def _realm_name(self, k: int) -> str:
        return REALMS[self.realms[k][0]][1] if self.realms else "WINTER"

    def _event(self, kind: int, now: float) -> None:
        if kind == EV_CREW and not self.crew_on:
            return
        self.event_name = EVENTS[kind]
        self.event_t0 = now
        {EV_SALTO: lambda: self.salto(now), EV_WREATH: self.wreath_gate, EV_GIFTS: self.gift_rain, EV_STARS: self.shooting_stars,
         EV_BOOST: lambda: self.booster(now, "Ereignis"), EV_STORM: lambda: self.snowstorm(now), EV_KRAMPUS: self.krampus_comes,
         EV_CREW: self.crew_spalier}[kind]()

    def _event_weight(self, kind: int, now: float) -> float:
        """Gewicht eines Ereignisses jetzt: Crew nur mit Crew, Sturm und Krampus nie zusammen."""
        stormy = now < self.storm_until + 3.0
        krampus = self.krampus is not None or self.dark_seg is not None
        if kind == EV_CREW and not self.crew_on:
            return 0.0
        if kind in (EV_STORM, EV_KRAMPUS) and (stormy or krampus):
            return 0.0
        if kind == EV_WREATH and stormy:                                  # durch den Kranz will man etwas sehen
            return 0.0
        return EVENTS[kind][3]

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _drop(self, now: float) -> None:
        self.booster(now, "Drop")
        self.salto(now)
        self.chase_target += 2.0

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.riding:
                self.booster(why="Startknopf", aurora=False)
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
            self.cannon()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.toggle_flip()

    # -- Bahn bevölkern ----------------------------------------------------
    def _count(self, *kinds: int) -> int:
        return sum(1 for sp in self.sprites if sp.kind in kinds)

    def _spawn(self, now: float) -> None:
        ahead = self.dist + Z_SPAWN
        if ahead >= self.next_side_s:                                    # Tannen, Laternen, Nussknacker: abwechselnd links/rechts
            if self._count(KIND_SIDE) < MAX_SIDE:
                self.side_flip = -self.side_flip
                lat = self.side_flip * (ROAD_W + self.rng.uniform(0.8, 1.3))
                self.sprites.append(Sprite(self.rng, KIND_SIDE, self.rng.randrange(16), lat, self.next_side_s))
            self.next_side_s += self.rng.uniform(7.0, 12.0)
        if ahead >= self.next_item_s:                                    # Schätze in Reihen, dazwischen Hindernisse
            stars = now < self.stars_until
            free = MAX_ITEMS - self._count(KIND_ITEM)
            lane = self.rng.choice(LANE_SLOTS)
            if stars or self.rng.random() > 0.22 + 0.25 * self.energy:
                n = min(free, 3 if stars else self.rng.choice((1, 2, 3, 3)))
                cell = CELL_STAR if stars else self.rng.choice(TREASURE_PICK)
                for k in range(n):
                    self.sprites.append(Sprite(self.rng, KIND_ITEM, cell, lane * LANE_W, self.next_item_s + 2.4 * k))
                self.next_item_s += 2.4 * max(n, 1) + (self.rng.uniform(3.0, 6.0) if stars else self.rng.uniform(6.0, 13.0))
            else:
                if free > 0:
                    sp = Sprite(self.rng, KIND_ITEM, 8 + self.rng.randrange(8), lane * LANE_W, self.next_item_s)
                    self._arm_reaction(sp)
                    self.sprites.append(sp)
                self.next_item_s += self.rng.uniform(7.0, 14.0)
        if ahead >= self.next_traffic_s:                                 # Verkehr fährt in dieselbe Richtung, wir überholen
            if self._count(KIND_TRAFFIC, KIND_CREWRIDE) < MAX_TRAFFIC:
                if self.crew_on and self.rng.random() < CREW_TRAFFIC:   # etwa jedes vierte: ein Kumpel auf dem Rodel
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
        if now >= self.next_fly_at:                                      # Himmel: Ballon, Engel, Eule ziehen vorbei
            i = next((k for k, fl in enumerate(self.flyers) if fl is None), None)
            if i is not None:
                self.flyers[i] = {"cell": self.rng.randrange(16), "x": self.rng.uniform(-0.75, 0.75), "y": self.rng.uniform(0.06, 0.3),
                                  "k": 0.0, "v": self.rng.uniform(0.05, 0.1)}
            self.next_fly_at = now + self.rng.uniform(4.0, 9.0)

    def _arm_reaction(self, sp: Sprite) -> None:
        """Wann der Autopilot auf dieses Hindernis reagiert; bei hohem Tempo gelegentlich zu spät (Rumms). Im Schneesturm
        fährt er auf Sicht und nie zu spät."""
        late = (self.speed > 0.7 and self.storm_k < 0.2 and time.monotonic() - self.stumble_t0 > 30.0
                and self.rng.random() < 0.1)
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
                        self.gifts += TREASURE_VALUE[sp.cell]
                        self.collect_t0, self.collect_cell = now, sp.cell
                        self.collect_name = TREASURE_NAMES[sp.cell]
                        continue                                         # eingesammelt: weg
                    self.stumble_t0 = now
                    self.stumble_name = sp.name()
                    self.stumble_lost = min(self.gifts, 3)
                    self.gifts -= self.stumble_lost
                    log.info("Angeeckt: %s (%d Geschenke vom Schlitten gefallen)", self.stumble_name, self.stumble_lost)
            if z < Z_GONE:
                if sp is self.krampus:
                    self.krampus = None
                    log.info("Der Krampus ist vorbei")
                continue
            keep.append(sp)
        self.sprites = keep
        # Kranz-Tor und Krampus kommen auch im Trab (Stille, Schneesturm) in ein paar Sekunden heran
        crawl = max(0.0, 6.5 - self.speed * V) * dt * (1.0 if self.riding else 0.0)
        if self.wreath_s is not None:
            self.wreath_s -= crawl
        if self.krampus is not None:
            self.krampus.s -= 0.6 * crawl
            z = self.krampus.s - self.dist
            sneak = K_RIGHT if self.krampus.lat < 0.0 else K_LEFT        # schleicht zur Bahn hin
            # fern: schleicht; dann greift er nach der Lichterkette; nah: zeigt auf uns, beugt sich vor und grinst
            self.krampus.cell = sneak if z > 22.0 else (K_UP if z > 10.0 else (K_POINT if z > 5.0 else K_GRIN))
        for i, fl in enumerate(self.flyers):
            if fl is None:
                continue
            fl["k"] += dt * fl["v"] * (0.4 + 1.2 * self.speed)
            if fl["k"] >= 1.0:
                self.flyers[i] = None
        if self.wreath_s is not None and self.wreath_s - self.dist < 0.25:
            self.wreath_s = None
            self.wreath_flash_t0 = now
            self.burst_t0 = now
            self.gifts += 5
            log.info("Durch das Kranz-Tor")

    # -- Autopilot ---------------------------------------------------------
    def _autopilot(self, now: float) -> None:
        if now < self.manual_until or now < self.ap_next:
            return
        self.ap_next = now + 0.2
        careful = self.storm_k > 0.3                                     # Schneesturm: auf Sicht, keine Schatzsuche quer über die Bahn
        see_far = 9.0 if careful else 20.0
        best, best_score, danger = self.lane_target, -1e9, ""
        scores = {}
        for c in LANE_SLOTS:
            score = -(0.5 if careful else 0.22) * abs(c - self.lane_target) - (0.25 if careful else 0.05) * abs(c)
            for sp in self.sprites:
                z = sp.s - self.dist
                if z < 1.6 or sp.kind in (KIND_SIDE, KIND_KRAMPUS, KIND_FAN):
                    continue
                dl = abs(sp.lat / LANE_W - c)
                if sp.treasure():
                    if z < see_far and dl < 0.3:
                        score += (0.5 if careful else 1.0) * (1.0 - z / see_far)
                else:
                    react = max(sp.react_z, 12.0) if careful else sp.react_z
                    if z < react and dl < (0.8 if careful else 0.6):
                        score -= 3.0 + 3.0 * (1.0 - z / (react + 1.0))
            if self.wreath_s is not None and self.wreath_s - self.dist < 24.0:   # Kranz-Tor: mitten durch
                score -= 1.2 * abs(c)
            scores[c] = score
            if score > best_score:
                best, best_score = c, score
        if best != self.lane_target:
            cur = scores.get(self.lane_target, 0.0)
            if cur < -2.0:                                               # Spurwechsel wegen eines Hindernisses: ansagen
                for sp in self.sprites:
                    z = sp.s - self.dist
                    if sp.threat() and 1.6 <= z < max(sp.react_z, 12.0 if careful else 0.0) and abs(sp.lat / LANE_W - self.lane_target) < 0.8:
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
                "uFlyTex": (tex(self.fly_tex), 1), "uWreathTex": (tex(self.wreath), 1), "uBitsTex": (tex(self.bits), 1),
                "uKrampusTex": (tex(self.krampus_tex), 1), "uCrewTex": (tex(self.crew_tex), 1)}

    def led_state(self) -> dict:
        """LED-Board, Programm "xmas": das Muster wandert mit der gefahrenen Strecke, Glitzer mit den Höhen, Palette je
        Winterreich, Polarlicht im Fjord und beim Booster, Flocken im Schneesturm, Krampusnacht auf dem dunklen Stück;
        große Ereignisse (Booster, Salto, Tor, Kranz, Schneekanone, Licht wieder an) als Goldstoß."""
        realm = self._realm()
        return {"flow": float(self.dist / 60.0), "speed": float(self.speed),
                "level": float(0.45 + 0.4 * self.live_s + 0.15 * self.boost_k) * (1.0 if self.riding else 0.6),
                "sparkle": float(min(1.0, self.high_s * 1.4 + 0.5 * self.stars_k)), "burst_t0": float(self.burst_t0),
                "palette": int(realm[6]), "aurora": float(max(self.aurora_k, 0.6 * realm[7])),
                "snow": float(self.storm_k), "dark": float(self.dark_k)}

    def uniform_names(self):
        names = ["uSceneTex", "uRiderTex", "uTrafficTex", "uSideTex", "uItemsTex", "uFlyTex", "uWreathTex", "uBitsTex", "uKrampusTex",
                 "uCrewTex", "uCrewSize", "uCrewRows",
                 "uSceneSize", "uRiderSize", "uTrafficSize", "uSideSize", "uItemsSize", "uFlySize", "uWreathSize", "uBitsSize",
                 "uKrampusSize", "uSeed", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse", "uBeatAge", "uChase",
                 "uSpeed", "uDist", "uGallop", "uRiding", "uCurve", "uHill", "uPan", "uCamX", "uLaneVel", "uRoll",
                 "uHorizon", "uPlateH", "uHaze", "uIce", "uNight", "uRider", "uNose", "uCollect", "uStumbleT", "uBoostK", "uBellK",
                 "uAurora", "uRainK", "uStarsK", "uCannonT", "uWreathZ", "uWreathFlash", "uDark", "uDarkK", "uRelight",
                 "uKrEyes", "uKrSize", "uStorm", "uSnow", "uGateT", "uGateLen"]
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
            self.chase_target += 1.0                                     # jeder Beat rückt das Lauflicht einen Platz weiter
            self.fan_pose ^= 1                                           # Fans: winken <-> jubeln
        elif live < 0.5 and now - self.last_beat > 0.9:                  # ohne Musik läuft die Lichterkette gemächlich weiter
            self.last_beat = now
            self.chase_target += 1.0
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.4)
        self.chase += (self.chase_target - self.chase) * min(1.0, dt / 0.12)
        if self.chase > 400.0:
            self.chase -= 400.0
            self.chase_target -= 400.0
        if live and self.energy > 0.03 and e_fast < 0.5 * self.energy:
            self.quiet_since = self.quiet_since or now
            if now - self.quiet_since > 0.4:
                self.drop_armed = True
        else:
            self.quiet_since = None
        if self.drop_armed and beat > 0.5 and e_fast > 1.05 * self.energy and now - self.last_drop > 12.0 and self.riding:
            self.drop_armed = False
            self.last_drop = now
            log.info("Drop: Polarlicht-Booster und Salto")
            self._drop(now)
        # Zustände weich nachführen
        ease = lambda cur, on, tau_in, tau_out: cur + ((1.0 if on else 0.0) - cur) * min(1.0, dt / (tau_in if on else tau_out))
        self.boost_k = ease(self.boost_k, now < self.boost_until, 0.3, 1.2)
        self.aurora_k = ease(self.aurora_k, now < self.aurora_until, 0.7, 1.8)
        self.bell_k = ease(self.bell_k, now < self.bell_until, 0.1, 0.5)
        self.rain_k = ease(self.rain_k, now < self.rain_until, 0.8, 1.5)
        self.stars_k = ease(self.stars_k, now < self.stars_until, 0.8, 1.5)
        storm_was = self.storm_k
        self.storm_k = ease(self.storm_k, now < self.storm_until, 1.3, 0.75)      # zieht langsam zu, reißt schnell auf
        if storm_was > 0.5 >= self.storm_k:
            self.storm_cleared_t0 = now
            self.burst_t0 = now
            log.info("Der Schneesturm reißt auf")
        if self.flip and now >= self.flip_until:
            self.flip = False
        self.flip_k += ((1.0 if self.flip else 0.0) - self.flip_k) * min(1.0, dt / 0.5)
        # Losfahren von selbst (bzw. nach der Pause wieder)
        if not self.riding and now >= self.auto_start_at:
            self.start(auto=True)
        # Tempo: Energie der Musik, Beat-Schub, Booster; Stille = Trab, nie ganz stehen; der Schneesturm bremst
        if self.riding:
            target = 0.22 + 0.62 * self.energy + 0.08 * self.beat_pulse + 0.7 * self.boost_k
            if live < 0.5:
                target = 0.14 + 0.7 * self.boost_k
            target = max(0.12, target * (1.0 - STORM_SLOW * self.storm_k))
        else:
            target = 0.0
        self.speed += (target - self.speed) * min(1.0, dt / (1.0 if target > self.speed else 2.2))
        step = dt * self.speed * V
        self.dist += step
        self.gallop += dt * (1.5 + 6.0 * self.speed) * (1.0 if self.riding else 0.0)
        self.snow_fly = (self.snow_fly + dt * (0.9 * self.speed + 0.25 * self.storm_k)) % 1000.0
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
        # Krampus: dunkles Stück der Bahn (relativ zur Kamera). Es bleibt liegen, auch wenn er schon hinter uns ist. Sind wir
        # `RELIGHT_PAST` an ihm vorbei, gehen die Lichter mit einem Stoß wieder an: die Welle läuft mit `RELIGHT_V` nach
        # vorn und zündet Birne um Birne, bis das Stück zu Ende ist.
        if self.krampus is not None:
            self.dark_seg = (self.krampus.s - DARK_BEFORE, self.krampus.s + DARK_AFTER)
        dark = (0.0, -1.0)
        if self.dark_seg is not None:
            a, b = self.dark_seg
            if not self.relit and self.krampus is None and self.dist >= b - DARK_AFTER + RELIGHT_PAST:
                self.relit = True
                self.relight_t0 = now
                self.burst_t0 = now
                log.info("Die Lichter gehen wieder an")
            if self.relit:
                a = max(a, self.dist + 1.0 + (now - self.relight_t0) * RELIGHT_V)
            if a >= b or b - self.dist < 0.6:
                self.dark_seg, self.relit = None, False
            else:
                dark = (a - self.dist, b - self.dist)
        inside = self.dark_seg is not None and not self.relit and dark[0] < 1.5
        if inside != self.dark_on:
            self.dark_on = inside
            self.led_back_at = None
            wled.apply_mode_async("sleighride_dark" if inside else "sleighride")
        self.dark_k += ((1.0 if inside else 0.0) - self.dark_k) * min(1.0, dt / (0.5 if inside else 0.2))
        # Ereignisse
        if self.riding and now >= self.next_event_at and now - self.gate_t0 > GATE_LEN + 3.0:
            kinds = list(range(len(EVENTS)))
            weights = [self._event_weight(k, now) for k in kinds]
            kind = self.rng.choices(kinds, weights=weights)[0]
            self._event(kind, now)
            self.next_event_at = now + EVENTS[kind][1] + self.rng.uniform(*EVENT_EVERY) * (0.25 if self.demo else 1.0)
        # Schneewolken-Tor: in der Mitte ist alles Wolke, dort wird die Platte getauscht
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
            wled.apply_mode_async("sleighride")
        # Tests: bestimmte Ereignisse erzwingen bzw. im Demo-Lauf alles der Reihe nach
        if self.forced and now >= self.forced_at:
            name = self.forced.pop(0)
            self.forced_at = now + 7.0
            if name in EVENT_KEYS:
                self._event(EVENT_KEYS[name], now)
            else:
                {"gate": lambda: self.gate(now), "cannon": self.cannon, "flip": self.toggle_flip,
                 "stumble": lambda: self._test_stumble(now), "fans": lambda: self.fans(3), "crewride": self.crew_rider,
                 "bells": lambda: self.booster(now, "Test", aurora=False), "drop": lambda: self._drop(now)}.get(name, lambda: None)()
        if self.demo and self.riding and now >= self.demo_next:
            seq = ("cannon", "boost", "left", "wreath", "gifts", "storm", "right", "salto", "krampus", "stars", "flip", "bells",
                   "gate", "drop")
            if self.crew_on:
                seq = seq[:3] + ("crew",) + seq[3:]
            pick = seq[self.demo_i % len(seq)]
            self.demo_i += 1
            if pick in EVENT_KEYS:
                self._event(EVENT_KEYS[pick], now)
            else:
                {"cannon": self.cannon, "left": lambda: self.change_lane(-1.0), "right": lambda: self.change_lane(1.0),
                 "flip": self.toggle_flip, "gate": lambda: self.gate(now), "drop": lambda: self._drop(now),
                 "bells": lambda: self.booster(now, "Demo", aurora=False)}[pick]()
            self.demo_next = now + 6.0
        # Blickwinkel: Schräglage in der Kurve und beim Spurwechsel, Salto (eine ganze Drehung), Welt steht kopf
        roll = -self.c0 * 5.0 * min(1.0, self.speed * 2.0) - 0.035 * max(-1.5, min(1.5, self.lane_vel))
        lk = (now - self.loop_t0) / LOOP_SECONDS
        if 0.0 <= lk < 1.0:
            roll += 2.0 * math.pi * (lk * lk * (3.0 - 2.0 * lk))
        roll += math.pi * self.flip_k
        # Gespann: Zelle nach Spurwechsel und Tempo (nur so viele Zellen, wie der Bogen sauber hergibt)
        cell = 0
        if self.rider_cells >= 3 and abs(self.lane_vel) > 0.35:
            cell = 1 if self.lane_vel < 0.0 else 2
        elif self.rider_cells >= 4 and self.boost_k > 0.5:
            cell = 3
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        realm = self._realm()
        haze, night, ice, fjord = realm[3], realm[4], realm[5], realm[7]
        if not self.realms:
            haze, night, ice, fjord = (0.74, 0.8, 0.96), 0.35, (0.7, 0.86, 1.0), 0.0
        # Polarlicht: im Fjord immer (wogt mit den Mitten), beim Booster kräftig
        aurora = max(self.aurora_k, fjord * (0.4 + 0.35 * self.mid_s))
        rl = now - self.relight_t0
        out = {
            "uSceneSize": size(self.scene), "uRiderSize": size(self.rider), "uTrafficSize": size(self.traffic),
            "uSideSize": size(self.side), "uItemsSize": size(self.items), "uFlySize": size(self.fly_tex),
            "uWreathSize": size(self.wreath), "uBitsSize": size(self.bits), "uKrampusSize": size(self.krampus_tex),
            "uCrewSize": size(self.crew_tex), "uCrewRows": float(self.crew.rows),
            "uSeed": self.seed, "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy,
            "uLive": self.live_s, "uBeatPulse": self.beat_pulse, "uBeatAge": min(9.0, now - self.last_beat),
            "uChase": self.chase % 4.0, "uSpeed": self.speed, "uDist": self.dist % 16000.0,
            "uGallop": self.gallop % (200.0 * math.pi), "uRiding": 1.0 if self.riding else 0.0,
            "uCurve": (self.c0 * 0.5, (self.c1 - self.c0) / (6.0 * Z_FAR)), "uHill": self.hill, "uPan": self.pan % 1000.0,
            "uCamX": self.lane * LANE_W, "uLaneVel": self.lane_vel, "uRoll": roll,
            "uHorizon": self.screen_h, "uPlateH": self.plate_h, "uHaze": haze, "uIce": ice, "uNight": night,
            "uRider": (float(cell), self.rider_size),
            "uNose": (self.nose[cell][0], self.nose[cell][1], self.nose_size),
            "uCollect": ((now - self.collect_t0) if now - self.collect_t0 < 0.8 else -1.0, float(self.collect_cell)),
            "uStumbleT": (now - self.stumble_t0) if now - self.stumble_t0 < STUMBLE_SECONDS else -1.0,
            "uBoostK": self.boost_k, "uBellK": self.bell_k, "uAurora": aurora, "uRainK": self.rain_k, "uStarsK": self.stars_k,
            "uCannonT": (now - self.cannon_t0) if now - self.cannon_t0 < CANNON_SECONDS else -1.0,
            "uWreathZ": (self.wreath_s - self.dist) if self.wreath_s is not None else -1.0,
            "uWreathFlash": (now - self.wreath_flash_t0) if now - self.wreath_flash_t0 < 1.5 else -1.0,
            "uDark": dark, "uDarkK": self.dark_k,
            "uRelight": (rl, 1.0 + rl * RELIGHT_V) if rl < RELIGHT_SECONDS else (-1.0, 0.0),
            "uKrEyes": self.krampus_eyes, "uKrSize": self.krampus_size,
            "uStorm": (self.storm_k, self.storm_dir), "uSnow": (self.snow_fly, 0.75 + 0.25 * min(1.0, self.storm_k + (1.0 if 0.0 <= gk < GATE_LEN else 0.0))),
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

    def _test_stumble(self, now: float) -> None:
        self.stumble_t0, self.stumble_name, self.stumble_lost = now, OBSTACLE_NAMES[0], min(self.gifts, 3)

    def overlays(self, t: float):
        now = time.monotonic()
        out = []
        ice, gold, red = (170, 225, 255), (255, 215, 110), (255, 110, 95)
        if not self.riding:
            out.append(("S C H L I T T E N F A H R T", 0.05, 0.5, 0.66, (255, 255, 255), 0.8 + 0.2 * np.sin(t * 2.0)))
            out.append(("STARTKNOPF = LOSFAHREN      KIPPSCHALTER = ANHALTEN", 0.02, 0.5, 0.59, (255, 255, 255), 0.8))
            wait = self.auto_start_at - now
            if 0.0 < wait < 6.0:
                out.append((f"DIE RENTIERE SCHARREN: NOCH {int(wait) + 1} S", 0.022, 0.5, 0.53, gold, 0.6 + 0.3 * np.sin(t * 6.0)))
            return out
        out.append((f"GESCHENKE  {self.gifts}", 0.03, 0.13, 0.93, gold, 0.9))
        out.append((f"{int(1 + 8 * self.speed)} RENTIERSTÄRKEN", 0.018, 0.13, 0.895, (255, 255, 255), 0.6))
        rest = self.manual_until - now
        if rest > 0.0:
            out.append((f"DU LENKST ({int(rest) + 1} S)", 0.018, 0.87, 0.93, gold, 0.8))
        elif self.storm_k > 0.3:
            out.append(("DIE RENTIERE FAHREN AUF SICHT", 0.018, 0.85, 0.93, (255, 255, 255), 0.6 + 0.2 * np.sin(t * 5.0)))
        else:
            out.append(("DIE RENTIERE LENKEN", 0.018, 0.87, 0.93, ice, 0.5 + 0.15 * np.sin(t * 3.0)))
        ct = now - self.collect_t0
        if ct < 1.0:
            out.append((f"+{TREASURE_VALUE[self.collect_cell]}  {self.collect_name}", 0.03, 0.5, 0.44 + 0.08 * ct, gold, 1.0 - ct))
        rk = now - self.realm_shown_t0
        if rk < 4.5 and self.realms:
            name, line = self._realm()[1:3]
            a = min(1.0, max(0.0, (rk - 0.6) * 1.5)) * min(1.0, (4.5 - rk) / 1.0)
            out.append((name, 0.045, 0.5, 0.8, (255, 255, 255), 0.95 * a))
            out.append((line, 0.02, 0.5, 0.75, gold, 0.85 * a))
        elif self.event_name is not None and now - self.event_t0 < min(4.0, self.event_name[1]):
            name, length, line, _w = self.event_name
            k = (now - self.event_t0) / min(4.0, length)
            a = min(1.0, k * 6.0) * min(1.0, (1.0 - k) * 4.0)
            out.append((name, 0.04, 0.5, 0.8, (255, 255, 255), 0.95 * a))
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
            a = (1.0 - st / STUMBLE_SECONDS) * (0.6 + 0.4 * np.sin(t * 25.0))
            out.append((f"RUMMS!  {self.stumble_name}", 0.04, 0.5, 0.5, red, a))
            if self.stumble_lost:
                out.append((f"{self.stumble_lost} GESCHENKE VOM SCHLITTEN GEFALLEN", 0.02, 0.5, 0.45, red, a))
        if self.boost_k > 0.3:
            text = "K L I N G E L I N G !" if now < self.bell_until + 1.0 else "H O   H O   H Ü Ü !"
            out.append((text, 0.05, 0.5, 0.6, (255, 240, 170), self.boost_k * (0.5 + 0.5 * np.sin(t * 18.0))))
        if self.flip_k > 0.5:
            out.append(("DIE WELT STEHT KOPF", 0.022, 0.5, 0.06, ice, 0.7))
        if now - self.wreath_flash_t0 < 1.5:
            out.append(("MITTEN DURCH!  +5", 0.035, 0.5, 0.5, (255, 255, 255), 1.0 - (now - self.wreath_flash_t0) / 1.5))
        if self.dark_k > 0.3:
            out.append(("DER KRAMPUS HAT DIE LICHTER AUSGEKNIPST", 0.022, 0.5, 0.12, red, 0.85 * self.dark_k))
        rl = now - self.relight_t0
        if rl < 2.2:
            out.append(("LICHT AN!  DIE KETTE HÄLT. NOCH.", 0.026, 0.5, 0.12, gold, min(1.0, (2.2 - rl) * 1.5)))
        sc = now - self.storm_cleared_t0
        if sc < 2.0:
            out.append(("ES REISST AUF", 0.03, 0.5, 0.66, (255, 255, 255), min(1.0, (2.0 - sc) * 1.5)))
        return out
