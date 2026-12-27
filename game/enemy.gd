class_name Enemy
extends Fighter
## Rat mutin : s'approche, attend son tour, frappe. La scène limite le nombre
## d'attaquants simultanés (may_attack).

const COAT := preload("res://game/coat.gdshader")

## Mêmes règles que le blaireau, sans la traînée de sabre : les rats ont deux dagues.
static var MOVES := _daggers()

var boss := false
var attacks: Array = [&"slash"]
var pause := 1.5        # repos moyen entre deux attaques
var may_attack := false
var rng: RandomNumberGenerator
var gone := 0.0         # temps écoulé depuis la mort

var _cooldown := 0.8
var _next := &"slash"


static func _daggers() -> Dictionary:
	var out := {}
	for attack: StringName in ATTACKS:
		out[attack] = ATTACKS[attack].duplicate()
		out[attack].erase("arc")
	return out


static func create(kind: StringName, random: RandomNumberGenerator) -> Enemy:
	var k: Dictionary = Levels.KINDS[kind]
	var e := Enemy.new()
	e.dress(&"rat")
	e.moves = MOVES
	e.label = k.label
	e.max_hp = k.hp
	e.hp = k.hp
	e.speed = k.speed
	e.size = k.size
	e.tempo = k.tempo
	e.armor = k.armor
	e.attacks = k.attacks
	e.pause = k.pause
	e.boss = k.get("boss", false)
	e.rng = random
	e._cooldown = random.randf_range(0.4, 1.2)
	e._next = e.attacks[0]
	var m := ShaderMaterial.new()
	m.shader = COAT
	m.set_shader_parameter(&"coat", k.coat)
	e.material = m
	return e


func wants_attack() -> bool:
	return _cooldown <= 0.0 and not is_dead()


func think(target: Fighter, dt: float) -> void:
	move = Vector2.ZERO
	if is_dead():
		gone += dt
		modulate.a = clampf(2.0 - gone * 1.5, 0.0, 1.0)
		return
	if is_busy():
		return
	_cooldown -= dt
	var gap := target.position - position
	var side := 1 if gap.x > 0.0 else -1
	var reach: float = moves[_next].reach * 0.8
	var attacking := may_attack and wants_attack() and not target.is_dead()
	# sans tour d'attaque, il tient ses distances
	var goal := Vector2(target.position.x - side * (reach * 0.8 if attacking else 250.0), target.position.y)
	if not attacking:
		goal.y += 45.0 if get_index() % 2 == 0 else -45.0
	var way := goal - position
	if attacking and absf(gap.x) < reach and absf(gap.y) < 16.0:
		facing = side
		press(_next)
		_cooldown = pause * rng.randf_range(0.7, 1.3)
		_next = attacks[rng.randi_range(0, attacks.size() - 1)]
	elif way.length() > 14.0:
		move = way.normalized()
	else:
		facing = side
