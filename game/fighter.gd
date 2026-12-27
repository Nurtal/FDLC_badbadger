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
const PACE := 210.0         # vitesse pour laquelle la marche est dessinée
const LINK_FPS := 30.0
const SWING := 0.11          # durée du balayage de la lame dans les dessins (s)
const CHAIN: Array[StringName] = [&"slash", &"thrust", &"combo"]

## hit : fenêtre où la lame touche (s, avant tempo) ; reach : portée ;
## move : élan vers l'avant ; push : recul infligé. hand, arc : poing sur le dessin de
## frappe et longueur de la traînée de lame (l'estoc n'en a pas). Les autres pirates
## remplacent ces coups par les leurs : game/cast.gd.
const ATTACKS := {
	&"slash": {"hit": Vector2(0.10, 0.22), "reach": 135.0, "damage": 1, "move": 40.0, "push": 90.0,
		"hand": Vector2(44, -73), "arc": 88.0},
	&"thrust": {"hit": Vector2(0.18, 0.34), "reach": 185.0, "damage": 1, "move": 120.0, "push": 120.0},
	&"combo": {"hit": Vector2(0.18, 0.42), "reach": 155.0, "damage": 2, "move": 90.0, "push": 320.0,
		"hand": Vector2(74, -97), "arc": 92.0},
	&"heavy": {"hit": Vector2(0.28, 0.45), "reach": 165.0, "damage": 3, "move": 0.0, "push": 420.0,
		"hand": Vector2(36, -62), "arc": 104.0},
}

# Fiche
var label := ""
var max_hp := 12
var speed := 210.0
var size := 0.9
var tempo := 1.0   # vitesse des attaques ; < 1 laisse au joueur le temps de réagir
var armor := 1     # dégâts minimum pour interrompre
var jump := JUMP_SPEED
var moves: Dictionary = ATTACKS
var sheet: Atlas   # ses dessins, voir dress()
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
var shot_at := -1.0             # distance de l'impact du tir en cours ; < 0 : pas encore tiré

var _velocity := Vector2.ZERO
var _queued := &""
var _queued_age := 0.0
var _chain := 0
var _chain_age := 99.0
var _safe := 0.0
var _drawn := []
var _link: Array = []   # dessins de liaison entre deux états, sans effet sur les règles
var _link_age := 0.0
var _squash := 0.0      # > 0 étiré, < 0 écrasé


func dress(who: StringName) -> void:
	sheet = Atlas.sheet(who)


func press(action: StringName) -> void:
	_queued = action
	_queued_age = 0.0


func is_dead() -> bool:
	return state == &"die"


func is_busy() -> bool:
	return ATTACKS.has(state) or state == &"roll" or state == &"hurt"


func is_striking() -> bool:
	if not moves.has(state):
		return false
	var window: Vector2 = moves[state].hit
	return t >= window.x and t <= window.y


func step(dt: float) -> void:
	t += dt * _pace()
	_link_age += dt
	_squash = move_toward(_squash * exp(-9.0 * dt), 0.0, 0.05 * dt)
	_safe = maxf(0.0, _safe - dt)
	_chain_age += dt
	_queued_age += dt
	if _queued_age > BUFFER:
		_queued = &""
	if is_busy() and t >= sheet.duration(state):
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
			_squash = -0.13
			if state == &"jump":
				_enter(&"idle")
				_play_link(&"land", false)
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
		_squash = -0.05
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
		rise = jump
		_squash = 0.1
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
	shot_at = -1.0
	if height == 0.0:
		_velocity = Vector2(facing * moves[attack].move, 0.0)
	_enter(attack)


func _glide(dt: float) -> void:
	if state == &"hurt" or state == &"die" or state == &"block":
		_velocity = _velocity.move_toward(Vector2.ZERO, 1100.0 * dt)


func _set_state(next: StringName) -> void:
	if state != next:
		_enter(next)


func _enter(next: StringName) -> void:
	if next == &"idle":
		_play_link(state, false)
	elif state != &"idle":
		_link = []
	elif next != &"walk" and next != &"run" and next != &"block":
		_link = []  # les attaques partent sans délai
	elif t > 0.0 or _link.is_empty():
		_play_link(next, true)
	# sinon : fin d'action enchaînée sur la marche, on garde la liaison de l'action
	state = next
	t = 0.0


func _play_link(anim: StringName, backwards: bool) -> void:
	_link = sheet.links.get(anim, []).duplicate()
	_link_age = 0.0
	if backwards:
		_link.reverse()


