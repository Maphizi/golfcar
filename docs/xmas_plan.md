# Thema WEIHNACHTEN – Plan, Bilder, Prompts

Das Thema `xmas` (Taxistand: WEIHNACHTEN, Schlitten-Pilot) bekommt sechs eigene Modi auf den Tasten 2–7. Prinzip wie beim
Regenbogenland: Bildmaterial vom Bot (Szenen + Spritebögen) plus Shader-Leben, alles reagiert auf die Musik (Bass, Beat,
Mitten, Höhen, Energie, Drop, Stille), Knüppel und Tasten haben feste Rollen. Derselbe Bildstil wie im Regenbogenland
(3D-Animationsfilm, kein Foto), damit die Crew-Figuren in beide Themen passen. Die Geschichte, die sich durch alle Tasten
zieht: DER KRAMPUS will Weihnachten ausknipsen, Licht für Licht. Auf Taste 7 gewinnt er (fast).

Die Bilder legt der Bot unter **`assets/xmas/raw/`** mit exakt den Dateinamen unten ab (PNG, Name ohne Endung muss
stimmen). Daraus baut `scripts/xmas_assets.sh` die Atlanten unter `assets/xmas/`, den Taxi-Bildsatz unter
`assets/taxi/xmas/` und die Casino-Bögen unter `assets/slots/` (das Schneiden macht Claude Code, nicht der Bot).
Bis die Bilder da sind, laufen die Modi mit Platzhaltern (`scripts/xmas_placeholders.py`).

| Taste | Space-Modus | Weihnachts-Modus | Datei | Kurz |
|---|---|---|---|---|
| 1 | Taxistand | Taxistand, Thema WEIHNACHTEN | `visualizers/scenes/taxi.py` | Schlitten-Pilot, Schein in Rot und Gold |
| 2 | Navigationscomputer | **SCHLITTENFAHRT** `sleighride` | `visualizers/scenes/sleighride.py` | Im Rentierschlitten über eine Eisbahn mit Kurven durch sechs Winterreiche, Geschenke einsammeln |
| 3 | Schwarzes Loch | **FEUERZANGENBOWLE** `bowle` | `visualizers/scenes/bowle.py` | Riesiger Kupferkessel auf dem Weihnachtsmarkt rührt alles zu Glühwein |
| 4 | HAL 3000 | **DER WEIHNACHTSMANN** `santa` | `visualizers/scenes/santa.py` | Ein Weihnachtsmann mit 32 Gesten, Mützen und Plätzchen-Rülpser |
| 5 | Slotmaschine | **BESCHERUNG** `xmasslots` | `visualizers/scenes/xmasslots.py` | Drei Automaten, Einsatz in Plätzchen, Jackpot = der Schlitten fliegt |
| 6 | Lagerfeuer | **KAMINZIMMER** `fireside` | `visualizers/scenes/fireside.py` | Heiligabend am Kamin, der Baum leuchtet zur Musik, draußen schneit es |
| 7 | Systemfehler | **KRAMPUSNACHT** `krampus` | `visualizers/scenes/krampus.py` | Der Krampus löscht Kerze um Kerze, dann ist es finster |

Stimme: der Weihnachtsmann, tief, gemütlich, langsam, mit warmem Hall (`de_DE-thorsten-high`, tiefer gestellt), eigene
Sätze je Modus.

