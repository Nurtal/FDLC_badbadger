class_name Fighter
extends Node2D
## Un combattant. position.x = le long du navire, position.y = profondeur,
## height = hauteur au-dessus du plancher. Les règles vivent dans step(), sans
## moteur physique ; joueur et ennemis ne diffèrent que par qui remplit les ordres.

const GRAVITY := 2100.0
const JUMP_SPEED := 760.0
const ROLL_SPEED := 460.0
const RUN_FACTOR := 1.9
const DEPTH_FACTOR := 0.65  # on se déplace moins vite en profondeur
const BUFFER := 0.25        # un appui en fin d'action compte quand même
const CHAIN_GAP := 0.3      # délai pour poursuivre l'enchaînement léger
const CHAIN: Array[StringName] = [&"slash", &"thrust", &"combo"]

## hit : fenêtre où la lame touche (s, avant tempo) ; reach : portée ;
## move : élan vers l'avant ; push : recul infligé.
const ATTACKS := {
	&"slash": {"hit": Vector2(0.10, 0.22), "reach": 135.0, "damage": 1, "move": 40.0, "push": 90.0},
	&"thrust": {"hit": Vector2(0.18, 0.34), "reach": 185.0, "damage": 1, "move": 120.0, "push": 120.0},
	&"combo": {"hit": Vector2(0.18, 0.42), "reach": 155.0, "damage": 2, "move": 90.0, "push": 320.0},
	&"heavy": {"hit": Vector2(0.28, 0.45), "reach": 165.0, "damage": 3, "move": 0.0, "push": 420.0},
}

# Fiche
var label := ""
var max_hp := 12
var speed := 210.0
var size := 0.9
var tempo := 1.0   # vitesse des attaques ; < 1 laisse au joueur le temps de réagir
var armor := 1     # dégâts minimum pour interrompre
var mercy := 0.0   # durée d'invulnérabilité après un coup reçu

# Ordres, remplis avant chaque step()
var move := Vector2.ZERO
var running := false
var guarding := false

# État
var hp := 12
var state := &"idle"
var t := 0.0
var facing := 1
var height := 0.0
var rise := 0.0
var struck: Array[Node2D] = []  # déjà touchés par le coup en cours

var _velocity := Vector2.ZERO
var _queued := &""
var _queued_age := 0.0
var _chain := 0
var _chain_age := 99.0
var _safe := 0.0
var _drawn := []


func press(action: StringName) -> void:
	_queued = action
	_queued_age = 0.0


func is_dead() -> bool:
	return state == &"die"


func is_busy() -> bool:
	return ATTACKS.has(state) or state == &"roll" or state == &"hurt"


func is_striking() -> bool:
	if not ATTACKS.has(state):
		return false
	var window: Vector2 = ATTACKS[state].hit
	return t >= window.x and t <= window.y


func step(dt: float) -> void:
	t += dt * (tempo if ATTACKS.has(state) else 1.0)
	_safe = maxf(0.0, _safe - dt)
	_chain_age += dt
	_queued_age += dt
	if _queued_age > BUFFER:
		_queued = &""
	if is_busy() and t >= Atlas.duration(state):
		if ATTACKS.has(state):
			_chain_age = 0.0
		_enter(&"jump" if height > 0.0 else &"idle")
	if not is_busy() and not is_dead():
		_act()
	_glide(dt)
	position += _velocity * dt
	if height > 0.0 or rise > 0.0:
		rise -= GRAVITY * dt
		height += rise * dt
		if height <= 0.0:
			height = 0.0
			rise = 0.0
			if state == &"jump":
				_enter(&"idle")
	_refresh()


## from : abscisse de l'attaquant. Renvoie &"hit", &"blocked" ou &"missed".
func take_hit(damage: int, from: float, push: float) -> StringName:
	if is_dead() or state == &"roll" or _safe > 0.0:
		return &"missed"
	var side := 1 if from > position.x else -1
	if state == &"block" and side == facing:
		_velocity.x = -side * push * 0.4
		return &"blocked"
	hp = maxi(0, hp - damage)
	_safe = mercy
	if hp == 0:
		facing = side
		_enter(&"die")
	elif damage >= armor:
		facing = side
		_queued = &""
		_enter(&"hurt")
	else:
		return &"hit"  # encaisse sans broncher
	_velocity = Vector2(-side * push, 0.0)
	return &"hit"


func celebrate() -> void:
	_velocity = Vector2.ZERO
	height = 0.0
	rise = 0.0
	_enter(&"victory")
	_refresh()


func _act() -> void:
	if height > 0.0:
		_velocity.x = move.x * speed * 1.3
		if _take(&"light"):
			_attack(&"slash")
		return
	if move.x != 0.0:
		facing = 1 if move.x > 0.0 else -1
	_velocity = move.limit_length() * speed * (RUN_FACTOR if running else 1.0)
	_velocity.y *= DEPTH_FACTOR
	if _take(&"jump"):
		rise = JUMP_SPEED
		_enter(&"jump")
	elif _take(&"roll"):
		_velocity = Vector2(facing * ROLL_SPEED, _velocity.y)
		_enter(&"roll")
	elif _take(&"light"):
		_chain = (_chain + 1) % CHAIN.size() if _chain_age < CHAIN_GAP else 0
		_attack(CHAIN[_chain])
	elif ATTACKS.has(_queued):
		var attack := _queued
		_queued = &""
		_chain = CHAIN.size() - 1
		_attack(attack)
	elif guarding:
		_velocity = Vector2.ZERO
		_set_state(&"block")
	elif _velocity != Vector2.ZERO:
		_set_state(&"run" if running else &"walk")
	else:
		_set_state(&"idle")


func _take(action: StringName) -> bool:
	if _queued != action:
		return false
	_queued = &""
	return true


func _attack(attack: StringName) -> void:
	struck.clear()
	if height == 0.0:
		_velocity = Vector2(facing * ATTACKS[attack].move, 0.0)
	_enter(attack)


func _glide(dt: float) -> void:
	if state == &"hurt" or state == &"die" or state == &"block":
		_velocity = _velocity.move_toward(Vector2.ZERO, 1100.0 * dt)


func _set_state(next: StringName) -> void:
	if state != next:
		_enter(next)


func _enter(next: StringName) -> void:
	state = next
	t = 0.0


func _frame() -> int:
	if state == &"jump":
		return int(Atlas.anims.jump.frames[0 if rise > 500.0 else 1])
	return Atlas.frame_at(state, t)


## Ne redessine que si l'image change vraiment.
func _refresh() -> void:
	visible = _safe <= 0.0 or is_dead() or state == &"hurt" or int(_safe * 14.0) % 2 == 0
	var now := [_frame(), facing, roundi(height), is_striking()]
	if now != _drawn:
		_drawn = now
		queue_redraw()


func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.16))
	draw_circle(Vector2.ZERO, maxf(24.0, 58.0 * size - height * 0.15), Color(0, 0, 0, 0.35))
	draw_set_transform(Vector2(0.0, -height), 0.0, Vector2(facing * size, size))
	var f: Dictionary = Atlas.frames[_frame()]
	draw_texture_rect_region(Atlas.texture, f.rect, f.region)
	if is_striking() and state != &"thrust":
		var r: float = ATTACKS[state].reach / size - 25.0
		draw_arc(Vector2(15, -90), r, -1.1, 0.6, 14, Color(1, 0.98, 0.9, 0.65), 9.0)
