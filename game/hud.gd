class_name Hud
extends CanvasLayer
## Barres de vie et messages. Tout passe par show_message() et update().

var _bars := Control.new()
var _title := _make_label(54, 230)
var _text := _make_label(24, 320)
var _boss_name := _make_label(22, 640)
var _go := _make_label(40, 150)
var _veil := ColorRect.new()
var _life := 0.0
var _boss := -1.0
var _who := ""


func _ready() -> void:
	_veil.color = Color(0.06, 0.04, 0.03, 0.72)
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_veil)
	_bars.draw.connect(_draw_bars)
	add_child(_bars)
	for l: Label in [_title, _text, _boss_name, _go]:
		add_child(l)
	_go.text = "En avant  >>"
	_go.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT


func show_message(title: String, text: String) -> void:
	_title.text = title
	_text.text = text
	_veil.visible = title != ""


func update(stage: Stage) -> void:
	var b := stage.boss()
	_life = stage.player.hp / float(stage.player.max_hp)
	_who = stage.player.label
	_boss = b.hp / float(b.max_hp) if b else -1.0
	_boss_name.text = b.label if b else ""
	_go.visible = not stage.fighting and not stage.over and stage.wave > 0
	_bars.queue_redraw()


func _draw_bars() -> void:
	_bar(Rect2(32, 28, 360, 24), _life, Color("c8402f"))
	_bars.draw_string_outline(ThemeDB.fallback_font, Vector2(32, 78), _who, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, 6, Color("1a100b"))
	_bars.draw_string(ThemeDB.fallback_font, Vector2(32, 78), _who, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color("f6e6c8"))
	if _boss >= 0.0:
		_bar(Rect2(340, 680, 600, 18), _boss, Color("8a5bb0"))


func _bar(r: Rect2, value: float, color: Color) -> void:
	_bars.draw_rect(r.grow(4), Color("1a100b"))
	_bars.draw_rect(r, Color("4a3225"))
	_bars.draw_rect(Rect2(r.position, Vector2(r.size.x * value, r.size.y)), color)


static func _make_label(font_size: int, y: float) -> Label:
	var l := Label.new()
	l.position = Vector2(40, y)
	l.size = Vector2(1200, 60)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", Color("f6e6c8"))
	l.add_theme_color_override("font_outline_color", Color("1a100b"))
	l.add_theme_constant_override("outline_size", 8)
	return l
