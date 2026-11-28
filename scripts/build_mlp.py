import numpy as np
import trimesh
import trimesh.creation
import trimesh.boolean
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "/workspace/unicorn"
TARGET_H = 120.0

parts = []
relief_parts = []

def ellipsoid(c, r, subdiv=4):
    m = trimesh.creation.icosphere(subdivisions=subdiv, radius=1.0)
    m.apply_transform(np.diag([r[0], r[1], r[2], 1.0]))
    m.apply_translation(c)
    return m

def chain(points_radii):
    return [ellipsoid(p, r) for p, r in points_radii]

# ---- body ----
parts.append(ellipsoid((0, 0, 52), (26, 16, 17)))

# ---- legs ----
for sx in (1, -1):
    for sy in (1, -1):
        r = 5.5 if sx > 0 else 6.5
        leg = trimesh.creation.cylinder(radius=r, height=46, sections=48)
        leg.apply_translation((15*sx, 8.5*sy, 20))
        parts.append(leg)
        foot = ellipsoid((15*sx, 8.5*sy, 1.5), (r, r, 3.5))
        parts.append(foot)

# ---- neck ----
parts += chain([((14, 0, 60), (9, 9, 9)),
                ((18, 0, 68), (8.5, 8.5, 8.5)),
                ((23, 0, 78), (8.3, 8.3, 8.3)),
                ((26.5, 0, 87), (8, 8, 8))])

# ---- head ----
head_c = (31, 0, 95)
head_r = (15, 13, 12.5)
parts.append(ellipsoid(head_c, head_r))
muzzle = ellipsoid((43, 0, 89.5), (8.5, 6.5, 5.5))
parts.append(muzzle)

# nostrils (subtracted later)
nostril1 = ellipsoid((48.5, 2.8, 90.5), (1.6, 1.6, 1.6), subdiv=3)
nostril2 = ellipsoid((48.5, -2.8, 90.5), (1.6, 1.6, 1.6), subdiv=3)
muzzle = trimesh.boolean.difference([muzzle, nostril1, nostril2], engine="manifold")
parts[-1] = muzzle

# ---- ears ----
for x, tilt in ((25, 20), (36, -20)):
    ear = trimesh.creation.cone(radius=4.2, height=10, sections=32)
    ear.apply_transform(trimesh.transformations.rotation_matrix(np.radians(tilt), (0, 1, 0)))
    ear.apply_translation((x, 0, 106.5))
    parts.append(ear)

# ---- horn ----
horn = trimesh.creation.cone(radius=3.4, height=17, sections=32)
horn.apply_transform(trimesh.transformations.rotation_matrix(np.radians(10), (0, -1, 0)))
horn.apply_translation((30.5, 0, 106))
parts.append(horn)

# ---- eyes ----
for sy in (1, -1):
    parts.append(ellipsoid((37, 10.8*sy, 97.5), (6, 2.8, 7.5)))
    parts.append(ellipsoid((39.5, 11.6*sy, 96.5), (2.6, 2.2, 4)))

# ---- mane (crest + forelock) ----
parts += chain([((22, 0, 107), (6, 6, 6)),
                ((17, 0, 100), (7, 7, 7)),
                ((12.5, 0, 92), (7.5, 7.5, 7.5)),
                ((8, 0, 84), (8, 8, 8)),
                ((3.5, 0, 76), (8, 8, 8)),
                ((-1, 0, 69), (8, 8, 8)),
                ((26, 0, 109), (5, 5, 5)),
                ((30.5, 0, 111.5), (4.5, 4.5, 4.5)),
                ((34, 0, 108.5), (4, 4, 4))])

# ---- tail ----
parts += chain([((-27.5, 0, 61), (7, 7, 7)),
                ((-31, 0, 53), (6.5, 6.5, 6.5)),
                ((-33, 0, 45), (6, 6, 6)),
                ((-34, 0, 37), (5.5, 5.5, 5.5)),
                ((-34, 0, 29.5), (5, 5, 5))])

# ---- saddle blanket (band around barrel) ----
outer = ellipsoid((0, 0, 52), (29.5, 19.5, 20.5))
inner = ellipsoid((0, 0, 52), (26.5, 16.5, 17.5))
band = trimesh.boolean.difference([outer, inner], engine="manifold")
zbox = trimesh.creation.box((200, 200, 120))
zbox.apply_translation((0, 0, 106))
band = trimesh.boolean.intersection([band, zbox], engine="manifold")
parts.append(band)

