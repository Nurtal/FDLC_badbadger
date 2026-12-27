# Bad Badger

Beat them all / hack and slash en 2D, Godot 4.8. Un blaireau pirate reprend son
navire en trois niveaux : la cale, l'entrepont, le pont.

- **Jouer** : `scripts/godot.sh` (utilise un Godot déjà installé, ne télécharge rien)
- **Éditeur** : `scripts/godot.sh --editor`
- **Tests** : `scripts/test.sh`, sans fenêtre, quelques secondes
- **Refaire les sprites** : `python3 tools/build_atlas.py` (numpy et Pillow)
- **Repeindre les décors** : `python3 tools/paint_backgrounds.py [hold|gundeck|deck]`
  (numpy et Pillow, sans Godot, environ 15 s par scène)

## Où changer quoi

| Pour | Fichier |
|---|---|
| Ennemis, boss, vagues, longueur des niveaux | `game/levels.gd` |
| Portée, dégâts et durée des coups, saut, roulade | `game/fighter.gd` (`ATTACKS` et constantes) |
| Comportement des ennemis | `game/enemy.gd` |
| Tableaux peints (objets, lumières, couleurs) | `tools/paint_backgrounds.py` |
| Touches et manette | `game/controls.gd` |
| Vagues, caméra, coups portés | `game/stage.gd` |
| Écrans et enchaînement des niveaux | `game/main.gd`, `game/hud.gd` |
| Poses gardées et vitesse des animations | `tools/build_atlas.py` (`ANIMS`) |

Pas de moteur physique : `Stage.step()` fait tout avancer, donc les tests jouent
les niveaux entiers avec un robot. Après l'ajout d'un `class_name`, ouvrir
l'éditeur une fois ou supprimer `.godot/` pour rafraîchir l'index.

## Provisoire

- Les ennemis sont le blaireau reteinté par `coat.gdshader`.
- Les tonneaux cassables et les rations sont des formes dessinées par `game/prop.gd`.
- Aucun son. L'équilibrage n'a été éprouvé que par le robot des tests.
- Quatre poses d'origine sont écartées, car la lame se confond avec le parchemin :
  marche 3, taille 3, garde 3 (planche « animations »), victoire 2 (planche « sprites »).
- Le sabre apparaît et disparaît d'une pose à l'autre dans les dessins d'origine.
