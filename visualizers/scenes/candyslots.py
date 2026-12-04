"""Lollipop-Casino (Taste 5 im Thema REGENBOGENLAND): drei Automaten mit je drei Walzen (slots_themes.CANDY:
SÜSSWARENLAND, EINHORNSTALL, WOLKENBÄCKEREI), Rahmen assets/slots/candy_frame.png (Zuckerstangen, Lollis, Glühbirnen).
Spiellogik, Walzen, Musik und Rahmen kommen aus slots.Controller; Shader visualizers/shaders/slots mit uStyle 4:
Zuckerstangen-Walzen, Konfetti bei jedem Gewinn, Luftballons bei großem, beim Jackpot (Regenbogen dreifach) galoppiert
das Einhorn (assets/rainbow/hero_unicorn_fig.png, 8x1 à 192, acht Galopp-Phasen) mit Regenbogenspur über die Walzen,
Drop = Regenbogenwelle. Einsatz in Bonbons. Vierter Automat DIE CREW (`crew_machine`), sobald die Bilder der Crew da sind.
"""
from __future__ import annotations

from launcher import config as lcfg
from visualizers.engine import crew as crewlib
from visualizers.scenes import slots, slots_themes as art

CREW_FILL = ["GOLFCART", "DONUT", "KRONE", "STERN", "DIAMANT", "CUPCAKE", "LOLLI", "HERZ"]


def crew_machine() -> dict | None:
    """Vierter Automat DIE CREW: Köpfe von Marcs Kumpels (assets/slots/candy_crew.png aus scripts/crew_assets.py,
    Namen aus config/crew.toml), aufgefüllt mit Golfcart, Donut und Krone; Jackpot = alle zusammen. Nur wenn der
    Bogen und die Crew da sind."""
    crew = crewlib.load()
    if not crew or not (art.SHEET_DIR / "candy_crew.png").exists():
        return None
    names = crew.names()[:8]
    n = len(names)

    def each(*texts: str) -> list[str]:
        return [t.format(a=names[i % n], b=names[(i + 1) % n], c=names[(i + 2) % n])
                for i in range(n) for t in texts[i % len(texts):i % len(texts) + 1]]

    return {
        "name": "DIE CREW", "sheet": "candy_crew.png", "reels": 3, "keyed": True,
        "title": "DIE CREW", "subtitle": "EINER FEHLT IMMER.",
        "colors": ((1.00, 0.45, 0.75), (0.45, 0.90, 0.75)),
        "symbols": (names + CREW_FILL)[:8] + ["DIE GANZE CREW"],
        "lose": each("Verloren. {a} hat die Bonbons schon gegessen.", "Nichts. {a} zuckt mit den Schultern.",
                     "Verlust. {a} sagt, {b} war es.", "Kein Gewinn. {a} winkt trotzdem.",
                     "Nichts. {a} wollte eigentlich gar nicht mitspielen."),
        "near": each("Fast. {a} war schon da, {b} kam zu spät.", "Zwei Treffer. {a} steht noch an der Theke.",
                     "Knapp. {a} hat gezwinkert."),
        "small": each("Kleiner Gewinn. {a} gibt eine Runde Brause aus.", "Gewonnen. {a} klatscht. Allein."),
        "big": each("Drei gleiche. Dreimal {a}, das hält keiner aus.", "Gewinn. {a} hoch drei!"),
        "jackpot": ["DIE GANZE CREW dreifach. Alle da. Keiner zahlt.", "Jackpot! Die Crew ist vollzählig. Das Einhorn auch."],
        "big_text": "D R E I M A L   D E R S E L B E", "jackpot_text": "D I E   G A N Z E   C R E W",
    }


class Controller(slots.Controller):
    THEMES = art.CANDY + ([m] if (m := crew_machine()) else [])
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
