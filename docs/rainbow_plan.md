# Thema REGENBOGENLAND – Plan, Bilder, Prompts

Das Thema `rainbow` (Taxistand: REGENBOGENLAND, Einhorn-Pilot) bekommt sechs eigene Modi auf den Tasten 2–7. Prinzip wie
bei den anderen Themen: Bildmaterial vom Bot (Szenen + Spritebögen) plus Shader-Leben, alles reagiert auf die Musik (Bass,
Beat, Mitten, Höhen, Energie, Drop, Stille), Knüppel und Tasten haben feste Rollen. Neu gegenüber den anderen Themen: ein
durchgehender Bildstil (3D-Animationsfilm statt Foto), eine echte Kurvenfahrt, und eine Geschichte, die sich durch alle
Tasten zieht: der FARBDIEB (grauer Herr mit Farbsauger) will dem Regenbogenland die Farben stehlen. Auf Taste 7 gewinnt er.

Die Bilder legt der Bot unter **`assets/rainbow/raw/`** mit exakt den Dateinamen unten ab (PNG, Name ohne Endung muss
stimmen). Daraus baut `scripts/rainbow_assets.sh` die Atlanten unter `assets/rainbow/`, den Taxi-Bildsatz unter
`assets/taxi/rainbow/` und die Casino-Bögen unter `assets/slots/` (das Schneiden macht Claude Code, nicht der Bot).
Bis die Bilder da sind, laufen die Modi mit leeren Texturen (kein Absturz, nur leer).

| Taste | Space-Modus | Regenbogen-Modus | Datei | Kurz |
|---|---|---|---|---|
| 1 | Taxistand | Taxistand, Thema REGENBOGENLAND | `visualizers/scenes/taxi.py` | Einhorn-Pilot, Schein in Rosa |
| 2 | Navigationscomputer | **REGENBOGENRUTSCHE** `rainbowride` | `visualizers/scenes/rainbowride.py` | Ritt auf dem Einhorn über eine Regenbogenbahn mit Kurven durch sechs Wolkenreiche |
| 3 | Schwarzes Loch | **ZUCKERWATTESTRUDEL** `candyvortex` | `visualizers/scenes/candyvortex.py` | Riesige Zuckerwattemaschine zieht alles zu Fäden |
| 4 | HAL 3000 | **DAS EINHORN** `unicorn` | `visualizers/scenes/unicorn.py` | Ein Einhorn mit 32 Gesten, Kostümen und Regenbogenrülpser |
| 5 | Slotmaschine | **LOLLIPOP-CASINO** `candyslots` | `visualizers/scenes/candyslots.py` | Drei Automaten, Einsatz in Bonbons |
| 6 | Lagerfeuer | **WOLKENWIESE** `cloudmeadow` | `visualizers/scenes/cloudmeadow.py` | Picknick auf der Wolke, Tag und Nacht, Regenbogen wächst mit der Musik |
| 7 | Systemfehler | **GRAULAND** `greyland` | `visualizers/scenes/greyland.py` | Der Farbdieb saugt Farbe um Farbe aus der Welt |

Stimme: hell, fröhlich, zu schnell (`de_DE-ramona-low`, höher gestellt, Märchenhall), eigene Sätze je Modus.

**Die Crew (Runde 2):** Marcs Kumpels ziehen als Trickfilmfiguren ins Regenbogenland ein, jeder im Einhorn-Strampler in
seiner Farbe. Plätze: Fans am Bahnrand, Reiter im Verkehr und Spalier auf der Rutsche; Wurfobjekte und Karussell im
Strudel; Gesichter als Masken des Einhorns ("das Einhorn ist heute …"); vierter Automat DIE CREW im Casino; Picknickgäste
auf der Decke der Wolkenwiese; Dorfbewohner und Vermisstenplakate in Grauland ("VERMISST: DIE FARBE VON …"). Namen,
Spitznamen und je eine Eigenheit stehen in `config/crew.toml`. Bildformate, Prompts und die Anweisung an den Bot: Abschnitt
"Runde 2: Die Crew" am Ende.

---

## Stil (gilt für ALLE Bilder dieses Themas)

