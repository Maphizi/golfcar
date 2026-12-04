"""Zuckerwattestrudel (Taste 3 im Thema REGENBOGENLAND, Gegenstück zum Schwarzen Loch).

Eine riesige Zuckerwattemaschine in einer Bonbonfabrik (assets/rainbow/vortex_scene.png, Schüssel leer). Die Watte in der
Schüssel rechnet der Shader: drei Lagen feiner Fäden auf Spiralen, Bausche, flauschiger Rand; sie dreht mit den Mitten,
plustert sich mit dem Bass auf und wächst mit jedem verschluckten Objekt (Füllstand `fill`). Knüppel links/rechts wirft
ein Objekt (assets/rainbow/vortex_objects.png, 6x4 à 192: Gummibär, Donut, Lolli ... Golfcart, Gartenzwerg) von dieser
Seite hinein: es fliegt ein, kreist und wird dabei über 40-60 s zu Zuckerfäden gezogen und als farbiges Band auf die Watte
gewickelt. OBEN = Konfettikanone (Papierschnipsel aus zwei Kanonen, Süßigkeiten aus candy_bits.png 8x2 à 128 kreisen als
Perlenkette in den Strudel), UNTEN = Umkehrung: die Maschine spuckt alles als Bonbonregen wieder aus (8 s, laufende
Objekte wickeln sich rückwärts ab), ENTER = Regenbogenstrahl aus der Mitte (3 s), SPACE/BACKSPACE = Nahaufnahme.

Der Modus lebt von selbst:
- Jeder Beat = Zuckerring (uRing0..5, rot-weiß gedreht) von der Schüssel durch die Halle, Bass-Schlag über der Schwelle =
  Puffwelle (uShock0..2), Lampen-Lauflicht über die hellen Stellen des Bildes (uStep/uStepPhase/uPattern).
- Automatik: Objekte fliegen von selbst hinein (AUTO_THROW, Energie > 0.3), Konfettikanone alle 60-120 s bei Energie
  > 0.5, Regenbogenstrahl bei jedem Drop. Die Schüssel füllt sich (FILL_PER_OBJECT je Objekt); ist sie voll (FILL_MAX),
  kommt die Umkehrung von selbst, sonst selten (AUTO_EJECT).
- Farbe: uHue rückt alle 8 Beats einen Schritt, Drop = Sprung + Halle umgefärbt (uHallT), Drehsinn wechselt.
- Variation: uVariant 0 Watte, 1 Regenbogenspirale, 2 Bonbonwirbel (harte Pfefferminz-Streifen), Wechsel alle 30-60 s.
- Die Crew (visualizers/engine/crew.py, Köpfe crew_heads.png): etwa jeder vierte Wurf von selbst und jeder dritte von
  Hand ist einer von Marcs Kumpels (fliegt erschrocken an, wird wie alles andere zum Band gezogen, kommt bei der
  Umkehrung lachend wieder heraus); selten DIE GANZE CREW als Karussell um die Schüssel (`crew_ride`, CREW_RIDE_SECONDS).
  Ohne Crew-Bögen läuft alles wie zuvor.
"""
from __future__ import annotations

import logging
import os
import random
import time
from pathlib import Path

import numpy as np
import pygame

from visualizers.engine import crew as crewlib
from visualizers.engine import images

from launcher import wled

