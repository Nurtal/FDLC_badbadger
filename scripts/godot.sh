#!/usr/bin/env bash
# Lance le Godot 4.8 déjà présent sur la machine ; ne télécharge jamais rien.
#   scripts/godot.sh            joue
#   scripts/godot.sh --editor   ouvre l'éditeur
set -euo pipefail
cd "$(dirname "$0")/.."
cached="${XDG_CACHE_HOME:-$HOME/.cache}/pirate-rts/godot-4.8-stable/Godot_v4.8-stable_linux.x86_64"
if [ -n "${GODOT:-}" ]; then bin=$GODOT
elif [ -x "$cached" ]; then bin=$cached
elif command -v godot >/dev/null; then bin=godot
else echo "Godot 4.8 introuvable : indique son chemin avec GODOT=/chemin/vers/godot" >&2; exit 1
fi
# import des images et index des classes, au premier lancement ou si une image a changé
stamp=.godot/imported.stamp
if [ ! -f "$stamp" ] || [ -n "$(find assets -name '*.png' -newer "$stamp")" ]; then
  "$bin" --headless --import >/dev/null
  touch "$stamp"
fi
exec "$bin" --path . "$@"
