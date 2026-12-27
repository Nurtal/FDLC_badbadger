extends SceneTree
## Tests sans fenêtre : scripts/test.sh

const DT := 1.0 / 60.0
var failures := 0


## Deux moitiés indépendantes, que scripts/test.sh lance en parallèle : "levels", ou le reste.
func _initialize() -> void:
	if OS.get_cmdline_user_args().has("levels"):
		for i in Levels.LEVELS.size():
			_test_level(i, &"badger")
		var crew := Cast.HEROES.keys().slice(1)
		for i in crew.size():
			_test_level(i % Levels.LEVELS.size(), crew[i])
	else:
		_test_moves()
		_test_chain()
		_test_defence()
		for who: StringName in Cast.HEROES:
			_test_hero(who)
		_test_shot()
		_test_atlas()
		await _test_flow()
	print("ÉCHEC : %d" % failures if failures else "Tout passe")
	quit(1 if failures else 0)


func check(ok: bool, what: String) -> void:
	print(("ok      " if ok else "ÉCHEC   ") + what)
	if not ok:
		failures += 1


func fighter() -> Fighter:
	var f := Fighter.new()
	f.dress(&"badger")
	root.add_child(f)
	return f


func advance(f: Fighter, seconds: float) -> void:
	for i in roundi(seconds / DT):
		f.step(DT)


func _test_moves() -> void:
	var f := fighter()
	f.move = Vector2.LEFT
	advance(f, 0.3)
	check(f.state == &"walk" and f.facing == -1 and f.position.x < 0.0, "marche à gauche")
	f.move = Vector2.ZERO
	f.press(&"jump")
	advance(f, 0.2)
	check(f.height > 80.0, "saute")
	advance(f, 1.0)
	check(f.height == 0.0 and f.state == &"idle", "retombe")
	f.free()


func _test_chain() -> void:
	var f := fighter()
	var seen: Array[StringName] = []
	for i in 120:
		if i % 6 == 0:
			f.press(&"light")
		f.step(DT)
		if Fighter.ATTACKS.has(f.state) and (seen.is_empty() or seen[-1] != f.state):
			seen.append(f.state)
	check(seen.slice(0, 3) == Fighter.CHAIN, "l'attaque légère s'enchaîne : %s" % [seen.slice(0, 3)])
	f.free()


func _test_defence() -> void:
	var f := fighter()
	f.guarding = true
	advance(f, 0.1)
	check(f.take_hit(1, 100.0, 90.0) == &"blocked", "la garde pare de face")
	check(f.take_hit(1, -100.0, 90.0) == &"hit", "la garde ne pare pas dans le dos")
	f.guarding = false
	advance(f, 1.0)
	f.press(&"roll")
	advance(f, 0.1)
	check(f.take_hit(1, 100.0, 90.0) == &"missed", "la roulade esquive")
	advance(f, 1.0)
	f.armor = 3
	f.take_hit(1, 100.0, 90.0)
	check(f.state == &"idle", "l'armure encaisse sans broncher")
	f.take_hit(99, 100.0, 90.0)
	check(f.is_dead() and f.hp == 0, "meurt à zéro")
	f.free()


func _test_atlas() -> void:
	_check_sheet(&"rat", Enemy.MOVES)
	check(load("res://assets/portraits.png").get_size() == Vector2(Picker.FACE.x * Cast.HEROES.size(), Picker.FACE.y),
		"un portrait par pirate")
	for level: Dictionary in Levels.LEVELS:
		var painting: Texture2D = load("res://assets/backgrounds/%s.png" % level.theme)
		check(painting != null and painting.get_size() == Vector2(level.width, 720),
			"%s : décor à la taille du niveau" % level.name)


func _check_sheet(who: StringName, moves: Dictionary) -> void:
	var sheet := Atlas.sheet(who)
	var ok := sheet.texture != null
	for a: Dictionary in sheet.anims.values():
		for i: float in a.frames:
			ok = ok and int(i) < sheet.frames.size()
	for anim: StringName in [&"idle", &"walk", &"run", &"jump", &"roll", &"block", &"hurt", &"die", &"victory"]:
		ok = ok and sheet.anims.has(anim)
	for attack: StringName in moves:
		var window: Vector2 = moves[attack].hit
		ok = ok and window.y < sheet.duration(attack)
	check(ok, "%s : dessins complets, chaque coup tient dans son animation" % who)


