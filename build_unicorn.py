import numpy as np
import trimesh
from trimesh.creation import icosphere, cone, cylinder, box, extrude_polygon
from trimesh.transformations import rotation_matrix, translation_matrix, scale_matrix

def T(t):
    return translation_matrix(t)

def Rz(a):
    return rotation_matrix(np.radians(a), [0, 0, 1])

def Ry(a):
    return rotation_matrix(np.radians(a), [0, 1, 0])

def Rx(a):
    return rotation_matrix(np.radians(a), [0, 0, 1] if False else [1, 0, 0])

def ellipsoid(center, extents, rot=None):
    m = icosphere(subdivisions=4, radius=1.0)
    m.apply_scale(extents)
    if rot is not None:
        m.apply_transform(rot)
    m.apply_translation(center)
    return m

def capsule(p1, p2, r, segments=32):
    p1 = np.array(p1, float)
    p2 = np.array(p2, float)
    d = p2 - p1
    L = np.linalg.norm(d)
    direction = d / L
    cyl = cylinder(radius=r, height=L, sections=segments)
    cyl.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], direction))
    cyl.apply_translation((p1 + p2) / 2)
    s1 = icosphere(subdivisions=4, radius=r)
    s1.apply_translation(p1)
    s2 = icosphere(subdivisions=4, radius=r)
    s2.apply_translation(p2)
    return trimesh.boolean.union([cyl, s1, s2], engine='manifold')

def union_all(meshes):
    meshes = [m for m in meshes if m is not None and len(m.faces) > 0]
    return trimesh.boolean.union(meshes, engine='manifold')

# ---------------- WHITE PART ----------------
white = []

# legs + feet
for s in (-1, 1):
    white.append(capsule((s*7, 0, 40), (s*7, 3, 6), 6.5))
    white.append(ellipsoid((s*7, 6, 4.5), (8.5, 10.5, 4.5)))

# torso
torso = ellipsoid((0, 0, 64), (20, 15, 24))
white.append(torso)

# arms + hands
for s in (-1, 1):
    white.append(capsule((s*16, 0, 79), (s*23, 4, 55), 5.2))
    white.append(ellipsoid((s*23.5, 4.5, 52), (6, 6, 6.5)))

# head
head_c = np.array([0.0, 2.0, 101.0])
head_r = 17.5
white.append(ellipsoid(head_c, (head_r,)*3))

# muzzle
white.append(ellipsoid((0, 14.5, 96.5), (8.5, 8.5, 6.5)))

# ears
for s in (-1, 1):
    e = cone(radius=4.5, height=11.0, sections=24)
    e.apply_transform(Ry(s*22))
    e.apply_translation((s*11.5, 0, 113))
    white.append(e)

# horn
horn = cone(radius=5.5, height=22.0, sections=32)
horn.apply_transform(Rx(-10))
horn.apply_translation((0, 5, 114))
white.append(horn)

white_part = union_all(white)

# ---------------- BLUE PART (mane, tail, sash) ----------------
blue = []

# mane along the back of head/neck
mane_pos = [
    ((0, -13.5, 110), 6.5),
    ((-5, -14, 102.5), 6.0),
    ((5, -14, 102.5), 6.0),
    ((0, -15, 94), 6.0),
    ((-5.5, -13.5, 86.5), 5.5),
    ((5.5, -13.5, 86.5), 5.5),
    ((0, -12.5, 79), 5.0),
]
for c, r in mane_pos:
    blue.append(ellipsoid(c, (r*1.05, r*0.85, r)))

# forelock
fore = ellipsoid((0, 9.5, 114.5), (7.5, 4.0, 5.5), rot=Rx(-25))
blue.append(fore)
for s in (-1, 1):
    blue.append(ellipsoid((s*7, 6.5, 112), (4.5, 4.0, 5.0), rot=Rx(-20)))

# tail
tail = ellipsoid((0, -18, 52), (6, 8.5, 15), rot=Rx(18))
blue.append(tail)

