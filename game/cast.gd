class_name Cast
## Les pirates jouables : tout leur équilibrage est ici.

## moves : coups propres au personnage, mêmes champs que Fighter.ATTACKS. En plus :
## shot : un tir, qui touche la première cible devant ; hand est alors la bouche du canon.
## sweeps, swing : angles de départ et d'arrivée de la traînée de lame, et sa durée.
## around : touche aussi derrière. chain : enchaînement de l'attaque légère.
const HEROES := {
	&"badger": {"label": "Le Blaireau", "weapon": "Sabre", "about": "Équilibré. Coup lourd qui interrompt tout.",
		"hp": 12, "speed": 210.0, "jump": 760.0, "tempo": 1.0, "moves": {}},
	&"lapin": {"label": "Le Lapin", "weapon": "Sabre léger", "about": "Le plus rapide, saute très haut, mais fragile.",
		"hp": 9, "speed": 250.0, "jump": 900.0, "tempo": 1.15, "moves": {
			&"slash": {"hit": Vector2(0.10, 0.20), "reach": 135.0, "damage": 1, "move": 60.0, "push": 80.0,
				"hand": Vector2(47, -55), "arc": 66.0, "sweeps": Vector2(-1.5, -0.55), "swing": 0.03},
			&"thrust": {"hit": Vector2(0.15, 0.30), "reach": 170.0, "damage": 1, "move": 150.0, "push": 100.0},
			&"combo": {"hit": Vector2(0.17, 0.34), "reach": 150.0, "damage": 2, "move": 110.0, "push": 300.0,
				"hand": Vector2(47, -55), "arc": 72.0, "sweeps": Vector2(-2.6, -0.55), "swing": 0.04},
			&"heavy": {"hit": Vector2(0.27, 0.42), "reach": 160.0, "damage": 2, "move": 60.0, "push": 380.0,
				"hand": Vector2(47, -55), "arc": 76.0, "sweeps": Vector2(-2.6, -0.55), "swing": 0.04},
		}},
	&"chat": {"label": "Le Chat", "weapon": "Rapière", "about": "La plus longue lame. Coup lourd : une grande fente.",
		"hp": 10, "speed": 230.0, "jump": 820.0, "tempo": 1.05, "moves": {
			&"slash": {"hit": Vector2(0.09, 0.20), "reach": 170.0, "damage": 1, "move": 40.0, "push": 70.0},
			&"thrust": {"hit": Vector2(0.15, 0.31), "reach": 215.0, "damage": 1, "move": 160.0, "push": 110.0},
			&"combo": {"hit": Vector2(0.18, 0.38), "reach": 160.0, "damage": 2, "move": 70.0, "push": 320.0},
			&"heavy": {"hit": Vector2(0.26, 0.42), "reach": 235.0, "damage": 3, "move": 260.0, "push": 360.0},
		}},
	&"loutre": {"label": "La Loutre", "weapon": "Ancre et chaîne", "about": "L'ancre balaie tout autour, même dans le dos.",
		"hp": 13, "speed": 195.0, "jump": 740.0, "tempo": 1.0, "moves": {
			&"slash": {"hit": Vector2(0.10, 0.22), "reach": 125.0, "damage": 1, "move": 50.0, "push": 90.0},
			&"thrust": {"hit": Vector2(0.17, 0.36), "reach": 205.0, "damage": 1, "move": 130.0, "push": 140.0},
			&"combo": {"hit": Vector2(0.15, 0.40), "reach": 200.0, "damage": 2, "move": 40.0, "push": 340.0, "around": true},
			&"heavy": {"hit": Vector2(0.22, 0.50), "reach": 210.0, "damage": 3, "move": 0.0, "push": 440.0, "around": true},
		}},
	&"renard": {"label": "Le Renard", "weapon": "Deux pistolets", "about": "Finit ses enchaînements au pistolet. Coup lourd : tir à distance.",
		"hp": 9, "speed": 220.0, "jump": 780.0, "tempo": 1.0, "moves": {
			&"slash": {"hit": Vector2(0.09, 0.21), "reach": 130.0, "damage": 1, "move": 50.0, "push": 80.0},
			&"thrust": {"hit": Vector2(0.14, 0.30), "reach": 165.0, "damage": 1, "move": 110.0, "push": 110.0},
			&"combo": {"hit": Vector2(0.17, 0.30), "reach": 420.0, "damage": 2, "move": 0.0, "push": 300.0,
				"shot": true, "hand": Vector2(66, -146)},
			&"heavy": {"hit": Vector2(0.21, 0.34), "reach": 640.0, "damage": 2, "move": 0.0, "push": 260.0,
				"shot": true, "hand": Vector2(74, -132)},
		}},
	&"sanglier": {"label": "Le Sanglier", "weapon": "Mousquet", "about": "Lent et solide. Crosse très lourde, tir puissant mais long.",
		"hp": 16, "speed": 175.0, "jump": 680.0, "tempo": 0.95, "moves": {
			&"slash": {"hit": Vector2(0.10, 0.23), "reach": 145.0, "damage": 2, "move": 40.0, "push": 130.0},
			&"thrust": {"hit": Vector2(0.16, 0.32), "reach": 165.0, "damage": 1, "move": 90.0, "push": 150.0},
			&"combo": {"hit": Vector2(0.24, 0.42), "reach": 160.0, "damage": 3, "move": 60.0, "push": 380.0},
			&"heavy": {"hit": Vector2(0.23, 0.36), "reach": 760.0, "damage": 4, "move": 0.0, "push": 460.0,
				"shot": true, "hand": Vector2(98, -114)},
		}},
}


static func create(who: StringName) -> Fighter:
	var h: Dictionary = HEROES[who]
	var f := Fighter.new()
	f.dress(who)
	f.label = h.label
	f.max_hp = h.hp
	f.hp = h.hp
	f.speed = h.speed
	f.jump = h.jump
	f.tempo = h.tempo
	f.moves = Fighter.ATTACKS.merged(h.moves, true)
	f.mercy = 0.8
	return f


## Jauges de l'écran de choix, de 0 à 1, tirées des vrais chiffres.
static func gauges(who: StringName) -> Dictionary:
	var h: Dictionary = HEROES[who]
	var moves: Dictionary = Fighter.ATTACKS.merged(h.moves, true)
	var damage := 0.0
	var reach := 0.0
	for attack: StringName in moves:
		damage += moves[attack].damage
		reach = maxf(reach, moves[attack].reach)
	return {"Vie": h.hp / 16.0, "Vitesse": h.speed / 250.0, "Force": damage / 10.0,
		"Portée": minf(sqrt(reach / 760.0), 1.0)}
