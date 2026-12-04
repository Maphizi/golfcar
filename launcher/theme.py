"""Thema des ganzen Programms: Liste aus config/themes.toml, Auswahl in logs/theme.txt.

    from launcher import theme
    theme.current()          -> dict des gewählten Themas (name, title, color_a, ...)
    theme.set_current(name)  -> speichert die Wahl
    theme.selectable()       -> Themen für den Taxistand (ohne die, deren Bildsatz noch fehlt: needs)
    theme.content()          -> Inhaltssatz des Themas ("space"); Standard ist das Thema mit default = true
Modi bekommen den Namen zusätzlich als Umgebungsvariable KITT_THEME.
"""
from __future__ import annotations

import os

from . import config

STATE = config.ROOT / "logs" / "theme.txt"


def themes() -> list[dict]:
    try:
        return list(config._load("themes.toml").get("themes", []))
    except Exception:
        return []


def selectable() -> list[dict]:
    """Themen, die am Taxistand wählbar sind: `needs = "<datei>"` in themes.toml blendet ein Thema aus, solange die Datei
    fehlt (Bildsatz noch nicht da). Über KITT_THEME / kittctl bleibt es erreichbar."""
    return [t for t in themes() if not t.get("needs") or (config.ROOT / str(t["needs"])).exists()]


def current_name() -> str:
    env = os.environ.get("KITT_THEME", "")
    if env:
        return env
    try:
        return STATE.read_text().strip()
    except OSError:
        return ""


def current() -> dict:
    all_ = themes()
    if not all_:
        return {"name": "default", "title": "KITT-CART", "tagline": "", "color_a": [0.95, 0.8, 0.25],
                "color_b": [0.15, 0.45, 0.85], "tint": [0.95, 0.75, 0.25], "cover_style": 0}
    name = current_name()
    for t in all_:
        if t.get("name") == name:
            return t
    return default_theme()


def default_theme() -> dict:
    """Thema mit default = true (sonst das erste): gilt, solange nichts gewählt wurde."""
    all_ = themes()
    for t in all_:
        if t.get("default"):
            return t
    return all_[0] if all_ else {"name": "default", "title": "KITT-CART", "tagline": "", "color_a": [0.95, 0.8, 0.25],
                                 "color_b": [0.15, 0.45, 0.85], "tint": [0.95, 0.75, 0.25], "cover_style": 0}


def content() -> str:
    """Inhaltssatz des aktuellen Themas ("space"), für Modi, die je Thema andere Inhalte zeigen."""
    return str(current().get("content", "space"))


def set_current(name: str) -> None:
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(name)
    except OSError:
        pass
