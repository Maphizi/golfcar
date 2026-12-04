"""Die Crew des Regenbogenlands: Marcs Kumpels als Trickfilmfiguren (config/crew.toml, docs/rainbow_plan.md Runde 2).

Zwei Bögen unter assets/rainbow/, je Mitglied eine Reihe (Reihe = Platz in crew.toml), vier Spalten:
  crew_heads.png  Zellen 256x256, Kopf frontal:   0 lächelt, 1 lacht, 2 erschrocken, 3 zwinkert
  crew_body.png   Zellen 256x384, ganze Figur im Einhorn-Strampler, Fußpunkt unten:
                  0 winkt, 1 jubelt, 2 sitzt (Picknick), 3 reitet auf dem Hüpf-Einhorn, von hinten, schaut zurück
Zelle im Shader: Spalte + 4 * Reihe (Reihe 0 = oberste Reihe des Bilds; `load_rgba` liefert Zeile 0 unten, also liegt
Reihe r im Bereich v = 1 - (r + 1) / rows .. 1 - r / rows). `rows` gehört als Uniform in den Shader.
Mitglieder, deren Reihe im Bogen leer ist (Rohbild fehlt noch), zählen nicht. Ohne Bögen ist die Crew leer und
`bool(crew)` falsch: die Szenen laufen dann wie ohne Crew (zum Testen: KITT_NO_CREW=1).
"""
from __future__ import annotations

import logging
import os
import tomllib
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from launcher import config as lcfg
from visualizers.engine import images

log = logging.getLogger("crew")

ASSETS = lcfg.ROOT / "assets" / "rainbow"
CONFIG = lcfg.ROOT / "config" / "crew.toml"
COLS = 4
HEAD_CELL = 256
BODY_W, BODY_H = 256, 384
H_SMILE, H_LAUGH, H_SHOCK, H_WINK = 0, 1, 2, 3
B_WAVE, B_CHEER, B_SIT, B_RIDE = 0, 1, 2, 3
MAX_ROWS = 8
SUITS = {"pink": (255, 130, 190), "mint": (120, 235, 190), "yellow": (255, 225, 110), "skyblue": (120, 200, 255),
         "lilac": (200, 160, 255), "orange": (255, 170, 90), "red": (255, 110, 110), "green": (140, 230, 120)}


@dataclass(frozen=True)
class Member:
    id: int
    row: int                 # Reihe in beiden Bögen
    name: str                # Anzeigename, groß
    nick: str                # Spitzname (sonst der Name)
    line: str                # Eigenheit, darf leer sein
    color: tuple             # Farbe des Stramplers (RGB 0..255), für Einblendungen
    has_body: bool           # Reihe im Körperbogen ist gefüllt

    def head(self, col: int = H_SMILE) -> int:
        return col + COLS * self.row

    def body(self, col: int = B_WAVE) -> int:
        return col + COLS * self.row


class Crew:
    def __init__(self, members: list[Member], rows: int, heads, body) -> None:
        self.members = members
        self.rows = max(1, rows)
        self.heads = heads               # RGBA (Zeile 0 unten) oder None
        self.body = body
        self.with_body = [m for m in members if m.has_body]
        self.costume = ""                # Körperbogen: "" = Einhorn-Strampler, "xmas" = Weihnachtskostüm

    def __bool__(self) -> bool:
        return bool(self.members)

    def __len__(self) -> int:
        return len(self.members)

    def pick(self, rng, avoid=(), body: bool = False) -> Member | None:
        """Zufälliges Mitglied, möglichst keins aus `avoid` (Mitglieder oder Reihen); body = nur mit Körperbild."""
        pool = self.with_body if body else self.members
        if not pool:
            return None
        skip = {a.row if isinstance(a, Member) else a for a in avoid}
        fresh = [m for m in pool if m.row not in skip]
        return rng.choice(fresh or pool)

    def names(self) -> list[str]:
        return [m.name for m in self.members]


def entries() -> list[dict]:
    """Rohe Einträge aus crew.toml (auch ohne Bilder), höchstens MAX_ROWS."""
    try:
        with open(CONFIG, "rb") as fh:
            return list(tomllib.load(fh).get("crew", []))[:MAX_ROWS]
    except (OSError, tomllib.TOMLDecodeError) as exc:
        log.warning("crew.toml nicht lesbar: %s", exc)
        return []


def _filled(atlas, rows: int, row: int) -> bool:
    if atlas is None:
        return False
    ch = atlas.shape[0] // rows
    y0 = (rows - 1 - row) * ch                  # Zeile 0 liegt unten
    return bool((atlas[y0:y0 + ch, :, 3] > 40).any())


@lru_cache(maxsize=4)
def load(variant: str = "") -> Crew:
    """variant "xmas": Figuren im Weihnachtskostüm aus assets/xmas/crew_body.png (gleiche vier Posen: winkt, jubelt,
    sitzt mit Tasse, fährt von hinten gesehen Rodel); fehlt der Bogen, kommen die Figuren im Einhorn-Strampler.
    Die Köpfe sind in allen Themen dieselben. `crew.costume` sagt, welcher Körperbogen geladen ist ("" oder "xmas")."""
    ent = [] if os.environ.get("KITT_NO_CREW") else entries()        # KITT_NO_CREW=1: Test ohne Crew
    rows = len(ent)
    hp, bp = ASSETS / "crew_heads.png", ASSETS / "crew_body.png"
    costume = ""
    vp = lcfg.ROOT / "assets" / variant / "crew_body.png" if variant else None
    if vp is not None and vp.exists():
        bp, costume = vp, variant
    heads = images.load_rgba(hp) if rows and hp.exists() else None
    body = images.load_rgba(bp) if rows and bp.exists() else None
    if heads is not None and heads.shape[0] % rows:
        log.warning("crew_heads.png passt nicht zu %d Einträgen in crew.toml", rows)
        heads = None
    if body is not None and body.shape[0] % rows:
        body = None
    members = []
    for row, e in enumerate(ent):
        if not _filled(heads, rows, row):
            continue
        name = str(e.get("name") or f"KUMPEL {row + 1}").upper()
        members.append(Member(id=int(e.get("id", row + 1)), row=row, name=name,
                              nick=str(e.get("nick") or name).upper(), line=str(e.get("line") or ""),
                              color=SUITS.get(str(e.get("suit", "")).lower(), (255, 200, 230)),
                              has_body=_filled(body, rows, row)))
    if members:
        log.info("Crew: %s", ", ".join(m.name for m in members))
    crew = Crew(members, rows, heads if members else None, body if members else None)
    crew.costume = costume
    return crew
