import numpy as np
from PIL import Image
from scipy import ndimage
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import trimesh
import trimesh.repair
import trimesh.creation
import trimesh.boolean
from trimesh.transformations import rotation_matrix
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

IMG = "/mnt/vibefs/uploads/dcd20137-547e-430e-a8c4-fd72bdaf1d7d/JagvkPO1-Poney licorne du Commissariat des Armées.png"
OUT = "/workspace/unicorn"
TARGET_H = 120.0
DS = 4
D_MAX = 16.0
R_DOME = 13.0
T_BASE = 2.0

img = Image.open(IMG).convert("RGB")
a = np.asarray(img).astype(int)
H, W = a.shape[:2]
mx = a.max(2); mn = a.min(2); sat = mx - mn
R, G, B = a[...,0].astype(float), a[...,1].astype(float), a[...,2].astype(float)

dark_lines = mx < 148
dark_lines = ndimage.binary_closing(dark_lines, np.ones((3,3)), iterations=2)
filled = ndimage.binary_fill_holes(dark_lines)
colored = sat >= 14
cand = ndimage.binary_opening(filled | colored, np.ones((3,3)), iterations=1)
lblc, nc = ndimage.label(cand, structure=np.ones((3,3)))
sizec = ndimage.sum(cand, lblc, range(1, nc+1))
char = np.isin(lblc, np.where(sizec > 2000)[0] + 1)
char = ndimage.binary_dilation(char, iterations=3)
char = ndimage.binary_fill_holes(char)

white = char & (mn > 140) & (sat < 45) & (mx > 180)
black = char & (mx < 75) & (sat < 40)
blue  = char & (B > R + 20) & (B > 30) & ~white
gold  = char & (R > 110) & (R > B*1.4) & (G > R*0.45) & (G < R*0.95) & ~white
red   = char & (R > 110) & (G < 90) & (B < 90)
rest  = char & ~white & ~black & ~blue & ~gold & ~red
trait = ndimage.binary_dilation(ndimage.binary_opening(rest, np.ones((3,3)), iterations=2), iterations=1)
dark = black | trait

def clean(m, min_px):
    lbl, n = ndimage.label(m, structure=np.ones((3,3)))
    if n == 0:
        return m
    sz = ndimage.sum(m, lbl, range(1, n+1))
    return np.isin(lbl, np.where(sz >= min_px)[0] + 1)

gold = clean(gold, 150)
red = clean(red, 150)
dark = clean(dark, 60)

