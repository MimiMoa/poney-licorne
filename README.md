# Poney licorne du Commissariat des Armées — modèles 3D imprimables

Deux modèles **en une seule pièce, monochrome (à peindre)**, hauteur ~12 cm :

1. **`my_little_poney_commissariat_120mm.stl`** — figurine style *My Little Pony* aux couleurs du
   Commissariat des Armées : grosse tête ronde, grands yeux, corps barillet, crinière et queue
   épaisses, **selle-bande autour du corps avec « COMMISSARIAT / DES ARMÉES » en relief sur les
   deux flancs** (avec l'accent du É), étoiles en relief sur les flancs (cutie mark), corne de
   licorne en souvenir du « poney licorne » (facilement retirable : voir `scripts/build_mlp.py`).
2. **`poney_licorne_relief_120mm.stl`** — relief plat fidèle à l'image d'origine (champ de hauteur,
   dos plat, texte en relief sur la bande de poitrine).

## Modèle principal : le poney MLP

| Fichier | Description |
|---|---|
| `stl/my_little_poney_commissariat_120mm.stl` | La figurine, une seule pièce, étanche (watertight) |
| `previews/mlp_trois_quarts.png` | Rendu trois-quarts |
| `previews/mlp_profil.png` / `mlp_face.png` / `mlp_dos.png` | Profil, face, dos |
| `previews/mlp_selle_gauche.png` / `mlp_selle_droite.png` | Gros plans de la selle et du texte |
| `previews/mlp_selle_profondeur.png` | Carte de profondeur : les lettres ressortent de la bande |
| `previews/mlp_tete_gauche.png` | Gros plan de la tête |
| `scripts/build_mlp.py` | Script de génération (numpy, trimesh + manifold3d, shapely, matplotlib) |

- Dimensions : **87 × 40 × 120 mm** (hauteur 12 cm), volume ~86 cm³
- Une seule pièce, watertight, manifold ; pose debout sur les 4 pattes, pieds aplis au sol
- Texte en relief **sur les deux flancs de la selle**, saillie ~1,5 mm, « DES ARMÉES » avec accent
- Yeux en relief (saillie 2 mm) avec pupilles, narines creusées, crinière/queue volumineuses

### Guide de peinture (couleurs du Commissariat des Armées)

| Zone | Couleur |
|---|---|
| Corps, tête, pattes | Blanc |
| Crinière, queue | Bleu |
| Selle | Bleu foncé |
| Texte « COMMISSARIAT DES ARMÉES » | Or |
| Étoiles des flancs, corne | Or |
| Museau (optionnel) | Rose |

### Impression

- Poser debout sur les pattes ; supports recommandés sous le museau et la queue.
- Hauteur de couche : 0,12–0,16 mm ; buse 0,4 mm suffisante (lettres ~3–4 mm, traits ≥ 0,8 mm).
- Peindre la selle puis les lettres à la main ou au marqueur doré.

## Second modèle : relief fidèle à l'image

| Fichier | Description |
|---|---|
| `stl/poney_licorne_relief_120mm.stl` | Le relief, une seule pièce |
| `previews/comparaison_original.png` | Original vs rendu 3D côte à côte |
| `previews/apercu_face.png` / `apercu_trois_quarts.png` | Rendus |
| `previews/apercu_texte_profondeur.png` | Carte de profondeur du texte |
| `scripts/build_heightfield.py` | Script de génération |

- Dimensions : 118 × 119 × 20,6 mm ; dos plat (pose à plat, sans supports)
- Fidélité : IoU de la projection du STL vs silhouette extraite ≈ 0,90
- Texte : lettres ~2,8 mm, saillie 2,2 mm — buse fine (0,25–0,4 mm) recommandée

## Regénérer

```bash
pip install numpy scipy scikit-image shapely trimesh manifold3d pillow matplotlib
python3 scripts/build_mlp.py          # figurine MLP (STL + aperçus)
python3 scripts/build_heightfield.py  # relief fidèle à l'image (STL + aperçus)
```

Les deux scripts exportent dans le répertoire courant et mettent la hauteur à l'échelle
exactement à 120 mm.
