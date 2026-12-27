class_name Levels
## Tout l'équilibrage des ennemis et des niveaux est ici.

const KINDS := {
	&"mousse": {"label": "Mousse", "hp": 3, "speed": 150.0, "size": 0.75, "tempo": 0.5, "armor": 1,
		"pause": 1.6, "attacks": [&"slash"], "coat": Color("4f7d5a")},
	&"mutin": {"label": "Mutin", "hp": 5, "speed": 135.0, "size": 0.88, "tempo": 0.55, "armor": 1,
		"pause": 1.5, "attacks": [&"slash", &"thrust"], "coat": Color("3f6690")},
	&"brute": {"label": "Brute", "hp": 9, "speed": 95.0, "size": 1.08, "tempo": 0.5, "armor": 2,
		"pause": 2.0, "attacks": [&"heavy"], "coat": Color("6b5a4a")},
	&"calfat": {"label": "Le Calfat", "hp": 18, "speed": 120.0, "size": 1.15, "tempo": 0.55, "armor": 3,
		"pause": 1.4, "attacks": [&"heavy", &"slash"], "coat": Color("8a6a2a"), "boss": true},
	&"bosco": {"label": "Le Bosco", "hp": 26, "speed": 150.0, "size": 1.15, "tempo": 0.6, "armor": 3,
		"pause": 1.2, "attacks": [&"thrust", &"combo"], "coat": Color("5b3f7a"), "boss": true},
	&"capitaine": {"label": "Le Capitaine félon", "hp": 36, "speed": 165.0, "size": 1.2, "tempo": 0.65,
		"armor": 3, "pause": 1.0, "attacks": [&"combo", &"thrust", &"heavy"], "coat": Color("2c2c34"),
		"boss": true},
}

## waves : "at" = abscisse du joueur qui déclenche la vague.
## barrels : abscisses des tonneaux (à casser, une ration de soin dedans).
const LEVELS := [
	{"name": "La cale", "theme": &"hold", "width": 3400.0, "barrels": [1000.0, 1900.0, 2600.0], "waves": [
		{"at": 700.0, "enemies": [&"mousse", &"mousse"]},
		{"at": 1500.0, "enemies": [&"mousse", &"mousse", &"mutin"]},
		{"at": 2200.0, "enemies": [&"mutin", &"mousse", &"mutin"]},
		{"at": 2800.0, "enemies": [&"calfat", &"mousse"]},
	]},
	{"name": "L'entrepont", "theme": &"gundeck", "width": 4000.0, "barrels": [1100.0, 2000.0, 2900.0], "waves": [
		{"at": 700.0, "enemies": [&"mutin", &"mutin"]},
		{"at": 1500.0, "enemies": [&"brute", &"mousse", &"mousse"]},
		{"at": 2400.0, "enemies": [&"mutin", &"mutin", &"mutin", &"mousse"]},
		{"at": 3300.0, "enemies": [&"bosco", &"mutin"]},
	]},
	{"name": "Le pont", "theme": &"deck", "width": 4600.0, "barrels": [1100.0, 2100.0, 3000.0, 3500.0], "waves": [
		{"at": 700.0, "enemies": [&"mutin", &"mutin", &"mousse"]},
		{"at": 1600.0, "enemies": [&"brute", &"mutin", &"mutin"]},
		{"at": 2500.0, "enemies": [&"brute", &"brute", &"mousse", &"mousse"]},
		{"at": 3300.0, "enemies": [&"mutin", &"mutin", &"brute", &"mutin"]},
		{"at": 3900.0, "enemies": [&"capitaine", &"mutin"]},
	]},
]
