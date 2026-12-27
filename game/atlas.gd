class_name Atlas
## Poses et animations produites par tools/build_atlas.py.

static var texture: Texture2D
static var frames: Array[Dictionary] = []
static var anims: Dictionary = {}


static func load_once() -> void:
	if not frames.is_empty():
		return
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/badger.json"))
	texture = load("res://assets/badger.png")
	for f: Dictionary in data.frames:
		frames.append({
			"region": Rect2(f.x, f.y, f.w, f.h),
			"rect": Rect2(-f.ax, -f.ay, f.w, f.h),
		})
	anims = data.anims


static func duration(anim: StringName) -> float:
	return anims[anim].frames.size() / float(anims[anim].fps)


static func frame_at(anim: StringName, t: float) -> int:
	var a: Dictionary = anims[anim]
	var n: int = a.frames.size()
	var i := int(t * a.fps)
	return int(a.frames[i % n if a.loop else mini(i, n - 1)])
