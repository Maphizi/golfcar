"""Lollipop-Casino (Taste 5 im Thema REGENBOGENLAND): drei Automaten mit je drei Walzen (slots_themes.CANDY:
SÜSSWARENLAND, EINHORNSTALL, WOLKENBÄCKEREI), Rahmen assets/slots/candy_frame.png (Zuckerstangen, Lollis, Glühbirnen).
Spiellogik, Walzen, Musik und Rahmen kommen aus slots.Controller; Shader visualizers/shaders/slots mit uStyle 4:
Zuckerstangen-Walzen, Konfetti bei jedem Gewinn, Luftballons bei großem, beim Jackpot (Regenbogen dreifach) galoppiert
das Einhorn (assets/rainbow/hero_unicorn_fig.png, 8x1 à 192, acht Galopp-Phasen) mit Regenbogenspur über die Walzen,
Drop = Regenbogenwelle. Einsatz in Bonbons.
"""
from __future__ import annotations

from launcher import config as lcfg
from visualizers.scenes import slots, slots_themes as art


class Controller(slots.Controller):
    THEMES = art.CANDY
    LED = ("candyslots", "candyslots_win", "candyslots_jackpot")
    STAKES = [("BONBON", 10, 1), ("LOLLI", 50, 5), ("TORTE", 200, 20)]
    CURRENCY = "BONBONS"
    FRAME = "candy_frame.png"
    FIGURES = lcfg.ROOT / "assets" / "rainbow" / "hero_unicorn_fig.png"
    FIG_CELLS = (0, 8)                     # Galopp (der Shader zählt die Phasen beim Jackpot selbst durch)
    STYLE = 4
    COUNTER = "candyslots_theme.txt"
    SEED_BASE = 19000
    TITLE_COLOR, SUBTITLE_COLOR, INFO_COLOR = (255, 120, 200), (120, 220, 255), (255, 235, 200)
    LOG = "Lollipop-Casino"
