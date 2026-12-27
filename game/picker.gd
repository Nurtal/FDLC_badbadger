class_name Picker
extends CanvasLayer
## Écran de choix du pirate, avant chaque niveau. Ne redessine que si le choix change.

const FACE := Vector2(220, 250)  # une vignette de portraits.png (tools/build_crew.py)
const CARD := Vector2(196, 430)
const GAP := 10.0
const TOP := 130.0

var who := &"badger"

var _names: Array = Cast.HEROES.keys()
var _board := Control.new()
var _faces: Texture2D
var _level := ""


func _ready() -> void:
	layer = 2
	visible = false
	_faces = load("res://assets/portraits.png")
	_board.draw.connect(_draw_board)
	add_child(_board)


func open(level_name: String) -> void:
	_level = level_name
	visible = true
	_board.queue_redraw()


func turn(by: int) -> void:
	who = _names[posmod(_names.find(who) + by, _names.size())]
	_board.queue_redraw()


func _draw_board() -> void:
	_board.draw_rect(Rect2(0, 0, 1280, 720), Color(0.08, 0.055, 0.04, 0.95))
	_text("Choisis ton pirate", Vector2(0, 62), 1280, 44)
	_text(_level, Vector2(0, 100), 1280, 22, Color("d8b67c"))
	var left := (1280.0 - _names.size() * (CARD.x + GAP) + GAP) / 2.0
	for i in _names.size():
		_card(_names[i], i, Rect2(Vector2(left + i * (CARD.x + GAP), TOP), CARD))
	_text(Cast.HEROES[who].about, Vector2(0, 612), 1280, 24)
	_text("Gauche / Droite : choisir        Entrée : à l'abordage", Vector2(0, 670), 1280, 20, Color("d8b67c"))


func _card(hero: StringName, i: int, r: Rect2) -> void:
	var h: Dictionary = Cast.HEROES[hero]
	var chosen := hero == who
	if chosen:
		r = r.grow(6)
	_board.draw_rect(r.grow(4), Color("e0a83c") if chosen else Color("1a100b"))
	_board.draw_rect(r, Color("6b4a30") if chosen else Color("3a281c"))
	var wide := r.size.x - 8.0
	var face := Rect2(r.position + Vector2(4, 8), Vector2(wide, wide * FACE.y / FACE.x))
	_board.draw_texture_rect_region(_faces, face, Rect2(Vector2(i * FACE.x, 0), FACE),
		Color.WHITE if chosen else Color(0.62, 0.6, 0.6))
	var y := face.end.y + 28.0
	_text(h.label, Vector2(r.position.x, y), r.size.x, 24)
	_text(h.weapon, Vector2(r.position.x, y + 24), r.size.x, 16, Color("d8b67c"))
	var gauges := Cast.gauges(hero)
	y += 46.0
	for g: String in gauges:
		_board.draw_string(ThemeDB.fallback_font, Vector2(r.position.x + 12, y + 11), g, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("f6e6c8"))
		var bar := Rect2(r.position.x + 72, y, r.size.x - 86, 11)
		_board.draw_rect(bar, Color("1a100b"))
		_board.draw_rect(Rect2(bar.position, Vector2(bar.size.x * gauges[g], bar.size.y)), Color("c8402f") if chosen else Color("7d3a30"))
		y += 23.0


func _text(what: String, at: Vector2, wide: float, font_size: int, color := Color("f6e6c8")) -> void:
	_board.draw_string_outline(ThemeDB.fallback_font, at, what, HORIZONTAL_ALIGNMENT_CENTER, wide, font_size, 6, Color("1a100b"))
	_board.draw_string(ThemeDB.fallback_font, at, what, HORIZONTAL_ALIGNMENT_CENTER, wide, font_size, color)
