"""Krampusnacht (Taste 7 im Thema WEIHNACHTEN, Gegenstück zum Systemfehler / zu Grauland).

Der härteste Kontrast des Themas, im Wechsel: erst HEILIGABEND im festlichsten Weihnachtsdorf (assets/xmas/krampus_scene.png:
wärmer und goldener als das Bild, Lichterketten laufen als Lauflicht im Takt, Fenster glühen mit dem Bass, Schnee glitzert mit
den Höhen, es schneit sanft), dann kommt der KRAMPUS (krampus_fig.png, 4x2 à 256x384: 0 steht, 1 schleicht links, 2 schleicht
rechts, 3 greift nach oben und löscht ein Licht, 4 zeigt auf den Betrachter, 5 beugt sich vor und grinst, 6 erschrocken,
7 rennt weg) und knipst Weihnachten aus, in Wellen:
  HEILIGABEND          das Dorf strahlt (uVivid); erst nach KRAMPUS_AFTER der Phase schleicht der Krampus vom Rand herein,
                       goldene Lichtfunken ziehen als Ströme aus dem Bild in seinen Korb (uBasket, uSuck)
  LICHT UM LICHT       oben stehen sieben Kerzen, jede über ihrem Streifen des Dorfs. Der Krampus geht von Streifen zu Streifen,
                       greift hinauf und löscht eine nach der anderen (uOut0/uOut1 je Kerzenplatz, Rauchfähnchen): ihr Streifen
                       fällt von oben her ins dunkle Bild (krampus_dark.png), die übrigen strahlen daneben weiter. Reihenfolge
                       im Zickzack (`order`), so stehen helle und finstere Streifen nebeneinander. "DIE DRITTE KERZE IST AUS"
  KRAMPUSNACHT         das dunkle Bild, eiskalt (uNight): Schneesturm in schrägen Streifen mit Böen, blauschwarze Kurve, rote
                       Augenpaare blinzeln in den dunklen Ecken, Atemwolken, rostige Ketten mit Schellen wachsen von oben herab
                       (uChains) und rasseln zum Bass (uRattle: Bildzittern, Vignette pumpt), bis zu vier Gestalten
                       (krampus_creatures.png, 4x3 à 256), der Krampus beugt sich vor
  STILLE NACHT         fast schwarz (uSilence), nur EINE Kerze flackert (uCandle) mit dem Bass
Danach kehrt das Licht als warme Welle von der Kerze aus zurück (uReturn), alle Lichter gehen an, der Krampus erschrickt und
rennt, und alles beginnt neu. Die Längen jeder Welle sind zufällig gestreckt (PHASE_STRETCH); KITT_KRAMPUS_PHASE=0..3 = Startphase.
Gegenschlag im Takt (uKontra, jeder 8. Beat, bei viel Energie jeder 4.): in der Krampusnacht blitzt einen Schlag lang der ganze
Lichterglanz auf, im Hellen (sobald der Krampus da ist) zuckt einen Schlag lang die Finsternis durchs Bild.
Drop = alle Lichter gehen mit einem Schlag wieder an (Lichtwelle von der Mitte, der Krampus erschrickt und rennt weg), danach
verlöschen sie erneut, Kerze um Kerze.
Knüppel links/rechts = Laterne werfen: ein warmer Lichtfleck mit weichem, flackerndem Rand bringt dort für einige Sekunden das
helle Dorf zurück (bis zu vier). Oben = alle Glocken läuten (goldene Lichtwellen vom Kirchturm `tower`, kurz alles hell).
Unten = Decke über den Kopf (dunkel, nur ein wandernder Taschenlampenkreis; nochmal = zurück). Startknopf = der Schlitten kommt
(assets/xmas/hero_sleigh.png, 8x1 à 256, fegt quer durchs Bild und zieht eine breite Lichtspur mit Sternenstaub, die langsam
wieder verlischt). Kippschalter AN/AUS = Wunderkerzen (Funkenregen, assets/xmas/xmas_bits.png, 8x2 à 128, Lichtstoß).
Ohne Tasten kommen Laterne, Glocken und Schlitten bei Musik gelegentlich von selbst (AUTO_EVENT).
Die Crew (visualizers/engine/crew.py, `load("xmas")`): bis zu drei von Marcs Kumpels wohnen im Dorf (`Resident`, Plätze
`crew_spots`), jubeln am Heiligabend im Beat, erstarren, wenn der Krampus kommt, zucken, wenn eine Kerze ausgeht, ducken sich in
der Krampusnacht (mit Atemwolke), sind in der Stillen Nacht nur Silhouetten und jubeln, wenn das Licht zurückkehrt. In der
Krampusnacht hängt DIE LISTE DES KRAMPUS (`Poster`, Plätze `list_spots`): Zettel "WAR NICHT ARTIG / <NAME>" mit dem erschrockenen
Kopf, alle LIST_EVERY s ein anderes Mitglied; beim Licht-Gegenschlag lacht das Foto, kehrt das Licht zurück, fliegen die Zettel
davon. Einblendungen "<NAME> STEHT AUF DER LISTE" und nach dem Schlitten "<NAME> WAR DOCH ARTIG".
Unheimlich, aber nie brutal: Trickfilm-Grusel. LED-Board: led_state() für das Programm "xmas" (out, dark, vivid, candle).
Test: python -m visualizers.engine krampus --test-signal --demo   (KITT_KRAMPUS_TEST=left,up,enter löst Tasten nach
KITT_KRAMPUS_AT = 1,5 s aus)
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

log = logging.getLogger("krampus")

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "xmas"
PH_EVE, PH_SNUFF, PH_NIGHT, PH_SILENCE = 0, 1, 2, 3
PHASE_LEN = {PH_EVE: 26.0, PH_SNUFF: 20.0, PH_NIGHT: 30.0, PH_SILENCE: 8.0}
PHASE_STRETCH = (0.75, 1.35)          # jede Phase je Welle zufällig gestreckt
PHASE_NAMES = {PH_EVE: "HEILIGABEND", PH_SNUFF: "LICHT UM LICHT", PH_NIGHT: "KRAMPUSNACHT", PH_SILENCE: "STILLE NACHT"}
ORDINALS = ["ERSTE", "ZWEITE", "DRITTE", "VIERTE", "FÜNFTE", "SECHSTE", "LETZTE"]
N_CANDLES = 7
OUT_SECONDS = 2.4                     # so lange verlischt eine Kerze (ihr Streifen fällt ins Dunkle)
NIGHT_SECONDS = 3.5                   # so schnell zieht die Krampusnacht auf (Sturm, Kälte, Augen)
CHAIN_SECONDS = 16.0                  # die Ketten wachsen von oben herab
KRAMPUS_AFTER = 0.45                  # Anteil des Heiligabends, nach dem der Krampus erst erscheint
KONTRA_HOLD = 0.12                    # Gegenschlag im Takt: so lange voll ...
KONTRA_FALL = 0.26                    # ... und so lange klingt er ab (Lichtblitz in der Nacht, Finsternis im Hellen)
KONTRA_BEATS = (8, 4)                 # jeder 8. Beat, bei viel Energie jeder 4.
KONTRA_WILD = 0.5
RETURN_SECONDS = 2.4                  # Lichtwelle der Rückkehr (Shader), Zustand wird bei RETURN_RESET zurückgesetzt
RETURN_RESET = 1.6
N_CRE = 4
N_CELLS = 12
N_LAN = 4
LANTERN_FLY = 0.45                    # Flugzeit der Laterne
LANTERN_LIFE = 8.0                    # danach ist sie ausgebrannt
SLEIGH_RUN = 3.2                      # s, die der Schlitten durchs Bild braucht
SLEIGH_TRAIL = 9.0                    # so lange bleibt die Lichtspur
SLEIGH_SECONDS = SLEIGH_RUN + SLEIGH_TRAIL
BELLS_SECONDS = 5.0
SPARK_SECONDS = 3.4
BLANKET_MAX = 30.0                    # unter der Decke bleibt man höchstens so lange
AUTO_EVENT = (16.0, 34.0)             # Laterne / Glocken / Schlitten von selbst (nur bei Musik, 12 s nach der letzten Taste)
KR_SPEED = 0.035                      # Bildbreiten je Sekunde (schleichen)
KR_STRIDE = 0.3                       # so schnell höchstens, wenn die nächste Kerze wartet
KR_FLEE = 3.5                         # s Flucht nach dem Schreck
RATTLE_SECONDS = 0.32                 # ein Kettenrasseln (Bildzittern)
K_STAND, K_LEFT, K_RIGHT, K_UP, K_POINT, K_LEAN, K_SCARED, K_RUN = range(8)
N_RES = 3                             # Dorfbewohner aus der Crew
N_POST = 2                            # Zettel der Liste gleichzeitig
RES_SPOTS = ((0.34, 0.08), (0.5, 0.1), (0.66, 0.08))    # x, Fußlinie (y von unten); [scenes.krampus] crew_spots
POST_SPOTS = ((0.2, 0.6), (0.8, 0.56))                   # Mitte der Zettel; [scenes.krampus] list_spots
GARLANDS = ((-0.02, 0.71, 0.52, 0.63, 0.07), (0.48, 0.63, 1.02, 0.72, 0.07), (0.1, 0.5, 0.9, 0.52, 0.055))   # x0, y0, x1, y1, Durchhang
RES_JUMP = 0.36                       # s je Hüpfer
RES_DODGE = 0.14                      # so viel Abstand halten die Bewohner zum Krampus (Bildbreiten)
LIST_EVERY = 8.0                      # s bis der nächste Zettel ein anderes Mitglied zeigt
POSTER_IN, POSTER_OUT = 0.6, 1.3      # Zettel klatscht an / fliegt davon
CREW_MSG_SECONDS = 3.4
VERDICTS = ["RUTE", "KOHLE", "KEIN NACHTISCH", "SOCKEN", "ABWASCH", "BLOCKFLÖTE"]
WHISPERS = [
    "ER HAT EINE LISTE.", "WER WAR NICHT ARTIG?", "DAS WAR KEINE GLOCKE. DAS WAR EINE KETTE.",
    "ICH LÖSCHE NUR, WAS IHR BRENNEN LASST.", "SIEBEN KERZEN. DAS GEHT SCHNELL.", "DER KORB IST FÜR DIE LICHTER. VORERST.",
    "STILLE NACHT. DAS LÄSST SICH EINRICHTEN.", "ARTIG IST EIN DEHNBARER BEGRIFF. NICHT BEI MIR.",
    "DIE RUTE IST NUR DEKORATION. MEISTENS.", "ICH KOMME JEDES JAHR. IHR VERGESST ES NUR.",
    "PSST. DER NIKOLAUS HAT HEUTE FREI.", "EIN LICHT WENIGER. MERKT DOCH KEINER.", "IHR HABT GESUNGEN. ICH HABE ES GEHÖRT.",
]
SILENCE_LINES = ["EINE BRENNT NOCH.", "DIE HAT ER ÜBERSEHEN.", "HORCH. KEINE KETTE."]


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


def _spots(value, default) -> tuple:
    try:
        out = tuple((float(v[0]), float(v[1])) for v in value)
        if out:
            return out
    except (TypeError, ValueError, IndexError):
        pass
    return default


def _garlands(value) -> list[tuple]:
    """Bis zu drei Lichterketten (x0, y0, x1, y1, Durchhang) aus der Konfiguration, sonst der Standard."""
    try:
        out = [tuple(float(x) for x in v[:5]) for v in value]
        if out and all(len(g) == 5 for g in out):
            return out[:3]
    except (TypeError, ValueError, IndexError):
        pass
    return [tuple(g) for g in GARLANDS]


class Creature:
    """Eine Gestalt der Krampusnacht steht herum und schaut; taucht aus dem Schneetreiben auf und zerstiebt wieder."""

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


class Lantern:
    """Eine geworfene Laterne: fliegt LANTERN_FLY s, steht, leuchtet einen Fleck des Dorfs hell und brennt aus."""

    def __init__(self, rng: random.Random, now: float, side: float):
        self.x = 0.5 + side * rng.uniform(0.14, 0.38)
        self.y = rng.uniform(0.28, 0.6)
        self.r = rng.uniform(0.2, 0.28)
        self.t0 = now + LANTERN_FLY
        self.seed = rng.uniform(1.0, 90.0)
        self.side = side


class Resident:
    """Ein Crew-Mitglied wohnt im Dorf: jubelt, erstarrt, zuckt, duckt sich (Licht und Dunkel macht der Shader)."""

    def __init__(self, rng: random.Random, member, spot: tuple[float, float], size: float):
        self.member = member
        self.x0, self.y = spot
        self.dx = 0.0                                      # weicht dem Krampus aus
        self.size = size * rng.uniform(0.94, 1.06)
        self.mirror = self.x0 > 0.5 if abs(self.x0 - 0.5) > 0.05 else rng.random() < 0.5   # schaut zur Dorfmitte
        self.cell_col = crewlib.B_WAVE
        self.jump_t0 = -10.0
        self.jump_h = 0.0
        self.twitch_t0 = -10.0
        self.lean = 0.0
        self.listed = False                                # schon als "steht auf der Liste" gemeldet


class Poster:
    """Ein Zettel von der Liste des Krampus: klatscht an die Wand, flattert im Sturm, fliegt mit dem Licht davon."""

    def __init__(self, rng: random.Random, now: float, member, spot: tuple[float, float]):
        self.member = member
        self.x, self.y = spot
        self.t0 = now
        self.exit_t0 = -1.0
        self.tilt = rng.uniform(0.04, 0.1) * rng.choice((-1.0, 1.0))
        self.seed = rng.uniform(1.0, 60.0)
        self.side = -1.0 if self.x < 0.5 else 1.0
        self.verdict = rng.choice(VERDICTS)

    def state(self, now: float) -> tuple[float, float, float, float]:
        """x, y, Sichtbarkeit, Neigung."""
        k_in = min(1.0, (now - self.t0) / POSTER_IN)
        x, y, vis, tilt = self.x, self.y + 0.06 * (1.0 - k_in) ** 2, k_in, self.tilt * (2.0 - k_in)
        if self.exit_t0 >= 0:
            k = min(1.0, max(0.0, now - self.exit_t0) / POSTER_OUT)
            x += self.side * 0.3 * k * k
            y += 0.28 * k - 0.1 * k * k
            tilt += self.side * 2.6 * k
            vis *= 1.0 - k * k
        return x, y, vis, tilt

    def gone(self, now: float) -> bool:
        return self.exit_t0 >= 0 and now - self.exit_t0 > POSTER_OUT


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        self.scene = _load_rgba(ASSETS / "krampus_scene.png")
        self.dark_tex = _load_rgba(ASSETS / "krampus_dark.png")
        self.fig_tex = _load_rgba(ASSETS / "krampus_fig.png")
        self.cre_tex = _load_rgba(ASSETS / "krampus_creatures.png")
        self.sleigh_tex = _load_rgba(ASSETS / "hero_sleigh.png")
        self.bits_tex = _load_rgba(ASSETS / "xmas_bits.png")
        self.candle = _pair(scene_cfg.get("candle"), (0.5, 0.3))                # Fuß der einen Kerze der Stillen Nacht, y von unten
        self.candle_size = float(scene_cfg.get("candle_size", 0.17))            # ihre Höhe samt Flamme (Bildhöhen)
        self.candles_y = float(scene_cfg.get("candles_y", 0.865))               # Fußlinie der sieben Kerzen oben
        self.candles_size = float(scene_cfg.get("candles_size", 0.105))         # Höhe einer der sieben samt Flamme
        self.tower = _pair(scene_cfg.get("tower"), (0.62, 0.74))                # Glockenstube des Kirchturms
        self.garlands = _garlands(scene_cfg.get("garlands"))                    # Lichterketten: x0, y0, x1, y1, Durchhang
        self.fig_size = float(scene_cfg.get("fig_size", 0.6))                   # Höhe des Krampus in Bildhöhen
        self.fig_y = float(scene_cfg.get("fig_y", 0.06))                        # Fußpunkt
        self.basket_up = _pair(scene_cfg.get("basket_up"), (-0.5, 0.62))        # Korb in Zelle 3 (x -1..1, y 0..1 der Zelle)
        self.basket_point = _pair(scene_cfg.get("basket_point"), (-0.5, 0.6))   # Korb in Zelle 4
        self.mouth = _pair(scene_cfg.get("mouth"), (0.12, 0.8))                 # Maul des Krampus (Atemwolke), Zelle 0/5
        self.run_right = bool(scene_cfg.get("run_right", True))                 # Zelle 7 rennt nach rechts (sonst nach links)
        self.sleigh_y = float(scene_cfg.get("sleigh_y", 0.55))                  # Flughöhe des Schlittens (Bildmitte der Bahn)
        self.sleigh_size = float(scene_cfg.get("sleigh_size", 0.3))             # Höhe der Schlitten-Zelle in Bildhöhen
        # die Crew: Dorfbewohner und die Liste des Krampus (nur wenn die Bögen da sind)
        self.crew = crewlib.load("xmas")
        self.res_spots = _spots(scene_cfg.get("crew_spots"), RES_SPOTS)[:N_RES]
        self.res_size = float(scene_cfg.get("crew_size", 0.34))                 # Höhe eines Bewohners in Bildhöhen
        self.post_spots = _spots(scene_cfg.get("list_spots"), POST_SPOTS)[:N_POST]
        self.post_size = float(scene_cfg.get("list_size", 0.3))                 # Höhe eines Zettels in Bildhöhen
        self.residents: list[Resident] = []
        self.posters: list[Poster | None] = [None] * len(self.post_spots)
        self.poster_next = 0.0
        self.poster_n = 0
        self.poster_recent: list[int] = []
        self.crew_msg = ""
        self.crew_msg_col = (255, 255, 255)
        self.crew_msg_t0 = -10.0
        self.crew_msg_fade = False                                              # Schrift erkaltet mit ("STEHT AUF DER LISTE")
        self.crew_help_at: float | None = None
        self.crew_msg_at: tuple | None = None                                   # (Zeit, Text, Farbe) folgt der Kerzenmeldung
        self.speed = 3.5 if demo else 1.0                                       # Demo läuft schneller durch die Wellen
        self.seed = self.rng.uniform(1.0, 100.0)
        now = time.monotonic()
        self.last = now
        self.wave = 0
        self.phase = PH_EVE
        self.phase_t0 = now
        self.phase_len = PHASE_LEN[PH_EVE]
        self.out = [0.0] * N_CANDLES                                            # je Kerze in Löschfolge (negativ = Schonfrist)
        self.order = [0, 2, 4, 6, 5, 3, 1]                                      # Löschfolge -> Kerzenplatz (0 links .. 6 rechts)
        self.announced = [False] * N_CANDLES
        self.out_before = [False] * N_CANDLES
        self.gone_label = ""
        self.gone_t0 = -10.0
        self.night = 0.0
        self.chains = 0.0
        self.silence = 0.0
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.beat_pulse = 0.0
        self.last_beat = 0.0
        self.flick = 0.0                                                        # die eine Kerze flackert mit dem Bass
        self.flick_next = now
        self.rattle_t0 = -10.0
        self.cut = (0.0, 0.0)
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.flash = 0.0
        self.return_t0 = -10.0
        self.return_pos = (0.5, 0.5)
        self.return_reset_at: float | None = None
        self.return_restart = False
        self.restore = 0.0                                                      # alle Lichter kurz zurück (Glocken, Wunderkerzen)
        self.restore_hold = now
        self.restore_fall = 4.0
        self.lanterns: list[Lantern] = []
        self.lantern_t0 = -10.0
        self.bells_t0 = -10.0
        self.blanket_on = False
        self.blanket = 0.0
        self.blanket_t0 = now
        self.sleigh_t0 = -100.0
        self.spark_t0 = -10.0
        self.spark = (0.5, 0.5, 0.0)
        self.creatures: list[Creature] = []
        self.next_spawn = now
        # der Krampus
        self.kr_side = self.rng.choice((-1.0, 1.0))
        self.kr_x = 0.5 + self.kr_side * 0.6
        self.kr_x_target = self.kr_x
        self.kr_vis = 0.0
        self.kr_cell = K_STAND
        self.kr_prev = K_STAND
        self.kr_cell_t0 = now
        self.kr_pose_next = now
        self.kr_flee_t0 = -100.0
        self.kr_scale = 1.0
        self.suck = 0.0
        self.basket = (0.5, 0.5)
        self.whisper = ""
        self.whisper_t0 = -10.0
        self.whisper_pos = (0.5, 0.3)
        self.next_whisper = now + 8.0
        self.last_input = now - 60.0
        self.auto_at = now + self.rng.uniform(*AUTO_EVENT)
        self.flow = 0.0
        self.light = 1.0                                                        # wie hell das Dorf gerade ist (LED, Anzeige)
        self.vivid = 1.0                                                        # wie sehr der Heiligabend strahlt
        self.kontra = 0.0                                                       # Gegenschlag: > 0 Lichtblitz in der Nacht, < 0 Finsternis im Hellen
        self.kontra_t0 = -10.0
        self.kontra_sign = 0.0
        self.beat_n = 0
        self.stripe = 0                                                         # das Lauflicht rückt je Beat eine Birne
        self.kr_seen = False                                                    # Krampus in dieser Welle schon angekündigt
        self.kr_seen_t0 = -10.0
        self.led_back_at: float | None = None
        self.demo_next = now + 2.0
        self.demo_i = 0
        self.test_keys = [k.strip() for k in os.environ.get("KITT_KRAMPUS_TEST", "").split(",") if k.strip()]
        try:
            self.test_at = now + float(os.environ.get("KITT_KRAMPUS_AT", "1.5"))
        except ValueError:
            self.test_at = now + 1.5
        start = os.environ.get("KITT_KRAMPUS_PHASE", "")
        self._cast_residents()
        self._set_phase(PH_EVE, now, first=True)
        if start.isdigit() and 0 < int(start) <= 3:                             # Startphase zum Testen: Vorzustand herstellen
            ph = int(start)
            self.kr_x = self.kr_x_target = 0.5 + self.kr_side * 0.33
            self.kr_vis = 1.0
            if ph >= PH_NIGHT:
                self.out = [1.0] * N_CANDLES
                self.announced = [True] * N_CANDLES
            if ph == PH_SILENCE:
                self.night, self.chains = 1.0, 1.0
            self._set_phase(ph, now, first=True)
        log.info("Krampusnacht: Szene %s, dunkles Bild %s, Krampus %s, Gestalten %s, Schlitten %s, Kleinkram %s, Crew %s",
                 *("ok" if a is not None else "fehlt" for a in (self.scene, self.dark_tex, self.fig_tex, self.cre_tex,
                                                                 self.sleigh_tex, self.bits_tex)),
                 ", ".join(r.member.name for r in self.residents) or ("nur Liste" if self.crew else "keine"))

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
        party = returning or self.restore > 0.5 or self.kontra > 0.3            # das Licht ist (kurz) zurück: Jubel
        calm = self.phase == PH_EVE and self.kr_vis < 0.3 and now - self.kr_flee_t0 > KR_FLEE
        duck = self.phase >= PH_NIGHT and not party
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
                r.cell_col = crewlib.B_WAVE                                    # der Krampus ist da: starr
            r.lean += ((1.0 if duck else 0.0) - r.lean) * min(1.0, dt / (1.5 if duck else 0.3))
            gap = (r.x0 + r.dx) - self.kr_x                                    # dem Krampus aus dem Weg gehen
            want = 0.0
            if self.kr_vis > 0.2 and abs(r.x0 - self.kr_x) < RES_DODGE:
                want = math.copysign(RES_DODGE - abs(r.x0 - self.kr_x), gap if abs(gap) > 1.0e-3 else (0.5 - self.kr_x) or 1.0)
            r.dx += (want - r.dx) * min(1.0, dt / 0.5)

    def _posters_tick(self, now: float, night_c: float) -> None:
        for i, po in enumerate(self.posters):
            if po is not None and po.gone(now):
                self.posters[i] = None
        hang = self.phase in (PH_NIGHT, PH_SILENCE) and self.return_reset_at is None and now - self.return_t0 > RETURN_SECONDS
        if not hang:
            for po in self.posters:
                if po is not None and po.exit_t0 < 0:
                    po.exit_t0 = now + self.rng.uniform(0.0, 0.25)             # das Licht kommt zurück: die Zettel fliegen weg
            self.poster_next = 0.0
            return
        if not self.crew or not self.posters or self.phase != PH_NIGHT or night_c < 0.55:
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
        self.poster_next = now + (2.5 if first_round else LIST_EVERY) / self.speed
        log.info("Die Liste: %s war nicht artig", member.name)

    # -- Aktionen ----------------------------------------------------------
    def lantern(self, side: str, auto: bool = False) -> None:
        now = time.monotonic()
        if self.lanterns and now - (self.lanterns[-1].t0 - LANTERN_FLY) < 0.5:
            return
        self.lanterns.append(Lantern(self.rng, now, -1.0 if side == "left" else 1.0))
        self.lanterns = self.lanterns[-N_LAN:]
        self.lantern_t0 = now
        self._led_event("krampus_lantern", now + 3.0)
        log.info("Laterne von %s%s", side, " (von selbst)" if auto else "")

    def bells(self, auto: bool = False) -> None:
        now = time.monotonic()
        if now - self.bells_t0 < BELLS_SECONDS + 1.0:
            return
        self.bells_t0 = now
        self._restore(now, 0.85, hold=1.6, fall=3.5)
        self._led_event("krampus_drop", now + 4.0)
        log.info("Alle Glocken läuten%s", " (von selbst)" if auto else "")

    def toggle_blanket(self) -> None:
        self.blanket_on = not self.blanket_on
        self.blanket_t0 = time.monotonic()
        log.info("Decke über den Kopf: %s", "ja" if self.blanket_on else "wieder raus")

    def call_sleigh(self, auto: bool = False) -> None:
        now = time.monotonic()
        if now - self.sleigh_t0 < SLEIGH_RUN + 4.0:
            return
        self.sleigh_t0 = now
        if self.residents or self.crew:
            self.crew_help_at = now + SLEIGH_RUN * 0.75
        self._scare(now + 0.8)
        self._led_event("krampus_help", now + 5.0)
        log.info("Der Schlitten kommt%s", " (von selbst)" if auto else "")

    def sparklers(self) -> None:
        now = time.monotonic()
        if now - self.spark_t0 < 1.2:
            return
        self.spark_t0 = now
        self.spark = (self.rng.uniform(0.38, 0.62), self.rng.uniform(0.45, 0.62), self.rng.uniform(1.0, 80.0))
        self._restore(now, 1.0, hold=0.9, fall=2.5)
        self._led_event("krampus_drop", now + 3.0)
        log.info("Wunderkerzen")

    def _restore(self, now: float, level: float, hold: float, fall: float) -> None:
        self.restore = max(self.restore, level)
        self.restore_hold = now + hold
        self.restore_fall = fall

    def _scare(self, at: float) -> None:
        """Der Krampus erschrickt (Zelle 6), rennt weg (Zelle 7) und kommt nach einer Weile zurück."""
        if at - self.kr_flee_t0 > KR_FLEE + 2.0:
            self.kr_flee_t0 = at

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _phase_profile(self) -> str:
        return {PH_EVE: "krampus", PH_SNUFF: "krampus", PH_NIGHT: "krampus_dark", PH_SILENCE: "krampus_silence"}[self.phase]

    def _light_return(self, now: float, pos: tuple[float, float], restart: bool) -> None:
        """Das Licht kehrt als Welle zurück; bei RETURN_RESET wird der Zustand darunter zurückgesetzt."""
        self.return_t0 = now
        self.return_pos = pos
        self.return_reset_at = now + RETURN_RESET
        self.return_restart = restart
        self.flash = 1.0
        for c in self.creatures:
            c.leave(now)
        self._scare(now)
        self._led_event("krampus_drop", now + 4.0)

    def _drop(self, now: float) -> None:
        if now - self.return_t0 < RETURN_SECONDS + 2.0:
            return
        self._light_return(now, (0.5, 0.5), restart=self.phase == PH_SILENCE)
        log.info("Drop: alle Lichter gehen mit einem Schlag wieder an (und verlöschen erneut)")

    def _set_phase(self, ph: int, now: float, first: bool = False) -> None:
        self.phase = ph
        self.phase_t0 = now
        self.phase_len = PHASE_LEN[ph] * self.rng.uniform(*PHASE_STRETCH) / self.speed
        if ph == PH_EVE:
            self.kr_seen = False
        if ph == PH_EVE and not first:
            self.wave += 1
            self.seed = self.rng.uniform(1.0, 100.0)
            keep = {r.member.row: r for r in self.residents}                   # neue Welle: einer geht, ein anderer zieht ein
            if self.crew and len(self.crew.with_body) > len(self.residents) and self.residents:
                out = self.rng.choice(self.residents)
                fresh = self.crew.pick(self.rng, avoid=list(keep), body=True)
                if fresh is not None and fresh.row not in keep:
                    self.residents[self.residents.index(out)] = Resident(self.rng, fresh, (out.x0, out.y), self.res_size)
            for r in self.residents:
                r.listed = False
        if ph == PH_SNUFF:                                                     # Zickzack von seiner Seite aus und wieder zurück
            self.order = [0, 2, 4, 6, 5, 3, 1] if self.kr_x < 0.5 else [6, 4, 2, 0, 1, 3, 5]
        if ph == PH_NIGHT:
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
            self.lantern("left")
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.lantern("right")
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.bells()
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.toggle_blanket()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.call_sleigh()
        elif ev.key in (pygame.K_SPACE, pygame.K_BACKSPACE):
            self.sparklers()

    # -- der Krampus -------------------------------------------------------
    def _candle_due(self, i: int) -> float:
        """Zeitpunkt, zu dem die i-te Kerze der Löschfolge im Licht-um-Licht ausgeht."""
        return self.phase_t0 + (0.04 + 0.9 * i / N_CANDLES) * self.phase_len

    def _fig_cell(self, cell: int, now: float) -> None:
        if cell != self.kr_cell:
            self.kr_prev = self.kr_cell + (8 if self._fig_mirror() else 0)       # die alte Pose blendet in ihrer Richtung aus
            self.kr_cell = cell
            self.kr_cell_t0 = now

    def _fig_tick(self, now: float, dt: float) -> None:
        flee = now - self.kr_flee_t0
        early = self.phase == PH_EVE and now - self.phase_t0 < KRAMPUS_AFTER * self.phase_len   # noch reiner Heiligabend
        vis_target = 1.0
        scale_target = 1.0
        if 0.0 <= flee < KR_FLEE:                                              # Schreck, dann Flucht zu seinem Rand
            if flee < 0.7:
                self._fig_cell(K_SCARED, now)
            else:
                self._fig_cell(K_RUN, now)
                self.kr_x += self.kr_side * dt * 0.55
                vis_target = 0.0 if abs(self.kr_x - 0.5) > 0.5 or flee > 1.6 else 1.0
            self.kr_x_target = self.kr_x
            self.kr_pose_next = now + 1.0
        elif flee >= KR_FLEE and abs(self.kr_x - 0.5) > 0.47 and self.kr_x_target == self.kr_x:   # kommt zurück
            if self.phase in (PH_EVE, PH_SNUFF, PH_NIGHT) and now - self.return_t0 > 5.0 / self.speed and not early:
                self.kr_side = self.rng.choice((-1.0, 1.0))
                self.kr_x = 0.5 + self.kr_side * 0.6
                self.kr_x_target = 0.5 + self.kr_side * self.rng.uniform(0.26, 0.38)
            else:
                vis_target = 0.0
        else:
            if early and self.kr_vis < 0.05:
                vis_target = 0.0                                               # noch nicht da
            elif abs(self.kr_x - 0.5) > 0.47 and self.kr_x_target == self.kr_x:
                self.kr_x_target = 0.5 + self.kr_side * self.rng.uniform(0.26, 0.38)
            v = KR_SPEED * self.speed
            snuffing = False
            if self.phase == PH_SNUFF:                                         # zur nächsten Kerze: unter ihren Streifen
                nxt = next((i for i in range(N_CANDLES) if self.out[i] < 0.999), None)
                if nxt is not None:
                    self.kr_x_target = min(0.9, max(0.1, (self.order[nxt] + 0.5) / N_CANDLES))
                    due = self._candle_due(nxt) - now
                    v = min(KR_STRIDE * self.speed, max(v, abs(self.kr_x_target - self.kr_x) / max(0.25, due)))
                    snuffing = due < 0.5 / self.speed or self.out[nxt] > 0.0
            dx = self.kr_x_target - self.kr_x
            if abs(dx) > 0.004:                                                # schleicht
                self.kr_x += math.copysign(min(abs(dx), v * dt), dx)
                self._fig_cell(K_RIGHT if dx > 0 else K_LEFT, now)
                self.kr_pose_next = now
            else:
                self.kr_x = self.kr_x_target
                self.kr_side = 1.0 if self.kr_x > 0.5 else -1.0
                if self.phase == PH_SNUFF:
                    self._fig_cell(K_UP if snuffing else K_POINT, now)         # greift hinauf und löscht das Licht
                elif now >= self.kr_pose_next:
                    if self.phase == PH_EVE:
                        self._fig_cell(K_POINT if self.kr_cell == K_UP else K_UP, now)
                        self.kr_pose_next = now + self.rng.uniform(4.0, 7.0) / self.speed
                    elif self.phase == PH_NIGHT:
                        self._fig_cell(K_STAND if self.kr_cell == K_LEAN else K_LEAN, now)
                        self.kr_pose_next = now + self.rng.uniform(4.0, 8.0) / self.speed
                    else:
                        self._fig_cell(K_STAND, now)
                        self.kr_pose_next = now + 2.0
            if self.phase == PH_NIGHT and self.kr_cell == K_LEAN:
                scale_target = 1.22                                            # beugt sich vor: näher
            if self.phase == PH_SILENCE:
                vis_target = 0.45
        self.kr_vis += (vis_target - self.kr_vis) * min(1.0, dt / (0.9 if vis_target < self.kr_vis else 1.6))
        self.kr_scale += (scale_target - self.kr_scale) * min(1.0, dt / 1.5)
        sucking = self.kr_cell in (K_UP, K_POINT) and self.kr_vis > 0.6 and self.phase in (PH_EVE, PH_SNUFF) \
            and now - self.kr_cell_t0 > 0.3
        self.suck += ((1.0 if sucking else 0.0) - self.suck) * min(1.0, dt / (1.2 if sucking else 0.5))

    def _fig_mirror(self) -> bool:
        if self.kr_cell in (K_LEFT, K_RIGHT):
            return False
        if self.kr_cell == K_RUN:
            return (self.kr_side < 0) == self.run_right                        # rennt zu seinem Rand
        return self.kr_x > 0.5                                                 # schaut zur Bildmitte

    # -- Engine ------------------------------------------------------------
    def images(self) -> dict:
        tex = lambda a: (a if a is not None else self.blank, 1)
        return {"uSceneTex": tex(self.scene), "uDarkTex": tex(self.dark_tex), "uFigTex": tex(self.fig_tex),
                "uCreTex": tex(self.cre_tex), "uSleighTex": tex(self.sleigh_tex), "uBitsTex": tex(self.bits_tex),
                "uCrewBodyTex": tex(self.crew.body), "uCrewHeadTex": tex(self.crew.heads)}

    def uniform_names(self):
        names = ["uSceneTex", "uDarkTex", "uFigTex", "uCreTex", "uSleighTex", "uBitsTex", "uSceneSize", "uDarkSize",
                 "uFigSize", "uCreSize", "uSleighSize", "uBitsSize", "uDarkOK", "uSeed", "uPhase", "uPhaseK", "uOut0", "uOut1",
                 "uNight", "uChains", "uSilence", "uGloom", "uSuck", "uBasket", "uFig", "uFigP", "uBellT", "uTower", "uRestore",
                 "uBlanket", "uLamp", "uSleigh", "uSpark", "uReturn", "uCandle", "uCandles", "uGar0", "uGar1", "uGar2",
                 "uGarSag", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse", "uFlash", "uCut", "uVivid",
                 "uKontra", "uStripe", "uRattle", "uCrewBodyTex", "uCrewHeadTex", "uCrewBodySize", "uCrewHeadSize",
                 "uCrewRows", "uResBox"]
        for i in range(N_RES):
            names += [f"uRes{i}", f"uResP{i}"]
        for i in range(N_POST):
            names += [f"uPost{i}", f"uPostP{i}"]
        for i in range(N_CRE):
            names += [f"uCre{i}", f"uCreP{i}"]
        for i in range(N_LAN):
            names += [f"uLan{i}", f"uLanP{i}"]
        for i in range(1 + N_RES):
            names.append(f"uBreath{i}")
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
        bass_jump = bass - self.bass_s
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
            self.flick = 1.0
            self.flick_next = now + 1.2
            self.beat_n += 1
            self.stripe += 1
            every = KONTRA_BEATS[1] if self.energy > KONTRA_WILD else KONTRA_BEATS[0]
            if self.beat_n % every == 0 and self.energy > 0.12 and self.return_reset_at is None \
                    and now - self.return_t0 > RETURN_SECONDS + 1.0 and not self.blanket_on:
                if self.phase == PH_NIGHT and self.night > 0.7:                # in der Nacht: der Lichterglanz bäumt sich einen Schlag lang auf
                    self.kontra_sign, self.kontra_t0 = 1.0, now
                elif self.phase == PH_SNUFF or (self.phase == PH_EVE and self.kr_vis > 0.5):
                    self.kontra_sign, self.kontra_t0 = -1.0, now               # im Hellen: ein Schlag lang Finsternis
            if self.phase == PH_NIGHT and self.rng.random() < 0.3:             # kleines Zucken
                self.cut = (self.rng.uniform(-0.006, 0.006), self.rng.uniform(-0.004, 0.004))
            for c in self.creatures:                                           # Gestalten zucken selten
                if self.rng.random() < 0.12:
                    c.lunge_t0 = now
        elif now >= self.flick_next:                                           # ohne Beat: die Kerze flackert für sich
            self.flick = max(self.flick, self.rng.uniform(0.45, 0.85))
            self.flick_next = now + self.rng.uniform(0.25, 0.8)
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.4)
        self.flick = max(0.0, self.flick - dt / 0.5)
        self.cut = (self.cut[0] * max(0.0, 1.0 - dt / 0.15), self.cut[1] * max(0.0, 1.0 - dt / 0.15))
        # Kettenrasseln: jeder kräftige Bassschlag der Krampusnacht
        if self.phase == PH_NIGHT and self.night > 0.5 and now - self.rattle_t0 > 0.3 \
                and ((on_beat and self.bass_s > 0.2) or bass_jump > 0.3):
            self.rattle_t0 = now
        rattle = max(0.0, 1.0 - (now - self.rattle_t0) / RATTLE_SECONDS)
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
                self._light_return(now, (self.candle[0], self.candle[1] + 0.6 * self.candle_size), restart=True)
                log.info("Das Licht kehrt von der Kerze zurück. Noch einmal.")
            else:
                self._set_phase(self.phase + 1, now)
                pt = 0.0
        if self.return_reset_at is not None and now >= self.return_reset_at:   # unter der Lichtwelle: Zustand zurück
            self.return_reset_at = None
            self.chains = 0.0
            self.silence = 0.0
            if self.return_restart:
                self.out = [0.0] * N_CANDLES
                self.announced = [False] * N_CANDLES
                self.out_before = [False] * N_CANDLES
                self.night = 0.0
                self._set_phase(PH_EVE, now)
                pt = 0.0
            else:                                                              # Drop: Schonfrist, dann verlöschen sie wieder der Reihe nach
                self.out = [-(0.5 + 0.22 * i) for i in range(N_CANDLES)]
                self.announced = [False] * N_CANDLES
                self.night = -0.5
        k = min(1.0, pt / self.phase_len)
        out_rate = self.speed / OUT_SECONDS
        for i in range(N_CANDLES):
            if self.phase == PH_EVE:
                target = 0.0
            elif self.phase == PH_SNUFF:
                target = 1.0 if now >= self._candle_due(i) else 0.0
            else:
                target = 1.0
            if target > 0.5:
                self.out[i] = min(1.0, self.out[i] + out_rate * dt)
            else:
                self.out[i] = max(0.0, self.out[i] - dt / 1.5) if self.out[i] > 0.0 else self.out[i]
            if self.out[i] > 0.9 and not self.announced[i]:
                self.announced[i] = True
                self.gone_label = f"DIE {ORDINALS[i]} KERZE IST {'WIEDER ' if self.out_before[i] else ''}AUS"
                self.out_before[i] = True
                self.gone_t0 = now
                log.info(self.gone_label)
                for r in self.residents:                                       # die Bewohner zucken zusammen
                    r.twitch_t0 = now + self.rng.uniform(0.0, 0.2)
                fresh = [r for r in self.residents if not r.listed]
                if fresh and self.phase == PH_SNUFF and i in (2, 4, 6):        # der Krampus schreibt mit
                    r = self.rng.choice(fresh)
                    r.listed = True
                    self.crew_msg_at = (now + 1.3 / self.speed, f"{r.member.name} STEHT AUF DER LISTE", r.member.color)
        if self.phase >= PH_NIGHT:
            self.night = min(1.0, self.night + dt * self.speed / NIGHT_SECONDS)
            self.chains = min(1.0, self.chains + dt * self.speed / CHAIN_SECONDS)
        else:
            self.night = max(0.0, self.night - dt / 1.5) if self.night > 0.0 else self.night
            self.chains = max(0.0, self.chains - dt / 3.0)
        sil_target = 1.0 if self.phase == PH_SILENCE else 0.0
        self.silence += (sil_target - self.silence) * min(1.0, dt * self.speed / 2.5)
        out_c = [min(1.0, max(0.0, d)) for d in self.out]
        night_c = min(1.0, max(0.0, self.night))
        gloom = min(1.0, 0.55 * sum(out_c) / N_CANDLES + 0.45 * night_c)
        viv_target = 1.0 - sum(out_c) / N_CANDLES
        self.vivid += (viv_target - self.vivid) * min(1.0, dt / (0.35 if viv_target > self.vivid else 1.0))
        ka = now - self.kontra_t0
        self.kontra = self.kontra_sign * (1.0 if ka < KONTRA_HOLD else max(0.0, 1.0 - (ka - KONTRA_HOLD) / KONTRA_FALL))
        if self.kr_vis > 0.3 and not self.kr_seen and self.phase == PH_EVE:
            self.kr_seen = True
            self.kr_seen_t0 = now
        # ---- alle Lichter kurz zurück (Glocken, Wunderkerzen) klingt ab
        if now > self.restore_hold:
            self.restore = max(0.0, self.restore - dt / self.restore_fall)
        # ---- Laternen
        self.lanterns = [s for s in self.lanterns if now - s.t0 < LANTERN_LIFE]
        # ---- unter der Decke
        if self.blanket_on and now - self.blanket_t0 > BLANKET_MAX / self.speed:
            self.toggle_blanket()
        self.blanket += ((1.0 if self.blanket_on else 0.0) - self.blanket) * min(1.0, dt / 0.7)
        lamp = (0.5 + 0.3 * math.sin(t * 0.43) + 0.08 * math.sin(t * 1.31), 0.5 + 0.2 * math.sin(t * 0.61 + 1.0) + 0.06 * math.cos(t * 1.7),
                0.17 + 0.02 * math.sin(t * 2.3) + 0.03 * self.beat_pulse)
        # ---- Gestalten der Nacht
        self.creatures = [c for c in self.creatures if not c.gone(now)]
        for c in self.creatures:
            if now - c.t0 > c.life / self.speed or self.phase in (PH_EVE, PH_SNUFF):
                c.leave(now)
        if self.phase == PH_NIGHT and night_c > 0.35 and now >= self.next_spawn and len(self.creatures) < N_CRE \
                and now - self.return_t0 > 6.0 / self.speed:
            used = [c.cell for c in self.creatures]
            cell = self.rng.choice([c for c in range(N_CELLS) if c not in used])
            x = 0.5
            for _ in range(8):                                                 # Platz mit Abstand zum Krampus und zu den anderen
                x = self.rng.uniform(0.1, 0.9)
                if abs(x - self.kr_x) > 0.16 and all(abs(x - c.x) > 0.14 for c in self.creatures):
                    break
            self.creatures.append(Creature(self.rng, now, cell, x))
            self.next_spawn = now + self.rng.uniform(3.0, 6.0) / self.speed
        # ---- der Krampus und sein Korb
        self._fig_tick(now, dt)
        # ---- die Crew: Dorfbewohner, die Liste, Einblendungen
        self._residents_tick(now, dt, on_beat, live)
        self._posters_tick(now, night_c)
        if self.crew_msg_at is not None and now >= self.crew_msg_at[0]:
            self._crew_say(now, self.crew_msg_at[1], self.crew_msg_at[2], fade=True)
            self.crew_msg_at = None
        if self.crew_help_at is not None and now >= self.crew_help_at:
            self.crew_help_at = None
            listed = [r for r in self.residents if r.listed]
            who = self.rng.choice(listed).member if listed else (self.rng.choice(self.residents).member if self.residents
                                                                 else (self.crew.pick(self.rng) if self.crew else None))
            if who is not None and (self.phase != PH_EVE or listed):
                for r in self.residents:
                    if r.member is who:
                        r.listed = False
                self._crew_say(now, f"{who.name} WAR DOCH ARTIG", who.color)
        kr_h = self.fig_size * self.kr_scale
        aspect = 16.0 / 9.0
        mirror = self._fig_mirror()
        cell_w = (kr_h / 3.0) / aspect                                         # halbe Zellbreite in Bildbreiten (Zelle 2:3)
        off = self.basket_up if self.kr_cell == K_UP else self.basket_point
        bx = self.kr_x + off[0] * (-1.0 if mirror else 1.0) * cell_w
        by = self.fig_y + off[1] * kr_h
        self.basket = (self.basket[0] + (bx - self.basket[0]) * min(1.0, dt / 0.4), self.basket[1] + (by - self.basket[1]) * min(1.0, dt / 0.4))
        # ---- Flüstern
        if now >= self.next_whisper and self.phase != PH_SILENCE and self.kr_vis > 0.5:
            self.whisper = self.rng.choice([w for w in WHISPERS if w != self.whisper])
            self.whisper_t0 = now
            self.whisper_pos = (min(0.8, max(0.2, self.kr_x + (0.22 if self.kr_x < 0.5 else -0.22))), self.rng.uniform(0.6, 0.76))
            self.next_whisper = now + self.rng.uniform(7.0, 12.0) / max(1.0, self.speed * 0.6)
        elif now >= self.next_whisper and self.phase == PH_SILENCE:
            self.whisper = self.rng.choice(SILENCE_LINES)
            self.whisper_t0 = now
            self.whisper_pos = (self.candle[0], min(0.8, self.candle[1] + self.candle_size + 0.12))
            self.next_whisper = now + 30.0
        # ---- von selbst: Laterne, Glocken, Schlitten (nur bei Musik und wenn niemand drückt)
        if now >= self.auto_at:
            if live and self.energy > 0.15 and now - self.last_input > 12.0 and self.phase in (PH_SNUFF, PH_NIGHT) \
                    and self.return_reset_at is None:
                pick = self.rng.choice(("left", "right", "left", "right", "bells", "sleigh"))
                {"left": lambda: self.lantern("left", auto=True), "right": lambda: self.lantern("right", auto=True),
                 "bells": lambda: self.bells(auto=True), "sleigh": lambda: self.call_sleigh(auto=True)}[pick]()
                self.auto_at = now + self.rng.uniform(*AUTO_EVENT)
            else:
                self.auto_at = now + 4.0
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async(self._phase_profile())
        acts = {"left": lambda: self.lantern("left"), "right": lambda: self.lantern("right"), "up": self.bells,
                "down": self.toggle_blanket, "enter": self.call_sleigh, "space": self.sparklers, "drop": lambda: self._drop(now)}
        if self.test_keys and now >= self.test_at:                             # KITT_KRAMPUS_TEST=left,up,...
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
        light = max(self.restore, 1.0 - sum(out_c) / N_CANDLES)
        if now - self.return_t0 < RETURN_SECONDS:
            light = 1.0
        light = max(light, self.kontra) * (1.0 - max(0.0, -self.kontra))
        self.light = light
        self.flow = (self.flow + dt * (0.008 + 0.03 * self.energy) * (0.2 + 0.8 * light)) % 1000.0
        # ---- Uniforms
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        ret_age = now - self.return_t0
        sleigh_age = now - self.sleigh_t0
        bells_age = now - self.bells_t0
        spark_age = now - self.spark_t0
        sleigh_frame = float(int(sleigh_age * 13.0) % 8)
        cell_mix = min(1.0, (now - self.kr_cell_t0) / 0.35)
        slot_out = [0.0] * N_CANDLES                                           # der Shader will die Kerzen nach Platz
        for i, slot in enumerate(self.order):
            slot_out[slot] = out_c[i]
        gars = self.garlands + [(0.0, 0.0, 0.0, 0.0, 0.0)] * (3 - len(self.garlands))
        out = {
            "uSceneSize": size(self.scene), "uDarkSize": size(self.dark_tex), "uFigSize": size(self.fig_tex),
            "uCreSize": size(self.cre_tex), "uSleighSize": size(self.sleigh_tex), "uBitsSize": size(self.bits_tex),
            "uDarkOK": 1.0 if self.dark_tex is not None else 0.0, "uSeed": self.seed, "uPhase": float(self.phase), "uPhaseK": k,
            "uOut0": tuple(slot_out[:4]), "uOut1": (slot_out[4], slot_out[5], slot_out[6], 0.0),
            "uNight": night_c, "uChains": self.chains, "uSilence": self.silence, "uGloom": gloom, "uSuck": self.suck,
            "uBasket": (self.basket[0], self.basket[1], self.kr_vis, 0.0),
            "uFig": (self.kr_x, self.fig_y, kr_h, float(self.kr_cell)),
            "uFigP": (self.kr_vis, float(self.kr_prev), cell_mix, 1.0 if mirror else 0.0),
            "uBellT": bells_age if bells_age < BELLS_SECONDS else -1.0, "uTower": self.tower, "uRestore": self.restore,
            "uBlanket": self.blanket, "uLamp": lamp,
            "uSleigh": (sleigh_age if sleigh_age < SLEIGH_SECONDS else -1.0, self.sleigh_y, sleigh_frame, SLEIGH_RUN),
            "uSpark": (spark_age if spark_age < SPARK_SECONDS else -1.0, self.spark[0], self.spark[1], self.spark[2]),
            "uReturn": (ret_age if ret_age < RETURN_SECONDS else -1.0, self.return_pos[0], self.return_pos[1], 1.0),
            "uCandle": (self.candle[0], self.candle[1], min(1.0, self.flick * 0.7 + 0.5 * self.bass_s)),
            "uCandles": (self.candles_y, self.candles_size, self.candle_size, self.sleigh_size),
            "uGar0": gars[0][:4], "uGar1": gars[1][:4], "uGar2": gars[2][:4], "uGarSag": (gars[0][4], gars[1][4], gars[2][4]),
            "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy, "uLive": self.live_s,
            "uBeatPulse": self.beat_pulse, "uFlash": self.flash, "uCut": self.cut,
            "uVivid": self.vivid, "uKontra": self.kontra, "uStripe": float(self.stripe % 12), "uRattle": rattle,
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
        # Atemwolken: 0 = Krampus (Maul), 1.. = Dorfbewohner; nur in der Kälte der Krampusnacht
        cold = night_c * (1.0 - 0.7 * self.silence) * (1.0 - max(0.0, self.kontra)) * (1.0 - self.restore)
        face = -1.0 if mirror else 1.0
        breathing = self.kr_cell in (K_STAND, K_LEAN, K_POINT)
        out["uBreath0"] = (self.kr_x + self.mouth[0] * face * cell_w, self.fig_y + self.mouth[1] * kr_h,
                           cold * self.kr_vis * (1.0 if breathing else 0.0), face)
        box = [9.0, 9.0, -9.0, -9.0]
        for i in range(N_RES):
            if i < len(self.residents):
                r = self.residents[i]
                jk = (now - r.jump_t0) / RES_JUMP
                jump = r.jump_h * math.sin(math.pi * jk) if 0.0 <= jk < 1.0 else 0.0
                tk = now - r.twitch_t0
                x = r.x0 + r.dx + (0.006 * math.sin(tk * 70.0) * (1.0 - tk / 0.5) if 0.0 <= tk < 0.5 else 0.0)
                hgt = r.size * (1.0 - 0.16 * r.lean)                           # duckt sich
                out[f"uRes{i}"] = (x, r.y, hgt, float(r.member.body(r.cell_col)))
                out[f"uResP{i}"] = (1.0, jump, r.lean, 1.0 if r.mirror else 0.0)
                hw = hgt / 3.0 / aspect + 0.01
                box = [min(box[0], x - hw), min(box[1], r.y - 0.01), max(box[2], x + hw), max(box[3], r.y + hgt + jump + 0.01)]
                rf = -1.0 if r.mirror else 1.0
                out[f"uBreath{i + 1}"] = (x + rf * 0.012, r.y + 0.74 * hgt, cold * r.lean * 0.8, rf)
            else:
                out[f"uRes{i}"] = (0.0, 0.0, 0.0, -1.0)
                out[f"uResP{i}"] = (0.0, 0.0, 0.0, 0.0)
                out[f"uBreath{i + 1}"] = (0.0, 0.0, 0.0, 1.0)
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
        for i in range(N_LAN):
            if i < len(self.lanterns):
                s = self.lanterns[i]
                out[f"uLan{i}"] = (s.x, s.y, s.r, now - s.t0)
                out[f"uLanP{i}"] = (s.seed, s.side, LANTERN_LIFE, 0.0)
            else:
                out[f"uLan{i}"] = (0.0, 0.0, 0.0, 99.0)
                out[f"uLanP{i}"] = (0.0, 0.0, LANTERN_LIFE, 0.0)
        return out

    def led_state(self) -> dict:
        """Zustand für das LED-Programm "xmas": `out` = wie weit jede der sieben Kerzen aus ist (Kerze 1 = die erste, die
        ausgeht), `dark` = Krampusnacht (folgt Phase und Gegenschlag im Takt), `vivid` = Lichterglanz, `candle` = die eine
        Kerze der Stillen Nacht. `level` bleibt auch im Dunkeln hoch genug (die Kette soll nie fast aus sein)."""
        light = float(getattr(self, "light", 1.0))
        dark = min(1.0, max(0.0, self.night)) * (1.0 - max(0.0, self.kontra)) * (1.0 - self.restore)
        dark = max(dark, max(0.0, -self.kontra))
        if time.monotonic() - self.return_t0 < RETURN_SECONDS:
            dark = 0.0
        return {"flow": self.flow, "palette": 2, "out": [min(1.0, max(0.0, d)) for d in self.out],
                "vivid": self.vivid * (1.0 - dark), "dark": dark,
                "level": 1.0 - 0.5 * self.silence - 0.35 * self.blanket * (1.0 - self.silence),
                "sparkle": self.high_s * light, "burst_t0": self.return_t0,
                "candle": max(0.3, min(1.0, self.flick * 0.7 + 0.5 * self.bass_s)) if self.phase == PH_SILENCE else 0.0,
                "snow": 0.25 + 0.75 * dark, "phase": self.phase}

    def overlays(self, t: float):
        now = time.monotonic()
        pt = now - self.phase_t0
        out = []
        out_c = [min(1.0, max(0.0, d)) for d in self.out]
        burning = sum(1 for d in out_c if d < 0.5)
        licht = int(round(100.0 * max(self.restore, 1.0 - sum(out_c) / N_CANDLES)))
        if now - self.return_t0 < RETURN_SECONDS:
            licht, burning = 100, N_CANDLES
        col = (255, int(150 + 0.75 * licht), int(70 + 0.9 * licht)) if licht > 40 else (150 + licht, 170 + licht, 215)
        out.append((f"LICHT  {licht} %   KERZEN  {burning}/7", 0.022, 0.15, 0.03, col, 0.85))
        out.append((f"WELLE {self.wave + 1}   {PHASE_NAMES[self.phase]}", 0.016, 0.86, 0.03, (200, 205, 220), 0.6))
        if self.blanket > 0.5:
            out.append(("DECKE ÜBER DEN KOPF. HIER FINDET ER DICH NICHT. SAGT MAN.", 0.024, 0.5, 0.08, (200, 175, 140), 0.6 + 0.2 * math.sin(t * 1.5)))
            return out
        if self.phase == PH_EVE and pt < 4.0 and now - self.return_t0 > 3.5:
            a = min(1.0, pt / 0.6) * min(1.0, (4.0 - pt) / 1.2)
            out.append(("H E I L I G A B E N D", 0.05, 0.5, 0.6, (255, 215, 120), 0.95 * a))
        ts = now - self.kr_seen_t0
        if self.phase == PH_EVE and ts < 4.5:
            a = min(1.0, ts / 1.0) * min(1.0, (4.5 - ts) / 1.2)
            out.append(("D E R   K R A M P U S   K O M M T", 0.042, 0.5, 0.52, (235, 80, 60), 0.9 * a * (0.8 + 0.2 * math.sin(t * 5.0))))
        if now - self.gone_t0 < 3.2:
            kk = (now - self.gone_t0) / 3.2
            c0, c1 = (255, 200, 110), (150, 170, 215)
            cc = tuple(int(c0[j] + (c1[j] - c0[j]) * min(1.0, kk * 1.6)) for j in range(3))     # die Schrift erkaltet mit
            a = min(1.0, kk * 8.0) * min(1.0, (1.0 - kk) * 3.0)
            out.append((self.gone_label, 0.04, 0.5, 0.5 - 0.03 * kk, cc, 0.9 * a))
        if self.phase == PH_NIGHT and pt < 4.5 and now - self.return_t0 > RETURN_SECONDS:
            a = min(1.0, pt / 1.5) * min(1.0, (4.5 - pt) / 1.5)
            out.append(("K R A M P U S N A C H T", 0.06, 0.5, 0.64, (225, 235, 255), 0.9 * a))
        for po in self.posters:                                                # Schrift auf den Zetteln der Liste
            if po is None:
                continue
            px, py, vis, _tilt = po.state(now)
            if po.exit_t0 >= 0 or vis < 0.5:
                continue
            a = (vis - 0.5) * 2.0 * (1.0 - 0.75 * self.silence)
            hh = self.post_size * 0.5
            ink = (150, 30, 30) if self.kontra > 0.3 else (40, 30, 34)
            out.append(("WAR NICHT ARTIG", 0.0125, px, py + 0.845 * hh, ink, 0.95 * a))
            out.append((po.member.name, 0.017 if len(po.member.name) <= 10 else 0.013, px, py - 0.62 * hh, ink, 0.95 * a))
            out.append((f"URTEIL: {po.verdict}", 0.0105, px, py - 0.82 * hh, (70, 56, 60), 0.9 * a))
        if now - self.crew_msg_t0 < CREW_MSG_SECONDS:
            kk = (now - self.crew_msg_t0) / CREW_MSG_SECONDS
            c0 = self.crew_msg_col
            cc = tuple(int(c0[j] + ((150, 170, 215)[j] - c0[j]) * min(1.0, kk * 1.8)) for j in range(3)) if self.crew_msg_fade else c0
            a = min(1.0, kk * 8.0) * min(1.0, (1.0 - kk) * 3.0)
            out.append((self.crew_msg, 0.03, 0.5, 0.432, cc, 0.9 * a))
        if self.phase == PH_SILENCE:
            out.append(("S T I L L E   N A C H T", 0.045, 0.5, 0.8, (120, 130, 160), 0.35 + 0.15 * math.sin(t * 1.3)))
        if self.whisper and now - self.whisper_t0 < 3.4:
            kk = now - self.whisper_t0
            a = min(1.0, kk * 2.5) * min(1.0, (3.4 - kk) * 1.5)
            wc = (255, 200, 130) if self.phase == PH_SILENCE else (215, 220, 235)
            out.append((self.whisper, 0.024, self.whisper_pos[0], self.whisper_pos[1], wc, 0.75 * a * (0.8 + 0.2 * math.sin(t * 9.0))))
        if now - self.lantern_t0 < 3.0:
            kk = now - self.lantern_t0
            txt = "EINE LATERNE." if kk < 1.6 else "EINE LATERNE. SIE HÄLT NICHT LANGE."
            out.append((txt, 0.026, 0.5, 0.1, (255, 205, 110), min(1.0, (3.0 - kk) * 2.0) * 0.9))
        if 0.0 <= now - self.bells_t0 < 3.0:
            out.append(("A L L E   G L O C K E N   L Ä U T E N", 0.034, 0.5, 0.16, (255, 220, 120), min(1.0, (3.0 - (now - self.bells_t0)) / 0.8) * 0.9))
        if 0.0 <= now - self.sleigh_t0 < 5.0:
            out.append(("DER SCHLITTEN KOMMT. ER HAT ES EILIG, ABER ER LEUCHTET.", 0.026, 0.5, 0.06, (255, 215, 150), 0.85 * min(1.0, (5.0 - (now - self.sleigh_t0)) / 1.0)))
        if 0.0 <= now - self.spark_t0 < 1.6:
            out.append(("W U N D E R K E R Z E N !", 0.05, 0.5, 0.74, (255, 240, 170), 1.0 - (now - self.spark_t0) / 1.6))
        if 0.3 < now - self.return_t0 < 3.5:
            kk = now - self.return_t0
            txt = "ALLE LICHTER BRENNEN WIEDER. NOCH EINMAL VON VORN." if self.return_restart or self.phase == PH_EVE \
                else "ALLE LICHTER BRENNEN WIEDER. ER KOMMT GLEICH ZURÜCK."
            out.append((txt, 0.032, 0.5, 0.3, (255, 235, 190), min(1.0, (kk - 0.3) * 2.0) * min(1.0, (3.5 - kk) * 1.5) * 0.9))
        return out
