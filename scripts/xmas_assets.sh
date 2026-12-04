#!/usr/bin/env bash
# Bildmaterial des Themas WEIHNACHTEN aus assets/xmas/raw/*.png (vom Bot erzeugt, Prompts in docs/xmas_plan.md)
# in die Atlanten unter assets/xmas/, den Taxi-Bildsatz assets/taxi/xmas/ und die Casino-Bögen assets/slots/
# schneiden. Nach neuen Rohbildern erneut ausführen. Braucht scipy (nur zum Erzeugen, nicht auf dem Pi).
# Fehlt ein Rohbild, bleibt die vorhandene Datei (Platzhalter aus scripts/xmas_placeholders.py) stehen.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PY=.venv/bin/python
export PYGAME_HIDE_SUPPORT_PROMPT=1
RAW=assets/xmas/raw
OUT=assets/xmas
mkdir -p "$OUT" assets/taxi/xmas
T="$PY scripts/trip_assets.py"
f() { [ -s "$RAW/$1.png" ] && echo "$RAW/$1.png" || { [ -s "$RAW/$1.webp" ] && echo "$RAW/$1.webp"; } || { [ -s "$RAW/$1.jpg" ] && echo "$RAW/$1.jpg"; }; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
C="$PY scripts/sheet_clean.py"
# plate: Vollbild; einzelne Störzeilen (Naht des Generators) werden vorher aufgefüllt
plate() { s=$(f "$1"); [ -n "$s" ] || { echo "  fehlt: $1"; return; }
  $C line "$s" "$TMP/$1.png" 2>/dev/null | grep -v ': \[\]$' | tail -1; [ -s "$TMP/$1.png" ] && s="$TMP/$1.png"
  $T plate "$OUT/$2" "$s" 2>/dev/null | tail -1; }
cut() { s=$(f "$1"); [ -n "$s" ] && $T cut "$OUT/$2" "$s" $3 $4 $5 $6 $7 $8 2>/dev/null | tail -1 || echo "  fehlt: $1"; }
# slice NAME ZIEL SPALTEN REIHEN ZELLE [REIHEN_IM_ROHBILD]: Rasterlinien/Kästen des Generators vorher entfernen
# (sheet_clean.py), dann schneiden und schwarze Löcher in den Figuren öffnen
slice() { s=$(f "$1"); [ -n "$s" ] || { echo "  fehlt: $1"; return; }
  $C grid "$s" "$TMP/$1.png" $3 ${6:-$4} $4 >/dev/null 2>&1 && [ -s "$TMP/$1.png" ] && s="$TMP/$1.png"
  $T slice "$OUT/$2" "$s" $3 $4 $5 1 2>/dev/null | tail -1; }
# scale NAME ZIEL BREITE HOEHE (ohne Freistellen)
scale() { s=$(f "$1"); [ -n "$s" ] && $PY - "$s" "$2" "$3" "$4" <<'PYEOF' 2>/dev/null || echo "  fehlt: $1"
import sys, pygame
pygame.init()
im = pygame.image.load(sys.argv[1]); im = pygame.transform.smoothscale(im, (int(sys.argv[3]), int(sys.argv[4])))
pygame.image.save(im, sys.argv[2]); print(sys.argv[2], im.get_size())
PYEOF
}
X="$PY scripts/xmas_clean.py"
# pick NAME ZIEL SPALTEN REIHEN ZELLE LISTE [MINFLÄCHE NAH KERN c|b] [VORSTUFE]: der Generator hält das Raster nicht ein
# (7 + 8 statt 8 + 8, drei Reihen statt zwei, doppelte Teile ...). sheet_clean.py pick sucht die Objekte und setzt die
# aus LISTE (Nummern in Lesereihenfolge, so wie die Namenstabellen der Szenen sie erwarten) in ein sauberes Raster;
# VORSTUFE = schon vorbereitetes Bild in $TMP statt des Rohbilds.
pick() { s="${11:-$(f "$1")}"; [ -n "$s" ] && [ -s "$s" ] || { echo "  fehlt: $1"; return; }
  $C pick "$s" "$TMP/$1.pick.png" $3 $4 "$6" ${7:-900} ${8:-0} ${9:-26} ${10:-c} 2>/dev/null | grep Objekte
  [ -s "$TMP/$1.pick.png" ] && $T slice "$OUT/$2" "$TMP/$1.pick.png" $3 $4 $5 1 2>/dev/null | tail -1; }
# pre SCHRITT NAME [ARGUMENTE]: Rohbild, das nicht auf Schwarz kam, mit xmas_clean.py vorbereiten -> $TMP/NAME.pre.png
pre() { s=$(f "$2"); [ -n "$s" ] || { echo "  fehlt: $2"; return 1; }
  $X "$1" "$s" "$TMP/$2.pre.png" "${@:3}" 2>/dev/null | grep -v "^pygame\|^Hello"; [ -s "$TMP/$2.pre.png" ]; }
echo "== Schlittenfahrt =="
for i in 0 1 2 3 4 5; do plate sleigh_realm_$i sleigh_realm_$i.png; done
# Gespann: kam vor Nachtblau mit Schnee -> freistellen, dann ganzer Zellenausschnitt, gleiche Lage in jeder Zelle
pre rider sleigh_rider && $T cut "$OUT/sleigh_rider.png" "$TMP/sleigh_rider.pre.png" 4 1 512 512 0 fillh 2>/dev/null | tail -1
# Verkehr: 7 + 8 Fahrzeuge (Dackelschlitten hängt am Golfcart = Zelle 5 und 6 gleich), Lebkuchenblech und Fuchs berühren sich
pre black sleigh_traffic 189,390,196,700 && pick sleigh_traffic sleigh_traffic.png 8 2 192 0,1,2,3,4,5,5,6,7,8,9,10,11,12,13,14 500 3 26 c "$TMP/sleigh_traffic.pre.png"
# Bahnrand: 8 + 8 in gleichen Spalten (berühren sich teils); ohne Rasterputz, der nähme die dünne Golffahne mit
s=$(f sleigh_side); [ -n "$s" ] && $T slice "$OUT/sleigh_side.png" "$s" 8 2 256 1 2>/dev/null | tail -1 || echo "  fehlt: sleigh_side"
# Schätze (Reihe 0) und Hindernisse: drei Reihen geliefert, die acht Hindernisse der Namenstabelle heraussuchen
pick sleigh_items sleigh_items.png 8 2 128 0,1,2,3,4,5,6,7,8,9,10,11,12,13,18,19 900 3 80
# Flieger: blaue Kästen auf Weiß -> freistellen; brauchbar sind Zeppelin, Engel, Ballon, Papierflieger, Sternschnuppe,
# Mond, Komet, Glocke mit Flügeln, Raketenwichtel und die Gänse
pre flyers sleigh_flyers && pick sleigh_flyers sleigh_flyers.png 8 2 192 0,1,3,5,7,8,9,14,23,10,11,12,3,5,0,1 600 6 26 c "$TMP/sleigh_flyers.pre.png"
cut sleigh_wreath sleigh_wreath.png 1 1 768 768 0 glow  # Alpha aus der Helligkeit: das Loch bleibt frei
# Gebäck: 8x4 mit Rasterlinien und Kästen -> 8x2 auf Schwarz
pre bits xmas_bits && $T slice "$OUT/xmas_bits.png" "$TMP/xmas_bits.pre.png" 8 2 128 1 2>/dev/null | tail -1
echo "== Feuerzangenbowle =="
plate bowle_scene bowle_scene.png
# 24 Wurfobjekte in fünf ungleichen Reihen; LISTE bringt sie in die Reihenfolge von bowle.NAMES
pick bowle_objects bowle_objects.png 6 4 192 0,5,10,12,17,18,1,6,11,13,19,20,2,7,8,14,21,22,3,4,9,15,16,23
echo "== Der Weihnachtsmann =="
plate santa_scene santa_scene.png
# Köpfe: in den unteren Reihen stehen Kerzen/Lichter hinter der Figur -> weg, dann ganzer Zellenausschnitt
pre santa santa_main 8 4 && $T cut "$OUT/santa_main.png" "$TMP/santa_main.pre.png" 8 4 256 288 0 fillh 2>/dev/null | tail -1
# Mützen: 6x4 auf Weiß (teils mit Kerze und Schnee) -> freistellen, die 16 aus santa.COSTUME_NAMES heraussuchen
pre costumes santa_costumes && { $C pick "$TMP/santa_costumes.pre.png" "$TMP/costumes.png" 8 2 0,1,2,3,4,5,10,11,12,13,14,15,16,17,24,25 2>/dev/null | grep Objekte
  $T cut "$OUT/santa_costumes.png" "$TMP/costumes.png" 8 2 256 256 1 soft 2>/dev/null | tail -1; }
echo "== Bescherung (Casino) =="
scale xmas_frame assets/slots/xmas_frame.png 1920 1080
for n in xmas_cookies xmas_toys xmas_market; do              # Rasterlinien raus, dann auf 768x510
  s=$(f $n); [ -n "$s" ] || { echo "  fehlt: $n"; continue; }
  $C grid "$s" "$TMP/$n.png" 3 3 >/dev/null 2>&1 && [ -s "$TMP/$n.png" ] && cp "$TMP/$n.png" "$RAW/.$n.clean.png"
  [ -s "$RAW/.$n.clean.png" ] && scale ".$n.clean" assets/slots/$n.png 768 510 || scale "$n" assets/slots/$n.png 768 510
  rm -f "$RAW/.$n.clean.png"
done
# Schlitten im Galopp: kam als acht kleine Szenen (Dorf, Schnee) -> Gespanne herauslösen, acht Phasen in einer Reihe
if pre hero hero_sleigh; then
  $T slice "$OUT/hero_sleigh.png" "$TMP/hero_sleigh.pre.png" 8 1 256 1 2>/dev/null | tail -1
  $T slice "$OUT/hero_sleigh_fig.png" "$TMP/hero_sleigh.pre.png" 8 1 192 1 2>/dev/null | tail -1   # Figurenbogen des Slot-Shaders
fi
echo "== Kaminzimmer =="
for n in day dusk eve night; do plate fireside_$n fireside_$n.png; done
# Figuren: Rentier aus dem Fensterrahmen, Schlitten am Himmel als Silhouette, Laterne und Rotkehlchen trennen
pre things fireside_things && $X black "$TMP/fireside_things.pre.png" "$TMP/fireside_things.2.png" 517,500,526,768 >/dev/null 2>&1 \
  && pick fireside_things fireside_things.png 8 3 192 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,21,22,23,24 500 3 26 c "$TMP/fireside_things.2.png"
echo "== Krampusnacht =="
plate krampus_scene krampus_scene.png
plate krampus_dark krampus_dark.png
# Krampus: acht Posen, Fußpunkt unten, gleiche Lage in jeder Zelle (Rasterlinien des Generators fallen dabei weg)
s=$(f krampus_fig); if [ -n "$s" ]; then $C pick "$s" "$TMP/krampus_fig.pick.png" 4 2 all 900 8 26 b 2>/dev/null | grep Objekte
  $T cut "$OUT/krampus_fig.png" "$TMP/krampus_fig.pick.png" 4 2 256 384 0 fill 2>/dev/null | tail -1; else echo "  fehlt: krampus_fig"; fi
slice krampus_creatures krampus_creatures.png 4 3 256
echo "== Taxistand =="
# Logo: das Abzeichen kam vor einem unscharfen Zimmer -> nur das scharfe Abzeichen. Figuren: eigener Bogen taxi_sprites,
# sonst Gebäck (16) + Schätze der Schlittenfahrt (8) aus den Bögen oben.
m=$(f taxi_mission); [ -n "$m" ] && $X badge "$m" "$TMP/mission.png" 2>/dev/null | grep -v "^pygame\|^Hello" && m="$TMP/mission.png"
s=$(f taxi_sprites)
if [ -n "$s" ]; then $C grid "$s" "$TMP/taxi_sprites.png" 8 3 >/dev/null 2>&1 && [ -s "$TMP/taxi_sprites.png" ] && s="$TMP/taxi_sprites.png"
elif [ -s "$TMP/xmas_bits.pre.png" ] && [ -s "$TMP/sleigh_items.pick.png" ]; then
  $X stack "$TMP/taxi_sprites.png" "$TMP/xmas_bits.pre.png" "$TMP/sleigh_items.pick.png:0.5" 2>/dev/null | grep -v "^pygame\|^Hello"; s="$TMP/taxi_sprites.png"; fi
[ -n "$m" ] && [ -n "$s" ] && $PY scripts/taxi_sprites.py "$m" "$s" --out assets/taxi/xmas --side 200 2>/dev/null | tail -2 || echo "  fehlt: taxi_mission / taxi_sprites"
# Fahrerbild: fehlt es noch, vorläufig der Weihnachtsmann aus dem Kopfbogen vor seiner Werkstatt (Augen in themes.toml
# sind auf dieses Bild eingemessen; mit dem echten Bild neu messen)
if [ -n "$(f taxi_driver)" ]; then scale taxi_driver assets/taxi/xmas/driver.png 1024 1024
elif [ -s "$OUT/santa_scene.png" ] && [ -s "$OUT/santa_main.png" ]; then
  SDL_VIDEODRIVER=dummy $X driver "$OUT/santa_scene.png" "$OUT/santa_main.png" assets/taxi/xmas/driver.png 2>/dev/null | grep -v "^pygame\|^Hello"; fi
echo "== Die Crew im Weihnachtskostüm (Runde 2) =="
# Die Kostümbilder kamen nicht auf Schwarz (Schneeboden, Kerzen, Tannen): scripts/crew_cutout.py stellt sie frei
# (braucht OpenCV, nur zum Erzeugen). Ohne OpenCV bleibt der vorhandene Bogen.
if $PY -c "import cv2" 2>/dev/null; then
  mkdir -p "$TMP/crew"
  for s in assets/xmas/raw/crew_*_body.png; do
    [ -s "$s" ] && $PY scripts/crew_cutout.py "$s" "$TMP/crew/$(basename "$s")" | tail -1
  done
  $PY scripts/crew_assets.py --bodies "$TMP/crew" assets/xmas/crew_body.png 2>/dev/null | grep -v "^pygame\|^Hello"
else
  echo "  ohne OpenCV (pip install opencv-python-headless) bleibt assets/xmas/crew_body.png, wie er ist"
fi
ls -la "$OUT" assets/taxi/xmas | grep -v raw
