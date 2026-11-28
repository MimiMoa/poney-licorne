# Poney licorne du Commissariat des Armées — modèles 3D imprimables

Deux modèles **en une seule pièce, monochrome (à peindre)**, hauteur ~12 cm :

1. **`my_little_poney_commissariat_120mm.stl`** — figurine style *My Little Pony* : grosse tête
   ronde, grands yeux, corps barillet, crinière et queue épaisses, **selle-bande autour du corps
   avec « COMMISSARIAT » en relief sur les deux flancs**, étoiles en relief sur les flancs
   (cutie mark).
2. **`poney_licorne_relief_120mm.stl`** — relief plat fidèle à l'image d'origine (champ de hauteur,
   dos plat, texte en relief sur la bande de poitrine).

## Modèle principal : la figurine MLP

| Fichier | Description |
|---|---|
| `stl/my_little_poney_commissariat_120mm.stl` | La figurine, une seule pièce, étanche (watertight) |
| `previews/mlp_rendu_heros.png` | **Rendu couleur** (vue principale) |
| `previews/mlp_rendu_selle.png` | Rendu couleur gros plan : texte or sur la selle |
| `previews/mlp_rendu_profil.png` / `mlp_rendu_face.png` | Rendus couleur profil et face |
| `previews/mlp_trois_quarts.png` | Rendu technique trois-quarts (gris) |
| `previews/mlp_profil.png` / `mlp_face.png` / `mlp_dos.png` | Rendus techniques (gris) |
| `previews/mlp_selle_profondeur.png` | Carte de profondeur : les lettres ressortent de la bande |
| `scripts/build_mlp.py` | Génération du STL (numpy, trimesh + manifold3d, shapely) |
| `scripts/render_mlp_img.py` | Rendus couleur (même géométrie, couleurs affectées par pièce) |

- Dimensions : **92 × 42 × 120 mm** (hauteur 12 cm), volume ~86 cm³
- Une seule pièce, watertight, manifold ; pose debout sur les 4 pattes, pieds aplis au sol
- « COMMISSARIAT » en relief **sur les deux flancs de la selle**, une seule ligne de ~26 mm,
  lettres de ~5,5 mm, saillie ~1,5 mm
- Yeux en relief (saillie 2 mm) avec pupilles, narines creusées, crinière/queue volumineuses

### Impression

- Poser debout sur les pattes ; supports recommandés sous le museau et la queue.
- Hauteur de couche : 0,12–0,16 mm ; buse 0,4 mm suffisante (lettres 5,5 mm, traits ≥ 0,8 mm).

### Personnalisation

Dans `scripts/build_mlp.py` : le texte (`text_polys("COMMISSARIAT", 26.0)`), sa position
(`place_xz(..., 2.0, 55.0)`), la saillie (`BAND_ADD`) et la hauteur cible (`TARGET_H`) sont
paramétrés en tête de section.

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
- Texte « COMMISSARIAT DES ARMÉES » : lettres ~2,8 mm, saillie 2,2 mm — buse fine (0,25–0,4 mm)
  recommandée

## Regénérer

```bash
pip install numpy scipy scikit-image shapely trimesh manifold3d pillow matplotlib
python3 scripts/build_mlp.py          # figurine MLP (STL + aperçus)
python3 scripts/render_mlp_img.py     # rendus couleur (PNG)
python3 scripts/build_heightfield.py  # relief fidèle à l'image (STL + aperçus)
```

Les deux scripts exportent dans le répertoire courant et mettent la hauteur à l'échelle
exactement à 120 mm.
