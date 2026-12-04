"""Bescherung (Taste 5 im Thema WEIHNACHTEN): drei Automaten mit je drei Walzen (slots_themes.XMAS: PLÄTZCHENDOSE,
WUNSCHZETTEL, WEIHNACHTSMARKT), Rahmen assets/slots/xmas_frame.png (Tannengirlanden, Kugeln, Zuckerstangen, Glühbirnen).
Spiellogik, Walzen, Musik und Rahmen kommen aus slots.Controller; Shader visualizers/shaders/slots mit uStyle 5:
Walzenband aus Tannensamt mit Goldfäden und Schneekristallen, Schneeflocken und Sterne bei jedem Gewinn, Geschenke fallen
bei großem, beim Jackpot (Stern dreifach) fliegt der Schlitten des Weihnachtsmanns (assets/xmas/hero_sleigh_fig.png,
8x1 à 192, acht Galopp-Phasen) mit Sternenschweif im Bogen über die Walzen, Drop = goldene Lichtwelle. Einsatz in
Plätzchen. Vierter Automat DIE CREW (`crew_machine`), sobald die Bilder der Crew da sind (Bogen des Regenbogenlands).
"""
from __future__ import annotations

from launcher import config as lcfg
from visualizers.engine import crew as crewlib
from visualizers.scenes import slots, slots_themes as art

CREW_FILL = ["GOLFCART", "DONUT", "KRONE", "STERN", "DIAMANT", "CUPCAKE", "LOLLI", "HERZ"]
CREW_SHEET = "candy_crew.png"            # Köpfe + Füllkacheln, letzte Kachel = alle zusammen (scripts/crew_assets.py)


def crew_machine() -> dict | None:
    """Vierter Automat DIE CREW: Köpfe von Marcs Kumpels (Namen aus config/crew.toml), Jackpot = alle zusammen."""
    crew = crewlib.load("xmas")
    if not crew or not (art.SHEET_DIR / CREW_SHEET).exists():
        return None
    names = crew.names()[:8]
    n = len(names)

    def each(*texts: str) -> list[str]:
        return [t.format(a=names[i % n], b=names[(i + 1) % n], c=names[(i + 2) % n])
                for i in range(n) for t in texts[i % len(texts):i % len(texts) + 1]]

    return {
        "name": "DIE CREW", "sheet": CREW_SHEET, "reels": 3, "keyed": True,
        "title": "DIE CREW", "subtitle": "WER WAR DIESES JAHR ARTIG? EBEN.",
        "colors": ((0.90, 0.15, 0.12), (0.15, 0.70, 0.30)),
        "symbols": (names + CREW_FILL)[:8] + ["DIE GANZE CREW"],
        "lose": each("Verloren. {a} hat die Plätzchen schon gegessen.", "Nichts. {a} steht auf der Liste. Der anderen Liste.",
                     "Verlust. {a} sagt, {b} war es.", "Kein Gewinn. {a} hat nur Socken bekommen.",
                     "Nichts. {a} wollte eigentlich nur einen Glühwein."),
        "near": each("Fast. {a} war schon da, {b} stand noch am Glühweinstand.", "Zwei Treffer. {a} sucht noch den Parkplatz.",
                     "Knapp. {a} hat gezwinkert."),
        "small": each("Kleiner Gewinn. {a} gibt eine Runde Kinderpunsch aus.", "Gewonnen. {a} singt. Niemand hat darum gebeten."),
        "big": each("Drei gleiche. Dreimal {a}, das hält kein Weihnachtsmarkt aus.", "Gewinn. {a} hoch drei!"),
        "jackpot": ["DIE GANZE CREW dreifach. Alle da. Keiner fährt.", "Jackpot! Die Crew ist vollzählig. Der Weihnachtsmann zählt nach."],
        "big_text": "D R E I M A L   D E R S E L B E", "jackpot_text": "D I E   G A N Z E   C R E W",
    }


class Controller(slots.Controller):
    THEMES = art.XMAS + ([m] if (m := crew_machine()) else [])
    LED = ("xmasslots", "xmasslots_win", "xmasslots_jackpot")
    STAKES = [("KEKS", 10, 1), ("TELLER", 50, 5), ("DOSE", 200, 20)]
    CURRENCY = "PLÄTZCHEN"
    FRAME = "xmas_frame.png"
    FIGURES = lcfg.ROOT / "assets" / "xmas" / "hero_sleigh_fig.png"
    FIG_CELLS = (0, 8)                     # Galopp (der Shader zählt die Phasen beim Jackpot selbst durch)
    STYLE = 5
    COUNTER = "xmasslots_theme.txt"
    SEED_BASE = 23000
    TITLE_COLOR, SUBTITLE_COLOR, INFO_COLOR = (255, 215, 110), (140, 230, 150), (255, 240, 215)
    LOG = "Bescherung"
