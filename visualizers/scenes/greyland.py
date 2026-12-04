"""Grauland (Taste 7 im Thema REGENBOGENLAND, Gegenstück zum Systemfehler / zur Überdosis / zu Black Ice / zum Paradoxon).

Harter Kontrast im Wechsel: erst REGENBOGENLAND (knallbunt, übersatt, Regenbogenlicht rückt je Beat, Sonnenstrahlen, Glitzer),
dann kommt der Farbdieb, ein langer grauer Herr mit Melone und Farbsauger (assets/rainbow/greyland_thief.png, 4x2 à 256x384:
0 steht, 1 schleicht links, 2 schleicht rechts, 3 saugt nach oben, 4 saugt zum Betrachter, 5 beugt sich vor und lächelt,
6 erschrocken, 7 rennt weg), und das bunteste Dorf des Regenbogenlands (greyland_scene.png) kippt in Wellen ins Grauland:
  REGENBOGENLAND       alles knallbunt (uVivid); erst nach THIEF_AFTER der Phase schleicht der Dieb vom Rand herein,
                       Farbschlieren ziehen als Ströme aus dem Bild in seinen Trichter (uFunnel, uSuck)
  FARBE UM FARBE       die sieben Regenbogenfarben sterben schnell nacheinander, Rot zuerst (uDead0/uDead1 je Farbton 0..1):
                       was tot ist, fällt sofort ins Dunkle und Weiße, der Rest bleibt knallbunt daneben stehen; Einblendung
                       "ROT IST WEG"
  GRAULAND             dunkel, weiß und trüb: Rauschauflösung ins tote Bild (greyland_dead.png, uGrey), Schwarz-Weiß-Kurve mit
                       ausgebleichten Lichtern, Nebelbänke, weiße Ascheflocken, Teer tropft von oben (uTar), bis zu vier graue
                       Gestalten (greyland_creatures.png, 4x3 à 256), der Dieb beugt sich vor
  STILLE               fast schwarz (uSilence), nur ein Herzschlag-Punkt in Farbe (uHeart) im Takt des Basses
Danach kehrt die Farbe mit einem Knall als Welle vom Herzen zurück (uReturn) und alles beginnt neu. Die Längen jeder Welle
sind zufällig gestreckt (PHASE_STRETCH); KITT_GREYLAND_PHASE=0..3 = Startphase.
Gegenschlag im Takt (uKontra, jeder 8. Beat, bei viel Energie jeder 4.): in Grauland blitzt einen Schlag lang das ganze
Regenbogenland auf, im Bunten (sobald der Dieb da ist) zuckt einen Schlag lang das Grauland durchs Bild.
Bass = Herzschlag (Vignette pumpt), Beat = kleines Zucken, Drop = der ganze Regenbogen kehrt mit einem Knall zurück (Farbwelle
von der Mitte, der Dieb erschrickt und rennt weg) und verblasst wieder, Farbe um Farbe.
Knüppel links/rechts = Farbeimer: ein Klecks mit ausgefranstem Rand bringt an dieser Seite für einige Sekunden die Farbe
zurück (bis zu vier Kleckse, jeder Eimer eine andere Farbe). Oben = Regenbogenkanone (ein Bogen schießt über das Bild, kurz
alle Farben). Unten = unter die Decke (dunkel, nur ein wandernder Taschenlampenkreis; nochmal = zurück). Startknopf = das
Einhorn zu Hilfe (assets/rainbow/hero_unicorn.png, 8x1 à 256, galoppiert durchs Bild und zieht eine breite Farbspur, die
langsam wieder vergraut). Kippschalter AN/AUS = Konfettibombe (assets/rainbow/candy_bits.png, 8x2 à 128, Farbstoß).
Ohne Tasten kommen Eimer, Kanone und Einhorn bei Musik gelegentlich von selbst (AUTO_EVENT).
Die Crew (visualizers/engine/crew.py, sobald ihre Bögen da sind): bis zu drei von Marcs Kumpels wohnen im Dorf (`Resident`,
Plätze `crew_spots`), jubeln im Regenbogenland im Beat, erstarren, wenn der Dieb kommt, zucken, wenn eine Farbe stirbt, und
stehen in Grauland gebeugt und grau da (sie sind Teil des Bilds und vergrauen mit der Welt; Kleckse, Kanone und Einhorn geben
auch ihnen die Farbe zurück). In Grauland hängen Vermisstenzettel (`Poster`, Plätze `poster_spots`): "VERMISST / DIE FARBE VON
<NAME>", alle POSTER_EVERY s ein anderes Mitglied; beim Farb-Gegenschlag ist das Foto kurz bunt und lacht, kehrt die Farbe
zurück, fliegen die Zettel davon. Einblendungen "<NAME> IST JETZT GRAU" und nach dem Einhorn "<NAME> HAT SEINE FARBE WIEDER".
Unheimlich, aber nie brutal. LED-Board: led_state() für das Programm "candy" (Sättigung, tote Farben, Herz, vivid/murk).
Test: python -m visualizers.engine greyland --test-signal --demo   (KITT_GREYLAND_TEST=left,up,enter löst Tasten nach 1,5 s aus)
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

log = logging.getLogger("greyland")

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "rainbow"
PH_THIEF, PH_DRAIN, PH_GREY, PH_SILENCE = 0, 1, 2, 3
PHASE_LEN = {PH_THIEF: 26.0, PH_DRAIN: 20.0, PH_GREY: 30.0, PH_SILENCE: 8.0}
PHASE_STRETCH = (0.75, 1.35)          # jede Phase je Welle zufällig gestreckt
PHASE_NAMES = {PH_THIEF: "REGENBOGENLAND", PH_DRAIN: "FARBE UM FARBE", PH_GREY: "GRAULAND", PH_SILENCE: "STILLE"}
COLOR_NAMES = ["ROT", "ORANGE", "GELB", "GRÜN", "TÜRKIS", "BLAU", "VIOLETT"]
COLOR_RGB = [(255, 70, 70), (255, 150, 50), (255, 225, 70), (90, 220, 100), (70, 220, 220), (90, 130, 255), (190, 110, 255)]
DIE_SECONDS = 2.4                     # so lange stirbt eine Farbe
GREY_SECONDS = 3.5                    # Rauschauflösung ins tote Bild (harter Umschlag)
TAR_SECONDS = 16.0                    # der Teer wächst
THIEF_AFTER = 0.45                    # Anteil der Regenbogenphase, nach dem der Farbdieb erst erscheint
KONTRA_HOLD = 0.12                    # Gegenschlag im Takt: so lange voll ...
KONTRA_FALL = 0.26                    # ... und so lange klingt er ab (Farbblitz in Grauland, Grauschlag im Regenbogen)
KONTRA_BEATS = (8, 4)                 # jeder 8. Beat, bei viel Energie jeder 4.
KONTRA_WILD = 0.5
RETURN_SECONDS = 2.4                  # Farbwelle der Rückkehr (Shader), Zustand wird bei RETURN_RESET zurückgesetzt
RETURN_RESET = 1.6
N_CRE = 4
N_CELLS = 12
N_SPLAT = 4
SPLAT_FLY = 0.45                      # Flugzeit des Eimers
SPLAT_LIFE = 8.0                      # danach ist der Klecks wieder grau
HERO_RUN = 3.2                        # s, die das Einhorn durchs Bild braucht
HERO_TRAIL = 9.0                      # so lange bleibt die Farbspur
HERO_SECONDS = HERO_RUN + HERO_TRAIL
CANNON_SECONDS = 5.0
BOMB_SECONDS = 3.4
BLANKET_MAX = 30.0                    # unter der Decke bleibt man höchstens so lange
AUTO_EVENT = (16.0, 34.0)             # Eimer / Kanone / Einhorn von selbst (nur bei Musik, 12 s nach der letzten Taste)
THIEF_SPEED = 0.035                   # Bildbreiten je Sekunde (schleichen)
THIEF_FLEE = 3.5                      # s Flucht nach dem Schreck
T_STAND, T_LEFT, T_RIGHT, T_UP, T_FRONT, T_LEAN, T_SCARED, T_RUN = range(8)
N_RES = 3                             # Dorfbewohner aus der Crew
N_POST = 2                            # Vermisstenzettel gleichzeitig
RES_SPOTS = ((0.34, 0.08), (0.5, 0.1), (0.66, 0.08))    # x, Fußlinie (y von unten); [scenes.greyland] crew_spots
POST_SPOTS = ((0.2, 0.6), (0.8, 0.56))                   # Mitte der Zettel; [scenes.greyland] poster_spots
RES_JUMP = 0.36                       # s je Hüpfer
RES_DODGE = 0.14                      # so viel Abstand halten die Bewohner zum Dieb (Bildbreiten)
POSTER_EVERY = 8.0                    # s bis der nächste Zettel ein anderes Mitglied zeigt
POSTER_IN, POSTER_OUT = 0.6, 1.3      # Zettel klatscht an / fliegt davon
CREW_MSG_SECONDS = 3.4
PAINTS = [("ROT", (1.0, 0.16, 0.2)), ("ORANGE", (1.0, 0.55, 0.1)), ("GELB", (1.0, 0.88, 0.15)), ("GRÜN", (0.25, 0.85, 0.3)),
          ("TÜRKIS", (0.15, 0.82, 0.9)), ("BLAU", (0.25, 0.42, 1.0)), ("VIOLETT", (0.7, 0.32, 0.95)), ("ROSA", (1.0, 0.4, 0.75))]
WHISPERS = [
    "FARBE IST NUR GELIEHEN.", "GRAU IST AUCH EINE FARBE.", "ICH NEHME NUR, WAS IHR NICHT ANSEHT.", "ROT WAR OHNEHIN ZU LAUT.",
    "DER REGENBOGEN HAT SIEBEN FARBEN. NOCH.", "ES TUT NICHT WEH. ES WIRD NUR STILL.", "ICH SAMMLE. ICH GEBE NICHTS ZURÜCK.",
    "WER BRAUCHT SCHON GELB?", "IHR WERDET EUCH DARAN GEWÖHNEN.", "ICH WAR SCHON IMMER HIER. IHR WART NUR ZU BUNT.",
    "PSST. NICHT HINSEHEN. GLEICH IST ES VORBEI.", "EIN GLAS VOLL REGENBOGEN. FÜR MICH ALLEIN.",
]
SILENCE_LINES = ["DA SCHLÄGT NOCH ETWAS.", "EIN PUNKT FARBE. ER HAT IHN ÜBERSEHEN.", "HORCH."]


def _load_rgba(path) -> np.ndarray | None:
    """Bild als RGBA (Zeile 0 unten, für GL) aus dem npy-Cache (visualizers.engine.images)."""
    return images.load_rgba(path) if Path(path).exists() else None


def _pair(value, default) -> tuple[float, float]:
    try:
        vals = [float(v) for v in value]
        if len(vals) == 2:
            return vals[0], vals[1]
    except (TypeError, ValueError):
        pass
    return default


class Creature:
    """Eine graue Gestalt steht herum und schaut; taucht als Rauschauflösung auf und verschwindet so wieder."""

    def __init__(self, rng: random.Random, now: float, cell: int, x: float):
        self.cell = cell
        self.x = x
        self.y = rng.uniform(0.05, 0.2)                    # Fußpunkt (y von unten)
        self.size = rng.uniform(0.24, 0.36)                # Höhe in Bildhöhen
        self.t0 = now
        self.life = rng.uniform(10.0, 18.0)
        self.seed = rng.uniform(0.0, 50.0)
        self.mirror = rng.random() < 0.5
        self.lunge_t0 = -10.0
        self.exit_t0 = -1.0

    def leave(self, now: float) -> None:
        if self.exit_t0 < 0:
            self.exit_t0 = now

    def fade(self, now: float, out_len: float = 2.5) -> float:
        f = min(1.0, (now - self.t0) / 3.0)
        if self.exit_t0 >= 0:
            f = min(f, max(0.0, 1.0 - (now - self.exit_t0) / out_len))
        return f

    def gone(self, now: float) -> bool:
        return self.exit_t0 >= 0 and now - self.exit_t0 > 2.5


class Splat:
    """Ein Farbeimer: fliegt SPLAT_FLY s, klatscht auf, hält, franst aus und vergraut wieder."""

    def __init__(self, rng: random.Random, now: float, side: float, paint: int):
        self.x = 0.5 + side * rng.uniform(0.14, 0.38)
        self.y = rng.uniform(0.32, 0.72)
        self.r = rng.uniform(0.17, 0.25)
        self.t0 = now + SPLAT_FLY
        self.paint = paint
        self.seed = rng.uniform(1.0, 90.0)
        self.side = side


class Resident:
    """Ein Crew-Mitglied wohnt im Dorf: jubelt, erstarrt, zuckt und vergraut mit der Welt (Farbe macht der Shader)."""

    def __init__(self, rng: random.Random, member, spot: tuple[float, float], size: float):
        self.member = member
        self.x0, self.y = spot
        self.dx = 0.0                                      # weicht dem Dieb aus
        self.size = size * rng.uniform(0.94, 1.06)
        self.mirror = self.x0 > 0.5 if abs(self.x0 - 0.5) > 0.05 else rng.random() < 0.5   # schaut zur Dorfmitte
        self.cell_col = crewlib.B_WAVE
        self.jump_t0 = -10.0
        self.jump_h = 0.0
        self.twitch_t0 = -10.0
        self.lean = 0.0
        self.grey = False                                  # schon als "jetzt grau" gemeldet


class Poster:
    """Vermisstenzettel: klatscht an die Wand, flattert, fliegt mit der Rückkehr der Farbe davon."""

    def __init__(self, rng: random.Random, now: float, member, spot: tuple[float, float]):
        self.member = member
        self.x, self.y = spot
        self.t0 = now
        self.exit_t0 = -1.0
        self.tilt = rng.uniform(0.04, 0.1) * rng.choice((-1.0, 1.0))
        self.seed = rng.uniform(1.0, 60.0)
        self.side = -1.0 if self.x < 0.5 else 1.0

    def state(self, now: float) -> tuple[float, float, float, float]:
        """x, y, Sichtbarkeit, Neigung."""
        k_in = min(1.0, (now - self.t0) / POSTER_IN)
        x, y, vis, tilt = self.x, self.y + 0.06 * (1.0 - k_in) ** 2, k_in, self.tilt * (2.0 - k_in)
        if self.exit_t0 >= 0:
            k = min(1.0, (now - self.exit_t0) / POSTER_OUT)
            x += self.side * 0.3 * k * k
            y += 0.28 * k - 0.1 * k * k
            tilt += self.side * 2.6 * k
            vis *= 1.0 - k * k
        return x, y, vis, tilt

    def gone(self, now: float) -> bool:
        return self.exit_t0 >= 0 and now - self.exit_t0 > POSTER_OUT


def _spots(value, default) -> tuple:
    try:
        out = tuple((float(v[0]), float(v[1])) for v in value)
        if out:
            return out
    except (TypeError, ValueError, IndexError):
        pass
    return default


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        self.scene = _load_rgba(ASSETS / "greyland_scene.png")
        self.dead_tex = _load_rgba(ASSETS / "greyland_dead.png")
        self.thief_tex = _load_rgba(ASSETS / "greyland_thief.png")
        self.cre_tex = _load_rgba(ASSETS / "greyland_creatures.png")
        self.hero_tex = _load_rgba(ASSETS / "hero_unicorn.png")
        self.bits_tex = _load_rgba(ASSETS / "candy_bits.png")
        self.heart = _pair(scene_cfg.get("heart"), (0.5, 0.42))                 # Herzschlag-Punkt (Dorfplatz), y von unten
        self.thief_size = float(scene_cfg.get("thief_size", 0.56))              # Höhe des Diebs in Bildhöhen
        self.thief_y = float(scene_cfg.get("thief_y", 0.07))                    # Fußpunkt
        self.funnel_up = _pair(scene_cfg.get("funnel_up"), (0.45, 0.93))        # Trichter in Zelle 3 (x -1..1, y 0..1 der Zelle)
        self.funnel_front = _pair(scene_cfg.get("funnel_front"), (0.0, 0.55))   # Trichter in Zelle 4
        self.hero_y = float(scene_cfg.get("hero_y", 0.2))                       # Fußlinie des Einhorns
        # die Crew: Dorfbewohner und Vermisstenzettel (nur wenn die Bögen da sind)
        self.crew = crewlib.load()
        self.res_spots = _spots(scene_cfg.get("crew_spots"), RES_SPOTS)[:N_RES]
        self.res_size = float(scene_cfg.get("crew_size", 0.34))                 # Höhe eines Bewohners in Bildhöhen
        self.post_spots = _spots(scene_cfg.get("poster_spots"), POST_SPOTS)[:N_POST]
        self.post_size = float(scene_cfg.get("poster_size", 0.3))               # Höhe eines Zettels in Bildhöhen
        self.residents: list[Resident] = []
        self.posters: list[Poster | None] = [None] * len(self.post_spots)
        self.poster_next = 0.0
        self.poster_n = 0
        self.poster_recent: list[int] = []
        self.crew_msg = ""
        self.crew_msg_col = (255, 255, 255)
        self.crew_msg_t0 = -10.0
        self.crew_msg_fade = False                                              # Schrift vergraut mit ("IST JETZT GRAU")
        self.crew_help_at: float | None = None
        self.crew_msg_at: tuple | None = None                                   # (Zeit, Text, Farbe) folgt der Farbmeldung
        self.speed = 3.5 if demo else 1.0                                       # Demo läuft schneller durch die Wellen
        self.seed = self.rng.uniform(1.0, 100.0)
        now = time.monotonic()
        self.last = now
        self.wave = 0
        self.phase = PH_THIEF
        self.phase_t0 = now
        self.phase_len = PHASE_LEN[PH_THIEF]
        self.dead = [0.0] * 7                                                   # je Regenbogenfarbe (negativ = Schonfrist)
        self.announced = [False] * 7
        self.died_before = [False] * 7
        self.gone_label = ""
        self.gone_idx = 0
        self.gone_t0 = -10.0
        self.grey = 0.0
        self.tar = 0.0
        self.silence = 0.0
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.beat_pulse = 0.0
        self.last_beat = 0.0
        self.heart_pulse = 0.0
        self.heart_next = now
        self.cut = (0.0, 0.0)
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.flash = 0.0
        self.return_t0 = -10.0
        self.return_pos = (0.5, 0.5)
        self.return_reset_at: float | None = None
        self.return_restart = False
        self.restore = 0.0                                                      # alle Farben kurz zurück (Kanone, Bombe)
        self.restore_hold = now
        self.restore_fall = 4.0
        self.splats: list[Splat] = []
        self.last_paint = -1
        self.splat_label = ""
        self.splat_t0 = -10.0
        self.cannon_t0 = -10.0
        self.blanket_on = False
        self.blanket = 0.0
        self.blanket_t0 = now
        self.hero_t0 = -100.0
        self.bomb_t0 = -10.0
        self.bomb = (0.5, 0.5, 0.0)
        self.creatures: list[Creature] = []
        self.next_spawn = now
        # der Farbdieb
        self.th_side = self.rng.choice((-1.0, 1.0))
        self.th_x = 0.5 + self.th_side * 0.6
        self.th_x_target = self.th_x
        self.th_vis = 0.0
        self.th_cell = T_STAND
        self.th_prev = T_STAND
        self.th_cell_t0 = now
        self.th_pose_next = now
        self.th_walk_next = now + 15.0
        self.th_flee_t0 = -100.0
        self.th_scale = 1.0
        self.suck = 0.0
        self.funnel = (0.5, 0.5)
        self.whisper = ""
        self.whisper_t0 = -10.0
        self.whisper_pos = (0.5, 0.3)
        self.next_whisper = now + 8.0
        self.last_input = now - 60.0
        self.auto_at = now + self.rng.uniform(*AUTO_EVENT)
        self.flow = 0.0
        self.vivid = 1.0                                                        # wie knallbunt die Welt gerade ist (Regenbogenphase)
        self.kontra = 0.0                                                       # Gegenschlag: > 0 Farbblitz im Grau, < 0 Grauschlag im Bunten
        self.kontra_t0 = -10.0
        self.kontra_sign = 0.0
        self.beat_n = 0
        self.stripe = 0.0                                                       # Regenbogenlicht rückt je Beat einen Streifen
        self.th_seen = False                                                    # Dieb in dieser Welle schon angekündigt
        self.th_seen_t0 = -10.0
        self.led_back_at: float | None = None
        self.demo_next = now + 2.0
        self.demo_i = 0
        self.test_keys = [k.strip() for k in os.environ.get("KITT_GREYLAND_TEST", "").split(",") if k.strip()]
        self.test_at = now + 1.5
        start = os.environ.get("KITT_GREYLAND_PHASE", "")
        self._cast_residents()
        self._set_phase(PH_THIEF, now, first=True)
        if start.isdigit() and 0 < int(start) <= 3:                             # Startphase zum Testen: Vorzustand herstellen
            ph = int(start)
            self.th_x = self.th_x_target = 0.5 + self.th_side * 0.33
            self.th_vis = 1.0
            if ph >= PH_GREY:
                self.dead = [1.0] * 7
                self.announced = [True] * 7
            if ph == PH_SILENCE:
                self.grey, self.tar = 1.0, 1.0
            self._set_phase(ph, now, first=True)
        log.info("Grauland: Szene %s, totes Bild %s, Dieb %s, Gestalten %s, Einhorn %s, Konfetti %s, Crew %s",
                 *("ok" if a is not None else "fehlt" for a in (self.scene, self.dead_tex, self.thief_tex, self.cre_tex,
                                                                 self.hero_tex, self.bits_tex)),
                 ", ".join(r.member.name for r in self.residents) or ("nur Zettel" if self.crew else "keine"))

    # -- die Crew ----------------------------------------------------------
    def _cast_residents(self) -> None:
        """Neue Besetzung des Dorfs (je Welle): bis zu drei Mitglieder mit Körperbild auf die Plätze verteilen."""
        pool = list(self.crew.with_body) if self.crew else []
        self.rng.shuffle(pool)
        spots = list(self.res_spots)
        if len(pool) < len(spots):                                              # wenige Leute: Plätze außen zuerst
            spots = [spots[i] for i in (0, len(spots) - 1, len(spots) // 2)[:len(pool)] if i < len(spots)]
        self.residents = [Resident(self.rng, m, spot, self.res_size) for m, spot in zip(pool, spots)]

    def _crew_say(self, now: float, text: str, color, fade: bool = False) -> None:
        self.crew_msg, self.crew_msg_col, self.crew_msg_t0, self.crew_msg_fade = text, color, now, fade
        log.info(text)

    def _residents_tick(self, now: float, dt: float, on_beat: bool, live: float) -> None:
        returning = now - self.return_t0 < 3.5
        party = returning or self.restore > 0.5 or self.kontra > 0.3            # die Farbe ist (kurz) zurück: Jubel
        calm = self.phase == PH_THIEF and self.th_vis < 0.3 and now - self.th_flee_t0 > THIEF_FLEE
        stiff = self.phase >= PH_GREY and not party
        for i, r in enumerate(self.residents):
            if party:
                r.cell_col = crewlib.B_CHEER
                if now - r.jump_t0 > RES_JUMP * (1.0 + 0.3 * i):
                    r.jump_t0, r.jump_h = now, 0.05 if returning else 0.03
            elif calm and live:
                if on_beat:
                    r.cell_col = crewlib.B_CHEER if (self.beat_n + i) % 2 == 0 else crewlib.B_WAVE
                    if r.cell_col == crewlib.B_CHEER:
                        r.jump_t0, r.jump_h = now, 0.028 + 0.03 * min(1.0, self.energy * 1.5)
            else:
                r.cell_col = crewlib.B_WAVE                                    # der Dieb ist da: starr
            r.lean += ((1.0 if stiff else 0.0) - r.lean) * min(1.0, dt / (1.5 if stiff else 0.3))
            gap = (r.x0 + r.dx) - self.th_x                                    # dem Dieb aus dem Weg gehen
            want = 0.0
            if self.th_vis > 0.2 and abs(r.x0 - self.th_x) < RES_DODGE:
                want = math.copysign(RES_DODGE - abs(r.x0 - self.th_x), gap if abs(gap) > 1.0e-3 else (0.5 - self.th_x) or 1.0)
            r.dx += (want - r.dx) * min(1.0, dt / 0.5)

    def _posters_tick(self, now: float, grey_c: float) -> None:
        for i, po in enumerate(self.posters):
            if po is not None and po.gone(now):
                self.posters[i] = None
        hang = self.phase in (PH_GREY, PH_SILENCE) and self.return_reset_at is None and now - self.return_t0 > RETURN_SECONDS
        if not hang:
            for po in self.posters:
                if po is not None and po.exit_t0 < 0:
                    po.exit_t0 = now + self.rng.uniform(0.0, 0.25)             # die Farbe kommt zurück: die Zettel fliegen weg
            self.poster_next = 0.0
            return
        if not self.crew or not self.posters or self.phase != PH_GREY or grey_c < 0.55:
            return
        if self.poster_next == 0.0:
            self.poster_next = now + 1.5 / self.speed
        if now < self.poster_next:
            return
        slot = self.poster_n % len(self.posters)
        old = self.posters[slot]
        if old is not None:                                                    # der alte Zettel weht erst weg
            if old.exit_t0 < 0:
                old.exit_t0 = now
            self.poster_next = now + POSTER_OUT * 0.8
            return
        shown = [p.member.row for p in self.posters if p is not None]
        spare = len(self.crew) - len(self.posters) - 1                         # so viele zuletzt gezeigte auslassen
        member = self.crew.pick(self.rng, avoid=shown + (self.poster_recent[-spare:] if spare > 0 else []))
        self.posters[slot] = Poster(self.rng, now, member, self.post_spots[slot])
        self.poster_recent = (self.poster_recent + [member.row])[-8:]
        self.poster_n += 1
        first_round = self.poster_n < len(self.posters)
        self.poster_next = now + (2.5 if first_round else POSTER_EVERY) / self.speed
        log.info("Vermisst: die Farbe von %s", member.name)

    # -- Aktionen ----------------------------------------------------------
    def bucket(self, side: str, auto: bool = False) -> None:
        now = time.monotonic()
        if self.splats and now - (self.splats[-1].t0 - SPLAT_FLY) < 0.5:
            return
        pool = [i for i in range(len(PAINTS)) if i != self.last_paint]
        paint = self.rng.choice(pool)
        self.last_paint = paint
        self.splats.append(Splat(self.rng, now, -1.0 if side == "left" else 1.0, paint))
        self.splats = self.splats[-N_SPLAT:]
        self.splat_label = PAINTS[paint][0]
        self.splat_t0 = now
        self._led_event("greyland_splash", now + 3.0)
        log.info("Farbeimer %s von %s%s", PAINTS[paint][0], side, " (von selbst)" if auto else "")

    def cannon(self, auto: bool = False) -> None:
        now = time.monotonic()
        if now - self.cannon_t0 < CANNON_SECONDS + 1.0:
            return
        self.cannon_t0 = now
        self._restore(now, 0.85, hold=1.6, fall=3.5)
        self._led_event("greyland_drop", now + 4.0)
        log.info("Regenbogenkanone%s", " (von selbst)" if auto else "")

    def toggle_blanket(self) -> None:
        self.blanket_on = not self.blanket_on
        self.blanket_t0 = time.monotonic()
        log.info("Unter die Decke: %s", "ja" if self.blanket_on else "wieder raus")

    def call_help(self, auto: bool = False) -> None:
        now = time.monotonic()
        if now - self.hero_t0 < HERO_RUN + 4.0:
            return
        self.hero_t0 = now
        if self.residents or self.crew:
            self.crew_help_at = now + HERO_RUN * 0.75
        self._scare(now + 0.8)
        self._led_event("greyland_help", now + 5.0)
        log.info("Das Einhorn kommt zu Hilfe%s", " (von selbst)" if auto else "")

    def confetti(self) -> None:
        now = time.monotonic()
        if now - self.bomb_t0 < 1.2:
            return
        self.bomb_t0 = now
        self.bomb = (self.rng.uniform(0.35, 0.65), self.rng.uniform(0.45, 0.65), self.rng.uniform(1.0, 80.0))
        self._restore(now, 1.0, hold=0.9, fall=2.5)
        self._led_event("greyland_drop", now + 3.0)
        log.info("Konfettibombe")

    def _restore(self, now: float, level: float, hold: float, fall: float) -> None:
        self.restore = max(self.restore, level)
        self.restore_hold = now + hold
        self.restore_fall = fall

    def _scare(self, at: float) -> None:
        """Der Dieb erschrickt (Zelle 6), rennt weg (Zelle 7) und kommt nach einer Weile zurück."""
        if at - self.th_flee_t0 > THIEF_FLEE + 2.0:
            self.th_flee_t0 = at

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _phase_profile(self) -> str:
        return {PH_THIEF: "greyland", PH_DRAIN: "greyland", PH_GREY: "greyland_grey", PH_SILENCE: "greyland_blackout"}[self.phase]

    def _color_return(self, now: float, pos: tuple[float, float], restart: bool) -> None:
        """Die Farbe kehrt als Welle zurück; bei RETURN_RESET wird der Zustand darunter zurückgesetzt."""
        self.return_t0 = now
        self.return_pos = pos
        self.return_reset_at = now + RETURN_RESET
        self.return_restart = restart
        self.flash = 1.0
        for c in self.creatures:
            c.leave(now)
        self._scare(now)
        self._led_event("greyland_drop", now + 4.0)

    def _drop(self, now: float) -> None:
        if now - self.return_t0 < RETURN_SECONDS + 2.0:
            return
        self._color_return(now, (0.5, 0.5), restart=self.phase == PH_SILENCE)
        log.info("Drop: der ganze Regenbogen kehrt zurück (und verblasst wieder)")

    def _set_phase(self, ph: int, now: float, first: bool = False) -> None:
        self.phase = ph
        self.phase_t0 = now
        self.phase_len = PHASE_LEN[ph] * self.rng.uniform(*PHASE_STRETCH) / self.speed
        if ph == PH_THIEF:
            self.th_seen = False
        if ph == PH_THIEF and not first:
            self.wave += 1
            self.seed = self.rng.uniform(1.0, 100.0)
            keep = {r.member.row: r for r in self.residents}                   # neue Welle: einer geht, ein anderer zieht ein
            if self.crew and len(self.crew.with_body) > len(self.residents) and self.residents:
                out = self.rng.choice(self.residents)
                fresh = self.crew.pick(self.rng, avoid=list(keep), body=True)
                if fresh is not None and fresh.row not in keep:
                    self.residents[self.residents.index(out)] = Resident(self.rng, fresh, (out.x0, out.y), self.res_size)
            for r in self.residents:
                r.grey = False
        if ph == PH_GREY:
            self.next_spawn = now + 4.0 / self.speed
        self.next_whisper = now + self.rng.uniform(4.0, 8.0) / self.speed
        if not first:
            wled.apply_mode_async(self._phase_profile())
            self.led_back_at = None
        log.info("Phase: %s (Welle %d, %.0f s)", PHASE_NAMES[ph], self.wave + 1, self.phase_len)

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        self.last_input = time.monotonic()
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.bucket("left")
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.bucket("right")
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.cannon()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.toggle_blanket()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.call_help()
        elif ev.key in (pygame.K_SPACE, pygame.K_BACKSPACE):
            self.confetti()

    # -- der Farbdieb ------------------------------------------------------
    def _thief_cell(self, cell: int, now: float) -> None:
        if cell != self.th_cell:
            self.th_prev = self.th_cell
            self.th_cell = cell
            self.th_cell_t0 = now

    def _thief_tick(self, now: float, dt: float) -> None:
        flee = now - self.th_flee_t0
        early = self.phase == PH_THIEF and now - self.phase_t0 < THIEF_AFTER * self.phase_len   # noch reiner Regenbogen
        vis_target = 1.0
        scale_target = 1.0
        if 0.0 <= flee < THIEF_FLEE:                                           # Schreck, dann Flucht zu seinem Rand
            if flee < 0.7:
                self._thief_cell(T_SCARED, now)
            else:
                self._thief_cell(T_RUN, now)
                self.th_x += self.th_side * dt * 0.55
                vis_target = 0.0 if abs(self.th_x - 0.5) > 0.5 or flee > 1.6 else 1.0
            self.th_x_target = self.th_x
            self.th_pose_next = now + 1.0
        elif flee >= THIEF_FLEE and abs(self.th_x - 0.5) > 0.47 and self.th_x_target == self.th_x:   # kommt zurück
            if self.phase in (PH_THIEF, PH_DRAIN, PH_GREY) and now - self.return_t0 > 5.0 / self.speed and not early:
                self.th_side = self.rng.choice((-1.0, 1.0))
                self.th_x = 0.5 + self.th_side * 0.6
                self.th_x_target = 0.5 + self.th_side * self.rng.uniform(0.26, 0.38)
            else:
                vis_target = 0.0
        else:
            pt = now - self.phase_t0
            if early and self.th_vis < 0.05:
                vis_target = 0.0                                               # noch nicht da
            elif abs(self.th_x - 0.5) > 0.47 and self.th_x_target == self.th_x:
                self.th_x_target = 0.5 + self.th_side * self.rng.uniform(0.26, 0.38)
            if self.phase in (PH_THIEF, PH_DRAIN) and now >= self.th_walk_next and self.th_x_target == self.th_x \
                    and self.phase == PH_DRAIN:
                side = self.th_side if self.rng.random() < 0.7 else -self.th_side          # manchmal quer durchs Bild
                self.th_x_target = 0.5 + side * self.rng.uniform(0.22, 0.4)
                self.th_walk_next = now + self.rng.uniform(12.0, 20.0) / self.speed
            dx = self.th_x_target - self.th_x
            if abs(dx) > 0.004:                                                # schleicht
                step = math.copysign(min(abs(dx), THIEF_SPEED * self.speed * dt), dx)
                self.th_x += step
                self._thief_cell(T_RIGHT if dx > 0 else T_LEFT, now)
                self.th_pose_next = now
            else:
                self.th_x = self.th_x_target
                self.th_side = 1.0 if self.th_x > 0.5 else -1.0
                if now >= self.th_pose_next:
                    if self.phase in (PH_THIEF, PH_DRAIN):
                        self._thief_cell(T_FRONT if self.th_cell == T_UP else T_UP, now)
                        self.th_pose_next = now + self.rng.uniform(4.0, 7.0) / self.speed
                    elif self.phase == PH_GREY:
                        self._thief_cell(T_STAND if self.th_cell == T_LEAN else T_LEAN, now)
                        self.th_pose_next = now + self.rng.uniform(4.0, 8.0) / self.speed
                    else:
                        self._thief_cell(T_STAND, now)
                        self.th_pose_next = now + 2.0
            if self.phase == PH_GREY and self.th_cell == T_LEAN:
                scale_target = 1.22                                            # beugt sich vor: näher
            if self.phase == PH_SILENCE:
                vis_target = 0.45
        self.th_vis += (vis_target - self.th_vis) * min(1.0, dt / (0.9 if vis_target < self.th_vis else 1.6))
        self.th_scale += (scale_target - self.th_scale) * min(1.0, dt / 1.5)
        sucking = self.th_cell in (T_UP, T_FRONT) and self.th_vis > 0.6 and self.phase in (PH_THIEF, PH_DRAIN) \
            and now - self.th_cell_t0 > 0.3
        self.suck += ((1.0 if sucking else 0.0) - self.suck) * min(1.0, dt / (1.2 if sucking else 0.5))

    def _thief_mirror(self) -> bool:
        if self.th_cell in (T_LEFT, T_RIGHT):
            return False
        if self.th_cell == T_RUN:
            return self.th_side < 0                                            # Zelle 7 rennt nach rechts
        return self.th_x > 0.5                                                 # schaut zur Bildmitte

    # -- Engine ------------------------------------------------------------
    def images(self) -> dict:
        tex = lambda a: (a if a is not None else self.blank, 1)
        return {"uSceneTex": tex(self.scene), "uDeadTex": tex(self.dead_tex), "uThiefTex": tex(self.thief_tex),
                "uCreTex": tex(self.cre_tex), "uHeroTex": tex(self.hero_tex), "uBitsTex": tex(self.bits_tex),
                "uCrewBodyTex": tex(self.crew.body), "uCrewHeadTex": tex(self.crew.heads)}

    def uniform_names(self):
        names = ["uSceneTex", "uDeadTex", "uThiefTex", "uCreTex", "uHeroTex", "uBitsTex", "uSceneSize", "uDeadSize",
                 "uThiefSize", "uCreSize", "uHeroSize", "uBitsSize", "uDeadOK", "uSeed", "uPhase", "uPhaseK", "uDead0", "uDead1",
                 "uGrey", "uTar", "uSilence", "uGloom", "uSuck", "uFunnel", "uThief", "uThiefP", "uCannonT", "uRestore",
                 "uBlanket", "uLamp", "uHero", "uBomb", "uReturn", "uHeart", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive",
                 "uBeatPulse", "uFlash", "uCut", "uVivid", "uKontra", "uStripe", "uCrewBodyTex", "uCrewHeadTex",
                 "uCrewBodySize", "uCrewHeadSize", "uCrewRows", "uResBox"]
        for i in range(N_RES):
            names += [f"uRes{i}", f"uResP{i}"]
        for i in range(N_POST):
            names += [f"uPost{i}", f"uPostP{i}"]
        for i in range(N_CRE):
            names += [f"uCre{i}", f"uCreP{i}"]
        for i in range(N_SPLAT):
            names += [f"uSplat{i}", f"uSplatC{i}"]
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
        on_beat = beat > 0.5 and now - self.last_beat > 0.25
        if on_beat:
            self.last_beat = now
            self.beat_pulse = 1.0
            self.heart_pulse = 1.0
            self.heart_next = now + 1.2
            self.beat_n += 1
            self.stripe += 1.0
            every = KONTRA_BEATS[1] if self.energy > KONTRA_WILD else KONTRA_BEATS[0]
            if self.beat_n % every == 0 and self.energy > 0.12 and self.return_reset_at is None \
                    and now - self.return_t0 > RETURN_SECONDS + 1.0 and not self.blanket_on:
                if self.phase == PH_GREY and self.grey > 0.7:                  # im Grau: die Farbe bäumt sich einen Schlag lang auf
                    self.kontra_sign, self.kontra_t0 = 1.0, now
                elif self.phase == PH_DRAIN or (self.phase == PH_THIEF and self.th_vis > 0.5):
                    self.kontra_sign, self.kontra_t0 = -1.0, now               # im Bunten: ein Schlag lang Grauland
            if self.phase == PH_GREY and self.rng.random() < 0.3:              # kleines Zucken
                self.cut = (self.rng.uniform(-0.006, 0.006), self.rng.uniform(-0.004, 0.004))
            for c in self.creatures:                                           # Gestalten zucken selten
                if self.rng.random() < 0.12:
                    c.lunge_t0 = now
        elif now >= self.heart_next:                                           # ohne Beat: ruhiger Doppelschlag, 62/min
            self.heart_pulse = max(self.heart_pulse, 0.8)
            self.heart_next = now + (0.28 if int(now * 1.03) % 2 == 0 else 0.69)
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.4)
        self.heart_pulse = max(0.0, self.heart_pulse - dt / 0.5)
        self.cut = (self.cut[0] * max(0.0, 1.0 - dt / 0.15), self.cut[1] * max(0.0, 1.0 - dt / 0.15))
        # Drop
        if live and self.energy > 0.03 and e_fast < 0.5 * self.energy:
            self.quiet_since = self.quiet_since or now
            if now - self.quiet_since > 0.4:
                self.drop_armed = True
        else:
            self.quiet_since = None
        if self.drop_armed and beat > 0.5 and e_fast > 1.05 * self.energy and now - self.last_drop > 12.0:
            self.drop_armed = False
            self.last_drop = now
            self._drop(now)
        self.flash = max(0.0, self.flash - dt / 1.2)
        # ---- Phasen in Wellen
        pt = now - self.phase_t0
        if self.return_reset_at is None and pt >= self.phase_len:
            if self.phase == PH_SILENCE:
                self._color_return(now, self.heart, restart=True)
                log.info("Die Farbe kehrt vom Herzen zurück. Noch einmal.")
            else:
                self._set_phase(self.phase + 1, now)
                pt = 0.0
        if self.return_reset_at is not None and now >= self.return_reset_at:   # unter der Farbwelle: Zustand zurück
            self.return_reset_at = None
            self.tar = 0.0
            self.silence = 0.0
            if self.return_restart:
                self.dead = [0.0] * 7
                self.announced = [False] * 7
                self.died_before = [False] * 7
                self.grey = 0.0
                self._set_phase(PH_THIEF, now)
                pt = 0.0
            else:                                                              # Drop: Schonfrist, dann stirbt alles wieder der Reihe nach
                self.dead = [-(0.5 + 0.22 * i) for i in range(7)]
                self.announced = [False] * 7
                self.grey = -0.5
        k = min(1.0, pt / self.phase_len)
        die_rate = self.speed / DIE_SECONDS
        for i in range(7):
            if self.phase == PH_THIEF:
                target = 0.0
            elif self.phase == PH_DRAIN:
                target = 1.0 if k >= 0.04 + 0.9 * i / 7.0 else 0.0
            else:
                target = 1.0
            if target > 0.5:
                self.dead[i] = min(1.0, self.dead[i] + die_rate * dt)
            else:
                self.dead[i] = max(0.0, self.dead[i] - dt / 1.5) if self.dead[i] > 0.0 else self.dead[i]
            if self.dead[i] > 0.9 and not self.announced[i]:
                self.announced[i] = True
                self.gone_label = f"{COLOR_NAMES[i]} IST {'WIEDER ' if self.died_before[i] else ''}WEG"
                self.died_before[i] = True
                self.gone_idx = i
                self.gone_t0 = now
                log.info(self.gone_label)
                for r in self.residents:                                       # die Bewohner zucken zusammen
                    r.twitch_t0 = now + self.rng.uniform(0.0, 0.2)
                fresh = [r for r in self.residents if not r.grey]
                if fresh and self.phase == PH_DRAIN and i in (2, 4, 6):        # der Dieb klaut gezielt
                    r = self.rng.choice(fresh)
                    r.grey = True
                    self.crew_msg_at = (now + 1.3 / self.speed, f"{r.member.name} IST JETZT GRAU", r.member.color)
        if self.phase >= PH_GREY:
            self.grey = min(1.0, self.grey + dt * self.speed / GREY_SECONDS)
            self.tar = min(1.0, self.tar + dt * self.speed / TAR_SECONDS)
        else:
            self.grey = max(0.0, self.grey - dt / 1.5) if self.grey > 0.0 else self.grey
            self.tar = max(0.0, self.tar - dt / 3.0)
        sil_target = 1.0 if self.phase == PH_SILENCE else 0.0
        self.silence += (sil_target - self.silence) * min(1.0, dt * self.speed / 2.5)
        dead_c = [min(1.0, max(0.0, d)) for d in self.dead]
        grey_c = min(1.0, max(0.0, self.grey))
        gloom = min(1.0, 0.55 * sum(dead_c) / 7.0 + 0.45 * grey_c)
        viv_target = (1.0 - sum(dead_c) / 7.0) * (1.0 - grey_c)
        self.vivid += (viv_target - self.vivid) * min(1.0, dt / (0.35 if viv_target > self.vivid else 1.0))
        ka = now - self.kontra_t0
        self.kontra = self.kontra_sign * (1.0 if ka < KONTRA_HOLD else max(0.0, 1.0 - (ka - KONTRA_HOLD) / KONTRA_FALL))
        if self.th_vis > 0.3 and not self.th_seen and self.phase == PH_THIEF:
            self.th_seen = True
            self.th_seen_t0 = now
        # ---- alle Farben kurz zurück (Kanone, Bombe) klingt ab
        if now > self.restore_hold:
            self.restore = max(0.0, self.restore - dt / self.restore_fall)
        # ---- Kleckse
        self.splats = [s for s in self.splats if now - s.t0 < SPLAT_LIFE]
        # ---- unter der Decke
        if self.blanket_on and now - self.blanket_t0 > BLANKET_MAX / self.speed:
            self.toggle_blanket()
        self.blanket += ((1.0 if self.blanket_on else 0.0) - self.blanket) * min(1.0, dt / 0.7)
        lamp = (0.5 + 0.3 * math.sin(t * 0.43) + 0.08 * math.sin(t * 1.31), 0.5 + 0.2 * math.sin(t * 0.61 + 1.0) + 0.06 * math.cos(t * 1.7),
                0.17 + 0.02 * math.sin(t * 2.3) + 0.03 * self.beat_pulse)
        # ---- graue Gestalten
        self.creatures = [c for c in self.creatures if not c.gone(now)]
        for c in self.creatures:
            if now - c.t0 > c.life / self.speed or self.phase in (PH_THIEF, PH_DRAIN):
                c.leave(now)
        if self.phase == PH_GREY and grey_c > 0.35 and now >= self.next_spawn and len(self.creatures) < N_CRE \
                and now - self.return_t0 > 6.0 / self.speed:
            used = [c.cell for c in self.creatures]
            cell = self.rng.choice([c for c in range(N_CELLS) if c not in used])
            for _ in range(8):                                                 # Platz mit Abstand zum Dieb und zu den anderen
                x = self.rng.uniform(0.1, 0.9)
                if abs(x - self.th_x) > 0.16 and all(abs(x - c.x) > 0.14 for c in self.creatures):
                    break
            self.creatures.append(Creature(self.rng, now, cell, x))
            self.next_spawn = now + self.rng.uniform(3.0, 6.0) / self.speed
        # ---- der Dieb und sein Trichter
        self._thief_tick(now, dt)
        # ---- die Crew: Dorfbewohner, Vermisstenzettel, Einblendungen
        self._residents_tick(now, dt, on_beat, live)
        self._posters_tick(now, grey_c)
        if self.crew_msg_at is not None and now >= self.crew_msg_at[0]:
            self._crew_say(now, self.crew_msg_at[1], self.crew_msg_at[2], fade=True)
            self.crew_msg_at = None
        if self.crew_help_at is not None and now >= self.crew_help_at:
            self.crew_help_at = None
            greyed = [r for r in self.residents if r.grey]
            who = self.rng.choice(greyed).member if greyed else (self.rng.choice(self.residents).member if self.residents
                                                                 else (self.crew.pick(self.rng) if self.crew else None))
            if who is not None and (self.phase != PH_THIEF or greyed):
                for r in self.residents:
                    if r.member is who:
                        r.grey = False
                self._crew_say(now, f"{who.name} HAT SEINE FARBE WIEDER", who.color)
        th_h = self.thief_size * self.th_scale
        aspect = 16.0 / 9.0
        mirror = self._thief_mirror()
        off = self.funnel_up if self.th_cell == T_UP else self.funnel_front
        ox = off[0] * (-1.0 if mirror else 1.0) * (th_h / 3.0) / aspect         # Zellbreite = 2/3 der Höhe
        fx, fy = self.th_x + ox, self.thief_y + off[1] * th_h
        self.funnel = (self.funnel[0] + (fx - self.funnel[0]) * min(1.0, dt / 0.4), self.funnel[1] + (fy - self.funnel[1]) * min(1.0, dt / 0.4))
        # ---- Flüstern
        if now >= self.next_whisper and self.phase != PH_SILENCE and self.th_vis > 0.5:
            self.whisper = self.rng.choice([w for w in WHISPERS if w != self.whisper])
            self.whisper_t0 = now
            self.whisper_pos = (min(0.8, max(0.2, self.th_x + (0.22 if self.th_x < 0.5 else -0.22))), self.rng.uniform(0.62, 0.8))
            self.next_whisper = now + self.rng.uniform(7.0, 12.0) / max(1.0, self.speed * 0.6)
        elif now >= self.next_whisper and self.phase == PH_SILENCE:
            self.whisper = self.rng.choice(SILENCE_LINES)
            self.whisper_t0 = now
            self.whisper_pos = (self.heart[0], min(0.9, self.heart[1] + 0.22))
            self.next_whisper = now + 30.0
        # ---- von selbst: Eimer, Kanone, Einhorn (nur bei Musik und wenn niemand drückt)
        if now >= self.auto_at:
            if live and self.energy > 0.15 and now - self.last_input > 12.0 and self.phase in (PH_DRAIN, PH_GREY) \
                    and self.return_reset_at is None:
                pick = self.rng.choice(("left", "right", "left", "right", "cannon", "help"))
                {"left": lambda: self.bucket("left", auto=True), "right": lambda: self.bucket("right", auto=True),
                 "cannon": lambda: self.cannon(auto=True), "help": lambda: self.call_help(auto=True)}[pick]()
                self.auto_at = now + self.rng.uniform(*AUTO_EVENT)
            else:
                self.auto_at = now + 4.0
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async(self._phase_profile())
        acts = {"left": lambda: self.bucket("left"), "right": lambda: self.bucket("right"), "up": self.cannon,
                "down": self.toggle_blanket, "enter": self.call_help, "space": self.confetti, "drop": lambda: self._drop(now)}
        if self.test_keys and now >= self.test_at:                             # KITT_GREYLAND_TEST=left,up,...
            for key in self.test_keys:
                acts.get(key, lambda: None)()
            self.test_keys = []
        if self.demo and now >= self.demo_next:
            order = ("left", "right", "up", "enter", "space", "left", "down", "drop", "right")
            pick = order[self.demo_i % len(order)]
            self.demo_i += 1
            if self.blanket_on:
                pick = "down"
            acts[pick]()
            self.demo_next = now + (2.5 if self.blanket_on else 4.0)
        # ---- LED-Zustand
        sat = max(self.restore, (1.0 - sum(dead_c) / 7.0) * (1.0 - 0.85 * grey_c))
        if now - self.return_t0 < RETURN_SECONDS:
            sat = 1.0
        sat = max(sat, self.kontra) * (1.0 - max(0.0, -self.kontra))
        self.sat = sat
        self.flow = (self.flow + dt * (0.008 + 0.03 * self.energy) * (0.2 + 0.8 * sat)) % 1000.0
        # ---- Uniforms
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        ret_age = now - self.return_t0
        hero_age = now - self.hero_t0
        cannon_age = now - self.cannon_t0
        bomb_age = now - self.bomb_t0
        hero_frame = float(int(hero_age * 13.0) % 8)
        cell_mix = min(1.0, (now - self.th_cell_t0) / 0.35)
        out = {
            "uSceneSize": size(self.scene), "uDeadSize": size(self.dead_tex), "uThiefSize": size(self.thief_tex),
            "uCreSize": size(self.cre_tex), "uHeroSize": size(self.hero_tex), "uBitsSize": size(self.bits_tex),
            "uDeadOK": 1.0 if self.dead_tex is not None else 0.0, "uSeed": self.seed, "uPhase": float(self.phase), "uPhaseK": k,
            "uDead0": tuple(dead_c[:4]), "uDead1": (dead_c[4], dead_c[5], dead_c[6], 0.0),
            "uGrey": grey_c, "uTar": self.tar, "uSilence": self.silence, "uGloom": gloom, "uSuck": self.suck,
            "uFunnel": (self.funnel[0], self.funnel[1], self.th_vis, 0.0),
            "uThief": (self.th_x, self.thief_y, th_h, float(self.th_cell)),
            "uThiefP": (self.th_vis, float(self.th_prev), cell_mix, 1.0 if mirror else 0.0),
            "uCannonT": cannon_age if cannon_age < CANNON_SECONDS else -1.0, "uRestore": self.restore,
            "uBlanket": self.blanket, "uLamp": lamp,
            "uHero": (hero_age if hero_age < HERO_SECONDS else -1.0, self.hero_y, hero_frame, HERO_RUN),
            "uBomb": (bomb_age if bomb_age < BOMB_SECONDS else -1.0, self.bomb[0], self.bomb[1], self.bomb[2]),
            "uReturn": (ret_age if ret_age < RETURN_SECONDS else -1.0, self.return_pos[0], self.return_pos[1], 1.0),
            "uHeart": (self.heart[0], self.heart[1], self.heart_pulse),
            "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy, "uLive": self.live_s,
            "uBeatPulse": self.beat_pulse, "uFlash": self.flash, "uCut": self.cut,
            "uVivid": self.vivid, "uKontra": self.kontra, "uStripe": self.stripe % 7.0,
        }
        for i in range(N_CRE):
            if i < len(self.creatures):
                c = self.creatures[i]
                lk = min(1.0, (now - c.lunge_t0) / 0.8)
                out[f"uCre{i}"] = (c.x, c.y, c.size, float(c.cell))
                out[f"uCreP{i}"] = (c.fade(now), (1.0 - lk) * (1.0 - lk), c.seed, 1.0 if c.mirror else 0.0)
            else:
                out[f"uCre{i}"] = (0.0, 0.0, 0.0, -1.0)
                out[f"uCreP{i}"] = (0.0, 0.0, 0.0, 0.0)
        out["uCrewBodySize"], out["uCrewHeadSize"] = size(self.crew.body), size(self.crew.heads)
        out["uCrewRows"] = float(self.crew.rows) if self.crew else 0.0
        box = [9.0, 9.0, -9.0, -9.0]
        for i in range(N_RES):
            if i < len(self.residents):
                r = self.residents[i]
                jk = (now - r.jump_t0) / RES_JUMP
                jump = r.jump_h * math.sin(math.pi * jk) if 0.0 <= jk < 1.0 else 0.0
                tk = now - r.twitch_t0
                x = r.x0 + r.dx + (0.006 * math.sin(tk * 70.0) * (1.0 - tk / 0.5) if 0.0 <= tk < 0.5 else 0.0)
                hgt = r.size * (1.0 - 0.07 * r.lean)
                out[f"uRes{i}"] = (x, r.y, hgt, float(r.member.body(r.cell_col)))
                out[f"uResP{i}"] = (1.0, jump, r.lean, 1.0 if r.mirror else 0.0)
                hw = hgt / 3.0 / aspect + 0.01
                box = [min(box[0], x - hw), min(box[1], r.y - 0.01), max(box[2], x + hw), max(box[3], r.y + hgt + jump + 0.01)]
            else:
                out[f"uRes{i}"] = (0.0, 0.0, 0.0, -1.0)
                out[f"uResP{i}"] = (0.0, 0.0, 0.0, 0.0)
        out["uResBox"] = tuple(box)
        for i in range(N_POST):
            po = self.posters[i] if i < len(self.posters) else None
            if po is not None:
                px, py, vis, tilt = po.state(now)
                out[f"uPost{i}"] = (px, py, self.post_size, float(po.member.head(crewlib.H_SHOCK)))
                out[f"uPostP{i}"] = (vis, tilt, po.seed, 0.0)
            else:
                out[f"uPost{i}"] = (0.0, 0.0, 0.0, -1.0)
                out[f"uPostP{i}"] = (0.0, 0.0, 0.0, 0.0)
        for i in range(N_SPLAT):
            if i < len(self.splats):
                s = self.splats[i]
                rgb = PAINTS[s.paint][1]
                out[f"uSplat{i}"] = (s.x, s.y, s.r, now - s.t0)
                out[f"uSplatC{i}"] = (rgb[0], rgb[1], rgb[2], s.seed)
            else:
                out[f"uSplat{i}"] = (0.0, 0.0, 0.0, 99.0)
                out[f"uSplatC{i}"] = (0.0, 0.0, 0.0, 0.0)
        return out

    def led_state(self) -> dict:
        """Zustand für das LED-Programm "candy": Sättigung, tote Farben (Rot zuerst), Herzschlag in der Stille, dazu der
        Kontrast: `vivid` = knallbunt (heller), `murk` = dunkel mit weißem Nebel (folgt dem Gegenschlag im Takt)."""
        sat = float(getattr(self, "sat", 1.0))
        murk = min(1.0, max(0.0, self.grey)) * (1.0 - max(0.0, self.kontra)) * (1.0 - self.restore)
        murk = max(murk, max(0.0, -self.kontra))
        if time.monotonic() - self.return_t0 < RETURN_SECONDS:
            murk = 0.0
        return {"flow": self.flow, "sat": sat, "grey": [min(1.0, max(0.0, d)) for d in self.dead],
                "vivid": self.vivid * (1.0 - murk), "murk": murk,
                "level": 1.0 - 0.75 * self.silence - 0.5 * self.blanket * (1.0 - self.silence),
                "sparkle": self.high_s * sat, "burst_t0": self.return_t0,
                "heart": self.heart_pulse if self.phase == PH_SILENCE else 0.0, "phase": self.phase}

    def overlays(self, t: float):
        now = time.monotonic()
        pt = now - self.phase_t0
        out = []
        dead_c = [min(1.0, max(0.0, d)) for d in self.dead]
        farbe = int(round(100.0 * max(self.restore, (1.0 - sum(dead_c) / 7.0) * (1.0 - 0.9 * min(1.0, max(0.0, self.grey))))))
        if now - self.return_t0 < RETURN_SECONDS:
            farbe = 100
        g = int(110 + 1.3 * farbe)
        col = (255, int(120 + 1.1 * farbe), int(150 + 0.9 * farbe)) if farbe > 60 else (g, g, min(255, g + 12))
        out.append((f"FARBE  {farbe} %", 0.026, 0.11, 0.95, col, 0.85))
        out.append((f"WELLE {self.wave + 1}   {PHASE_NAMES[self.phase]}", 0.016, 0.86, 0.95, (200, 200, 210), 0.6))
        if self.blanket > 0.5:
            out.append(("UNTER DER DECKE. HIER FINDET ER DICH NICHT. VIELLEICHT.", 0.024, 0.5, 0.08, (190, 180, 150), 0.6 + 0.2 * math.sin(t * 1.5)))
            return out
        if self.phase == PH_THIEF and pt < 4.0 and now - self.return_t0 > 3.5:
            a = min(1.0, pt / 0.6) * min(1.0, (4.0 - pt) / 1.2)
            out.append(("R E G E N B O G E N L A N D", 0.05, 0.5, 0.6, COLOR_RGB[int(t * 4.0) % 7], 0.95 * a))
        ts = now - self.th_seen_t0
        if self.phase == PH_THIEF and ts < 4.5:
            a = min(1.0, ts / 1.0) * min(1.0, (4.5 - ts) / 1.2)
            out.append(("D E R   F A R B D I E B   K O M M T", 0.042, 0.5, 0.52, (235, 235, 240), 0.9 * a * (0.8 + 0.2 * math.sin(t * 5.0))))
        if now - self.gone_t0 < 3.2:
            kk = (now - self.gone_t0) / 3.2
            c0 = COLOR_RGB[self.gone_idx]
            cc = tuple(int(c0[j] + (165 - c0[j]) * min(1.0, kk * 1.6)) for j in range(3))     # die Schrift vergraut mit
            a = min(1.0, kk * 8.0) * min(1.0, (1.0 - kk) * 3.0)
            out.append((self.gone_label.replace("", " ").strip() if len(self.gone_label) < 22 else self.gone_label,
                        0.04, 0.5, 0.5 - 0.03 * kk, cc, 0.9 * a))
        if self.phase == PH_GREY and pt < 4.5 and now - self.return_t0 > RETURN_SECONDS:
            a = min(1.0, pt / 1.5) * min(1.0, (4.5 - pt) / 1.5)
            out.append(("G R A U L A N D", 0.06, 0.5, 0.64, (245, 245, 250), 0.9 * a))
        for po in self.posters:                                                # Schrift auf den Vermisstenzetteln
            if po is None:
                continue
            px, py, vis, _tilt = po.state(now)
            if po.exit_t0 >= 0 or vis < 0.5:
                continue
            a = (vis - 0.5) * 2.0 * (1.0 - 0.75 * self.silence)
            hh = self.post_size * 0.5
            ink = (150, 30, 40) if self.kontra > 0.3 else (38, 38, 44)
            out.append(("VERMISST", 0.02, px, py + 0.845 * hh, ink, 0.95 * a))
            out.append(("DIE FARBE VON", 0.0115, px, py - 0.6 * hh, (60, 60, 66), 0.9 * a))
            out.append((po.member.name, 0.017 if len(po.member.name) <= 10 else 0.013, px, py - 0.8 * hh, ink, 0.95 * a))
        if now - self.crew_msg_t0 < CREW_MSG_SECONDS:
            kk = (now - self.crew_msg_t0) / CREW_MSG_SECONDS
            c0 = self.crew_msg_col
            cc = tuple(int(c0[j] + (170 - c0[j]) * min(1.0, kk * 1.8)) for j in range(3)) if self.crew_msg_fade else c0
            a = min(1.0, kk * 8.0) * min(1.0, (1.0 - kk) * 3.0)
            out.append((self.crew_msg, 0.03, 0.5, 0.432, cc, 0.9 * a))
        if self.phase == PH_SILENCE:
            out.append(("S T I L L E", 0.045, 0.5, 0.82, (130, 130, 138), 0.35 + 0.15 * math.sin(t * 1.3)))
        if self.whisper and now - self.whisper_t0 < 3.4:
            kk = now - self.whisper_t0
            a = min(1.0, kk * 2.5) * min(1.0, (3.4 - kk) * 1.5)
            wc = (255, 150, 170) if self.phase == PH_SILENCE else (205, 205, 215)
            out.append((self.whisper, 0.024, self.whisper_pos[0], self.whisper_pos[1], wc, 0.75 * a * (0.8 + 0.2 * math.sin(t * 9.0))))
        if now - self.splat_t0 < 3.0:
            kk = now - self.splat_t0
            txt = f"EIN EIMER {self.splat_label}." if kk < 1.6 else f"EIN EIMER {self.splat_label}. HÄLT NICHT LANGE."
            out.append((txt, 0.026, 0.5, 0.1, tuple(int(255 * v) for v in PAINTS[self.last_paint][1]), min(1.0, (3.0 - kk) * 2.0) * 0.9))
        if 0.0 <= now - self.cannon_t0 < 3.0:
            out.append(("R E G E N B O G E N K A N O N E", 0.034, 0.5, 0.16, (255, 220, 120), min(1.0, (3.0 - (now - self.cannon_t0)) / 0.8) * 0.9))
        if 0.0 <= now - self.hero_t0 < 5.0:
            out.append(("DAS EINHORN KOMMT. ES MALT IM LAUFEN.", 0.026, 0.5, 0.06, (255, 190, 230), 0.85 * min(1.0, (5.0 - (now - self.hero_t0)) / 1.0)))
        if 0.0 <= now - self.bomb_t0 < 1.6:
            out.append(("K O N F E T T I !", 0.05, 0.5, 0.74, (255, 240, 140), 1.0 - (now - self.bomb_t0) / 1.6))
        if 0.3 < now - self.return_t0 < 3.5:
            kk = now - self.return_t0
            txt = "DIE FARBEN SIND ZURÜCK. NOCH EINMAL." if self.return_restart or self.phase == PH_THIEF else "DIE FARBEN SIND ZURÜCK. ER AUCH GLEICH."
            out.append((txt, 0.032, 0.5, 0.3, (255, 235, 250), min(1.0, (kk - 0.3) * 2.0) * min(1.0, (3.5 - kk) * 1.5) * 0.9))
        return out
