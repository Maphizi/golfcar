# GolfCar – Tastenbelegung & Eingabe-Architektur

## PXN-CB1 Buttonboard + Joystick

### Eingabe-Architektur
Der PXN-CB1 hat zwei Linux-Interfaces:
- **event5** (Keyboard-Interface): sendet F-Tasten – wird vom Launcher **ignoriert**
- **event7** (Gamepad-Interface): sendet BTN-Codes – verarbeitet vom Launcher
- **dpad_remap.py**: eigenständiger Thread, liest event7 und injiziert echte Key-Events via uinput

### D-Pad (Joystick-Pfeiltasten)
Werden via `dpad_remap.py` als echte Pfeiltasten injiziert (KEY_LEFT/RIGHT/UP/DOWN).
Funktionieren systemweit in EmulationStation, KITT und allen anderen Apps.

| Richtung | Injizierter Key |
|---|---|
| Links | KEY_LEFT |
| Rechts | KEY_RIGHT |
| Oben | KEY_UP |
| Unten | KEY_DOWN |

Die HID-Codes von Startknopf, Kippschalter und Sprechtaste stehen in `config/settings.toml` `[buttons]`
(`start_code`, `kipp_code`, `kipp_mode`, `talk_code`, `attract_code` 275, `horn_code` 269, `horn2_code` 268, `debounce_ms`), nicht mehr
im Python-Code. Kippschalter A = 271 (unten) / 270 (oben), B = 273 / 272 in `keymap.toml` (Standard: A = `fx`, B = `talk`). Der andere
Drehknopf sendet KEY_VOLUMEUP/DOWN (Lautstärke), der andere KEY_NEXTSONG/PREVIOUSSONG (LED-Helligkeit). REL_MISC schickt das Board
dauernd mit fester Stellung, das ist kein Knopf.
`scripts/input_monitor.py 10` zeigt je Taste Code, Werte, Rate und ob sie von selbst periodisch sendet. `scripts/board_learn.py [sek]`:
5 s Ruhephase (was das Board von selbst schickt), dann 60 s freie Zeit für Hupe Seite 2, Kippschalter A/B (unten/oben) und beide
Drehknöpfe; gibt den Zeitverlauf und die Einträge für `[buttons]`/`keymap.toml` aus (Codes 268/270-274 sind die noch unbelegten Schalter).

### Startknopf (HID-Code 266, `[buttons].start_code`)
→ Injiziert `KEY_ENTER` – universelle Bestätigung / Losfliegen im Planeten-Modus

### Kippschalter (HID-Code 267, `[buttons].kipp_code`) – Toggle
Statusbehaftet (`kipp_mode = "toggle"`) – jeder Druck wechselt den Zustand; `"state"` nimmt value 1/0 als AN/AUS:
- **AN** (erster Druck) → injiziert `KEY_SPACE` → startet Warp-Flug (Planeten)
- **AUS** (zweiter Druck) → injiziert `KEY_BACKSPACE` → stoppt Warp-Flug
- Bei HAL 3000 (Taste 4): nur mit `[hal].kipp_talk = true` (Standard aus) AN = Sprechmodus, AUS = Musik normal

### Sprechtaste (Action `talk` oder `[buttons].talk_code`)
Nur mit `[hal].mic = true` (Standard false: HAL ohne Mikrofon, Musik wird nie abgesenkt).
Eigene Taste, NICHT der Kippschalter (der bleibt SPACE/BACKSPACE für den Navigationscomputer). Entweder
`[buttons].talk_code = N` in settings.toml oder in `config/keymap.toml` `code = N` mit `action = "talk"` (Code steht
im Launcher-Log als "Taste ohne Belegung" oder im input_monitor). Soll der Kippschalter bei HAL den Sprechmodus
schalten, stattdessen `[hal].kipp_talk = true`. Launcher injiziert dann `KEY_F15`; HAL 3000 schaltet damit den Sprechmodus um
(Musik auf `duck_percent`, Mikrofon an; nochmal = zurück; nach `[hal].talk_timeout` s ohne Gespräch von selbst aus).
Test: `scripts/kittctl talk`. Ohne Sprechmodus ist der Mikrofonstream geschlossen (`AudioCapture.suspend()`),
sonst zwingt ein Bluetooth-Headset die Musik ins HFP-Profil (leise, mono). `[capture].avoid_bluetooth_mic` nimmt
ein USB-Mikrofon, wenn vorhanden. Diagnose: `scripts/hal_audio_check.sh`, A2DP-Sperre: `scripts/bt_a2dp_lock.sh`.

### Drehknöpfe
- Lautstärke (Knopf 1, KEY_VOLUMEUP/DOWN): `launcher/music_knob.py`, mpv-Socket oder ohne mpv der ganze Ausgang (wpctl).
  Druck auf den Knopf = Wechsel Musik <-> Stimme (Marc, 04.12.): `MusicKnob.toggle()` über `[music].toggle_keys` (Standard
  `KEY_MUTE`; bei KEY_MUTE hebt `_unmute` die Stummschaltung des Desktops gleich wieder auf) oder keymap-Aktion `knob_toggle`
  (BTN-Code, 274 vorbelegt, geraten; unbekannte Tasten des Geräts stehen einmal im Log "Musikknopf: Taste ... ohne Funktion").
  Im Stimmen-Modus schreibt `nudge_voice` `logs/voice_volume.txt` (`voice_step` 10, 0..`voice_max_percent` 200, von
  `piper_tts.voice_volume()` je Satz gelesen, auch von den Ansagen). `on_change` -> `Launcher._knob_changed`: Text nach
  `logs/knob_banner.txt` + Taste F18 (`dpad.inject_knob`, `launcher/knob_banner.py`), Engine und HAL zeigen ihn 2,5 s wie
  "AUTOPILOT AN" ("REGLER: STIMME 60 %", "MUSIK 70 %"); bei der Stimme 0,7 s nach dem letzten Raster eine Hörprobe
  (`_voice_sample`: Ansage-Gruppe `knob`, sonst `home`). `voice_timeout` > 0 = nach so vielen s ohne Drehen wieder Musik.
- LED-Helligkeit (Knopf 2, KEY_NEXTSONG/PREVIOUSSONG): `launcher/led_knob.py` -> `logs/led_brightness.txt` (Faktor 0..1.4,
  `[led_knob]` step/start/min/max); `wled.knob_factor()` (mtime-Cache) geht in `wled.dim()` ein (HTTP-Profile) und
  `LedStream` führt `bri` alle 0,5 s nach (`bri_prof` x min(1, dim x Faktor)). keymap `led_up`/`led_down`.
- Stimme: `launcher/volume_knob.py` (`[volume].enabled = false` am Cart; Stimme folgt der Musik über `voice_gain`): nimmt
  KEY_NEXTSONG/PREVIOUSSONG (`keys`), REL (`rel`) oder ABS-Achse `axis` -> `logs/voice_volume.txt`, von Piper je Satz gelesen. Grundlautstärke aller
  Sprecher im Verhältnis zur Musik: `[volume].voice_gain` 0.35 (`piper_tts.voice_gain()`, nach mtime gecacht; `voice_volume()` =
  Knopf x Gain, gilt für KITT, HAL, BIBO und die Ansagen in `kitt/announce.py` zusätzlich zu `announce.toml` `volume`).
  REL-Modus nimmt REL_MISC/DIAL/WHEEL/HWHEEL (`REL_CODES`), `RelDecoder` (auch für den Musikknopf): das PXN-CB1 schickt REL_MISC
  ~60/s mit der Knopfstellung, daher 1 s Anlauf, dann zählen nur Änderungen (Differenz 8 Bit, max. 3 Schritte); echte Dreher
  (nur Ereignisse beim Drehen) werden erkannt. Log "Stimme NN% -> voice_volume.txt"; Prüfung auf dem Pi:
  `scripts/voice_knob_check.py [faktor]` (Geräte, 10 s Ereignisse, Datei, Ansage).
- Musik: `launcher/music_knob.py`, KEY_VOLUMEUP/DOWN (immer), REL_MISC/DIAL/WHEEL (`[music].rel`) oder ABS-Achse
  (`[music].axis`) -> mpv-Socket `/tmp/mpv.sock` (`scripts/music.sh` startet mpv mit Socket); ohne mpv (Musik vom Handy)
  stattdessen der ganze Ausgang per `wpctl set-volume -l max_percent @DEFAULT_AUDIO_SINK@ N%+/-` (Stimme folgt mit,
  Stimmenknopf regelt relativ dazu), Log "Musikknopf: ...".
- Knöpfe als Tasten: melden die Dreher BTN-Codes, `config/keymap.toml` `action = "voice_up"/"voice_down"/"music_up"/
  "music_down"` (`Action.VOICE_UP` ..., `core.py` -> `vknob.nudge()`/`mknob.nudge()`).

### Launcher-Tasten (BTN-Codes von event7)

| Physische Taste | BTN-Code | Launcher-Aktion |
|---|---|---|
| Taste 1 (HANDLE) | BTN_MISC | home – Startbildschirm Space-Taxi |
| Taste 2 (CRUISE) | BTN_1 | viz_psychedelic – Navigationscomputer / Hyperraum |
| Taste 3 (FLASH) | BTN_2 | blackhole – Schwarzes Loch |
| Taste 4 (AUDIO) | BTN_3 | hal – HAL 3000 |
| Taste 5 (WIPERS) | BTN_4 | slots – Space-Slotmaschine |
| Taste 6 (MAP) | BTN_5 | campfire – Lagerfeuer |
| Taste 7 (LIGHT) | BTN_6 | error – Systemfehler |
| Taste 8 (E-TALK) | BTN_7 | gaming – Holo-Arcade (RetroPie) |
| Taste 9 | BTN_8 | quit – Beenden |
| Taste 10 | BTN_9 | kitt – Bordcomputer |

Nicht auf dem Board, über `scripts/kittctl <modus>`: droid (BIBO), news, viz_crt, viz_eye, planeten, menu, status.

## Hupe, Effekte und Vorführmodus (`launcher/sfx.py`, `scripts/sfx_build.py`, `launcher/core.py`)
Aktionen `horn`, `horn2` und `fx` (`config/keymap.toml`, Beispiele am Ende der Datei; Taste frei wählbar) spielen die Hupe, den
zweiten Ton bzw. einen zufälligen Effekt des aktuellen Themas aus `assets/sfx/<thema>_horn.wav` / `<thema>_horn2.wav` / `<thema>_fx1..3.wav` (synthetisch erzeugt von
`scripts/sfx_build.py`, 22 kHz mono; davor `assets/sfx/real/` aus `scripts/sfx_fetch.py`: echte Aufnahmen der Scratch-Soundbibliothek
(CC BY-SA 2.0, `SOUNDS` Name -> md5, URL `assets.scratch.mit.edu/internalapi/asset/<md5>.wav/get/`, Rohdateien `assets/sfx/raw/`,
Rezepte `recipes()`; beides gitignored, `update.sh` ruft es auf, `--rebuild` baut neu; fehlt eine Quelle, bleibt die synthetische
Datei); pw-play/aplay nicht-blockierend, `settings.toml` `[sfx] enabled/volume`) und blitzen die
LEDs (WLED-Profile `horn`/`fx`, PXN weiß; `led_back_at` setzt danach das Modusprofil zurück). Hupen-Schalter (fällt in die Mitte
zurück): Seite 1 `[buttons].horn_code` 269 (`dpad_remap.on_horn`, zurück = `HORN_OFF` tut nichts), Seite 2 `[buttons].horn2_code`
(`on_horn2` -> `HORN2` = `horn2`; Code aus dem Launcher-Log "Taste ohne Belegung"). Weitere Kippschalter: `keymap.toml` `code = N`,
je Stellung eine Aktion (`on = "down"` Standard, `on = "up"` beim Zurücklegen -> `EvdevInput.release_bindings`). Vorführmodus `[attract]`:
läuft standardmäßig NUR über den Autopilot-Schalter (`enabled = false`; `DPadRemap._initial_switches()` liest beim Start per
`active_keys()`, ob der Schalter schon AN steht, und meldet das). Mit `enabled = true` zusätzlich Leerlauf-Automatik:
nach `idle_minutes` 5 ohne Eingabe (Launcher-Actions und Board-Events via `DPadRemap.last_event`) wechselt `_attract_tick()`
alle `every_seconds` 180 zufällig durch `ATTRACT_BASE` (Tasten 2-7 im aktuellen Thema, nie dieselbe zweimal, mit Ansage);
jede Eingabe beendet ihn; nicht bei `boot`/`gaming`.
Autopilot-Schalter (echter Kippschalter, `[buttons].attract_code` 275, `dpad_remap.py`): Zustand 1/0 -> `on_attract`-Callback
(Queue `Action.ATTRACT_ON/OFF`, der Launcher liest das uinput-Gerät nicht) + Taste F16/F17 an den laufenden Modus. AN =
`attract_forced`: Vorführmodus sofort (erster Wechsel nach 2 s) und dauerhaft, Eingaben beenden ihn nicht; AUS = Vorführmodus
und Leerlauf-Automatik aus. Anzeige "AUTOPILOT AN/AUS" 2,5 s in der Bildmitte: Engine (`__main__.py`, alle Szenen; Splash
endet dabei nicht) und HAL (`kitt/hal/app.py`); `pygame.key.key_code("F16")`, da pygame keine Konstante hat.

## Startbildschirm (`visualizers/scenes/splash.py`, Modus `boot`)
`config/modes.toml` `[modes.boot]` startet `visualizers.engine splash` statt `launcher.boot_screen`: Titelbild
`assets/splash/scene.png` (3:2, `[scenes.splash] crop` beschneidet auf 16:9) bildfüllend, Sonne (`sun`) glüht mit dem Bass
und wirft drehende Strahlen (Energie), Beat = Zoom-Stoß, Höhen = Staub/Funken, Drop = Weißblitz. Knopf `button = [x, y, w, h]`
als Neonpille im Shader (glüht mit dem Bass, hüpft auf den Beat, Lauflicht am Rand), Text "READY TO LIFT OFF" als Overlay.
Bleibt stehen, bis die erste Taste kommt: jeder KEYDOWN (Knüppel, Startknopf, Kippschalter) postet `pygame.QUIT`, die Engine
endet, der Launcher startet Home; Board-Tasten wechseln über den Launcher direkt den Modus. `boot_seconds > 0` in
`settings.toml` bleibt der Schalter, ob der Startbildschirm überhaupt kommt. Test: `python -m visualizers.engine splash --test-signal`.

## Bildschirme von Black Ice ohne scipy (`visualizers/engine/blobs.py`)
Der Pi hat kein scipy. `blobs.erode/label/sizes/boxes/blur3` ersetzen `ndimage` (Zeilenläufe + Union-Find), genutzt von
`blackice._find_screens` und `timejump._windshield_mask`. Das Ergebnis der Bildschirm-Suche liegt als npz im Bild-Cache
(`images.derived`, `blackice.find_screens_cached`, `warm_cache.py` wärmt es mit).