blue_part = union_all(blue)

# sash: diagonal band wrapping the torso
band = box(extents=[70, 70, 3.2])
band.apply_transform(Ry(-40))
band.apply_translation((0, 0, 66))
torso_fat = ellipsoid((0, 0, 64), (20*1.09, 15*1.09, 24*1.09))
sash = trimesh.boolean.intersection([band, torso_fat], engine='manifold')
blue_part = union_all([blue_part, sash])

# ---------------- GOLD PART (badge) ----------------
gold = []
b1 = cylinder(radius=7.0, height=3.0, sections=48)
b1.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], [0, 1, 0.25]))
b1.apply_translation((-4.5, 12.0, 70))
gold.append(b1)
b2 = cylinder(radius=4.5, height=4.6, sections=48)
b2.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], [0, 1, 0.25]))
b2.apply_translation((-4.5, 11.5, 70))
gold.append(b2)
gold_part = union_all(gold)

# ---------------- NAVY PART (eyes) ----------------
navy = []
for s in (-1, 1):
    d = np.array([s*0.42, 0.82, 0.24])
    d = d / np.linalg.norm(d)
    c = head_c + (head_r - 1.2) * d
    eye = ellipsoid((0, 0, 0), (2.8, 2.4, 4.0), rot=Rz(s*22))
    eye.apply_translation(c)
    navy.append(eye)
navy_part = union_all(navy)

# ---------------- FULL MODEL ----------------
full = union_all([white_part, blue_part, gold_part, navy_part])

# ground the model
full.apply_translation([0, 0, -full.bounds[0][2]])
full_dim = full.extents
print("raw extents:", full_dim)

# scale so total height = 120 mm, ground all parts with the SAME global transform
scale = 120.0 / full_dim[2]
ground = scale_matrix(scale)
full.apply_transform(ground)
z_off = -full.bounds[0][2]
full.apply_translation([0, 0, z_off])
for m in (white_part, blue_part, gold_part, navy_part):
    m.apply_transform(ground)
    m.apply_translation([0, 0, z_off])

print("final extents (mm):", full.extents)

# ---------------- EXPORT ----------------
out = "/workspace/unicorn"
full.export(f"{out}/poney_licorne_complet.stl")
white_part.export(f"{out}/p1_corps_blanc.stl")
blue_part.export(f"{out}/p2_criniere_bleu.stl")
gold_part.export(f"{out}/p3_badge_or.stl")
navy_part.export(f"{out}/p4_yeux_bleu_fonce.stl")

for name, m in [("full", full), ("white", white_part), ("blue", blue_part),
                ("gold", gold_part), ("navy", navy_part)]:
    print(f"{name}: watertight={m.is_watertight} volume={m.volume:.0f}mm3 tris={len(m.faces)}")

# ---------------- BASE WITH ENGRAVED/EMBOSSED TEXT ----------------
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from shapely.geometry import Polygon
from shapely.ops import unary_union