Kein Fotorealismus. Alle Bilder im selben Look: hochwertiges 3D-Animationsfilm-Bild, glänzende Bonbon-Oberflächen, weiches
warmes Licht, satte Pastell- und Regenbogenfarben, verspielt und niedlich, sehr detailliert. Kein lesbarer Text, keine
Wasserzeichen, keine Rahmen. Szenen 16:9, mindestens 1600 Pixel breit. Bögen genau mit der genannten Spalten- und Reihenzahl,
gleich große Zellen, Objekt zentriert, gleiche Größe je Zelle, Hintergrund reines Schwarz (#000000), keine Rasterlinien.

Diesen Satz jedem Prompt voranstellen (unten als `STYLE` abgekürzt):
```
High-end 3D animated movie still, glossy candy-like materials, soft warm lighting, saturated pastel rainbow colors, whimsical, cute, highly detailed, no text, no watermark.
```

---

## Taste 1 – Taxistand

Fahrerfoto als Einhorn-Pilot, Schein in Rosa, links das Missionslogo mit schwebenden Süßigkeiten.

- `taxi_driver` (quadratisch, mind. 1024): das Fahrerfoto wie bei den anderen Themen (gleiche Vorlage wie `assets/taxi/cyber/driver.png`,
  gleicher Bildausschnitt: Kopf und Schultern frontal, Augen auf gleicher Höhe), umgestaltet zum Einhorn-Piloten.
- `taxi_mission` (Logo auf Schwarz, ohne Text): Emblem des Regenbogenlands.
- `taxi_sprites` (8x3 Bogen, schwarz): 24 kleine schwebende Dinge.

## Taste 2 – REGENBOGENRUTSCHE (`rainbowride`)

Man reitet auf einem Einhorn über eine endlose Regenbogenbahn hoch am Himmel. Anders als Neonfahrt und Zeitsprung hat die
Bahn Kurven, Kuppen und Senken (im Shader gerechnet, die Bahn selbst ist NICHT im Bild), der Hintergrund schwenkt mit.
Unten in der Bildmitte sieht man Kopf und Hals des Einhorns von hinten (Mähne weht, Farbe wandert mit der Musik). Tempo =
Energie, jeder Beat rückt die Farbstreifen der Bahn weiter und lässt das Einhorn springen, Bass = Hufschlag, Höhen =
Glitzer. Am Rand ziehen Lollibäume und Zuckerstangen vorbei, auf der Bahn Verkehr (fliegende Schweine, Schnecke mit
Rakete, ein Golfcart mit Luftballons), am Himmel Ballons, Wal und Zeppelin. Sterne und Herzen auf der Bahn werden
eingesammelt (Zähler), Gewitterwolken und Bananenschalen umritten (Autopilot wie Neonfahrt, Knüppel links/rechts
überstimmt). Alle 70–120 s taucht die Bahn in eine Wolke und kommt in einem neuen Wolkenreich heraus. Ereignisse alle
30–60 s: Looping (die Welt dreht sich einmal), Donut-Tor (man fliegt durch das Loch), Bonbonregen, Sternschnuppen,
Regenbogen-Booster, und selten der Farbdieb am Bahnrand: ein Stück der Bahn wird grau. Oben = Konfettikanone,
unten = Welt steht kopf, ENTER = losreiten/Booster, Kippschalter = anhalten. Drop = Booster + Looping.

Bilder:
- `ride_realm_0` … `ride_realm_5` (16:9): die sechs Wolkenreiche als Panorama OHNE Bahn. In allen sechs dieselbe Kamera:
  Blick geradeaus aus großer Höhe, Horizont genau auf halber Bildhöhe, untere Bildhälfte = Wolkenmeer bzw. Landschaft tief
  unten und weit weg, obere Hälfte = Himmel mit den Wahrzeichen am Horizont. Nichts Großes im Vordergrund.
- `ride_rider` (4x1 Bogen, schwarz): Kopf und Hals des Einhorns von hinten aus Sicht des Reiters.
- `ride_traffic` (8x2 Bogen, schwarz): 16 Verkehrsteilnehmer von hinten.
- `ride_side` (8x2 Bogen, schwarz): 16 hohe Dinge am Bahnrand, Fußpunkt unten in der Zelle.
- `ride_items` (8x2 Bogen, schwarz): Reihe 1 Sammelsachen, Reihe 2 Hindernisse.
- `ride_flyers` (8x2 Bogen, schwarz): 16 fliegende Dinge am Himmel.
- `ride_donut` (quadratisch, schwarz): ein riesiger Donut von vorne, das Loch genau in der Bildmitte.

## Taste 3 – ZUCKERWATTESTRUDEL (`candyvortex`)

Gegenstück zum Schwarzen Loch: eine riesige Zuckerwattemaschine in einer Bonbonfabrik. Der Strudel in der Schüssel wird
im Shader gerechnet (rosa und hellblaue Fäden drehen sich, pulsen mit dem Bass, Farbe kippt beim Drop). Knüppel
links/rechts wirft ein Objekt von dieser Seite hinein: es wird angesogen, über eine Minute zu Zuckerfäden gezogen und als
farbiges Band in den Strudel gewickelt. Oben = Konfettikanone (Schwarm), unten = Umkehrung: die Maschine spuckt alles als
Bonbonregen wieder aus (8 s), ENTER = Regenbogenstrahl aus der Mitte, Kippschalter = Nahaufnahme. Beat = Zuckerringe
laufen durch die Halle, die Lampen der Fabrik blinken als Lauflicht.

Bilder:
- `vortex_scene` (16:9): die Fabrikhalle mit der Maschine, Schüssel leer.
- `vortex_objects` (6x4 Bogen, schwarz): 24 Wurfobjekte.
- `candy_bits` (8x2 Bogen, schwarz): 16 kleine Süßigkeiten (auch für den Regenbogenrülpser, Bonbonregen und Gewinne).

## Taste 4 – DAS EINHORN (`unicorn`)

Gegenstück zu HAL: EIN Einhorn mit 32 Gesten auf einer Wolkenbühne (Technik wie das Orakel: ein Kopf, viele Gesten, gleiche
Lage in jeder Zelle). Es schläft bei Stille, nickt zum Beat, wechselt die Gesten mit der Energie (ruhig, mittel, wild),
blinzelt, die Mähne wechselt mit der Musik die Farbe, das Horn glitzert mit den Höhen. Darunter acht Luftballons in den
Regenbogenfarben = die acht Frequenzbänder (im Shader, blasen sich mit der Bandenergie auf). Knüppel = Gestenfolgen
(links Kuss und Flirt, rechts Augenrollen und beleidigt, oben Jubel, unten schmollen), ENTER = es singt, Kippschalter AN =
Regenbogenrülpser (würgen, Mund auf, ein Regenbogen mit Süßigkeiten schießt heraus, abwischen). Beim Drop und alle 45–90 s
setzt es ein Kostüm auf (Sonnenbrille, Partyhut, Wikingerhelm …), später die Gesichter der Crew.

Bilder:
- `unicorn_scene` (16:9): leere Wolkenbühne.
- `unicorn_main` (8x4 Bogen, schwarz): dasselbe Einhorn in 32 Gesten.
- `unicorn_costumes` (8x2 Bogen, schwarz): 16 Kostümteile, nur das Teil ohne Kopf.

## Taste 5 – LOLLIPOP-CASINO (`candyslots`)

Slotmaschine des Themas, drei Walzen, drei Automaten (Knüppel links/rechts): SÜSSWARENLAND, EINHORNSTALL, WOLKENBÄCKEREI.
Einsatz in Bonbons. Gewinne: klein = Konfetti, groß = Luftballons und Bonbonregen, Jackpot (Regenbogen dreifach) = das
Einhorn galoppiert über die Walzen.

Bilder:
- `candy_frame` (16:9): Rahmen des Automaten, Mitte reines Schwarz.
- `candy_sweets`, `candy_stable`, `candy_bakery` (je 3x3 Bogen, Querformat-Zellen 3:2): die Symbole, unten rechts immer der Jackpot.
- `hero_unicorn` (8x1 Bogen, schwarz): galoppierendes Einhorn von der Seite, acht Phasen (auch für Grauland und die Wolkenwiese).

## Taste 6 – WOLKENWIESE (`cloudmeadow`)

Das ruhige Programm: Picknick auf einer Wolkenwiese hoch über dem Regenbogenland. Der Tag wandert in `cycle_minutes`
durch Morgen, Tag, Abend, Nacht (vier Fassungen desselben Bildes, weich überblendet). Der Regenbogen (Shader) wird mit der
Energie heller und breiter, Wolken treiben mit den Mitten, Höhen = Schmetterlinge am Tag und Glühwürmchen in der Nacht,
Beat = die Blumen wippen. Oben = Luftballons steigen auf, unten = ein Schaf hüpft über die Wiese, links/rechts = Wind
(Wolken, Gras, Ballons), ENTER = ein zweiter Regenbogen wächst von links nach rechts über den Himmel, Kippschalter = Blick
in den Himmel. Von selbst: Zeppelin, Heißluftballon, Papierflieger, nachts Sternschnuppen und das Einhorn galoppiert über den
Mond. Die Picknickdecke im Vordergrund bleibt leer (dort sitzt später die Crew).

Bilder:
- `meadow_day` (16:9): die Szene am Tag.
- `meadow_dawn`, `meadow_sunset`, `meadow_night` (16:9): DASSELBE Bild zu anderer Tageszeit (Bildbearbeitung von
  `meadow_day`, Kamera und alle Gegenstände deckungsgleich, nur Licht, Himmel und Farben ändern sich).
- `meadow_things` (8x3 Bogen, schwarz): Ballons, Tiere, Himmelsdinge.

## Taste 7 – GRAULAND (`greyland`)

Die dunkle Seite. Der Farbdieb kommt: ein langer grauer Herr mit Melone und einem Farbsauger. Wellen: DER FARBDIEB KOMMT
(Farbschlieren ziehen aus dem Bild zu seinem Sauger), FARBE UM FARBE (Rot stirbt zuerst, dann Orange, Gelb … im Shader
wird jeweils ein Farbton entsättigt, Einblendung "ROT IST WEG"), GRAULAND (das tote Bild: Teer tropft vom Himmel, graue
Gestalten stehen herum und schauen), STILLE (fast schwarz-weiß, nur ein Herzschlag in Farbe). Bass = Herzschlag, Beat =
Zucken und Bildsprung, Drop = der ganze Regenbogen kehrt mit einem Knall zurück und verblasst wieder. Knüppel links/rechts =
Farbeimer werfen (ein Klecks Farbe kommt zurück, kurz), oben = Regenbogenkanone, unten = unter die Decke (dunkel, nur ein
Taschenlampenkreis), ENTER = das Einhorn zu Hilfe rufen (galoppiert durchs Bild und zieht eine Farbspur), Kippschalter =
Konfettibombe.

Bilder:
- `greyland_scene` (16:9): das bunteste Bild des Themas, Dorf im Regenbogenland.
- `greyland_dead` (16:9): DASSELBE Bild tot und grau (Bildbearbeitung von `greyland_scene`, deckungsgleich).
- `greyland_thief` (4x2 Bogen, schwarz): der Farbdieb in acht Posen.
- `greyland_creatures` (4x3 Bogen, schwarz): zwölf graue Gestalten.

---

## Prompts (für den Bot; Dateiname = Name ohne Endung; jedem Prompt `STYLE` voranstellen)

### Taxistand

**taxi_driver** (Bildbearbeitung des Fahrerfotos, quadratisch)
```
STYLE Turn the man in this photo into a cheerful unicorn pilot, keep his face recognizable, same framing (head and shoulders, frontal): a fluffy cotton-candy pink aviator cap with a small golden spiral unicorn horn on the forehead, round flight goggles pushed up, a rainbow striped scarf, tiny stars and glitter on his cheeks, pastel sky with a rainbow and clouds behind him. Square image
```
**taxi_mission**
```
STYLE Emblem on a pure black background, centered: a round badge made of a rainbow arch over fluffy clouds, a white unicorn head with a golden horn in the middle, small wings left and right, stars and hearts around it, glossy enamel pin look, no letters, no text
```
**taxi_sprites**
```
STYLE Sprite sheet, exactly 8 columns and 3 rows, 24 cells of identical size, pure black background, each cell one small floating object centered, same scale: lollipop, gummy bear, donut with sprinkles, cupcake, candy cane, ice cream cone, gold star, pink heart, tiny white unicorn, cloud with a smiling face, small rainbow, red balloon, cotton candy on a stick, macaron, cherry, jelly bean, crown, gem, butterfly, music note made of candy, golf ball with tiny wings, soap bubble, shooting star, four leaf clover
```

### Regenbogenrutsche

Allen sechs Reichen voran (gleiche Kamera):
```
STYLE Wide panorama seen from very high up in the sky looking straight ahead, the horizon exactly at half the image height, the lower half shows the land far below and far away, the upper half is open sky, nothing large in the foreground, no road, no vehicles, 16:9
```
**ride_realm_0** ZUCKERWATTEWOLKEN `... an endless sea of pink and light blue cotton candy clouds at sunrise, a few cloud towers on the horizon, soft golden light`
**ride_realm_1** BONBONGEBIRGE `... a mountain range made of giant candy: peaks of striped hard candy and lollipop forests far below, rivers of syrup, bright midday sun`
**ride_realm_2** EISCREMEGLETSCHER `... glaciers and mountains made of ice cream scoops in pastel colors with chocolate sauce and wafer cliffs, cold mint and vanilla light, sprinkles as snow`
**ride_realm_3** LUFTBALLONSTADT `... a floating city of cloud castles carried by thousands of colorful balloons on the horizon, kites and flags, bright blue sky`
**ride_realm_4** STERNENMEER `... night: a calm sea of dark blue clouds under a huge starry sky with a smiling crescent moon, glittering star dust, purple and deep blue`
**ride_realm_5** SCHOKOVULKAN `... sunset: a big chocolate volcano on the horizon erupting with marshmallows and caramel lava, orange and pink sky, fields of cookies below`

**ride_rider**
```
STYLE Sprite sheet, exactly 4 columns and 1 row, pure black background. Each cell shows the SAME white unicorn seen from directly behind and slightly above, from the point of view of its rider: only the back of the head and the upper neck, two ears, a golden spiral horn pointing forward, a long flowing rainbow mane, pink reins leading toward the bottom edge; the unicorn fills the lower half of the cell and touches the bottom edge, the upper half of the cell is empty black. Same size and position in every cell. Cell 1: head straight. Cell 2: head turned slightly to the left. Cell 3: head turned slightly to the right. Cell 4: head lowered in full sprint, mane flying back
```
**ride_traffic**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one funny traveller seen from behind, same scale, centered. Row 1: teddy bear riding a small unicorn, flying pig with aviator goggles, little car made of a cloud, snail with a rocket on its shell, pink bumper car, duck on roller skates, golf cart decorated with balloons, llama with a rainbow scarf. Row 2: sheep on a skateboard, turtle with a propeller hat, giant yellow rubber duck, cat on a flying carpet, penguin on a sled, corgi with a cape, panda on a scooter, frog on a unicycle
```
**ride_side**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one tall object standing upright, its base touching the bottom of the cell, same scale. Row 1: giant swirl lollipop, giant candy cane, cotton candy tree, tower of ice cream cones, gumball machine, cupcake house, red mushroom with white dots, pole with a bunch of balloons. Row 2: fluffy cloud pillar with a smiling face, pole with a rainbow flag, giant donut on a stick, pink crystal, giant gummy bear statue, signpost with heart shaped blank signs, golf hole flag standing on a small cloud, small cloud castle tower
```
**ride_items**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one object centered, same scale. Row 1 (treasures, glowing): gold star, pink heart, donut with sprinkles, swirl lollipop, sparkling gem, cupcake, pair of cherries, small golden crown. Row 2 (obstacles): grumpy grey storm cloud with a small lightning bolt, banana peel, puddle of pink chewing gum, grumpy grey cat, dropped ice cream scoop, cactus in a pot, pile of toy bricks, puddle of green glitter slime
```
**ride_flyers**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one flying thing centered, same scale. Row 1: rainbow striped hot air balloon, small zeppelin with rainbow stripes, flying whale with tiny wings, white pegasus, paper plane, dragon kite, small house carried by balloons, flying cupcake with wings. Row 2: cloud with a sleeping face, sun wearing sunglasses, crescent moon with a nightcap, shooting star, pink flying saucer, giant butterfly, fairy with a wand, flock of five colorful birds
```
**ride_donut**
```
STYLE One giant pink glazed donut with colorful sprinkles seen exactly from the front, perfectly round, the hole exactly in the center of the image, the donut fills the whole square image, pure black background and pure black inside the hole, square image
```

### Zuckerwattestrudel

**vortex_scene**
```
STYLE Interior of a huge fantastic candy factory hall, in the center a gigantic cotton candy machine seen slightly from above: a wide round shiny metal bowl that is EMPTY and softly glowing pink inside, the bowl sits exactly in the middle of the image and takes about one third of the image width; around it pipes with flowing syrup, conveyor belts with sweets, rows of round light bulbs, glass tanks with colored sugar, candy cane columns, no people, 16:9
```
**vortex_objects**
```
STYLE Sprite sheet, exactly 6 columns and 4 rows, 24 cells of identical size, pure black background, each cell one object centered, same scale: giant gummy bear, donut, swirl lollipop, cupcake, candy cane, chocolate bar, ice cream cone, macaron, jar of jelly beans, marshmallow, pretzel, cookie, yellow rubber duck, teddy bear, plush unicorn, balloon dog, disco ball, golf ball, golf cart, garden gnome, inflatable flamingo ring, birthday cake with candles, piñata, golden crown
```
**candy_bits**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell one small glossy sweet centered, same scale: red gummy bear, green gummy bear, wrapped candy pink, wrapped candy blue, small lollipop, jelly bean, gold star sprinkle, pink heart candy, mini donut, candy corn, peppermint swirl, chocolate drop, gumball yellow, gumball purple, sugar cube with sparkle, tiny rainbow
```

### Das Einhorn

**unicorn_scene**
```
STYLE An empty theatre stage built on a fluffy cloud high in the sky: pink velvet curtains on the left and right, a garland of stars and round light bulbs along the top, spotlights shining onto the EMPTY center of the stage, the floor is soft white cloud, pastel sky with a faint rainbow in the background, the center two thirds of the image are empty, nobody on stage, 16:9
```
**unicorn_main**
```
STYLE Sprite sheet, exactly 8 columns and 4 rows, 32 cells of identical size, pure black background. Every cell shows the SAME character: a white unicorn with a golden spiral horn, big expressive eyes with long lashes, a thick flowing rainbow mane, pink cheeks; head and neck only, frontal, same scale and same position in every cell, only the expression and head pose change. Row 1: neutral looking straight, looking left, looking right, looking up, looking down, head tilted left, head tilted right, half profile to the left. Row 2: half profile to the right, chin raised arrogant, chin lowered lurking with a sly look, eyes closed sleeping, winking, one eyebrow raised, eyes wide in shock, soft smile. Row 3: wide grin showing teeth, laughing with open mouth, angry with snorting nostrils, neighing with mouth wide open, talking with mouth half open, talking with rounded mouth, tongue out, cheeks puffed. Row 4: dizzy with spiral eyes, blowing a kiss with heart eyes, nodding forward, retching with bulging cheeks bent forward, bent forward with mouth wide open, bent forward with a rainbow pouring out of the mouth, exhausted with tongue hanging out, singing with head thrown back and mouth wide open
```
**unicorn_costumes**
```
STYLE Sprite sheet, exactly 8 columns and 2 rows, 16 cells of identical size, pure black background, each cell ONE costume piece only (no head, no face, nobody wearing it), frontal, centered, same scale, sized to fit on a horse head: heart shaped pink sunglasses, striped party hat with pom-pom, golden crown, red clown nose with a rainbow curly wig, sombrero, viking helmet with horns, white chef hat, diving mask with snorkel, purple wizard hat with stars, cowboy hat, big headphones, red and blue 3D glasses, colorful wrestling mask, astronaut helmet with open visor, white golf cap, black pirate hat with an eye patch
```

### Lollipop-Casino

**candy_frame**
```
STYLE Frame of a candy themed slot machine seen exactly frontally and filling the whole image: the border is made of red and white candy canes, swirl lollipops, gummy bears, frosting and rows of round glowing light bulbs, a small white unicorn peeks over the upper right corner and a jar of jelly beans stands in the lower left corner; the entire central area is one solid pure black rectangle with slightly rounded corners, about 80 percent of the width and 85 percent of the height, nothing drawn inside it; 16:9
```
**candy_sweets** (SÜSSWARENLAND)
```
STYLE Sprite sheet, exactly 3 columns and 3 rows of equally sized landscape cells (3:2), each cell one object centered on a pure black background, same scale: red gummy bear, donut with pink glaze, swirl lollipop, cupcake with a cherry, candy cane, chocolate bar, ice cream cone, jar of jelly beans, and last (bottom right) a glowing rainbow with a golden star on top
```
**candy_stable** (EINHORNSTALL)
```
STYLE Sprite sheet, exactly 3 columns and 3 rows of equally sized landscape cells (3:2), each cell one object centered on a pure black background, same scale: white unicorn head, golden horseshoe, pink saddle, golden spiral horn, bucket full of glitter, carrot with a bow, rainbow colored horse tail, small trophy cup, and last (bottom right) a glowing rainbow with a golden star on top
```
**candy_bakery** (WOLKENBÄCKEREI)
```
STYLE Sprite sheet, exactly 3 columns and 3 rows of equally sized landscape cells (3:2), each cell one object centered on a pure black background, same scale: fluffy cloud shaped bread, croissant, pink layered cake, pretzel, stack of pancakes with syrup, macaron tower, rolling pin with flour, chef hat, and last (bottom right) a glowing rainbow with a golden star on top
```
**hero_unicorn**
```
STYLE Sprite sheet, exactly 8 columns and 1 row, pure black background, eight cells of identical size, each cell the SAME white unicorn with golden horn and rainbow mane and tail seen exactly from the side, facing right, full body, same scale, eight consecutive phases of a gallop cycle (legs gathered, pushing off, fully stretched in the air, front legs landing, and so on), like frames of an animation
```

### Wolkenwiese

**meadow_day**
```
STYLE A peaceful picnic meadow on top of a huge fluffy cloud high in the sky at midday: soft green grass with daisies and tulips growing on the cloud, in the lower center foreground an EMPTY red and white checkered picnic blanket with a wicker basket, a teapot and cupcakes at its edge (nobody sitting on it), a small tree with pink blossoms on the left, a wooden signpost without text on the right, beyond the edge of the cloud a wide view over rolling pastel hills far below and more clouds, the upper half of the image is open blue sky, no rainbow, no animals, no people, 16:9
```
**meadow_dawn** (Bildbearbeitung von `meadow_day`)
```
Edit this image: exactly the same scene, same camera, every object in exactly the same place; change only the time of day to early morning: pink and peach sky, low golden sun at the horizon on the left, long soft shadows, morning mist between the hills
```
**meadow_sunset** (Bildbearbeitung von `meadow_day`)
```
Edit this image: exactly the same scene, same camera, every object in exactly the same place; change only the time of day to sunset: orange and purple sky, the sun low at the horizon on the right, warm rim light on the grass and the blanket
```
**meadow_night** (Bildbearbeitung von `meadow_day`)
```
Edit this image: exactly the same scene, same camera, every object in exactly the same place; change only the time of day to night: deep blue sky full of stars, a big full moon in the upper right, cool moonlight, a small glowing lantern next to the picnic basket
```
**meadow_things**
```
STYLE Sprite sheet, exactly 8 columns and 3 rows, 24 cells of identical size, pure black background, each cell one object centered, same scale. Row 1 (balloons with a short string): round red balloon, pink heart balloon, gold star balloon, unicorn shaped balloon, long blue balloon, rainbow striped balloon, yellow smiley balloon, bunch of three balloons. Row 2: fluffy white sheep standing seen from the side, the same sheep jumping with legs stretched, butterfly with open wings, butterfly with closed wings, bumblebee, small bird flying, diamond kite with a tail of bows, ladybug. Row 3: rainbow striped hot air balloon, small zeppelin, paper plane, cloud with a happy face, cloud with a sleepy face, sun wearing sunglasses, crescent moon with a nightcap, shooting star
```

### Grauland

**greyland_scene**
```
STYLE The most colorful village imaginable in a rainbow land: little candy houses with frosting roofs around a village square with a fountain of lemonade, a huge bright rainbow across the sky, lollipop trees, flower beds in every color, balloons, bunting flags without text, two white unicorns grazing, a winding path of rainbow cobblestones leading from the foreground to the square, sunny day, 16:9
```
**greyland_dead** (Bildbearbeitung von `greyland_scene`)
```
Edit this image: exactly the same village, same camera, every building in exactly the same place, but all color has been drained from the world: everything is grey, ash and dull, the rainbow is a cracked grey arch, the lollipop trees are bare and dead, the flowers are withered, the fountain is dry, black tar drips from the roofs and from the sky, the balloons hang limp, the two unicorns stand grey with empty white eyes, cold fog, overcast sky, eerie and sad
```
**greyland_thief**
```
STYLE but in dull grey tones: Sprite sheet, exactly 4 columns and 2 rows, 8 cells of identical size, pure black background. Every cell shows the SAME villain, full body, same scale: a very tall thin grey gentleman with a pale grey face, a grey bowler hat, a long grey coat and a grey briefcase, carrying a strange vacuum cleaner on his back whose hose and funnel he holds in his hands; the glass tank of the vacuum cleaner is filled with swirling stolen rainbow colors (the only color on him). Poses: standing still with the hose lowered, sneaking to the left, sneaking to the right, pointing the funnel upward and sucking, pointing the funnel at the viewer and sucking, leaning toward the viewer with a creepy thin smile, startled with raised arms, running away with his coat flying
```
**greyland_creatures**
```
STYLE but in dull grey tones: Sprite sheet, exactly 4 columns and 3 rows, 12 cells of identical size, pure black background, each cell one sad colorless creature centered, same scale, eerie but cute: grey unicorn with empty white eyes and a drooping horn, melting grey teddy bear, grey clown holding limp grey balloons, rain cloud with hollow eyes, wilted sunflower with a sad face, cracked porcelain doll, grey gummy bear with a bite missing, grey lollipop with a face dripping tar, sheep made of ash, scarecrow with button eyes, grey cat with glowing white eyes, deflated grey balloon dog
```

---

## Anweisung an den Bot (Runde 1)

Erzeuge die Bilder aus `docs/rainbow_plan.md`, Abschnitt "Prompts", und speichere sie als PNG unter
`assets/rainbow/raw/<name>.png` (Ordner anlegen). Jedem Prompt den Stil-Satz `STYLE` aus dem Abschnitt "Stil" voranstellen
(bei den drei Bildbearbeitungen `meadow_dawn`, `meadow_sunset`, `meadow_night` und bei `greyland_dead` stattdessen das
jeweilige Ausgangsbild mitgeben). 35 Bilder, in dieser Reihenfolge, nach jedem Block committen und pushen, damit Claude
Code schon schneiden und testen kann:

1. Rutsche: `ride_realm_0` bis `ride_realm_5`, `ride_rider`, `ride_traffic`, `ride_side`, `ride_items`, `ride_flyers`, `ride_donut`
2. Einhorn: `unicorn_scene`, `unicorn_main`, `unicorn_costumes`, `candy_bits`
3. Strudel: `vortex_scene`, `vortex_objects`
4. Wolkenwiese: `meadow_day`, dann daraus `meadow_dawn`, `meadow_sunset`, `meadow_night`, dazu `meadow_things`
5. Grauland: `greyland_scene`, daraus `greyland_dead`, dazu `greyland_thief`, `greyland_creatures`
6. Casino: `candy_frame`, `candy_sweets`, `candy_stable`, `candy_bakery`, `hero_unicorn`
7. Taxistand: `taxi_driver` (aus dem Fahrerfoto, das schon für die anderen Themen benutzt wurde), `taxi_mission`, `taxi_sprites`

Wichtig:
- Überall derselbe Stil (3D-Animationsfilm, Bonbonglanz), nirgends Fotorealismus, kein lesbarer Text.
- Szenen 16:9, mindestens 1600 Pixel breit. Bögen exakt mit der genannten Spalten- und Reihenzahl, alle Zellen gleich
  groß, Hintergrund reines Schwarz, keine Rasterlinien, kein Objekt ragt in die Nachbarzelle.
- Rückmeldung zu Block 1 (Rutsche, 04.12.): alle zwölf Bilder sind eingebaut und passen im Stil. Für die nächsten Bögen
  bitte: Grund reines Schwarz (`ride_items` kam als schwarze Kästen auf Weiß), keine Trennlinien (`ride_traffic`,
  `ride_flyers` hatten graue Linien), genau die genannte Reihenzahl (`ride_items` hatte eine dritte Reihe), Szenen ohne
  Naht (`ride_realm_3` hatte eine dunkle Linie quer durchs Bild). Claude Code hat das diesmal herausgerechnet.
- `ride_realm_0` bis `_5`: gleiche Kamera, Horizont auf halber Höhe, KEINE Bahn im Bild.
- `ride_rider`, `unicorn_main`, `hero_unicorn`, `greyland_thief`: in allen Zellen exakt dieselbe Figur, gleiche Größe und
  Lage, nur Pose oder Geste ändert sich. Gelingt das in einem Bild nicht, lieber zwei Anläufe als ein Bogen mit
  wechselnder Figur.
- `unicorn_costumes`: nur das Kostümteil, kein Kopf darunter.
- `candy_frame`: die Mitte ist eine einzige reine Schwarzfläche.
- Die vier Wiesenbilder und die zwei Graulandbilder müssen deckungsgleich sein (Bildbearbeitung, nicht neu erzeugen).
- Nichts freistellen, nichts zuschneiden, nichts installieren. Nur die Rohbilder ablegen.

Vor dem Committen `git pull --no-rebase origin claude/new-session-3cbx1m`, dann auf denselben Branch pushen.

---

## Runde 2: Die Crew

Jeder Kumpel bekommt eine Trickfilmfigur im Stil des Themas, erzeugt aus seinem Foto. Die Fotos selbst kommen NICHT ins
Repository (es ist öffentlich): Marc gibt sie dem Bot direkt in Discord mit, der Bot legt nur die fertigen Trickfilmbilder
ab. Je Person zwei Bögen, jeweils vier Bilder nebeneinander auf reinem Schwarz:

| Datei | Inhalt (von links nach rechts) | wird zu |
|---|---|---|
| `crew_<n>_heads` | Kopf frontal: lächelt, lacht mit offenem Mund, erschrocken, zwinkert | `assets/rainbow/crew_heads.png` (4 x n à 256) |
| `crew_<n>_body` | ganze Figur im Einhorn-Strampler: winkt, jubelt im Sprung, sitzt im Schneidersitz mit Cupcake, reitet von hinten gesehen auf einem Hüpf-Einhorn und schaut über die Schulter zurück | `assets/rainbow/crew_body.png` (4 x n à 256x384) |

`<n>` = Nummer der Person in `config/crew.toml` (1 bis 5, Reihenfolge der Fotos). Farbe des Stramplers je Person:
1 rosa, 2 mintgrün, 3 gelb, 4 himmelblau, 5 fliederfarben. Daraus baut `scripts/crew_assets.py` (über
`scripts/rainbow_assets.sh`) die beiden Bögen und den Casino-Bogen `assets/slots/candy_crew.png`. Fehlt eine Person,
läuft alles mit den übrigen.

### Prompts Crew (je Person einmal, mit dem Foto als Vorlage; `SUIT` = Farbe der Person)

**crew_<n>_heads**
```
STYLE Turn the man in the attached photo into a 3D animated movie character. Keep him clearly recognizable: same hairstyle and hair color, same beard or stubble, same face shape, same eye color, same eyebrows; if he wears a cap or glasses in the photo, keep them. Character sheet, exactly 4 portraits side by side in one row, 4 cells of identical size, pure black background, no lines between the cells. Every cell shows the SAME character, head and neck only, same size, same position, facing the camera. Expressions from left to right: friendly closed-mouth smile; laughing out loud with wide open mouth; shocked with wide eyes and open mouth; cheeky wink with one eye closed and a grin
```
**crew_<n>_body**
```
STYLE The same 3D animated movie character as in the attached head sheet (the man from the attached photo, clearly recognizable). Character sheet, exactly 4 full body figures side by side in one row, 4 cells of identical size, pure black background, no lines between the cells, feet fully visible, same scale in every cell. He wears a fluffy SUIT unicorn onesie with a small golden horn and a rainbow mane on the hood, the hood is pushed back so his hair and face stay visible. Poses from left to right: standing and waving at the camera with one hand; jumping and cheering with both arms up; sitting cross-legged on the ground holding a cupcake; seen from behind, riding a white bouncy toy unicorn (space hopper with a unicorn head), looking back over his shoulder at the camera with a grin
```

### Anweisung an den Bot (Runde 2)

Marc hängt fünf Fotos an die Nachricht (Reihenfolge = Nummer 1 bis 5). Die Fotos nur als Vorlage für die Bilderzeugung
benutzen, NICHT ins Repository legen und nirgends sonst speichern oder hochladen.

Für jede Person `n` zwei Bilder erzeugen (Prompts oben, `STYLE` aus dem Abschnitt "Stil" voranstellen, `SUIT` durch die
Farbe ersetzen: 1 pink, 2 mint green, 3 yellow, 4 sky blue, 5 lilac):
1. `crew_<n>_heads` mit dem Foto als Vorlage,
2. `crew_<n>_body` mit dem Foto UND dem eben erzeugten `crew_<n>_heads` als Vorlage (damit es dieselbe Figur bleibt).

Als PNG unter `assets/rainbow/raw/crew_<n>_heads.png` und `assets/rainbow/raw/crew_<n>_body.png` ablegen, zusammen 10
Bilder, breites Format (16:9 oder breiter). Nach jeder Person committen und pushen.

Wichtig:
- Die Person muss wiederzuerkennen sein (Frisur, Bart, Gesichtsform, Mütze), aber als freundliche Trickfilmfigur, kein Foto.
- In allen vier Zellen dieselbe Figur in gleicher Größe; reines Schwarz dahinter, keine Rasterlinien, keine Kästen, kein Text.
- Bei `crew_<n>_body` müssen die Füße ganz im Bild sein, die Figuren dürfen sich nicht berühren.
- Runde 1 läuft unverändert weiter (Reihenfolge der Blöcke wie oben); die Crew kann dazwischengeschoben werden.
- Nichts freistellen, nichts zuschneiden, nichts installieren. Nur die Rohbilder ablegen.

Vor dem Committen `git pull --no-rebase origin claude/new-session-3cbx1m`, dann auf denselben Branch pushen.