**Die Crew:** Marcs Kumpels kommen mit. Die Köpfe aus dem Regenbogenland (`assets/rainbow/crew_heads.png`) werden
weiterbenutzt, für die ganzen Figuren gibt es eine neue Bot-Runde im Weihnachtskostüm (Abschnitt "Runde 2: Die Crew im
Weihnachtskostüm"). Plätze: Fans am Bahnrand und Rodler auf der Schlittenbahn; Wurfobjekte und Karussell im Kessel; der
Weihnachtsmann trägt ihre Gesichter ("der Weihnachtsmann ist heute …"); vierter Automat DIE CREW; Gäste auf dem Sofa im
Kaminzimmer; Dorfbewohner und die Liste des Krampus ("WAR NICHT ARTIG: …") in der Krampusnacht. Solange die neuen Figuren
fehlen, kommen sie im Einhorn-Strampler.

---

## Stil (gilt für ALLE Bilder dieses Themas)

Kein Fotorealismus. Alle Bilder im selben Look wie das Regenbogenland: hochwertiges 3D-Animationsfilm-Bild, warmes
Kerzen- und Lichterkettenlicht, tiefes Rot, Tannengrün, Gold und Schneeblau, weicher Schnee, gemütlich und verspielt, sehr
detailliert. Kein lesbarer Text, keine Wasserzeichen, keine Rahmen. Szenen 16:9, mindestens 1600 Pixel breit. Bögen genau
mit der genannten Spalten- und Reihenzahl, gleich große Zellen, Objekt zentriert, gleiche Größe je Zelle, Hintergrund
reines Schwarz (#000000), keine Rasterlinien, keine Kästen.

Diesen Satz jedem Prompt voranstellen (unten als `STYLE` abgekürzt):
```
High-end 3D animated Christmas movie still, glossy toy-like materials, cozy warm candlelight and fairy lights, deep red, fir green, gold and snowy blue, soft snow, whimsical, heartwarming, highly detailed, no text, no watermark.
```

---

## Taste 1 – Taxistand

Fahrerfoto als Schlitten-Pilot, Schein in Rot/Gold, links das Missionslogo mit schwebendem Weihnachtskram.

- `taxi_driver` (quadratisch, mind. 1024): das Fahrerfoto wie bei den anderen Themen (gleiche Vorlage und gleicher
  Bildausschnitt wie `assets/taxi/rainbow/driver.png`: Kopf und Schultern frontal), umgestaltet zum Schlitten-Piloten.
- `taxi_mission` (Logo auf Schwarz, ohne Text): Emblem.
- `taxi_sprites` (8x3 Bogen, schwarz): 24 kleine schwebende Dinge.

## Taste 2 – SCHLITTENFAHRT (`sleighride`)

Technik der Regenbogenrutsche: die Bahn rechnet der Shader (Pseudo-3D mit Kurven und Kuppen), hier als glitzernde Eisbahn
mit Zuckerstangen-Banden und einer Lichterkette an beiden Rändern, die im Takt läuft. Vorn zieht das Rentiergespann
(von hinten gesehen, die rote Nase des Leittiers glüht mit dem Bass). Hintergrund = sechs Winterreiche als Platten, alle
70–120 s ein Schneewolken-Tor ins nächste Reich:

0 TANNENWALD, 1 WEIHNACHTSDORF, 2 NORDPOL-WERKSTATT, 3 POLARLICHT-FJORD, 4 ÜBER DEN DÄCHERN (Nacht), 5 LEBKUCHENGEBIRGE.

- Tempo = Energie + Beat-Schub; Stille = Trab. Autopilot wie auf der Rutsche (Geschenke holen, Hindernissen ausweichen),
  Knüppel LINKS/RECHTS überstimmt 4 s, OBEN Schneekanone (Konfetti aus Schnee und Sternen), UNTEN Welt steht kopf,
  ENTER los / Glöckchen-Booster, SPACE/BACKSPACE anhalten.
- Schätze (Zähler GESCHENKE): Geschenk, Stern, Plätzchen, Glocke, Kugel, Zuckerstange, Mandarine, Krone. Hindernisse:
  Schneemann, Schneewehe, umgestürzte Tanne, Pinguin, Eisscholle, Kohlensack, Rodelschlitten ohne Fahrer, Glühweinpfütze.
- Verkehr: andere Schlitten, Wichtel auf Rodeln, Elch auf Skiern, Schneemobil … und die Crew auf dem Rodel.
- Ereignisse alle 30–60 s: SALTO (Looping), KRANZ-TOR (Flug durch einen riesigen Adventskranz, +5), GESCHENKEREGEN,
  STERNSCHNUPPEN, POLARLICHT-BOOSTER, SCHNEESTURM (Sicht weiß, Tempo runter), selten DER KRAMPUS am Bahnrand: auf einem
  Stück Bahn gehen alle Lichter aus, nur die rote Nase leuchtet. Drop = Booster + Salto.

Bilder: `sleigh_realm_0..5`, `sleigh_rider` (4x1), `sleigh_traffic` (8x2), `sleigh_side` (8x2), `sleigh_items` (8x2),
`sleigh_flyers` (8x2), `sleigh_wreath` (ein Kranz, Loch in der Mitte), dazu `krampus_fig` (Taste 7) und `xmas_bits`.

## Taste 3 – FEUERZANGENBOWLE (`bowle`)

Technik des Zuckerwattestrudels: mitten auf dem Weihnachtsmarkt steht ein riesiger Kupferkessel, darin dreht sich der
Glühwein (rechnet der Shader: dunkelrote Flüssigkeit mit Schaumkronen, Orangenscheiben, Sternanis und Zimtstangen, Dampf
steigt auf, pulst mit dem Bass). LINKS/RECHTS wirft etwas hinein: es fliegt an und wird als Band um den Kessel gerührt.
Füllstand steigt mit jedem Wurf, voll = der Kessel kocht über und spuckt alles wieder aus (UNTEN von Hand). OBEN
Gewürzregen (Zimtsterne, Nelken, Sternanis), ENTER = der Zuckerhut wird angezündet (blaue Flamme, Stichflamme nach oben),
SPACE/BACKSPACE Zoom. Sorten wechseln alle 30–60 s: GLÜHWEIN (dunkelrot), KINDERPUNSCH (bernstein), EIERPUNSCH (cremegelb).
Beat = Ring durch die Flüssigkeit und Lauflicht der Budenlampen, Drop = Stichflamme, Drehsinn kehrt um, Halle kurz blau.
Crew: Köpfe als Wurfobjekte ("… WIRD GLÜHWEIN") und das Karussell DIE GANZE CREW.

Bilder: `bowle_scene`, `bowle_objects` (6x4), `xmas_bits` (8x2).

## Taste 4 – DER WEIHNACHTSMANN (`santa`)

Technik des Einhorns: EIN Kopf mit 32 Gesten vor seinem Sessel in der Werkstatt. Der Bommel der Mütze schwingt mit dem
Beat, der Bart wackelt beim Lachen, die Nase wird mit der Energie röter, Stille = er schläft ein (Zzz, Licht gedimmt).
Knüppel: LINKS gütig/zwinkern, RECHTS streng (schaut in das goldene Buch: artig oder nicht), OBEN Jubel, UNTEN müde.
ENTER = HO HO HO (er lacht, Noten und Glöckchen, Bass wackelt das Bild), SPACE / Kippschalter = zu viele Plätzchen:
Würgen, Maul auf, ein Schwall aus Lametta, Plätzchen und Geschenkband, danach fix und fertig. Statt Kostümen: Mützen und
Verkleidungen fallen von oben (Rentiergeweih, Elfenmütze, Lichterkette, Schneemann-Zylinder …). Acht Christbaumkugeln als
Spektrum, Lichterkette als Lauflicht, Schnee rieselt, Drop = alle Kugeln zerspringen und wachsen nach.
Crew: "DER WEIHNACHTSMANN IST HEUTE <NAME>" (Gesicht der Crew unter Mütze und Bart), Ereignis WER BIN ICH.

Bilder: `santa_scene`, `santa_main` (8x4), `santa_costumes` (8x2), `xmas_bits`.

## Taste 5 – BESCHERUNG (`xmasslots`)

Die Slotmaschine mit Weihnachtsrahmen (Tannengrün, Kugeln, Lichterkette, Zuckerstangen), drei Automaten mit je drei Walzen:
PLÄTZCHENDOSE, WUNSCHZETTEL (Spielzeug), WEIHNACHTSMARKT. Jackpot-Symbol = goldener Stern. Einsatz in Plätzchen. Gewinn =
Schnee und Sterne rieseln, großer Gewinn = Geschenke fallen, Jackpot = der Schlitten mit den Rentieren fliegt mit
Sternenschweif über die Walzen. Vierter Automat DIE CREW.

Bilder: `xmas_frame`, `xmas_cookies`, `xmas_toys`, `xmas_market` (je 3x3), `hero_sleigh` (8x1).

## Taste 6 – KAMINZIMMER (`fireside`)

Der ruhige Modus. Dasselbe Wohnzimmer in vier Lichtstimmungen (deckungsgleich): NACHMITTAG (Schneelicht durchs Fenster),
DÄMMERUNG (blau draußen, erste Kerzen), HEILIGABEND (alles leuchtet warm), NACHT (nur Glut und Baumlichter, durchs
Fenster der Mond). Der Shader macht: Kaminfeuer (Flammen folgen der Energie), Feuerschein im Raum, Lichterkette am Baum
als Spektrum (Reihen von unten nach oben = Bänder, Farben wechseln je Beat), Stern auf der Spitze strahlt mit den Höhen,
Schnee vor dem Fenster (Wind = Knüppel LINKS/RECHTS), Kerzen flackern, Kugeln glänzen. Figuren aus dem Bogen: die Katze
(schläft, streckt sich, springt auf den Beat nach der Kugel), die Modelleisenbahn fährt um den Baum (UNTEN = eine Runde,
pfeift), Geschenke erscheinen nach und nach unter dem Baum (OBEN = eins dazu), vor dem Fenster ziehen Gäste vorbei
(Rentier schaut herein, Schneemann, Sternsinger-Laterne, Schlitten am Himmel), nachts kommt selten der Weihnachtsmann aus
dem Kamin und legt etwas ab. ENTER = der Baum geht an (Lichter wachsen von unten zur Spitze, Stern zündet), Drop = Funken
aus dem Kamin + alle Lichter voll. Crew: sitzt auf dem Sofa mit Tasse, wechselt, jubelt beim Drop.

Bilder: `fireside_eve`, daraus `fireside_day`, `fireside_dusk`, `fireside_night` (Bildbearbeitung), `fireside_things` (8x3).

## Taste 7 – KRAMPUSNACHT (`krampus`)

Technik und Dramaturgie von Grauland: harter Kontrast im Wechsel. Phasen in Wellen: 0 HEILIGABEND (der Weihnachtsmarkt
im Dorf strahlt, alles warm und golden, Lichterketten laufen im Takt), dann kommt der Krampus; 1 LICHT UM LICHT (sieben
Kerzen oben im Bild, eine nach der anderen geht aus, mit jeder wird ein Teil des Dorfs finster), 2 KRAMPUSNACHT (das
dunkle Bild: blauschwarz, Schneesturm, rote Augen in den Fenstern, Kettenrasseln zum Bass, Perchten schleichen), 3 STILLE
NACHT (alles schwarz, nur eine Kerze flackert), dann kehrt das Licht von der Kerze aus zurück. Gegenschlag im Takt wie in
Grauland: in der Finsternis blitzt für einen Schlag der ganze Lichterglanz auf, im Hellen für einen Schlag die Finsternis.
Gegenmittel: LINKS/RECHTS Laterne werfen (Lichtfleck), OBEN alle Glocken läuten (Lichtwelle), UNTEN Decke über den Kopf,
ENTER = der Schlitten des Weihnachtsmanns fegt mit Lichtspur durchs Dorf, SPACE/BACKSPACE Wunderkerzen-Feuerwerk.
Crew: Dorfbewohner (erstarren, ducken sich, jubeln) und die Liste des Krampus: Zettel "WAR NICHT ARTIG: <NAME>".

Bilder: `krampus_scene`, daraus `krampus_dark` (Bildbearbeitung), `krampus_fig` (4x2), `krampus_creatures` (4x3),
`hero_sleigh` (8x1, wie im Casino).

---

## Prompts (für den Bot; Dateiname = Name ohne Endung; jedem Prompt `STYLE` voranstellen)

### Taxistand

**taxi_driver** (Bildbearbeitung des Fahrerfotos, quadratisch)
```
STYLE Turn the man in this photo into a cheerful Christmas sleigh pilot, keep his face recognizable, same framing (head and shoulders, frontal): a red Santa hat with white fur trim and a pompom, round aviator goggles pushed up onto the hat, a thick knitted red and green scarf, a small pair of reindeer antlers with tiny bells on the hat, a little snow on his shoulders, rosy cheeks, behind him a snowy night sky with warm fairy lights and a few snowflakes. Square image
```
**taxi_mission**
```
STYLE Emblem on a pure black background, centered: a round badge made of a green fir wreath with red berries and a golden bow, in the middle a red sleigh pulled by one reindeer with a glowing red nose flying across a golden crescent moon, small stars and snowflakes around it, glossy enamel pin look, no letters, no text
```
**taxi_sprites**
```
STYLE Sprite sheet, exactly 8 columns and 3 rows, 24 cells of identical size, pure black background, each cell one small floating object centered, same scale: wrapped gift with a bow, red Christmas bauble, gold star, candy cane, gingerbread man, snowflake, golden bell, Santa hat, small fir tree, burning red candle, mistletoe twig, cinnamon star cookie, steaming mug of mulled wine, nutcracker figure, snow globe, Christmas stocking, small sled, reindeer head with a red nose, snowman, pretzel, roasted almonds in a paper cone, golden walnut, sparkler, golf ball wearing a tiny Santa hat
```

### Schlittenfahrt

Allen sechs Reichen voran (gleiche Kamera):
```
STYLE Wide panorama seen from very high up in the sky looking straight ahead, the horizon exactly at half the image height, the lower half shows the land far below and far away, the upper half is open sky, nothing large in the foreground, no road, no vehicles, no sleigh, 16:9
```
**sleigh_realm_0** TANNENWALD `... an endless snow covered fir forest at blue hour, a few log cabins with glowing windows and smoking chimneys far below, soft pink and blue winter sky`

**sleigh_realm_1** WEIHNACHTSDORF `... a snowy alpine Christmas village far below with a big decorated tree on the market square, thousands of warm fairy lights, a church with a pointed tower, early evening, deep blue sky with first stars`

**sleigh_realm_2** NORDPOL-WERKSTATT `... the North Pole: Santa's huge toy workshop made of red and white striped towers and glowing windows on an ice plain, candy cane lamp posts, conveyor belts with gifts, bright cold daylight, glittering snow`

**sleigh_realm_3** POLARLICHT-FJORD `... night: a frozen fjord between snowy mountains under gigantic green and violet northern lights filling the whole sky, the ice reflects the aurora, a few tiny fishing huts with warm light`

**sleigh_realm_4** ÜBER DEN DÄCHERN `... night: a big old city seen from above, snow on all the roofs, hundreds of smoking chimneys, warm yellow windows, a huge full moon and a clear starry sky, soft falling snow`

**sleigh_realm_5** LEBKUCHENGEBIRGE `... a mountain range made of gingerbread with white icing as snow, gumdrop boulders, forests of candy canes, rivers of hot chocolate, golden sunset light`

**sleigh_rider**
```
STYLE Sprite sheet, exactly 4 columns and 1 row, pure black background. Each cell shows the SAME scene seen from the driver's seat of Santa's sleigh, from directly behind and slightly above: the curved red and gold front edge of the sleigh along the bottom edge of the cell, red leather reins with golden bells leading forward, and in front of it two reindeer seen from behind (brown fur, big antlers, red harness with bells), the left reindeer has a glowing red nose whose glow is visible; everything fills the lower half of the cell and touches the bottom edge, the upper half of the cell is empty black. Same size and position in every cell. Cell 1: reindeer running straight. Cell 2: both reindeer leaning and turning slightly to the left. Cell 3: both leaning and turning slightly to the right. Cell 4: full sprint, heads lowered, snow spraying from the hooves
```
**sleigh_traffic**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one funny winter traveller seen from behind, same scale, centered. Row 1: elf on a wooden sled, moose on skis, penguin on a snow tube, snowman on a snowmobile, polar bear on a toboggan, small sleigh pulled by a dachshund with antlers, golf cart with a fir tree on the roof and fairy lights, nutcracker on a rocking horse with skids. Row 2: gingerbread man on a cookie sheet sled, fox on a snowboard, walrus on an ice floe with a sail, owl carrying a parcel, old red postal sleigh full of letters, yeti on a tiny tricycle, snow plough shaped like a teapot, three elves on a bobsled
```
**sleigh_side**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one tall object standing upright, its base touching the bottom of the cell, same scale. Row 1: snow covered fir tree with fairy lights, giant candy cane, old street lantern with a red bow, snowman with top hat and scarf, signpost with blank wooden arrows and snow on top, giant nutcracker statue, stack of huge wrapped gifts, tall Christmas pyramid with candles. Row 2: ice sculpture of a reindeer, pole with a fir wreath and a golden bell, market stall with a striped roof and lanterns, giant gingerbread house, tall snowy pine with a star on top, giant red bauble on a stand, golf hole flag standing in a snow drift, igloo with a glowing entrance
```
**sleigh_items**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one object centered, same scale. Row 1 (treasures, glowing): red wrapped gift with a gold bow, gold star, gingerbread heart cookie, golden bell, shiny blue Christmas bauble, candy cane, mandarin orange with a leaf, small golden crown. Row 2 (obstacles): small grumpy snowman, pile of snow, fallen fir tree trunk, confused penguin, chunk of ice, sack of coal, empty wooden sled lying on its side, puddle of spilled red mulled wine with a mug
```
**sleigh_flyers**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one flying thing centered, same scale. Row 1: red and white striped hot air balloon with a gift as basket, small zeppelin wrapped in fairy lights, angel with golden wings blowing a trumpet, snowy owl, paper plane made of a wish list, flying reindeer without sleigh, small house carried by red balloons with snow on the roof, flying gingerbread man with a cape. Row 2: cloud with a sleeping face snowing, comet star with a long golden tail, crescent moon with a nightcap, shooting star, flock of five snow geese, big sparkling snowflake, elf with a jetpack, golden bell with wings
```
**sleigh_wreath**
```
STYLE One giant Advent wreath seen exactly from the front: a perfectly round thick ring of fir branches with red baubles, golden bows, pine cones and warm fairy lights, the hole exactly in the center of the image, the wreath fills the whole square image, pure black background and pure black inside the hole, square image
```

### Gemeinsam

**xmas_bits**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one small glossy object centered, same scale: cinnamon star cookie, gingerbread man, tiny red gift, tiny green gift, small candy cane, gold star, red bauble, golden bell, vanilla crescent cookie, walnut, mandarin slice, star anise, piece of gold tinsel, curl of red ribbon, sugar cube, snowflake
```
**hero_sleigh**
```
STYLE Sprite sheet, exactly 8 columns and 1 row, 8 cells of identical size, pure black background. Every cell shows the SAME thing seen exactly from the side, flying to the right, same scale and same position: Santa's red and gold sleigh with a big sack of gifts and Santa holding the reins, pulled by two reindeer in a row, the front reindeer has a glowing red nose. The eight cells are the eight phases of one gallop cycle of the reindeer legs, nothing else changes
```

### Feuerzangenbowle

**bowle_scene**
```
STYLE A cozy Christmas market at night seen slightly from above, in the center a gigantic round copper cauldron standing on a stone fire pit with glowing embers: the cauldron is EMPTY and softly glowing red inside, it sits exactly in the middle of the image and takes about one third of the image width; around it wooden market stalls with striped roofs, garlands of round light bulbs, fir branches, lanterns, barrels, stacks of mugs, a big ladle leaning on the cauldron, snow on the ground and on the roofs, no people, 16:9
```
**bowle_objects**
```
STYLE Sprite sheet, exactly 6 columns and 4 rows, 24 cells of identical size, pure black background, each cell one object centered, same scale: gingerbread man, cinnamon star cookie, whole orange, red Christmas bauble, nutcracker figure, snow globe, wrapped gift, pine cone, candy cane, stollen cake, bratwurst in a bun, paper cone of roasted almonds, snowman, small decorated fir tree, sled, Christmas stocking, reindeer plush toy, golden bell, golf ball, golf cart with fairy lights, garden gnome with a Santa hat, sugar loaf cone, mulled wine mug shaped like a boot, Christmas goose on a platter
```

### Der Weihnachtsmann

**santa_scene**
```
STYLE Interior of Santa's cozy workshop living room at the North Pole: in the center a big EMPTY red velvet armchair with golden trim seen from the front, warm wooden walls, shelves with toys left and right, a garland of fir branches and round light bulbs along the top, a frosted window with snow outside, a fireplace glowing at the far left, wrapped gifts on the floor, warm spotlight on the empty center, the center two thirds of the image are free, nobody in the room, 16:9
```
**santa_main**
```
STYLE Sprite sheet, exactly 8 columns and 4 rows, 32 cells of identical size, pure black background. Every cell shows the SAME character: a jolly Santa Claus with a big fluffy white beard and moustache, rosy round cheeks, a red nose, small round golden glasses, bushy white eyebrows, a red hat with white fur trim and a white pompom hanging to the right; head and shoulders only, frontal, same scale and same position in every cell, only the expression and head pose change. Row 1: neutral looking straight, looking left, looking right, looking up, looking down, head tilted left, head tilted right, half profile to the left. Row 2: half profile to the right, chin raised proudly, chin lowered peering sternly over his glasses, eyes closed sleeping, winking, one eyebrow raised, eyes wide in shock, soft kind smile. Row 3: wide grin showing teeth, laughing ho ho ho with open mouth, angry with frowning brows, shouting with mouth wide open, talking with mouth half open, talking with rounded mouth, tongue out, cheeks puffed out. Row 4: yawning, eating a cookie with crumbs in the beard, blowing a kiss, whistling, crying one happy tear, rolling his eyes, queasy with green cheeks, exhausted with half closed eyes
```
**santa_costumes**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell ONE costume piece only (no head, no face, nobody wearing it), frontal, centered, same scale, sized to fit on a human head: reindeer antlers headband with small bells, green elf hat with pointed ears, black snowman top hat with a holly twig, tangled string of glowing fairy lights worn as a crown, red clown nose with a small moustache, golden angel halo with small wings, knitted bobble hat with a snowflake pattern, gingerbread man mask, big red gift bow, ski goggles, nutcracker soldier hat, chef hat with flour, star shaped party glasses, crown made of cookies, white golf cap with a holly twig, pirate hat with a candy cane
```

### Bescherung (Casino)

**xmas_frame**
```
STYLE Frame of a Christmas themed slot machine seen exactly frontally and filling the whole image: the border is made of thick fir garlands, red and gold baubles, candy canes, wrapped gifts, gingerbread and rows of round glowing light bulbs, a small reindeer with a red nose peeks over the upper right corner and a snowman stands in the lower left corner; the entire central area is one solid pure black rectangle with slightly rounded corners, about 80 percent of the width and 85 percent of the height, nothing drawn inside it; 16:9
```
**xmas_cookies** (PLÄTZCHENDOSE)
```
STYLE Sprite sheet, exactly 3 columns and 3 rows of equally sized landscape cells (3:2), each cell one object centered on a pure black background, same scale: cinnamon star cookie, gingerbread man, vanilla crescent cookie, jam filled heart cookie, stollen slice, speculoos windmill cookie, chocolate covered gingerbread heart, round cookie tin with a bow, and last (bottom right) a glowing golden Christmas star with rays
```
**xmas_toys** (WUNSCHZETTEL)
```
STYLE Sprite sheet, exactly 3 columns and 3 rows of equally sized landscape cells (3:2), each cell one object centered on a pure black background, same scale: teddy bear with a red bow, wooden toy train locomotive, nutcracker soldier, rocking horse, toy robot, pair of ice skates, snow globe, red wrapped gift with a gold bow, and last (bottom right) a glowing golden Christmas star with rays
```
**xmas_market** (WEIHNACHTSMARKT)
```
STYLE Sprite sheet, exactly 3 columns and 3 rows of equally sized landscape cells (3:2), each cell one object centered on a pure black background, same scale: steaming mug of mulled wine shaped like a boot, bratwurst in a bun, paper cone of roasted almonds, candy apple, pretzel, potato pancakes on a paper plate, golden bell with a red bow, burning red candle with fir twig, and last (bottom right) a glowing golden Christmas star with rays
```

### Kaminzimmer

**fireside_eve** (HEILIGABEND, das Ausgangsbild)
```
STYLE A cozy living room on Christmas Eve seen frontally, wide shot: on the left a large stone fireplace with glowing embers and logs but NO flames, stockings on the mantelpiece, candles; in the middle a big window with a view of a snowy garden at night; on the right a tall Christmas tree decorated with baubles and a string of lights that are OFF and an unlit star on top, the floor under the tree is EMPTY; in the foreground center a wide comfortable sofa seen from the front with a knitted blanket, EMPTY, nobody sitting on it; a rug, wooden floor, warm candlelight everywhere, no people, no animals, no gifts, 16:9
```
**fireside_day** (Bildbearbeitung von `fireside_eve`)
```
Edit this image: exactly the same room, same camera, everything in exactly the same place, but it is a bright winter afternoon: cold white daylight comes through the window, outside you see the snowy garden in daylight with falling snow, the candles are not lit, the room is bright and calm
```
**fireside_dusk** (Bildbearbeitung von `fireside_eve`)
```
Edit this image: exactly the same room, same camera, everything in exactly the same place, but it is dusk: outside the window the sky is deep blue, the snow is blue, the room is dim with only two candles lit, long soft shadows, the mood is quiet and expectant
```
**fireside_night** (Bildbearbeitung von `fireside_eve`)
```
Edit this image: exactly the same room, same camera, everything in exactly the same place, but it is deep night: all candles are out, the room is dark blue and almost black, only a faint red glow comes from the embers in the fireplace, moonlight falls through the window onto the floor, outside a full moon over the snowy garden and a clear starry sky
```
**fireside_things**
```
STYLE Sprite sheet, exactly 8 columns and 3 rows, 24 cells of identical size, pure black background, each cell one object centered, same scale. Row 1 (wrapped gifts and things under a tree): red gift with a gold bow, green gift with a red bow, blue gift with silver stars, long striped gift, small golden gift, round hat box with a bow, teddy bear with a bow, wooden rocking horse. Row 2: orange tabby cat sleeping curled up, the same cat sitting, the same cat stretching, the same cat jumping with paws up, toy steam locomotive seen from the side, toy train wagon loaded with gifts seen from the side, toy train caboose seen from the side, plate of cookies with a glass of milk. Row 3 (seen as if outside a window or in the sky): reindeer face looking in curiously, snowman waving, child's lantern on a stick glowing, small bird with a red breast, Santa's sleigh with reindeer as a small silhouette flying, crescent moon with a nightcap, shooting star, Santa Claus standing with a sack seen from the front
```

### Krampusnacht

**krampus_scene**
```
STYLE The most festive Christmas village imaginable at night: half timbered houses with snow on the roofs around a market square with a huge decorated Christmas tree full of lights, market stalls with lanterns, garlands of warm light bulbs across the square, every window glowing golden, a church tower with a lit clock without numbers, candles in the snow, a path of trodden snow leading from the foreground to the square, gentle snowfall, warm and golden, no people, 16:9
```
**krampus_dark** (Bildbearbeitung von `krampus_scene`)
```
Edit this image: exactly the same village, same camera, every building in exactly the same place, but every light has gone out: all windows are black, the garlands of bulbs are dark, the Christmas tree is a black silhouette with broken baubles, the candles are blown out and smoking, a blizzard with heavy dark clouds, everything is blue-black and ice cold, long claw scratches on the doors, rusty chains hang from the stalls, hoof prints in the snow, a few pairs of small glowing red eyes in the dark windows, eerie and threatening
```
**krampus_fig**
```
STYLE but in dark tones: Sprite sheet, exactly 4 columns and 2 rows, 8 cells of identical size, pure black background with a thin cold rim light so the figure stays visible. Every cell shows the SAME villain, full body, same scale: the Krampus, a very tall shaggy dark brown furred creature with long curved goat horns, glowing red eyes, a long red tongue, one hoof and one clawed foot, rusty chains with bells around his body, a bundle of birch twigs in one hand and a wicker basket on his back, scary but in a funny animated movie way. Poses: standing still with the birch twigs lowered, sneaking to the left, sneaking to the right, reaching up with one arm to snuff out a light, pointing at the viewer with a claw, leaning toward the viewer with a wide toothy grin, startled with raised arms, running away with chains flying
```
**krampus_creatures**
```
STYLE but in dark tones: Sprite sheet, exactly 4 columns and 3 rows, 12 cells of identical size, pure black background with a thin cold rim light, each cell one spooky but funny creature of the winter night centered, same scale: small horned Perchten goblin with a wooden mask, snowman with coal eyes glowing red and stick claws, melted candle with a sad face, nutcracker with a broken jaw, gingerbread man with a bite missing and empty eyes, black cat with glowing eyes, crow wearing a tiny chain, lump of coal with a grumpy face, fir tree with a toothy mouth, ghost made of blown out candle smoke, toy jack-in-the-box with a horned head, lantern with a blown out flame and hollow eyes
```

---

## Anweisung an den Bot (Runde 1)

Erzeuge die Bilder aus `docs/xmas_plan.md`, Abschnitt "Prompts", und speichere sie als PNG unter
`assets/xmas/raw/<name>.png` (Ordner anlegen). Jedem Prompt den Stil-Satz `STYLE` aus dem Abschnitt "Stil" voranstellen
(bei den Bildbearbeitungen `fireside_day`, `fireside_dusk`, `fireside_night` und `krampus_dark` stattdessen das jeweilige
Ausgangsbild mitgeben). 35 Bilder, in dieser Reihenfolge, nach jedem Block committen und pushen, damit Claude Code schon
schneiden und testen kann:

1. Schlittenfahrt: `sleigh_realm_0` bis `sleigh_realm_5`, `sleigh_rider`, `sleigh_traffic`, `sleigh_side`, `sleigh_items`, `sleigh_flyers`, `sleigh_wreath`
2. Weihnachtsmann: `santa_scene`, `santa_main`, `santa_costumes`, `xmas_bits`
3. Krampusnacht: `krampus_scene`, daraus `krampus_dark`, dazu `krampus_fig`, `krampus_creatures`, `hero_sleigh`
4. Kaminzimmer: `fireside_eve`, dann daraus `fireside_day`, `fireside_dusk`, `fireside_night`, dazu `fireside_things`
5. Feuerzangenbowle: `bowle_scene`, `bowle_objects`
6. Casino: `xmas_frame`, `xmas_cookies`, `xmas_toys`, `xmas_market`
7. Taxistand: `taxi_driver` (aus dem Fahrerfoto, das schon für die anderen Themen benutzt wurde), `taxi_mission`, `taxi_sprites`

Wichtig:
- Derselbe Stil wie im Regenbogenland (3D-Animationsfilm), nirgends Fotorealismus, kein lesbarer Text.
- Szenen 16:9, mindestens 1600 Pixel breit. Bögen exakt mit der genannten Spalten- und Reihenzahl, alle Zellen gleich
  groß, Hintergrund reines Schwarz, keine Rasterlinien, keine Kästen, kein Objekt ragt in die Nachbarzelle, keine
  zusätzliche Reihe.
- `sleigh_realm_0` bis `_5`: gleiche Kamera, Horizont auf halber Höhe, KEINE Bahn und KEIN Schlitten im Bild, keine Naht.
- `sleigh_rider`, `santa_main`, `hero_sleigh`, `krampus_fig`: in allen Zellen exakt dieselbe Figur, gleiche Größe und
  Lage, nur Pose oder Geste ändert sich. Gelingt das in einem Bild nicht, lieber zwei Anläufe als ein Bogen mit
  wechselnder Figur.
- `santa_costumes`: nur das Kostümteil, kein Kopf darunter.
- `xmas_frame`: die Mitte ist eine einzige reine Schwarzfläche.
- `fireside_eve`: Kamin OHNE Flammen, Lichterkette und Stern AUS, Sofa und Boden unter dem Baum LEER (Feuer, Lichter,
  Geschenke und Gäste setzt das Programm). Die vier Kaminzimmer-Bilder und die zwei Krampus-Bilder müssen deckungsgleich
  sein (Bildbearbeitung, nicht neu erzeugen).
- `krampus_fig`, `krampus_creatures`: dunkle Figuren brauchen einen hellen Rand, sonst verschwinden sie im Schwarz.
- Nichts freistellen, nichts zuschneiden, nichts installieren. Nur die Rohbilder ablegen.

Vor dem Committen `git pull --no-rebase origin claude/new-session-3cbx1m`, dann auf denselben Branch pushen.

---

## Runde 2: Die Crew im Weihnachtskostüm

Die Köpfe der Crew gibt es schon (`assets/rainbow/raw/crew_<n>_heads.png`, Runde 2 des Regenbogenlands). Für Weihnachten
bekommt jeder eine ganze Figur im Kostüm. Vorlage ist das vorhandene Kopfbild der Person, Fotos werden dafür NICHT mehr
gebraucht (und kommen weiterhin nicht ins Repository). Je Person ein Bogen, vier Figuren nebeneinander auf reinem Schwarz:

| Datei | Inhalt (von links nach rechts) | wird zu |
|---|---|---|
| `crew_<n>_body` | ganze Figur im Weihnachtskostüm: winkt, jubelt im Sprung, sitzt gemütlich mit einer dampfenden Tasse, fährt von hinten gesehen auf einem Holzrodel und schaut über die Schulter zurück | `assets/xmas/crew_body.png` (4 x n à 256x384) |

Kostüm je Person (`COSTUME`): 1 Rentier-Strampler mit Geweih-Kapuze und roter Nase, 2 grüner Weihnachtself mit
Zipfelmütze und Ringelstrümpfen, 3 Lebkuchenmann-Kostüm mit Zuckerguss-Knöpfen, 4 Schneemann-Kostüm mit Zylinder und
Schal, 5 Nussknacker-Uniform in Rot und Gold.

**crew_<n>_body** (mit `assets/rainbow/raw/crew_<n>_heads.png` als Vorlage)
```
STYLE The same 3D animated movie character as in the attached head sheet, clearly recognizable (same face, hairstyle, beard, cap or glasses). Character sheet, exactly 4 full body figures side by side in one row, 4 cells of identical size, pure black background, no lines between the cells, feet fully visible, same scale in every cell, the figures do not touch each other. He wears COSTUME, his face and hair stay fully visible. Poses from left to right: standing and waving at the camera with one hand; jumping and cheering with both arms up; sitting relaxed on the ground with legs stretched out holding a steaming mug; seen from behind, riding a small wooden sled, looking back over his shoulder at the camera with a grin
```
`COSTUME`: 1 `a fluffy brown reindeer onesie with small antlers on the hood and a red clown nose`, 2 `a green Christmas elf costume with a pointed hat, red collar and striped stockings`, 3 `a padded gingerbread man costume with white icing lines and gumdrop buttons`, 4 `a round white snowman costume with a black top hat and a red scarf`, 5 `a red and gold nutcracker soldier uniform with a tall hat`.

### Anweisung an den Bot (Runde 2)

Für jede Person `n` (1 bis 5) EIN Bild erzeugen: `crew_<n>_body` mit dem Prompt oben, `STYLE` voranstellen, `COSTUME`
einsetzen, als Vorlage das vorhandene `assets/rainbow/raw/crew_<n>_heads.png` mitgeben. Als PNG unter
`assets/xmas/raw/crew_<n>_body.png` ablegen (breites Format, 16:9 oder breiter), zusammen 5 Bilder, danach committen und
pushen. Füße ganz im Bild, die Figuren berühren sich nicht, reines Schwarz dahinter, keine Linien, kein Text. Nichts
freistellen, nichts zuschneiden, nichts installieren.

Vor dem Committen `git pull --no-rebase origin claude/new-session-3cbx1m`, dann auf denselben Branch pushen.

## Runde 1b: Nachbestellung (04.12., nach der Durchsicht der 35 Bilder)

**Stand 04.12. nachts: geliefert und eingebaut.** `taxi_driver`, `bowle_scene` (von oben), `hero_sleigh` (2x4 auf Schwarz) und
`crew_1..5_body` sind da. Die Kostümbilder kamen mit Schneeboden, Kerzen und Tannen statt auf Schwarz;
`scripts/crew_cutout.py` stellt sie frei (Regeln je Bild in `HINTS`/`BOUNDS`). Der Rest dieses Abschnitts ist der Auftrag, wie
er an den Bot ging.

Was der Bot geliefert hat, ist eingebaut (`scripts/xmas_assets.sh`). Vier Dinge fehlen oder passen nicht:

| Bild | Befund | Zwischenlösung im Repo |
|---|---|---|
| `taxi_driver` | war eine Kopie des Regenbogen-Fahrers (gleiche Datei) | Weihnachtsmann aus dem Kopfbogen vor der Werkstatt, stark vergrößert und weich |
| `taxi_sprites` | war eine Kopie des Regenbogen-Bogens | Gebäck + Schätze aus den eigenen Bögen (bleibt so, kein neues Bild nötig) |
| `bowle_scene` | schönes Bild, aber der Kessel ist von der Seite gemalt; die Szene schaut in den Kessel hinein | Öffnung als geneigte Ellipse über dem Rand, klein |
| `hero_sleigh` | acht kleine Szenen mit Dorf statt Figuren auf Schwarz | Gespanne nach Farbe herausgelöst, Hausfenster kleben teils daran |

**taxi_driver** (Bildbearbeitung des Fahrerfotos, quadratisch, Prompt wie oben unter "Taxistand")

**bowle_scene** (neu, Blick von oben)
```
STYLE Bird's-eye view: the camera looks almost straight down into a gigantic round copper cauldron at a Christmas market at night. The opening of the cauldron is a nearly perfect circle exactly in the center of the image, its diameter is about 60 percent of the image height. The cauldron is EMPTY: inside only dark hammered copper, softly glowing red at the bottom, a wide polished copper rim all around. Under the rim a ring of fire pit stones with glowing embers peeks out. Around it snow-covered cobblestones, firewood, a wooden ladle lying next to the cauldron, sacks, barrels, and at the edges of the image the striped roofs of market stalls with garlands of round warm light bulbs and fir branches, lanterns. No people, no steam, nothing inside the cauldron, 16:9
```
**hero_sleigh** (neu, auf Schwarz)
```
STYLE Sprite sheet, exactly 4 columns and 2 rows, 8 cells of identical size, PURE BLACK background, no scenery, no snow, no sky, no moon, no houses, no lines between the cells. Every cell shows the SAME thing seen exactly from the side, flying to the right, same scale and same position: Santa's red and gold sleigh with a big green sack of gifts and Santa holding the reins, pulled by two reindeer in a row, the front reindeer has a glowing red nose. The eight cells are the eight phases of one gallop cycle of the reindeer legs, nothing else changes
```

### Anweisung an den Bot (Runde 1b + Runde 2)

Drei Bilder neu erzeugen und unter `assets/xmas/raw/` ablegen: `taxi_driver.png` (aus dem Fahrerfoto, NICHT die Datei aus
`assets/rainbow/raw/` kopieren), `bowle_scene.png` (Prompt oben, ersetzt das vorhandene), `hero_sleigh.png` (Prompt oben,
ersetzt das vorhandene). Dazu die fünf Bilder der Runde 2 (`crew_1_body.png` bis `crew_5_body.png`, siehe oben).
`STYLE` jedem Prompt voranstellen. Nichts freistellen, nichts zuschneiden, nichts installieren. Vor dem Committen
`git pull --no-rebase origin claude/new-session-3cbx1m`, dann auf denselben Branch pushen.
