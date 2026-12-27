# Bad Badger

Beat them all / hack and slash en 2D, Godot 4.8. Six pirates au choix
(blaireau, lapin, chat, loutre, renard, sanglier) reprennent leur navire aux rats en
trois niveaux : la cale, l'entrepont, le pont. Le pirate se choisit avant chaque niveau.

- **Jouer** : `scripts/godot.sh` (utilise un Godot déjà installé, ne télécharge rien)
- **Éditeur** : `scripts/godot.sh --editor`
- **Tests** : `scripts/test.sh`, sans fenêtre, quelques secondes
- **Refaire les sprites** (numpy et Pillow) : `python3 tools/build_atlas.py` pour le blaireau,
  `python3 tools/build_crew.py [rat lapin chat loutre renard sanglier portraits]` pour les autres
  (une quinzaine de secondes par personnage)
- **Repeindre décors et tonneaux** : `python3 tools/paint_backgrounds.py [hold|gundeck|deck|props]`
  (numpy et Pillow, sans Godot, environ 15 s par scène)

## Où changer quoi

| Pour | Fichier |
|---|---|
| Vie, vitesse, coups et tirs de chaque pirate | `game/cast.gd` |
| Écran de choix | `game/picker.gd` |
| Ennemis, boss, vagues, longueur des niveaux | `game/levels.gd` |
| Portée, dégâts et durée des coups, saut, roulade | `game/fighter.gd` (`ATTACKS` et constantes) |
| Comportement des ennemis | `game/enemy.gd` |
| Tableaux peints (objets, lumières, couleurs) | `tools/paint_backgrounds.py` |
| Touches et manette | `game/controls.gd` |
| Vagues, caméra, coups portés | `game/stage.gd` |
| Écrans et enchaînement des niveaux | `game/main.gd`, `game/hud.gd` |
| Poses gardées et vitesse des animations | `tools/build_atlas.py` (`ANIMS`) |
| Poses, enchaînements et jambes des autres personnages | `tools/crew.py` |
| Détourage de leurs planches | `tools/matte.py` |
| Dessins intermédiaires, respiration | `tools/tween.py` |
| Jambes et bras en marche et en course | `tools/stride.py` (`GAITS`) |
| Sabre en main pendant les coups, tour de la roulade | `tools/pose.py` et les angles dans `ANIMS` |
| Taille du personnage sur chaque pose | `tools/build_atlas.py` (`HEADS`) |

Pas de moteur physique : `Stage.step()` fait tout avancer, donc les tests jouent
les niveaux entiers avec un robot. Après l'ajout d'un `class_name`, ouvrir
l'éditeur une fois ou supprimer `.godot/` pour rafraîchir l'index.

## Provisoire

- Tous les ennemis, boss compris, sont le même rat : `coat.gdshader` change la couleur du manteau.
- Aucun son. L'équilibrage n'a été éprouvé que par le robot des tests.
- Les dessins entre deux poses d'origine sont calculés (`tools/tween.py`), pas dessinés.
- Les poses écartées et la raison de chacune sont notées dans `ANIMS`.
- Le sabre du blaireau n'est pas visible en marche, en course et pendant la roulade.