# ---- relief text on the saddle ----
S = TARGET_H
def text_polys(text, wmm):
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    tp = TextPath((0, 0), text, size=10, prop=fp)
    rings = []
    for poly in tp.to_polygons():
        if len(poly) < 3:
            continue
        p = Polygon(poly).buffer(0)
        if not p.is_empty:
            rings.append(p)
    outers, holes = [], []
    for p in rings:
        cnt = sum(1 for q in rings if q is not p and q.contains(p.representative_point()))
        (holes if cnt % 2 else outers).append(p)
    shapes = []
    for o in outers:
        hs = [h for h in holes if o.buffer(0.1).contains(h.representative_point())]
        shapes.append(Polygon(o.exterior, [h.exterior for h in hs]))
    u = unary_union(shapes)
    sc = wmm / u.bounds[2]
    u = shapely.affinity.scale(u, xfact=sc, yfact=sc, origin=(0, 0))
    return [g for g in (u.geoms if hasattr(u, "geoms") else [u]) if g.area > 0.05]

def place_xz(polys, cx, cz):
    x0 = min(g.bounds[0] for g in polys); x1 = max(g.bounds[2] for g in polys)
    z0 = min(g.bounds[1] for g in polys); z1 = max(g.bounds[3] for g in polys)
    dx = cx - (x0 + x1) / 2; dz = cz - (z0 + z1) / 2
    return [shapely.affinity.translate(g, dx, dz) for g in polys]

def mirror_x(polys):
    out = []
    for g in polys:
        g = shapely.affinity.scale(g, xfact=-1, yfact=1, origin=(0, 0))
        out.append(g)
    return out

# extrude along -y: rotate +90 about X maps (x,y,h)->(x,-h,y): z upright, extrusion -y
def relief_solid(polys, y_tip, depth, trim_ell_c, trim_ell_r):
    solids = []
    for g in polys:
        p = trimesh.creation.extrude_polygon(g, height=depth)
        p.apply_transform(trimesh.transformations.rotation_matrix(np.radians(90), (1, 0, 0)))
        p.apply_translation((0, y_tip, 0))
        solids.append(p)
    rs = trimesh.boolean.union(solids, engine="manifold")
    trim = ellipsoid(trim_ell_c, trim_ell_r)
    rs = trimesh.boolean.intersection([rs, trim], engine="manifold")
    return rs

def mirrored(mesh):
    m2 = mesh.copy()
    m2.apply_transform(np.diag([1, -1, 1, 1]))
    return m2

BARREL_C = (0, 0, 52)
BAND_ADD = 5.0
trim_c = BARREL_C
trim_r = (26 + BAND_ADD, 16 + BAND_ADD, 17 + BAND_ADD)

l1 = place_xz(text_polys("COMMISSARIAT", 23.0), 2.0, 58.3)
l2 = place_xz(text_polys("DES ARMÉES", 18.5), 2.0, 52.6)
text_plus = relief_solid(mirror_x(l1 + l2), 22.0, 18.0, trim_c, trim_r)
text_minus = relief_solid(l1 + l2, -4.0, 18.0, trim_c, trim_r)
parts.append(text_plus)
parts.append(text_minus)

# ---- flank stars (cutie mark) ----
def star_polys(cx, cz, R, r):
    pts = []
    for i in range(10):
        ang = np.pi/2 + i*np.pi/5
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad*np.cos(ang), cz + rad*np.sin(ang)))
    p = Polygon(pts).buffer(0)
    return [p]

star_l = place_xz(star_polys(0, 0, 4.8, 2.0), -14, 41)
star_solid = relief_solid(star_l, 13.0, 12.0, BARREL_C, (26+1.4, 16+1.4, 17+1.4))
parts.append(star_solid)
parts.append(mirrored(star_solid))

print("union of", len(parts), "parts ...")
final = trimesh.boolean.union(parts, engine="manifold")
print("final: watertight", final.is_watertight, "volume", round(final.volume), "tris", len(final.faces))