def text_to_mesh(lines, size_mm, height, spacing=1.35):
    import matplotlib.pyplot as plt
    from skimage import measure
    px_per_mm = 12.0
    dpi = 300.0
    W, H = 110.0, 34.0
    pxw, pxh = int(W*px_per_mm), int(H*px_per_mm)
    fig = plt.figure(figsize=(pxw/dpi, pxh/dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    fs = size_mm * px_per_mm * 72.0 / dpi
    total_h = (len(lines) - 1) * size_mm * spacing
    y0 = (H + total_h) / 2 - size_mm * 0.75
    for i, line in enumerate(lines):
        t = ax.text(W/2, y0 - i*size_mm*spacing, line, ha="center", va="baseline",
                    fontsize=fs, family="DejaVu Sans", weight="bold", color="black")
    fig.canvas.draw()
    arr = np.asarray(fig.canvas.buffer_rgba())[:, :, 0]
    plt.close(fig)
    mask = (arr < 128).astype(float)
    pad = np.pad(mask, 2)
    contours = measure.find_contours(pad, 0.5)
    polys = []
    for c in contours:
        ys, xs = (c[:, 0] - 2) / px_per_mm, (c[:, 1] - 2) / px_per_mm
        pts = np.column_stack([xs, ys])
        if len(pts) < 3:
            continue
        p = Polygon(pts).simplify(0.08)
        if not p.is_empty and p.is_valid and p.area > 0.3:
            polys.append(p)
    outers, holes = [], []
    for p in polys:
        cnt = sum(1 for q in polys if q is not p and q.contains(p.representative_point()))
        (holes if cnt % 2 else outers).append(p)
    shape = unary_union(outers)
    if holes:
        shape = shape.difference(unary_union(holes))
    parts = []
    for g in (shape.geoms if hasattr(shape, "geoms") else [shape]):
        if g.geom_type == "Polygon":
            mesh = extrude_polygon(g, height)
            bb = g.bounds
            mesh.apply_translation([- (bb[0]+bb[2])/2, - (bb[1]+bb[3])/2, 0])
            parts.append(mesh)
    return union_all(parts)

base_r = 46.0
base_h = 7.0
base = cylinder(radius=base_r, height=base_h, sections=128)
base.apply_translation((0, 0, base_h / 2))

txt = text_to_mesh(["COMMISSARIAT", "DES ARMEES"], size_mm=10.5, height=1.4, spacing=1.35)
bb = txt.bounds
txt.apply_translation([-(bb[1][0]+bb[0][0])/2, -(bb[1][1]+bb[0][1])/2, base_h])

base_part = union_all([base, txt])
base_part.export(f"{out}/p5_socle_texte.stl")
print("base:", base_part.is_watertight, base_part.extents)

# figures check render
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def render(meshes_colors, fname, elev=10, azim=-90):
    from matplotlib.collections import PolyCollection
    e, a = np.radians(elev), np.radians(azim)
    view = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)])
    up = np.array([0, 0, 1.0])
    right = np.cross(up, view); right /= np.linalg.norm(right)
    vup = np.cross(view, right)
    light = np.array([0.4, -0.6, 0.7]); light /= np.linalg.norm(light)
    fig, ax = plt.subplots(figsize=(10, 10))
    all_tris = []
    for m, col in meshes_colors:
        V, F, N = m.vertices, m.faces, m.face_normals
        facing = N @ view < -1e-6
        tris = V[F[facing]]
        cols_all = np.array(matplotlib.colors.to_rgb(col))
        lam = np.clip(N[facing] @ light, 0, 1)
        cols = np.clip(cols_all * (0.35 + 0.65*lam)[:, None], 0, 1)
        depth = tris.mean(axis=1) @ view
        order = np.argsort(depth)[::-1]
        for i in order:
            t = tris[i]
            xy = np.column_stack([t @ right, t @ vup])
            all_tris.append((depth[i], xy, cols[i]))
    pc = PolyCollection([t[1] for t in all_tris], facecolors=[t[2] for t in all_tris], edgecolors="none", antialiased=False)
    ax.add_collection(pc)
    ax.autoscale(); ax.set_aspect("equal"); ax.axis("off")
    plt.tight_layout(); plt.savefig(fname, dpi=110); plt.close()

render([(white_part, "#f5f5f5"), (blue_part, "#2b6cb0"), (gold_part, "#d4af37"), (navy_part, "#1a365d")],
       f"{out}/apercu_face.png", elev=12, azim=-90)
render([(white_part, "#f5f5f5"), (blue_part, "#2b6cb0"), (gold_part, "#d4af37")],
       f"{out}/apercu_profil.png", elev=8, azim=0)
render([(white_part, "#f5f5f5"), (blue_part, "#2b6cb0"), (gold_part, "#d4af37"), (navy_part, "#1a365d")],
       f"{out}/apercu_3q.png", elev=15, azim=-125)
render([(base_part, "#999999")], f"{out}/apercu_socle.png", elev=50, azim=-90)
print("renders done")
