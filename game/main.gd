extends Node
## Enchaîne titre, choix du pirate, niveaux et fins de partie.

var level := 0
var stage: Stage
var hud := Hud.new()
var picker := Picker.new()
var hero := &"badger"
var waiting := true  # un message est affiché, le jeu est figé

var _paused := false


func _ready() -> void:
	Controls.setup()
	add_child(hud)
	add_child(picker)
	load_level(0)
	_wait("Bad Badger", Controls.HELP)


func load_level(index: int) -> void:
	level = index
	if stage:
		stage.queue_free()
	stage = Stage.new()
	stage.setup(Levels.LEVELS[level], hero)
	stage.finished.connect(_on_finished)
	add_child(stage)
	hud.update(stage)


func _physics_process(dt: float) -> void:
	if waiting:
		if picker.visible:
			for way: StringName in [&"left", &"right"]:
				if Input.is_action_just_pressed(way):
					picker.turn(1 if way == &"right" else -1)
		if Input.is_action_just_pressed(&"confirm"):
			_resume()
		return
	if Input.is_action_just_pressed(&"pause"):
		_pause()
		return
	Controls.drive(stage.player)
	stage.step(dt)
	hud.update(stage)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and stage and not waiting:
		_pause()


func _pause() -> void:
	_paused = true
	_wait("Pause", "Entrée pour reprendre")


func _on_finished(won: bool) -> void:
	if not won:
		_wait("%s est à terre" % stage.player.label, "Entrée pour recommencer : %s" % Levels.LEVELS[level].name)
	elif level + 1 < Levels.LEVELS.size():
		_wait("%s est à nous !" % Levels.LEVELS[level].name, "Entrée pour monter : %s" % Levels.LEVELS[level + 1].name)
	else:
		_wait("Le navire est repris !", "Entrée pour rejouer depuis la cale")


func _wait(title: String, text: String) -> void:
	waiting = true
	OS.low_processor_usage_mode = true  # presque aucun calcul tant que rien ne bouge
	hud.show_message(title, text)


## Entrée : la pause reprend le jeu ; tout autre message mène au choix du pirate, puis au niveau.
func _resume() -> void:
	hud.show_message("", "")
	if not _paused and not picker.visible:
		if stage.over:
			load_level((level + 1) % Levels.LEVELS.size() if not stage.player.is_dead() else level)
		picker.open(Levels.LEVELS[level].name)
		return
	if picker.visible:
		picker.visible = false
		if picker.who != hero:
			hero = picker.who
			load_level(level)
	waiting = false
	_paused = false
	OS.low_processor_usage_mode = false