log = logging.getLogger("candyvortex")
ASSETS = Path(__file__).resolve().parents[2] / "assets" / "rainbow"
SLOTS = 3
THROW_SECONDS = (40.0, 60.0)
EJECT_SECONDS = 8.0
EJECT_BURST_AT = 1.2
SWARM_SECONDS = 26.0                  # Konfettikanone: Schnipsel 4,5 s, die Süßigkeiten kreisen bis zum Ende ein
BEAM_SECONDS = 3.0
AUTO_THROW = (8.0, 20.0)              # Objekte fliegen von selbst hinein (Energie > 0.3; hohe Energie = dichter)
AUTO_SWARM = (60.0, 120.0)            # Konfettikanone von selbst (Energie > 0.5)
AUTO_EJECT = (150.0, 280.0)           # Umkehrung von selbst, selten (sonst wenn die Schüssel voll ist)
PATTERN_EVERY = (20.0, 40.0)          # Lauflicht-Muster wechselt
N_PATTERNS = 6
VARIANT_EVERY = (30.0, 60.0)
N_VARIANTS = 3
VARIANT_BLEND = 4.0
VARIANT_NAMES = ("ZUCKERWATTE", "REGENBOGENSPIRALE", "BONBONWIRBEL")
VARIANT_WEIGHTS = (3, 2, 1)           # die Watte ist der Normalfall
SHOCKS = 3
SHOCK_SECONDS = 1.6
SHOCK_BASS = 0.72                     # Bass-Schwelle für die Puffwelle
SHOCK_RISE = 0.22                     # ... und Mindestanstieg gegenüber dem geglätteten Bass
HUE_STEP = 0.4                        # Farbschritt alle 8 Beats (Bogenmaß)
HALL_SECONDS = 7.0                    # umgefärbte Halle nach dem Drop klingt ab
FILL_START = 0.9                     # Füllstand der Schüssel (1 = bis zum Rand)
FILL_MIN = 0.62
FILL_MAX = 1.35                       # voll: die Maschine spuckt von selbst aus
FILL_PER_OBJECT = 0.1
FILL_PER_SWARM = 0.12
NAMES = ["GUMMIBÄR", "DONUT", "LOLLI", "CUPCAKE", "ZUCKERSTANGE", "SCHOKOLADE", "EISWAFFEL", "MACARON",
         "GLAS JELLYBEANS", "MARSHMALLOW", "BREZEL", "KEKS", "QUIETSCHEENTE", "TEDDY", "PLÜSCHEINHORN", "BALLONHUND",
         "DISCOKUGEL", "GOLFBALL", "GOLFCART", "GARTENZWERG", "FLAMINGO-REIFEN", "GEBURTSTAGSTORTE", "PIÑATA", "KRONE"]
SPUN = ("ZU WATTE GEDREHT", "ZU FÄDEN GEZOGEN", "AUFGEWICKELT", "VERSPONNEN", "FLAUSCHIG")
DONE = ("ist jetzt Zuckerwatte", "wurde zu Fäden gezogen", "ist flauschig geworden")
CREW_CELL = 100                       # uThrowN.y >= 100: Zelle aus crew_heads.png (Spalte + 4 * Reihe)
CREW_AUTO_CHANCE = 0.25               # etwa jeder vierte Wurf von selbst ist ein Crew-Mitglied
CREW_HAND_EVERY = 3                   # jeder dritte Wurf von Hand
CREW_RIDE_SECONDS = 10.0              # Karussell DIE GANZE CREW: 1,3 s Anflug, eine Runde, 1,6 s Abflug nach außen
AUTO_CREW_RIDE = (150.0, 300.0)       # ... von selbst (Energie > 0.4)
CREW_RIDE_MAX = 8                     # so viele Köpfe kennt der Shader (uCrewRowsA/B)


