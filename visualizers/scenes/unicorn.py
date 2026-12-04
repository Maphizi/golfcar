"""Das Einhorn (Taste 4 im Thema REGENBOGENLAND, Gegenstück zu HAL 3000 / Orakel).

Wolkenbühne (assets/rainbow/unicorn_scene.png) mit EINEM Einhorn, das 32 Gesten kann (assets/rainbow/unicorn_main.png,
8x4 à 256x288, immer dieselbe Figur, gleiche Lage in jeder Zelle; GESTURE_NAMES). Es steht als feste Figur groß auf der
Bühne, der Hals löst sich unten in Wolkenflausch auf. Jedes Musikmerkmal hat sein Element:
  Beat      das Einhorn nickt und wechselt die Geste (ruhig jeder 4. Beat, mittel jeder 2., wild jeder Beat), die
            Scheinwerfer der Bühne springen weiter (uStep), die Ballons hüpfen, Blinzeln alle 3-6 s
  Bass      das Einhorn atmet, der Lichtschein hinter ihm pulst
  Mitten    Kopf wiegt sich leicht, Mähne weht (Verzerrung der bunten Pixel)
  Höhen     das Horn glitzert (Sternfunken um uHorn), Glitzerstaub
  Spektrum  acht glänzende Luftballons in Regenbogenfarben unter dem Einhorn (im Shader): Größe und Höhe = Band (uBands)
  Energie   die Mähnenfarbe wandert (uHue dreht den Farbton der bunten Pixel, Weiß bleibt weiß), alle 8 Beats ein Sprung
  Drop      Konfettiknall (uBurstT), alle Ballons platzen und wachsen nach (uPopT), KOSTÜM AUF
            (assets/rainbow/unicorn_costumes.png 8x2 à 256, COSTUME_NAMES) für COSTUME_BEATS Beats, es wackelt je Beat
  Stille    das Einhorn schläft (Geste SCHLÄFT), die Bühne wird dunkel (uAwake), Zzz steigt auf
Knüppel LINKS = Küsschen und Flirt (Herzen fliegen, uKissT), RECHTS = Augenrollen und beleidigt, OBEN = Jubel, UNTEN =
schmollen (je Richtung ein Satz Gesten, nochmal = nächste). ENTER = es singt (Noten steigen auf, uSingT, eine Zeile wird
getippt). SPACE / Kippschalter AN = REGENBOGENRÜLPSER: würgen -> Maul auf -> ein Regenbogen aus sieben Bändern schießt im
Bogen aus dem Maul (uBurpT, uBurpDir) mit Süßigkeiten als Teilchen (assets/rainbow/candy_bits.png 8x2 à 128, uGarb0..15)
-> fix und fertig; BACKSPACE / Kippschalter AUS = Nahaufnahme aus. Von selbst alle 20-40 s ein Ereignis: Gesten-Salve,
Singen, Küsschen, Konfetti, Kostüm, selten der Rülpser; Kostüm auch im eigenen Takt (COSTUME_EVERY).
Test: python -m visualizers.engine unicorn --test-signal --demo; KITT_UNICORN_POSE=n hält eine Geste,
KITT_UNICORN_COSTUME=n setzt ein Kostüm auf, KITT_UNICORN_EVENT=burp|sing|kiss|drop löst nach 1 s das Ereignis aus.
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

from visualizers.engine import images

from launcher import wled

log = logging.getLogger("unicorn")
ASSETS = Path(__file__).resolve().parents[2] / "assets" / "rainbow"
HEAD_CW, HEAD_CH = 256, 288
N_GESTURES = 32
GESTURE_NAMES = ["GANZ NORMAL", "GUCKT RÜBER", "GUCKT WEG", "GUCKT HOCH", "GUCKT RUNTER", "KOPF SCHIEF", "KOPF SCHIEF",
                 "PROFIL", "PROFIL", "HOCHNÄSIG", "LAUERT", "SCHLÄFT", "ZWINKERT", "SKEPTISCH", "SCHOCK", "LÄCHELT",
                 "GRINST", "LACHT", "SCHNAUBT", "WIEHERT", "REDET", "REDET OH", "ZUNGE RAUS", "DICKE BACKEN",
                 "SCHWINDELIG", "KÜSSCHEN", "NICKT", "WÜRGT", "MAUL AUF", "REGENBOGEN", "FIX UND FERTIG", "SINGT"]
G_NEUTRAL, G_SLEEP, G_WINK, G_SMILE, G_KISS, G_DIZZY, G_SING = 0, 11, 12, 15, 25, 24, 31
G_LEFT = (25, 12, 15, 2)                # Küsschen und Flirt
G_RIGHT = (24, 13, 9, 18)               # Augenrollen und beleidigt
G_UP = (17, 31, 16, 19)                 # Jubel
G_DOWN = (23, 4, 10, 22)                # schmollen
IDLE_CALM = (0, 0, 15, 12, 1, 2, 3, 4, 5, 6, 13, 26)
IDLE_MID = IDLE_CALM + (7, 8, 9, 10, 14, 16, 20, 21, 23, 25)
IDLE_WILD = IDLE_MID + (17, 18, 19, 22, 24, 31)
COSTUME_GESTURES = (16, 17, 9, 12, 22, 31, 19, 13)
SING_CYCLE = (31, 19, 21, 20, 31, 21, 19, 17)
BURP_SEQ = ((27, 0.7), (28, 0.5), (29, 2.6), (30, 1.3))      # Geste, Dauer: würgen, Maul auf, Regenbogen, fix und fertig
BURP_STREAM = (1.2, 3.8)                # Sekunden ab Start, in denen der Regenbogen fließt
MANUAL_HOLD = 2.2                       # s, die eine Knüppel-Geste gehalten wird
N_COSTUMES = 16
COSTUME_NAMES = ["HERZBRILLE", "PARTYHUT", "KRONE", "CLOWN", "SOMBRERO", "WIKINGER", "KOCHMÜTZE", "TAUCHERBRILLE",
                 "ZAUBERHUT", "COWBOY", "KOPFHÖRER", "3D-BRILLE", "WRESTLER", "ASTRONAUT", "GOLFKAPPE", "PIRAT"]
# Wo das Kostüm sitzt: "hat" = auf dem Kopf (mask_fit), "eyes" = vor den Augen (eyes_fit), "face" = über dem ganzen Kopf (face_fit)
COSTUME_KIND = ["eyes", "hat", "hat", "face", "hat", "hat", "hat", "eyes", "hat", "hat", "face", "eyes", "face", "face", "hat", "hat"]
COSTUME_BEATS = (8, 16)
COSTUME_MEMORY = 6
COSTUME_AUTO_AFTER = 120.0              # s ohne Drop: Kostüm kommt auch über die Ereignis-Automatik
COSTUME_EVERY = (45.0, 90.0)            # eigener Takt: so oft zieht es sich bei Musik von selbst um
N_GARB = 16
GARB_GRAVITY = 3.2                      # in Kopf-Einheiten je s²
GARB_FLOOR = -2.9                       # unterhalb (Kopf-Einheiten) verschwinden die Teile
SING_SECONDS = 6.0
KISS_SECONDS = 2.2
SALVO_SECONDS = 2.0
BURST_SECONDS = 3.5
POP_SECONDS = 6.0                       # so lange dauert Platzen + Nachwachsen aller Ballons
AUTO_EVENT = (20.0, 40.0)
AUTO_BURP_GAP = 90.0                    # Rülpser von selbst frühestens alle 90 s
HUE_STEP = 0.9                          # Farbschritt der Mähne alle 8 Beats (Bogenmaß)
SING_LINES = [
    "LA LA LAAA! ICH KENNE DEN TEXT NICHT!", "ICH BIN SO SCHÖÖÖN, ICH BIN SO TOLL!", "SIEBEN FARBEN HAT MEIN HAAR, TRALLALA!",
    "OH GLITZER, MEIN GLITZER, DU KLEBST ÜBERALL!", "WER HAT AN DER MÄHNE GEDREHT? ICH WAR'S!", "LOCH NEUNZEHN, DU SCHÖNES LOCH!",
    "HEUTE SING ICH, MORGEN AUCH, ÜBERMORGEN WIEDER!", "ALLE MEINE GUMMIBÄRCHEN SCHWIMMEN IN DEM TEE!",
    "ICH KANN DAS HOHE C! ICH KANN ES NICHT! EGAL!", "ZUCKERWATTE, ZUCKERWATTE, RUNDHERUM!",
    "DER FARBDIEB KRIEGT MICH NIIIICHT! HOFFENTLICH!", "EIN LIED FÜR DICH. ES HAT 40 STROPHEN.",
]
BURP_AFTER = ["ENTSCHULDIGUNG.", "DAS WAR DER LOLLI.", "HUCH. DA WAR NOCH LILA DRIN.", "BESSER RAUS ALS REIN.",
              "ZU VIELE GUMMIBÄRCHEN.", "DAS BLEIBT UNTER UNS.", "SCHMECKT RÜCKWÄRTS NACH ERDBEERE."]


def _load_rgba(path) -> np.ndarray | None:
    """Bild als RGBA (Zeile 0 unten, für GL) aus dem npy-Cache (visualizers.engine.images)."""
    return images.load_rgba(path)


class Candy:
    """Eine Süßigkeit aus dem Maul: Lage/Geschwindigkeit in Kopf-Einheiten (d-Raum des Shaders, y nach oben)."""
    __slots__ = ("x", "y", "vx", "vy", "cell", "rot", "spin", "alive")

    def __init__(self, rng: random.Random, mouth: tuple[float, float], side: float):
        self.x, self.y = mouth[0] + rng.uniform(-0.04, 0.04), mouth[1] + rng.uniform(-0.03, 0.03)
        self.vx = side * rng.uniform(0.3, 1.5) + rng.uniform(-0.25, 0.25)       # fliegt mit dem Regenbogen zur Seite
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
        self.scene = _load_rgba(ASSETS / "unicorn_scene.png")
        self.heads = _load_rgba(ASSETS / "unicorn_main.png")
        self.costumes = _load_rgba(ASSETS / "unicorn_costumes.png")
        self.candy_tex = _load_rgba(ASSETS / "candy_bits.png")
        vec = lambda name, std: tuple(float(v) for v in scene_cfg.get(name, std))
        self.frame = vec("frame", [0.5, 0.56, 0.34])            # Einhorn: x, y Mitte, Breite
        self.mask_fit = vec("mask_fit", [0.0, 0.3, 0.6])        # Hut auf dem Kopf: dx, dy, Größe (Kopf-Einheiten)
        self.eyes_fit = vec("eyes_fit", [0.0, 0.05, 0.45])      # Brille vor den Augen
        self.face_fit = vec("face_fit", [0.0, 0.0, 0.8])        # Kostüm über dem ganzen Kopf (Clown, Helm, Maske)
        self.mouth = vec("mouth", [0.0, -0.3])                  # Maul (Kopf-Einheiten)
        self.horn = vec("horn", [0.0, 0.9])                    # Hornspitze (Kopf-Einheiten): Glitzer, bleibt golden
        self.balloons = vec("balloons", [0.17, 0.83, 0.2, 0.05])   # Ballons: x erster, x letzter, y Grundhöhe, Grundradius
        self.garland = vec("garland", [0.9, 0.05])              # Lichterkette im Shader: y, Durchhang (y = 0: aus)
        self.auto_event = vec("auto_event", AUTO_EVENT)
        self.seed = self.rng.uniform(1.0, 100.0)
        now = time.monotonic()
        self.last = now
        self.bass_s = self.mid_s = self.high_s = 0.0
        self.energy = 0.0
        self.live_s = 0.0
        self.bands = [0.0] * 8
        # Beat
        self.step = 0                                   # Beat-Schritt 0..7 (Scheinwerfer, Ballons)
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
        self.big_t0 = -100.0                            # letztes großes Ereignis (LED-Welle)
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
        self.hue = 0.0                                  # Mähnenfarbe (Bogenmaß, wandert)
        self.hue_target = 0.0
        self.awake = 0.0
        self.bob = 0.0
        self.flow = 0.0                                 # LED: fortlaufender Wert in Kettenlängen
        self.sing_t0 = -100.0
        self.line = ""
        self.line_t0 = -10.0
        self.kiss_t0 = -100.0
        self.after_line = ""
        self.after_t0 = -100.0
        # Kostüm
        self.costume = -1
        self.costume_k = 0.0
        self.costume_t0 = -100.0
        self.costume_off_beat = -1
        self.costume_recent: list[int] = []
        self.costume_next = now + self.rng.uniform(*COSTUME_EVERY) * (0.3 if demo else 1.0)
        self.wobble = 0.0
        # Regenbogenrülpser
        self.burp_t0 = -100.0
        self.last_burp = -100.0
        self.burp_dir = 1.0
        self.candies: list[Candy] = []
        self.candy_acc = 0.0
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
        self.force_pose = int(env["KITT_UNICORN_POSE"]) % N_GESTURES if env.get("KITT_UNICORN_POSE", "").isdigit() else -1
        self.force_costume = int(env["KITT_UNICORN_COSTUME"]) % N_COSTUMES if env.get("KITT_UNICORN_COSTUME", "").isdigit() else -1
        self.force_event = env.get("KITT_UNICORN_EVENT", "")
        self.force_event_at = now + 1.0
        log.info("Das Einhorn: Bühne %s, Gesten %s, Kostüme %s, Süßigkeiten %s",
                 *("ok" if a is not None else "fehlt" for a in (self.scene, self.heads, self.costumes, self.candy_tex)))

    # -- Gesten ------------------------------------------------------------
    def set_pose(self, idx: int, pop: float = 0.3, length: float = 0.15) -> None:
        """Neue Geste einblenden; pop = Stärke des Hüpfers dabei (Drop/Kostüm = 1.0)."""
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
        if idx == G_KISS:                               # Küsschen: Herzen fliegen, egal wodurch die Geste kam
            self.kiss_t0 = now

    def _burping(self, now: float) -> bool:
        return now - self.burp_t0 < sum(d for _, d in BURP_SEQ)

    def _busy(self, now: float) -> bool:
        """Rülpser oder Singen laufen: die Automatik lässt die Geste in Ruhe."""
        return self._burping(now) or now - self.sing_t0 < SING_SECONDS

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
        self.set_pose(gset[self.manual_i], pop=0.6, length=0.14)
        self.bob = 1.0
        log.info("Geste %s: %s", name, GESTURE_NAMES[self.pose])

    def _idle_pool(self) -> tuple[int, ...]:
        if self.costume >= 0:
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
        self.pose = G_NEUTRAL if self.pose == G_KISS else self.pose      # damit set_pose die Herzen neu startet
        self.set_pose(G_KISS, pop=0.6, length=0.14)
        log.info("Küsschen")

    def burst(self) -> None:
        """Konfettiknall von der Bühne."""
        now = time.monotonic()
        self.flash = max(self.flash, 0.6)
        self.burst_t0 = now
        self.big_t0 = now
        log.info("Konfetti")

    def sing(self) -> None:
        now = time.monotonic()
        if self._busy(now):
            return
        self.sing_t0 = now
        self.line = self.rng.choice(SING_LINES)
        self.line_t0 = now + 0.4
        self._led_event("unicorn_sing", now + SING_SECONDS)
        log.info("Das Einhorn singt: %s", self.line)

    # -- Kostüm / Rülpser --------------------------------------------------
    def costume_on(self, now: float, reason: str, idx: int | None = None) -> None:
        if self.costumes is None:
            return
        pool = [i for i in range(N_COSTUMES) if i not in self.costume_recent]
        self.costume = idx if idx is not None else self.rng.choice(pool or list(range(N_COSTUMES)))
        self.costume_recent.append(self.costume)
        del self.costume_recent[:-COSTUME_MEMORY]
        self.costume_t0 = now
        self.costume_off_beat = self.beat_count + self.rng.randint(*COSTUME_BEATS)
        self.wobble = 1.0
        self.big_t0 = now
        self.set_pose(self.rng.choice(COSTUME_GESTURES), pop=1.0, length=0.2)
        self._led_event("unicorn_mask", now + 3.0)
        log.info("Kostüm auf (%s): %s für %d Beats", reason, COSTUME_NAMES[self.costume], self.costume_off_beat - self.beat_count)

    def costume_off(self) -> None:
        if self.costume < 0 or self.force_costume >= 0:
            return
        log.info("Kostüm ab: %s", COSTUME_NAMES[self.costume])
        self.costume = -1
        self.costume_off_beat = -1
        self.set_pose(self.rng.choice((0, 15, 12, 30)), pop=0.5, length=0.2)

    def burp(self) -> None:
        now = time.monotonic()
        if now - self.burp_t0 < sum(d for _, d in BURP_SEQ) + 1.0:
            return
        self.burp_t0 = now
        self.last_burp = now
        self.big_t0 = now + BURP_STREAM[0]
        self.burp_dir = self.rng.choice((-1.0, 1.0))
        self.candies = []
        self.candy_acc = 0.0
        self.sing_t0 = -100.0
        self.after_line = self.rng.choice(BURP_AFTER)
        self.after_t0 = now + BURP_STREAM[1] + 0.3
        if self.costume >= 0:
            self.costume_off()
        self.set_pose(BURP_SEQ[0][0], pop=0.4, length=0.2)
        self._led_event("unicorn_burp", now + sum(d for _, d in BURP_SEQ))
        log.info("Regenbogenrülpser")

    def _burp_tick(self, now: float, dt: float) -> None:
        k = now - self.burp_t0
        if k < sum(d for _, d in BURP_SEQ):
            acc = 0.0
            for g, d in BURP_SEQ:
                acc += d
                if k < acc:
                    if self.pose != g and now - self.pose_t0 > 0.1:
                        self.set_pose(g, pop=0.5, length=0.18)
                    break
            if BURP_STREAM[0] <= k < BURP_STREAM[1]:
                self.candy_acc += dt * (10.0 + 10.0 * self.energy)
                while self.candy_acc >= 1.0 and len(self.candies) < N_GARB:
                    self.candy_acc -= 1.0
                    self.candies.append(Candy(self.rng, self.mouth, self.burp_dir))
                self.candy_acc = min(self.candy_acc, 1.0)
        for p in self.candies:
            p.vy -= GARB_GRAVITY * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.rot += p.spin * dt
            if p.y < GARB_FLOOR:
                p.alive = False
        self.candies = [p for p in self.candies if p.alive]

    def _led_event(self, profile: str, back_at: float) -> None:
        wled.apply_mode_async(profile)
        self.led_back_at = back_at

    def _drop(self, now: float) -> None:
        self.flash = 1.0
        self.burst_t0 = now
        self.pop_t0 = now
        self.big_t0 = now
        self.hue_target += self.rng.choice((1.6, -1.6, 2.4, -2.4, 3.1))
        if not self._burping(now):
            self.costume_on(now, "Drop")
            self.costume_next = now + self.rng.uniform(*COSTUME_EVERY)
        else:
            self.set_pose(19, pop=1.0, length=0.2)
        log.info("Drop: Konfetti, Ballons platzen, Mähne springt in der Farbe")

    def _beat(self, now: float) -> None:
        """Ein Beat: Scheinwerfer weiter, das Einhorn nickt, Geste nach Zählung wechseln, Kostüm wackelt / fällt ab."""
        self.last_beat = now
        self.beat_pulse = 1.0
        self.beat_count += 1
        self.step = (self.step + 1) % 8
        self.step_t0 = now
        self.flow += 0.01
        if self.step == 0:                                               # alle 8 Beats rückt die Mähnenfarbe weiter
            self.hue_target += HUE_STEP
        self.pose_beats += 1
        self.bob = max(self.bob, 0.6 + 0.4 * self.bass_s)
        if self.costume >= 0:
            self.wobble = 1.0
            if self.beat_count >= self.costume_off_beat:
                self.costume_off()
                return
        if now < self.salvo_until or now < self.manual_until or self._busy(now) or self.force_pose >= 0:
            return
        if self.costume >= 0:
            period = 1 if self.energy > 0.3 else 2
        else:
            period = 1 if self.energy > 0.55 else (2 if self.energy > 0.3 else 4)
        if self.pose_beats >= period and now - self.pose_t0 > 0.25:
            self.random_pose(0.3 if self.costume < 0 else 0.6, 0.15)

    def _auto_event(self, now: float) -> None:
        pick = self.rng.choice(("burst", "salvo", "sing", "kiss", "salvo", "sing", "kiss", "burp", "costume"))
        if pick == "burst":
            self.burst()
        elif pick == "salvo":
            self.salvo()
        elif pick == "kiss":
            self.kiss()
        elif pick == "burp":
            if self.energy > 0.3 and now - self.last_burp > AUTO_BURP_GAP:
                self.burp()
            else:
                self.salvo()
        elif pick == "costume":
            if self.costume < 0 and self.energy > 0.4 and now - self.last_drop > COSTUME_AUTO_AFTER:
                self.costume_on(now, "von selbst")
            else:
                self.kiss()
        else:
            self.sing()

    def handle_event(self, ev) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_LEFT, pygame.K_a):
            self.gesture_dir(G_LEFT, "links (Flirt)")
        elif ev.key in (pygame.K_RIGHT, pygame.K_d):
            self.gesture_dir(G_RIGHT, "rechts (beleidigt)")
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.gesture_dir(G_UP, "oben (Jubel)")
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.gesture_dir(G_DOWN, "unten (schmollen)")
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.last_key = time.monotonic()
            self.sing()
        elif ev.key == pygame.K_SPACE:
            self.last_key = time.monotonic()
            self.burp()
            self.zoom_target = 1.0
        elif ev.key == pygame.K_BACKSPACE:
            self.zoom_target = 0.0

    # -- Engine ------------------------------------------------------------
    def led_state(self) -> dict:
        """LED-Board (Programm "rainbow"): Regenbogen wandert mit `flow`, Grundton `hue` = Mähnenfarbe, Schlaf = dunkel,
        Glitzer mit den Höhen, Welle beim letzten großen Ereignis (Drop, Kostüm, Rülpser), dazu die acht Ballon-Bänder."""
        return {"flow": self.flow, "sat": 1.0, "level": 0.2 + 0.8 * self.awake, "sparkle": min(1.0, self.high_s * 1.3),
                "burst_t0": self.big_t0, "hue": (self.hue / (2.0 * math.pi)) % 1.0, "bands": list(self.bands)}

    def images(self) -> dict:
        return {"uSceneTex": (self.scene if self.scene is not None else self.blank, 1),
                "uHeadTex": (self.heads if self.heads is not None else self.blank, 1),
                "uMaskTex": (self.costumes if self.costumes is not None else self.blank, 1),
                "uGarbTex": (self.candy_tex if self.candy_tex is not None else self.blank, 1)}

    def uniform_names(self):
        names = ["uSceneTex", "uHeadTex", "uMaskTex", "uGarbTex", "uSceneSize", "uHeadSize", "uMaskSize", "uGarbSize",
                 "uSeed", "uFrame", "uBalloons", "uBassS", "uMidS", "uHighS", "uEnergy", "uLive", "uBeatPulse", "uStep",
                 "uStepPhase", "uFlash", "uBurstT", "uPopT", "uAwake", "uHeadA", "uHeadB", "uHeadMix", "uHeadPop", "uHue",
                 "uSingT", "uKissT", "uFast", "uZoom", "uBands0", "uBands1", "uMaskP", "uMaskFit", "uWobble", "uMouth",
                 "uHorn", "uGarland", "uBurpT", "uBurpDir", "uNGarb", "uGarbBox"]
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
        # Figur: wach mit Musik (Stille = Schlaf), Salve, Blinzeln, Singen, Mähnenfarbe wandert
        awake_target = 1.0 if self.live_s > 0.3 else 0.0
        self.awake += (awake_target - self.awake) * min(1.0, dt / (0.8 if awake_target else 3.0))
        busy = self._busy(now)
        forced = self.force_pose >= 0
        if forced:
            self.set_pose(self.force_pose, pop=0.0, length=0.05)
        if awake_target == 0.0 and self.pose != G_SLEEP and not busy and not forced:
            self.set_pose(G_SLEEP, pop=0.1, length=0.6)
        if now < self.salvo_until and now >= self.salvo_next and not busy and not forced:
            self.salvo_next = now + SALVO_SECONDS / 6.0
            self.random_pose(0.7, 0.1)
        singing = now - self.sing_t0 < SING_SECONDS
        if singing and not forced:
            k = now - self.sing_t0
            want = SING_CYCLE[int(k * 5.0) % len(SING_CYCLE)] if k < SING_SECONDS - 0.8 else G_SMILE
            if want != self.pose and now - self.pose_t0 > 0.1:
                self.set_pose(want, pop=0.25, length=0.1)
        elif awake_target and not busy and not forced and now >= self.next_blink and now >= self.manual_until and self.costume < 0:
            self.next_blink = now + self.rng.uniform(3.0, 6.0)
            if self.pose not in (G_SLEEP, G_WINK, G_DIZZY, G_KISS):
                self.blink_from = self.pose
                self.blink_back_at = now + 0.14
                self.set_pose(G_SLEEP if self.rng.random() < 0.7 else G_WINK, pop=0.0, length=0.06)
        if self.blink_back_at > 0 and now >= self.blink_back_at:
            self.blink_back_at = -1.0
            if self.pose in (G_SLEEP, G_WINK) and awake_target:
                self.set_pose(self.blink_from, pop=0.0, length=0.06)
        if now - self.burp_t0 < sum(d for _, d in BURP_SEQ) + 6.0:
            self._burp_tick(now, dt)
        if self.force_costume >= 0 and self.costume != self.force_costume:
            self.costume_on(now, "Test", self.force_costume)
        if self.costume >= 0 and not live and now - self.costume_t0 > 4.0:
            self.costume_off()
        if now >= self.costume_next:                                      # Kostüm im eigenen Takt, nicht nur beim Drop
            self.costume_next = now + self.rng.uniform(*COSTUME_EVERY) * (0.3 if self.demo else 1.0)
            if self.costume < 0 and live and self.energy > 0.2 and not self._busy(now):
                self.costume_on(now, "Takt")
        self.costume_k += ((1.0 if self.costume >= 0 else 0.0) - self.costume_k) * min(1.0, dt / 0.22)
        self.wobble = max(0.0, self.wobble - dt / (0.5 if self.costume >= 0 else 0.25))
        self.hue_target += dt * (0.05 + 0.35 * self.energy) * live       # Mähne wandert mit der Energie
        self.hue += (self.hue_target - self.hue) * min(1.0, dt / 1.2)
        if abs(self.hue) > 50.0:                                         # Wertebereich klein halten (Shader: Winkel)
            wrap = math.copysign(8.0 * math.pi, self.hue)
            self.hue -= wrap
            self.hue_target -= wrap
        self.flow += dt * (0.01 + 0.05 * self.energy) * self.awake
        # Automatik: Ereignis von selbst, wenn 6 s keine Taste
        if now >= self.auto_next:
            self.auto_next = now + self.rng.uniform(*self.auto_event)
            if now - self.last_key > 6.0 and live and not forced:
                self._auto_event(now)
        zoom_target = max(self.zoom_target, 0.25 * self.costume_k)
        self.zoom += (zoom_target - self.zoom) * min(1.0, dt / 1.8)
        if self.led_back_at is not None and now >= self.led_back_at:
            self.led_back_at = None
            wled.apply_mode_async("unicorn")
        if self.force_event and now >= self.force_event_at:
            ev, self.force_event = self.force_event, ""
            {"burp": self.burp, "sing": self.sing, "kiss": self.kiss, "drop": lambda: self._drop(now),
             "burst": self.burst}.get(ev, lambda: None)()
        if self.demo and not forced:
            if now >= self.demo_next:
                self.demo_next = now + 7.0
                self.rng.choice((self.burst, self.salvo, self.sing, self.burp, self.kiss,
                                 lambda: self.gesture_dir(G_RIGHT, "rechts (beleidigt)"),
                                 lambda: self.gesture_dir(G_UP, "oben (Jubel)"),
                                 lambda: self.gesture_dir(G_DOWN, "unten (schmollen)")))()
                self.last_key = -100.0
            if now >= self.demo_drop_next:
                self.demo_drop_next = now + 14.0
                self._drop(now)
        # Übergang der Geste: Mischung 0..1, Hüpfer als Buckel in der Mitte
        mix = min(1.0, (now - self.pose_t0) / max(0.05, self.pose_len))
        pop = self.pose_pop * math.sin(mix * math.pi)
        size = lambda a: (float(a.shape[1]), float(a.shape[0])) if a is not None else (1.0, 1.0)
        bk = now - self.burp_t0
        cidx = self.costume if self.costume >= 0 else (self.costume_recent[-1] if self.costume_recent else 0)
        fit = {"hat": self.mask_fit, "eyes": self.eyes_fit, "face": self.face_fit}[COSTUME_KIND[cidx]]
        out = {
            "uSceneSize": size(self.scene), "uHeadSize": size(self.heads), "uMaskSize": size(self.costumes),
            "uGarbSize": size(self.candy_tex), "uSeed": self.seed, "uFrame": self.frame, "uBalloons": self.balloons,
            "uBassS": self.bass_s, "uMidS": self.mid_s, "uHighS": self.high_s, "uEnergy": self.energy, "uLive": self.live_s,
            "uBeatPulse": self.beat_pulse, "uStep": float(self.step), "uStepPhase": min(1.0, (now - self.step_t0) / 0.6),
            "uFlash": self.flash, "uBurstT": (now - self.burst_t0) if now - self.burst_t0 < BURST_SECONDS else -1.0,
            "uPopT": (now - self.pop_t0) if now - self.pop_t0 < POP_SECONDS else -1.0, "uAwake": self.awake,
            "uHeadA": float(self.pose_prev), "uHeadB": float(self.pose), "uHeadMix": mix, "uHeadPop": pop,
            "uHue": float(self.hue), "uSingT": (now - self.sing_t0) if singing else -1.0,
            "uKissT": (now - self.kiss_t0) if now - self.kiss_t0 < KISS_SECONDS else -1.0,
            "uFast": 1.0 if now < self.salvo_until else 0.0, "uZoom": self.zoom,
            "uBands0": tuple(self.bands[0:4]), "uBands1": tuple(self.bands[4:8]),
            "uMaskP": (float(cidx), self.costume_k, min(9.0, now - self.costume_t0), 0.0),
            "uMaskFit": fit, "uWobble": (self.wobble, self.bob, self.beat_pulse), "uMouth": self.mouth, "uHorn": self.horn, "uGarland": self.garland,
            "uBurpT": (bk - BURP_STREAM[0]) if BURP_STREAM[0] <= bk < BURP_STREAM[1] + 0.8 else -1.0,
            "uBurpDir": self.burp_dir, "uNGarb": float(len(self.candies)),
        }
        x0 = y0 = 99.0
        x1 = y1 = -99.0
        for i in range(N_GARB):
            if i < len(self.candies):
                p = self.candies[i]
                out[f"uGarb{i}"] = (p.x, p.y, float(p.cell), p.rot)
                x0, y0, x1, y1 = min(x0, p.x), min(y0, p.y), max(x1, p.x), max(y1, p.y)
            else:
                out[f"uGarb{i}"] = (0.0, -99.0, 0.0, 0.0)
        out["uGarbBox"] = (x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3)       # Hüllrechteck der Süßigkeiten (Kopf-Einheiten)
        return out

    def overlays(self, t: float):
        now = time.monotonic()
        out = []

        def txt(text, size, x, y, color, alpha):
            """Text mit dunklem Schatten (die Bühne ist hell); gleiche Größe, sonst laufen die Buchstaben auseinander."""
            out.append((text, size, x + 0.0014, y - 0.0025, (70, 15, 70), alpha * 0.85))
            out.append((text, size, x, y, color, alpha))

        txt("D A S   E I N H O R N", 0.022, 0.5, 0.955, (255, 170, 225), 0.55 + 0.3 * self.awake)
        singing = now - self.sing_t0 < SING_SECONDS
        if singing and now >= self.line_t0 and self.line:
            k = now - self.line_t0
            n = min(len(self.line), int(k * 26))
            a = min(1.0, (SING_SECONDS - (now - self.sing_t0)) / 1.0)
            txt(self.line[:n], 0.03, 0.5, 0.1, (255, 240, 130), 0.95 * a)
        if now - self.burst_t0 < 1.6 and now - self.last_drop < 1.6:
            txt("K O N F E T T I !", 0.032, 0.5, 0.86, (255, 150, 215), 0.9 * (1.0 - (now - self.burst_t0) / 1.6))
        elif self.costume >= 0 and now - self.costume_t0 < 5.0:
            ck = now - self.costume_t0
            txt("KOSTÜM:  " + COSTUME_NAMES[self.costume], 0.028, 0.5, 0.86, (255, 225, 110), min(1.0, ck * 4.0) * min(1.0, (5.0 - ck) * 1.2))
        bk = now - self.burp_t0
        if BURP_STREAM[0] - 0.2 <= bk < BURP_STREAM[1]:
            txt("R E G E N B O G E N R Ü L P S E R", 0.032, 0.5, 0.86, (150, 255, 180), 0.6 + 0.4 * abs(math.sin(t * 9.0)))
        ak = now - self.after_t0
        if 0.0 <= ak < 2.6:
            txt(self.after_line, 0.03, 0.5, 0.1, (255, 255, 255), min(1.0, ak * 4.0) * min(1.0, (2.6 - ak) * 1.5))
        if self.awake < 0.5:                                             # Schlaf: Zzz steigt neben dem Kopf auf
            for i in range(3):
                k = (t * 0.25 + i / 3.0) % 1.0
                out.append(("Z" if i == 0 else "z", 0.035 + 0.03 * k, self.frame[0] + 0.12 + 0.07 * k + 0.01 * math.sin(t * 2.0 + i),
                            self.frame[1] + 0.14 + 0.22 * k, (215, 225, 255), (1.0 - self.awake) * 0.9 * math.sin(k * math.pi)))
        name = GESTURE_NAMES[self.pose] if self.awake > 0.3 else "SCHLÄFT"
        name = ("KANN SICH NICHT ENTSCHEIDEN:  " if now < self.salvo_until else "STIMMUNG:  ") + name
        txt(name, 0.02, 0.5, 0.03, (255, 215, 240), 0.5 + 0.4 * min(1.0, (now - self.pose_t0) / 0.3))
        return out