## Vitesse de lecture : tempo des attaques, pas accordés au déplacement.
func _pace() -> float:
	if ATTACKS.has(state):
		return tempo
	if state == &"walk" or state == &"run":
		var natural := PACE * size * (RUN_FACTOR if state == &"run" else 1.0)
		return clampf(_velocity.length() / natural, 0.6, 1.5)
	return 1.0


func _frame() -> int:
	var i := int(_link_age * LINK_FPS)
	if i < _link.size():
		return int(_link[i])
	if state == &"jump":  # calé sur la montée : une attaque en l'air ne le relance pas
		return sheet.frame_at(state, (jump - rise) * JUMP_SPEED / jump / GRAVITY)
	return sheet.frame_at(state, t)


## Ne redessine que si l'image change vraiment.
func _refresh() -> void:
	visible = _safe <= 0.0 or is_dead() or state == &"hurt" or int(_safe * 14.0) % 2 == 0
	var now := [_frame(), facing, roundi(height), snappedf(t, 0.01) if is_striking() else -1.0, snappedf(_squash, 0.01)]
	if now != _drawn:
		_drawn = now
		queue_redraw()


func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.16))
	draw_circle(Vector2.ZERO, maxf(24.0, 58.0 * size - height * 0.15), Color(0, 0, 0, 0.35))
	draw_set_transform(Vector2(0.0, -height), 0.0, Vector2(facing * size * (1.0 - _squash * 0.7), size * (1.0 + _squash)))
	var f: Dictionary = sheet.frames[_frame()]
	draw_texture_rect_region(sheet.texture, f.rect, f.region)
	if is_striking() and moves[state].has("arc"):
		_draw_slash()
	elif is_striking() and shot_at >= 0.0:
		_draw_shot()


## Traînée de lame : balaie l'arc, épaisse en tête, puis s'efface.
func _draw_slash() -> void:
	var window: Vector2 = moves[state].hit
	var p := (t - window.x) / (window.y - window.x)
	var sweeps: Vector2 = moves[state].get("sweeps", Vector2(-1.4, 0.78))
	var head := lerpf(sweeps.x, sweeps.y, minf((t - window.x) / float(moves[state].get("swing", SWING)), 1.0))
	var tail := lerpf(sweeps.x, head, clampf(p * 1.3 - 0.3, 0.0, 1.0))
	var r: float = moves[state].arc
	var hand: Vector2 = moves[state].hand
	var outer := PackedVector2Array()
	var inner := PackedVector2Array()
	var colors := PackedColorArray()
	for i in 13:
		var k := i / 12.0
		var way := Vector2.from_angle(lerpf(tail, head, k))
		outer.append(hand + way * r)
		inner.append(hand + way * (r - 1.0 - 30.0 * k))
		colors.append(Color(1, 0.98, 0.9, 0.8 * k * (1.0 - p * p)))
	for i in 12:
		draw_primitive(PackedVector2Array([outer[i], outer[i + 1], inner[i + 1], inner[i]]),
			PackedColorArray([colors[i], colors[i + 1], colors[i + 1], colors[i]]), PackedVector2Array())


## Flamme, fumée et trait du tir, depuis la bouche du canon.
func _draw_shot() -> void:
	var window: Vector2 = moves[state].hit
	var p := clampf((t - window.x) / (window.y - window.x), 0.0, 1.0)
	var muzzle: Vector2 = moves[state].hand
	for i in 5:
		var way := Vector2(12.0 + i * 11.0 + p * 34.0, sin(i * 2.4) * 9.0 - p * 16.0)
		draw_circle(muzzle + way, (7.0 + i % 3 * 3.0) * (0.7 + p), Color(0.93, 0.87, 0.76, 0.6 * (1.0 - p)))
	if p > 0.45:
		return
	var fade := 1.0 - p / 0.45
	var end := Vector2(maxf(shot_at / size, muzzle.x + 20.0), muzzle.y * 0.8)
	draw_line(muzzle, end, Color(1, 0.93, 0.7, 0.75 * fade), 3.0)
	draw_circle(end, 9.0 * fade, Color(1, 0.8, 0.35, 0.9 * fade))
	for layer in 2:
		var flame := PackedVector2Array()
		for i in 11:
			var far := (34.0 if i % 2 == 0 else 13.0) * (1.0 - layer * 0.45) * (0.5 + 0.5 * fade)
			var way := Vector2.from_angle(i * TAU / 11.0) * far
			flame.append(muzzle + Vector2(8.0 + way.x * (1.5 if way.x > 0.0 else 0.6), way.y * 0.6))
		draw_colored_polygon(flame, Color("ef7d1e") if layer == 0 else Color("fff0a8"))
