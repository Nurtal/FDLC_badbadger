extends Node
## Enchaîne titre, niveaux et fins de partie.

var level := 0
var stage: Stage
var hud := Hud.new()
var waiting := true  # un message est affiché, le jeu est figé

var _paused := false


func _ready() -> void:
	Controls.setup()
	add_child(hud)
	load_level(0)
	_wait("Bad Badger", Controls.HELP)


func load_level(index: int) -> void:
	level = index
	if stage:
		stage.queue_free()
	stage = Stage.new()
	stage.setup(Levels.LEVELS[level])
	stage.finished.connect(_on_finished)
	add_child(stage)
	hud.update(stage)


func _physics_process(dt: float) -> void:
	if waiting:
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
		_wait("Le blaireau est à terre", "Entrée pour recommencer : %s" % Levels.LEVELS[level].name)
	elif level + 1 < Levels.LEVELS.size():
		_wait("%s est à nous !" % Levels.LEVELS[level].name, "Entrée pour monter : %s" % Levels.LEVELS[level + 1].name)
	else:
		_wait("Le navire est repris !", "Entrée pour rejouer depuis la cale")


func _wait(title: String, text: String) -> void:
	waiting = true
	OS.low_processor_usage_mode = true  # presque aucun calcul tant que rien ne bouge
	hud.show_message(title, text)


func _resume() -> void:
	waiting = false
	OS.low_processor_usage_mode = false
	hud.show_message("", "")
	if not _paused and stage.over:
		var won := not stage.player.is_dead()
		load_level((level + 1) % Levels.LEVELS.size() if won else level)
	_paused = false
