"""Kurze Anzeige des Lautstärkeknopfs im laufenden Modus ("REGLER: STIMME 60 %", "MUSIK 70 %").

Der Launcher schreibt den Text nach logs/knob_banner.txt und schickt die Taste F18 über das uinput-Gerät von
dpad_remap an den laufenden Modus; Engine (visualizers/engine/__main__.py) und HAL (kitt/hal/app.py) lesen die Datei
beim Tastendruck und zeigen den Text 2,5 s in der Bildmitte, wie "AUTOPILOT AN/AUS".
"""
from __future__ import annotations

from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "logs" / "knob_banner.txt"
KEY_NAME = "F18"
COLOR_VOICE = (255, 200, 90)      # Stimme: Bernstein
COLOR_MUSIC = (120, 200, 255)     # Musik: Hellblau


def write(text: str) -> None:
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text(text, encoding="utf-8")
    except OSError:
        pass


def read() -> tuple[str, tuple[int, int, int]]:
    """(Text, Farbe) der letzten Anzeige; leerer Text, wenn nichts da ist."""
    try:
        text = FILE.read_text(encoding="utf-8").strip()[:40]
    except OSError:
        return "", COLOR_MUSIC
    return text, (COLOR_VOICE if "STIMME" in text else COLOR_MUSIC)
