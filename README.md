# Poney licorne du Commissariat des Armées — relief 3D imprimable

Relief 3D **en une seule pièce, monochrome**, généré directement à partir de l'illustration :
la silhouette est extraite de l'image par segmentation, le volume est un bombé (champ de hauteur)
qui suit fidèlement le contour, et **« COMMISSARIAT DES ARMÉES » est écrit en relief** sur la
bande de poitrine (2 lignes inclinées, comme sur l'image).

- Dimensions : **118 × 119 × 20,6 mm** (hauteur ~12 cm)
- Dos plat (pose à plat sur le plateau), étanche (watertight), vérifié manifold
- Fidélité : IoU de la projection du STL vs silhouette extraite ≈ **0,90**
- À peindre après impression (les détails — crinière, badge, yeux, sangle — sont en relief)

## Fichiers

| Fichier | Description |
|---|---|
| `stl/poney_licorne_relief_120mm.stl` | Le modèle, une seule pièce |
| `previews/comparaison_original.png` | Original vs rendu 3D côte à côte |
| `previews/apercu_face.png` | Rendu de face |
| `previews/apercu_trois_quarts.png` | Rendu trois-quarts |
| `previews/apercu_texte_profondeur.png` | Carte de profondeur de la zone du texte (les lettres ressortent) |
| `scripts/build_heightfield.py` | Script de génération (Python : numpy, scikit-image, shapely, trimesh + manifold3d) |

## Impression

- Poser à plat, dos au plateau ; pas de supports nécessaires (dos plat, relief en pente douce).
- Hauteur de couche : 0,12–0,16 mm.
- **Texte** : lettres de ~2,8 mm en graisse bold, traits de ~0,6 mm, saillie de 2,2 mm — imprimer de
  préférence avec une buse fine (0,25–0,4 mm) pour un rendu net ; lisible et tactile dès 0,4 mm.
- Le modèle est un bombé de 16 mm + bandeau du texte légèrement plus saillant (20,6 mm max).

## Regénérer

```bash
pip install numpy scipy scikit-image shapely trimesh manifold3d pillow matplotlib
python3 scripts/build_heightfield.py   # produit le STL + les aperçus
```

La taille, la profondeur du bombé (`D_MAX`), l'épaisseur du dos (`T_BASE`) et la saillie du texte
sont paramétrables en tête de script.