final.apply_scale(TARGET_H / final.extents[2])
final.apply_translation((0, 0, -final.bounds[0][2]))
print("extents:", np.round(final.extents, 1))
final.export(f"{OUT}/mlp_commissariat_120mm.stl")

# ---- renders ----
def zbuf_render(mesh, fname, view, res=900, up=(0, 0, 1.0), light=None, crop_box=None):
    view = np.asarray(view, float); view /= np.linalg.norm(view)
    up = np.asarray(up, float)
    right = np.cross(view, up); right /= np.linalg.norm(right)
    vup = np.cross(right, view)
    if light is None:
        light = 0.85*view + 0.35*vup
    light = np.asarray(light, float); light /= np.linalg.norm(light)
    V, F = mesh.vertices, mesh.faces
    P = np.column_stack([V@right, V@vup]); D = V@view
    if crop_box is None:
        mn_, mx_ = P.min(0), P.max(0)
    else:
        cb = np.asarray(crop_box, float)
        mc = (V[:,0] > cb[0]) & (V[:,0] < cb[1]) & (V[:,1] > cb[2]) & (V[:,1] < cb[3]) & \
             (V[:,2] > cb[4]) & (V[:,2] < cb[5])
        mn_, mx_ = P[mc].min(0), P[mc].max(0)
    span = (mx_-mn_).max()*1.08; c = (mn_+mx_)/2
    Pp = (P-c)/span*res + res/2
    im_ = np.ones((res,res,3)); zbuf = np.full((res,res), -1e9)
    tri_p = Pp[F]; tri_d = D[F]
    N3 = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]])
    ln3 = np.linalg.norm(N3,axis=1); ln3[ln3==0]=1
    lam = np.clip((N3/ln3[:,None]) @ light, 0, 1)
    gcol = np.clip(0.18 + 0.82*lam, 0, 1)
    for i in range(len(F)):
        p = tri_p[i]; d = tri_d[i].mean()
        xa, xb = int(p[:,0].min()), int(np.ceil(p[:,0].max()))+1
        ya, yb = int(p[:,1].min()), int(np.ceil(p[:,1].max()))+1
        xa, ya = max(xa,0), max(ya,0); xb, yb = min(xb,res), min(yb,res)
        if xb<=xa or yb<=ya: continue
        gx, gy = np.meshgrid(np.arange(xa,xb)+0.5, np.arange(ya,yb)+0.5)
        v0 = p[1]-p[0]; v1 = p[2]-p[0]
        den = v0[0]*v1[1]-v0[1]*v1[0]
        if abs(den) < 1e-12: continue
        qx = gx-p[0,0]; qy = gy-p[0,1]
        u = (qx*v1[1]-qy*v1[0])/den
        v = (qy*v0[0]-qx*v0[1])/den
        ins = (u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
        if not ins.any(): continue
        sub = zbuf[ya:yb, xa:xb]
        upd = ins & (d > sub)
        sub[upd] = d
        im_[ya:yb, xa:xb][upd] = gcol[i]
    plt.imsave(fname, im_[::-1])

zbuf_render(final, f"{OUT}/mlp_profil.png", view=(0, 1, 0.25), light=(-0.7, 0.2, 0.6))
zbuf_render(final, f"{OUT}/mlp_trois_quarts.png", view=(1, 1, 0.35))
zbuf_render(final, f"{OUT}/mlp_face.png", view=(1, 0, 0.25), light=(0.6, -0.6, 0.5))
saddle_box = (-20, 20, 10, 26, 44, 66)
zbuf_render(final, f"{OUT}/mlp_selle_gauche.png", view=(0.15, 1, 0.12), light=(0.2, -0.9, 0.35), crop_box=saddle_box)
zbuf_render(final, f"{OUT}/mlp_selle_droite.png", view=(0.15, -1, 0.12), light=(0.2, 0.9, 0.35), crop_box=saddle_box)
head_box = (12, 55, -16, 16, 78, 126)
zbuf_render(final, f"{OUT}/mlp_tete_gauche.png", view=(0.55, 1, 0.3), light=(0.3, -0.8, 0.5), crop_box=head_box)
zbuf_render(final, f"{OUT}/mlp_dos.png", view=(-1, 0, 0.25))
print("renders done")