## Chaque pirate enchaîne, touche et meurt avec ses propres coups.
func _test_hero(who: StringName) -> void:
	var f := Cast.create(who)
	root.add_child(f)
	_check_sheet(who, f.moves)
	var struck: Array[StringName] = []
	for i in 150:
		if i % 6 == 0:
			f.press(&"light")
		f.step(DT)
		if f.is_striking() and not struck.has(f.state):
			struck.append(f.state)
	check(struck == Fighter.CHAIN, "%s : les trois coups portent" % who)
	advance(f, 1.0)
	f.press(&"heavy")
	advance(f, 0.3)
	check(f.state == &"heavy", "%s : coup lourd" % who)
	f.take_hit(99, 100.0, 90.0)
	advance(f, 1.0)
	check(f.is_dead(), "%s : meurt" % who)
	f.free()


func _test_shot() -> void:
	var stage := Stage.new()
	stage.setup(Levels.LEVELS[0], &"renard")
	root.add_child(stage)
	stage._spawn([&"calfat", &"calfat", &"calfat"])
	for i in 3:
		stage.enemies[i].position = stage.player.position + Vector2([300.0, 200.0, -100.0][i], 0.0)
		stage.enemies[i]._cooldown = 99.0
	var hp := stage.enemies[0].hp
	stage.player.press(&"heavy")
	for i in 30:
		stage.step(DT)
	check(stage.enemies[1].hp == hp - 2 and stage.enemies[0].hp == hp and stage.enemies[2].hp == hp,
		"le tir touche une fois, la première cible devant")
	stage.free()


## Le vrai parcours : touches, écrans et passage au niveau suivant.
func _test_flow() -> void:
	var main: Node = load("res://game/main.tscn").instantiate()
	root.add_child(main)
	await _hold(&"confirm", 2)
	check(main.picker.visible and main.waiting, "Entrée ouvre le choix du pirate")
	await _hold(&"right", 2)
	await _hold(&"confirm", 2)
	check(not main.waiting and main.hero == &"lapin" and main.stage.player.label == "Le Lapin", "le pirate choisi entre en jeu")
	var x: float = main.stage.player.position.x
	await _hold(&"right", 20)
	check(main.stage.player.position.x > x + 20.0, "la flèche droite fait avancer")
	await _hold(&"pause", 2)
	check(main.waiting, "Échap met en pause")
	await _hold(&"confirm", 2)
	check(not main.waiting and main.level == 0, "Entrée reprend la partie")
	main.stage._finish(true)
	await _hold(&"confirm", 2)
	check(main.picker.visible and main.picker.who == &"lapin", "le choix revient au niveau suivant, sur le même pirate")
	await _hold(&"confirm", 2)
	check(main.level == 1 and not main.waiting, "la cale finie mène à l'entrepont")
	main.stage.player.take_hit(99, 0.0, 0.0)
	for i in 120:
		await physics_frame
	await _hold(&"confirm", 2)
	await _hold(&"left", 2)
	await _hold(&"confirm", 2)
	check(main.level == 1 and main.hero == &"badger" and main.stage.player.hp == 12, "la défaite recommence le même niveau")
	main.free()


func _hold(action: StringName, ticks: int) -> void:
	await physics_frame
	Input.action_press(action)
	for i in ticks:
		await physics_frame
	Input.action_release(action)
	await physics_frame


## Un robot simpliste joue le niveau : va au plus proche, frappe, avance.
func _test_level(index: int, hero: StringName) -> void:
	var level: Dictionary = Levels.LEVELS[index]
	var stage := Stage.new()
	stage.setup(level, hero)
	root.add_child(stage)
	var p := stage.player
	p.max_hp = 1000  # on vérifie que le niveau se termine, pas l'adresse du robot
	p.hp = 1000
	var result := []
	stage.finished.connect(func(won: bool) -> void: result.append(won))
	var ticks := 0
	while result.is_empty() and ticks < 60 * 300:
		var target: Enemy = null
		for e in stage.enemies:
			if not e.is_dead() and (target == null
					or e.position.distance_to(p.position) < target.position.distance_to(p.position)):
				target = e
		p.move = Vector2.RIGHT
		if target:
			var gap := target.position - p.position
			p.move = Vector2(signf(gap.x) if absf(gap.x) > 90.0 or signf(gap.x) != p.facing else 0.0,
				signf(gap.y) if absf(gap.y) > 12.0 else 0.0)
			if absf(gap.x) < 130.0 and absf(gap.y) < 30.0 and ticks % 8 == 0:
				p.press(&"light")
		stage.step(DT)
		ticks += 1
	check(result == [true], "%s, %s : fini en %d s, %d points de vie perdus par le robot" % [
		level.name, hero, ticks / 60, 1000 - p.hp])
	stage.free()