ys, xs = np.where(char)
y0c, y1c, x0c, x1c = ys.min(), ys.max(), xs.min(), xs.max()
s = TARGET_H / (y1c - y0c)
crop = lambda m: m[y0c:y1c+1, x0c:x1c+1]
char_c = crop(char)
nr = (char_c.shape[0] // DS) * DS
ncc = (char_c.shape[1] // DS) * DS
char_c = char_c[:nr, :ncc]
cell = DS * s
print(f"scale {s:.5f} mm/px | full-res crop {char_c.shape} | cell {cell:.3f} mm")

char_g = char_c.reshape(nr//DS, DS, ncc//DS, DS).max(axis=(1,3))
char_g = ndimage.binary_closing(char_g, np.ones((3,3)), iterations=1)
char_g = ndimage.binary_fill_holes(char_g)
lbg, nbg = ndimage.label(char_g, structure=np.ones((3,3)))
if nbg > 1:
    szg = ndimage.sum(char_g, lbg, range(1, nbg+1))
    keep = np.where(szg >= 25)[0] + 1
    char_g = np.isin(lbg, keep)
    lbg, nbg = ndimage.label(char_g, structure=np.ones((3,3)))
    if nbg > 1:
        from skimage.draw import line as _skline
        order = np.argsort(ndimage.sum(char_g, lbg, range(1, nbg+1)))[::-1]
        bridges = np.zeros_like(char_g)
        for ii in range(len(order)):
            for jj in range(ii+1, len(order)):
                ca = lbg == order[ii]+1
                cb = lbg == order[jj]+1
                dmin = ndimage.distance_transform_edt(~ca)[cb].min()
                if dmin * cell > 5.0:
                    continue
                db = ndimage.distance_transform_edt(~cb)
                pa = np.argwhere(cb & (ndimage.distance_transform_edt(~ca) <= dmin + 1e-9))[0]
                pb = np.argwhere(ca & (db <= db[ca].min() + 1e-9))[0]
                rr, cc_ = _skline(pa[0], pa[1], pb[0], pb[1])
                bridges[rr, cc_] = True
        bridges = ndimage.binary_dilation(bridges, np.ones((7,7)))
        char_g |= bridges
        print(f"bridges: {nbg} comps -> {ndimage.label(char_g, structure=np.ones((3,3)))[1]} comp")
nz, nx = char_g.shape
print(f"grid {nz}x{nx} | components {nbg} -> kept {ndimage.label(char_g)[1]}")

dist_px = ndimage.distance_transform_edt(char_g)
dome = D_MAX * np.sqrt(np.clip(dist_px * cell / R_DOME, 0, 1))

def grid_mean(m):
    g = crop(m)[:nr, :ncc]
    return g.reshape(nr//DS, DS, ncc//DS, DS).mean(axis=(1,3))

adds = np.zeros_like(dome)
for m, e in [(blue, 1.2), (dark, 0.8), (gold, 1.2), (red, 1.2)]:
    adds += np.where(grid_mean(m) > 0.35, e, 0.0)
Zcell = dome + adds

# ---- text line detection (before meshing, for the raised band) ----
zone = np.zeros_like(white); zone[500:700, 560:900] = True
wl = white & zone
lblw, nw = ndimage.label(wl, structure=np.ones((3,3)))
sw = ndimage.sum(wl, lblw, range(1, nw+1))
letters = []
for i in range(nw):
    if sw[i] < 100 or sw[i] > 800:
        continue
    yy, xx = np.where(lblw == i+1)
    h_, w_ = yy.max()-yy.min(), xx.max()-xx.min()
    if not (15 <= h_ <= 40 and 5 <= w_ <= 45):
        continue
    letters.append((xx.mean(), yy.mean(), xx.min(), xx.max()))
SLOPE = 0.204
tv = np.array([l[1] + SLOPE*l[0] for l in letters])
order = np.argsort(tv)
groups, cur = [], [order[0]]
for k in order[1:]:
    if tv[k] - tv[cur[-1]] > 20:
        groups.append(cur); cur = []
    cur.append(k)
groups.append(cur)
groups.sort(key=len, reverse=True)
line1 = [letters[k] for k in groups[0]]
line2 = [letters[k] for k in groups[1]]

def line_params(line):
    cx = np.mean([l[0] for l in line]); cy = np.mean([l[1] for l in line])
    wpx = max(l[3] for l in line) - min(l[2] for l in line)
    return cx, cy, wpx

(cx1, cy1, w1), (cx2, cy2, w2) = line_params(line1), line_params(line2)
print(f"text lines: ({cx1:.0f},{cy1:.0f}) w{w1}px | ({cx2:.0f},{cy2:.0f}) w{w2}px")

ANG = np.degrees(np.arctan(SLOPE))
band_rects = []
for cx_px, cy_px, wpx in [(cx1, cy1, w1), (cx2, cy2, w2)]:
    cx_mm, cz_mm = (cx_px - x0c) * s, (y1c - cy_px) * s
    w_mm, h_mm = wpx * s + 5.0, 8.0
    r = box(cx_mm - w_mm/2, cz_mm - h_mm/2, cx_mm + w_mm/2, cz_mm + h_mm/2)
    band_rects.append(shapely.affinity.rotate(r, ANG, origin=(cx_mm, cz_mm)))
band_u = unary_union(band_rects)
cc_i, cc_j = np.mgrid[0:nz, 0:nx]
band_x = cc_j * cell
band_z = (nz - cc_i) * cell
band_mask = shapely.contains_xy(band_u, band_x, band_z) & char_g.astype(bool)
band_level = Zcell[band_mask].max()
print(f"text band cells {band_mask.sum()} | band level {band_level:.1f}mm (surface range {Zcell[band_mask].min():.1f}-{band_level:.1f})")
Zcell = np.where(band_mask, np.maximum(Zcell, band_level), Zcell)

pad = np.pad(Zcell, 1, constant_values=0.0)
Zn = np.full((nz+1, nx+1), 0.0)
for di in (0, 1):
    for dj in (0, 1):
        Zn = np.maximum(Zn, pad[di:di+nz+1, dj:dj+nx+1])
Ztop = Zn + T_BASE

verts = []
top_id = np.empty((nz+1, nx+1), int)
bot_id = np.empty((nz+1, nx+1), int)
for i in range(nz+1):
    for j in range(nx+1):
        top_id[i, j] = len(verts); verts.append((j*cell, Ztop[i, j], (nz - i)*cell))
for i in range(nz+1):
    for j in range(nx+1):
        bot_id[i, j] = len(verts); verts.append((j*cell, 0.0, (nz - i)*cell))

faces = []
inside = char_g.astype(bool)
def quad_top(i, j):
    a, b, c, d = top_id[i,j], top_id[i+1,j], top_id[i+1,j+1], top_id[i,j+1]
    faces.append((a, c, b)); faces.append((a, d, c))
def quad_bot(i, j):
    a, b, c, d = bot_id[i,j], bot_id[i+1,j], bot_id[i+1,j+1], bot_id[i,j+1]
    faces.append((a, b, c)); faces.append((a, c, d))
def wall_n(i, j):
    t0, t1 = top_id[i,j], top_id[i,j+1]
    b0, b1 = bot_id[i,j], bot_id[i,j+1]
    faces.append((t0, t1, b1)); faces.append((t0, b1, b0))
def wall_s(i, j):
    t0, t1 = top_id[i+1,j], top_id[i+1,j+1]
    b0, b1 = bot_id[i+1,j], bot_id[i+1,j+1]
    faces.append((t0, b1, t1)); faces.append((t0, b0, b1))
def wall_w(i, j):
    t0, t1 = top_id[i,j], top_id[i+1,j]
    b0, b1 = bot_id[i,j], bot_id[i+1,j]
    faces.append((t0, b1, t1)); faces.append((t0, b0, b1))
def wall_e(i, j):
    t0, t1 = top_id[i,j+1], top_id[i+1,j+1]
    b0, b1 = bot_id[i,j+1], bot_id[i+1,j+1]
    faces.append((t0, t1, b1)); faces.append((t0, b1, b0))

for i in range(nz):
    for j in range(nx):
        if not inside[i, j]:
            continue
        quad_top(i, j)
        quad_bot(i, j)
        if i == 0 or not inside[i-1, j]:
            wall_n(i, j)
        if i == nz-1 or not inside[i+1, j]:
            wall_s(i, j)
        if j == 0 or not inside[i, j-1]:
            wall_w(i, j)
        if j == nx-1 or not inside[i, j+1]:
            wall_e(i, j)

base = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
base.merge_vertices()
e = base.edges_sorted
uq, cnt = np.unique(e, axis=0, return_counts=True)
print(f"base: bnd {(cnt==1).sum()} nm {(cnt>2).sum()} faces {len(base.faces)}")
trimesh.repair.fix_normals(base)
print("base: watertight", base.is_watertight, "volume", round(base.volume), "tris", len(base.faces))

# ---- text ----
def text_line_polys(text, cx_px, cy_px, wpx):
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
        cnt2 = sum(1 for q in rings if q is not p and q.contains(p.representative_point()))
        (holes if cnt2 % 2 else outers).append(p)
    shapes = []
    for o in outers:
        hs = [h for h in holes if o.buffer(0.1).contains(h.representative_point())]
        shapes.append(Polygon(o.exterior, [h.exterior for h in hs]))
    u = unary_union(shapes)
    sc = (wpx * s) / u.bounds[2]
    u = shapely.affinity.scale(u, xfact=sc, yfact=sc, origin=(0, 0))
    u = shapely.affinity.rotate(u, ANG, origin=(0, 0))
    cx, cy = (cx_px - x0c) * s, (y1c - cy_px) * s
    u = shapely.affinity.translate(u, cx - (u.bounds[0]+u.bounds[2])/2, cy - (u.bounds[1]+u.bounds[3])/2)
    return [g for g in (u.geoms if hasattr(u, "geoms") else [u]) if g.area > 0.3]

text_polys = text_line_polys("COMMISSARIAT", cx1, cy1, w1) + \
             text_line_polys("DES ARMEES", cx2, cy2, w2)
all_text = unary_union(text_polys)
print("text area mm2:", round(all_text.area, 1))

z_base = band_level + T_BASE - 1.0
z_tip = band_level + T_BASE + 2.2
print(f"text prism: base {z_base:.1f} tip {z_tip:.1f}")

prisms = []
for g in text_polys:
    p = trimesh.creation.extrude_polygon(g, height=z_tip - z_base)
    p.apply_transform(rotation_matrix(np.radians(90), [1, 0, 0]))
    p.apply_translation([0, z_tip, 0])
    prisms.append(p)

final = trimesh.boolean.union([base] + prisms, engine="manifold")
print("union: watertight", final.is_watertight, "volume", round(final.volume), "tris", len(final.faces))

rot = rotation_matrix(np.radians(-90), [1, 0, 0])
final.apply_transform(rot)
final.apply_translation([0, 0, -final.bounds[0][2]])
print("final extents:", np.round(final.extents, 1))
final.export(f"{OUT}/v4_poney_licorne_relief.stl")

# ---- renders ----
def zbuf_render(mesh, fname, view=None, res=900, crop=None, light=None):
    if view is None:
        view = np.array([0, 0, -1.0])
    view = np.asarray(view, float); view /= np.linalg.norm(view)
    up = np.array([0, 1.0, 0])
    right = np.cross(view, up); right /= np.linalg.norm(right)
    vup = np.cross(right, view)
    if light is None:
        light = 0.85*view + 0.35*vup
    light = np.asarray(light, float); light /= np.linalg.norm(light)
    V, F = mesh.vertices, mesh.faces
    P = np.column_stack([V@right, V@vup]); D = V@view
    if crop is None:
        mn_, mx_ = P.min(0), P.max(0)
    else:
        mc = (V[:,0] > crop[0]) & (V[:,0] < crop[1]) & (V[:,1] > crop[2]) & (V[:,1] < crop[3])
        if mc.sum() == 0:
            raise ValueError("empty crop")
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

zbuf_render(final, f"{OUT}/v4_face.png", view=(0, 0, -1), light=(-0.5, -0.4, -0.75))
zbuf_render(final, f"{OUT}/v4_trois_quarts.png", view=(0.55, 0.25, -1))
zbuf_render(final, f"{OUT}/v4_zoom_texte.png", view=(0, 0, -1), res=900,
            crop=(45, 85, 45, 72), light=(-0.85, -0.2, -0.5))
print("renders done")
