#!/usr/bin/env bash
# Les règles et les écrans d'un côté, les niveaux joués par un robot de l'autre, en parallèle.
godot="$(dirname "$0")/godot.sh"
"$godot" --headless --quit >/dev/null 2>&1   # import éventuel, une seule fois
"$godot" --headless --script res://test/run.gd -- levels & levels=$!
"$godot" --headless --script res://test/run.gd; rules=$?
wait $levels && [ $rules -eq 0 ]
