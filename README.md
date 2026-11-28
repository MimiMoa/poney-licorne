# Poney licorne du Commissariat des Armées — figurine 3D

Figurine imprimable générée à partir de l'illustration du poney licorne, ~52 × 44 × 120 mm.

## Fichiers

| Fichier | Description | Couleur conseillée |
|---|---|---|
| `stl/poney_licorne_complet.stl` | Figurine complète en une pièce | au choix |
| `stl/p1_corps_blanc.stl` | Corps, tête, membres | blanc |
| `stl/p2_criniere_bleu.stl` | Crinière, queue, forelock, sangle | bleu |
| `stl/p3_badge_or.stl` | Badge de poitrine | or/jaune |
| `stl/p4_yeux_bleu_fonce.stl` | Yeux | bleu foncé/noir |
| `stl/p5_socle_texte.stl` | Socle Ø 92 mm, texte « COMMISSARIAT DES ARMÉES » en relief | gris/au choix |

## Impression

- **Monochrome** : imprimer `poney_licorne_complet.stl` directement.
- **Multicouleur** : imprimer `p1`–`p4` séparément puis assembler (les pièces se chevauchent ; un point de colle cyano suffit). Les pièces sont déjà positionnées en place, à l'échelle réelle.
- Hauteur de couche conseillée : 0,15 mm. Supports requis sous les bras et le menton.
- Les maillages sont étanches (watertight) et vérifiés par rendu logiciel (dossier `previews/`).

## Source

`build_unicorn.py` : script Python (trimesh + manifold3d) qui génère l'ensemble de manière paramétrique — modifiable pour changer taille, pose ou proportions.
