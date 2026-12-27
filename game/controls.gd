class_name Controls
## Touches du jeu. Les lettres sont celles imprimées sur le clavier (AZERTY ou non).

const KEYS := {
	&"left": [KEY_LEFT], &"right": [KEY_RIGHT], &"up": [KEY_UP], &"down": [KEY_DOWN],
	&"run": [KEY_SHIFT], &"jump": [KEY_SPACE], &"light": [KEY_W], &"heavy": [KEY_X],
	&"roll": [KEY_C], &"guard": [KEY_S], &"confirm": [KEY_ENTER, KEY_KP_ENTER], &"pause": [KEY_ESCAPE, KEY_P],
}
const PAD := {
	&"left": JOY_BUTTON_DPAD_LEFT, &"right": JOY_BUTTON_DPAD_RIGHT,
	&"up": JOY_BUTTON_DPAD_UP, &"down": JOY_BUTTON_DPAD_DOWN,
	&"run": JOY_BUTTON_RIGHT_SHOULDER, &"guard": JOY_BUTTON_LEFT_SHOULDER,
	&"jump": JOY_BUTTON_A, &"light": JOY_BUTTON_X, &"heavy": JOY_BUTTON_Y, &"roll": JOY_BUTTON_B,
	&"confirm": JOY_BUTTON_START, &"pause": JOY_BUTTON_BACK,
}
const STICK := {&"left": [JOY_AXIS_LEFT_X, -1.0], &"right": [JOY_AXIS_LEFT_X, 1.0],
	&"up": [JOY_AXIS_LEFT_Y, -1.0], &"down": [JOY_AXIS_LEFT_Y, 1.0]}
const PRESSES: Array[StringName] = [&"jump", &"light", &"heavy", &"roll"]
const HELP := "Flèches : bouger    Maj : courir    Espace : sauter    C : roulade\nW : attaque (x3 pour enchaîner)    X : coup lourd    S : garde    Échap : pause\n\nEntrée pour commencer"


static func setup() -> void:
	for action: StringName in KEYS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action, 0.35)
		for key: Key in KEYS[action]:
			var k := InputEventKey.new()
			k.keycode = key
			InputMap.action_add_event(action, k)
		var b := InputEventJoypadButton.new()
		b.button_index = PAD[action]
		InputMap.action_add_event(action, b)
		if STICK.has(action):
			var m := InputEventJoypadMotion.new()
			m.axis = STICK[action][0]
			m.axis_value = STICK[action][1]
			InputMap.action_add_event(action, m)


static func drive(player: Fighter) -> void:
	player.move = Input.get_vector(&"left", &"right", &"up", &"down")
	player.running = Input.is_action_pressed(&"run")
	player.guarding = Input.is_action_pressed(&"guard")
	for action in PRESSES:
		if Input.is_action_just_pressed(action):
			player.press(action)
