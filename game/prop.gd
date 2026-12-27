class_name Prop
extends Node2D
## Tonneau à casser, qui laisse une ration de soin. Dessins : tools/paint_backgrounds.py.

const HEAL := 4
const CELL := Vector2(160, 140)
const FOOT := Vector2(80, 130)  # point au sol dans une case
enum Cell { BARREL, DEBRIS, RATION }

var broken := false

# Gardée ici : le dessin ne retient pas la texture.
var _sheet: Texture2D = load("res://assets/props.png")


func smash() -> void:
	broken = true
	queue_redraw()


func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.2))
	draw_circle(Vector2.ZERO, 52.0, Color(0, 0, 0, 0.35))
	draw_set_transform(Vector2.ZERO)
	if broken:
		_stamp(Cell.DEBRIS, Vector2.ZERO)
		_stamp(Cell.RATION, Vector2(0, -8))
	else:
		_stamp(Cell.BARREL, Vector2.ZERO)


func _stamp(cell: Cell, at: Vector2) -> void:
	draw_texture_rect_region(_sheet, Rect2(at - FOOT, CELL), Rect2(Vector2(cell * CELL.x, 0), CELL))
