class_name Backdrop
extends Node2D
## Décor peint d'un niveau, produit par tools/paint_backgrounds.py.

var theme := &"hold"
var width := 3000.0

# Gardée ici : le dessin ne retient pas la texture, qui serait libérée après _draw().
var _painting: Texture2D


func _draw() -> void:
	_painting = load("res://assets/backgrounds/%s.png" % theme)
	draw_texture_rect(_painting, Rect2(0, 0, width, 720), false)
