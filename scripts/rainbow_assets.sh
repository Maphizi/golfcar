#!/usr/bin/env bash
# Bildmaterial des Themas REGENBOGENLAND aus assets/rainbow/raw/*.png (vom Bot erzeugt, Prompts in docs/rainbow_plan.md)
# in die Atlanten unter assets/rainbow/, den Taxi-Bildsatz assets/taxi/rainbow/ und die Casino-Bögen assets/slots/
# schneiden. Nach neuen Rohbildern erneut ausführen. Braucht scipy (nur zum Erzeugen, nicht auf dem Pi).
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PY=.venv/bin/python
export PYGAME_HIDE_SUPPORT_PROMPT=1
RAW=assets/rainbow/raw
OUT=assets/rainbow
mkdir -p "$OUT" assets/taxi/rainbow
T="$PY scripts/trip_assets.py"
f() { [ -s "$RAW/$1.png" ] && echo "$RAW/$1.png" || { [ -s "$RAW/$1.webp" ] && echo "$RAW/$1.webp"; } || { [ -s "$RAW/$1.jpg" ] && echo "$RAW/$1.jpg"; }; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
C="$PY scripts/sheet_clean.py"
# plate: Vollbild; einzelne Störzeilen (Naht des Generators) werden vorher aufgefüllt
plate() { s=$(f "$1"); [ -n "$s" ] || { echo "  fehlt: $1"; return; }
  $C line "$s" "$TMP/$1.png" 2>/dev/null | grep -v ': \[\]$' | tail -1; [ -s "$TMP/$1.png" ] && s="$TMP/$1.png"
  $T plate "$OUT/$2" "$s" 2>/dev/null | tail -1; }
cut() { s=$(f "$1"); [ -n "$s" ] && $T cut "$OUT/$2" "$s" $3 $4 $5 $6 $7 $8 2>/dev/null | tail -1 || echo "  fehlt: $1"; }
grid() { s=$(f "$1"); [ -n "$s" ] && $T grid "$OUT/$2" "$s" $3 $4 $5 $6 2>/dev/null | tail -1 || echo "  fehlt: $1"; }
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
echo "== Regenbogenrutsche =="
for i in 0 1 2 3 4 5; do plate ride_realm_$i ride_realm_$i.png; done
cut ride_rider ride_rider.png 4 1 512 512 0 fillh     # ganzer Zellenausschnitt, gleiche Lage in jeder Zelle
slice ride_traffic ride_traffic.png 8 2 192
slice ride_side ride_side.png 8 2 256
slice ride_items ride_items.png 8 2 128 3            # Rohbild hat eine dritte Reihe (Doppel der zweiten)
slice ride_flyers ride_flyers.png 8 2 192
cut ride_donut ride_donut.png 1 1 768 768 0 glow      # Alpha aus der Helligkeit: das Loch bleibt frei
echo "== Zuckerwattestrudel =="
plate vortex_scene vortex_scene.png
slice vortex_objects vortex_objects.png 6 4 192
cut candy_bits candy_bits.png 8 2 128 128 1 glow
echo "== Das Einhorn =="
plate unicorn_scene unicorn_scene.png
cut unicorn_main unicorn_main.png 8 4 256 288 0 fill
grid unicorn_costumes unicorn_costumes.png 8 2 256 12
echo "== Lollipop-Casino =="
scale candy_frame assets/slots/candy_frame.png 1920 1080
for n in candy_sweets candy_stable candy_bakery; do scale $n assets/slots/$n.png 768 510; done
slice hero_unicorn hero_unicorn.png 8 1 256
slice hero_unicorn hero_unicorn_fig.png 8 1 192         # Figurenbogen des Slot-Shaders (Zellen 192 px)
echo "== Wolkenwiese =="
for n in day dawn sunset night; do plate meadow_$n meadow_$n.png; done
slice meadow_things meadow_things.png 8 3 192
echo "== Grauland =="
plate greyland_scene greyland_scene.png
plate greyland_dead greyland_dead.png
cut greyland_thief greyland_thief.png 4 2 256 384 0 fill
slice greyland_creatures greyland_creatures.png 4 3 256
echo "== Taxistand =="
m=$(f taxi_mission); s=$(f taxi_sprites)
[ -n "$m" ] && [ -n "$s" ] && $PY scripts/taxi_sprites.py "$m" "$s" --out assets/taxi/rainbow 2>/dev/null | tail -2 || echo "  fehlt: taxi_mission / taxi_sprites"
scale taxi_driver assets/taxi/rainbow/driver.png 1024 1024
echo "== Die Crew (Runde 2) =="
$PY scripts/crew_assets.py 2>/dev/null | grep -v "^pygame\|^Hello"
ls -la "$OUT" assets/taxi/rainbow | grep -v raw
