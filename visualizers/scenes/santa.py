"""Der Weihnachtsmann (Taste 4 im Thema WEIHNACHTEN, Gegenstück zu HAL 3000 / Das Einhorn).

Werkstatt-Wohnzimmer am Nordpol (assets/xmas/santa_scene.png, in der Mitte ein leerer roter Sessel) mit EINEM
Weihnachtsmann, der 32 Gesten kann (assets/xmas/santa_main.png, 8x4 à 256x288, immer dieselbe Figur, Kopf und Schultern,
gleiche Lage in jeder Zelle; GESTURE_NAMES). Er sitzt als feste Figur im Sessel, die Schultern laufen unten weich in den
Sessel aus. Jedes Musikmerkmal hat sein Element:
  Beat      er nickt (abwechselnd leicht nach links und rechts geneigt) und wechselt die Geste (ruhig jeder 4. Beat,
            mittel jeder 2., wild jeder Beat), der Bommel der Mütze schwingt nach (uPompom), die Lichterkette oben
            springt eine Farbe weiter (Rot/Grün/Gold/Blau, uStep), die Kerze des Schritts flackert auf, Blinzeln 3-6 s
  Bass      er atmet, der warme Schein hinter dem Sessel pulst, das Kaminglimmen links (uFire) auch
  Mitten    der Kopf wiegt sich
  Höhen     die Brillengläser blitzen (uGlasses: Lichtstreifen und Sternblitz), der Schnee im Raum funkelt
  Spektrum  acht Christbaumkugeln aus Glas hängen an Fäden von der Girlande (im Shader, uBaubles): Größe = Band
            (uBands0/1), sie pendeln mit ihrem Band
  Energie   die Nase glüht röter (uNose, weicher Schein)
  Drop      alle Kugeln zerspringen in Scherben und wachsen nach (uPopT), Lametta- und Sternenregen (uBurstT), er
            erschrickt, MÜTZE AUF (assets/xmas/santa_costumes.png 8x2 à 256, COSTUME_NAMES) für COSTUME_BEATS Beats
  Stille    er schläft ein (Geste SCHLÄFT, sinkt etwas zusammen, Zzz), der Raum wird dunkel (uAwake), die Kerzen gehen
            aus, nur der Kamin links glimmt weiter und die Nase ganz leise
Knüppel LINKS = gütig (gütig, zwinkert, Küsschen: goldene Sterne und Herzen fliegen, uKissT), RECHTS = streng: er schaut
ins goldene Buch (uBook, es klappt vor ihm auf und leuchtet grün oder rot) und fällt ein Urteil (VERDICTS; mit Crew
"<NAME>: ARTIG? ..."), OBEN = Jubel, UNTEN = müde (je Richtung ein Satz Gesten, nochmal = nächste). ENTER = HO HO HO
(Lach-Zyklus, goldene HO hüpfen aus dem Mund, Glöckchen, das Bild wackelt mit dem Bass, uHohoT, eine Zeile wird getippt).
SPACE / Kippschalter AN = ZU VIELE PLÄTZCHEN: drei Plätzchen fliegen ihm in den Mund (uCookie) -> ihm wird übel (grüne
Backen, uQueasy) -> Maul auf -> ein Schwall Lametta in Gold, Rot und Grün schießt im Bogen heraus (uBurpT, uBurpDir) mit
Plätzchen, Geschenkband und Sternen als Teilchen (assets/xmas/xmas_bits.png 8x2 à 128, uGarb0..15) -> fix und fertig;
BACKSPACE / Kippschalter AUS = Nahaufnahme aus. Von selbst alle 20-40 s eine Einlage: Gesten-Salve, HO HO HO, Küsschen,
das goldene Buch, Lametta, Mütze, selten die Plätzchen; Mütze auch im eigenen Takt (COSTUME_EVERY).
Die Crew (visualizers/engine/crew.py, Marcs Kumpels): jede zweite "Mütze" ist ein Gesicht der Crew ("DER WEIHNACHTSMANN
IST HEUTE <NAME>", Köpfe aus crew_heads.png, Lage crew_fit: als Oval zwischen Mützenrand und Bart, beides bleibt
sichtbar): es lächelt, lacht kurz auf dem Beat, erschrickt bei Drop und Plätzchen-Schwall, zwinkert statt zu blinzeln,
lacht beim HO HO HO mit. Ereignis WER BIN ICH: im 2-Beat-Takt nacheinander jedes Mitglied. Ohne Crew läuft alles wie
zuvor (KITT_NO_CREW=1).
Test: python -m visualizers.engine santa --test-signal --demo; KITT_SANTA_POSE=n hält eine Geste, KITT_SANTA_COSTUME=n
setzt eine Mütze auf, KITT_SANTA_CREW=<reihe> ein Gesicht, KITT_SANTA_EVENT=burp|hoho|kiss|book|drop|burst|crew löst
nach KITT_SANTA_AT (Standard 1) Sekunden das Ereignis aus; KITT_SANTA_ASSETS=<ordner> nimmt Bilder zuerst von dort.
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

log = logging.getLogger("santa")
ASSETS = Path(__file__).resolve().parents[2] / "assets" / "xmas"
HEAD_CW, HEAD_CH = 256, 288
N_GESTURES = 32
GESTURE_NAMES = ["GANZ DER ALTE", "GUCKT RÜBER", "GUCKT WEG", "GUCKT HOCH", "GUCKT RUNTER", "KOPF SCHIEF", "KOPF SCHIEF",
                 "HALBPROFIL", "HALBPROFIL", "STOLZ", "STRENG ÜBER DIE BRILLE", "SCHLÄFT", "ZWINKERT", "AUGENBRAUE HOCH",
                 "ERSCHROCKEN", "GÜTIG", "GRINST", "HO HO HO", "BÖSE", "RUFT", "REDET", "REDET OH", "ZUNGE RAUS",
                 "DICKE BACKEN", "GÄHNT", "ISST PLÄTZCHEN", "KÜSSCHEN", "PFEIFT", "FREUDENTRÄNE", "AUGENROLLEN",
                 "IHM IST ÜBEL", "FIX UND FERTIG"]
G_NEUTRAL, G_SLEEP, G_WINK, G_SHOCK, G_KIND, G_LAUGH, G_SHOUT, G_KISS, G_ROLL, G_DONE = 0, 11, 12, 14, 15, 17, 19, 26, 29, 31
G_LEFT = (15, 12, 26)                   # gütig: gütig, zwinkert, Küsschen
G_RIGHT = (10, 13, 18)                  # streng: über die Brille, Augenbraue, böse (dazu das goldene Buch)
G_UP = (16, 17, 28)                     # Jubel: grinst, HO HO HO, Freudenträne
G_DOWN = (24, 29, 31)                   # müde: gähnt, Augenrollen, fix und fertig
IDLE_CALM = (0, 0, 15, 12, 1, 2, 3, 4, 5, 6, 13, 27)
IDLE_MID = IDLE_CALM + (7, 8, 9, 10, 14, 16, 20, 21, 23, 26)
IDLE_WILD = IDLE_MID + (17, 18, 19, 22, 28, 29)
COSTUME_GESTURES = (16, 17, 9, 12, 22, 28, 19, 13)
HOHO_CYCLE = (17, 16, 17, 19, 17, 16, 17, 28)                # Lach-Zyklus (5 Bilder je Sekunde)
BURP_SEQ = ((25, 1.2), (30, 1.0), (19, 2.9), (31, 1.5))      # Geste, Dauer: isst Plätzchen, übel, ruft (Maul auf), fix und fertig
BURP_STREAM = (2.4, 5.0)                # Sekunden ab Start, in denen das Lametta fließt
COOKIE_STEP = 0.4                       # s je Plätzchen in der ersten Phase (drei Stück)
COOKIE_CELLS = (0, 1, 8)                # xmas_bits: Zimtstern, Lebkuchenmann, Vanillekipferl
MANUAL_HOLD = 2.2                       # s, die eine Knüppel-Geste gehalten wird
N_COSTUMES = 16
COSTUME_NAMES = ["RENTIERGEWEIH", "ELFENMÜTZE", "SCHNEEMANN-ZYLINDER", "LICHTERKETTE", "CLOWNSNASE", "HEILIGENSCHEIN",
                 "BOMMELMÜTZE", "LEBKUCHENMASKE", "GESCHENKSCHLEIFE", "SKIBRILLE", "NUSSKNACKERHUT", "KOCHMÜTZE",
                 "STERNENBRILLE", "PLÄTZCHENKRONE", "GOLFMÜTZE", "PIRATENHUT"]
# Wo das Teil sitzt: "hat" = oben auf seiner Mütze (mask_fit), "eyes" = vor der Brille (eyes_fit), "nose" = auf der Nase
# (nose_fit), "face" = über dem ganzen Gesicht (face_fit)
COSTUME_KIND = ["hat", "hat", "hat", "hat", "nose", "hat", "hat", "face", "hat", "eyes", "hat", "hat", "eyes", "hat", "hat", "hat"]
COSTUME_BEATS = (8, 16)
COSTUME_MEMORY = 6
COSTUME_AUTO_AFTER = 120.0              # s ohne Drop: Mütze kommt auch über die Ereignis-Automatik
COSTUME_EVERY = (45.0, 90.0)            # eigener Takt: so oft zieht er sich bei Musik von selbst um
N_GARB = 16
GARB_GRAVITY = 3.2                      # in Kopf-Einheiten je s²
GARB_FLOOR = -2.9                       # unterhalb (Kopf-Einheiten) verschwinden die Teile
HOHO_SECONDS = 6.0                      # steht so auch im Shader (HOHO_LEN)
KISS_SECONDS = 2.4
BOOK_SECONDS = 5.0                      # so lange liegt das goldene Buch offen
BOOK_VERDICT_AT = 0.9                   # s nach dem Aufklappen steht das Urteil fest (Buch leuchtet grün/rot)
SALVO_SECONDS = 2.0
BURST_SECONDS = 5.0                     # Lametta- und Sternenregen (steht so auch im Shader, BURST_LEN)
POP_SECONDS = 6.0                       # so lange dauert Zerspringen + Nachwachsen aller Kugeln
AUTO_EVENT = (20.0, 40.0)
AUTO_BURP_GAP = 90.0                    # Plätzchen von selbst frühestens alle 90 s
CREW_LAUGH = 0.2                        # s: so lange lacht das Crew-Gesicht nach einem Beat
CREW_SHOCK = 1.3                        # s erschrocken nach einem Drop
CREW_WINK = 0.3                         # s Zwinkern (statt Blinzeln)
CREW_EXPR_FADE = 0.07                   # s Überblendung zwischen zwei Gesichtsausdrücken
PARADE_BEATS = 2                        # WER BIN ICH: alle 2 Beats das nächste Mitglied
PARADE_STEP_MAX = 1.7                   # s, spätestens dann geht es auch ohne Beat weiter
PAL_REDGREEN, PAL_CANE, PAL_GOLD, PAL_ICE, PAL_GREENGOLD = 0, 1, 2, 3, 4      # LED-Paletten des Programms "xmas"
HOHO_LINES = [
    "HO HO HO! ICH HABE DEN WITZ SELBST NICHT VERSTANDEN.", "HO HO HO! DAS STEHT SO IM VERTRAG.",
    "HO! HO! ... MOMENT ... HO!", "HO HO HO! DIE RENTIERE STREIKEN. EGAL!", "HO HO HO! WER HAT DIE PLÄTZCHEN VERSTECKT?",
    "HO HO HO! 364 TAGE URLAUB. HEUTE NICHT.", "HO HO HO! DER SCHORNSTEIN WAR FRÜHER BREITER.",
    "HO HO HO! ICH LACHE BERUFLICH.", "HO HO HO! NOCH EIN GLÜHWEIN UND ICH FLIEGE OHNE SCHLITTEN.",
    "HO HO HO! DER KRAMPUS KANN MICH MAL. BESUCHEN.", "HO HO HO! LOCH NEUNZEHN HAT AUCH EINEN KAMIN.",
    "HO HO HO! UND JETZT ALLE!",
]
BURP_AFTER = ["VERZEIHUNG. DAS WAR DIE DRITTE DOSE.", "DAS WAREN DIE ZIMTSTERNE.", "ZU VIELE PLÄTZCHEN. WIE JEDES JAHR.",
              "BESSER RAUS ALS REIN.", "DAS LAMETTA WAR NICHT ZUM ESSEN GEDACHT.", "DAS BLEIBT AM NORDPOL.",
              "SCHMECKT RÜCKWÄRTS NACH VANILLEKIPFERL.", "FRAU WEIHNACHTSMANN DARF DAS NICHT ERFAHREN."]
# Urteile aus dem goldenen Buch. Beginn "ARTIG" = das Buch leuchtet grün, "NICHT ARTIG" = rot, sonst bleibt es golden.
VERDICTS = [
    "ARTIG. GERADE SO.", "NICHT ARTIG. DAS MIT DEM GOLFCART WISSEN WIR.", "ARTIG. BIS AUF DIENSTAG.",
    "NICHT ARTIG. ABER KREATIV.", "ARTIG. DAS BUCH IRRT SICH SELTEN. HEUTE VIELLEICHT.", "STEHT HIER NICHT DRIN. VERDÄCHTIG.",
    "NICHT ARTIG. SEITE 14 BIS 27.", "ARTIG. NACH ABZUG DER MILDERNDEN UMSTÄNDE.", "DREI EINTRÄGE. ALLE VOM SELBEN ABEND.",
    "NICHT ARTIG. DER RASEN AN LOCH 7 SAGT DANKE.", "ARTIG. JEMAND HAT RADIERT.", "UNENTSCHIEDEN. ES GIBT SOCKEN.",
    "NICHT ARTIG. ES GIBT TROTZDEM WAS. ICH BIN JA NICHT SO.", "ARTIG. DAS ÜBERRASCHT UNS BEIDE.",
    "NICHT ARTIG. DAS BUCH HAT DAFÜR EIN EIGENES KAPITEL.", "ARTIG. LAUT EIGENER AUSSAGE.",
]
CREW_VERDICTS = [(0, "DAS BUCH LACHT."), (0, "NA JA."), (1, "JA. NÄCHSTE FRAGE."), (0, "NUR, WENN KEINER HINSIEHT."),
                 (-1, "LAUT AKTENLAGE: NEIN."), (1, "ÜBERWIEGEND. KNAPP."), (0, "DA STEHT NUR: FRAG NICHT."),
                 (0, "DER EINTRAG HAT FUSSNOTEN."), (-1, "NEIN. MIT FOTO."), (1, "JA. DAS BUCH WUNDERT SICH SELBST.")]


def _load_rgba(path) -> np.ndarray | None:
    """Bild als RGBA (Zeile 0 unten, für GL) aus dem npy-Cache (visualizers.engine.images)."""
    return images.load_rgba(path)


def _verdict_flag(text: str) -> int:
    """1 = artig (grün), -1 = nicht artig (rot), 0 = das Buch legt sich nicht fest (gold)."""
    return -1 if text.startswith("NICHT ARTIG") else (1 if text.startswith("ARTIG") else 0)


class Bit:
    """Ein Teilchen aus dem Mund (Plätzchen, Geschenkband, Stern): Lage/Geschwindigkeit in Kopf-Einheiten (d-Raum des
    Shaders, y nach oben)."""
    __slots__ = ("x", "y", "vx", "vy", "cell", "rot", "spin", "alive")

    def __init__(self, rng: random.Random, mouth: tuple[float, float], side: float):
        self.x, self.y = mouth[0] + rng.uniform(-0.04, 0.04), mouth[1] + rng.uniform(-0.03, 0.03)
        self.vx = side * rng.uniform(0.3, 1.5) + rng.uniform(-0.25, 0.25)       # fliegt mit dem Lametta zur Seite
        self.vy = rng.uniform(0.4, 1.7)
        self.cell = rng.randrange(16)
        self.rot = rng.uniform(0.0, 6.28)
        self.spin = rng.uniform(-6.0, 6.0)
        self.alive = True


class Controller:
    def __init__(self, scene_cfg: dict, demo: bool = False):
        self.rng = random.Random()
        self.demo = demo
        self.blank = np.zeros((4, 4, 4), dtype=np.uint8)
        alt = os.environ.get("KITT_SANTA_ASSETS", "")           # Test: Bilder zuerst aus diesem Ordner nehmen

        def asset(name: str) -> Path:
            return Path(alt) / name if alt and (Path(alt) / name).exists() else ASSETS / name

        self.scene = _load_rgba(asset("santa_scene.png"))
        self.heads = _load_rgba(asset("santa_main.png"))
        self.costumes = _load_rgba(asset("santa_costumes.png"))
        self.bits_tex = _load_rgba(asset("xmas_bits.png"))
        self.crew = crewlib.load("xmas")                        # Marcs Kumpels (leer, solange die Bögen fehlen)

        def vec(name, std, n=None):
            """Konfigwert als Tupel; falsche Länge = Standard (ein Tippfehler in der toml legt die Szene nicht lahm)."""
            try:
                v = tuple(float(x) for x in scene_cfg.get(name, std))
            except (TypeError, ValueError):
                v = ()
            return v if len(v) == (n or len(std)) else tuple(float(x) for x in std)

        self.frame = vec("frame", [0.5, 0.47, 0.34])            # Weihnachtsmann im Sessel: x, y Mitte, Breite
        self.mask_fit = vec("mask_fit", [0.0, 0.55, 0.45])      # Hut oben auf seiner Mütze: dx, dy, Größe (Kopf-Einheiten)
        self.eyes_fit = vec("eyes_fit", [0.0, 0.14, 0.4])       # Brille vor der Brille
        self.nose_fit = vec("nose_fit", [0.0, -0.02, 0.24])     # Clownsnase
        self.face_fit = vec("face_fit", [0.0, 0.05, 0.62])      # Maske über dem ganzen Gesicht
        # Crew-Gesicht: dx, dy, halbe Breite (Kopf-Einheiten). Klein und als Oval, damit Mützenrand und Bart frei bleiben.
        self.crew_fit = vec("crew_fit", [0.0, 0.08, 0.36])
        self.mouth = vec("mouth", [0.0, -0.22])                 # Mund (Kopf-Einheiten): Schwall, HO HO HO, Küsschen, Bart
        self.nose = vec("nose", [0.0, 0.0])                     # Nasenspitze: glüht mit der Energie
        self.glasses = vec("glasses", [0.0, 0.15, 0.17, 0.1])   # Brille: x, y Mitte, halber Glasabstand, Glasradius
        self.pompom = vec("pompom", [0.62, 0.3, 0.2])           # Bommel der Mütze: x, y, Radius des Bereichs, der schwingt
        self.book = vec("book", [0.0, -0.74, 0.5])              # goldenes Buch vor der Brust: x, y, halbe Breite
        self.baubles = vec("baubles", [0.06, 0.94, 0.2, 0.034])  # Kugeln: x erste, x letzte, Fadenlänge, Grundradius
        self.bauble_gap = float(scene_cfg.get("bauble_gap", 0.42))   # freie Bildmitte (Breite), dort hängt keine Kugel
        self.garland = vec("garland", [0.93, 0.04, 1.0])        # Girlande: y, Durchhang, 1 = zeichnen (0 = Bild hat eine)
        self.candles = vec("candles", [0.19, 0.3, 0.3, 0.2, 0.7, 0.2, 0.81, 0.3])   # vier Kerzen x, y (x < 0 = keine)
        self.candle_wax = 1.0 if scene_cfg.get("candle_wax", True) else 0.0    # false = nur der Schein, keine Kerze zeichnen
        self.fire = vec("fire", [0.03, 0.3, 0.55])              # Kaminglimmen: x, y, Reichweite (0 = aus)
        self.auto_event = vec("auto_event", AUTO_EVENT)
        self.seed = self.rng.uniform(1.0, 100.0)
        now = time.monotonic()
        self.last = now
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.bands = [0.0] * 8
        # Beat
        self.step = 0                                   # Beat-Schritt 0..7 (Lichterkette, Kerzen, Kugeln)
        self.step_t0 = 0.0
        self.beat_pulse = 0.0
        self.beat_count = 0
        self.last_beat = 0.0
        self.quiet_since: float | None = None
        self.drop_armed = False
        self.last_drop = -100.0
        self.flash = 0.0
        self.burst_t0 = -100.0
        self.pop_t0 = -100.0
        self.big_t0 = -100.0                            # letztes großes Ereignis (LED: Goldstoß)
        # Figur / Gesten
        self.pose = G_NEUTRAL
        self.pose_prev = G_NEUTRAL
        self.pose_t0 = -10.0
        self.pose_len = 0.15                            # Dauer der Überblendung
        self.pose_pop = 0.3                             # Stärke des Hüpfers beim Wechsel 0..1
        self.pose_beats = 0
        self.manual_until = -1.0
        self.manual_set: tuple[int, ...] = ()
        self.manual_i = 0
        self.next_blink = now + 3.0
        self.blink_back_at = -1.0
        self.blink_from = G_NEUTRAL
        self.awake = 0.0
        self.bob = 0.0
        self.flow = 0.0                                 # LED: fortlaufender Wert in Kettenlängen
        self.hoho_t0 = -100.0
        self.line = ""
        self.line_t0 = -10.0
        self.kiss_t0 = -100.0
        self.after_line = ""
        self.after_t0 = -100.0
        # Das goldene Buch
        self.book_t0 = -100.0
        self.verdict = ""
        self.verdict_flag = 0
        self.verdict_color = (255, 225, 140)
        self.verdict_bag: list[str] = []
        # Mütze / Verkleidung
        self.costume = -1
        self.costume_k = 0.0
        self.costume_t0 = -100.0
        self.costume_off_beat = -1
        self.costume_recent: list[int] = []
        self.costume_next = now + self.rng.uniform(*COSTUME_EVERY) * (0.3 if demo else 1.0)
        self.wobble = 0.0
        self.costume_n = 0                              # Zähler: jede zweite Mütze ist ein Crew-Gesicht
        # Crew-Gesicht (statt Mütze)
        self.cm: crewlib.Member | None = None           # wer gerade aufgesetzt ist
        self.cm_last: crewlib.Member | None = None      # zuletzt aufgesetzt (für das Ausblenden)
        self.crew_k = 0.0
        self.crew_t0 = -100.0                           # aufgesetzt seit (Einblendung, Text)
        self.crew_pop_t0 = -100.0                       # letzter Wechsel des Gesichts (Pop/Blitz)
        self.crew_off_beat = -1
        self.crew_recent: list[int] = []
        self.crew_expr = crewlib.H_SMILE
        self.crew_expr_prev = crewlib.H_SMILE
        self.crew_expr_t0 = -10.0
        self.crew_laugh_until = -1.0
        self.crew_shock_until = -1.0
        self.crew_wink_until = -1.0
        self.parade: list[crewlib.Member] = []          # WER BIN ICH: wer noch kommt
        self.parade_on = False
        self.parade_beat = 0
        self.parade_step_t0 = -100.0
        self.parade_end_t0 = -100.0
        # Zu viele Plätzchen
        self.burp_t0 = -100.0
        self.last_burp = -100.0
        self.burp_dir = 1.0
        self.bits: list[Bit] = []
        self.bit_acc = 0.0
        self.queasy = 0.0
        self.cookie_n = self.rng.randint(38, 46)        # so viele Plätzchen hatte er heute schon
        self.cookie_base = self.cookie_n
        # Automatik
        self.salvo_until = -1.0
        self.salvo_next = 0.0
        self.auto_next = now + self.rng.uniform(*self.auto_event)
        self.last_key = -100.0
        self.zoom = 0.0
        self.zoom_target = 0.0
        self.led_back_at: float | None = None
        self.demo_next = now + 4.0
        self.demo_drop_next = now + 9.0
        # Test-Hilfen (Umgebung)
        env = os.environ
        self.force_pose = int(env["KITT_SANTA_POSE"]) % N_GESTURES if env.get("KITT_SANTA_POSE", "").isdigit() else -1
        self.force_costume = int(env["KITT_SANTA_COSTUME"]) % N_COSTUMES if env.get("KITT_SANTA_COSTUME", "").isdigit() else -1
        self.force_event = env.get("KITT_SANTA_EVENT", "")
        self.force_crew = int(env["KITT_SANTA_CREW"]) if env.get("KITT_SANTA_CREW", "").isdigit() and self.crew else -1
        try:
            self.force_event_at = now + float(env.get("KITT_SANTA_AT", "1"))
        except ValueError:
            self.force_event_at = now + 1.0
        log.info("Der Weihnachtsmann: Werkstatt %s, Gesten %s, Mützen %s, Plätzchen %s, Crew %s",
                 *("ok" if a is not None else "fehlt" for a in (self.scene, self.heads, self.costumes, self.bits_tex)),
                 ", ".join(self.crew.names()) if self.crew else "keine")

    # -- Gesten ------------------------------------------------------------
    def set_pose(self, idx: int, pop: float = 0.3, length: float = 0.15) -> None:
        """Neue Geste einblenden; pop = Stärke des Hüpfers dabei (Drop/Mütze = 1.0)."""
        idx %= N_GESTURES
        if idx == self.pose:
            return
        now = time.monotonic()
        self.pose_prev = self.pose
        self.pose = idx
        self.pose_t0 = now
        self.pose_len = length
        self.pose_pop = pop
        self.pose_beats = 0
        if idx == G_KISS:                               # Küsschen: Sterne und Herzen fliegen, egal wodurch die Geste kam
            self.kiss_t0 = now

    def _burp_len(self) -> float:
        return sum(d for _, d in BURP_SEQ)

    def _burping(self, now: float) -> bool:
        return now - self.burp_t0 < self._burp_len()

    def _laughing(self, now: float) -> bool:
        return now - self.hoho_t0 < HOHO_SECONDS

    def _busy(self, now: float) -> bool:
        """Plätzchen oder HO HO HO laufen: die Automatik lässt die Geste in Ruhe."""
        return self._burping(now) or self._laughing(now)

    def gesture_dir(self, gset: tuple[int, ...], name: str) -> None:
        """Knüppel: Geste aus dem Richtungssatz, bei wiederholtem Druck die nächste; hält MANUAL_HOLD Sekunden."""
        now = time.monotonic()
        self.last_key = now
        if self._burping(now):
            return
        if self.manual_set == gset and now < self.manual_until:
            self.manual_i = (self.manual_i + 1) % len(gset)
        else:
            self.manual_set = gset
            self.manual_i = 0
        self.manual_until = now + MANUAL_HOLD
        self.hoho_t0 = min(self.hoho_t0, now - HOHO_SECONDS)      # eine Knüppel-Geste beendet das Lachen
        if gset[self.manual_i] == G_KISS and self.pose == G_KISS:
            self.pose = G_NEUTRAL                       # damit set_pose die Sterne neu startet
        self.set_pose(gset[self.manual_i], pop=0.6, length=0.14)
        self.bob = 1.0
        if gset is not G_RIGHT:
            self.book_t0 = min(self.book_t0, now - BOOK_SECONDS + 0.4)   # das Buch klappt zu
        log.info("Geste %s: %s", name, GESTURE_NAMES[self.pose])

    def _dressed(self) -> bool:
        """Mütze oder Crew-Gesicht auf dem Kopf."""
        return self.costume >= 0 or self.cm is not None

    def _idle_pool(self) -> tuple[int, ...]:
        if self._dressed():
            return COSTUME_GESTURES
        if self.energy > 0.45:
            return IDLE_WILD
        if self.energy > 0.2:
            return IDLE_MID
        return IDLE_CALM

    def random_pose(self, pop: float = 0.3, length: float = 0.15) -> None:
        pool = [g for g in self._idle_pool() if g != self.pose]
        self.set_pose(self.rng.choice(pool), pop, length)

    def salvo(self) -> None:
        now = time.monotonic()
        self.salvo_until = now + SALVO_SECONDS
        self.salvo_next = now
        log.info("Gesten-Salve")

    def kiss(self) -> None:
        now = time.monotonic()
        if self._busy(now):
            return
        self.manual_until = now + MANUAL_HOLD
        self.manual_set = ()
        self.pose = G_NEUTRAL if self.pose == G_KISS else self.pose      # damit set_pose die Sterne neu startet
        self.set_pose(G_KISS, pop=0.6, length=0.14)
        log.info("Küsschen")

    def burst(self) -> None:
        """Lametta- und Sternenregen von der Decke."""
        now = time.monotonic()
        self.flash = max(self.flash, 0.5)
        self.burst_t0 = now
        self.big_t0 = now
        log.info("Lametta")

    def hoho(self) -> None:
        now = time.monotonic()
        if self._busy(now):
            return
        self.hoho_t0 = now
        self.book_t0 = min(self.book_t0, now - BOOK_SECONDS + 0.4)
        self.line = self.rng.choice(HOHO_LINES)
        self.line_t0 = now + 0.4
        self.big_t0 = now
        self._led_event("santa_hoho", now + HOHO_SECONDS)
        log.info("HO HO HO: %s", self.line)

    def open_book(self, strict: bool = False) -> None:
        """Das goldene Buch klappt auf, nach BOOK_VERDICT_AT steht das Urteil da. strict = von der Automatik: er setzt
        dazu selbst die strenge Miene auf."""
        now = time.monotonic()
        if self._busy(now):
            return
        if strict:
            self.manual_set = ()
            self.set_pose(G_RIGHT[0], pop=0.6, length=0.14)
        self.manual_until = now + max(MANUAL_HOLD, 3.2)
        if self.crew and self.rng.random() < 0.5:        # die Crew steht auch drin
            m = self.cm if self.cm is not None and self.rng.random() < 0.6 else self.crew.pick(self.rng)
            flag, tail = self.rng.choice(CREW_VERDICTS)
            self.verdict, self.verdict_flag = f"{m.name}: ARTIG?  {tail}", flag
            self.verdict_color = m.color
        else:
            if not self.verdict_bag:
                self.verdict_bag = [v for v in VERDICTS if v != self.verdict]
                self.rng.shuffle(self.verdict_bag)
            self.verdict = self.verdict_bag.pop()
            self.verdict_flag = _verdict_flag(self.verdict)
            self.verdict_color = {1: (170, 255, 170), -1: (255, 150, 130)}.get(self.verdict_flag, (255, 225, 140))
        if now - self.book_t0 < BOOK_SECONDS - 0.5:      # liegt schon offen: nur umblättern
            self.book_t0 = now - 0.45
        else:
            self.book_t0 = now
        log.info("Das goldene Buch: %s", self.verdict)

    # -- Mütze / Verkleidung -----------------------------------------------
    def costume_on(self, now: float, reason: str, idx: int | None = None) -> None:
        if self.parade_on or self.force_crew >= 0:
            return
        if idx is None and self.crew:                   # jede zweite Mütze ist ein Gesicht der Crew
            self.costume_n += 1
            if self.costume_n % 2 == 1 or self.costumes is None:
                self.crew_on(now, reason)
                return
        if self.costumes is None:
            return
        if self.cm is not None:
            self._crew_drop()
        pool = [i for i in range(N_COSTUMES) if i not in self.costume_recent]
        self.costume = idx if idx is not None else self.rng.choice(pool or list(range(N_COSTUMES)))
        self.costume_recent.append(self.costume)
        del self.costume_recent[:-COSTUME_MEMORY]
        self.costume_t0 = now
        self.costume_off_beat = self.beat_count + self.rng.randint(*COSTUME_BEATS)
        self.wobble = 1.0
        self.big_t0 = now
        self.set_pose(self.rng.choice(COSTUME_GESTURES), pop=1.0, length=0.2)
        self._led_event("santa_mask", now + 3.0)
        log.info("Mütze auf (%s): %s für %d Beats", reason, COSTUME_NAMES[self.costume], self.costume_off_beat - self.beat_count)

    # -- Crew-Gesicht ------------------------------------------------------
    def _crew_pick(self) -> crewlib.Member:
        """Nächstes Mitglied ohne Wiederholung, bis alle dran waren."""
        if len(self.crew_recent) >= len(self.crew):
            self.crew_recent = self.crew_recent[-1:] if len(self.crew) > 1 else []
        m = self.crew.pick(self.rng, avoid=self.crew_recent)
        self.crew_recent.append(m.row)
        return m

    def _crew_set(self, m: crewlib.Member, now: float) -> None:
        if self.cm is None:
            self.crew_t0 = now
        self.cm = self.cm_last = m
        self.crew_pop_t0 = now
        self.crew_expr = self.crew_expr_prev = crewlib.H_SMILE
        self.crew_laugh_until = now + 0.35              # kommt lachend an
        self.wobble = 1.0
        self.big_t0 = now

    def crew_on(self, now: float, reason: str, member: crewlib.Member | None = None) -> None:
        """Der Weihnachtsmann bekommt ein Gesicht der Crew (zwischen Mützenrand und Bart)."""
        if not self.crew:
            return
        if self.costume >= 0:                           # eine Mütze geht dafür ab
            self.costume = -1
            self.costume_off_beat = -1
        m = member or self._crew_pick()
        self.crew_t0 = now
        self.cm = None
        self._crew_set(m, now)
        self.crew_off_beat = self.beat_count + self.rng.randint(*COSTUME_BEATS)
        self.set_pose(self.rng.choice(COSTUME_GESTURES), pop=1.0, length=0.2)
        self._led_event("santa_mask", now + 3.0)
        log.info("Der Weihnachtsmann ist heute %s (%s) für %d Beats", m.name, reason, self.crew_off_beat - self.beat_count)

    def _crew_drop(self) -> None:
        self.cm = None
        self.crew_off_beat = -1

    def crew_off(self) -> None:
        if self.cm is None or self.force_crew >= 0 or self.parade_on:
            return
        log.info("%s ist wieder der Weihnachtsmann", self.cm.name)
        self._crew_drop()
        self.set_pose(self.rng.choice((0, 15, 12, 29)), pop=0.5, length=0.2)

    def crew_parade(self) -> None:
        """WER BIN ICH: im 2-Beat-Takt nacheinander jedes Mitglied einmal kurz unter Mütze und Bart, am Ende Jubel."""
        now = time.monotonic()
        if not self.crew or self.parade_on or self._busy(now) or self.force_crew >= 0:
            return
        order = list(self.crew.members)
        self.rng.shuffle(order)
        if self.cm is not None and len(order) > 1 and order[0].row == self.cm.row:
            order.append(order.pop(0))
        log.info("Wer bin ich: %s", ", ".join(m.name for m in order))
        self.parade = order
        self.parade_on = True
        if self.costume >= 0:
            self.costume = -1
            self.costume_off_beat = -1
        self.crew_off_beat = -1
        self.book_t0 = min(self.book_t0, now - BOOK_SECONDS + 0.4)
        self._parade_step(now)
        self._led_event("santa_mask", now + 1.2 * (len(self.parade) + 1) + 2.0)

    def _parade_step(self, now: float) -> None:
        self.parade_beat = self.beat_count
        self.parade_step_t0 = now
        if self.parade:
            m = self.parade.pop(0)
            self._crew_set(m, now)
            self.flash = max(self.flash, 0.25)
            self.set_pose(self.rng.choice(COSTUME_GESTURES), pop=0.8, length=0.12)
            log.info("Wer bin ich? %s", m.name)
            return
        self.parade_on = False                          # alle durch: wieder er selbst, Jubel
        self.parade_end_t0 = now
        self._crew_drop()
        self.manual_until = now + MANUAL_HOLD
        self.manual_set = ()
        self.set_pose(G_LAUGH, pop=1.0, length=0.2)
        self.burst()

    def _crew_tick(self, now: float, live: float) -> None:
        """Parade weiterschalten und den Gesichtsausdruck nach der Musik wählen."""
        if self.parade_on:
            due = self.beat_count - self.parade_beat >= PARADE_BEATS and now - self.parade_step_t0 > 0.45
            if due or now - self.parade_step_t0 > PARADE_STEP_MAX:
                self._parade_step(now)
        if self.force_crew >= 0 and self.cm is None:
            m = next((x for x in self.crew.members if x.row == self.force_crew % self.crew.rows), self.crew.members[0])
            self.crew_on(now, "Test", m)
        if self.cm is None:
            return
        if not live and now - self.crew_t0 > 4.0 and not self.parade_on and self.force_crew < 0:
            self.crew_off()                             # Stille: er schläft als er selbst
            return
        bk = now - self.burp_t0
        hk = now - self.hoho_t0
        if BURP_SEQ[0][1] <= bk < BURP_STREAM[1] or now < self.crew_shock_until:
            want = crewlib.H_SHOCK                      # ihm wird übel, der Schwall: das Gesicht erschrickt
        elif hk < HOHO_SECONDS - 0.8:                    # lacht mit: Mund auf/zu im Takt des HOHO_CYCLE
            want = crewlib.H_LAUGH if int(hk * 5.0) % 2 == 0 else crewlib.H_SMILE
        elif now < self.crew_wink_until:
            want = crewlib.H_WINK
        elif now < self.crew_laugh_until:
            want = crewlib.H_LAUGH
        else:
            want = crewlib.H_SMILE
        if want != self.crew_expr:
            self.crew_expr_prev = self.crew_expr
            self.crew_expr = want
            self.crew_expr_t0 = now

    def costume_off(self) -> None:
        if self.cm is not None:
            self.crew_off()
            return
        if self.costume < 0 or self.force_costume >= 0:
            return
        log.info("Mütze ab: %s", COSTUME_NAMES[self.costume])
        self.costume = -1
        self.costume_off_beat = -1
        self.set_pose(self.rng.choice((0, 15, 12, 29)), pop=0.5, length=0.2)

    # -- Zu viele Plätzchen --------------------------------------------------
    def burp(self) -> None:
        now = time.monotonic()
        if now - self.burp_t0 < self._burp_len() + 1.0:
            return
        self.burp_t0 = now
        self.last_burp = now
        self.big_t0 = now + BURP_STREAM[0]
        self.burp_dir = self.rng.choice((-1.0, 1.0))
        self.bits = []
        self.bit_acc = 0.0
        self.hoho_t0 = -100.0
        self.book_t0 = min(self.book_t0, now - BOOK_SECONDS + 0.4)
        self.cookie_base = self.cookie_n
        self.cookie_n += len(COOKIE_CELLS)
        self.after_line = self.rng.choice(BURP_AFTER)
        self.after_t0 = now + BURP_STREAM[1] + 0.3
        if self.costume >= 0:
            self.costume_off()
        elif self.cm is not None and not self.parade_on:               # das Crew-Gesicht bleibt auf und erschrickt
            self.crew_off_beat = max(self.crew_off_beat, self.beat_count + 14)
        self.set_pose(BURP_SEQ[0][0], pop=0.4, length=0.2)
        self._led_event("santa_burp", now + self._burp_len())
        log.info("Zu viele Plätzchen (Nr. %d bis %d)", self.cookie_base + 1, self.cookie_n)

    def _burp_tick(self, now: float, dt: float) -> None:
        k = now - self.burp_t0
        if k < self._burp_len():
            acc = 0.0
            for g, d in BURP_SEQ:
                acc += d
                if k < acc:
                    if self.pose != g and now - self.pose_t0 > 0.1:
                        self.set_pose(g, pop=0.5, length=0.18)
                    break
            if BURP_STREAM[0] <= k < BURP_STREAM[1]:
                self.bit_acc += dt * (10.0 + 10.0 * self.energy)
                while self.bit_acc >= 1.0 and len(self.bits) < N_GARB:
                    self.bit_acc -= 1.0
                    self.bits.append(Bit(self.rng, self.mouth, self.burp_dir))
                self.bit_acc = min(self.bit_acc, 1.0)
        for p in self.bits:
            p.vy -= GARB_GRAVITY * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.rot += p.spin * dt
            if p.y < GARB_FLOOR:
                p.alive = False
        self.bits = [p for p in self.bits if p.alive]

    def _cookie(self, now: float) -> tuple[float, float, float, float]:
        """Das Plätzchen, das ihm gerade in den Mund fliegt: x, y (Kopf-Einheiten), Zelle, Größe (0 = keins)."""
        k = now - self.burp_t0
        if not 0.0 <= k < COOKIE_STEP * len(COOKIE_CELLS):
            return (0.0, -99.0, 0.0, 0.0)
        i = int(k / COOKIE_STEP)
        u = (k - i * COOKIE_STEP) / COOKIE_STEP
        e = u * u * (3.0 - 2.0 * u)
        side = -1.0 if i % 2 else 1.0
        sx, sy = self.mouth[0] + side * 1.25, self.mouth[1] - 0.75
        x = sx + (self.mouth[0] - sx) * e
        y = sy + (self.mouth[1] - sy) * e + 0.45 * math.sin(math.pi * u)
        size = 0.2 * (1.0 - max(0.0, (u - 0.78) / 0.22))                # am Mund wird es weggebissen
        return (x, y, float(COOKIE_CELLS[i]), size)

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _drop(self, now: float) -> None:
        self.flash = 1.0
        self.burst_t0 = now
        self.pop_t0 = now
        self.big_t0 = now
        self.crew_shock_until = now + CREW_SHOCK
        if self.parade_on or self.force_crew >= 0:
            self.set_pose(G_SHOCK, pop=1.0, length=0.2)
        elif not self._burping(now):
            self.costume_on(now, "Drop")
            self.costume_next = now + self.rng.uniform(*COSTUME_EVERY)
            if not self._dressed():                      # keine Mützen-Bilder: wenigstens erschrecken
                self.set_pose(G_SHOCK, pop=1.0, length=0.2)
        else:
            self.set_pose(G_SHOUT, pop=1.0, length=0.2)
        log.info("Drop: alle Kugeln zerspringen, Lametta und Sterne regnen")

    def _beat(self, now: float) -> None:
        """Ein Beat: Lichterkette und Kerzen weiter, er nickt, Geste nach Zählung wechseln, Mütze wackelt / fällt ab."""
        self.last_beat = now
        self.beat_pulse = 1.0
        self.beat_count += 1
        self.step = (self.step + 1) % 8
        self.step_t0 = now
        self.flow += 0.01
        self.pose_beats += 1
        self.bob = max(self.bob, 0.6 + 0.4 * self.bass_s)
        if self.cm is not None:
            self.wobble = 1.0
            self.crew_laugh_until = now + CREW_LAUGH                     # lacht kurz auf jedem Beat
            if not self.parade_on and self.crew_off_beat >= 0 and self.beat_count >= self.crew_off_beat and not self._burping(now):
                self.crew_off()
                return
        if self.costume >= 0:
            self.wobble = 1.0
            if self.beat_count >= self.costume_off_beat:
                self.costume_off()
                return
        if now < self.salvo_until or now < self.manual_until or self._busy(now) or self.force_pose >= 0:
            return
        if self._dressed():
            period = 1 if self.energy > 0.3 else 2
        else:
            period = 1 if self.energy > 0.55 else (2 if self.energy > 0.3 else 4)
        if self.pose_beats >= period and now - self.pose_t0 > 0.25:
            self.random_pose(0.6 if self._dressed() else 0.3, 0.15)

    def _auto_event(self, now: float) -> None:
        picks = ("burst", "salvo", "hoho", "kiss", "book", "salvo", "hoho", "kiss", "book", "burp", "costume")
        if self.crew:
            picks += ("crew", "crew")
        pick = self.rng.choice(picks)
        if pick == "crew":
            if self.energy > 0.15 and not self._busy(now):
                self.crew_parade()
            else:
                self.salvo()
        elif pick == "burst":
            self.burst()
        elif pick == "salvo":
            self.salvo()
        elif pick == "kiss":
            self.kiss()
        elif pick == "book":
            self.open_book(strict=True)
        elif pick == "burp":
            if self.energy > 0.3 and now - self.last_burp > AUTO_BURP_GAP:
                self.burp()
            else:
                self.salvo()
        elif pick == "costume":
            if not self._dressed() and self.energy > 0.4 and now - self.last_drop > COSTUME_AUTO_AFTER:
                self.costume_on(now, "von selbst")
            else:
                self.kiss()
        else:
            self.hoho()

    def _right(self) -> None:
        """Knüppel rechts: strenge Miene und das goldene Buch (jeder Druck ein neues Urteil)."""
        self.gesture_dir(G_RIGHT, "rechts (streng, das goldene Buch)")
        self.open_book()

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.gesture_dir(G_LEFT, "links (gütig)")
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self._right()
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.gesture_dir(G_UP, "oben (Jubel)")
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.gesture_dir(G_DOWN, "unten (müde)")
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.last_key = time.monotonic()
            self.hoho()
        elif ev.key == pygame.K_SPACE:
            self.last_key = time.monotonic()
            self.burp()
            self.zoom_target = 1.0
        elif ev.key == pygame.K_BACKSPACE:
            self.zoom_target = 0.0

    # -- Engine ------------------------------------------------------------
    def led_state(self) -> dict:
        """LED-Kette (Programm "xmas"): Muster wandert mit `flow`, Schlaf = dunkel mit einer Kerze in der Kettenmitte,
        Glitzer mit den Höhen, Goldstoß beim letzten großen Ereignis (Drop, Mütze, Schwall, HO HO HO), dazu die acht
        Kugel-Bänder. Palette: Rot/Grün, mit Mütze oder Crew-Gesicht Zuckerstange, beim HO HO HO und am goldenen Buch
        Gold, beim Plätzchen-Schwall Grün/Gold."""
        now = time.monotonic()
        if self._burping(now):
            pal = PAL_GREENGOLD
        elif self._laughing(now) or now - self.book_t0 < BOOK_SECONDS:
            pal = PAL_GOLD
        elif self._dressed():
            pal = PAL_CANE
        else:
            pal = PAL_REDGREEN
        return {"flow": self.flow, "level": 0.15 + 0.85 * self.awake, "sparkle": min(1.0, self.high_s * 1.3),
                "burst_t0": self.big_t0, "bands": list(self.bands), "palette": pal, "candle": 1.0 - self.awake}

    def images(self) -> dict:
        return {"uSceneTex": (self.scene if self.scene is not None else self.blank, 1),
                "uHeadTex": (self.heads if self.heads is not None else self.blank, 1),
                "uMaskTex": (self.costumes if self.costumes is not None else self.blank, 1),
                "uGarbTex": (self.bits_tex if self.bits_tex is not None else self.blank, 1),
                "uCrewTex": (self.crew.heads if self.crew else self.blank, 1)}

    def uniform_names(self):
        names = ["uSceneTex", "uHeadTex", "uMaskTex", "uGarbTex", "uSceneSize", "uHeadSize", "uMaskSize", "uGarbSize",
                 "uSeed", "uFrame", "uBaubles", "uBaubleGap", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse",
                 "uStep", "uStepPhase", "uFlash", "uBurstT", "uPopT", "uAwake", "uHeadA", "uHeadB", "uHeadMix", "uHeadPop",
                 "uHohoT", "uKissT", "uFast", "uZoom", "uBands0", "uBands1", "uMaskP", "uMaskFit", "uWobble", "uMouth",
                 "uNose", "uGlasses", "uPompom", "uGarland", "uCandleA", "uCandleB", "uCandleWax", "uFire", "uBook",
                 "uBookFit", "uCookie", "uQueasy", "uFaceOff", "uBurpT", "uBurpDir", "uNGarb", "uGarbBox", "uCrewTex",
                 "uCrewSize", "uCrewP", "uCrewQ", "uCrewFit"]
        names += [f"uGarb{i}" for i in range(N_GARB)]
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
        spec = getattr(f, "spectrum", None)
        if spec is not None and len(spec) >= 8 and live:
            n = len(spec) // 8
            for i in range(8):
                v = min(1.0, float(np.mean(spec[i * n:(i + 1) * n])) * (1.15 + 0.1 * i))
                rate = 0.05 if v > self.bands[i] else 0.3
                self.bands[i] += (v - self.bands[i]) * min(1.0, dt / rate)
        else:
            for i in range(8):
                self.bands[i] += (0.0 - self.bands[i]) * min(1.0, dt / 0.6)
        # Beat: echter Beat, sonst (Musik ohne erkannten Beat) ein weicher Takt alle 1.4 s, bei Stille nichts
        on_beat = beat > 0.5 and now - self.last_beat > 0.25
        if not on_beat and live and self.energy > 0.08 and now - self.last_beat > 1.4:
            on_beat = True
        if on_beat:
            self._beat(now)
        self.beat_pulse = max(0.0, self.beat_pulse - dt / 0.45)
        self.bob = max(0.0, self.bob - dt / 0.35)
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
        # Figur: wach mit Musik (Stille = Schlaf), Salve, Blinzeln, HO HO HO
        busy = self._busy(now)
        # Tasten wecken ihn auch ohne Musik: solange eine Einlage, das Buch oder eine Geste läuft, bleibt er wach
        stirred = (busy or now < self.manual_until or now - self.book_t0 < BOOK_SECONDS
                   or now - self.kiss_t0 < KISS_SECONDS or self.parade_on)
        awake_target = 1.0 if self.live_s > 0.3 or stirred else 0.0
        self.awake += (awake_target - self.awake) * min(1.0, dt / (0.5 if awake_target else 3.0))
        forced = self.force_pose >= 0
        if forced:
            self.set_pose(self.force_pose, pop=0.0, length=0.05)
        if awake_target == 0.0 and self.pose != G_SLEEP and not busy and not forced:
            self.set_pose(G_SLEEP, pop=0.1, length=0.6)
            self.book_t0 = min(self.book_t0, now - BOOK_SECONDS + 0.4)
        if now < self.salvo_until and now >= self.salvo_next and not busy and not forced:
            self.salvo_next = now + SALVO_SECONDS / 6.0
            self.random_pose(0.7, 0.1)
        laughing = self._laughing(now)
        if laughing and not forced:
            k = now - self.hoho_t0
            want = HOHO_CYCLE[int(k * 5.0) % len(HOHO_CYCLE)] if k < HOHO_SECONDS - 0.8 else G_KIND
            if want != self.pose and now - self.pose_t0 > 0.1:
                self.set_pose(want, pop=0.25, length=0.1)
        elif self.cm is not None and now >= self.next_blink:             # Crew-Gesicht zwinkert statt zu blinzeln
            self.next_blink = now + self.rng.uniform(3.0, 6.0)
            self.crew_wink_until = now + CREW_WINK
        elif awake_target and not busy and not forced and now >= self.next_blink and now >= self.manual_until and self.costume < 0:
            self.next_blink = now + self.rng.uniform(3.0, 6.0)
            if self.pose not in (G_SLEEP, G_WINK, G_ROLL, G_KISS):
                self.blink_from = self.pose
                self.blink_back_at = now + 0.14
                self.set_pose(G_SLEEP if self.rng.random() < 0.7 else G_WINK, pop=0.0, length=0.06)
        if self.blink_back_at > 0 and now >= self.blink_back_at:
            self.blink_back_at = -1.0
            if self.pose in (G_SLEEP, G_WINK) and awake_target:
                self.set_pose(self.blink_from, pop=0.0, length=0.06)
        bk = now - self.burp_t0
        if bk < self._burp_len() + 6.0:
            self._burp_tick(now, dt)
        queasy_target = 1.0 if BURP_SEQ[0][1] - 0.2 <= bk < BURP_STREAM[1] - 0.6 else 0.0
        self.queasy += (queasy_target - self.queasy) * min(1.0, dt / (0.35 if queasy_target else 1.2))
        if self.force_costume >= 0 and self.costume != self.force_costume:
            self.costume_on(now, "Test", self.force_costume)
        if self.costume >= 0 and not live and now - self.costume_t0 > 4.0:
            self.costume_off()
        if self.crew:
            self._crew_tick(now, live)
        self.crew_k += ((1.0 if self.cm is not None else 0.0) - self.crew_k) * min(1.0, dt / 0.22)
        if now >= self.costume_next:                                      # Mütze im eigenen Takt, nicht nur beim Drop
            self.costume_next = now + self.rng.uniform(*COSTUME_EVERY) * (0.3 if self.demo else 1.0)
            if not self._dressed() and live and self.energy > 0.2 and not self._busy(now):
                self.costume_on(now, "Takt")
        self.costume_k += ((1.0 if self.costume >= 0 else 0.0) - self.costume_k) * min(1.0, dt / 0.22)
        self.wobble = max(0.0, self.wobble - dt / (0.5 if self._dressed() else 0.25))
        self.flow += dt * (0.01 + 0.05 * self.energy) * self.awake
        # Automatik: Ereignis von selbst, wenn 6 s keine Taste
        if now >= self.auto_next:
            self.auto_next = now + self.rng.uniform(*self.auto_event)
            if now - self.last_key > 6.0 and live and not forced:
                self._auto_event(now)
        zoom_target = max(self.zoom_target, 0.25 * max(self.costume_k, self.crew_k))
        self.zoom += (zoom_target - self.zoom) * min(1.0, dt / 1.8)
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async("santa")
        if self.force_event and now >= self.force_event_at:
            ev, self.force_event = self.force_event, ""
            {"burp": self.burp, "hoho": self.hoho, "kiss": self.kiss, "book": self._right, "drop": lambda: self._drop(now),
             "burst": self.burst, "crew": self.crew_parade}.get(ev, lambda: None)()
            self.last_key = now                                           # die Automatik funkt beim Test nicht dazwischen
        if self.demo and not forced and not self.force_event:
            if now >= self.demo_next:
                self.demo_next = now + 7.0
                self.rng.choice((self.burst, self.salvo, self.hoho, self.burp, self.kiss, self.crew_parade, self._right,
                                 lambda: self.gesture_dir(G_LEFT, "links (gütig)"),
                                 lambda: self.gesture_dir(G_UP, "oben (Jubel)"),
                                 lambda: self.gesture_dir(G_DOWN, "unten (müde)")))()
                self.last_key = -100.0
            if now >= self.demo_drop_next:
                self.demo_drop_next = now + 14.0
                self._drop(now)
        # Übergang der Geste: Mischung 0..1, Hüpfer als Buckel in der Mitte
        mix = min(1.0, (now - self.pose_t0) / max(0.05, self.pose_len))
        pop = self.pose_pop * math.sin(mix * math.pi)
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        cidx = self.costume if self.costume >= 0 else (self.costume_recent[-1] if self.costume_recent else 0)
        kind = COSTUME_KIND[cidx]
        fit = {"hat": self.mask_fit, "eyes": self.eyes_fit, "nose": self.nose_fit, "face": self.face_fit}[kind]
        cm = self.cm or self.cm_last
        crow = float(cm.row) if cm is not None else 0.0
        book_k = now - self.book_t0
        book_on = 0.0 <= book_k < BOOK_SECONDS
        crew_k = self.crew_k if self.crew else 0.0
        out = {
            "uCrewSize": size(self.crew.heads if self.crew else None),
            # Crew-Gesicht: Zelle A -> B (Ausdruck), Mischung, Einblendung | Reihen im Bogen, Alter seit Wechsel, Reihe
            "uCrewP": (crow * crewlib.COLS + self.crew_expr_prev, crow * crewlib.COLS + self.crew_expr,
                       min(1.0, (now - self.crew_expr_t0) / CREW_EXPR_FADE), crew_k),
            "uCrewQ": (float(self.crew.rows), min(9.0, now - self.crew_pop_t0), crow, min(9.0, now - self.crew_t0)),
            "uCrewFit": self.crew_fit,
            "uSceneSize": size(self.scene), "uHeadSize": size(self.heads), "uMaskSize": size(self.costumes),
            "uGarbSize": size(self.bits_tex), "uSeed": self.seed, "uFrame": self.frame, "uBaubles": self.baubles,
            "uBaubleGap": self.bauble_gap,
            "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy, "uLive": self.live_s,
            "uBeatPulse": self.beat_pulse, "uStep": float(self.step), "uStepPhase": min(1.0, (now - self.step_t0) / 0.6),
            "uFlash": self.flash, "uBurstT": (now - self.burst_t0) if now - self.burst_t0 < BURST_SECONDS else -1.0,
            "uPopT": (now - self.pop_t0) if now - self.pop_t0 < POP_SECONDS else -1.0, "uAwake": self.awake,
            "uHeadA": float(self.pose_prev), "uHeadB": float(self.pose), "uHeadMix": mix, "uHeadPop": pop,
            "uHohoT": (now - self.hoho_t0) if laughing else -1.0,
            "uKissT": (now - self.kiss_t0) if now - self.kiss_t0 < KISS_SECONDS else -1.0,
            "uFast": 1.0 if now < self.salvo_until else 0.0, "uZoom": self.zoom,
            "uBands0": tuple(self.bands[0:4]), "uBands1": tuple(self.bands[4:8]),
            "uMaskP": (float(cidx), self.costume_k, min(9.0, now - self.costume_t0), 0.0),
            "uMaskFit": fit, "uWobble": (self.wobble, self.bob, self.beat_pulse), "uMouth": self.mouth,
            "uNose": self.nose, "uGlasses": self.glasses, "uPompom": self.pompom, "uGarland": self.garland,
            "uCandleA": self.candles[0:4], "uCandleB": self.candles[4:8], "uCandleWax": self.candle_wax, "uFire": self.fire,
            # Buch: Alter (-1 = zu), Dauer, Urteil (1 artig, -1 nicht artig, 0 offen; erst ab BOOK_VERDICT_AT)
            "uBook": ((book_k if book_on else -1.0), BOOK_SECONDS, float(self.verdict_flag) if book_k >= BOOK_VERDICT_AT else 0.0),
            "uBookFit": self.book, "uCookie": self._cookie(now), "uQueasy": self.queasy,
            # Gesicht verdeckt (Crew-Gesicht oder Maske): Nase und Brille glühen/blitzen dann nicht
            "uFaceOff": max(crew_k, self.costume_k if kind == "face" else 0.0),
            "uBurpT": (bk - BURP_STREAM[0]) if BURP_STREAM[0] <= bk < BURP_STREAM[1] + 0.8 else -1.0,
            "uBurpDir": self.burp_dir, "uNGarb": float(len(self.bits)),
        }
        x0 = y0 = 99.0
        x1 = y1 = -99.0
        for i in range(N_GARB):
            if i < len(self.bits):
                p = self.bits[i]
                out[f"uGarb{i}"] = (p.x, p.y, float(p.cell), p.rot)
                x0, y0, x1, y1 = min(x0, p.x), min(y0, p.y), max(x1, p.x), max(y1, p.y)
            else:
                out[f"uGarb{i}"] = (0.0, -99.0, 0.0, 0.0)
        out["uGarbBox"] = (x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3)       # Hüllrechteck der Teilchen (Kopf-Einheiten)
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        out = []

        def txt(text, size, x, y, color, alpha):
            """Text mit dunklem Schatten (warmes Zimmer: rotbraun); gleiche Größe, sonst laufen die Buchstaben auseinander."""
            out.append((text, size, x + 0.0014, y - 0.0025, (45, 12, 8), alpha * 0.9))
            out.append((text, size, x, y, color, alpha))

        gold, cream, green = (255, 215, 110), (255, 244, 220), (150, 240, 150)
        txt("D E R   W E I H N A C H T S M A N N", 0.022, 0.5, 0.972, gold, 0.5 + 0.35 * self.awake)
        laughing = self._laughing(now)
        if laughing and now >= self.line_t0 and self.line:
            k = now - self.line_t0
            n = min(len(self.line), int(k * 26))
            a = min(1.0, (HOHO_SECONDS - (now - self.hoho_t0)) / 1.0)
            txt(self.line[:n], 0.03, 0.5, 0.1, gold, 0.95 * a)
        bk = now - self.burp_t0
        burp_txt = 0.0 <= bk < BURP_STREAM[1]
        book_k = now - self.book_t0
        if burp_txt:                                                     # die Plätzchen haben die Zeile für sich
            if bk < BURP_SEQ[0][1]:
                n = self.cookie_base + 1 + min(len(COOKIE_CELLS) - 1, int(bk / COOKIE_STEP))
                txt(f"PLÄTZCHEN NR. {n}", 0.03, 0.5, 0.845, cream, 0.9)
            elif bk < BURP_STREAM[0] - 0.2:
                txt("DAS WAR EINS ZU VIEL.", 0.03, 0.5, 0.845, green, 0.9)
            else:
                txt("Z U   V I E L E   P L Ä T Z C H E N", 0.032, 0.5, 0.845, green, 0.6 + 0.4 * abs(math.sin(t * 9.0)))
        elif now - self.pop_t0 < 1.6 and now - self.last_drop < 1.6:
            txt("K L I R R !", 0.034, 0.5, 0.845, cream, 0.9 * (1.0 - (now - self.pop_t0) / 1.6))
        elif self.parade_on and self.cm is not None:
            pk = now - self.crew_pop_t0
            txt("W E R   B I N   I C H ?", 0.03, 0.5, 0.845, gold, 0.9)
            txt(self.cm.name, 0.06 + 0.012 * math.exp(-pk * 7.0), 0.5, 0.115, self.cm.color, min(1.0, pk * 12.0))
        elif now - self.parade_end_t0 < 2.6:
            txt("ICH BIN DER WEIHNACHTSMANN. GLAUBE ICH.", 0.03, 0.5, 0.845, gold, min(1.0, (2.6 - (now - self.parade_end_t0)) * 1.5))
        elif 0.0 <= book_k < BOOK_SECONDS and self.verdict:
            a = min(1.0, (BOOK_SECONDS - book_k) * 1.5)
            txt("D A S   G O L D E N E   B U C H", 0.026, 0.5, 0.845, gold, 0.85 * min(1.0, book_k * 4.0) * a)
            if book_k >= BOOK_VERDICT_AT:
                n = min(len(self.verdict), int((book_k - BOOK_VERDICT_AT) * 30))
                txt(self.verdict[:n], 0.03, 0.5, 0.1, self.verdict_color, 0.95 * a)
            else:
                txt("ER BLÄTTERT" + "." * (1 + int(book_k * 5.0) % 3), 0.024, 0.5, 0.1, cream, 0.7)
        elif self.cm is not None and now - self.crew_t0 < 6.0:
            ck = now - self.crew_t0
            a = min(1.0, ck * 4.0) * min(1.0, (6.0 - ck) * 1.2)
            txt("DER WEIHNACHTSMANN IST HEUTE  " + self.cm.name, 0.03, 0.5, 0.845, self.cm.color, a)
            if self.cm.line:
                txt(self.cm.name + " " + self.cm.line, 0.02, 0.5, 0.8, cream, 0.85 * a)
        elif self.costume >= 0 and now - self.costume_t0 < 5.0:
            ck = now - self.costume_t0
            txt("HEUTE MIT:  " + COSTUME_NAMES[self.costume], 0.028, 0.5, 0.845, gold, min(1.0, ck * 4.0) * min(1.0, (5.0 - ck) * 1.2))
        elif now - self.burst_t0 < 1.8:
            txt("L A M E T T A !", 0.03, 0.5, 0.845, gold, 0.9 * (1.0 - (now - self.burst_t0) / 1.8))
        ak = now - self.after_t0
        if 0.0 <= ak < 2.8:
            txt(self.after_line, 0.03, 0.5, 0.1, cream, min(1.0, ak * 4.0) * min(1.0, (2.8 - ak) * 1.5))
        if self.awake < 0.5:                                             # Schlaf: Zzz steigt neben der Mütze auf
            for i in range(3):
                k = (t * 0.25 + i / 3.0) % 1.0
                out.append(("Z" if i == 0 else "z", 0.035 + 0.03 * k, self.frame[0] + 0.1 + 0.07 * k + 0.01 * math.sin(t * 2.0 + i),
                            self.frame[1] + 0.14 + 0.22 * k, (200, 215, 255), (1.0 - self.awake) * 0.9 * math.sin(k * math.pi)))
        if self.awake > 0.3:
            name = ("KANN SICH NICHT ENTSCHEIDEN:  " if now < self.salvo_until else "STIMMUNG:  ") + GESTURE_NAMES[self.pose]
        else:
            name = "SCHLÄFT. BITTE NICHT VOR DEM 24. WECKEN."
        txt(name, 0.02, 0.5, 0.03, (255, 226, 190), 0.5 + 0.4 * min(1.0, (now - self.pose_t0) / 0.3))
        return out