## Moduswechsel und Startzeit (`visualizers/engine/images.py`, `launcher/process_manager.py`)
Jeder Modus ist ein eigener Prozess; die Zeit bis zum ersten Bild steht im Log `logs/viz_<szene>.log` als Zeile
"Start <szene>: Imports, Fenster, Controller, Shader, Bilder, Audio, erstes Bild". Bilder laden alle Szenen über
`images.load_rgba()` mit npy-Cache unter `.cache/img/` (Schlüssel Pfad+mtime+Größe; `scripts/warm_cache.py` wärmt ihn in
`update.sh` vor). Der Prozessmanager setzt `MESA_SHADER_CACHE_DIR=.cache/mesa`, damit V3D die Shader nur einmal compiliert.
Die Engine ruft `pygame.display.init()`/`font.init()` statt `pygame.init()` (kein SDL-Audio/Mixer). Launcher-Log: "Beende
Modus ... / Modus beendet" zeigt die Stoppzeit (`stop_timeout` in modes.toml).
Nahtloser Wechsel: `ProcessManager.start()` startet den neuen Modus, während der alte weiterläuft (`_old`, sein Bild bleibt
stehen; Log "... bleibt stehen bis zum ersten Bild"). Der neue bekommt das Schreibende einer Pipe als `KITT_READY_FD`
(`pass_fds`) und meldet nach dem ersten `flip()` über `launcher/ready.py` `signal_ready()` (Engine `__main__.py`,
`kitt/ui/persona.py`, `kitt/ui/app.py`); `pm.tick()` in der Hauptschleife beendet dann den Vorgänger (Log "Vorgänger X geht
(erstes Bild nach N s)"), spätestens nach `ready_timeout` 20 s (modes.toml, oben) oder wenn der neue vorher stirbt. Unter labwc
erscheint das neue Fenster erst mit seinem ersten Bild über dem alten, daher kein Schwarz dazwischen. `hold = false` je Modus
(`gaming`, `menu`) = wie früher erst beenden, dann starten; ein solcher Modus wird auch nie gehalten. Ein weiterer Wechsel
während des Ladens beendet den gehaltenen Vorgänger sofort, der ladende wird zum Vorgänger. Ohne `KITT_READY_FD`
(Start von Hand, Tests) ist `signal_ready()` wirkungslos. Test der Logik ohne Pi: Prozessmanager mit Platzhalter-Prozessen
(siehe Commit "Nahtloser Moduswechsel").
Startzeiten auswerten ohne Abtippen: `scripts/start_times.sh` sammelt je Szene die letzten "Start ..."-Zeilen mit Phasen, die
langsamsten Starts, die Wechselzeilen des Launchers, Zustand und Beschreibbarkeit von `.cache/mesa` (Shader) und `.cache/img`
(Bilder), Umgebung des laufenden Modus, Lesetempo des Datenträgers und die Python-Importzeit in `diag/start_times_<zeit>.txt`
und pusht sie nach `origin/diag` (`--no-push` = nur ausgeben).
Erster Start nach dem Boot langsam, danach schnell = kalter Seitencache der SD-Karte (Python-Pakete, Shader-Cache, npy-Bilder).
`scripts/warm_pagecache.sh` liest daher 8 s nach dem Sitzungsstart (aus `session_start.sh`, `ionice -c3 nice -n19`) `.venv/lib`,
`.cache/mesa`, `.cache/img`, Code, Klänge, Bilder und Stimmen einmal in den Speicher (Log `logs/warm_pagecache.log`,
`--status` zeigt mit vmtouch den Anteil im Speicher). Danach ist der erste Start jeder Szene so schnell wie der zweite.

## Lagerfeuer "Rast am Rand der Galaxis" (`visualizers/scenes/campfire.py`, Space-Taxi Taste 6)
Foto `assets/campfire/scene.png` (Glut OHNE Flammen; Bot-Bilder `assets/campfire/raw/`, Prompts `docs/campfire_plan.md`,
Schnitt `scripts/campfire_assets.sh`: plate, `cut 8 4 128 256 0 glow` für die vier Flammenbögen `flames_small|mid|big|blue.png`
(8x4 à 128x256, Schleife, Fußpunkt unten), `sparks.png` 8x2 à 128 (`cut ... 1 glow`), `items.png` 8x2 à 192 (`cut ... 1 fill`:
0 Scheit, 1 Ast, 2 Zapfen, 3 Kristall, 4-6 Marshmallow roh/golden/verkohlt, 7 Kessel, 8 Tasse, 9-11 Motte, 12/13 Alien Augen/Kopf,
14 Sternschnuppe, 15 Glut). Feuerstufe `level` 0..3 folgt der Energie mit `LEVEL_TAU` 4 s (`_flame_mix`: 0-1 kleine Flammen
klein und blass = Glut, 1-2 klein->mittel, 2-3 mittel->groß) -> `uFlame` (Bogen A, B, Mischung, Größe), `uFlameK` (Deckkraft,
Blauanteil, Bild A, Bild B), `uFrameMix`; Holz `throw()` (OBEN, von selbst `LOG_EVERY` 2-4 min): Flug `flights` -> `_land`:
`boost` (klingt über `BOOST_DECAY` 90 s ab) + Funken; Kristall (`CRYSTAL_EVERY` 2,5-3,5 min oder Drop bei Energie > 0.5) =
`blue_until` 30-60 s blaue Flammen. Funken `Spark` (bis `N_SPARKS` 24, `uSp0..23` = x, y, Zelle, Größe; `star` = am Ende
Sternfunke), UNTEN `poke()` Funkenwolke + `ember`, LINKS/RECHTS `gust()` Wind `uWind` (Böen von selbst `GUST_EVERY`), ENTER
`marshmallow()` (`uMallow`, Röstgrad aus Feuerstufe, `mallow_result`), Motten `uMoth0..2` (Anzahl mit den Höhen), Alien
`ALIEN_EVERY` 90-200 s, Taxi-Lichter `uTaxiT` alle `TAXI_EVERY`, Sternschnuppen `uShoot` alle `SHOOT_EVERY`, Himmel steigt
`uSkyRise` über `cycle_minutes`, SPACE/BACKSPACE `uZoom`. Leistung (Pi): `render_scale` 0.75, Funkenschleife nur im Hüllrechteck `uSpBox`, Hitzeflimmern/Polarlicht/Rauch/Dampf nur wo sie wirken. Shader: Feuerlicht `near`/`lightK` auf Steinen (Glut = dunkler als
das Foto), Hitzeflimmern, Rauch im Wind, Kesseldampf `uKettle`, Sterne funkeln mit Höhen, Polarlicht bewegt sich (Band über dem
Horizont, nur grüne Pixel `gm`: Foto verschoben abgetastet = wogende Vorhänge, `rays` ziehen durch, Tempo mit der Energie, Bass). Demo = 8x
schneller. Der Bogen bringt unten eigene Scheite mit (bei großem Feuer hell angestrahlt): im unteren Zellenteil bleibt nur, was
hell UND satt wie eine Flamme ist (`flameLike` aus `lumF`/`satF`), die Scheite kommen aus dem Foto; der Kessel liegt vor den Flammen (`kettleMask`: Ellipse `kettle_box` = Mitte x, y, Radius x, y,
plus Henkelbogen und Tülle). `KITT_CAMPFIRE_CAL=1` zeichnet Flammenzelle (rot), Kesselform (blau) sowie Planet und Ring (grün) zum Einmessen auf dem
Gerät. Saturnring dreht sich: `[scenes.campfire] planet = [x, y, r]`, `ring = [a, b, Neigung, innen/a, dx, dy]` -> `uPlanet`, `uRing`,
`uRingOff`; im Ring-Anulus (Ellipsenraum, hinten vom Planeten verdeckt, vorne davor) laufen Klumpen (Sinus-Harmonische in
Winkel und Radius, innen schneller als außen wie bei Kepler, außen ~1 Umdrehung in 4 min) und Glitzer (mit den Höhen) um;
`uRingT` läuft mit der Energie bis 1,5x schneller. `[scenes.campfire] fire = [x, y, Zellbreite]`, `kettle`, `kettle_box`, `taxi`, `horizon`, `alien`, `mallow`, `cycle_minutes`.
WLED `campfire`, `campfire_big` (Stufe > 2.4), `campfire_blue`, `campfire_log`. Test: `python -m visualizers.engine campfire
--test-signal --demo`.

## Taxistand (`visualizers/scenes/taxi.py`)
Zwei Elemente: links Missionslogo (`mission.png`) mit schwebenden Figuren (`sprites.png` 8x3 à 96 px,
`scripts/taxi_sprites.py`), rechts der Taxischein (Themenfarbe) mit dem Fahrerfoto des Themas als digitale Lizenz: Beat-Zoom (uBeatZoom),
Kreisel in den Augen (`eyes`, `eye_r` in themes.toml), Glitch, Hologramm. Bildsätze je Thema: `assets/taxi/<dir>/`.

## Themen (`launcher/theme.py`, `config/themes.toml`)
Sechs Themen: `spacetaxi` (default), `green`, `future`, `cyber`, `rainbow`, `xmas`; je `dir` unter assets/taxi/ (mission.png, sprites.png, driver.png),
`eyes`/`eye_r`, `missions`, `driver_title`, `color_a` = Farbe des Scheins. `theme.content()` liefert den Inhaltssatz
("space" = die Weltraum-Programme).

## Waldtresen (`visualizers/scenes/trip.py`, Thema green ersetzt Taste 2)
Themen können Modi ersetzen: `themes.toml` `modes = { viz_psychedelic = "trip" }`, Launcher tauscht in `switch()`.
Browse (Knüppel links/rechts, ENTER = essen) -> eat -> trip (Kippschalter = zurück; Knüppel = Spiegel/Tempo) -> comedown.
Wesen `config/trip.toml` (Zelle im Atlas 5x4), Bilder `assets/trip/` (bar, beings, symbols, tex_*, optional face).
Ereignisse `EVENTS` (alle 20-40 s; `EV_ROOTS` Wurzeln mit optional `assets/trip/roots.png`, `EV_GOD` Waldgott selten:
`GOD_MIN_GAP` 60 s und nur bei `energy > 0.45`, Chance `GOD_CHANCE_PER_S`; nur mit `assets/trip/gods.png` 3x2 à 512,
`GOD_NAMES`/`GOD_LINES`), Symbolsätze `SYMBOL_SETS` (Zellen im 8x5-Atlas). Ein Programm für alle Wesen: Profil (mirrors,
tempo, palette, twist, warp, symbols_key) wird in `_set_phase(PH_TRIP)` gewürfelt, trip.toml-Profile sind unbenutzt.
Kaleidoskop-Varianten `uVariant` (0 klassisch, 1 Tunnel, 2 Blüte, 3 Zellen; `_next_variant`, Überblendung `VARIANT_FADE` 8 s), Wanderung
alle 15-30 s, Beat = Drehstoß. Hintergrund ruhig: eigene Zeit `bg_t` -> `uBgT` (nur `tripImage`, `BG_SLOW` 0.45, kaum Energie-Schwankung),
Drehung `spin` 0.04 statt 0.1, Spiegel/Palette gleiten 5/8 s; Symbole und Ereignisse laufen weiter auf `uTripT`. LED-Board:
`led_state()` -> Programm `trip`. Test: `python -m visualizers.engine trip --demo`.

## Moorsee (`visualizers/scenes/pond.py`, Thema green ersetzt Taste 3)
`themes.toml` `modes = { blackhole = "pond" }`. Waldsee `assets/pond/lake.png` + Seegrund `bottom.png` + Kreaturen-Atlas
`creatures.png` (6x4 à 160, `scripts/trip_assets.py atlas`), Wesen aus `assets/trip/beings.png`/`config/trip.toml`.
`[scenes.pond] vortex = [x, y]`, `water = [y0, y1, x0, x1]` (Wassermaske). Uferleben: `assets/pond/shore.png` (4x6 à 192,
`trip_assets.py slice ... 4 6 192`; Spalte = Stufe, Reihe = Art), Plätze `SHORE` (x, Fußlinie, Größe, Seite, im Wasser),
`plant_stage` 0..3 fließend (`_plants_tick`: Wachstum mit Energie, voll hält, welkt; Stille welkt alles; Drop = alles blüht),
Shader `uPlantN`/`uPlantSN` = (Stufe, Seite ±1/±2 im Wasser, Seed, Alter; Alter < 3 s = Sprießfunken), Sporen `uSporeT`.
LINKS/RECHTS = `sprout(side)`: sofort eine neue Pflanze auf der Seite (leerer Platz, sonst die älteste ersetzt), wächst mit
`SPROUT_RATE` in ~3 s unabhängig von der Musik, Nachbarn bekommen einen Schub. Von selbst nur `AUTO_PER_SIDE` 2 je Ufer alle
`AUTO_PLANT` 8-20 s. Beat im Wasser leise: Ring schwach, Druckwelle/Beben (`uQuakeT`) nur jeder 4. oder kräftige Beat. Wesen fallen nur noch von selbst (`AUTO_THROW`,
nur bei Energie > 0.3; Band im Strudel ~40-60 s), OBEN = Blätterregen, UNTEN = Umkehrung (Fontäne, Seegrund), ENTER = Stein hüpft, SPACE/BACKSPACE =
Zoom. Beat = Ring, Drop = `uFlash`. Wasserebene perspektivisch: Shader-Konstante `FLAT` (y gestaucht).
Test: `python -m visualizers.engine pond --test-signal --demo`.

## Auge des Waldes (`visualizers/scenes/woodeye.py`, Thema green ersetzt Taste 4 / HAL)
`themes.toml` `modes = { hal = "woodeye" }`. Szene `assets/woodeye/scene.png`, Augen `eyes.png` (8x3 à 224: Reihe 0 Öffnen
0..7, Reihe 1 Irisfarben 8..15, Reihe 2: 16 links, 17 Mitte, 18 rechts, 19 oben, 20 unten, 21 halb, 22 Feuer, 23 Spirale),
Figuren `figures.png` (8x4 à 192: Eule 28-31; Reihen 0-2 und Fuchs unbenutzt), Frösche `frogs.png` (8x4 à 160: Reihe = Art,
Spalte = Sprungbild 0 sitzt .. 7 Kehlsack), Tauchen `dive.png` (8x2 à 192: Reihe 0 springt ins Wasser, 1 taucht auf, grün,
im Shader je Art umgefärbt `speciesHue`), Zwerge `gnomes.png` (8x3 à 160: Reihe 0 gucken, 1 ducken, 2 winken); Bögen mit
`scripts/trip_assets.py slice AUS.png BOGEN.png SPALTEN REIHEN ZELLE` (gleich große Zellen, Fußpunkt unten). Blatt i =
Spektrumband i (`FROGS` Position/Größe, `uBands0/1`). Besetzung folgt der Musik (`_frogs_tick`: Ziel 0 bei Stille bis `MAX_FROGS` 4 bei
hoher Energie, Wechsel nur auf Beats; kommen per `PH_EMERGE` von unten aus dem Wasser, gehen per `PH_DIVE` im Bogen hinein, beides
mit den eigenen Sprungbildern, unter Wasser nur Blasen), Hüpfen `PH_HOP` nur auf den Beat (`hop_wish` aus Bandspitzen, max. 2 je Beat),
Tauchspiel selten (`returning`, `under_beats`). Frösche sitzen mit `FROG_DY` auf den Blättern. Shader `uFrogN` = (x, y, Größe, Art), `uFrogPhN` = (Phase 0 leer 1 auftauchen 2 sitzt 3 hüpft
4 springt 5 unten, Fortschritt, rechts = spiegeln). Zwerge `GNOMES` (x, Fußlinie, Größe, Zelle), `uGnomeN`/`uGnomeSN` (Pose
A, B, Mischung, aufgetaucht), unterhalb der Fußlinie abgeschnitten (`gnome()`), `_gnomes_tick` (nur `GNOMES_VISIBLE` 5 zufällige
Zwerge oben, `_gnome_pick`/`gnome_on`, Besetzung wechselt langsam; Beat = selten ducken, alle 5-10 s winkt einer). Beat -> `uStep`/`uPattern` Lauflicht auf den türkisen Stellen des Fotos, Drop -> `uFlash`, `uSporeT`, Auge
Feuer + neue Irisfarbe. Auge über `uBlink` (Öffnung, Reihe 0) und `uEyeA/uEyeB/uEyeMix` (Blickzelle). Knüppel LINKS Eule /
RECHTS Zwerge / OBEN beide (`uFig`, `uOwl`), UNTEN Kaleidoskop, ENTER Froschchor (`uChorusT`), SPACE/BACKSPACE Zoom.
LED-Board: `led_state()` -> Programm `forest` (siehe LED-Buttonboard).
`[scenes.woodeye] eye = [x, y, Breite]`.
Test: `python -m visualizers.engine woodeye --test-signal --demo`.

## Slotmaschinen (`visualizers/scenes/slots.py`, Shader `visualizers/shaders/slots/frag.glsl`, `docs/slots_plan.md`)
Eine Basis für alle vier Themen: Walzen füllen das Bild (`uArea` = `[scenes.<modus>] area`, sonst Standard), 3-5 Walzen je
Automat (`"reels"` im Theme-Dict, `MAX_REELS` 5, `uReel0..4` = Position/Drehzahl/Unschärfe/Stoppalter, `uNReels`), Gewinne
`_evaluate()`: 3 Walzen wie bisher (Paar klein, Drilling groß, Jackpot-Symbol = Jackpot, alle 9 = Mega, Diagonalen); 4 Walzen:
3 nebeneinander = groß, 3 mit Lücke = klein; 5 Walzen: 3 nebeneinander klein, 4 groß, alle = Jackpot, Jackpot-Symbol überall
= Mega (`uWinMask` je Walze, `uWinLine`). Tasten: ENTER/SPACE drehen, LINKS/RECHTS Automat (`ST_THEME`), OBEN/UNTEN Einsatz
(`STAKES`). Themenrahmen `assets/slots/<FRAME>` (1920x1080, Mitte reines Schwarz, `load_frame` Luma-Key mit weichem Rand,
`uFrameTex/uFrameOK`, `KITT_SLOTS_FRAME=<pfad>` zum Testen), Rahmenlichter pulsen zum Bass, Lauflicht `uStep/uStepPhase/
uPattern`, Höhen funkeln, Drop `uFlash` + `drop_boost`, Stille dimmt. Stil `uStyle` 0 Space / 1 Natur / 2 Cyber / 3 Zukunft / 4 Bonbon
(Gewinn-Effekte: Goldregen; Glühwürmchen/Fuchs/Lichthirsch; Chips/Samurai/Neon-Explosion; Dollar/Feuerspuren/Professor/
Zeitmaschine/Sepia), Figuren `uFigTex`/`uFig`. Themen-Controller sind Klassenattribute (`THEMES, LED, STAKES, CURRENCY,
FRAME, FIGURES, FIG_CELLS, STYLE, COUNTER, SEED_BASE`). Bögen 768x510 (3x3 à 256x170) unter `assets/slots/`, neue Bögen und
Rahmen vom Bot nach `assets/slots/raw/` und `scripts/slots_assets.sh` (ruft `scripts/frame_clean.py`: nimmt das Hoverboard aus
dem Walzenfeld von `future_frame.png`, Regeln `CLEAN`). Rahmen (Luma-Key) und Symbolbögen (Kachelzeilen) liegen als npz im
Bild-Cache (`images.derived`, `load_frame`/`_sheet_tiles`, `warm_cache.py` wärmt sie). Automatenzähler `logs/<modus>_theme.txt`.

| Modus | Thema | Walzen | Rahmen | Automaten (`slots_themes.py`) |
|---|---|---|---|---|
| `slots` | Space | 3 | `space_frame.png` | `THEMES`: ORBIT `real.png`, COMIC `cartoon.png`, WAHNSINN `crazy.png` |
| `forestslots` | green | 4 | `forest_frame.png` | `FOREST`: PILZAUTOMAT `forest.png`, TIERE DES WALDES `forest_animals.png`, WALDGEISTER `forest_magic.png` |
| `cyberslots` | cyber | 5 | `cyber_frame.png` | `CYBER`: PACHINKO `cyberslots_symbols.png`, KONZERN `cyber_konzern.png`, NETZGEISTER `cyber_netzgeister.png` |
| `almanacslots` | future | 3 | `future_frame.png` | `FUTURE`: ALMANACH `almanac_symbols.png`, WILDER WESTEN `future_1885.png`, ZUKUNFT 2015 `future_2015.png` |
| `candyslots` | rainbow | 3 | `candy_frame.png` | `CANDY`: SÜSSWARENLAND `candy_sweets.png`, EINHORNSTALL `candy_stable.png`, WOLKENBÄCKEREI `candy_bakery.png` |

Test: `python -m visualizers.engine <slots|forestslots|cyberslots|almanacslots> --test-signal`.

## Herzbaum (`visualizers/scenes/hearttree.py`, Thema green ersetzt Taste 6 / Lagerfeuer)
`themes.toml` `modes = { campfire = "hearttree" }`. Szene `assets/hearttree/scene.png` (Shader erkennt Adern: Bernstein/Türkis),
Jahreszeiten-Bogen `seasons.png` (8x3 à 192: Reihe 0 Frühling, 1 Herbst, 2 Winter; `trip_assets.py grid ... 8 3 192`).
`uSeason` 0..4 fließend (0 Frühling, 1 Sommer, 2 Herbst, 3 Winter), Gewichte `seasonW()`; Knüppel links/rechts = Ziel,
sonst `cycle_minutes` je Jahreszeit. Herzschläge `uPulseA/B` (Alter der letzten 6 Impulse, Bass-Anstieg oder Beat),
Flackerwelle `uWaveT` (Richtung wechselt beim Drop), Drop `uFlash` + `uHue` + Sturm, OBEN `uStormT`/`uStormSeed`,
UNTEN `uRootsT`, ENTER `uBigBeat`, SPACE/BACKSPACE `uZoom` auf `[scenes.hearttree] trunk`. WLED je Jahreszeit
`hearttree_spring|summer|autumn|winter`, Ereignisse `hearttree_roots`, `hearttree_beat`.
Test: `python -m visualizers.engine hearttree --test-signal --demo`.

## Überdosis (`visualizers/scenes/overdose.py`, Thema green ersetzt Taste 7 / Systemfehler)
`themes.toml` `modes = { error = "overdose" }`. Szene `assets/overdose/scene.png`, Wesen `creatures.png` (4x3 à 256,
`trip_assets.py grid ... 4 3 256 1`), dazu `assets/trip/gods.png` (Horror-Gott), `assets/trip/face.png`, Eule aus
`assets/woodeye/figures.png`. Phasen `PH_WARN/POISON/HORROR/BLACKOUT` in Wellen (`PHASE_LEN`), `uPoison` 0..1 steuert
Doppelbild/Giftfarbe/Tunnel/Ranken (prozedural). Wesen `uCreN` (x, y, Größe, Zelle) / `uCrePN` (Alter, Sprung, Hue, Spiegel),
zucken selten auf Beats (`lunge_t0`; höchstens `MAX_CRE` 2 kleine Wesen am Rand, nicht überlagernd). Phasenlängen je Welle
zufällig (`PHASE_JITTER`), Ereignisse kommen von selbst (`AUTO_EVENT` 18-40 s: Erbrechen, Augen zu, Hilfe, Schock, Gegengift,
nur wenn 12 s keine Taste). Verschwimmen: kreisende Schmierunschärfe + drei Geisterbilder + Schmelzen (Shader).
Beat = `uCut` Bildsprung + Negativ, Drop = `uFlash` + alle Wesen. Knüppel L/R Gegengift
(`uRelief`, Rückfall nach 4 s), OBEN `uVomitT`, UNTEN `uEyes`, ENTER `uHelpT` (Eule), SPACE/BACKSPACE `uShock`.
WLED `overdose`, `overdose_horror`, `overdose_drop`, `overdose_blackout`, `overdose_help`. `WHISPERS`, `ANTIDOTES`.
Test: `python -m visualizers.engine overdose --test-signal --demo`.

## Thema CYBERPUNK (`cyber`, ersetzt Tasten 2-7)
`themes.toml` `modes = { viz_psychedelic = "neonrace", blackhole = "core", hal = "oracle", slots = "cyberslots",
campfire = "rooftop", error = "blackice" }`, Stimme `de_DE-kerstin-low` (`announce.toml` `[themes.cyber]`, robot + echo).
Bilder vom Bot nach `assets/cyber/raw/` (Prompts/Dateinamen `docs/cyber_plan.md`), `scripts/cyber_assets.sh` baut daraus
alle Atlanten unter `assets/cyber/` (plate/slice aus `trip_assets.py`). Alle sechs Modi: `[scenes.<modus>]` in
`visualizer.toml`, WLED-Profile `<modus>` + Ereignisse in `wled.toml`, Labels in `modes.toml`, Aktionen in `launcher/actions.py`.

### Neonfahrt (`visualizers/scenes/neonrace.py`, Taste 2)
Autopilot: nach `AUTO_START` 5 s fährt der Wagen von selbst (ENTER sofort, SPACE/BACKSPACE = anhalten, Wiederanfahrt nach
Pause). Tempo `uSpeed` = Energie + Beat-Schub `uBoost` + Nitro. Spur `uLane` fließend -1..1, `_best_lane()` weicht Verkehr und
Hindernissen aus (`_arm_reaction`: bei hohem Tempo gelegentlich zu spät = BEINAHE), Knüppel LINKS/RECHTS überstimmt 4 s
(MANUELL), OBEN Hupe `uHonkT`, UNTEN Rückspiegel `uMirror`. `Mover` kinds 0 Holo / 1 Auto / 2 Flieger / 3 Hindernis / 4 Querung
-> `uHolo0..9`, `uCar0..5`, `uFly0..5`, `uObs0..5` (+ `uObsTex` `neonrace_obstacles.png` 8x2 à 192: Reihe 0 steht auf der
Straße, Reihe 1 quert; `OBS_NAMES`). Schilder: je Hologramm eigener Hue-Versatz, springt je Beat (`uBeatStep`), Drop alle;
Lauflicht `uStep/uStepPhase/uPattern` durch die Fassaden. `EVENTS` alle 30-60 s. Stadtteile `DISTRICTS` (0 = `neonrace_scene.png`,
1-6 = `neonrace_district_N.png`, Prompts `docs/cyber_plan.md` Runde 4, fehlende werden übersprungen): alle `district_every`
70-120 s Fahrt `change_district()` -> Lichttor `uDistT` (3,2 s: Lichtstreifen aus dem Fluchtpunkt, Ränder dunkel, Blitz),
Überblendung `uDistMix` von innen nach außen zwischen `uSceneTex` (A) und `uSceneBTex` (B), in der Tormitte wird A das neue
Bild (`_district_tick`, Texturversionen `scene_ver`/`scene_b_ver`); Name/Zeile als Overlay. `[scenes.neonrace] vanish`,
`auto_start`, `district_every`. LED-Board: Programm `drive` (Straße, siehe LED-Buttonboard).
Test: `python -m visualizers.engine neonrace --test-signal --demo`.

### Der Kern (`visualizers/scenes/core.py`, Taste 3)
Wie Schwarzes Loch: `Throw` (cell 0-23 aus `core_objects.png` 6x4 à 192), `SLOTS` 3, `THROW_SECONDS` 40-60 -> `uThrow0..2` /
`uThrowPar0..2`. Automatik: `AUTO_THROW` 8-20 s (Energie > 0.3), `AUTO_SWARM` 60-120 s (Energie > 0.5), `AUTO_EJECT` 120-240 s,
EMP bei jedem Drop (Config `auto_throw`, `auto_swarm`, `auto_eject`). Beat = Ring `uRing0..5` durch die ganze Halle
(Schränke leuchten, Boden unter `FLOOR_Y` hebt sich), Bass-Schlag > `SHOCK_BASS` = Druckwelle `uShock0..2`, Lauflicht
`uStep/uStepPhase/uPattern` (Zonen links/rechts/oben/unten). Farbe `uHue` + `HUE_STEP` alle 8 Beats, Drop = Sprung + `uHallT`
(Halle komplementär), `uHue2` Datenströme. `uVariant` = (Variante, vorige, Mix): 0 Plasma, 1 Datenwürfel, 2 Blitzkugel,
Wechsel alle 30-60 s. OBEN `uSwarmT`, UNTEN `uEjectT`, ENTER `uEmpT`, SPACE/BACKSPACE Zoom. `[scenes.core] center`, `radius`.
Test: `python -m visualizers.engine core --test-signal --demo`.

### Das Orakel (`visualizers/scenes/oracle.py`, Taste 4 / HAL)
EIN Kopf mit 32 Gesten `oracle_main.png` 8x4 à 256x288 (`scripts/trip_assets.py cut ... 8 4 256 288 0 fill`: ganzer
Zellenausschnitt, gefüllte Silhouette, gleiche Lage in jeder Zelle; `GESTURE_NAMES`) im Rahmen `frame` über
`uHeadA/uHeadB/uHeadMix/uHeadGlitch` (Geste A -> B, kurze Überblendung `set_pose`), `uHue`, `uAwake` (Stille = Geste SCHLAF +
Drahtgitter), Schultern lösen sich im Shader unten auf. Gestensätze: `G_LEFT/G_RIGHT/G_UP/G_DOWN` (Knüppel, `gesture_dir`,
hält `MANUAL_HOLD` 2,2 s, nochmal = nächste), `IDLE_CALM/MID/WILD` nach Energie (Wechsel `_beat`: ruhig jeder 4., mittel
jeder 2., wild jeder Beat), `SPEAK_CYCLE` (ENTER, 7 Hz), Blinzeln `next_blink` 3-6 s (SCHLAF/ZWINKERN 0,14 s). Beat-Nicken
`uWobble.y`. Maske: `mask_on` beim Drop, im eigenen Takt `MASK_EVERY` 45-90 s bei Musik (`mask_next`, Energie > 0.2) und über
`_auto_event` "mask" nach `MASK_AUTO_AFTER` 120 s ohne Drop; `oracle_masks.png`
8x2 à 256 (`grid ... 8 2 256 12`, `MASK_NAMES`), `uMaskP` = (Index, Einblendung `mask_k`, Alter), Lage `[scenes.oracle]
mask_fit` = (dx, dy, Größe in Kopf-Einheiten), Wackeln `uWobble.x` (jeder Beat neu), Gesten `MASK_GESTURES`, ab nach
`MASK_BEATS` 8-16 Beats (`mask_off_beat`). Übergeben `vomit()` (SPACE / Kippschalter AN, `_auto_event` "vomit" bei Energie >
0.3 alle `AUTO_VOMIT_GAP` 90 s): `VOMIT_SEQ` Würgen 0,7 s -> Mund auf 0,5 -> Schwall 2,6 -> Wischen 1,3; Schwall `uVomitT`
ab `uMouth` (`[scenes.oracle] mouth`, Kopf-Einheiten) als Bogen im Shader, Teilchen `Garbage` (bis `N_GARB` 16, Schwerkraft
`GARB_GRAVITY`, weg unter `GARB_FLOOR`) -> `uGarb0..15` = (x, y, Zelle, Drehung) aus `oracle_garbage.png` 8x2 à 128 (`cut
... 128 128 1 glow`). BACKSPACE = Zoom zurück (Maske zoomt leicht). Tafeln `panels`: `_pattern_mask()` mit 8 Mustern
(`PATTERN_NAMES`), hart an/aus je Beat -> `uPanelOn0/1` (Nachglühen `AFTERGLOW`), Füllhöhe aus `uBands0/1`, Schrankzonen
`uZoneOn`. Automatik alle `auto_event` 20-40 s: `burst()` (`uBurstT`), Gesten-Salve (`salvo()`), Scanner `uScanT`, Glitch
4 s (`G`-Taste schaltet den Glitch-Modus), Spruch, Übergeben, Maske. WLED `oracle_mask`, `oracle_vomit`. LED-Board: Programm
`panels` (die acht Tafelfarben je ein Ansteuerpunkt im Wechsel, schalten mit den Tafeln, siehe LED-Buttonboard). `oracle_heads.png`
(alte 24 Köpfe) und `oracle_mask.png` unbenutzt, `oracle_figures.png` nur Reihe 2 (Glyphen).
Test: `python -m visualizers.engine oracle --test-signal --demo`.

### Pachinko (`visualizers/scenes/cyberslots.py`, Taste 5 / Slots)
Dünne Unterklasse der Slotmaschine (siehe "Slotmaschinen"): fünf Walzen, Rahmen `cyber_frame.png`, Automaten `CYBER`.
Test: `python -m visualizers.engine cyberslots --test-signal`.

### Dachterrasse (`visualizers/scenes/rooftop.py`, Taste 6 / Lagerfeuer)
Lichtzustände `LIGHT_NAMES`: 0 Grundbild `uSceneTex` (per `uBaseFit`/`BASE_FIT` auf die Lichtbilder gelegt), 1-6
`rooftop_light_1..6.png` als `uLight0..5Tex` (BLACKOUT, ROTER ALARM, SÄURE, ÜBERLAST, NUR WERBUNG, BLITZSCHLAG). Shader liest
je Pixel höchstens drei Bilder (`state(idx, uv)`). `WEATHER` REGEN/NEBEL/SÄUREREGEN/ASCHE (`uWeather`, LINKS/RECHTS,
`cycle_minutes`) mit Heimzuständen `WEATHER_HOME = [5, 1, 3, 2]` / `WEATHER_HOME_MIX` (`uLightA`, `uGroundMix`). Lichtwechsel:
`uLightB`, `uLightMix` (weich `SOFT_FADE` 0.9 s), `uCutT`; ein Zustand bleibt `_hold_beats` stehen (wild 6-10 Beats, mittel 6-12,
ruhig 8-16, dazwischen Grundbild 2-16 Beats), harte Schnitte (`CUT_FADE` 60 ms) auf jedem Beat nur `DROP_BURST_BEATS` 6 nach
dem Drop. ÜBERLAST im Shader auf 0.72 gedämpft, Lichter werden weich begrenzt (kein Ausbrennen). UNTEN Stromausfall `uBlackT`/`uBlackBeats` (Basis 1, Blöcke 9x5 aus Zuständen 2-6, Knall = 4), ENTER EMP
`uEmpT/uEmpBeats/uEmpSeed` (Ring, Basis 1, Blöcke 12x7, auch von selbst `emp_auto` 90-180 s bei `emp_min_energy`), Drop = Blitz
`uLightT/uLightX` + Feuerwerk `uFireT` + 2 Beats Zustand 6, OBEN Feuerwerk, SPACE/BACKSPACE `uLook`. Partikel
`rooftop_particles.png` 8x3 à 160. WLED `rooftop`, je Wetter `rooftop_rain|fog|acid|ash`, `rooftop_fireworks|blackout|lightning`.
LED-Board: Programm `city` (Fensterfront, spiegelt die Lichtzustände, siehe LED-Buttonboard).
`[scenes.rooftop] skyline`, `cycle_minutes`, `base_fit`, `home_mix`, `emp_auto`, `emp_min_energy`.
Test: `python -m visualizers.engine rooftop --test-signal --demo`.

### Black Ice (`visualizers/scenes/blackice.py`, Taste 7 / Systemfehler)
Phasen EINBRUCH/TRACE/BLACK ICE/FLATLINE (`PHASE_LEN` x `PHASE_STRETCH` 0.7-1.5). Bildschirme: `_find_screens()` erkennt beim
Start die schwarzen Monitore in `blackice_scene.png` (luma < `screen_black`, Erosion, Komponenten >= `screen_min_area`,
Rechteckfüllung >= 80 %) -> `uScr0..11` (x0, y0, x1, y1), `uNScr`, Maske als Alpha im Szenenbild. Inhalte `uScrC0..11` = (Typ,
Variante, Startzeit, Seed): 0 Atlaskachel `blackice_screens.png` 8x4 à 384x216 (`uScreenTex`, Zelle = Spalte + 8*Reihe, je Kachel
eigene Animation), 1 Auge prozedural (`uEyeLook`, `uEyeBlink`), 2 Countdown, 3 Warnung, 4 Rauschen/Testbild, 5 Fadenkreuz,
6 Barcode, 7 Fahndungsfoto (`uFaceTex`), 8 EKG, 9 aus, 10 Daemon (`blackice_daemons.png`), 11 Glitch-Maske (`uGodTex`), 12
Fixer-Katze (`uFigTex`/`uOwl`), 13 Bootzeilen, 14 Standby, 15 Atlas-Auge (Reihe 0, blinzelt 0->3->4->3->0, Blick 1/2, Horror
5/6/7). Je Beat wechseln 1-3 Schirme (Drop alle, 80 ms Schwarz), Gewichte je Phase, Stille = Standby. `EVENTS` alle 15-30 s
(`uEvent`: Augen-Salve, Countdown überall, Rauschsturm, Reboot). LINKS/RECHTS `ANTIDOTES` (`uRelief`/`uReliefT`), OBEN Reboot
`uVomitT`, UNTEN Stecker ziehen `uEyes`/`uEyesT`, ENTER `uHelpT`, SPACE/BACKSPACE `uShock`. Keine Wesen im Raum mehr.
`KITT_BLACKICE_PHASE=0..3` = Startphase. Test: `python -m visualizers.engine blackice --test-signal --demo`.

## Thema ZURÜCK IN DIE ZUKUNFT (`future`, ersetzt Tasten 2-7)
`themes.toml` `modes = { viz_psychedelic = "timejump", blackhole = "flux", hal = "clocktower", slots = "almanacslots",
campfire = "square", error = "paradox" }`, Stimme `de_DE-karlsson-low` (`announce.toml` `[themes.future]`, schnell, kurzer Hall).
Bilder vom Bot nach `assets/future/raw/` (Prompts/Dateinamen `docs/future_plan.md`), `scripts/future_assets.sh` baut daraus
Szenen und Atlanten unter `assets/future/`. Fahrerfoto `assets/taxi/future/driver.png` = das verblassende Foto (flux, paradox).
Alle sechs Modi: `[scenes.<modus>]` in `visualizer.toml`, WLED `<modus>` + Ereignisse in `wled.toml`, Labels `modes.toml`,
Aktionen `launcher/actions.py`. Shader-Hinweis (llvmpipe): `pow(x, 2.0)` mit negativem x und `exp()` mit sehr großem
negativem Argument liefern NaN/weiße Blöcke, daher `sq()` statt pow und `exp(max(x, -60))`.

### Zeitsprung (`visualizers/scenes/timejump.py`, Taste 2)
Wie Neonfahrt: Autopilot fährt nach `AUTO_START` 4 s von selbst (ENTER sofort, SPACE/BACKSPACE = anhalten, nach `AUTO_RESTART`
25 s wieder los). `mph` folgt der Energie (30 + 70·Energie + Schub bis 40, gedeckelt auf 82), erst nach `JUMP_DUE` 100-160 s Fahrt
laden die Zeitkreise und das Tempo geht auf `MPH_JUMP` 88 -> `jump()` (`uJumpT` 0..3 s, Weißblitz bei 1,5 s, `_swap_era()`), Drop =
sofort, aber nur wenn der letzte Sprung `DROP_JUMP_GAP` 75 s her ist (sonst Schub); LED `led_state()` -> Programm `timejump`, LINKS/RECHTS `uLane`, OBEN `uHonkT`, UNTEN `toggle_circuits` (`uCircuitT`). Cockpit
`timejump_cockpit.png` (Alpha aus der schwarzen Scheibe, `_windshield_mask`, `SHIELD_Y0` 0.45; `cockpit_drop` schiebt das Bild
nach unten, Shader bekommt `uShield` = Scheibenkante auf dem Schirm + Drop in .w), Epochen `uEra0..3Tex` (`uEraA/uEraB/uEraMix`),
Verkehr `timejump_traffic.png` 8x4 à 192 (Reihe = Epoche) als `uMov0..9`/`uMovP0..9`. `EVENTS` je Epoche + Gewitter (`uEvent/
uEventT/uEventLen`). Overlay Zeitkreise: je Zeile fünf Felder MONTH/DAY/YEAR/HOUR/MIN einzeln in ihren Fenstern (`CIRCUIT_X[row][k]`,
`CIRCUIT_Y` Fenstermitte minus Drop, Text mit Unterkante gesetzt, `CIRCUIT_FONT`), beim Sprung und Knüppel unten laufen sie als
Zählwerk durch (`_date_fields(era, spin, t, row)`, rasten von links nach rechts ein), und "NN MPH" (`MPH_X/MPH_Y`). `KITT_TIMEJUMP_ERA` = Startepoche.
Test: `python -m visualizers.engine timejump --test-signal --demo`.

### Fluxkompensator (`visualizers/scenes/flux.py`, Taste 3)
Wie Der Kern: `Throw` (3 Slots, 40-60 s, `uThrow0..2`/`uThrowPar0..2`, Feuerspuren, Zeitschleife, Blitze), Objekte
`flux_objects.png` 6x4 à 192 (`OBJECT_NAMES`). Y-Erkennung beim Start (weißblaue Röhren um `center`/`radius`, PCA je Arm ->
`uCenter`, `uArm0..2`). Grundnähe `[scenes.flux] base_zoom` 0.5 (das Y füllt das Bild), SPACE = ganz nah, BACKSPACE zurück.
Ladung `uCharge` 0..1 (`charge`: steigt mit Energie/Bass/Beats, voll = `discharge()`: `uDischargeT` Weißstoß nach innen,
Funken aus allen Röhren, Lauflicht `uFlow` = (Richtung, Tempo) kehrt um; Stille entlädt langsam; Drop bei Ladung > 0.4 =
Entladung): im Shader ist der Röhrenteil bis `uCharge` hell (`nearFilled`), der Rest glimmt, Kopf `headGlow`, Streifen
`flowGlow`. Funken `uSpray` = (Alter, Arm 0-2 oder 3 = alle, Seed, Stärke) aus einem Röhrenende, von selbst alle 6-14 s bei
Energie > 0.2. OBEN Gewitter `uStormT` (20 s, `uBolt0..2`), UNTEN Paradoxon `uEjectT` (8 s, Polaroid `uPolaroid`,
`uFade`), ENTER `uOverT` 1,21 GW (2,5 s). Beat-Ringe `uRing0..5`, Drop `uFlash`/`uHue`, Oszilloskope aus `uAudioTex`. Test: `python -m visualizers.engine flux --test-signal --demo`.

### Uhrturm (`visualizers/scenes/clocktower.py`, Taste 4 / HAL)
Neu gebaut (Runde 3, `docs/future_plan.md`): nah am Turm, `clocktower_tower.png` (oben das leere Zifferblatt, darunter eine
verwinkelte Fassade mit 13 schiefen Fenstern, unten Straße). `scripts/clocktower_assets.py` (scipy, nur zum Erzeugen; aus
`future_assets.sh`) schneidet aus `raw/clocktower_tower|silhouettes|climber|hands|clockwork|car.png`: Fensterkarte
`clocktower_winmask.png` (Fenster = reinschwarze Scheiben; R = Nr. x 16, G = Scheibe weich, B = nächstes Fenster, A = Lichtschein),
`clocktower_layout.json` (Fensterrechtecke, Zifferblatt x, y, Radius), Silhouetten `clocktower_sil.png` 8x3 à 128x192 (Alpha =
Schatten), Professor `clocktower_climber.png` 8x2 à 160x360 (Reihe 0 Kletterzyklus vor Stein, nur Mantel/Haar/Hände freigestellt,
Saum läuft aus; Reihe 1 Posen `POSE_HANG2..POSE_CROUCH` = Zellen 8-15), Zeiger `clocktower_hands.png` 3x1 à 128x512 (Drehpunkt
in der Zellmitte), Uhrwerk `clocktower_clockwork.png`, Zeitmaschine `clocktower_car.png` 3x1 à 512x200 (vormultipliziert:
`col * (1 - a) + rgb`). Shader: Fenster-Nr. per `texelFetch` aus `uWinTex`, je Fenster `uWinA[i]` (Rechteck), `uWinB[i]` (Farbton,
Sättigung, Stufe, gespiegelt + Wippen), `uWinC[i]` (Silhouette A, B, Überblendung, Versatz); `Window` im Controller: Farbe
wechselt auf Beats (1-2 Fenster, alle 8 Beats Farbwelle von links), Stufe = Spektrumband, Silhouette alle 6-14 s (`SIL_EMPTY`
leer), manche laufen durchs Zimmer, Paare wippen. Zeiger `uHands`, Sekunde tickt je Beat. Ablauf `act` (~3 min): 0 ruhige Nacht,
der Professor klettert bei `CLIMB_START` los (`CLIMB_SECONDS` 28 s auf `CLIMB_PATH`), 1 Gewitter ab `ACT_STORM` 21:50
(`uStorm`, ferne Blitze `uFarBolt`, `STORM_ZOOM`, Professor hängt unter dem Zifferblatt), 2 Countdown ab `ACT_FINAL` 22:02
(`FINAL_SECONDS` 20 s, Fenster pulsen, Silhouetten `SIL_LOOK`, Kabel knistert, Zeitmaschine wartet mit Blitzbögen, Overlay
"22:04 IN 0:NN"), 3 Uhr spielt verrückt (`CRAZY_SECONDS` 5,5 s: Zeiger rasen per `crazy_vel`, Zifferblatt durchsichtig mit
Uhrwerk `uCrazy`/`uGearRot`, Funken, Beben, Fenster flackern wild), 4 Blitz `uBoltT` (Einschlag, Sprünge im Glas, alle Fenster
gleißen und gehen aus, kommen einzeln zurück, Zeitmaschine rast mit Feuerspuren, Professor rutscht ab, `STOP_SECONDS` 10 s,
Rücklauf). Drop vor `DROP_STRIKE_MIN` = Gewitterstoß + 10 Minuten vor. Knüppel LINKS Professor (klettern/nächste Pose), RECHTS
Zeitmaschine, OBEN alle Fenster wechseln, UNTEN Tanzabend (Paare, Pastell), ENTER 22:04 sofort, SPACE/BACKSPACE Zoom.
`[scenes.clocktower] cable` = Bezier vom Sims zur Laterne; `clock` überschreibt das gemessene Zifferblatt. LED-Board:
`led_state()` -> Programm `clockwork`. Test: `python -m visualizers.engine clocktower --test-signal --demo`.

### Almanach (`visualizers/scenes/almanacslots.py`, Taste 5 / Slots)
Dünne Unterklasse der Slotmaschine (siehe "Slotmaschinen"): drei Walzen, Rahmen `future_frame.png`, Automaten `FUTURE`.
Test: `python -m visualizers.engine almanacslots --test-signal`.

### Marktplatz (`visualizers/scenes/square.py`, Taste 6 / Lagerfeuer)
Wie Dachterrasse, Wetter -> Epoche: `uEra` 0..4, `uEraA/uEraB/uEraMix`, Sprung `jump()` (`uJumpT` 0..3 s, `uJumpDir`,
Wechsel bei 1,1 s), automatisch alle `cycle_minutes`. Epochen `square_1885|1955|1985|2015.png` (`uEra0..3Tex`, fehlende fallen
auf die nächste zurück), Teilchen `square_particles.png` 8x3 à 160 (echte Alpha, Reihe je Epoche). `clocks`/`grounds` je Epoche
(`uClock`, `uGround`, beim Sprung überblendet). Beat-Wellen `uPulseA/B` vom Turm, Verkehr `uTrafficT`, OBEN `uFireT`/`uFireSeed`,
UNTEN `uBlackT`/`uBlackBeats`, ENTER `uLightT`/`uLightSeed`, SPACE/BACKSPACE `uZoom`. Test: `python -m visualizers.engine square --test-signal --demo`.

### Paradoxon (`visualizers/scenes/paradox.py`, Taste 7 / Systemfehler)
Wie Black Ice: Phasen STÖRUNG/PARADOXON/1,21 GIGAWATT/AUSLÖSCHUNG (`PHASE_LEN`, `PHASE_NAMES`), Anachronismen
`paradox_intruders.png` 4x3 à 256 als dauerhafte Geister: `uCre0..4` (x, y, Größe, Zelle), `uCreP0..4` (Sichtbarkeit 0..1,
Sprung, Hue, Spiegel/Seed), `uCreM0..4` (nächste Zelle, Morph 0..1, Seed, Alter); nach `life` 7-13 s `Creature.morph()` in
die nächste Zelle (`MORPH_LEN` 2,8 s, Shader `creatureMorph`: Verzerrung + Rauschmaske + Leuchtsaum), Auftauchen/Verschwinden
als Rauschauflösung (`FADE_IN` 2,5 s, `FADE_OUT` 3 s, `leave()` beim Phasenende), Beat-Sprung nur sanft (`lunge_t0`, in
der Gigawatt-Phase stärker), Drop = alle morphen; Zeitmaschine beim Hilferuf mit Funken aus Heck/Rädern und Lichtbögen, Foto `uPhotoTex` (driver.png, 512 px) im Polaroid
`uPhoto = [x, y, w]` mit `uFade` (= `fade_s`, folgt `fade` weich: Foto löst sich von oben nach unten in leeres Fotopapier auf, unruhige bläulich flimmernde Kante mit Funken, Rest vergilbt), Hand prozedural `uHand`. LINKS/RECHTS `ANTIDOTES` (`uRelief`), OBEN `uRebootT`,
UNTEN `uPhotoView`, ENTER `uHelpT` (Zeitmaschine `uCar` + Professor `uProf` aus `clocktower_figures.png`), SPACE/BACKSPACE
`uShock`. Beat `uCut`, Gigawatt-Blitze `uBolt`, `WHISPERS`. Test: `python -m visualizers.engine paradox --test-signal --demo`.

## Thema REGENBOGENLAND (`rainbow`, ersetzt Tasten 2-7)
`themes.toml` `modes = { viz_psychedelic = "rainbowride", blackhole = "candyvortex", hal = "unicorn", slots = "candyslots",
campfire = "cloudmeadow", error = "greyland" }`, Stimme `de_DE-ramona-low` (`announce.toml` `[themes.rainbow]`, höher, schnell,
Märchenhall). Plan, Bildliste und Prompts: `docs/rainbow_plan.md` (ein Stil für alle Bilder: 3D-Animationsfilm, kein Foto;
roter Faden: der FARBDIEB stiehlt die Farben, auf Taste 7 gewinnt er). Bilder vom Bot nach `assets/rainbow/raw/`,
`scripts/rainbow_assets.sh` baut daraus die Atlanten unter `assets/rainbow/`, den Taxi-Bildsatz `assets/taxi/rainbow/` und die
Casino-Bögen `assets/slots/candy_*.png` (Formate stehen im Skript). `needs = "assets/taxi/rainbow/driver.png"` im Thema:
`theme.selectable()` (Taxistand) blendet ein Thema aus, solange die Datei fehlt; über `KITT_THEME=rainbow` / `kittctl <modus>`
läuft es trotzdem. Testbilder ohne Bot: `scripts/rainbow_placeholders.py` (bunte Formen in denselben Formaten, NICHT committen;
`assets/rainbow/*.png` und `assets/slots/candy_*.png` stehen dafür lokal in `.git/info/exclude`, echte Bilder mit `git add -f`).
Stand 04.12.: alle 35 Bilder der Runde 1 sind vom Bot da (`assets/rainbow/raw/`), die Atlanten und der Taxi-Bildsatz sind im
Repo, das Thema steht damit am Taxistand zur Wahl. Auch die Crew ist echt: der Bot hat für fünf Kumpels die Rohbilder
`crew_1..5_heads|body.png` geliefert, die Bögen `crew_heads.png`, `crew_body.png` und `candy_crew.png` sind im Repo. Namen,
Spitznamen und Eigenheiten in `config/crew.toml` sind noch Platzhalter (KUMPEL 1..5), bis Marc sie nennt.
Alle sechs Modi: `[scenes.<modus>]` in `visualizer.toml`, WLED `<modus>` + Ereignisse in `wled.toml`, Labels `modes.toml`,
Aktionen `launcher/actions.py`. Hupe/Effekte `rainbow_*` in `sfx_build.py` (Fahrradklingel, Spielzeughupe, Feenstaub,
Rutschpfeife, Boing; neue Themen in `main()` ans Ende, sonst ändern sich die älteren Klänge über den gemeinsamen
Zufallsgenerator) und `sfx_fetch.py` (Wiehern, Toy Honk, Magic Spell, Wand, Boing). Die Crew (Marcs Kumpels, Fotos folgen)
ist als Runde 2 im Plan vorgesehen: Reiter, Wurfobjekte, Masken des Einhorns, vierter Automat, Picknickgäste, Vermisstenplakate.
LED: Programm `candy` (`ledstream._candy`, alle Szenen außer dem Casino): Bonbon-Regenbögen aus sieben satten Streifen à
`CANDY_BAND` 17 LEDs (`RAINBOW7`), wandern von vorne nach hinten mit `flow` der Szene + Eigenbewegung + einem Streifen je Beat.
`led_state()` der Szenen (alles optional): `flow` (Kettenlängen), `speed` (Glitzer zieht als Streifen), `sat`, `grey` (7 Werte
= wie tot jede Farbe ist, Grauland), `level`, `sparkle`, `burst_t0` (Regenbogenstoß von der Mitte; ohne den Schlüssel beim
Drop), `inward` (Streifen laufen zur Mitte, Strudel), `bands` (Pegel je Farbe, Einhorn), `heart` (roter Herzschlag in der
Mitte), `vivid` (heller und satter) und `murk` (Kette in fahlem Weiß `MURK_FLOOR` 0.12, darin ziehen helle Nebelbänke; beides
Grauland, folgt dem Gegenschlag im Takt; Marc, 04.12.: "beim Farbenraub muss mehr Licht sein" - vorher war die Kette dort fast
aus: Profil-bri 30 -> 47 wie die anderen Szenen, tote Farben = helles Weißgrau statt dunkler Asche, Stille nur noch halb gedimmt), `day`/`night`/`rainbow` (Wolkenwiese: Himmel in der Tönung `cloudmeadow_dawn|day|sunset|night` mit Wolken, EIN
stehender Bogen in der Kettenmitte, nachts Glühwürmchen, kein Beat-Schritt). `event()` in `candy`: boost/loop/beam/burp/drop/
rainbow/eject = Regenbogenstoß, gate = weiße Welle, grey/blackout = nichts (kommt aus dem Zustand), kein Drop-Aufheller.

### Die Crew (`visualizers/engine/crew.py`, `config/crew.toml`, Runde 2)
Marcs Kumpels als Trickfilmfiguren im Einhorn-Strampler. `config/crew.toml` `[[crew]]` je Person `id`, `name`, `nick`, `line`
(Eigenheit für Einblendungen), `suit` (Farbe); Reihenfolge = Reihe in den Bögen. Rohbilder des Bots `assets/rainbow/raw/
crew_<id>_heads.png` / `crew_<id>_body.png` (je 4 Bilder nebeneinander auf Schwarz, erzeugt aus den Fotos; die Fotos selbst
kommen NICHT ins Repo, es ist öffentlich), `scripts/crew_assets.py` (aus `rainbow_assets.sh`; sucht die vier Figuren als
zusammenhängende Flächen statt in gleichen Vierteln `_split`, füllen die Bilder ihre Felder ganz, nimmt es jedes Feld für sich;
Trennlinien des Generators fallen weg `_mask`, Köpfe werden unter dem Hals weich abgeschnitten `_neck_cut`, dunkler Leuchthof
`_trim_halo`, Farbe läuft in den durchsichtigen Rand `_bleed` = keine dunkle Kontur; ein Maßstab je Kopf-Reihe und für
winken/jubeln) baut `crew_heads.png` (4 x n à
256: 0 lächelt, 1 lacht, 2 erschrocken, 3 zwinkert), `crew_body.png` (4 x n à 256x384, Fußpunkt unten: 0 winkt, 1 jubelt,
2 sitzt, 3 reitet von hinten) und den Casino-Bogen `assets/slots/candy_crew.png` (Köpfe + Golfcart/Donut/Krone aus den
Rutschen-Bögen, letzte Kachel = alle zusammen). `crew.load()` (gecacht) liefert `Crew` (`members` nur mit gefüllter Reihe,
`rows`, `heads`/`body` als RGBA, `pick(rng, avoid, body)`); `Member` `row`, `name`, `nick`, `line`, `color`, `head(col)`/
`body(col)` = Zelle Spalte + 4 x Reihe. Ohne Bögen ist die Crew leer und alle Szenen laufen wie ohne (`KITT_NO_CREW=1` zum
Testen). Platzhalter: `rainbow_placeholders.py` `crew_sheets()`. Bögen des Generators säubert `scripts/sheet_clean.py`
(`grid`: Rasterlinien bzw. schwarze Kästen auf Weiß, überzählige Reihen; `line`: Störzeilen in Vollbildern), `trip_assets.py
slice … 1` / `cut … fillh` öffnen eingeschlossenes reines Schwarz in den Figuren (`punch_holes`). Weitere Modi von
`sheet_clean.py`: `objects IN OUT COLS ROWS` (Bogen ohne festes Raster: die COLS x ROWS größten Objekte finden, zusammengewachsene
teilen, in Lesereihenfolge neu ins Raster legen; für `unicorn_costumes`), `retile IN OUT COLS ROWS OCOLS OROWS` (z. B. 5x2 ->
8x1 für `hero_unicorn`); `grid` hebt außerdem dunkelgraue Felder auf Schwarz und nimmt je Zelle dünne Linien und Rahmenreste
weg. `trip_assets.py cut … soft` = Objekte mit Leuchtrand (fester Kern, Schein läuft weich aus, kein dunkler Hof; Kostüme).

### Regenbogenrutsche (`visualizers/scenes/rainbowride.py`, Taste 2)
Ritt auf dem Einhorn über eine Regenbogenbahn; anders als Neonfahrt/Zeitsprung ist die Bahn NICHT im Bild, der Shader rechnet
sie als Pseudo-3D-Strecke (Welteinheiten: Kamerahöhe 1, `ROAD_W` 1.35 halbe Breite, `V` 16 Einheiten/s bei Tempo 1): Mitte
X(z) = `uCurve`.x z² + .y z³ (aus `_curve(s)` hier und `Z_FAR` 40 voraus), Höhe `uHill` z² (`_hill`, Kuppen nur 20 %), je
Bildpunkt geschlossen gelöst (z, Querlage), sieben Farbstreifen `uStripe` (je Beat einen Platz weiter), Querbänder alle 4
Einheiten, Glitzerkante, Wolkenpolster, Beat-Welle `uBeatAge`. Hintergrund = Platte des Wolkenreichs `ride_realm_0..5.png`
(`REALMS`: Name, Zeile, Dunstfarbe `uHaze`, Nacht `uNight`; schwenkt mit `uPan`, fehlende werden übersprungen, ganz ohne
Platte Himmelsverlauf). Tempo `uSpeed` = Energie + Beat-Schub + Booster, Stille = Schritt. Autopilot: nach `AUTO_START` 4 s
von selbst los (ENTER sofort, im Ritt = Booster; SPACE/BACKSPACE = anhalten, nach `RESTART_AFTER` 20 s wieder los),
`_autopilot()` wählt alle 0,2 s die Spur aus `LANE_SLOTS` (Schätze holen, Hindernisse/Verkehr ab `react_z` umreiten, bei hohem
Tempo selten zu spät = Stolpern, bis 3 Sterne weg), LINKS/RECHTS überstimmt `MANUAL_SECONDS` 4 s (`uCamX` = Spur x `LANE_W`
0.84), OBEN Konfettikanone `uConfT`, UNTEN Welt steht kopf (`flip_k` in `uRoll`, zurück nach `FLIP_SECONDS` 14). `Sprite`
(Strecke `s`, Querlage `lat`): kinds 0 Verkehr `ride_traffic.png` 8x2 à 192 (`TRAFFIC_NAMES`), 1 Bahnrand `ride_side.png` 8x2
à 256, 2 `ride_items.png` 8x2 à 128 (Reihe 0 Schätze `TREASURE_NAMES`/`TREASURE_VALUE`, Reihe 1 Hindernisse
`OBSTACLE_NAMES`), 3 Farbdieb `greyland_thief.png` 4x2 à 256x384 -> `uSpr[0..13]` = (Art x 100 + Zelle, Querlage, z, Seed),
von fern nach nah sortiert, Hüllrechteck vor dem Texturzugriff; Einsammeln bei `Z_PASS` 2.3 (`uCollect`, Zähler STERNE).
Flieger `ride_flyers.png` 8x2 à 192 als `uFly[0..3]`. Einhorn `ride_rider.png` 4x1 à 512 (`uRider` = Zelle, Größe: 0 gerade,
1/2 Spurwechsel, 3 Sprint; `rider_cells`, `rider_size` 0.7), wippt mit `uGallop`, Mähne weht und wechselt die Farbe (`uHue`,
nur satte Pixel, das goldene Horn färbt mit). Wolkentor `gate()` alle `realm_every` 70-120 s: `uGateT`/`uGateLen` (`GATE_LEN`
4,2 s, Wolke wächst vom Fluchtpunkt, in der Mitte tauscht Python die Platte, reißt wieder auf). `EVENTS` alle 30-60 s: LOOPING
(`LOOP_SECONDS` 3,2, ganze Drehung in `uRoll`), DONUT-TOR (`ride_donut.png`, `uDonutZ`, Durchflug +5 `uDonutFlash`),
BONBONREGEN (`uCandyK`, `candy_bits.png` 8x2 à 128), STERNSCHNUPPEN (`uStarsK`, Sterne in Reihen), REGENBOGEN-BOOSTER
(`uBoostK`), selten DER FARBDIEB (Graustück `uGrey` = z von/bis aus `GREY_BEFORE`/`GREY_AFTER`, `uGreyK` entfärbt das
Einhorn); Drop = Booster + Looping. Donut und Dieb kommen auch im Schritt mit mindestens 6,5 Einheiten/s heran. `uDist` läuft
alle 16000 Einheiten um (Vielfaches der Querbänder). WLED `rainbowride`, `rainbowride_boost|gate|loop|grey` (`led_back_at` setzt
zurück); `led_state()` -> Programm `candy` (`flow` = Strecke/60, `sat`, `level`, `sparkle`, `burst_t0`, `hue`, `speed`; kein
`program` im Zustand, das würde `SCENE_BASE` überstimmen). `[scenes.rainbowride] horizon` (Platte), `screen_horizon` 0.54,
`realm_every`, `auto_start`, `restart_after`, `rider_cells`, `rider_size`. `KITT_RIDE_EVENT=loop|donut|candy|stars|boost|thief|
gate|confetti|flip|stumble` nach `KITT_RIDE_AT` 3 s, `KITT_RIDE_REALM=0..5` = Startreich.
Crew auf der Rutsche (nur wenn `crew_body.png` da ist): Textur `uCrewTex` (4 Spalten x `uCrewRows` à 256x384), zwei Sprite-Arten in
`uSpr[0..19]` (`N_SPR` 20): 4 `KIND_FAN` am Bahnrand (`fans()`, alle `FANS_EVERY` 20-45 s eine Gruppe von 1-3 hintereinander, Seite
wechselt, `FAN_LAT`/`FAN_GAP`; Pose winken/jubeln kippt je Beat `fan_pose`, springen mit `uBeatPulse`; Einblendung "<NAME> FEUERT AN"
in `member.color`, zu `LINE_CHANCE` 0.35 "<NAME> <line>") und 5 `KIND_CREWRIDE` (Kumpel auf dem Hüpf-Einhorn, `CREW_TRAFFIC` 0.25 des
Verkehrs, Autopilot weicht aus, "ÜBERHOLT: <NAME>"). Ereignis DIE CREW STEHT SPALIER (`EV_CREW`, `crew_spalier()`: Crew zweimal
durch im Wechsel links/rechts, `SPALIER_GAP` 3.4, höchstens `SPALIER_MAX` 12, jeder passierte +1 Stern; Gewicht 0 ohne Crew).
`KITT_RIDE_EVENT=crew|fans|crewride`.
Test: `python -m visualizers.engine rainbowride --test-signal --demo`.

### Zuckerwattestrudel (`visualizers/scenes/candyvortex.py`, Taste 3 / Schwarzes Loch)
Wie Der Kern: `Throw` (Zelle 0-23 aus `vortex_objects.png` 6x4 à 192, `NAMES`), `SLOTS` 3, `THROW_SECONDS` 40-60 -> `uThrow0..2`
(Fortschritt, Zelle, Seite, Seed) / `uThrowPar0..2` (Drehsinn, rückwärts, Starthöhe). Die Watte rechnet der Shader (kein Bild):
`swirlPos` dreht mit `uSpinT` (innen schneller), `billow`/`puffAt` = Knäuel mit Relief, `threadsAt` Fäden, `cottonEdge` flauschiger
Rand mit Fusseln, Trichter in der Mitte, Glitzer mit den Höhen; rosa/hellblau, `uHue` + `HUE_STEP` alle 8 Beats, pulst mit dem Bass.
Schüssel `[scenes.candyvortex] center`, `radius` (Bildhöhen-Einheiten), `squash` (Ellipse) -> `uCenter`, `uRadius`, `uSquash`.
Wurf: erst fliegt das ganze Objekt an, dann zieht der Shader es als Streifenband bis 3 Windungen um die Schüssel (ein Texturzugriff
je Windung). Füllstand `uFill` (`FILL_START` 0.9, `FILL_MIN` 0.62 .. `FILL_MAX` 1.35): jedes verschluckte Objekt `_swallowed()` +
`FILL_PER_OBJECT` 0.1, Konfetti + `FILL_PER_SWARM`; voll = Umkehrung von selbst. `uVariant` = (Variante, vorige, Mix): 0 Zuckerwatte,
1 Regenbogenspirale, 2 Bonbonwirbel (`VARIANT_WEIGHTS` 3/2/1, Wechsel alle 30-60 s). Automatik: `auto_throw` 8-20 s (Energie > 0.3),
`auto_swarm` 60-120 s, `auto_eject` 150-280 s. Beat = Zuckerring `uRing0..5` (rot-weiß gedreht) + Lauflicht der Lampen `uStep/
uStepPhase/uPattern`, Bass-Schlag > `SHOCK_BASS` = Puffwelle `uShock0..2`, Drop = `uFlash`, Farbsprung, Halle türkis `uHallT`
(`HALL_SECONDS` 7), Drehsinn kehrt um, Regenbogenstrahl. LINKS/RECHTS werfen, OBEN Konfettikanone `uSwarmT` (`candy_bits.png` 8x2 à
128 + Papierschnipsel, `SWARM_SECONDS` 26), UNTEN Umkehrung `uEjectT` (`EJECT_SECONDS` 8: Stau bis `EJECT_BURST_AT` 1,2 s, Druckring,
Fontäne, Bonbonregen, Bänder wickeln sich 5x schneller ab), ENTER Regenbogenstrahl `uBeamT` (`BEAM_SECONDS` 3), SPACE/BACKSPACE `uZoom`.
Overlays: je Wurf "NAME - WIRD ANGESAUGT / NN % ZU WATTE GEDREHT / KOMMT WIEDER RAUS", "SCHÜSSEL NN % VOLL · HEUTE VERSPONNEN: n".
WLED `candyvortex`, `candyvortex_throw`, `candyvortex_eject`, `candyvortex_beam`; `led_state()`: `flow`, `sat`, `level`, `sparkle`,
`burst_t0`, `hue`, `inward` (Programm `candy`). Fehlende Bilder: Watte läuft trotzdem.
Crew im Strudel (Textur `uCrewTex` = `crew_heads.png`, `uCrewSize`, `uCrewRows`): ein `Throw` mit `member` ist ein Crew-Kopf,
`uThrowN.y` >= `CREW_CELL` 100 = Zelle Spalte + 4 x Reihe (`Throw.cell_value()`: Anflug und Band erschrocken, nach der Umkehrung
lachend; Shader `throwCell`/`crewCell`). Von selbst `CREW_AUTO_CHANCE` 0.25, von Hand jeder `CREW_HAND_EVERY` 3. Wurf, nie derselbe
zweimal hintereinander; Overlay mit Namen in `member.color`, `member.line` als kleine zweite Zeile. Karussell `crew_ride()` DIE
GANZE CREW (`CREW_RIDE_SECONDS` 10: 1,3 s Anflug, eine Runde, 1,6 s Abflug nach außen; von selbst `auto_crew` 150-300 s bei
Energie > 0.4, nicht während der Umkehrung): `uCrewRide` = (Alter oder -1, Anzahl, Dauer, Startwinkel), Reihen in `uCrewRowsA/B`
(bis 8 Köpfe, -1 = leer), Köpfe lachen/zwinkern im Beat-Wechsel. `KITT_VORTEX_EVENT=crew|crewthrow|eject`, auch als Liste
(erstes nach 3 s, dann alle 9 s).
Test: `python -m visualizers.engine candyvortex --test-signal --demo`.

### Das Einhorn (`visualizers/scenes/unicorn.py`, Taste 4 / HAL)
Wie Das Orakel, aber eine feste Figur auf der Bühne `unicorn_scene.png`: EIN Kopf mit 32 Gesten `unicorn_main.png` 8x4 à
256x288 (`GESTURE_NAMES`) im Rahmen `frame` über `uHeadA/uHeadB/uHeadMix/uHeadPop` (`set_pose`), Hals löst sich in
Wolkenflausch auf, Mähne wandert im Farbton `uHue` (nur satte Pixel, Weiß bleibt weiß, Horn-Ellipse um `[scenes.unicorn] horn`
ausgenommen; +`HUE_STEP` alle 8 Beats, Drop = Sprung), Horn glitzert mit den Höhen, Stille = Geste SCHLÄFT + dunkle Bühne +
Zzz (`uAwake`). Gestensätze `G_LEFT` Flirt (Küsschen = Herzen `uKissT`), `G_RIGHT` beleidigt, `G_UP` Jubel, `G_DOWN` schmollen
(Knüppel, `gesture_dir`, hält `MANUAL_HOLD` 2,2 s, nochmal = nächste), `IDLE_CALM/MID/WILD` nach Energie, Blinzeln 3-6 s.
ENTER `sing()` (`SING_CYCLE`, `SING_SECONDS` 6, Noten `uSingT`, `SING_LINES`), SPACE / Kippschalter AN `burp()`: `BURP_SEQ`
Würgen 0,7 s -> Maul auf 0,5 -> Regenbogen 2,6 -> fix und fertig 1,3; Bogen in sieben Farbbändern `uBurpT`/`uBurpDir` ab
`uMouth` (`mouth`, Kopf-Einheiten), Süßigkeiten `Candy` (bis `N_GARB` 16, `GARB_GRAVITY`, weg unter `GARB_FLOOR`) ->
`uGarb0..15` = (x, y, Zelle, Drehung) aus `candy_bits.png` 8x2 à 128, nur im Hüllrechteck `uGarbBox`; BACKSPACE = Zoom zurück.
Kostüme statt Masken: `unicorn_costumes.png` 8x2 à 256 (`COSTUME_NAMES`, `COSTUME_KIND` hat/eyes/face -> Lage `mask_fit` /
`eyes_fit` / `face_fit` = dx, dy, Größe in Kopf-Einheiten), `uMaskP` = (Index, Einblendung, Alter), fällt von oben auf den
Kopf, wackelt je Beat (`uWobble`), ab nach `COSTUME_BEATS` 8-16 Beats; kommt beim Drop, im Takt `COSTUME_EVERY` 45-90 s und
nach `COSTUME_AUTO_AFTER` 120 s ohne Drop, `COSTUME_MEMORY` 6 ohne Wiederholung. Acht Ballons als Spektrum im Shader (Kugel
mit Glanzlicht und Schnur, `uBalloons` = x links, x rechts, y, Grundgröße; Größe = `uBands0/1`, schwanken, platzen beim Drop
`uPopT` und wachsen über `POP_SECONDS` 6 nach), Lichterkette prozedural (`uGarland` = Höhe, Durchhang; Lauflicht `uStep`),
vier Scheinwerfer im Beat, Konfetti `uBurstT` (zwei Kanonen, `BURST_SECONDS`), Drop `uFlash`. Automatik alle `auto_event`
20-40 s: Konfetti, Gesten-Salve, Küsschen, Singen, Rülpser (Energie > 0.3, `AUTO_BURP_GAP` 90 s), Kostüm. WLED `unicorn`,
`unicorn_mask`, `unicorn_burp`, `unicorn_sing`; `led_state()` -> flow, sat, level, sparkle, burst_t0, hue, bands.
`KITT_UNICORN_POSE=n`, `KITT_UNICORN_COSTUME=n`, `KITT_UNICORN_EVENT=burp|sing|kiss|drop|burst` zum Testen. Alle Lagen sind am
Platzhalter geschätzt und werden am echten Bild eingemessen.
Crew am Einhorn: jedes zweite Kostüm ist ein Gesicht der Crew (`crew_on`, `_crew_pick` ohne Wiederholung; `uCrewTex` = crew_heads.png,
`uCrewP` = Zelle A, Zelle B, Mischung, Einblendung; `uCrewQ` = Reihen, Alter seit Wechsel, Reihe, Alter seit Aufsetzen; `uCrewFit` =
`[scenes.unicorn] crew_fit` dx, dy, halbe Breite in Kopf-Einheiten, Standard aus `face_fit` kleiner gerechnet, damit Horn und Mähne
frei bleiben), Overlay "DAS EINHORN IST HEUTE <NAME>" in der Stramplerfarbe. Ausdruck `_crew_tick`: lächelt, lacht `CREW_LAUGH` 0,2 s
je Beat, erschrocken `CREW_SHOCK` 1,3 s nach dem Drop und während des Rülpsers (Gesicht bleibt dabei auf), zwinkert `CREW_WINK` statt
Blinzeln, singt mit (lacht/lächelt 5 Hz). Ereignis CREW-PARADE `crew_parade()` (Automatik, Demo): alle `PARADE_BEATS` 2 Beats
(spätestens `PARADE_STEP_MAX` 1,7 s) das nächste Mitglied mit Pop und Lichtring, "WER BIN ICH?" + Name, am Ende Jubel + Konfetti.
`KITT_UNICORN_CREW=<reihe>` setzt ein Gesicht fest auf, `KITT_UNICORN_EVENT=crew` startet die Parade.
Test: `python -m visualizers.engine unicorn --test-signal --demo`.

### Lollipop-Casino (`visualizers/scenes/candyslots.py`, Taste 5 / Slots)
Dünne Unterklasse der Slotmaschine: drei Walzen, Rahmen `candy_frame.png`, Automaten `CANDY` (SÜSSWARENLAND `candy_sweets.png`,
EINHORNSTALL `candy_stable.png`, WOLKENBÄCKEREI `candy_bakery.png`, Jackpot = Regenbogen), Einsatz in Bonbons, `uStyle` 4
(Bonbon): Zuckerstangen-Walzenband, Konfetti (`rain` Stil 4) bei jedem Gewinn, Luftballons bei großem, Jackpot = das Einhorn
galoppiert (`assets/rainbow/hero_unicorn_fig.png` 8x1 à 192, der Shader zählt die acht Phasen selbst) mit Regenbogenspur über
die Walzen, Drop = Regenbogenwelle. Die Zukunft-Zweige im Shader sind seitdem auf `uStyle` 3 begrenzt (`> 2.5 && < 3.5`).
Vierter Automat DIE CREW (`candyslots.crew_machine()`, nur wenn Crew und `candy_crew.png` da sind): Symbole = Namen der Crew,
Sprüche mit den Namen, Jackpot = DIE GANZE CREW.
Test: `python -m visualizers.engine candyslots --test-signal` (Jackpot erzwingen: `--uniform uState=2 --uniform uStateT=2.6
--uniform uWin=3 --uniform uWinMask=7`).

### Wolkenwiese (`visualizers/scenes/cloudmeadow.py`, Taste 6 / Lagerfeuer)
Dieselbe Szene in vier Tageszeiten `assets/rainbow/meadow_dawn|day|sunset|night.png` (deckungsgleich, fehlende fallen auf die
nächste zurück), `day` 0..4 fließend (0 Morgen, 1 Tag, 2 Abend, 3 Nacht), je Tageszeit `cycle_minutes`, davon nach `DAY_HOLD`
0.45 weiche Überblendung: `uDayA/uDayB/uDayMix`, Licht `uAmb`, Wolkenfarbe `uCloudCol`. Maske `uMaskTex` 320x180 beim Start aus
dem Tagbild (`sky_mask`, `blobs.label`, im Bild-Cache `images.derived`): R = Himmel (blau/weiß, mit dem oberen Rand verbunden;
Baum und Wegweiser bleiben frei), G = Grün unter dem Horizont. Shader: Regenbogen `uBow` = (Stärke, Breite) um `uBowGeo` (Stärke
folgt der Energie mit 2,5 s, Stille fast weg, nachts blass), zweiter Regenbogen `uBow2` = (Wuchs, Deckkraft, Alter;
`BOW2_GROW/HOLD/FADE` 6/14/6 s, Glitzerkopf), Wolken `uCloudT` (Mitten + Wind), Sonnenstrahlen aus `uSun` (wandert mit der
Tageszeit, `suns`), Sterne mit den Höhen, Mondschein `uMoon`, Glühwürmchen (6-16, nicht über der Decke `uBlanket`),
Sternschnuppe `uShoot`, Gras wippt im Grün (`uSwayT`, Beat und Wind). Figuren `meadow_things.png` (8x3 à 192) in 21 Slots
`uS0..20` = (x, y, Zelle, halbe Höhe) / `uSP0..20` = (Drehung, Spiegel, Deckkraft, hinter Vordergrund), nur im Hüllrechteck
`uSprBox`: 0-1 Himmelsgäste (`TRAVEL_EVERY` 30-70 s: Heißluftballon, Zeppelin, Papierflieger, Wolken mit Gesicht, nachts
Mond/Stern), 2-3 Vögel, 4 Drachen (steigt ab Wind 0.2), 5-14 Ballons (`N_BALLOONS` 10, weichen der Decke aus), 15-19
Schmetterlinge (Anzahl mit den Höhen, Flügelschlag = Zellenwechsel) + Hummel, 20 Schaf (`HOP_SECONDS` 0.75, Sprung beginnt auf
dem Beat, Fußlinie `sheep_y`). Einhorn `uUni`/`uUniP` aus `hero_unicorn.png` (8x1 à 256, `UNICORN_EVERY` 140-300 s nachts, 10 s,
Regenbogenschweif). Knüppel LINKS/RECHTS `gust()` Wind `uWind` 7 s, OBEN `launch_balloons()`, UNTEN `sheep()`, ENTER
`second_rainbow()`, SPACE/BACKSPACE `uLook`. Drop (höchstens alle 20 s) = alle Ballons + `uGlow` (klingt 9 s ab), nachts dazu
das Einhorn; keine Blitze. WLED `cloudmeadow_dawn|day|sunset|night` (Zustand), `cloudmeadow_rainbow`, `cloudmeadow_balloons`;
`led_state()` -> Programm `candy` (flow, sat, level, sparkle, burst_t0, night, day, rainbow; kein `program` im Zustand).
Crew auf der Wiese (`crew_body.png` als `uCrewTex`, `uCrewSize`, `uCrewRows`): bis `N_CREW` 4 Figuren `uC0..3` = (x, Fuß y, Zelle,
Zellenhöhe) / `uCP0..3` = (Neigung, Spiegel, Deckkraft, Hüpfhöhe), nur im Hüllrechteck `uCrewBox`, Bodenschatten, nachts Laternenschein
`uCrewLamp` = (x, y, Stärke). Picknickgäste `Guest` (come/sit/leave) auf den Plätzen `crew_seats` der Decke (2-3, Spalte 2 sitzt, wippen
im Beat), Wechsel alle `CREW_SWAP` 60-150 s (`crew_swap()`, "<NAME> SETZT SICH DAZU" / "MUSS MAL KURZ WEG"), Drop = alle jubeln
`CREW_CHEER` 4 s, ENTER = alle winken `CREW_WAVE` 3 s, OBEN = einer jubelt; Ausritt `crew_ride()` alle `CREW_RIDE_EVERY` 120-240 s
(Spalte 3, Hüpfer auf den Beat, "<NAME> REITET AUS"). `[scenes.cloudmeadow] crew_size`, `crew_seats` (je Platz dx in Deckenbreiten, dy,
Größe), `crew_ride_y`, `crew_ride_right`. `KITT_MEADOW_EVENT=crew|drop|enter|up|swap` nach `KITT_MEADOW_AT` 3 s.
`[scenes.cloudmeadow] horizon`, `blanket`, `cycle_minutes`, `rainbow`, `suns`, `moon`, `sheep_y`, `sheep_right`, `bird_right`,
`start_day`. Test: `python -m visualizers.engine cloudmeadow --test-signal --demo` (`KITT_MEADOW_DAY=3` hält die Nacht fest).

### Grauland (`visualizers/scenes/greyland.py`, Taste 7 / Systemfehler)
Harter Kontrast im Wechsel (Marc, 04.12.: "Regenbogen und dann richtig dunkel und weiß und trüb, im Wechsel"): knallbuntes
Regenbogenland, dann saugt der Farbdieb dem Dorf die Farbe aus. Bilder `assets/rainbow/`: `greyland_scene.png`,
`greyland_dead.png` (deckungsgleich, fehlt es: graues Szenenbild), Dieb `greyland_thief.png` 4x2 à 256x384 (`T_STAND, T_LEFT,
T_RIGHT, T_UP, T_FRONT, T_LEAN, T_SCARED, T_RUN`), Gestalten `greyland_creatures.png` 4x3 à 256, `hero_unicorn.png` 8x1 à 256,
`candy_bits.png` 8x2 à 128; alles über `images.load_rgba`, fehlende Bilder = 4x4-Ersatz. Phasen in Wellen (`PHASE_LEN`
26/20/30/8 s x `PHASE_STRETCH` 0.75-1.35, `PHASE_NAMES`): 0 REGENBOGENLAND (`uVivid` = Mittel der lebenden Farben: übersatt,
Regenbogenlicht in sieben Bändern rückt je Beat `uStripe`, Sonnenstrahlen, Glitzer mit den Höhen; der Dieb kommt erst nach
`THIEF_AFTER` 0.45 der Phase, dann Ströme zum Trichter `uFunnel`, `uSuck`), 1 FARBE UM FARBE (`dead[7]` Rot..Violett je
`DIE_SECONDS` 2,4 s -> `uDead0`/`uDead1`, Shader entsättigt nach Farbton: Stützstellen `HC`, `deadAt()`; tote Farben fallen
sofort ins Dunkle/Weiße, die lebenden bleiben knallbunt daneben; Overlay "ROT IST WEG"), 2 GRAULAND dunkel, weiß und trüb
(`uGrey` Rauschauflösung ins tote Bild über `GREY_SECONDS` 3,5 s; Shader: Schwarz-Weiß-Kurve `dk`/`wh` = Schatten absaufen,
Lichter bleichen weiß aus, Stärke `M`; Nebelbänke `Mfog` aus fbm, unten dichter; weiße Ascheflocken; Teer `uTar` über
`TAR_SECONDS` 16 s, bis `N_CRE` 4 Gestalten `uCre0..3`/`uCreP0..3`, Dieb beugt sich vor), 3 STILLE (`uSilence`, nur der
Herzpunkt `uHeart` = x, y, Puls bleibt farbig), dann `_color_return` vom Herzen und von vorn. Gegenschlag im Takt `uKontra`
(`KONTRA_BEATS`: jeder 8. Beat, ab Energie `KONTRA_WILD` 0.5 jeder 4.; `KONTRA_HOLD` 0,12 s voll + `KONTRA_FALL` 0,26 s): in
Grauland > 0 = einen Schlag lang das ganze Regenbogenland (geht in die Maske R), im Bunten < 0 (Farbsterben und sobald der
Dieb da ist) = einen Schlag lang Grauland; nicht unter der Decke und nicht während der Rückkehr-Welle. Dieb `uThief`
(x, Fuß y, Höhe, Zelle) / `uThiefP` (Sichtbarkeit, vorige Zelle, Mischung, gespiegelt), schleicht mit `THIEF_SPEED`, flieht
`THIEF_FLEE` 3,5 s. Bass = Herzschlag/Vignette `uGloom`, Beat = `uCut`, Drop = `_drop`: Welle `uReturn` (Alter, x, y) über
`RETURN_SECONDS` 2,4 s, alles bunt, Dieb erschrickt, danach stirbt die Farbe neu (Schonfrist je Farbe). Farbe zurück über die
Maske R im Shader (dort auch knallbunt): LINKS/RECHTS `bucket()` Klecks `uSplat0..3` (x, y, Radius, Alter; Flug `SPLAT_FLY`
0,45 s, hält `SPLAT_LIFE` 8 s) / `uSplatC0..3` (Farbe aus `PAINTS`, Seed), OBEN `cannon()` `uCannonT` (`CANNON_SECONDS` 5),
UNTEN `toggle_blanket()` `uBlanket` + Taschenlampe `uLamp` (höchstens `BLANKET_MAX` 30 s), ENTER `call_help()` Einhorn `uHero`
(Alter, Fußlinie, Bild, `HERO_RUN` 3,2 s; Farbspur `HERO_TRAIL` 9 s), SPACE/BACKSPACE `confetti()` `uBomb` (`BOMB_SECONDS`
3,4), `uRestore` hebt kurz alles. Von selbst alle `AUTO_EVENT` 16-34 s ein Eimer oder die Kanone; Flüstern `WHISPERS`,
`SILENCE_LINES`. Ampel oben: sieben Punkte, jeder stirbt mit seiner Farbe. Je Pixel höchstens drei Plattenzugriffe (Szene
bilinear, Schliere einfach, totes Bild bilinear), Sprites nur im Hüllrechteck, Nebel nur wo `Mfog` > 0. WLED `greyland`,
`greyland_grey`, `greyland_blackout` (Stille), `greyland_drop`, `greyland_help`, `greyland_splash`; `led_state()`: `flow`, `sat`,
`grey` (7, Rot zuerst), `vivid`, `murk`, `level`, `sparkle`, `burst_t0`, `heart` (nur in der Stille), `phase`. `[scenes.greyland]
heart = [x, y]`, `thief_size`, `thief_y`, `funnel_up`, `funnel_front` (Trichter in Zelle 3/4), `hero_y`.
Crew in Grauland: bis `N_RES` 3 Dorfbewohner `Resident` (Plätze `crew_spots`, Höhe `crew_size`) als `uRes0..2` (x, Fuß y, Höhe,
Zelle) / `uResP0..2` (Sichtbarkeit, Sprung, gebeugt, gespiegelt), Hüllrechteck `uResBox`, aus `uCrewBodyTex` 4 x `uCrewRows` à
256x384; der Shader setzt sie VOR der Farbbehandlung ins Szenenbild (vergrauen mit der Welt, Maske R gibt Farbe zurück).
`_residents_tick`: Regenbogenland = Jubel/Winken im Beat mit Hüpfer (`RES_JUMP`), Dieb da = starr, sterbende Farbe = Zucken,
Grauland = gebeugt, Stille = Silhouette, Rückkehr/Kanone/Gegenschlag = Jubel; weichen dem Dieb aus (`RES_DODGE`), je Welle wechselt
einer. Vermisstenzettel `Poster` (`N_POST` 2, `poster_spots`, `poster_size`): `uPost0..1` (x, y, Höhe, Kopfzelle erschrocken) /
`uPostP0..1` (Sichtbarkeit, Neigung, Seed) aus `uCrewHeadTex`, Foto grau, bei `uKontra` > 0 oder Maske R bunt und lachend (Zelle - 1);
alle `POSTER_EVERY` 8 s ein anderes Mitglied, Rückkehr der Farbe = Zettel fliegen weg (`POSTER_OUT`); Overlay "VERMISST / DIE FARBE
VON / <NAME>". Einblendungen `_crew_say`: "<NAME> IST JETZT GRAU" (Farbe um Farbe), nach dem Einhorn "<NAME> HAT SEINE FARBE WIEDER".
`KITT_GREYLAND_PHASE=0..3` = Startphase, `KITT_GREYLAND_TEST=left,right,up,down,enter,space,drop` löst nach 1,5 s Tasten aus,
`--uniform uKontra=1` / `-1` hält den Gegenschlag fest; Demo = 3,5x schneller und alle 4 s eine Taste.
Test: `python -m visualizers.engine greyland --test-signal --demo`.

## Thema WEIHNACHTEN (`xmas`, ersetzt Tasten 2-7)
Marc, 04.12.: "Wir machen noch das Thema Weihnachten hinterher, weil es so schön war." `themes.toml` `modes = { viz_psychedelic =
"sleighride", blackhole = "bowle", hal = "santa", slots = "xmasslots", campfire = "fireside", error = "krampus" }`, Stimme
`de_DE-thorsten-high` tiefer und langsamer mit Hall (`announce.toml` `[themes.xmas]`, der Weihnachtsmann). Plan, Bildliste und
Prompts: `docs/xmas_plan.md` (derselbe 3D-Animationsfilm-Stil wie das Regenbogenland, damit die Crew in beide Themen passt; roter
Faden: der KRAMPUS will Weihnachten ausknipsen, auf Taste 7 gewinnt er fast). Jede Szene baut auf der Technik einer
Regenbogen-Szene auf (gleiche Bildformate), ist aber eine eigene Datei mit eigenem Shader. Bilder vom Bot nach `assets/xmas/raw/`,
`scripts/xmas_assets.sh` baut daraus die Atlanten unter `assets/xmas/`, den Taxi-Bildsatz `assets/taxi/xmas/` und die Casino-Bögen
`assets/slots/xmas_*.png` (Formate stehen im Skript; fehlt ein Rohbild, bleibt die vorhandene Datei). `needs =
"assets/taxi/xmas/driver.png"`: am Taxistand erst wählbar, wenn das Fahrerbild da ist; über `KITT_THEME=xmas` / `kittctl <modus>`
läuft es schon. Testbilder ohne Bot: `scripts/xmas_placeholders.py` (nutzt `rainbow_placeholders.py`, NICHT committen;
`assets/xmas/*.png` und `assets/slots/xmas_*.png` stehen lokal in `.git/info/exclude`, echte Bilder mit `git add -f`).
Stand 04.12. abends: die 35 Bilder der Runde 1 sind vom Bot da (`assets/xmas/raw/`), die Atlanten, der Taxi-Bildsatz und die
Casino-Bögen sind im Repo, alle Lagen in `visualizer.toml` sind an den echten Bildern eingemessen; das Thema steht damit am
Taxistand zur Wahl. Im Container jede Szene mit Testereignissen durchgespielt, ohne Fehler. Auf dem Pi ist noch nichts davon
gelaufen. Der Bot hielt die Vorgaben oft nicht ein (anderes Raster, Hintergrund nicht schwarz); `scripts/xmas_assets.sh`
bereitet solche Bögen vor dem Schneiden auf: `scripts/xmas_clean.py` (`rider` Gespann vor Nachtblau, `flyers` blaue Kästen auf
Weiß, `costumes` Teile auf Weiß mit Kerze/Schnee, öffnet auch das Loch im Heiligenschein, `santa` Lichter hinter den Köpfen,
`bits` 8x4 mit Kästen -> 8x2, `things` Rentier aus dem Fensterrahmen + Schlitten-Silhouette, `hero` Gespanne aus acht kleinen
Szenen, `badge` scharfes Abzeichen vor unscharfem Zimmer, `black` Rechteck schwärzen = zwei verwachsene Objekte trennen,
`stack`, `driver`) und `scripts/sheet_clean.py pick EIN AUS SPALTEN REIHEN LISTE [MINFLÄCHE NAH KERN c|b]` (alle Objekte
suchen, in Lesereihenfolge nummerieren und die aus LISTE in ein sauberes Raster setzen; LISTE folgt den Namenstabellen der
Szenen, z. B. `bowle.NAMES`, `santa.COSTUME_NAMES`, doppelte Nummern erlaubt). Nachlieferung (Runde 1b + 2, 04.12.
nachts, eingebaut): `taxi_driver` (echtes Fahrerbild, `themes.toml` `eyes` daran gemessen; die Taxi-Figuren kommen weiter aus
Gebäck + Schätzen), `bowle_scene` von oben (`center`/`radius`/`squash` 0.935/`rim`/`depth`/`glut`/`tong` neu gemessen),
`hero_sleigh` 2x4 auf Schwarz (`xmas_clean.py hero` legt die acht Phasen dann nur in eine Reihe) und die fünf Crew-Kostüme.
Kaminzimmer: wer vor dem Fenster sitzt, bekommt das Raumlicht (`crewCov` im Shader,
sonst lief die Fensterkante quer durch die Figuren).
Alle sechs Modi: `[scenes.<modus>]` in `visualizer.toml`, WLED `<modus>` + Ereignisse in `wled.toml`, Labels `modes.toml`,
Aktionen `launcher/actions.py`. Hupe/Effekte `xmas_*` in `sfx_build.py` (`xmas()`, `xmas_attract()`: Schlittenschellen `_jingle`,
Glockenspiel `_glock` mit dem Anfang von Jingle Bells, Schneeglitzer, Peitsche, Kirchenglocke; nur synthetisch, kein Eintrag in
`sfx_fetch.py`).
Crew: `crewlib.load("xmas")` (`visualizers/engine/crew.py`, `lru_cache` je Variante) nimmt die Köpfe des Regenbogenlands und als
Figuren `assets/xmas/crew_body.png` (Weihnachtskostüme: 1 Rentier, 2 Elf, 3 Lebkuchenmann, 4 Schneemann, 5 Nussknacker; gleiche
vier Posen, Spalte 2 sitzt mit Tasse, Spalte 3 fährt von hinten gesehen Rodel), Rohbilder `assets/xmas/raw/crew_<n>_body.png`, Vorlage für den
Bot waren die vorhandenen Kopfbilder, keine Fotos nötig). Die Rohbilder kamen nicht auf Schwarz (Schneeboden, Kerzen, Tannen,
Lichterketten, beim Rentier ein nachtblaues Feld): `scripts/crew_cutout.py ROH ZIEL [--preview BILD]` stellt die vier Figuren je
Bild frei (GrabCut aus OpenCV je Feld: Schwarz/Nachtblau sicher Hintergrund, Feldrand und Schnee unten wahrscheinlich, Feldmitte
sicher Figur; Reste nimmt die Tabelle `HINTS` weg = Rechtecke je Bild und Feld, "b" Hintergrund / "f" Figur, z. B. der schwarze
Zylinder des Schneemanns; `BOUNDS` = eigenes Feld für Figuren, deren Fuß oder Faust ins Nachbarviertel ragt; `--preview` zeigt
das Ergebnis mit Zehntel-Raster zum Nachmessen), danach `scripts/crew_assets.py --bodies <tmp>/crew assets/xmas/crew_body.png`
(beides aus `xmas_assets.sh`). OpenCV (`pip install opencv-python-headless` in die `.venv`) braucht nur das Erzeugen, nicht der
Pi; ohne OpenCV lässt `xmas_assets.sh` den vorhandenen Bogen stehen. Fehlt der Bogen, kommen die Figuren im Einhorn-Strampler (`crew.costume`
"" statt "xmas").
LED: Programm `xmas` (`ledstream._xmas`, alle Szenen außer dem Casino): die Kette ist eine Lichterkette. Grund = zwei Farben der
Palette im Wechsel als Bänder à `XMAS_BAND` 14 LEDs (`XMAS_PAL`: 0 Rot/Grün, 1 Zuckerstange Rot/Weiß, 2 Gold/Bernstein, 3
Eisblau/Weiß, 4 Grün/Gold; `palette` gleitet), darauf alle `XMAS_BULB` 7 LEDs eine Birne (`XMAS_FAIRY` Rot, Grün, Gold, Blau
reihum), jede funkelt in ihrem eigenen Takt; alles wandert von vorne nach hinten mit `flow` + Eigenbewegung + ein halbes Band je
Beat. `led_state()` der Szenen (alles optional): `flow`, `speed`, `level`, `sparkle`, `burst_t0` (Goldstoß von der Mitte; ohne
den Schlüssel beim Drop), `palette`, `inward` (Kessel: Bänder laufen zur Mitte, Mitte glüht), `bands` (8 Pegel: Kugeln des
Weihnachtsmanns, Reihen des Baums), `vivid`, `aurora` (grün-violette Wellen), `snow` (Flocken treiben), `out` (7 Werte: die Kette
ist in sieben Abschnitte geteilt, ein erloschenes Licht macht seinen Abschnitt finster), `dark` (Krampusnacht: eisiges Blauweiß
auf `XMAS_DARK_FLOOR` 0.12, Schneeböen, blinzelnde rote Augenpaare; nie fast aus, Lehre aus Grauland), `candle` (eine Kerze in
der Kettenmitte), `fire` (Kaminzimmer: statt der Bänder warmes Glutlicht über die ganze Kette, vorne heller; die Birnen sind die
Baumlichter mit Stärke `tree`, `night` dämpft den Grund; Tönung `fireside_day|dusk|eve|night` über `STATE_PROFILE`). `event()` in
`xmas`: boost/loop/flame/burp/hoho/drop/eject/tree/help = Goldstoß, gate = weiße Welle, throw = `swallow`, dark/silence/storm =
nichts (kommt aus dem Zustand), kein Drop-Aufheller. Helligkeit in der Simulation (Summe RGB je LED, 784 LEDs): Fahrt 13,
Kessel 19, Kaminzimmer 13, Krampus hell 21 / finster 17 / Stille 10 (Regenbogenrutsche zum Vergleich 13).

### Bescherung (`visualizers/scenes/xmasslots.py`, Taste 5 / Slots)
Dünne Unterklasse der Slotmaschine: drei Walzen, Rahmen `xmas_frame.png`, Automaten `XMAS` (PLÄTZCHENDOSE `xmas_cookies.png`,
WUNSCHZETTEL `xmas_toys.png`, WEIHNACHTSMARKT `xmas_market.png`, Jackpot = goldener Stern), Einsatz in Plätzchen, `uStyle` 5
(Weihnachten): Walzenband aus Tannensamt mit Goldfäden und Schneekristallen, Schneeflocken und Sterne (`rain` Stil 5) bei jedem
Gewinn, Geschenke fallen bei großem, Jackpot = der Schlitten fliegt (`assets/xmas/hero_sleigh_fig.png` 8x1 à 192, der Shader
zählt die acht Galopp-Phasen selbst) mit Sternenschweif im Bogen über die Walzen, Drop = goldene Lichtwelle. Die Bonbon-Zweige im
Shader sind seitdem auf `uStyle` 4 begrenzt (`> 3.5 && < 4.5`). Vierter Automat DIE CREW (`xmasslots.crew_machine()`, nutzt den
Bogen `candy_crew.png` des Regenbogenlands). Test: `python -m visualizers.engine xmasslots --test-signal` (Jackpot erzwingen:
`--uniform uState=2 --uniform uStateT=2.3 --uniform uWin=3 --uniform uWinMask=7`).

### Schlittenfahrt (`visualizers/scenes/sleighride.py`, Taste 2)
Technik der Regenbogenrutsche: die Bahn ist nicht im Bild, der Shader rechnet sie als Pseudo-3D-Strecke (`uCurve`, `uHill`), hier
als blauweißes Spiegeleis mit Kufenspuren, Zuckerstangen-Bande, Schneebanden und einer Lichterkette an beiden Rändern (Birne alle
`BULB_GAP` 2 Einheiten, Lauflicht `uChase` je Beat, spiegelt sich im Eis). Hintergrund = Platte des Winterreichs
`sleigh_realm_0..5.png` (`REALMS`: Name, Zeile, Dunst, Nacht, Eisfarbe, LED-Palette, Polarlicht; fehlende werden übersprungen).
Rentiergespann von hinten `sleigh_rider.png` 4x1 à 512 (`uRider`; rote Nase `uNose` glüht mit dem Bass, Lage `nose`/`nose_size`),
Schnee fliegt der Kamera entgegen (`uSnow`). `Sprite` (Strecke `s`, Querlage `lat`) in `uSpr[0..19]`: Verkehr `sleigh_traffic.png`
8x2 à 192, Bahnrand `sleigh_side.png` 8x2 à 256, `sleigh_items.png` 8x2 à 128 (Reihe 0 Schätze = Zähler GESCHENKE, Reihe 1
Hindernisse), Krampus `krampus_fig.png`, Crew (`KIND_FAN` winkt/jubelt auf der Schneebande alle `FANS_EVERY` 20-45 s,
`KIND_CREWRIDE` = Kumpel auf dem Rodel im Verkehr, Spalte 3). Flieger `sleigh_flyers.png` 8x2 à 192 (`uFly[0..3]`). Autopilot
wie die Rutsche (`_autopilot`, nach `auto_start` 4 s los, LINKS/RECHTS überstimmt 4 s). Schneewolken-Tor alle `realm_every`
70-120 s (`uGateT`, `GATE_LEN` 4,2 s). `EVENTS` alle 30-60 s: SALTO (`uRoll`), KRANZ-TOR (`sleigh_wreath.png`, `uWreathZ`, +5),
GESCHENKEREGEN (`uRainK`, `xmas_bits.png`), STERNSCHNUPPEN (`uStarsK`), POLARLICHT-BOOSTER (`uAurora`, `uBoostK`), SCHNEESTURM
(`uStorm`, `STORM_SECONDS` 9: Sicht weiß, Tempo runter), selten DER KRAMPUS am Bahnrand (dunkles Stück `uDark` = z von/bis aus
`DARK_BEFORE`/`DARK_AFTER`, `uDarkK`, nur Nase und rote Augen `uKrEyes` leuchten, dahinter `uRelight`), DIE CREW STEHT SPALIER.
Drop = Booster + Salto. ENTER = losfahren / Glöckchen-Booster (`uBellK`), SPACE/BACKSPACE = anhalten, OBEN Schneekanone
`uCannonT`, UNTEN Welt steht kopf (`FLIP_SECONDS` 14). WLED `sleighride`, `sleighride_boost|gate|loop|dark|storm`; `led_state()`:
flow, speed, level, sparkle, burst_t0, palette (je Reich), aurora, snow, dark. `KITT_SLEIGH_EVENT=salto|wreath|gifts|stars|boost|
storm|krampus|crew|fans|crewride|gate|cannon|flip|stumble|bells|drop` nach `KITT_SLEIGH_AT` 3 s (Liste: alle 7 s das nächste),
`KITT_SLEIGH_REALM=0..5`. Test: `python -m visualizers.engine sleighride --test-signal --demo`.

### Feuerzangenbowle (`visualizers/scenes/bowle.py`, Taste 3 / Schwarzes Loch)
Technik des Zuckerwattestrudels: Kupferkessel im Bild `bowle_scene.png` (leer), den Inhalt rechnet der Shader (Glühwein dreht
sich, innen schneller, Schaumschlieren, Trichter, Bläschen, Spiegelglanz; `Floater` = Orangenscheiben, Sternanis, Zimtstangen
treiben nach innen), Dampf weht je Beat zur anderen Seite, Glut unter dem Kessel (`glut`) mit dem Bass, quer liegt die Feuerzange
mit Zuckerhut (`tong`). Kessel `[scenes.bowle] center`, `radius`, `squash`, `rim`, `depth`. `Throw` wie im Strudel (`SLOTS` 3,
`THROW_SECONDS` 40-60, `bowle_objects.png` 6x4 à 192): fliegt im Bogen an, platscht (Schwappwelle), wird als Band verrührt.
Füllstand `FILL_START` 0.85 .. `FILL_MAX` 1.0 (+`FILL_PER_OBJECT` 0.035), voll = kocht von selbst über. Sorten `uVariant`
0 GLÜHWEIN, 1 KINDERPUNSCH, 2 EIERPUNSCH (`variant_every` 30-60 s, LED-Palette `VARIANT_PALETTE`). Beat = Ring `uRing0..5` +
Lauflicht der Budenlampen `uStep/uStepPhase/uPattern`, Bass-Schlag = Schwappwelle `uShock0..2`, Drop = Zuckerhut brennt +
Farbsprung + Markt blau `uHallT` + Drehsinn wechselt. LINKS/RECHTS werfen, OBEN Gewürzregen (`xmas_bits.png`), UNTEN Überkochen
(`EJECT_SECONDS` 8: Stau, Druckring, Fontäne, alles kommt wieder hoch), ENTER der Zuckerhut brennt (`FLAME_SECONDS` 7: blaue
Flamme, brennende Tropfen), SPACE/BACKSPACE Nahaufnahme. Automatik `auto_throw` 8-20 s, `auto_spice` 60-120 s, `auto_eject`
150-280 s, `auto_crew` 150-300 s. Crew: jeder vierte Wurf von selbst / dritte von Hand ist ein Crew-Kopf (erschrocken hinein,
lachend wieder hoch), Karussell DIE GANZE CREW (`crew_ride`). WLED `bowle`, `bowle_throw|eject|flame`; `led_state()`: flow, speed,
level, sparkle, burst_t0, inward, palette, vivid. `KITT_BOWLE_EVENT=crew|crewthrow|throw|eject|full|flame|spice|drop|sorte` (Liste:
erstes nach `KITT_BOWLE_AT` 3 s, dann alle 9 s), `KITT_BOWLE_SORTE=0..2`, `KITT_BOWLE_FILL=0..1`, `KITT_BOWLE_SCENE=<pfad>`.
Test: `python -m visualizers.engine bowle --test-signal --demo`.

### Der Weihnachtsmann (`visualizers/scenes/santa.py`, Taste 4 / HAL)
Technik des Einhorns: Werkstatt `santa_scene.png` (leerer roter Sessel), EIN Weihnachtsmann mit 32 Gesten `santa_main.png` 8x4 à
256x288 (`GESTURE_NAMES`) im Rahmen `frame` (`uHeadA/uHeadB/uHeadMix/uHeadPop`), Schultern laufen in den Sessel aus. Beat = Nicken
+ Gestenwechsel (ruhig jeder 4., mittel jeder 2., wild jeder Beat), Bommel schwingt nach (`uPompom`, Lage `pompom`), Lichterkette
oben rückt eine Farbe (`uStep`, `uGarland`), Kerzen flackern (`uCandleA/B`; `candle_wax = false` = nur der Schein); Höhen =
Brillengläser blitzen (`uGlasses`, `glasses`); Energie = Nase glüht (`uNose`); Spektrum = acht Glaskugeln an Fäden (`uBaubles`,
`baubles`, `bauble_gap`, Größe `uBands0/1`); Drop = Kugeln zerspringen (`uPopT`), Lametta und Sterne (`uBurstT`), Mütze auf;
Stille = Geste SCHLÄFT, Raum dunkel (`uAwake`), Kamin glimmt (`uFire`). Knüppel LINKS gütig (Küsschen `uKissT`), RECHTS streng:
das goldene Buch (`uBook`, `book`, `BOOK_SECONDS` 5, leuchtet grün/rot, Urteil aus `VERDICTS`, mit Crew "<NAME>: ARTIG? ..."),
OBEN Jubel, UNTEN müde. ENTER = HO HO HO (`uHohoT`, `HOHO_SECONDS` 6, goldene HO aus dem Mund `mouth`). SPACE / Kippschalter AN =
ZU VIELE PLÄTZCHEN: drei Plätzchen fliegen in den Mund (`uCookie`), übel (`uQueasy`), Schwall Lametta `uBurpT`/`uBurpDir` mit
Teilchen `uGarb0..15` aus `xmas_bits.png`; BACKSPACE = Zoom zurück. Mützen `santa_costumes.png` 8x2 à 256 (`COSTUME_NAMES`,
`COSTUME_KIND` hat/eyes/nose/face -> `mask_fit`/`eyes_fit`/`nose_fit`/`face_fit`, `COSTUME_BEATS` 8-16, `COSTUME_EVERY` 45-90 s).
Crew: jede zweite Mütze ist ein Gesicht ("DER WEIHNACHTSMANN IST HEUTE <NAME>", `uCrewP`/`uCrewQ`, `crew_fit` = Oval zwischen
Mützenrand und Bart), Ereignis WER BIN ICH. WLED `santa`, `santa_mask|burp|hoho`; `led_state()`: flow, level, sparkle, burst_t0,
bands, palette (Rot/Grün; Mütze = Zuckerstange; HO HO HO/Buch = Gold; Schwall = Grün/Gold), candle (Schlaf).
`KITT_SANTA_POSE=n`, `KITT_SANTA_COSTUME=n`, `KITT_SANTA_CREW=<reihe>`, `KITT_SANTA_EVENT=burp|hoho|kiss|book|drop|burst|crew` nach
`KITT_SANTA_AT` 1 s, `KITT_SANTA_ASSETS=<ordner>`. Test: `python -m visualizers.engine santa --test-signal --demo`.

### Kaminzimmer (`visualizers/scenes/fireside.py`, Taste 6 / Lagerfeuer)
Das ruhige Programm. Dasselbe Zimmer in vier deckungsgleichen Lichtstimmungen `fireside_day|dusk|eve|night.png` (Kamin mit Glut
OHNE Flammen, Fenster, Christbaum mit Lichtern AUS, leeres Sofa), `day` 0..4 fließend (NACHMITTAG, DÄMMERUNG, HEILIGABEND, NACHT),
je Stimmung `cycle_minutes` 3, nach `DAY_HOLD` 0.45 weiche Überblendung (`uDayA/uDayB/uDayMix`). Der Shader zeichnet: Kaminfeuer
in der Öffnung `fire` (`uFireK`, Stufe folgt der Energie träge, Stille = nur Glut `ember`, Funkenstoß `uBurst`), Feuerschein im
Raum, Lichterkette am Baum `tree` (acht Reihen = `uBands0/1`, vier Farbprogramme, `uTreeK`) mit Stern auf der Spitze, Schnee und
Eisblumen im Fenster `window` (`window_grid`), Kerzen `candles`. Figuren `fireside_things.png` 8x3 à 192 in `uS0..15`/`uSP0..15`:
Geschenke 0-7 unter dem Baum (`gifts`, von selbst alle 40-90 s), Katze 8-11 (`cat` vor dem Kamin bei Stille, `cat_tree` bei
Musik), Eisenbahn 12-14 auf `track`, Teller 15 (`plate`), Gäste am Fenster 16-22, nachts zu `SANTA_CHANCE` 0.6 der Weihnachtsmann
23 aus dem Kamin (`uSanta`, legt ein Geschenk ab, isst ein Plätzchen). Sofa `sofa`/`front`: Crew sitzt (`uC0..2`/`uCP0..2`,
Körperbogen Spalte 2, `crew_seats`, `crew_size`), wippt im Beat, wechselt alle 60-150 s, jubelt beim Drop. LINKS/RECHTS Windböe,
OBEN Geschenk dazu, UNTEN Eisenbahn schnelle Runde, ENTER der Baum geht an (nochmal = nächstes Farbprogramm; in der Dämmerung nach
`TREE_AUTO_AFTER` von selbst), SPACE/BACKSPACE näher ans Feuer. Drop (höchstens alle 20 s) = Funkenstoß, alle Lichter voll; kein
Blitz. WLED `fireside_day|dusk|eve|night` (Zustand), `fireside_tree`, `fireside_santa`; `led_state()`: fire, tree, bands, night,
snow, level, sparkle, burst_t0. `KITT_FIRESIDE_DAY=0..3`, `KITT_FIRESIDE_EVENT=tree|gift|train|santa|drop|gust|crew|guest|cat|zoom`
(Liste: erstes nach `KITT_FIRESIDE_AT` 3 s, dann alle 3 s), `KITT_FIRESIDE_CAL=1` zeichnet alle Zonen zum Einmessen,
`KITT_FIRESIDE_CANDLES="x,y;x,y"`. Test: `python -m visualizers.engine fireside --test-signal --demo`.

### Krampusnacht (`visualizers/scenes/krampus.py`, Taste 7 / Systemfehler)
Technik von Grauland, harter Kontrast im Wechsel. Bilder `krampus_scene.png` (Weihnachtsdorf), `krampus_dark.png` (deckungsgleich,
finster), Krampus `krampus_fig.png` 4x2 à 256x384 (0 steht, 1/2 schleicht, 3 greift nach oben, 4 zeigt, 5 beugt sich vor,
6 erschrocken, 7 rennt), Gestalten `krampus_creatures.png` 4x3 à 256, `hero_sleigh.png` 8x1 à 256, `xmas_bits.png`. Phasen in
Wellen (`PHASE_STRETCH`): 0 HEILIGABEND (`uVivid`, Lichterketten `garlands` als Lauflicht, Krampus kommt nach `KRAMPUS_AFTER`,
Lichtfunken ziehen in seinen Korb `uBasket`/`uSuck`), 1 LICHT UM LICHT (sieben Kerzen oben `candles_y`, jede über ihrem Streifen;
er löscht sie im Zickzack `order` -> `uOut0/uOut1`, der Streifen fällt ins dunkle Bild; "DIE DRITTE KERZE IST AUS"), 2 KRAMPUSNACHT
(`uNight`: Schneesturm, rote Augenpaare, Ketten `uChains` rasseln zum Bass `uRattle`, bis vier Gestalten), 3 STILLE NACHT
(`uSilence`, nur die eine Kerze `uCandle` an `candle`), dann Lichtwelle `uReturn` von der Kerze. Gegenschlag `uKontra` (jeder 8.
Beat, bei viel Energie jeder 4.): im Dunkeln blitzt der Lichterglanz, im Hellen zuckt die Finsternis. Drop = alle Lichter an, der
Krampus rennt. LINKS/RECHTS Laterne (warmer Fleck, bis vier), OBEN alle Glocken (`tower`), UNTEN Decke über den Kopf, ENTER der
Schlitten kommt (Lichtspur, `sleigh_y`), SPACE/BACKSPACE Wunderkerzen; von selbst `AUTO_EVENT`. Crew: drei Dorfbewohner
(`Resident`, `crew_spots`; jubeln, erstarren, ducken sich, Silhouette) und DIE LISTE DES KRAMPUS (`Poster`, `list_spots`: "WAR
NICHT ARTIG / <NAME>", alle `LIST_EVERY` s ein anderer; "<NAME> STEHT AUF DER LISTE", nach dem Schlitten "<NAME> WAR DOCH ARTIG").
WLED `krampus`, `krampus_dark|silence|drop|help|lantern`; `led_state()`: flow, palette 2, out (7), vivid, dark, level (nie unter
0.5), sparkle, burst_t0, candle, snow, phase. `KITT_KRAMPUS_PHASE=0..3`, `KITT_KRAMPUS_TEST=left,right,up,down,enter,space,drop`
nach `KITT_KRAMPUS_AT` 1,5 s, `--uniform uKontra=1` / `-1`. Test: `python -m visualizers.engine krampus --test-signal --demo`.

## Navigationscomputer (`visualizers/scenes/navcomputer.py`)
ENTER = Flug starten, Flug endet NUR per Kippschalter (SPACE oder BACKSPACE im Flug = Ankunft), nie von selbst
(Demo: cruise_seconds). Ereignisse alle 30–60 s (`EVENTS`): Asteroidenfeld, Farbnebel, Sonne, Wurmloch,
Raumstation, Kometenschauer; Shader-Uniforms uEvent/uEventT/uEventLen/uEventWarn/uImpact/uFlash/uShield.

## LED-Buttonboard (`launcher/wled.py`, `config/wled.toml`)
Profil je Modus `[modes.<modus>]` (bri, fx, col, col2, col3, sx, ix, pal); Ereignis-Profile `hal_astronaut`,
`hal_alien`, `hal_both`, `slots_win`, `slots_jackpot`, `blackhole_throw`, `blackhole_eject` schicken die Modi selbst
über `wled.apply_mode_async()`. Home nimmt die Themenfarbe (WLED und PXN-Tasten, schon beim Blättern am Taxistand). Test: `scripts/wledctl.py set --col R,G,B --fx N`.
Live zur Musik (`launcher/ledstream.py`, `LedStream`): jede Engine-Szene streamt unter dem Launcher (oder `KITT_LEDS=1`) 25 Bilder/s
per UDP (WLED-Echtzeit DRGB, `[controller] udp_port` 21324, `realtime_timeout` 2 s, LED-Anzahl aus `/json/info` oder `leds`);
`__main__.py` ruft je Bild `leds.update(now, f, ctrl.led_state())` (nur wenn `led_state` aufrufbar ist). Bildschirmfarbe: alle 4 Bilder
`renderer.screen_pixels()` (Blit des fertigen Bilds in einen 32x18-FBO, `glReadPixels` nur davon) -> `leds.set_screen(px)`:
Hauptfarbe = satt gewichteter Mittelwert (`_saturate` 1.4), Akzent = zweite Farbe im Bild (Farbton > 50 Grad entfernt) oder Farbton
+50 Grad; `update()` führt `scr_col`/`scr_acc` mit ~1 s nach, `_base_col()` nimmt sie vor dem Profil (Tönung geht vor; `error` und
`slots` behalten feste Farben, `glitch` nimmt sie als `c_red`/`c_green`). Beat-Schritt `step_s` (Beats weich eingerastet, ~0,3 s)
und `bar_lift` (die 1 im Takt): Sternenflug = Farbfeld (zwei lange Wellen in Haupt- und Akzentfarbe, treiben kaum) + wenige
langsame Sterne, alles rückt je Beat ein Sechzehntel nach hinten; Strudel-Punkte rucken je Beat zur Mitte; Atem-Wolken rücken
je Beat; Wellen 2,2-2,8 s, Kometen selten (0,35/s). Grundprogramm je
Szene `SCENE_BASE` (sonst nach fx des Profils: Feuer 45/66/42, Scanner 40, Rainbow 9/94, sonst `_music` Pegelmesser), alle ruhig,
Stroboskop nur als Special: `timejump` (`timejump.led_state()`: `dist`, `mph`, `driving`, `jump_t0`): farbreduziert, Grund aus
Farbfronten nur nahe der Bildschirmfarbe (±20 Grad, alle 12-20 s, 0,02-0,04 Kette/s, gedämpft 16-28 %), darüber Markierungen
(alle `TJ_DASH` 36 LEDs ein Strich, Versatz = `dist` x `TJ_K` 30) in einer Farbe, die mit der Strecke nach hinten ziehen; ab 60 MPH
werden sie bis 88 zu Streifen (Zeitkreise laden); `timejump_jump` -> `boost_until` 3 s: weich auslaufender Schub (Fronten bis 5x,
Striche 3x und länger, Elektroblau, wenige Kometen), kein Blitz, kein Flackern; `timejump_start` beschleunigt nicht. `drive` (neonrace, `neonrace.led_state()`: `dist`,
`speed`, `driving`, `nitro`, `honk_t0`, `near_t0`, `district_t0`/`district_len`, `police_t0`/`police_len`, `light` = Lichtmenge
des Stadtteils 0..1 aus dem Bild, `neonrace.district_light`): Straße, Versatz = `dist` x `DRIVE_K` 18 LEDs (ruhig, ~11 LEDs/s bei
Reisetempo), Laternen alle `LAMP_EVERY` 34 LEDs mit Lichtkegel (bei Nitro Streifen nach vorne), Neonschilder in einer Straßenkarte
(`drv["sign"]`, Länge 2x Kette, zwei Plätze je Laternenabstand, je Schild `rank`) in Haupt-/Akzentfarbe/Bernstein, sichtbar wenn
`rank` < Dichte 0.33 + 0.62 x `light` (gleitet ~3 s): dunkle Viertel ~27 % der LEDs deutlich an, helle bis ~66 %; Grundglimmen
7-20 % Bildschirmfarbe (mit `light`); Farbton +0,06 alle 8 Beats (weich), sanftes Flackern; darüber die Felder aus `_duel` (hell,
hier nur jeden `DUEL_EVERY` 4. Beat um `DUEL_STEP` 5 LEDs, gleitend ~0,6 s); Hupe zwei sanfte Aufheller, Beinahe-Treffer weißer
Streifen 1,6 s, Viertelwechsel Lichtwand von vorne nach hinten über `district_len`, Polizeidrohnen rot-blauer Blinker (1,6 Hz) alle
9 s in 7 s von hinten nach vorne; `event()` ignoriert in `drive` alle `neonrace_*`-Profile. `duel`: zwei Felder à `DUEL_W` 10 LEDs in Bildschirm-Haupt- und Akzentfarbe (voll ausgesteuert, Akzent gedreht, wenn zu
ähnlich), je `DUEL_EVERY` Beats `DUEL_STEP` LEDs weiter (gleitend, Schub = doppelt), Modi in `duel["mode"]`: `free` (Richtung je Beat zu 28 %
gewechselt, 12-24 Beats), `lock` Gleichschritt 6-12 Beats, `meet` aufeinander zu -> `merged`: übereinander in dritter Farbe (Farbton
weit weg von beiden), 2-5 Beats als eines weiter, dann teilen (3 Beats auseinander); Kreuzen = Überlappung dritte Farbe; Rest 3 %
Glimmen. `stars` (navcomputer, planets, splash): wenige Sterne ziehen von vorne nach
hinten, Tempo mit der Energie, Beat hebt sie kurz; alle 12-22 s (erster nach 6-12 s, nicht im Wurmloch) `planet` (weiche Kugel zieht vorbei und füllt im Vorbeiflug
kurz alles in ihrer Farbe); `navcomputer.led_state()` liefert `flying` und das laufende Ereignis: KOMETENSCHAUER = `comet`-Läufer,
ASTEROIDENFELD = graue Brocken schneller, WURMLOCH/SONNE/NEBEL = Tönung. `fire` (campfire, `led_state` level/blue): warmweißes
Fackellicht (255,125,30; auf LEDs wirkt erst das warmweiß), träges Glimmen je LED (`embers`), Wabern `gust`, Helligkeit mit der Feuerstufe, blau nur bei `blue` > 0 aus `led_state` (Kristall; `campfire_big`/`campfire_blue` setzen in `fire` keine blaue Tönung). `vortex` (blackhole, core, flux, pond): Punkte driften von beiden Enden zur Mitte, Mitte glimmt
mit dem Bass. `breathe` (taxi): langsames Atmen + zwei wandernde Wolken. `clockwork` (clocktower,
`clocktower.led_state()`: `clock_k` 0 = 21:00 .. 1 = 22:04, läuft nach dem Blitz zurück, `act`, `storm`, `final`, `crazy`,
`stopped`/`rewind`, `strike_age` (seit dem Blitz), `sec`, `sheet`, `far`, `spark_age`, `car`/`car_wait`, `doc`, `dance`, `wins`
= je Fenster Lage, Farbe, Stufe, `min_turns`/`sec_turns` = Minuten-/Sekundenzeiger fortlaufend gezählt, rückwärts = weniger): Gewitterblau mit Regenschimmer (im Gewitter mehr),
Laternen alle `CW_LAMP` 48 LEDs, goldener Zeitbalken wächst von vorne nach hinten bis 22:04 (heller Kopf, beim Rücklauf grün),
Sekundenzeiger orangeroter Punkt (tickt mit der Szene), Wetterleuchten/ferne Blitze an ihrer Bildposition, Countdown = Funken am
Balkenende + vorne blau flackernde Zeitkreise, 22:04 = Blitz über die Kette, Feuerspur der Zeitmaschine von vorne nach hinten
(4 s), 10 s blau-weißes Flackern bei gedimmtem Balken; Fensterlichter = weiche Lichtpunkte in ihrer Farbe, zweimal über die Kette verteilt, laufen
mit den Zeigern (Versatz = `min_turns` / `CW_TURN` 1,25 + `sec_turns` x `CW_SEC` 0,15 Ketten): Uhr vorwärts = nach hinten (je
Sekundenschlag ein Ruck), verrückt = rasen vor und zurück, Uhr steht = stehen, Rücklauf = nach vorne; Uhr spielt verrückt = Balken
flackert + Funken über die Kette; Professor = warmweißes Wischen, Tanzabend = Girlanden in `CW_WIN`; `event()` ignoriert `clocktower*`-Profile, kein Drop-Aufheller. `square` (Marktplatz): viel an und ruhig, ganze Kette im
Laternenlicht der Epoche (Tönung `square_<Jahr>`, `_no_white`) auf 55-70 %, Laternenkegel ~alle 60 LEDs atmen 8-12 s, zwei fast
stehende Wolken in der Zweitfarbe; `event()`: `square_lightning` (ENTER) = sanfte Lichtwelle, `square_blackout` = 14 s auf 45 %
gedämpft (`sq_dim_until`), nur `square_jump` blitzt (Special lightning). `heart` (hearttree): vorne hell, hinten dunkler
(`grad` 0.5 -> 0.16), Farbton der Jahreszeit (Tönung, `_no_white` + Interpolation auf dem Farbkreis zur Zweitfarbe, kein Grau),
Herzschlag auf jedem zweiten Beat (ohne Musik 64/min) als Doppelschlag (Stärke 1 und 0,55 nach 0,28 s): Welle läuft mit
0,55 Kette/s nach hinten und klingt ab, vorne zieht sich das Herz zusammen; `hearttree_beat` (ENTER) = großer Schlag. Aderfluss
alle 30-60 s und bei `hearttree_roots`: Strom mit Teilchen läuft in ~10 s von vorne nach hinten. Ruhige Programme (heart, trip,
forest) bekommen beim Drop keinen Aufheller. `forest` (woodeye, `woodeye.led_state()`: `kaleido`, `step`/`pattern` des
Myzel-Lauflichts, `bands`, `phase`/`phase_age` der 8 Frösche, `blink` (Lid), `iris` (Farbe aus `_iris_colors()`, 7 s nach dem
Drop), `spore_t0`, `owl`/`owl_t`, `wave_t0` (Zwerg winkt), `chorus_t0`, `awake`): tiefes Grün `FOREST_DEEP` mit treibenden
Moosflecken, türkiser Nebel `FOREST_TURQ` in breiten Schwaden als Myzel: Zonen à 48 LEDs (`zone` 0-3) leuchten nach
`_myc_active(step, pattern)` (0 läuft, 1 Wechsel, 2 Spiegel, 3 alle außer), weich 0,18 s, Nebel nach dem Drop in der Irisfarbe;
Seerosen 8 x 4 über die Kette (gelbgrün `FOREST_PAD` mit Band, leer `FOREST_LILY`), Hüpfer = Punkt springt 3 LEDs zur Seite,
Auf-/Abtauchen = Wellenring, Froschchor = Welle; Glühwürmchen (`FOREST_FLY`, Rate mit den Höhen), Sporenwolke von der Mitte
(gedeckelt), Eule als heller Schatten, winkender Zwerg = warmes Zwinkern, Lid = Kette dunkelt von beiden Enden; Punkte über
`_blob()` nur im Umkreis (~0,5 ms/Bild); nie aus; Kaleidoskop (Knüppel unten): feste Regenbogenfolge sechsmal
über die Kette, läuft nur vor/zurück mit wechselndem Tempo (Summe dreier Sinus, ±0,11 Kette/s, mit Bass schneller). `trip` (Waldtresen,
`led_state` intensity): Farbfeld aus zwei Sinuswellen mit langsam wandernden Wellenlängen (`k1` 1,4-3,8, `k2` 2,8-6,8 je Kette,
Blasen teilen/vereinen sich), verbogen von `warp`; Grundton = Bildschirmfarbe (`_base_col`), gefächert um ±0,24 Farbkreis;
Akzentbänder (`k_acc` 16-26 je Kette, ~7 LEDs, Breite atmet) abwechselnd Bildschirm-Akzent und Gegenfarbe der Hauptfarbe;
dunkelgrüne Täler `TRIP_DG` (~30 %), nie aus (Boden 35 % Dunkelgrün); Beat = Phasenschritt 0.012 weich (~1 s), Drop = Farbton
+0,06-0,14 über ~4 s; am Tresen (intensity 0) mehr Dunkelgrün (55 %), Akzente bleiben. `panels` (oracle,
`oracle.led_state()`: `cols` = Farben der acht Tafel-Glyphen aus `_panel_colors()` (Atlaszellen 16-23, hellste 20 %, Grauanteil
raus), `lvl` = `panel_lvl` mit Nachglühen): LED i zeigt Tafel i % 8, also Rot, Orange, Gelb, Grün, Türkis, Blau, Violett, Magenta
je ein Ansteuerpunkt, an solange die Tafel an ist (Beat-Muster der Szene), aus 4 %; Stille = alle leise atmend. Dazu aus
`led_state`: Scanner (`scan_t0`/`scan_len`) = grüner Streifen (75,255,205) mit Schweif und Funken einmal von vorne nach hinten;
Datenexplosion (`burst_t0`) = Ring von der Mitte zu beiden Enden in ~2 s plus 14 bunte Datenblöcke; Maske (`mask_k`, `mask_t0`):
beim Aufsetzen 2,5 s Farbwirbel (Farben rücken alle 0,08 s, alles an, pumpt), solange sie sitzt rücken die Farben je Beat einen
Platz (`panelled["rot"]`, An/Aus der Tafeln bleibt am Platz).
`city` (rooftop, `rooftop.led_state()`: `state` = laufender Lichtzustand 0-6 + `mix`, `weather`, Zeitpunkte `blackout_t0`,
`emp_t0`/`emp_seed`, `lightning_t0`, `fire_t0`): Fensterfront `_city_setup()` (Fenster 2-4 LEDs, Lücke 1-2, Häuser alle 4-9 Fenster
mit 3-6 Lücke; `CITY_PAL` Magenta/Cyan/Bernstein/Violett), ~40 % an, je Beat kippen 1,5-4,5 % der Fenster. Zustände: 1 Notstrom
(5 % Fenster warm flackernd, rote Flugwarnlichter), 2 rot + Drehlicht hin und her, 3 giftgrün mit Röhrenflackern, 4 Gold, 85 % an,
alle 4 Beats brennt ein Haus durch, 5 Fenster aus + 4 Reklamen à 15-20 LEDs mit Lauflicht (Muster je Beat), 6 blau-weiß; Wetter:
Regen-Schimmer, Nebel weich/blass, Säure grüner Stich, Asche glühende Punkte. Stromausfall (`blackout_t0`, 14 s): 0-0,8 s Fenster in
schneller Welle aus, bis 4,5 s die ganze Kette schwarz (`bo_black`, auch Regen, Autos, Warnlichter), dann kommen die Häuser in
zufälliger Folge (`bo_order`) bis 9 s zurück, knallbunt (je Haus `bo_hue`, +0,09 je Beat, 85 % der Fenster an), ab 12,5 s gleitet
es zurück in die normale Stadt; kein Notstrom dabei (nur im Lichtzustand 1); EMP als Welle vom Punkt aus, Fenster kommen einzeln zurück; Blitz nur beim Zustand 6 (höchstens alle 8 s) oder beim
Drop (höchstens alle 30 s); `event()` ignoriert in `city` lightning/blackout/fireworks-Profile (Feuerwerk kommt aus `fire_t0`).
Specials: fliegendes Auto alle 25-50 s (Scheinwerfer + Rücklichter), Polizeidrohne alle 60-120 s (rot/blau). `glitch` (blackice, paradox, overdose): das Störprogramm `_error` in den
Themenfarben (`c_red`/`c_green` aus col/col2) mit eigenem 40-s-Phasenzyklus. `error` = Systemfehler (oben beschrieben). `slots` (`slots.py` `led_state`, alle vier Automaten): Casino-Lauflicht `_slots` als Basis:
ein Ansteuerpunkt an, der nächste aus, konstant hell, `ch_step` springt hart je Beat (ohne Beats alle 0,6 s) um einen Punkt (an <-> aus),
Farbe `chase_ci` (0 Farbe A, 1 Farbe B, 2 Farbe A mit Farbton + `chase_hue`; `colors` aus `slots_themes.py`, `_saturate` 1.5, kein Weiß)
wechselt alle 8 Beats zu 50 % auf dem Beat und bei jedem Drop (`is_drop` aus `last_drop`). Specials nur beim Drop (je 50 %) und Gewinn:
Markise (`mq_mode` 0 bis `mq_marq_until`, Drop 6-12 s, Gewinn 2 = 4 s, >= 3 = 7 s, Überblendung `mq_mix` 0,8 s): Blöcke (`block` 3
Ansteuerpunkte) Farbe A hell / Farbe A gedimmt (0,35) / Farbe B hell, rückt einen Block je Beat (`mq_target`/`mq_pos_s`, weich eingerastet;
Drehen = 4 Blöcke/s), Richtung `mq_dir` kehrt alle 16 Beats, bei kräftigem Bass, alle 6-14 s und beim Drop um, Farben rücken alle 4
Beats (`mq_rot`), `mq_pos` modulo 6 Blöcke; oder Läufer (`sp_launch`): `runner` (ein Punkt läuft durch, zieht der Beat an, überholt ein
zweiter in der Akzentfarbe mit 1,9x), `cross` (zwei Läufer kreuzen sich), Lauflicht derweil 60 %. Gewinn 1 = zweimal Gold, 2 = weißer
Lauf von vorne + Markise schnell, >= 3 = Gold/Weiß-Strobo 3 s + Funkeln (Glanzlichter = aufgehellte Farbe A). Special
Zellteilung `_cell_special` (`cell`, alle 45-90 s, erstes nach 25-45 s, nur im Lauflicht ohne Gewinn/Drehen/Läufer): ein Punkt
in Gegenfarbe (Farbton + 1/3, 1/2 oder 2/3) in einer leeren LED, je Lauflicht-Schritt eine LED weiter (bleibt so in den leeren),
`CELL_PHASES` 15/15/12 s: nach der ersten teilt jeder Punkt sich links/rechts, nach der zweiten nochmal, dann `back`: alle laufen
ihren Weg aus `hist` Schritt für Schritt zurück, treffen sich an den Teilungsstellen und verschwinden am Start (~85 s). Specials
(`_add`/`_apply_specials`, max. 4 gleichzeitig) aus den Ereignis-Profilen der Szenen (`wled.apply_mode_async` -> `event()`):
*throw* = `swallow` (Punkt zur Mitte, Aufleuchten), *eject/emp/overload/discharge* = `burst` (Druckwelle von der Mitte),
*lightning/strike/storm* = `lightning` (zwei Blitze, Grollen), *fireworks* = Blüten, *blackout* = aus und zögernd zurück,
*log* = `sparks`, *blue* = Tönung 30 s, *jump* = Schub + Blitz, *start/nitro* = Schub + Welle, `horn` = `blink2`, `fx` = Welle in
col3, sonst `wave` in der Profilfarbe; Zustandsprofile `STATE_PROFILE` (rooftop_rain|fog|acid|ash, hearttree_<Jahreszeit>,
square_<Jahr>, campfire_big) setzen die Grundfarbe (`tint`), das Modusprofil selbst setzt sie zurück. Drop = weicher Aufheller
(0.55, höchstens alle 12 s).
Gesamtdämpfung `[controller] dim` 0.7 für HTTP-Profile (`payload_for`) und Stream. Die Helligkeit je Modus steht allein im Profil-bri
(Stream nimmt denselben Wert): Standard 1/4 des ursprünglichen Werts, HAL 107, Casino 1/4. HAL 3000 streamt über `kitt/ui/persona.py`
(gleiche Schleife wie die Engine, `kitt/hal/app.py` `led_state` -> Programm `hal`): 8 Paare dunkel-/hellroter Felder
(`hal_phase`, blockig) ziehen immer von vorne nach hinten (0,035-0,085 Kette/s), Bass hebt die hellen; 25 % dunkler
(`bri *= 0.75`, Profil bri 142), alle 40-90 s ein einzelnes Feld (`field`, ~14 LEDs, heller), das im Beat-Schritt (1/95 je Beat,
12 % Rückschritte, ohne Beats alle 0,55 s) in rund einer Minute von einem Ende zum anderen wandert.
`payload_for` setzt immer `pal` (Profil, sonst 3 mit col2 / 2 ohne: sonst bleibt die letzte Palette, z. B. Regenbogen, und viele
Effekte malen damit), Segment 0 über die ganze Kette (`led_count()` aus `/json/info` oder `[controller].leds`), `pl = -1`
(Playlist aus), `lor = 0` (Live-Override aus), Nachtlicht aus; beim ersten Senden je Prozess löscht `_cleanup_segments()`
Segmente mit id > 0. Systemfehler-Profil und LED-Programm sind rein rot. Diagnose auf dem Pi: `scripts/wled_check.py`
(Info, Segmente, Playlist, lor, drei Tests: rot gedimmt/voll per HTTP, rot per UDP, danach `live`-Status). LED-Anzahl in WLED
setzen: `scripts/wled_setup.py --leds 784 --apply` (`/json/cfg` `hw.led.ins[0].len`; `--maxpwr` Strombegrenzung): LEDs hinter der
eingestellten Anzahl bekommen nie Daten und bleiben bunt an. Ketten über 490 LEDs streamt `LedStream._send` als DNRGB-Pakete
(Typ 4, Startindex, 489 je Paket); Ausfallrate im Fehlerprogramm gilt je 30 LEDs (`poisson`).

## Schwarzes Loch (`visualizers/scenes/blackhole.py`)
D-Pad LINKS/RECHTS = Planet aus `config/planets.toml` von dieser Seite ins Loch werfen (wird über ~1 Minute zum
Band gestreckt, wogt zur Musik). OBEN = Asteroidenschwarm (Perlenkette). UNTEN = Umkehrung (Loch spuckt aus:
Blitz, Druckwelle, Trümmer, Scheibe rückwärts, alles fliegt zurück, 8 s). ENTER = Jet, SPACE = Nahaufnahme,
BACKSPACE = zurück.

## HAL 3000 Hintergrund (`kitt/hal/motion.py`)
Korridor bewegt sich nur über `uDrift` (langsam, Richtung ±1, Wechsel beim Drop), nicht über die Zeit.
`uVariant` 0–4 Zellenmuster, `uAccent` hüpfende Einzelzelle, `uWash` Farbwelle, Beat-Zähler `uStep` 0–3 /
`uStepPhase` mit Lauflicht-Muster `uPattern` 0–5 (wechseln bei Drops und alle 25–45 s). Test:
`KITT_HAL_VARIANT=n python -m kitt.hal --demo` (Demo nutzt das Testsignal als Musik).
Figuren (`kitt/hal/figures.py`, Atlas `assets/hal/figures.png`): D-Pad LINKS Astronaut, RECHTS Alien, OBEN beide,
UNTEN HAL-Konsole; Test `KITT_HAL_FIGURE=1..3`. PersonaUI liefert Bilder über `images()` an den Renderer.

## Planeten-Visualizer (`visualizers/scenes/planets.py`)
Sternenhimmel mit Warp-Flug-Modus.

| Taste | Wirkung |
|---|---|
| SPACE / ENTER | Warp-Flug starten |
| BACKSPACE | Warp-Flug stoppen (zurück zu Drift) |
| ESC | Beenden |

## Ansagen und Themenstimmen (`kitt/announce.py`, `config/announce.toml`)
`[lines]` Standardsätze je Gruppe (Modusname, boot, home, theme). `[themes.<name>]` `voice`, `tts` (Overrides, u. a. `echo_ms`
Hall in `PiperTTS`), `[themes.<name>.lines]`. Build rendert je Thema mit eigener Stimme alle Gruppen (`<thema>__<gruppe>_<hash>.wav`),
lädt fehlende Stimmen per `piper.download_voices` nach. `play(group, target, theme=None)` nimmt das gewählte Thema.
Launcher: `switch()` gibt den effektiven Modus zurück, `announce(eff)`; Taxistand spielt `theme` beim Bestätigen.
Je hörbare Gruppe 6-8 Sätze; `_pick()` meidet die zuletzt gespielten (gut die Hälfte der Auswahl, `logs/announce_recent.json`,
Schlüssel `<thema|standard>:<gruppe>`). Build rendert Standardsätze nicht in der Themenstimme, wenn das Thema den Modus ersetzt
(`_replaced_modes()` aus themes.toml). Lautstärke aller Sprecher: `[volume].voice_gain` 0.35 in settings.toml.
Abspielen über `kitt/wavplay.py` (`popen(path, vol, target)`, auch `launcher/sfx.py`): die Lautstärke wird in eine Kopie der
WAV-Datei gerechnet (`/dev/shm/kitt-wav-<uid>/`, nach 2 min gelöscht). Bis 04.12. ging sie als `pw-play -P media.volume=...`
an das Abspielprogramm, das die Eigenschaft nicht kennt: alle Ansagen und Klänge liefen voll, `voice_gain`, `announce.toml`
`volume` und der Knopf wirkten nur auf die live gesprochenen Sätze (HAL, KITT, BIBO). `announce.toml` `volume` steht seitdem
auf 1.0 (Ansagen so laut wie HAL: `voice_gain` x Knopf).
`[themes.spacetaxi]` hat nur `tts` = die HAL-3000-Werte aus `kitt/hal/app.py` `prepare_cfg` (pitch 1.0, length 1.15, robot 35 Hz,
mix 0.25, ohne Bits, Kamm 3 ms): das Space-Programm sagt die Standardsätze mit HALs Stimme an; fehlen die Dateien noch, spielt
`play()` die Standardstimme. KITT (Taste 10) und BIBO behalten ihre eigene Stimme (`kitt.toml` `[tts]`).

## Musik vom Handy (`scripts/setup_cast.sh`)
Spotify Connect (`kitt-spotify`, librespot/raspotify, Premium nötig) und AirPlay (`kitt-airplay`, shairport-sync) als
`systemd --user`-Dienste über PipeWire auf den Standard-Sink; Systemdienste der Pakete werden abgeschaltet (kein
PipeWire-Zugriff). Kein Chromecast möglich. Android ohne AirPlay: `scripts/setup_bluetooth.sh`. Titel: `logs/now_playing.txt`
(`scripts/spotify_event.sh` via `--onevent`). Status: `scripts/setup_cast.sh --status`.

## Miracast: verworfen (2026-11-02)
Bild drahtlos an den Dongle "HD Wireless Screen Mirroring" wurde nach sieben Testläufen aufgegeben: der eingebaute Chip des Pi 5
schafft Wi-Fi Direct nicht neben dem 5-GHz-Heim-WLAN (Verhandlung einmal ok, Gruppe scheitert am Treiber, danach keine Antwort
mehr). Der Bildschirm hängt per HDMI-Kabel. Der Sender (`scripts/miracast.py`, `setup_miracast.sh`, `systemd/kitt-miracast.service`,
`[miracast]` in settings.toml) ist aus dem Repo entfernt (Commit davor: 99f529f). Lehre: Wi-Fi-Direct-Suche und ein
Miracast-Dongle in der Nähe funken auf 2,4 GHz und stören die Bluetooth-Musik an die Soundboks (gleicher Chip, gleiche Antenne);
der Discord-Bot hatte dabei eigenmächtig `gnome-network-displays` (mit Autostart), Portale, ~100 Entwicklungspakete, eine
Sudo-Regel und eigene PipeWire/WirePlumber-Dateien angelegt. Regel für den Bot: nur Befehle ausführen, nichts installieren oder
ändern ohne Freigabe. Bluetooth-Sollzustand: `scripts/setup_bluetooth.sh` (51-kitt-bluetooth.conf) + `scripts/bt_a2dp_lock.sh`.
Diagnose ohne Abtippen: `scripts/bt_diag.sh` sammelt Pakete/apt-Historie, Firmware, dmesg, "continuation frame"-Zähler je Boot,
hciconfig/bluetoothctl, config.txt, WLAN, PipeWire/WirePlumber-Dateien, wpctl, Dienste/Autostart in `diag/bt_diag_<zeit>.txt`
(gitignored) und pusht die Datei als eigenständigen Commit nach `origin/diag` (`commit-tree`, Arbeitsbranch unberührt);
`--no-push` gibt sie nur aus. Auswertung: `git fetch origin diag && git show origin/diag:bt_diag_<zeit>.txt`.
Erste Auswertung (03.11. 00:24): ~13 "Unexpected continuation frame (len 0)" je Sekunde, praktisch jedes empfangene ACL-Paket;
Verbindung reißt alle ~1 min mit "Connection Timeout" (btmon), WirePlumber "error 24" = Transport weg. Der Bot hatte am 02.11. um
19:44/19:48 außer den apt-Paketen auch miraclecast aus dem Quellcode gebaut (Build-Abhängigkeiten gstreamer-dev/readline-dev,
D-Bus-Datei `/etc/dbus-1/system.d/org.freedesktop.miracle.conf`) und um 19:36 die WLAN-Profile angefasst; um 00:02 wurde
PipeWire 1.4.2 rpt3 -> rpt4 aktualisiert (`setup_bluetooth.sh`). `scripts/bt_fix.sh` entfernt miraclecast restlos (`--dry` zeigt nur).
17.11.: Der Bot hatte per Commit b094fd8 einen Miracast-Wächter (`miracast_watch.sh`: gnome-network-displays + `wpa_cli p2p_find`
alle 15 s mit sudo, als Benutzerdienst `kitt-miracast` aus `session_start.sh`) wieder eingebaut; die Skripte und der Aufruf sind
entfernt, `bt_fix.sh` räumt Dienst, Autostart, sudo-Regel und Paket auf dem Pi weg. Miracast bleibt verworfen.

## Neuinstallation (`scripts/install.sh`, `docs/NEUINSTALLATION.md`)
Frisches Raspberry Pi OS Trixie (64-bit, Desktop, Benutzer `maphizi`): `scripts/install.sh [--kitt] [--retropie]
[--tailscale] [--wifi-5ghz] [--all] [--no-upgrade]` ruft in einem Durchlauf apt full-upgrade, `setup_phase2.sh`, Werkzeuge
(mpv, yt-dlp, evtest), uinput-Regel, `setup_bluetooth.sh` + `bt_a2dp_lock.sh`, `setup_cast.sh`, `setup_phase7.sh` +
`announce_build.sh`, optional `setup_phase5/6.sh` (Sprachassistent) und `setup_phase3.sh` (RetroPie), Tailscale aus der
Paketquelle, Klänge/Bild-Cache und `autostart_enable.sh`; Protokoll `logs/install.log`, idempotent (bei Abbruch erneut starten).
Danach von Hand: Neustart, Soundboks koppeln, WLED-Adresse, Spotify/AirPlay am Handy (Liste in der Doku).

## Sitzung und Pi-Leiste (`scripts/session_start.sh`)
Die Cart-Sitzung ist labwc mit eigener Konfiguration (`config/labwc/`), ohne den normalen Pi-Desktop. `session_start.sh`
startet Hintergrund (swaybg), seit 17.11. die Pi-Leiste `wf-panel-pi` (Rückfall `lxpanel`; WLAN-, Bluetooth- und
Lautstärkesymbol) und den Launcher-Dienst. Die Leiste liegt auf dem Desktop oben; Vollbild-Szenen decken sie ab.
Aus: `KITT_NO_PANEL=1` in der Umgebung der Sitzung. Von Hand: `wf-panel-pi &` / `pkill wf-panel-pi`.
Desktop-Modus (`scripts/autostart_desktop.sh`, seit 17.11. der Normalfall am Cart): lightdm meldet im normalen Pi-Desktop
(`rpd-labwc`) an, `~/.config/autostart/kitt-launcher.desktop` ruft `session_start.sh --desktop` (kein eigener Hintergrund,
keine eigene Leiste, nur Umgebung an systemd und `kitt-launcher.service` neu starten). Taste 9 / ESC / `kittctl quit` beendet den
Launcher mit Exit 0, der Dienst bleibt aus (`Restart=on-failure`), der Desktop liegt frei; wieder starten über das
Desktop-Symbol/Menü "KITT-Cart" (`~/.local/share/applications/kitt-cart.desktop`) oder `systemctl --user restart kitt-launcher`.
`autostart_enable.sh` (reine Cart-Sitzung) und `autostart_disable.sh` entfernen den Desktop-Autostart wieder.

## /dev/uinput Berechtigung
udev-Regel in `/etc/udev/rules.d/99-uinput.rules`:
```
KERNEL=="uinput", MODE="0660", GROUP="input"
```
Nötig damit `dpad_remap.py` virtuelle Tastatur-Events injizieren kann.
