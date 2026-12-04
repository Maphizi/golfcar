"""Feuerzangenbowle (Taste 3 im Thema WEIHNACHTEN, Gegenstück zum Schwarzen Loch).

Mitten auf dem Weihnachtsmarkt steht ein riesiger Kupferkessel (assets/xmas/bowle_scene.png, Kessel leer). Was darin
kocht, rechnet der Shader: dunkelroter, glänzender Glühwein, der sich dreht (innen schneller als außen), mit hellen
Schaumschlieren, einem Strudeltrichter in der Mitte, Bläschen, dem Spiegelglanz der Budenlichter und schwimmenden
Orangenscheiben, Sternanis und Zimtstangen (`Floater`, treiben mit dem Strudel nach innen und tauchen am Rand neu auf).
Über dem Kessel steigt Dampf auf (weht mit jedem Beat zur anderen Seite), unter ihm glüht die Glut mit dem Bass, der
Kupferrand bekommt warmen Schein. Quer über dem Rand liegt die Feuerzange mit dem Zuckerhut.

Knüppel links/rechts wirft etwas hinein (assets/xmas/bowle_objects.png, 6x4 à 192: Lebkuchenmann, Zimtstern ... Golfcart,
Gartenzwerg, Weihnachtsgans): es fliegt im Bogen an, platscht in den Kessel (Schwappwelle) und wird über 40-60 s als Band
in den Strudel gerührt, bis es sich aufgelöst hat. OBEN = Gewürzregen (Nelken, Sternanis, Zimt rieseln von oben, dazu
Plätzchen und Kugeln aus xmas_bits.png 8x2 à 128, die im Kessel in den Strudel kreisen), UNTEN = der Kessel kocht über
(8 s: es brodelt und staut sich, dann Druckring, Glühweinfontäne, Spritzer, es läuft über den Rand, und alles, was noch
gerührt wird, kommt wieder hoch), ENTER = der Zuckerhut brennt (7 s: blaue Flamme auf dem Zuckerhut, Stichflamme nach
oben, brennende Tropfen fallen in den Kessel, blaue Flämmchen auf dem Glühwein), SPACE/BACKSPACE = Nahaufnahme.

Der Modus lebt von selbst:
- Jeder Beat = Ring durch die Flüssigkeit (uRing0..5, läuft von der Mitte zum Rand und als Lichtwelle über den Markt),
  Lauflicht der Budenlampen über die hellen Stellen des Bildes (uStep/uStepPhase/uPattern), Bass-Schlag über der
  Schwelle = Schwappwelle (uShock0..2 = Alter, Richtung).
- Automatik: Sachen fliegen von selbst hinein (AUTO_THROW, Energie > 0.3), Gewürzregen alle 60-120 s bei Energie > 0.5,
  bei jedem Drop brennt der Zuckerhut. Der Kessel füllt sich (FILL_PER_OBJECT je Objekt); ist er voll (FILL_MAX), kocht
  er von selbst über, sonst selten (AUTO_EJECT).
- Farbe: uHue ändert alle 8 Beats den Ton der Sorte ein wenig, Drop = Sprung + Stichflamme + Markt kurz in blauem Licht
  (uHallT) + Drehsinn wechselt.
- Sorten: uVariant 0 GLÜHWEIN (dunkelrot), 1 KINDERPUNSCH (bernstein, mehr Früchte), 2 EIERPUNSCH (cremegelb, sahnige
  Wirbel, Zimtstaub), Wechsel alle 30-60 s mit Überblendung.
- Die Crew (visualizers/engine/crew.py, Köpfe crew_heads.png): etwa jeder vierte Wurf von selbst und jeder dritte von
  Hand ist einer von Marcs Kumpels (fliegt erschrocken in den Kessel, wird wie alles andere verrührt, kommt beim
  Überkochen lachend wieder hoch); selten DIE GANZE CREW als Karussell um den Kessel (`crew_ride`, CREW_RIDE_SECONDS).
  Ohne Crew-Bögen läuft alles wie zuvor.

Test: python -m visualizers.engine bowle --test-signal --demo
      KITT_BOWLE_EVENT=crew|crewthrow|throw|eject|full|flame|spice|drop|sorte (auch als Liste, erstes nach
      KITT_BOWLE_AT 3 s, dann alle 9 s), KITT_BOWLE_SORTE=0..2 hält die Sorte fest, KITT_BOWLE_FILL=0..1 Füllstand
      beim Start, KITT_BOWLE_SCENE=<pfad> anderes Szenenbild (Einmessen).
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

log = logging.getLogger("bowle")
ASSETS = Path(__file__).resolve().parents[2] / "assets" / "xmas"
SLOTS = 3
THROW_SECONDS = (40.0, 60.0)
FLY_SECONDS = 1.5                     # Flug bis zum Platscher (Shader: FLY)
EJECT_SECONDS = 8.0
EJECT_BURST_AT = 1.2
SPICE_SECONDS = 26.0                  # Gewürzregen: Gewürze rieseln 5 s, die Plätzchen kreisen bis zum Ende ein
FLAME_SECONDS = 7.0                   # der Zuckerhut brennt
JET_SECONDS = 2.2                     # Stichflamme (Shader: JET)
BLUE_DECAY = 5.0                      # blaue Flämmchen auf dem Glühwein klingen ab (s)
SUGAR_MIN = 0.55                      # so weit schmilzt der Zuckerhut beim Brennen
SUGAR_REGROW = 14.0                   # ... und so lange dauert es, bis ein neuer aufliegt
AUTO_THROW = (8.0, 20.0)              # Sachen fliegen von selbst hinein (Energie > 0.3; hohe Energie = dichter)
AUTO_SPICE = (60.0, 120.0)            # Gewürzregen von selbst (Energie > 0.5)
AUTO_EJECT = (150.0, 280.0)           # Überkochen von selbst, selten (sonst wenn der Kessel voll ist)
PATTERN_EVERY = (20.0, 40.0)          # Lauflicht-Muster wechselt
N_PATTERNS = 6
VARIANT_EVERY = (30.0, 60.0)
N_VARIANTS = 3
VARIANT_BLEND = 5.0
VARIANT_NAMES = ("GLÜHWEIN", "KINDERPUNSCH", "EIERPUNSCH")
VARIANT_LINES = ("NACH HAUSREZEPT, DIE MENGE IST GEHEIM", "OHNE UMDREHUNGEN, DREHT SICH TROTZDEM", "MIT SAHNE, OHNE REUE")
VARIANT_WEIGHTS = (3, 2, 1)           # der Glühwein ist der Normalfall
VARIANT_PALETTE = ((0, 1), (2, 2), (4, 2))    # LED-Palette je Sorte (wechselt alle 8 Beats zwischen den beiden)
SHOCKS = 3
SHOCK_SECONDS = 2.0
SHOCK_BASS = 0.72                     # Bass-Schwelle für die Schwappwelle
SHOCK_RISE = 0.22                     # ... und Mindestanstieg gegenüber dem geglätteten Bass
HUE_STEP = 0.4                        # Farbschritt alle 8 Beats (Bogenmaß; der Shader macht daraus einen Ton der Sorte)
HALL_SECONDS = 7.0                    # blaues Licht auf dem Markt nach dem Drop klingt ab
FILL_START = 0.85                     # Füllstand: Radius der Oberfläche im Verhältnis zum Kesselrand (1 = randvoll)
FILL_MIN = 0.78
FILL_MAX = 1.0                        # voll: der Kessel kocht von selbst über
FILL_PER_OBJECT = 0.035
FILL_PER_SPICE = 0.03
SPIN_WRAP = 4.0 * math.pi * 80.0      # uSpinT läuft hier um (Vielfaches der Fließperiode im Shader, FLOW_P = 4 Pi)
SPIN_RIGID = 0.5                      # Drehung der Oberfläche je Einheit uSpinT am Rand (Shader gleich) ...
SPIN_SHEAR = 0.19                     # ... und Zuschlag nach innen: Winkeltempo = RIGID + SHEAR * (1/(r+0.3) - 0.769)
N_FLOAT = 12                          # schwimmende Zutaten im Shader (uFloat[i], uFloatP[i])
K_ORANGE, K_ANISE, K_CINNAMON, K_APPLE, K_BERRIES, K_CREAM = range(6)
FLOAT_SIZE = {K_ORANGE: 0.135, K_ANISE: 0.1, K_CINNAMON: 0.15, K_APPLE: 0.12, K_BERRIES: 0.085, K_CREAM: 0.13}
# je Sorte: wie viele Zutaten schwimmen und welche (Gewichte)
FLOAT_SETS = (
    (8, ((K_ORANGE, 4), (K_ANISE, 3), (K_CINNAMON, 3))),
    (12, ((K_ORANGE, 4), (K_APPLE, 4), (K_BERRIES, 3), (K_ANISE, 1), (K_CINNAMON, 1))),
    (7, ((K_CREAM, 3), (K_CINNAMON, 3), (K_ANISE, 2))),
)
NAMES = ["LEBKUCHENMANN", "ZIMTSTERN", "ORANGE", "CHRISTBAUMKUGEL", "NUSSKNACKER", "SCHNEEKUGEL", "GESCHENK",
         "TANNENZAPFEN", "ZUCKERSTANGE", "STOLLEN", "BRATWURST", "GEBRANNTE MANDELN", "SCHNEEMANN", "TANNENBAUM",
         "SCHLITTEN", "NIKOLAUSSTIEFEL", "PLÜSCHRENTIER", "GLOCKE", "GOLFBALL", "GOLFCART", "GARTENZWERG", "ZUCKERHUT",
         "GLÜHWEINSTIEFEL", "WEIHNACHTSGANS"]
STIRRED = ("VERRÜHRT", "EINGEKOCHT", "AUFGELÖST", "DURCHGEZOGEN", "VERKOCHT")
DONE = ("ist jetzt {s}", "hat sich restlos aufgelöst", "schmeckt man kaum raus", "ist gut durchgezogen",
        "gibt dem {s} die besondere Note")
CREW_CELL = 100                       # uThrowN.y >= 100: Zelle aus crew_heads.png (Spalte + 4 * Reihe)
CREW_AUTO_CHANCE = 0.25               # etwa jeder vierte Wurf von selbst ist ein Crew-Mitglied
CREW_HAND_EVERY = 3                   # jeder dritte Wurf von Hand
CREW_RIDE_SECONDS = 10.0              # Karussell DIE GANZE CREW: 1,3 s Anflug, eine Runde, 1,6 s Abflug nach außen
AUTO_CREW_RIDE = (150.0, 300.0)       # ... von selbst (Energie > 0.4)
CREW_RIDE_MAX = 8                     # so viele Köpfe kennt der Shader (uCrewRowsA/B)
GOLD, WARM, RED, ICE = (255, 205, 110), (255, 244, 228), (255, 120, 105), (150, 205, 255)


def spin_rate(rho: float) -> float:
    """Winkeltempo der Oberfläche je Einheit uSpinT beim Radius rho (0 Mitte .. 1 Rand), wie im Shader."""
    return SPIN_RIGID + SPIN_SHEAR * (1.0 / (rho + 0.3) - 0.769)


class Throw:
    def __init__(self, rng: random.Random, cell: int, side: float, now: float, member=None, swirl: float = 1.0):
        self.cell = cell
        self.member = member                 # crew.Member oder None (Objekt aus bowle_objects.png)
        self.side = side
        self.t0 = now
        self.dur = rng.uniform(*THROW_SECONDS)
        self.swirl = swirl                   # wird in Rührrichtung in den Strudel gezogen
        self.seed = rng.uniform(1.0, 200.0)
        self.y0 = rng.uniform(0.05, 0.4)
        self.name = member.name if member is not None else NAMES[cell % len(NAMES)]
        self.verb = rng.choice(STIRRED)
        self.landed = False
        self.reverse_t0: float | None = None
        self.reverse_p = 0.0

    def cell_value(self) -> float:
        """Zelle für den Shader: Crew-Kopf erschrocken (Flug, Band) bzw. lachend (kommt wieder hoch)."""
        if self.member is None:
            return float(self.cell)
        return float(CREW_CELL + self.member.head(crewlib.H_LAUGH if self.reverse_t0 is not None else crewlib.H_SHOCK))

    def progress(self, now: float) -> float:
        if self.reverse_t0 is not None:
            return self.reverse_p - (now - self.reverse_t0) / self.dur * 5.0
        return (now - self.t0) / self.dur

    def reverse(self, now: float) -> None:
        if self.reverse_t0 is None:
            self.reverse_p = self.progress(now)
            self.reverse_t0 = now

    def done(self, now: float) -> bool:
        p = self.progress(now)
        return p >= 1.0 or p < -0.05


class Floater:
    """Eine schwimmende Zutat: treibt mit dem Strudel (innen schneller), wandert langsam zur Mitte, taucht dort ab und
    am Rand als neue Zutat der laufenden Sorte wieder auf."""

    def __init__(self, rng: random.Random, index: int):
        self.rng = rng
        self.index = index
        self.kind = K_ORANGE
        self.rho = 0.5
        self.phi = 0.0
        self.rot = 0.0
        self.rot_v = 0.0
        self.alpha = 0.0
        self.active = False
        self.seed = rng.uniform(1.0, 90.0)
        self.wait = 0.0

    def spawn(self, variant: int, rho: float | None = None) -> None:
        kinds = FLOAT_SETS[variant][1]
        self.kind = self.rng.choice([k for k, w in kinds for _ in range(w)])
        self.rho = self.rng.uniform(0.74, 0.86) if rho is None else rho
        self.phi = self.rng.uniform(0.0, 2.0 * math.pi)
        self.rot = self.rng.uniform(0.0, 2.0 * math.pi)
        self.rot_v = self.rng.uniform(-0.5, 0.5)
        self.seed = self.rng.uniform(1.0, 90.0)
        self.alpha = 0.0
        self.active = True

    def tick(self, dt: float, dspin: float, pull: float, variant: int, count: int) -> None:
        if not self.active:
            self.alpha = max(0.0, self.alpha - dt / 0.8)
            self.wait -= dt
            if self.wait <= 0.0 and self.alpha <= 0.0 and self.index < count:
                self.spawn(variant)
            return
        if self.index >= count:                         # die Sorte hat weniger Zutaten: diese taucht ab
            self.active = False
            self.wait = 1.0
            return
        self.alpha = min(1.0, self.alpha + dt / 1.5)
        self.phi += dspin * spin_rate(self.rho)
        self.rot += dt * self.rot_v + dspin * 0.25
        self.rho -= dt * pull * (0.5 + 0.8 * (1.0 - self.rho))
        if self.rho < 0.2:                              # im Trichter: weg und nach einer Pause neu
            self.active = False
            self.wait = self.rng.uniform(1.0, 6.0)

    def sink(self, wait: float) -> None:
        if self.active:
            self.active = False
            self.wait = wait


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        scene_path = os.environ.get("KITT_BOWLE_SCENE", "").strip()
        self.scene = images.load_rgba(Path(scene_path) if scene_path else ASSETS / "bowle_scene.png")
        self.objects = images.load_rgba(ASSETS / "bowle_objects.png")
        self.bits = images.load_rgba(ASSETS / "xmas_bits.png")
        self.crew = crewlib.load("xmas")
        self.center = tuple(float(v) for v in scene_cfg.get("center", [0.5, 0.5]))
        self.radius = float(scene_cfg.get("radius", 0.29))           # Innenrand des Kessels, waagerecht, in Bildhöhen
        self.squash = float(scene_cfg.get("squash", 0.92))           # Höhe/Breite der Kessel-Ellipse im Bild
        self.rim = float(scene_cfg.get("rim", 0.115))                # Breite des Kupferrands in Kesselradien
        self.depth = float(scene_cfg.get("depth", 0.3))              # wie weit ein leerer Kessel die Oberfläche nach unten rückt
        gl = scene_cfg.get("glut", None)                             # Glut unter dem Kessel: x, y, Radius x, Radius y
        if gl is None:
            gl = [self.center[0], self.center[1] - self.radius * self.squash * 1.24, self.radius * 1.05, 0.07]
        self.glut = tuple(float(v) for v in gl)
        self.tong = tuple(float(v) for v in scene_cfg.get("tong", [0.4, 0.4]))   # Feuerzange: Höhe im Kessel, halbe Zuckerhutlänge
        self.auto_throw = tuple(float(v) for v in scene_cfg.get("auto_throw", AUTO_THROW))
        self.auto_spice = tuple(float(v) for v in scene_cfg.get("auto_spice", AUTO_SPICE))
        self.auto_eject = tuple(float(v) for v in scene_cfg.get("auto_eject", AUTO_EJECT))
        self.auto_crew = tuple(float(v) for v in scene_cfg.get("auto_crew", AUTO_CREW_RIDE))
        self.variant_every = tuple(float(v) for v in scene_cfg.get("variant_every", VARIANT_EVERY))
        self.seed = self.rng.uniform(1.0, 100.0)
        now = time.monotonic()
        self.last = now
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.bass_prev = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.beat_pulse = 0.0
        self.beat_step = 0
        self.last_beat = 0.0
        self.step = 0
        self.step_dir = 1
        self.step_t0 = now
        self.pattern = 0
        self.pattern_next = now + self.rng.uniform(*PATTERN_EVERY)
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.flash = 0.0
        self.hall = 0.0
        self.hue = 0.0
        self.hue_target = 0.0
        self.pal_alt = 0                                # LED-Palette: erste oder zweite der Sorte
        self.spin_t = self.rng.uniform(0.0, 50.0)
        self.spin_dir = 1.0
        self.spin_v = 0.0
        self.fill = FILL_START
        try:
            self.fill = FILL_MIN + (FILL_MAX - FILL_MIN) * min(1.0, max(0.0, float(os.environ.get("KITT_BOWLE_FILL", ""))))
        except ValueError:
            pass
        self.fill_target = self.fill
        self.rings: list[float] = []
        self.shocks: list[tuple[float, float]] = []     # Schwappwellen: Zeitpunkt, Richtung
        self.last_shock = -10.0
        self.throws: list[Throw | None] = [None] * SLOTS
        self.last_cells: list[int] = []
        self.last_throw_name = ""
        self.last_throw_col = GOLD
        self.last_throw_t = -10.0
        self.hand_n = 0                                 # Würfe von Hand (jeder dritte ist Crew)
        self.last_crew_row = -1
        self.ride_t0: float | None = None               # Karussell DIE GANZE CREW
        self.ride_rows: list[int] = []
        self.ride_seed = 0.0
        self.cooked = 0                                 # heute verkochte Objekte
        self.last_done = ""
        self.last_done_t = -10.0
        self.spice_t0: float | None = None
        self.eject_t0: float | None = None
        self.eject_burst_done = False
        self.eject_full = False
        self.flame_t0 = -100.0
        self.jet_t0 = -100.0
        self.blue = 0.0                                 # blaue Flämmchen auf dem Glühwein
        self.sugar = 1.0                                # Größe des Zuckerhuts
        self.steam_sway = 0.0                           # Dampf weht zur Seite, mit jedem Beat zur anderen
        self.steam_target = 0.2
        self.steam_dens = 0.3
        self.burst_t0 = -100.0                          # letztes großes Ereignis (für das LED-Programm)
        self.zoom = 0.0
        self.zoom_target = 0.0
        self.variant = 0
        self.variant_prev = 0
        self.variant_t0 = now - VARIANT_BLEND
        self.variant_next = now + self.rng.uniform(*self.variant_every)
        self.variant_shown = -10.0
        try:
            self.variant = self.variant_prev = int(os.environ.get("KITT_BOWLE_SORTE", "")) % N_VARIANTS
            self.variant_next = float("inf")
        except ValueError:
            pass
        self.floaters = [Floater(self.rng, i) for i in range(N_FLOAT)]
        for fl in self.floaters[:FLOAT_SETS[self.variant][0]]:
            fl.spawn(self.variant, rho=self.rng.uniform(0.3, 0.86))
            fl.alpha = 1.0
        self.auto_throw_at = now + self.rng.uniform(*self.auto_throw) * 0.5
        self.auto_spice_at = now + self.rng.uniform(*self.auto_spice)
        self.auto_eject_at = now + self.rng.uniform(*self.auto_eject)
        self.auto_crew_at = now + self.rng.uniform(*self.auto_crew)
        self.test_events = [e for e in os.environ.get("KITT_BOWLE_EVENT", "").strip().lower().split(",") if e]
        try:
            self.test_at = now + float(os.environ.get("KITT_BOWLE_AT", "3"))
        except ValueError:
            self.test_at = now + 3.0
        self.led_back_at: float | None = None
        self.demo_next = now + 3.0
        ok = lambda a: "ok" if a is not None else "fehlt"
        log.info("Feuerzangenbowle: Szene %s, Objekte %s, Gewürze %s, Crew %d, Sorte %s", ok(self.scene), ok(self.objects),
                 ok(self.bits), len(self.crew), VARIANT_NAMES[self.variant])

    # -- Aktionen ----------------------------------------------------------
    def throw(self, side: str, auto: bool = False, crew: bool | None = None) -> None:
        """crew: None = würfeln (von selbst CREW_AUTO_CHANCE, von Hand jeder CREW_HAND_EVERY.), True/False = erzwingen."""
        now = time.monotonic()
        if self.eject_t0 is not None:                   # während der Kessel überkocht, nimmt er nichts an
            return
        slot = next((i for i, th in enumerate(self.throws) if th is None), None)
        if slot is None:
            slot = max(range(SLOTS), key=lambda i: self.throws[i].progress(now))
            if self.throws[slot].progress(now) < 0.6:
                return
            self._swallowed(self.throws[slot], now)     # das älteste Band ist fast verrührt: zählt als verkocht
        member = None
        if self.crew:
            if crew is None:
                if auto:
                    crew = self.rng.random() < CREW_AUTO_CHANCE
                else:
                    self.hand_n += 1
                    crew = self.hand_n % CREW_HAND_EVERY == 0
            if crew:                                    # nie zweimal derselbe hintereinander, keiner, der schon kreist
                busy = [th.member.row for th in self.throws if th is not None and th.member is not None]
                member = self.crew.pick(self.rng, avoid=busy + [self.last_crew_row])
        if member is not None:
            cell = 0
            self.last_crew_row = member.row
        else:
            pool = [c for c in range(24) if c not in self.last_cells[-6:]]
            cell = self.rng.choice(pool)
            self.last_cells.append(cell)
        self.throws[slot] = Throw(self.rng, cell, -1.0 if side == "left" else 1.0, now, member, self.spin_dir)
        self.last_throw_name = self.throws[slot].name
        if member is not None:                          # "KUMPEL 3 WIRD GLÜHWEIN"
            self.last_throw_name += f" WIRD {VARIANT_NAMES[self.variant]}"
        self.last_throw_col = member.color if member is not None else GOLD
        self.last_throw_t = now
        self._led_event("bowle_throw", now + 3.0)
        log.info("Geworfen: %s von %s%s", self.throws[slot].name, "links" if side == "left" else "rechts", " (von selbst)" if auto else "")

    def spice(self, auto: bool = False) -> None:
        now = time.monotonic()
        if self.eject_t0 is not None or (self.spice_t0 is not None and now - self.spice_t0 < 6.0):
            return
        self.spice_t0 = now
        self.burst_t0 = now
        self.fill_target = min(FILL_MAX + 0.02, self.fill_target + FILL_PER_SPICE)
        self.auto_spice_at = now + self.rng.uniform(*self.auto_spice)
        self._led_event("bowle_throw", now + 3.0)
        log.info("Gewürzregen%s", " (von selbst)" if auto else "")

    def eject(self, auto: bool = False, full: bool = False) -> None:
        now = time.monotonic()
        if self.eject_t0 is not None and now - self.eject_t0 < EJECT_SECONDS:
            return
        self.eject_t0 = now
        self.eject_burst_done = False
        self.eject_full = full
        self.auto_eject_at = now + self.rng.uniform(*self.auto_eject)
        self._led_event("bowle_eject", now + EJECT_SECONDS)
        log.info("Der Kessel kocht über%s", " (voll)" if full else (" (von selbst)" if auto else ""))

    def crew_ride(self, auto: bool = False) -> None:
        """DIE GANZE CREW dreht als Karussell eine Runde um den Kessel und fliegt dann nach außen weg."""
        now = time.monotonic()
        self.auto_crew_at = now + self.rng.uniform(*self.auto_crew)
        if not self.crew or self.eject_t0 is not None or self.ride_t0 is not None:
            return
        rows = [m.row for m in self.crew.members]
        self.rng.shuffle(rows)
        self.ride_rows = rows[:CREW_RIDE_MAX]
        self.ride_seed = self.rng.uniform(0.0, 6.28)
        self.ride_t0 = now
        self.burst_t0 = now
        self.rings.append(now)
        self._led_event("bowle_throw", now + 3.0)
        log.info("Die ganze Crew dreht eine Runde um den Kessel (%d Köpfe)%s", len(self.ride_rows), " (von selbst)" if auto else "")

    def flame(self, auto: bool = False) -> None:
        """Der Zuckerhut brennt: blaue Flamme, Stichflamme, brennende Tropfen. Brennt er schon, gibt es eine neue Stichflamme."""
        now = time.monotonic()
        if now - self.jet_t0 < JET_SECONDS:
            return
        self.jet_t0 = now
        self.burst_t0 = now
        self.rings.append(now)
        if now - self.flame_t0 >= FLAME_SECONDS:
            self.flame_t0 = now
        self._led_event("bowle_flame", self.flame_t0 + FLAME_SECONDS)
        log.info("Der Zuckerhut brennt%s", " (Drop)" if auto else "")

    def _swallowed(self, th: Throw, now: float) -> None:
        """Ein Objekt ist ganz verrührt: der Kessel füllt sich, kleine Schwappwelle."""
        self.cooked += 1
        self.fill_target = min(FILL_MAX + 0.02, self.fill_target + FILL_PER_OBJECT)
        self.last_done = f"{th.name} {self.rng.choice(DONE).format(s=VARIANT_NAMES[self.variant])}"
        self.last_done_t = now
        self._shock(now)
        log.info("%s (Füllstand %.0f %%)", self.last_done, 100.0 * self._full())

    def _full(self, fill: float | None = None) -> float:
        return min(1.0, max(0.0, ((self.fill_target if fill is None else fill) - FILL_MIN) / (FILL_MAX - FILL_MIN)))

    def _shock(self, now: float, angle: float | None = None) -> None:
        self.shocks.append((now, self.rng.uniform(0.0, 2.0 * math.pi) if angle is None else angle))

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _next_pattern(self, now: float) -> None:
        self.pattern = (self.pattern + self.rng.randint(1, N_PATTERNS - 1)) % N_PATTERNS
        self.pattern_next = now + self.rng.uniform(*PATTERN_EVERY)

    def _next_variant(self, now: float, variant: int | None = None) -> None:
        if variant is None:
            pool = [v for v in range(N_VARIANTS) if v != self.variant for _ in range(VARIANT_WEIGHTS[v])]
            variant = self.rng.choice(pool)
        self.variant_prev = self.variant
        self.variant = variant % N_VARIANTS
        self.variant_t0 = now
        self.variant_shown = now
        # Glühwein bleibt lange, die anderen beiden sind Einlagen
        if self.variant_next != float("inf"):
            self.variant_next = now + self.rng.uniform(*self.variant_every) * (1.0 if self.variant == 0 else 0.6)
        for k, fl in enumerate(self.floaters):          # die Zutaten der alten Sorte tauchen nach und nach ab
            fl.sink(0.6 + 0.5 * k)
        log.info("Neue Sorte im Kessel: %s", VARIANT_NAMES[self.variant])

    def _drop(self, now: float) -> None:
        self.flash = 1.0
        self.hall = 1.0
        self.spin_dir = -self.spin_dir
        self.step_dir = -self.step_dir
        self.hue_target += self.rng.choice([-2.4, -1.8, 1.8, 2.4, 3.0])
        self.rings += [now, now + 0.25, now + 0.5]
        self._shock(now)
        self._next_pattern(now)
        self.jet_t0 = -100.0                            # beim Drop immer eine frische Stichflamme
        self.flame(auto=True)
        log.info("Drop: Stichflamme, Farbe springt, Markt in blauem Licht, Drehsinn wechselt")

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.throw("left")
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.throw("right")
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.spice()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.eject()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.flame()
        elif ev.key == pygame.K_SPACE:
            self.zoom_target = 1.0
        elif ev.key == pygame.K_BACKSPACE:
            self.zoom_target = 0.0

    # -- Engine ------------------------------------------------------------
    def images(self) -> dict:
        pick = lambda a: a if a is not None else self.blank
        return {"uSceneTex": (pick(self.scene), 1), "uObjTex": (pick(self.objects), 1), "uBitsTex": (pick(self.bits), 1),
                "uCrewTex": (pick(self.crew.heads), 1)}

    def uniform_names(self):
        names = ["uSceneTex", "uObjTex", "uBitsTex", "uSceneSize", "uObjSize", "uBitsSize", "uSeed", "uCenter", "uRadius",
                 "uSquash", "uKettle", "uGlut", "uTong", "uFill", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive",
                 "uBeatPulse", "uBeatStep", "uStep", "uStepPhase", "uPattern", "uFlash", "uHallT", "uHue", "uSpinT",
                 "uSpinV", "uZoom", "uSpiceT", "uEjectT", "uFlameT", "uJetT", "uBlue", "uSugar", "uSteam", "uVariant",
                 "uCrewTex", "uCrewSize", "uCrewRows", "uCrewRide", "uCrewRowsA", "uCrewRowsB"]
        names += [f"uRing{i}" for i in range(6)]
        names += [f"uShock{i}" for i in range(SHOCKS)]
        for i in range(SLOTS):
            names += [f"uThrow{i}", f"uThrowPar{i}"]
        for i in range(N_FLOAT):
            names += [f"uFloat[{i}]", f"uFloatP[{i}]"]
        return tuple(names)

    def led_state(self) -> dict:
        """Zustand für das LED-Programm "xmas": Bänder laufen zur Mitte (wie der Strudel), Palette je Sorte."""
        now = time.monotonic()
        burning = now - self.flame_t0 < FLAME_SECONDS
        return {"flow": self.spin_t * 0.04, "speed": min(1.0, abs(self.spin_v) / 2.5),
                "level": min(1.0, 0.45 + 0.55 * self.energy + 0.2 * self.beat_pulse),
                "sparkle": min(1.0, self.high_s + (0.5 if burning else 0.0)), "burst_t0": self.burst_t0, "inward": True,
                "palette": VARIANT_PALETTE[self.variant][self.pal_alt],
                "vivid": 1.0 if self.eject_t0 is not None else (0.6 if burning else 0.0)}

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
        # Schwappwelle: Bass-Schlag über der Schwelle und deutlich über dem geglätteten Bass
        if bass > SHOCK_BASS and bass - self.bass_s > SHOCK_RISE and bass > self.bass_prev and now - self.last_shock > 0.9:
            self.last_shock = now
            self._shock(now)
        self.bass_prev = bass
        self.bass_s += (bass - self.bass_s) * min(1.0, dt / 0.12)
        self.mid_s += (mid - self.mid_s) * min(1.0, dt / 0.35)
        self.high_s += (high - self.high_s) * min(1.0, dt / 0.1)
        self.live_s += (live - self.live_s) * min(1.0, dt / (0.5 if live else 3.0))
        e_fast = self.energy + (rms - self.energy) * min(1.0, dt / 0.3)
        self.energy += (rms - self.energy) * min(1.0, dt / 2.5)
        dspin = 0.0
        if beat > 0.5 and now - self.last_beat > 0.25:
            self.last_beat = now
            self.beat_pulse = 1.0
            self.beat_step = (self.beat_step + 1) % 8
            if self.beat_step == 0:                                   # alle 8 Beats ein anderer Ton, andere LED-Palette
                self.hue_target += HUE_STEP * self.spin_dir
                self.pal_alt = 1 - self.pal_alt
            self.step = (self.step + self.step_dir) % 4
            self.step_t0 = now
            self.rings.append(now)
            dspin += 0.25 * self.spin_dir
            # der Dampf weht mit jedem Beat zur anderen Seite
            self.steam_target = (-1.0 if self.steam_target > 0.0 else 1.0) * self.rng.uniform(0.25, 0.6)
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.4)
        if now - self.last_beat > 2.5:                                 # ohne Beats: träges Hin und Her
            self.steam_target = 0.22 * math.sin(now * 0.23)
        self.steam_sway += (self.steam_target - self.steam_sway) * min(1.0, dt / 0.7)
        # Mitten = Rührtempo, Bass gibt den Stoß, Stille = langsames Kreisen
        v = self.spin_dir * (0.25 + 1.5 * self.mid_s + 0.7 * self.bass_s + 0.4 * self.energy)
        self.spin_v += (v - self.spin_v) * min(1.0, dt / 0.6)
        dspin += dt * v
        self.spin_t = (self.spin_t + dspin) % SPIN_WRAP
        if now >= self.pattern_next:
            self._next_pattern(now)
        if now >= self.variant_next:
            self._next_variant(now)
        if live and self.energy > 0.03 and e_fast < 0.5 * self.energy:
            self.quiet_since = self.quiet_since or now
            if now - self.quiet_since > 0.4:
                self.drop_armed = True
        else:
            self.quiet_since = None
        if self.drop_armed and beat > 0.5 and e_fast > 1.05 * self.energy and now - self.last_drop > 10.0:
            self.drop_armed = False
            self.last_drop = now
            self._drop(now)
        self.flash = max(0.0, self.flash - dt / 2.0)
        self.hall = max(0.0, self.hall - dt / HALL_SECONDS)
        self.hue += (self.hue_target - self.hue) * min(1.0, dt / 1.2)
        if abs(self.hue) > 50.0:                                       # Wertebereich klein halten (Shader: Winkel)
            self.hue -= np.sign(self.hue) * 2.0 * np.pi
            self.hue_target -= np.sign(self.hue_target) * 2.0 * np.pi
        self.rings = [r for r in self.rings if now - r < 3.0][-6:]
        self.shocks = [s for s in self.shocks if now - s[0] < SHOCK_SECONDS][-SHOCKS:]
        self.zoom += (self.zoom_target - self.zoom) * min(1.0, dt / 1.8)
        # Füllstand: wächst weich nach, mit der Musik ganz langsam von selbst
        if live:
            self.fill_target = min(FILL_MAX + 0.02, self.fill_target + dt * 0.0005 * self.energy)
        self.fill += (self.fill_target - self.fill) * min(1.0, dt / (0.8 if self.fill_target < self.fill else 3.0))
        # Zuckerhut: brennt und schmilzt, danach kommt ein neuer; blaue Flämmchen auf dem Glühwein klingen nach
        flame_t = now - self.flame_t0
        burning = flame_t < FLAME_SECONDS
        flame_k = min(1.0, flame_t / 0.4) * min(1.0, max(0.0, FLAME_SECONDS - flame_t) / 1.2) if burning else 0.0
        if burning:
            self.sugar = max(SUGAR_MIN, self.sugar - dt * (1.0 - SUGAR_MIN) / FLAME_SECONDS)
            self.blue = min(1.0, self.blue + dt / 1.5)
        else:
            self.sugar = min(1.0, self.sugar + dt * (1.0 - SUGAR_MIN) / SUGAR_REGROW)
            self.blue = max(0.0, self.blue - dt / BLUE_DECAY)
        # Automatik: Würfe, Gewürzregen, Überkochen (voll oder selten)
        if now >= self.auto_throw_at:
            if live and self.energy > 0.3:
                self.throw(self.rng.choice(("left", "right")), auto=True)
                self.auto_throw_at = now + self.rng.uniform(*self.auto_throw) * (1.0 - 0.5 * min(1.0, max(0.0, (self.energy - 0.3) / 0.5)))
            else:
                self.auto_throw_at = now + 2.0
        if now >= self.auto_spice_at:
            if live and self.energy > 0.5:
                self.spice(auto=True)
            else:
                self.auto_spice_at = now + 5.0
        if self.eject_t0 is None and self.fill >= FILL_MAX - 0.005:
            self.eject(auto=True, full=True)
        elif now >= self.auto_eject_at:
            if live and self.energy > 0.2:
                self.eject(auto=True)
            else:
                self.auto_eject_at = now + 10.0
        if self.crew and now >= self.auto_crew_at:
            if live and self.energy > 0.4 and self.eject_t0 is None:
                self.crew_ride(auto=True)
            else:
                self.auto_crew_at = now + 8.0
        if self.test_events and now >= self.test_at:
            ev = self.test_events.pop(0)
            self.test_at = now + 9.0
            side = self.rng.choice(("left", "right"))
            {"crew": self.crew_ride, "crewthrow": lambda: self.throw(side, crew=True),
             "throw": lambda: self.throw(side, crew=False), "eject": self.eject,
             "full": lambda: setattr(self, "fill_target", FILL_MAX + 0.02), "flame": self.flame, "spice": self.spice,
             "drop": lambda: self._drop(now), "sorte": lambda: self._next_variant(now)}.get(ev, lambda: None)()
        if self.ride_t0 is not None and (now - self.ride_t0 >= CREW_RIDE_SECONDS or self.eject_burst_done and self.eject_t0 is not None):
            self.ride_t0 = None
        eject_t = -1.0
        if self.eject_t0 is not None:
            eject_t = now - self.eject_t0
            if eject_t >= EJECT_SECONDS:
                self.eject_t0 = None
                eject_t = -1.0
            elif eject_t >= EJECT_BURST_AT and not self.eject_burst_done:
                self.eject_burst_done = True
                self.burst_t0 = now
                for th in self.throws:
                    if th is not None:
                        th.reverse(now)
                for k, fl in enumerate(self.floaters):                 # die Zutaten fliegen mit hinaus, neue kommen danach
                    fl.sink(3.0 + 0.4 * k)
                self.spice_t0 = None
                self.fill_target = FILL_MIN                            # der Kessel ist wieder fast leer
                self.rings += [now, now + 0.2, now + 0.4, now + 0.6]
                self._shock(now)
        if self.spice_t0 is not None and now - self.spice_t0 > SPICE_SECONDS:
            self.spice_t0 = None
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async("bowle")
        if self.demo and now >= self.demo_next:
            pick = self.rng.choice(("left", "right", "left", "right", "spice", "eject", "flame", "drop", "sorte")
                                   + (("crew",) if self.crew else ()))
            {"left": lambda: self.throw("left"), "right": lambda: self.throw("right"), "spice": self.spice,
             "eject": self.eject, "flame": self.flame, "drop": lambda: self._drop(now),
             "sorte": lambda: self._next_variant(now), "crew": self.crew_ride}[pick]()
            self.demo_next = now + 7.0
        surge = 0.0
        if eject_t >= 0.0:
            surge = eject_t / EJECT_BURST_AT if eject_t < EJECT_BURST_AT else math.exp(-(eject_t - EJECT_BURST_AT) * 0.7)
        dens = 0.3 + 0.45 * self.energy + 0.15 * self.bass_s + 0.5 * surge + 0.25 * flame_k
        self.steam_dens += (dens - self.steam_dens) * min(1.0, dt / 0.8)
        # schwimmende Zutaten
        count = FLOAT_SETS[self.variant][0]
        pull = 0.012 + 0.02 * self.energy
        for fl in self.floaters:
            fl.tick(dt, dspin, pull, self.variant, count)
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        out = {
            "uSceneSize": size(self.scene), "uObjSize": size(self.objects), "uBitsSize": size(self.bits), "uSeed": self.seed,
            "uCenter": self.center, "uRadius": self.radius, "uSquash": self.squash, "uKettle": (self.rim, self.depth),
            "uGlut": self.glut, "uTong": self.tong, "uFill": self.fill,
            "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy,
            "uLive": self.live_s, "uBeatPulse": self.beat_pulse, "uBeatStep": float(self.beat_step),
            "uStep": float(self.step), "uStepPhase": min(1.0, (now - self.step_t0) / 0.6), "uPattern": float(self.pattern),
            "uFlash": self.flash, "uHallT": self.hall, "uHue": float(self.hue),
            "uSpinT": self.spin_t, "uSpinV": self.spin_v, "uZoom": self.zoom,
            "uSpiceT": (now - self.spice_t0) if self.spice_t0 is not None else -1.0, "uEjectT": eject_t,
            "uFlameT": (flame_t if burning else -1.0, flame_k),
            "uJetT": (now - self.jet_t0) if now - self.jet_t0 < JET_SECONDS else -1.0,
            "uBlue": self.blue, "uSugar": self.sugar, "uSteam": (self.steam_sway, min(1.0, self.steam_dens)),
            "uVariant": (float(self.variant), float(self.variant_prev), min(1.0, (now - self.variant_t0) / VARIANT_BLEND)),
            "uCrewSize": size(self.crew.heads), "uCrewRows": float(self.crew.rows),
        }
        rr = [float(r) for r in self.ride_rows] + [-1.0] * CREW_RIDE_MAX
        riding = self.ride_t0 is not None
        out["uCrewRide"] = ((now - self.ride_t0) if riding else -1.0, float(len(self.ride_rows)) if riding else 0.0,
                            CREW_RIDE_SECONDS, self.ride_seed)
        out["uCrewRowsA"], out["uCrewRowsB"] = tuple(rr[0:4]), tuple(rr[4:8])
        for i in range(6):
            out[f"uRing{i}"] = max(0.0, now - self.rings[i]) if i < len(self.rings) else 99.0
        for i in range(SHOCKS):
            out[f"uShock{i}"] = (max(0.0, now - self.shocks[i][0]), self.shocks[i][1]) if i < len(self.shocks) else (99.0, 0.0)
        for i, fl in enumerate(self.floaters):
            bob = 1.0 + 0.05 * math.sin(now * 1.7 + fl.seed) + 0.06 * self.bass_s
            out[f"uFloat[{i}]"] = (fl.rho * math.cos(fl.phi), fl.rho * math.sin(fl.phi), float(fl.kind), FLOAT_SIZE[fl.kind] * bob)
            out[f"uFloatP[{i}]"] = (fl.alpha, fl.rot % (2.0 * math.pi), fl.seed, 0.0)
        for i, th in enumerate(self.throws):
            if th is not None and not th.landed and now - th.t0 >= FLY_SECONDS:
                th.landed = True                                       # Platscher: es schwappt von der Wurfseite weg
                self._shock(now, 0.0 if th.side < 0.0 else math.pi)
            if th is not None and th.done(now):
                if th.reverse_t0 is None:                              # verrührt: der Kessel füllt sich
                    self._swallowed(th, now)
                else:
                    log.info("%s ist wieder hochgekommen", th.name)
                self.throws[i] = th = None
            if th is None:
                out[f"uThrow{i}"] = (0.0, 0.0, 0.0, 0.0)
                out[f"uThrowPar{i}"] = (0.0, 0.0, 0.0, 0.0)
            else:
                out[f"uThrow{i}"] = (max(0.0, min(1.0, th.progress(now))), th.cell_value(), th.side, th.seed)
                out[f"uThrowPar{i}"] = (th.swirl, 1.0 if th.reverse_t0 else 0.0, th.y0, now - th.t0)
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        out = []
        out.append(("F E U E R Z A N G E N B O W L E", 0.02, 0.5, 0.955, GOLD, 0.45 + 0.15 * self.beat_pulse))
        out.append((f"KESSEL {int(self._full(self.fill) * 100):02d} % VOLL   ·   HEUTE VERKOCHT: {self.cooked}", 0.015, 0.5, 0.925, WARM, 0.5))
        y = 0.05
        for th in self.throws:
            if th is None:
                continue
            p = th.progress(now)
            a = 0.8 * min(1.0, max(0.0, p) * 8.0) * min(1.0, max(0.0, 1.0 - p) * 6.0)
            if th.reverse_t0 is not None:
                label = f"{th.name}  –  KOMMT WIEDER HOCH"
            elif p > 0.14:
                label = f"{th.name}  –  {int(p * 100):02d} % {th.verb}"
            else:
                label = f"{th.name}  –  FLIEGT IN DEN KESSEL" if not th.landed else f"{th.name}  –  SCHWIMMT NOCH"
            out.append((label, 0.018, 0.5, y, th.member.color if th.member is not None else WARM, a))
            y += 0.035
            if th.member is not None and th.member.line:          # Eigenheit aus crew.toml als kleine zweite Zeile
                out.append((f"{th.name} {th.member.line}", 0.013, 0.5, y - 0.006, WARM, 0.75 * a))
                y += 0.024
        tt = now - self.last_throw_t
        if tt < 2.0:
            out.append((self.last_throw_name, 0.035, 0.5, 0.86, self.last_throw_col, min(1.0, tt * 5.0) * min(1.0, (2.0 - tt) * 2.0)))
        dt_ = now - self.last_done_t
        if dt_ < 3.0:
            out.append((self.last_done.upper(), 0.02, 0.5, 0.14, WARM, 0.85 * min(1.0, dt_ * 4.0) * min(1.0, (3.0 - dt_) * 1.5)))
        vt = now - self.variant_shown
        flame_t = now - self.flame_t0
        if self.eject_t0 is not None:
            et = now - self.eject_t0
            a = min(1.0, et / 0.6) * min(1.0, (EJECT_SECONDS - et) / 1.5)
            if et < EJECT_BURST_AT:
                out.append(("DER KESSEL IST VOLL" if self.eject_full else "E S  B R O D E L T", 0.045, 0.5, 0.82, WARM, 0.95 * a))
            else:
                out.append(("D E R  K E S S E L  K O C H T  Ü B E R", 0.05, 0.5, 0.82, WARM, 0.95 * a))
        elif self.ride_t0 is not None:
            rt = now - self.ride_t0
            a = min(1.0, rt / 0.5) * min(1.0, max(0.0, CREW_RIDE_SECONDS - rt) / 1.2)
            out.append(("DIE GANZE CREW", 0.045, 0.5, 0.85, WARM, 0.95 * a))
            out.append(("EINE RUNDE UM DEN KESSEL, KEINER FÄLLT REIN", 0.018, 0.5, 0.805, GOLD, 0.85 * a))
            names = "  ·  ".join(m.name for r in self.ride_rows for m in self.crew.members if m.row == r)
            out.append((names, 0.016, 0.5, 0.775, GOLD, 0.85 * a))
        elif flame_t < 2.2:
            out.append(("D E R  Z U C K E R H U T  B R E N N T", 0.035, 0.5, 0.2, ICE, min(1.0, flame_t * 5.0) * min(1.0, (2.2 - flame_t) * 1.5)))
        elif self.spice_t0 is not None and now - self.spice_t0 < 2.0:
            st = now - self.spice_t0
            out.append(("G E W Ü R Z R E G E N", 0.04, 0.5, 0.2, GOLD, min(1.0, st * 5.0) * min(1.0, (2.0 - st) * 2.0)))
        elif vt < 4.0:
            a = min(1.0, vt * 3.0) * min(1.0, (4.0 - vt) * 1.2)
            out.append((f"NEUE SORTE:  {VARIANT_NAMES[self.variant]}", 0.035, 0.5, 0.2, GOLD, 0.95 * a))
            out.append((VARIANT_LINES[self.variant], 0.015, 0.5, 0.165, WARM, 0.8 * a))
        elif self.shocks and now - self.shocks[-1][0] < 0.6 and now - self.last_shock < 0.6:
            st = now - self.shocks[-1][0]
            out.append(("SCHWAPP", 0.028, 0.5, 0.2, RED, 0.7 * (1.0 - st / 0.6)))
        return out
