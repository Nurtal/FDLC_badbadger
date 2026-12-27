class_name Atlas
extends RefCounted
## Poses et animations d'un personnage, produites par tools/build_atlas.py et build_crew.py.
## Une planche n'est chargée que si quelqu'un la porte : Atlas.sheet(&"lapin").

static var _sheets: Dictionary = {}

var texture: Texture2D
var frames: Array[Dictionary] = []
var anims: Dictionary = {}
var links: Dictionary = {}  # liaisons d'une animation vers la pose de repos


static func sheet(who: StringName) -> Atlas:
	if not _sheets.has(who):
		_sheets[who] = Atlas.new(who)
	return _sheets[who]


## Oublie les planches des personnages absents, pour ne pas garder six atlas en mémoire.
static func keep(names: Array) -> void:
	for who: StringName in _sheets.keys():
		if not names.has(who):
			_sheets.erase(who)


func _init(who: StringName) -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/%s.json" % who))
	texture = load("res://assets/%s.png" % who)
	for f: Dictionary in data.frames:
		frames.append({
			"region": Rect2(f.x, f.y, f.w, f.h),
			"rect": Rect2(-f.ax, -f.ay, f.w, f.h),
		})
	anims = data.anims
	links = data.links


func duration(anim: StringName) -> float:
	return anims[anim].duration


func frame_at(anim: StringName, t: float) -> int:
	var a: Dictionary = anims[anim]
	var n: int = a.frames.size()
	var i := int(t * a.fps)
	return int(a.frames[i % n if a.loop else mini(i, n - 1)])
