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
echo "== Schlittenfahrt =="
for i in 0 1 2 3 4 5; do plate sleigh_realm_$i sleigh_realm_$i.png; done
cut sleigh_rider sleigh_rider.png 4 1 512 512 0 fillh   # ganzer Zellenausschnitt, gleiche Lage in jeder Zelle
slice sleigh_traffic sleigh_traffic.png 8 2 192
slice sleigh_side sleigh_side.png 8 2 256
slice sleigh_items sleigh_items.png 8 2 128
slice sleigh_flyers sleigh_flyers.png 8 2 192
cut sleigh_wreath sleigh_wreath.png 1 1 768 768 0 glow  # Alpha aus der Helligkeit: das Loch bleibt frei
slice xmas_bits xmas_bits.png 8 2 128
echo "== Feuerzangenbowle =="
plate bowle_scene bowle_scene.png
slice bowle_objects bowle_objects.png 6 4 192
echo "== Der Weihnachtsmann =="
plate santa_scene santa_scene.png
cut santa_main santa_main.png 8 4 256 288 0 fillh
# Kostüme: hält der Generator das Raster nicht ein, die 16 Teile suchen und neu setzen, dann freistellen
s=$(f santa_costumes); [ -n "$s" ] && $C objects "$s" "$TMP/costumes.png" 8 2 >/dev/null 2>&1 \
  && $T cut "$OUT/santa_costumes.png" "$TMP/costumes.png" 8 2 256 256 1 soft 2>/dev/null | tail -1 || echo "  fehlt/unsauber: santa_costumes"
echo "== Bescherung (Casino) =="
scale xmas_frame assets/slots/xmas_frame.png 1920 1080
for n in xmas_cookies xmas_toys xmas_market; do              # Rasterlinien raus, dann auf 768x510
  s=$(f $n); [ -n "$s" ] || { echo "  fehlt: $n"; continue; }
  $C grid "$s" "$TMP/$n.png" 3 3 >/dev/null 2>&1 && [ -s "$TMP/$n.png" ] && cp "$TMP/$n.png" "$RAW/.$n.clean.png"
  [ -s "$RAW/.$n.clean.png" ] && scale ".$n.clean" assets/slots/$n.png 768 510 || scale "$n" assets/slots/$n.png 768 510
  rm -f "$RAW/.$n.clean.png"
done
# Schlitten im Galopp: acht Phasen in einer Reihe (liefert der Bot 5x2 oder 4x2, vorher säubern und umsetzen)
s=$(f hero_sleigh); if [ -n "$s" ]; then
  $C grid "$s" "$TMP/hero.png" 8 1 >/dev/null 2>&1; [ -s "$TMP/hero.png" ] || cp "$s" "$TMP/hero.png"
  $T slice "$OUT/hero_sleigh.png" "$TMP/hero.png" 8 1 256 1 2>/dev/null | tail -1
  $T slice "$OUT/hero_sleigh_fig.png" "$TMP/hero.png" 8 1 192 1 2>/dev/null | tail -1   # Figurenbogen des Slot-Shaders
else echo "  fehlt: hero_sleigh"; fi
echo "== Kaminzimmer =="
for n in day dusk eve night; do plate fireside_$n fireside_$n.png; done
slice fireside_things fireside_things.png 8 3 192
echo "== Krampusnacht =="
plate krampus_scene krampus_scene.png
plate krampus_dark krampus_dark.png
cut krampus_fig krampus_fig.png 4 2 256 384 0 fill
slice krampus_creatures krampus_creatures.png 4 3 256
echo "== Taxistand =="
m=$(f taxi_mission); s=$(f taxi_sprites)
[ -n "$s" ] && $C grid "$s" "$TMP/taxi_sprites.png" 8 3 >/dev/null 2>&1 && [ -s "$TMP/taxi_sprites.png" ] && s="$TMP/taxi_sprites.png"
[ -n "$m" ] && [ -n "$s" ] && $PY scripts/taxi_sprites.py "$m" "$s" --out assets/taxi/xmas 2>/dev/null | tail -2 || echo "  fehlt: taxi_mission / taxi_sprites"
scale taxi_driver assets/taxi/xmas/driver.png 1024 1024
echo "== Die Crew im Weihnachtskostüm (Runde 2) =="
$PY scripts/crew_assets.py --bodies assets/xmas/raw assets/xmas/crew_body.png 2>/dev/null | grep -v "^pygame\|^Hello"
ls -la "$OUT" assets/taxi/xmas | grep -v raw
