class_name Prop
extends Node2D
## Tonneau à casser, qui laisse une ration de soin.

const HEAL := 4

var broken := false


func smash() -> void:
	broken = true
	queue_redraw()


func _draw() -> void:
	if broken:
		draw_circle(Vector2(0, -14), 15.0, Color("a8562e"))
		draw_circle(Vector2(-4, -18), 6.0, Color("d58a52"))
		draw_line(Vector2(12, -22), Vector2(28, -34), Color("efe2c4"), 7.0)
		return
	draw_rect(Rect2(-34, -92, 68, 92), Color("7a4a28"))
	draw_rect(Rect2(-39, -72, 78, 52), Color("7a4a28"))
	for x: float in [-18.0, 0.0, 18.0]:
		draw_line(Vector2(x, -90), Vector2(x, -2), Color("5d371d"), 2.0)
	for y: float in [-76.0, -24.0]:
		draw_rect(Rect2(-39, y, 78, 8), Color("33261f"))
