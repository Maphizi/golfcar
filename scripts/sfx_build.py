#!/usr/bin/env python3
"""Hupe und Effekte je Thema synthetisch erzeugen (keine Fremddateien): assets/sfx/<thema>_horn.wav und
<thema>_fx1..3.wav, 22050 Hz, mono, 16 Bit. Aufruf: .venv/bin/python scripts/sfx_build.py (auch in update.sh).
Abgespielt über launcher/sfx.py (Aktionen "horn" und "fx" in config/keymap.toml)."""
from __future__ import annotations

import math
import random
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "sfx"
SR = 22050
rng = random.Random(7)


def t(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


def env(n: int, a: float = 0.01, d: float = 0.1, s: float = 0.7, r: float = 0.2) -> np.ndarray:
    """ADSR in Sekunden (Release liegt am Ende innerhalb der Länge)."""
    x = np.ones(n)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    if na:
        x[:na] = np.linspace(0, 1, na)
    if nd:
        x[na:na + nd] = np.linspace(1, s, nd)
        x[na + nd:] = s
    if nr and nr < n:
        x[-nr:] *= np.linspace(1, 0, nr)
    return x


def saw(f, tt): return 2.0 * ((f * tt) % 1.0) - 1.0
def square(f, tt): return np.sign(np.sin(2 * np.pi * f * tt))
def sine(f, tt): return np.sin(2 * np.pi * f * tt)


def sweep(f0: float, f1: float, dur: float, wave_fn=sine, curve: float = 1.0) -> np.ndarray:
    tt = t(dur)
    k = (tt / dur) ** curve
    f = f0 + (f1 - f0) * k
    phase = np.cumsum(f) / SR
    if wave_fn is sine:
        return np.sin(2 * np.pi * phase)
    if wave_fn is saw:
        return 2.0 * (phase % 1.0) - 1.0
    return np.sign(np.sin(2 * np.pi * phase))


def noise(dur: float) -> np.ndarray:
    return np.random.default_rng(3).uniform(-1, 1, int(SR * dur))


def lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = a * acc + (1 - a) * v
        y[i] = acc
    return y


def highpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    return x - lowpass(x, cutoff)


def echo(x: np.ndarray, delay: float, gain: float, n: int = 3) -> np.ndarray:
    out = x.copy()
    d = int(delay * SR)
    for k in range(1, n + 1):
        if d * k < len(x):
            out[d * k:] += x[:-d * k] * gain ** k
    return out


def clip(x: np.ndarray, drive: float) -> np.ndarray:
    return np.tanh(x * drive) / math.tanh(drive)


def norm(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def write(name: str, x: np.ndarray) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = (np.clip(norm(x), -1, 1) * 32767).astype(np.int16)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(f"  {name}.wav  {len(x) / SR:.2f} s")


def vib(tt: np.ndarray, rate: float, depth: float) -> np.ndarray:
    return 1.0 + depth * np.sin(2 * np.pi * rate * tt)


# ---- Space-Taxi: Raumschiff-Klaxon, Laser, Warp, Roboter-Piepsen
def spacetaxi() -> None:
    tt = t(1.4)
    a = saw(440 * vib(tt, 6, 0.02), tt) * (tt < 0.7) + saw(330 * vib(tt, 6, 0.02), tt) * (tt >= 0.7)
    a += 0.6 * saw(443, tt) * (tt < 0.7) + 0.6 * saw(332, tt) * (tt >= 0.7)      # Chorus
    a += 0.5 * sine(110, tt)
    a = lowpass(clip(a, 2.0), 2500) * env(len(tt), 0.02, 0.05, 0.9, 0.25)
    write("spacetaxi_horn", echo(a, 0.12, 0.35, 2))
    tt2 = t(1.2)                                                           # zweiter Ton: tiefes Schiffshorn mit Aufwärtsglissando
    f2 = 165 * (1.0 + 0.08 * np.clip(tt2 * 4, 0, 1)) * vib(tt2, 5, 0.01)
    b = saw(f2, tt2) + 0.6 * saw(f2 * 1.01, tt2) + 0.7 * sine(f2 * 0.5, tt2)
    write("spacetaxi_horn2", echo(lowpass(clip(b, 2.5), 1800) * env(len(tt2), 0.05, 0.1, 0.9, 0.3), 0.15, 0.35, 2))
    write("spacetaxi_fx1", sweep(2200, 180, 0.35, square, 0.6) * env(int(SR * 0.35), 0.005, 0.05, 0.6, 0.1))
    w = lowpass(noise(1.6), 900) * np.linspace(0.2, 1.0, int(SR * 1.6)) ** 2 + 0.5 * sweep(90, 1400, 1.6, sine, 2.0)
    write("spacetaxi_fx2", w * env(int(SR * 1.6), 0.1, 0.1, 1.0, 0.3))
    beeps = np.zeros(int(SR * 1.0))
    for k in range(6):
        f0 = rng.choice((660, 880, 990, 1320, 1760))
        seg = square(f0, t(0.09)) * env(int(SR * 0.09), 0.003, 0.02, 0.8, 0.03)
        i = int(k * 0.15 * SR)
        beeps[i:i + len(seg)] += seg * 0.8
    write("spacetaxi_fx3", lowpass(beeps, 4000))


# ---- Cyberpunk: verzerrte Sirenen-Hupe, Glitch, Alarm, Synth-Stab
def cyber() -> None:
    tt = t(1.5)
    f = 180 * (1.0 + 0.08 * np.sin(2 * np.pi * 2.5 * tt))
    a = saw(f, tt) + saw(f * 1.5, tt) * 0.8 + saw(f * 0.5, tt) * 0.5
    a = clip(a, 6.0) * env(len(tt), 0.01, 0.1, 0.9, 0.2)
    write("cyber_horn", echo(lowpass(a, 3000), 0.09, 0.3, 2))
    s2 = np.concatenate([sweep(500, 1100, 0.35, saw, 1.0), sweep(1100, 500, 0.35, saw, 1.0)] * 2)   # zweiter Ton: Sirene auf/ab
    write("cyber_horn2", echo(lowpass(clip(s2, 3.0), 2800) * env(len(s2), 0.01, 0.05, 0.95, 0.15), 0.08, 0.3, 2))
    g = np.zeros(int(SR * 0.7))
    for k in range(10):
        dur = rng.uniform(0.02, 0.07)
        seg = (square(rng.choice((120, 240, 480, 960, 1920)), t(dur)) if rng.random() < 0.6 else noise(dur)) * 0.9
        i = int(rng.uniform(0.0, 0.62) * SR)
        g[i:i + len(seg)] += seg[:len(g) - i]
    write("cyber_fx1", highpass(g, 300))
    tt = t(1.2)
    alarm = square(np.where((tt % 0.3) < 0.15, 800.0, 600.0), tt) * env(len(tt), 0.005, 0.0, 1.0, 0.1)
    write("cyber_fx2", lowpass(alarm, 3500) * 0.8)
    tt = t(1.1)
    chord = sum(saw(f0 * vib(tt, 5, 0.004), tt) for f0 in (110, 130.8, 164.8, 220)) + 0.4 * sine(55, tt)
    write("cyber_fx3", echo(lowpass(clip(chord, 3.0), 1800) * env(len(tt), 0.005, 0.25, 0.3, 0.5), 0.15, 0.4, 3))


# ---- Zurück in die Zukunft: Autohupe (Terz) mit Flux-Brummen, Zeitkreis-Piepser, Donner, Knistern
def future() -> None:
    tt = t(1.1)
    a = sum(w * (saw(f0 * h, tt) if h == 1 else sine(f0 * h, tt)) for f0 in (370, 466) for h, w in ((1, 1.0), (2, 0.5), (3, 0.25)))
    a = lowpass(clip(a, 1.8), 2200) + 0.35 * sine(60, tt) * (1 + 0.5 * np.sin(2 * np.pi * 7 * tt))
    write("future_horn", a * env(len(tt), 0.03, 0.05, 0.95, 0.2))
    honk = a[: int(0.28 * SR)] * env(int(0.28 * SR), 0.01, 0.03, 0.9, 0.08)   # zweiter Ton: kurzes Doppelhupen
    gap = np.zeros(int(0.12 * SR))
    write("future_horn2", np.concatenate([honk, gap, honk]))
    b = np.zeros(int(SR * 1.3))
    for k, f0 in enumerate((880, 1100, 1320)):
        seg = sine(f0, t(0.12)) * env(int(SR * 0.12), 0.005, 0.03, 0.7, 0.05)
        i = int(k * 0.2 * SR)
        b[i:i + len(seg)] += seg
    ding = (sine(2093, t(0.7)) + 0.5 * sine(4186, t(0.7))) * env(int(SR * 0.7), 0.002, 0.3, 0.2, 0.3)
    b[int(0.6 * SR):int(0.6 * SR) + len(ding)] += ding * 0.8
    write("future_fx1", b)
    th = lowpass(noise(2.2), 180) * np.exp(-t(2.2) * 1.6) * (1 + 0.6 * lowpass(noise(2.2), 6))
    th[:int(0.05 * SR)] += highpass(noise(0.05), 800) * 2.0
    write("future_fx2", echo(th, 0.2, 0.5, 2))
    cr = highpass(noise(0.9), 1500) * (lowpass(noise(0.9), 40) > 0.05) * np.exp(-t(0.9) * 2.0)
    write("future_fx3", cr + 0.3 * sine(50, t(0.9)) * np.exp(-t(0.9) * 3.0))


# ---- Natur: Alphorn, Eule, Frosch, Windspiel
def green() -> None:
    tt = t(1.6)
    f = 130.8 * vib(tt, 4.5, 0.006)
    a = sum(sine(f * h, tt) / h for h in range(1, 7))
    write("green_horn", lowpass(a, 1500) * env(len(tt), 0.12, 0.2, 0.85, 0.35))
    ku = np.zeros(int(SR * 1.3))                                            # zweiter Ton: Kuckuck (zwei Terzen)
    for i0, f0 in ((0.0, 740.0), (0.35, 587.0), (0.6, 740.0), (0.95, 587.0)):
        seg = sine(f0, t(0.18))
        seg = seg * env(len(seg), 0.02, 0.05, 0.7, 0.08)
        i = int(i0 * SR)
        ku[i:i + len(seg)] += seg
    write("green_horn2", echo(lowpass(ku, 2500), 0.25, 0.3, 2))
    hoot = np.zeros(int(SR * 1.0))
    for i0, dur in ((0.0, 0.3), (0.45, 0.45)):
        seg = sweep(400, 340, dur, sine, 0.5) * env(int(SR * dur), 0.04, 0.05, 0.8, 0.12)
        i = int(i0 * SR)
        hoot[i:i + len(seg)] += seg
    write("green_fx1", lowpass(hoot, 900))
    tt = t(0.55)
    frog = saw(95 * (1 + 0.1 * tt), tt) * (np.sin(2 * np.pi * 28 * tt) > 0) * env(len(tt), 0.01, 0.1, 0.8, 0.1)
    write("green_fx2", lowpass(frog, 1200))
    chime = np.zeros(int(SR * 2.2))
    for k, f0 in enumerate((1760, 2217, 2637, 3322, 2093)):
        dur = 1.4
        seg = (sine(f0, t(dur)) + 0.3 * sine(f0 * 2.76, t(dur))) * np.exp(-t(dur) * 2.5)
        i = int(rng.uniform(0.0, 0.7) * SR)
        chime[i:i + len(seg)] += seg * 0.6
    write("green_fx3", chime)




# ---- Regenbogenland: Fahrradklingel, Spielzeughupe, Feenstaub, Rutschpfeife, Boing
def rainbow() -> None:
    bell = np.zeros(int(SR * 1.3))                                          # Hupe: zweimal Fahrradklingel
    for i0 in (0.0, 0.32):
        dur = 0.9
        seg = (sine(2350, t(dur)) + 0.6 * sine(3120, t(dur)) + 0.3 * sine(4700, t(dur))) * np.exp(-t(dur) * 7.0)
        i = int(i0 * SR)
        bell[i:i + len(seg)] += seg
    write("rainbow_horn", echo(bell, 0.11, 0.25, 2))
    toot = np.zeros(int(SR * 0.9))                                          # zweiter Ton: Spielzeughupe, drei Stöße
    for i0, f0 in ((0.0, 392.0), (0.22, 392.0), (0.44, 523.0)):
        tt = t(0.18)
        seg = lowpass(square(f0 * vib(tt, 30.0, 0.02), tt), 2600) * env(len(tt), 0.01, 0.03, 0.8, 0.05)
        i = int(i0 * SR)
        toot[i:i + len(seg)] += seg
    write("rainbow_horn2", toot)
    dust = np.zeros(int(SR * 1.6))                                          # Feenstaub: perlende Glöckchen aufwärts
    for k in range(14):
        f0 = 1568.0 * 2 ** (rng.choice([0, 2, 4, 7, 9, 12, 14, 16]) / 12.0)
        dur = 0.5
        seg = (sine(f0, t(dur)) + 0.25 * sine(f0 * 3.01, t(dur))) * np.exp(-t(dur) * 9.0)
        i = int((k * 0.07 + rng.uniform(0.0, 0.03)) * SR)
        dust[i:i + len(seg)] += seg * 0.6
    write("rainbow_fx1", echo(dust, 0.13, 0.3, 2))
    up = sweep(350, 1700, 0.45, sine, 0.7) * env(int(SR * 0.45), 0.02, 0.05, 0.9, 0.08)   # Rutschpfeife hoch und runter
    down = sweep(1700, 300, 0.55, sine, 1.4) * env(int(SR * 0.55), 0.02, 0.05, 0.9, 0.15)
    write("rainbow_fx2", np.concatenate([up, down]))
    tt = t(0.7)                                                             # Boing: Feder mit fallender Tonhöhe
    boing = sine(180 * (1 + 0.9 * np.exp(-tt * 6.0)) * (1 + 0.25 * np.sin(2 * np.pi * 14 * tt) * np.exp(-tt * 3.0)), tt)
    write("rainbow_fx3", lowpass(boing * np.exp(-tt * 3.5), 2500))


def rainbow_attract() -> None:
    # AN: aufsteigender Glöckchen-Dreiklang mit Glitzer
    on = np.zeros(int(SR * 1.3))
    for k, f0 in enumerate((1047, 1319, 1568, 2093)):
        dur = 0.7
        seg = (sine(f0, t(dur)) + 0.3 * sine(f0 * 2.0, t(dur))) * np.exp(-t(dur) * 5.0)
        i = int(k * 0.13 * SR)
        on[i:i + len(seg)] += seg * 0.7
    write("rainbow_attract_on", echo(on, 0.12, 0.3, 2))
    # AUS: derselbe Dreiklang abwärts, dann ein kleiner Boing
    off = np.zeros(int(SR * 1.2))
    for k, f0 in enumerate((2093, 1568, 1319, 1047)):
        dur = 0.5
        seg = sine(f0, t(dur)) * np.exp(-t(dur) * 6.0)
        i = int(k * 0.11 * SR)
        off[i:i + len(seg)] += seg * 0.6
    tt = t(0.4)
    bo = sine(160 * (1 + 0.8 * np.exp(-tt * 7.0)), tt) * np.exp(-tt * 5.0)
    i = int(0.6 * SR)
    off[i:i + len(bo)] += bo * 0.8
    write("rainbow_attract_off", off)


# ---- Autopilot-Schalter: AN (Schalter runter) und AUS (Schalter hoch) ----
# ---- Weihnachten: Schlittenglocken, Glockenspiel, Schneeglitzer, Peitsche, Kirchenglocke
def _jingle(dur: float, shakes: int, lvl: float = 1.0) -> np.ndarray:
    """Schlittenschellen: viele kleine Schellen, je Schütteln ein kurzer metallischer Stoß."""
    out = np.zeros(int(SR * dur))
    freqs = [2637.0, 3136.0, 3520.0, 4186.0, 4699.0, 5274.0, 6272.0]
    for k in range(shakes):
        d = 0.16
        tt = t(d)
        seg = np.zeros(len(tt))
        for f0 in freqs:
            seg += sine(f0 * rng.uniform(0.985, 1.015), tt) * rng.uniform(0.4, 1.0)
        seg = (seg / len(freqs) + 0.25 * highpass(noise(d), 5000)) * np.exp(-tt * rng.uniform(22.0, 30.0))
        i = int((k * (dur - d) / max(1, shakes) + rng.uniform(0.0, 0.012)) * SR)
        out[i:i + len(seg)] += seg[:len(out) - i] * lvl * (1.0 if k % 2 == 0 else 0.7)
    return out


def _glock(f0: float, dur: float = 0.6) -> np.ndarray:
    tt = t(dur)
    return (sine(f0, tt) + 0.35 * sine(f0 * 2.76, tt) * np.exp(-tt * 9.0) + 0.15 * sine(f0 * 5.4, tt) * np.exp(-tt * 16.0)) * np.exp(-tt * 5.5)


def xmas() -> None:
    write("xmas_horn", echo(_jingle(1.3, 7), 0.09, 0.2, 2))                 # Hupe: Schlittenschellen
    notes = [(0.0, 659.3), (0.2, 659.3), (0.4, 659.3), (0.8, 659.3), (1.0, 659.3), (1.2, 659.3),      # zweiter Ton: Glockenspiel,
             (1.6, 659.3), (1.8, 784.0), (2.0, 523.3), (2.2, 587.3), (2.4, 659.3)]                    # der Anfang von Jingle Bells
    mel = np.zeros(int(SR * 3.3))
    for i0, f0 in notes:
        seg = _glock(f0 * 2.0, 0.8)
        i = int(i0 * SR)
        mel[i:i + len(seg)] += seg * 0.7
    write("xmas_horn2", echo(mel, 0.12, 0.2, 2))
    dust = np.zeros(int(SR * 1.7))                                          # Schneeglitzer: Glöckchen perlen abwärts
    for k in range(14):
        f0 = 3136.0 * 2 ** (-(k * 0.9 + rng.choice([0, 2, 4, 7])) / 12.0)
        seg = _glock(f0, 0.5)
        i = int((k * 0.075 + rng.uniform(0.0, 0.03)) * SR)
        dust[i:i + len(seg)] += seg * 0.55
    write("xmas_fx1", echo(dust, 0.14, 0.3, 2))
    wh = highpass(noise(0.5), 900) * sweep(0.2, 1.0, 0.5, lambda f, tt: f, 2.5) * 0.8      # Peitsche: Zischen, Knall, Schellen
    tt = t(0.12)
    crack = (noise(0.12) * np.exp(-tt * 60.0) + 0.6 * sine(190, tt) * np.exp(-tt * 40.0)) * 1.4
    whip = np.concatenate([wh, crack, np.zeros(int(SR * 0.05)), _jingle(0.7, 4, 0.8)])
    write("xmas_fx2", whip)
    tt = t(2.6)                                                             # Kirchenglocke: tiefe, unharmonische Teiltöne
    bell = np.zeros(len(tt))
    for mult, amp, dec in ((0.5, 0.5, 0.9), (1.0, 1.0, 1.2), (1.19, 0.6, 1.6), (1.5, 0.45, 2.2), (2.0, 0.5, 2.6), (2.51, 0.3, 3.4), (3.01, 0.2, 4.5)):
        bell += amp * sine(220.0 * mult, tt) * np.exp(-tt * dec)
    write("xmas_fx3", lowpass(bell * (1.0 - np.exp(-tt * 300.0)), 4000))


def xmas_attract() -> None:
    on = np.zeros(int(SR * 1.5))                                            # AN: Glockenspiel aufwärts, dann Schellen
    for k, f0 in enumerate((1047, 1319, 1568, 2093)):
        seg = _glock(f0, 0.7)
        i = int(k * 0.13 * SR)
        on[i:i + len(seg)] += seg * 0.7
    j = _jingle(0.7, 4, 0.7)
    i = int(0.6 * SR)
    on[i:i + len(j)] += j[:len(on) - i]
    write("xmas_attract_on", echo(on, 0.12, 0.25, 2))
    off = np.zeros(int(SR * 1.3))                                           # AUS: abwärts, zum Schluss ein tiefer Glockenschlag
    for k, f0 in enumerate((2093, 1568, 1319, 1047)):
        seg = _glock(f0, 0.5)
        i = int(k * 0.11 * SR)
        off[i:i + len(seg)] += seg * 0.6
    tt = t(0.7)
    low = (sine(262, tt) + 0.5 * sine(262 * 2.0, tt) + 0.3 * sine(262 * 2.51, tt)) * np.exp(-tt * 4.0)
    i = int(0.55 * SR)
    off[i:i + len(low)] += low * 0.6
    write("xmas_attract_off", off)


def spacetaxi_attract() -> None:
    # AN: Autopilot engage – aufsteigender Sweep + Bestaetigungs-Doppelton
    on = sweep(320, 880, 0.6, sine, 2.0) * env(int(SR * 0.6), 0.01, 0.05, 0.9, 0.15)
    ding = np.zeros(int(SR * 0.9))
    for k, f0 in enumerate((880, 1320)):
        seg = sine(f0, t(0.12)) * env(int(SR * 0.12), 0.003, 0.04, 0.7, 0.05)
        ding[int(k * 0.18 * SR):int(k * 0.18 * SR) + len(seg)] += seg
    combo = on * 0.7
    pad = int(SR * 0.3)
    combo = np.pad(combo, (0, max(0, len(ding) - len(combo))))
    combo[:len(ding)] += ding * 0.9
    write("spacetaxi_attract_on", combo)
    # AUS: Autopilot disengage – absteigender Sweep + dumpfer Abschluss
    off = sweep(880, 220, 0.7, sine, 0.5) * env(int(SR * 0.7), 0.005, 0.05, 0.8, 0.25)
    write("spacetaxi_attract_off", lowpass(off, 1800))


def cyber_attract() -> None:
    # AN: System-Aktivierung – saeger Synth steigt auf, kurzer Glitch-Burst
    on = sweep(80, 440, 0.5, saw, 2.5)
    on = clip(on, 4.0) * env(int(SR * 0.5), 0.01, 0.05, 0.9, 0.1)
    glitch = np.zeros(int(SR * 0.3))
    for _ in range(5):
        dur = 0.025
        i = int(rng.uniform(0, 0.25) * SR)
        seg = square(rng.choice([240, 480, 960]), t(dur)) * 0.7
        glitch[i:i + len(seg)] += seg[:len(glitch) - i]
    full = np.concatenate([on, np.zeros(int(SR * 0.05)), glitch])
    write("cyber_attract_on", lowpass(full, 3000))
    # AUS: Power-Down – Frequenz bricht ein, Noise-Burst, dann Stille
    off = sweep(440, 55, 0.6, saw, 0.4)
    off = clip(off, 3.0) * env(int(SR * 0.6), 0.005, 0.1, 0.8, 0.35)
    burst = highpass(noise(0.08), 800) * np.linspace(1, 0, int(SR * 0.08)) * 0.8
    write("cyber_attract_off", lowpass(np.concatenate([burst, off]), 2500))


def future_attract() -> None:
    # AN: Fluxkompensator laedt – Brummen baut sich auf, Entladung
    tt = t(1.0)
    charge = sine(60 + 60 * tt, tt) + 0.5 * sine(120 + 120 * tt, tt)
    charge *= np.linspace(0, 1.0, len(tt)) ** 1.5
    crack = highpass(noise(0.06), 1200) * np.linspace(1, 0, int(SR * 0.06))
    write("future_attract_on", np.concatenate([charge, crack * 2.0, np.zeros(int(SR * 0.1))]))
    # AUS: Zeitkreise deaktivieren – absteigender Heuler + Klick
    whine = sweep(1200, 180, 0.8, sine, 0.35) * env(int(SR * 0.8), 0.005, 0.05, 0.9, 0.3)
    click = sine(2000, t(0.02)) * np.linspace(1, 0, int(SR * 0.02))
    write("future_attract_off", np.concatenate([click, whine]))


def green_attract() -> None:
    # AN: Natur erwacht – aufsteigende Vogeltriller-Sequenz
    birds = np.zeros(int(SR * 1.2))
    for k in range(4):
        f0 = rng.choice([1760, 2093, 2637, 3136])
        dur = 0.15
        seg = sweep(f0, f0 * 1.4, dur, sine) * env(int(SR * dur), 0.01, 0.05, 0.7, 0.06)
        i = int(k * 0.22 * SR)
        birds[i:i + len(seg)] += seg * 0.8
    wind = lowpass(noise(1.2), 400) * 0.15 * np.linspace(0, 1, int(SR * 1.2))
    write("green_attract_on", birds + wind)
    # AUS: Natur zur Ruhe – absteigende Quinte, dann verklingendes Windspiel
    tt = t(0.5)
    settle = sine(523, tt) * 0.7 + sine(392, tt) * 0.5
    settle *= env(len(tt), 0.02, 0.05, 0.85, 0.3)
    chime = np.zeros(int(SR * 0.9))
    for k, f0 in enumerate([2093, 1760, 1319]):
        dur = 0.6
        seg = sine(f0, t(dur)) * np.exp(-t(dur) * 4.0)
        i = int(k * 0.12 * SR)
        chime[i:i + len(seg)] += seg * 0.4
    write("green_attract_off", np.concatenate([settle, chime]))

def main() -> int:
    print("Klangeffekte nach", OUT)
    spacetaxi()
    cyber()
    future()
    green()
    spacetaxi_attract()
    cyber_attract()
    future_attract()
    green_attract()
    rainbow()               # neue Themen ans Ende: der Zufallsgenerator der älteren Klänge bleibt unverändert
    rainbow_attract()
    xmas()                  # Weihnachten (nach dem Regenbogenland, siehe oben)
    xmas_attract()
    return 0


if __name__ == "__main__":
    sys.exit(main())