class Throw:
    def __init__(self, rng: random.Random, cell: int, side: float, now: float, member=None):
        self.cell = cell
        self.member = member                 # crew.Member oder None (Objekt aus vortex_objects.png)
        self.side = side
        self.t0 = now
        self.dur = rng.uniform(*THROW_SECONDS)
        self.swirl = rng.choice((-1.0, 1.0))
        self.seed = rng.uniform(1.0, 200.0)
        self.y0 = rng.uniform(-0.2, 0.3)
        self.name = member.name if member is not None else NAMES[cell % len(NAMES)]
        self.verb = rng.choice(SPUN)
        self.reverse_t0: float | None = None
        self.reverse_p = 0.0

    def cell_value(self) -> float:
        """Zelle für den Shader: Crew-Kopf erschrocken (Anflug, Band) bzw. lachend (kommt wieder heraus)."""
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


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        self.scene = images.load_rgba(ASSETS / "vortex_scene.png")
        self.objects = images.load_rgba(ASSETS / "vortex_objects.png")
        self.bits = images.load_rgba(ASSETS / "candy_bits.png")
        self.crew = crewlib.load()
        self.center = tuple(float(v) for v in scene_cfg.get("center", [0.5, 0.5]))
        self.radius = float(scene_cfg.get("radius", 0.16))
        self.squash = float(scene_cfg.get("squash", 0.85))          # Höhe/Breite der Schüssel-Ellipse im Bild
        self.auto_throw = tuple(float(v) for v in scene_cfg.get("auto_throw", AUTO_THROW))
        self.auto_swarm = tuple(float(v) for v in scene_cfg.get("auto_swarm", AUTO_SWARM))
        self.auto_eject = tuple(float(v) for v in scene_cfg.get("auto_eject", AUTO_EJECT))
        self.auto_crew = tuple(float(v) for v in scene_cfg.get("auto_crew", AUTO_CREW_RIDE))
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
        self.spin_t = 0.0
        self.spin_dir = 1.0
        self.fill = FILL_START
        self.fill_target = FILL_START
        self.rings: list[float] = []
        self.shocks: list[float] = []
        self.last_shock = -10.0
        self.throws: list[Throw | None] = [None] * SLOTS
        self.last_cells: list[int] = []
        self.last_throw_name = ""
        self.last_throw_col = (255, 130, 200)
        self.last_throw_t = -10.0
        self.hand_n = 0                                 # Würfe von Hand (jeder dritte ist Crew)
        self.last_crew_row = -1
        self.ride_t0: float | None = None               # Karussell DIE GANZE CREW
        self.ride_rows: list[int] = []
        self.ride_seed = 0.0
        self.spun = 0                                   # heute zu Watte gedrehte Objekte
        self.last_done = ""
        self.last_done_t = -10.0
        self.swarm_t0: float | None = None
        self.eject_t0: float | None = None
        self.eject_burst_done = False
        self.eject_full = False
        self.beam_t0 = -10.0
        self.burst_t0 = -100.0                          # letztes großes Ereignis (für das LED-Programm)
        self.zoom = 0.0
        self.zoom_target = 0.0
        self.variant = 0
        self.variant_prev = 0
        self.variant_t0 = now - VARIANT_BLEND
        self.variant_next = now + self.rng.uniform(*VARIANT_EVERY)
        self.auto_throw_at = now + self.rng.uniform(*self.auto_throw) * 0.5
        self.auto_swarm_at = now + self.rng.uniform(*self.auto_swarm)
        self.auto_eject_at = now + self.rng.uniform(*self.auto_eject)
        self.auto_crew_at = now + self.rng.uniform(*self.auto_crew)
        # Test: KITT_VORTEX_EVENT=crew | crewthrow | eject, auch als Liste "crewthrow,eject" (erstes nach 3 s, dann alle 9 s)
        self.test_events = [e for e in os.environ.get("KITT_VORTEX_EVENT", "").strip().lower().split(",") if e]
        self.test_at = now + 3.0
        self.led_back_at: float | None = None
        self.demo_next = now + 3.0
        ok = lambda a: "ok" if a is not None else "fehlt"
        log.info("Zuckerwattestrudel: Szene %s, Objekte %s, Süßigkeiten %s, Crew %d", ok(self.scene), ok(self.objects),
                 ok(self.bits), len(self.crew))

    # -- Aktionen ----------------------------------------------------------
    def throw(self, side: str, auto: bool = False, crew: bool | None = None) -> None:
        """crew: None = würfeln (von selbst CREW_AUTO_CHANCE, von Hand jeder CREW_HAND_EVERY.), True/False = erzwingen."""
        now = time.monotonic()
        if self.eject_t0 is not None:                   # während die Maschine ausspuckt, nimmt sie nichts an
            return
        slot = next((i for i, th in enumerate(self.throws) if th is None), None)
        if slot is None:
            slot = max(range(SLOTS), key=lambda i: self.throws[i].progress(now))
            if self.throws[slot].progress(now) < 0.6:
                return
            self._swallowed(self.throws[slot], now)     # das älteste Band ist fast drin: zählt als verschluckt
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
        self.throws[slot] = Throw(self.rng, cell, -1.0 if side == "left" else 1.0, now, member)
        self.last_throw_name = self.throws[slot].name
        self.last_throw_col = member.color if member is not None else (255, 130, 200)
        self.last_throw_t = now
        self._led_event("candyvortex_throw", now + 3.0)
        log.info("Geworfen: %s von %s%s", self.throws[slot].name, "links" if side == "left" else "rechts", " (von selbst)" if auto else "")

    def swarm(self, auto: bool = False) -> None:
        now = time.monotonic()
        if self.eject_t0 is not None or (self.swarm_t0 is not None and now - self.swarm_t0 < 6.0):
            return
        self.swarm_t0 = now
        self.burst_t0 = now
        self.fill_target = min(FILL_MAX + 0.05, self.fill_target + FILL_PER_SWARM)
        self.auto_swarm_at = now + self.rng.uniform(*self.auto_swarm)
        self._led_event("candyvortex_throw", now + 3.0)
        log.info("Konfettikanone%s", " (von selbst)" if auto else "")

    def eject(self, auto: bool = False, full: bool = False) -> None:
        now = time.monotonic()
        if self.eject_t0 is not None and now - self.eject_t0 < EJECT_SECONDS:
            return
        self.eject_t0 = now
        self.eject_burst_done = False
        self.eject_full = full
        self.auto_eject_at = now + self.rng.uniform(*self.auto_eject)
        self._led_event("candyvortex_eject", now + EJECT_SECONDS)
        log.info("Umkehrung: die Maschine spuckt alles aus%s", " (Schüssel voll)" if full else (" (von selbst)" if auto else ""))

    def crew_ride(self, auto: bool = False) -> None:
        """DIE GANZE CREW dreht als Karussell eine Runde um die Schüssel und fliegt dann nach außen weg."""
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
        self._led_event("candyvortex_beam", now + 3.0)
        log.info("Die ganze Crew dreht eine Runde (%d Köpfe)%s", len(self.ride_rows), " (von selbst)" if auto else "")

    def beam(self, auto: bool = False) -> None:
        now = time.monotonic()
        if now - self.beam_t0 < BEAM_SECONDS:
            return
        self.beam_t0 = now
        self.burst_t0 = now
        self.rings.append(now)
        self._led_event("candyvortex_beam", now + BEAM_SECONDS)
        log.info("Regenbogenstrahl%s", " (Drop)" if auto else "")

    def _swallowed(self, th: Throw, now: float) -> None:
        """Ein Objekt ist ganz zu Watte geworden: die Schüssel füllt sich, kleine Puffwelle."""
        self.spun += 1
        self.fill_target = min(FILL_MAX + 0.05, self.fill_target + FILL_PER_OBJECT)
        self.last_done = f"{th.name} {self.rng.choice(DONE)}"
        self.last_done_t = now
        self.shocks.append(now)
        log.info("%s (Füllstand %.0f %%)", self.last_done, 100.0 * min(1.0, (self.fill_target - FILL_MIN) / (FILL_MAX - FILL_MIN)))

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
        # Watte bleibt lange, die anderen beiden sind Einlagen
        self.variant_next = now + self.rng.uniform(*VARIANT_EVERY) * (1.0 if self.variant == 0 else 0.5)
        log.info("Strudel-Variante: %s", VARIANT_NAMES[self.variant])

    def _drop(self, now: float) -> None:
        self.flash = 1.0
        self.hall = 1.0
        self.spin_dir = -self.spin_dir
        self.step_dir = -self.step_dir
        self.hue_target += self.rng.choice([-2.4, -1.8, 1.8, 2.4, 3.0])
        self.rings += [now, now + 0.25, now + 0.5]
        self.shocks.append(now)
        self._next_pattern(now)
        self.beam(auto=True)
        log.info("Drop: Zuckerfarbe springt, Halle umgefärbt, Drehsinn wechselt, Regenbogenstrahl")

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.throw("left")
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.throw("right")
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.swarm()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.eject()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.beam()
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
                 "uSquash", "uFill", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse", "uBeatStep", "uStep",
                 "uStepPhase", "uPattern", "uFlash", "uHallT", "uHue", "uSpinT", "uZoom", "uSwarmT", "uEjectT", "uBeamT",
                 "uVariant", "uCrewTex", "uCrewSize", "uCrewRows", "uCrewRide", "uCrewRowsA", "uCrewRowsB"]
        names += [f"uRing{i}" for i in range(6)]
        names += [f"uShock{i}" for i in range(SHOCKS)]
        for i in range(SLOTS):
            names += [f"uThrow{i}", f"uThrowPar{i}"]
        return tuple(names)

    def led_state(self) -> dict:
        """Zustand für das LED-Programm "rainbow": Punkte laufen zur Mitte (wie der Strudel)."""
        return {"flow": self.spin_t * 0.04, "sat": 1.0, "level": min(1.0, 0.45 + 0.55 * self.energy + 0.2 * self.beat_pulse),
                "sparkle": min(1.0, self.high_s), "burst_t0": self.burst_t0, "hue": (self.hue / (2.0 * np.pi)) % 1.0,
                "inward": True}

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
        # Puffwelle: Bass-Schlag über der Schwelle und deutlich über dem geglätteten Bass
        if bass > SHOCK_BASS and bass - self.bass_s > SHOCK_RISE and bass > self.bass_prev and now - self.last_shock > 0.45:
            self.last_shock = now
            self.shocks.append(now)
        self.bass_prev = bass
        self.bass_s += (bass - self.bass_s) * min(1.0, dt / 0.12)
        self.mid_s += (mid - self.mid_s) * min(1.0, dt / 0.35)
        self.high_s += (high - self.high_s) * min(1.0, dt / 0.1)
        self.live_s += (live - self.live_s) * min(1.0, dt / (0.5 if live else 3.0))
        e_fast = self.energy + (rms - self.energy) * min(1.0, dt / 0.3)
        self.energy += (rms - self.energy) * min(1.0, dt / 2.5)
        if beat > 0.5 and now - self.last_beat > 0.25:
            self.last_beat = now
            self.beat_pulse = 1.0
            self.beat_step = (self.beat_step + 1) % 8
            if self.beat_step == 0:                                   # alle 8 Beats rückt die Zuckerfarbe weiter
                self.hue_target += HUE_STEP * self.spin_dir
            self.step = (self.step + self.step_dir) % 4
            self.step_t0 = now
            self.rings.append(now)
            self.spin_t += 0.25 * self.spin_dir
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.4)
        # Mitten = Drehtempo, Bass gibt den Stoß, Stille = langsames Kreisen
        self.spin_t += dt * self.spin_dir * (0.25 + 1.5 * self.mid_s + 0.7 * self.bass_s + 0.4 * self.energy)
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
        self.shocks = [s for s in self.shocks if now - s < SHOCK_SECONDS][-SHOCKS:]
        self.zoom += (self.zoom_target - self.zoom) * min(1.0, dt / 1.8)
        # Füllstand: wächst weich nach, mit der Musik ganz langsam von selbst
        if live:
            self.fill_target = min(FILL_MAX + 0.05, self.fill_target + dt * 0.0012 * self.energy)
        self.fill += (self.fill_target - self.fill) * min(1.0, dt / (0.8 if self.fill_target < self.fill else 3.0))
        # Automatik: Würfe, Konfettikanone, Umkehrung (voll oder selten)
        if now >= self.auto_throw_at:
            if live and self.energy > 0.3:
                self.throw(self.rng.choice(("left", "right")), auto=True)
                self.auto_throw_at = now + self.rng.uniform(*self.auto_throw) * (1.0 - 0.5 * min(1.0, max(0.0, (self.energy - 0.3) / 0.5)))
            else:
                self.auto_throw_at = now + 2.0
        if now >= self.auto_swarm_at:
            if live and self.energy > 0.5:
                self.swarm(auto=True)
            else:
                self.auto_swarm_at = now + 5.0
        if self.eject_t0 is None and self.fill >= FILL_MAX:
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
            if ev == "crew":
                self.crew_ride()
            elif ev == "crewthrow":
                self.throw(self.rng.choice(("left", "right")), crew=True)
            elif ev == "eject":
                self.eject()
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
                self.swarm_t0 = None
                self.fill_target = FILL_MIN                            # die Schüssel ist wieder fast leer
                self.rings += [now, now + 0.2, now + 0.4, now + 0.6]
                self.shocks.append(now)
        if self.swarm_t0 is not None and now - self.swarm_t0 > SWARM_SECONDS:
            self.swarm_t0 = None
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async("candyvortex")
        if self.demo and now >= self.demo_next:
            pick = self.rng.choice(("left", "right", "left", "right", "swarm", "eject", "beam", "drop", "variant")
                                   + (("crew",) if self.crew else ()))
            {"left": lambda: self.throw("left"), "right": lambda: self.throw("right"), "swarm": self.swarm,
             "eject": self.eject, "beam": self.beam, "drop": lambda: self._drop(now),
             "variant": lambda: self._next_variant(now), "crew": self.crew_ride}[pick]()
            self.demo_next = now + 7.0
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        out = {
            "uSceneSize": size(self.scene), "uObjSize": size(self.objects), "uBitsSize": size(self.bits), "uSeed": self.seed,
            "uCenter": self.center, "uRadius": self.radius, "uSquash": self.squash, "uFill": self.fill,
            "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy,
            "uLive": self.live_s, "uBeatPulse": self.beat_pulse, "uBeatStep": float(self.beat_step),
            "uStep": float(self.step), "uStepPhase": min(1.0, (now - self.step_t0) / 0.6), "uPattern": float(self.pattern),
            "uFlash": self.flash, "uHallT": self.hall, "uHue": float(self.hue),
            "uSpinT": self.spin_t % 1000.0, "uZoom": self.zoom,
            "uSwarmT": (now - self.swarm_t0) if self.swarm_t0 is not None else -1.0, "uEjectT": eject_t,
            "uBeamT": (now - self.beam_t0) if now - self.beam_t0 < BEAM_SECONDS else -1.0,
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
            out[f"uShock{i}"] = max(0.0, now - self.shocks[i]) if i < len(self.shocks) else 99.0
        for i, th in enumerate(self.throws):
            if th is not None and th.done(now):
                if th.reverse_t0 is None:                              # verschluckt: die Watte wächst
                    self._swallowed(th, now)
                else:
                    log.info("%s wieder ausgespuckt", th.name)
                self.throws[i] = th = None
            if th is None:
                out[f"uThrow{i}"] = (0.0, 0.0, 0.0, 0.0)
                out[f"uThrowPar{i}"] = (0.0, 0.0, 0.0, 0.0)
            else:
                out[f"uThrow{i}"] = (max(0.0, min(1.0, th.progress(now))), th.cell_value(), th.side, th.seed)
                out[f"uThrowPar{i}"] = (th.swirl, 1.0 if th.reverse_t0 else 0.0, th.y0, 0.0)
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        pink, blue, white = (255, 130, 200), (140, 215, 255), (255, 245, 250)
        out = []
        out.append(("Z U C K E R W A T T E S T R U D E L", 0.02, 0.5, 0.955, pink, 0.45 + 0.15 * self.beat_pulse))
        full = min(1.0, max(0.0, (self.fill - FILL_MIN) / (FILL_MAX - FILL_MIN)))
        out.append((f"SCHÜSSEL {int(full * 100):02d} % VOLL   ·   HEUTE VERSPONNEN: {self.spun}", 0.015, 0.5, 0.925, blue, 0.5))
        y = 0.05
        for th in self.throws:
            if th is None:
                continue
            p = th.progress(now)
            a = 0.8 * min(1.0, max(0.0, p) * 8.0) * min(1.0, max(0.0, 1.0 - p) * 6.0)
            if th.reverse_t0 is not None:
                label = f"{th.name}  -  KOMMT WIEDER RAUS"
            elif p > 0.14:
                label = f"{th.name}  -  {int(p * 100):02d} % {th.verb}"
            else:
                label = f"{th.name}  -  WIRD ANGESAUGT"
            out.append((label, 0.018, 0.5, y, th.member.color if th.member is not None else blue, a))
            y += 0.035
            if th.member is not None and th.member.line:          # Eigenheit aus crew.toml als kleine zweite Zeile
                out.append((f"{th.name} {th.member.line}", 0.013, 0.5, y - 0.006, white, 0.75 * a))
                y += 0.024
        tt = now - self.last_throw_t
        if tt < 2.0:
            out.append((self.last_throw_name, 0.035, 0.5, 0.86, self.last_throw_col, min(1.0, tt * 5.0) * min(1.0, (2.0 - tt) * 2.0)))
        dt_ = now - self.last_done_t
        if dt_ < 3.0:
            out.append((self.last_done.upper(), 0.02, 0.5, 0.14, white, 0.85 * min(1.0, dt_ * 4.0) * min(1.0, (3.0 - dt_) * 1.5)))
        if self.eject_t0 is not None:
            et = now - self.eject_t0
            a = min(1.0, et / 0.6) * min(1.0, (EJECT_SECONDS - et) / 1.5)
            if et < EJECT_BURST_AT:
                out.append(("DIE SCHÜSSEL IST VOLL" if self.eject_full else "U M K E H R U N G", 0.045, 0.5, 0.82, white, 0.95 * a))
            else:
                out.append(("B O N B O N R E G E N", 0.05, 0.5, 0.82, white, 0.95 * a))
        elif self.ride_t0 is not None:
            rt = now - self.ride_t0
            a = min(1.0, rt / 0.5) * min(1.0, max(0.0, CREW_RIDE_SECONDS - rt) / 1.2)
            out.append(("DIE GANZE CREW DREHT EINE RUNDE", 0.04, 0.5, 0.52, white, 0.95 * a))     # mitten im Karussell
            names = "  ·  ".join(m.name for r in self.ride_rows for m in self.crew.members if m.row == r)
            out.append((names, 0.016, 0.5, 0.465, pink, 0.85 * a))
        elif now - self.beam_t0 < 1.4:
            out.append(("R E G E N B O G E N S T R A H L", 0.035, 0.5, 0.2, white, 1.0 - (now - self.beam_t0) / 1.4))
        elif self.swarm_t0 is not None and now - self.swarm_t0 < 2.0:
            st = now - self.swarm_t0
            out.append(("K O N F E T T I K A N O N E", 0.04, 0.5, 0.2, (255, 220, 110), min(1.0, st * 5.0) * min(1.0, (2.0 - st) * 2.0)))
        elif self.shocks and now - self.shocks[-1] < 0.6 and now - self.last_shock < 0.6:
            st = now - self.shocks[-1]
            out.append(("PUFF", 0.028, 0.5, 0.2, pink, 0.7 * (1.0 - st / 0.6)))
        return out
