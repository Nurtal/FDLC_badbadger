class_name Stage
extends Node2D
## Un niveau en cours : vagues, caméra, coups. step() fait tout avancer, donc un
## test peut jouer un niveau entier sans fenêtre.

signal finished(won: bool)

const VIEW := 1280.0
const LANE := Vector2(480.0, 680.0)  # profondeur praticable
const HIT_DEPTH := 36.0
const MAX_ATTACKERS := 2

var player: Fighter
var enemies: Array[Enemy] = []
var props: Array[Prop] = []
var width := 0.0
var wave := 0           # prochaine vague à déclencher
var fighting := false   # écran verrouillé
var over := false
var camera := 0.0

var _waves: Array = []
var _actors := Node2D.new()
var _rng := RandomNumberGenerator.new()
var _dead_time := 0.0


func setup(level: Dictionary) -> void:
	Atlas.load_once()
	_rng.seed = 7
	width = level.width
	_waves = level.waves
	var back := Backdrop.new()
	back.theme = level.theme
	back.width = width
	add_child(back)
	_actors.y_sort_enabled = true
	add_child(_actors)
	player = Fighter.new()
	player.mercy = 0.8
	player.position = Vector2(200, 580)
	_actors.add_child(player)
	for x: float in level.barrels:
		var p := Prop.new()
		p.position = Vector2(x, _rng.randf_range(500, 660))
		props.append(p)
		_actors.add_child(p)


func boss() -> Enemy:
	for e in enemies:
		if e.boss and not e.is_dead():
			return e
	return null


func step(dt: float) -> void:
	if over:
		return
	player.step(dt)
	_give_turns()
	for e in enemies:
		e.think(player, dt)
		e.step(dt)
		_keep_in(e, -200.0, width + 200.0)
	_keep_in(player, camera + 50.0, minf(camera + VIEW, width) - 50.0)
	for e in enemies:
		_strike(e, player)
		_strike(player, e)
	_props()
	_bury()
	_progress(dt)
	_follow(dt)


func _give_turns() -> void:
	var turns := MAX_ATTACKERS
	for e in enemies:
		if e.is_busy() and not e.is_dead():
			turns -= 1
	for e in enemies:
		e.may_attack = turns > 0 and e.wants_attack()
		if e.may_attack and not e.is_busy():
			turns -= 1


func _keep_in(f: Fighter, left: float, right: float) -> void:
	f.position.x = clampf(f.position.x, left, right)
	f.position.y = clampf(f.position.y, LANE.x, LANE.y)


func _reaches(from: Fighter, at: Vector2, radius: float) -> bool:
	var ahead := (at.x - from.position.x) * from.facing
	return (ahead > -20.0 and ahead < Fighter.ATTACKS[from.state].reach + radius
		and absf(at.y - from.position.y) < HIT_DEPTH)


func _strike(from: Fighter, to: Fighter) -> void:
	if not from.is_striking() or from.struck.has(to) or to.height > 90.0:
		return
	if _reaches(from, to.position, 20.0):
		from.struck.append(to)
		var a: Dictionary = Fighter.ATTACKS[from.state]
		to.take_hit(a.damage, from.position.x, a.push)


func _props() -> void:
	for p: Prop in props.duplicate():
		if not p.broken:
			if player.is_striking() and _reaches(player, p.position, 34.0):
				p.smash()
		elif (player.hp < player.max_hp and not player.is_dead()
				and absf(p.position.x - player.position.x) < 50.0
				and absf(p.position.y - player.position.y) < 40.0):
			player.hp = mini(player.max_hp, player.hp + Prop.HEAL)
			props.erase(p)
			p.queue_free()


func _bury() -> void:
	for e: Enemy in enemies.duplicate():
		if e.gone > 1.4:
			enemies.erase(e)
			e.queue_free()


func _progress(dt: float) -> void:
	if player.is_dead():
		_dead_time += dt
		if _dead_time > 1.5:
			_finish(false)
	elif fighting:
		fighting = enemies.any(func(e: Enemy) -> bool: return not e.is_dead())
	elif wave < _waves.size():
		if player.position.x >= _waves[wave].at:
			_spawn(_waves[wave].enemies)
			wave += 1
			fighting = true
	elif player.position.x > width - 160.0:
		player.celebrate()
		_finish(true)


func _finish(won: bool) -> void:
	over = true
	finished.emit(won)


func _spawn(kinds: Array) -> void:
	for i in kinds.size():
		var e := Enemy.create(kinds[i], _rng)
		var right := i % 3 != 1  # un sur trois arrive dans le dos
		var x := camera + VIEW + 60.0 + i * 50.0 if right else camera - 60.0
		e.position = Vector2(x, _rng.randf_range(LANE.x, LANE.y))
		enemies.append(e)
		_actors.add_child(e)


func _follow(dt: float) -> void:
	if not fighting:
		var goal := clampf(player.position.x - VIEW * 0.4, 0.0, width - VIEW)
		camera = lerpf(camera, goal, 1.0 - exp(-6.0 * dt))
	position.x = -roundf(camera)
