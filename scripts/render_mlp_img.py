import numpy as np, trimesh, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFilter

src = open("build_mlp.py").read()
src = src.replace("final = trimesh.boolean.union(parts, engine=\"manifold\")", "import sys; sys.exit(0)")
ns = {}
try:
    exec(compile(src, "build_mlp.py", "exec"), ns)
except SystemExit:
    pass
parts = ns["parts"]
assert len(parts) == 40, len(parts)

WHITE  = np.array([0.94, 0.95, 0.96])
PINK   = np.array([0.95, 0.78, 0.80])
BLUE   = np.array([0.16, 0.30, 0.62])
NAVY   = np.array([0.10, 0.16, 0.38])
GOLD   = np.array([0.85, 0.68, 0.22])
EYEDRK = np.array([0.08, 0.12, 0.30])

colors = {}
colors[0] = WHITE
for i in range(1, 9): colors[i] = WHITE
for i in range(9, 14): colors[i] = WHITE
colors[14] = PINK
colors[15] = colors[16] = WHITE
colors[17] = colors[19] = WHITE
colors[18] = colors[20] = EYEDRK
for i in range(21, 35): colors[i] = BLUE
colors[35] = NAVY
colors[36] = colors[37] = GOLD
colors[38] = colors[39] = GOLD

s = 120.0 / 119.0
scaled = []
for p in parts:
    q = p.copy()
    q.apply_scale(s)
    scaled.append(q)
zmin = min(q.bounds[0][2] for q in scaled)
Vs, Fs, VNs, FCs = [], [], [], []
voff = 0
for i, q in enumerate(scaled):
    q.apply_translation((0, 0, -zmin))
    V = q.vertices
    VN = np.asarray(q.vertex_normals, float)
    F = q.faces + voff
    Vs.append(V); VNs.append(VN); Fs.append(F)
    FCs.append(np.tile(colors[i], (len(F), 1)))
    voff += len(V)
V = np.vstack(Vs); VN = np.vstack(VNs); F = np.vstack(Fs); FC = np.vstack(FCs)
print("total tris", len(F))

def render(view, light, fname, res=1300, crop_box=None, ss=2):
    view = np.asarray(view, float); view /= np.linalg.norm(view)
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(view, up); right /= np.linalg.norm(right)
    vup = np.cross(right, view)
    l = np.asarray(light, float); l /= np.linalg.norm(l)
    R = res * ss
    P = np.column_stack([V @ right, V @ vup])
    D = V @ view
    if crop_box is None:
        fmask = np.ones(len(F), bool)
        vmask = np.ones(len(V), bool)
    else:
        cb = np.asarray(crop_box, float)
        ctr = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3
        fmask = (ctr[:, 0] > cb[0]) & (ctr[:, 0] < cb[1]) & (ctr[:, 1] > cb[2]) & \
                (ctr[:, 1] < cb[3]) & (ctr[:, 2] > cb[4]) & (ctr[:, 2] < cb[5])
        vmask = (V[:, 0] > cb[0]) & (V[:, 0] < cb[1]) & (V[:, 1] > cb[2]) & \
                (V[:, 1] < cb[3]) & (V[:, 2] > cb[4]) & (V[:, 2] < cb[5])
    Fc = F[fmask]
    mcs = np.where(vmask)[0]
    mn_, mx_ = P[mcs].min(0), P[mcs].max(0)
    span = (mx_ - mn_).max() * 1.10
    c = (mn_ + mx_) / 2
    Pp = (P - c) / span * R + R / 2
    zbuf = np.full((R, R), -1e9, np.float32)
    col = np.ones((R, R, 3), np.float32)
    cov = np.zeros((R, R), np.float32)
    tri_p = Pp[Fc]; tri_d = D[Fc]
    fn = np.cross(V[Fc[:, 1]] - V[Fc[:, 0]], V[Fc[:, 2]] - V[Fc[:, 0]])
    fnl = np.linalg.norm(fn, axis=1); fnl[fnl == 0] = 1
    fn /= fnl[:, None]
    h = l - view; h /= np.linalg.norm(h)
    n0, n1, n2 = VN[Fc[:, 0]], VN[Fc[:, 1]], VN[Fc[:, 2]]
    FCc = FC[fmask]
    for i in range(len(Fc)):
        if fn[i] @ view < 0:
            continue
        p = tri_p[i]
        xa, xb = int(p[:, 0].min()), int(np.ceil(p[:, 0].max())) + 1
        ya, yb = int(p[:, 1].min()), int(np.ceil(p[:, 1].max())) + 1
        xa, ya = max(xa, 0), max(ya, 0); xb, yb = min(xb, R), min(yb, R)
        if xb <= xa or yb <= ya:
            continue
        gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
        v0 = p[1] - p[0]; v1 = p[2] - p[0]
        den = v0[0] * v1[1] - v0[1] * v1[0]
        if abs(den) < 1e-12:
            continue
        qx = gx - p[0, 0]; qy = gy - p[0, 1]
        u = (qx * v1[1] - qy * v1[0]) / den
        v = (qy * v0[0] - qx * v0[1]) / den
        ins = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        if not ins.any():
            continue
        d = tri_d[i].mean()
        sub = zbuf[ya:yb, xa:xb]
        upd = ins & (d > sub)
        if not upd.any():
            continue
        w0 = (1 - u - v); w1 = u; w2 = v
        nx = w0 * n0[i, 0] + w1 * n1[i, 0] + w2 * n2[i, 0]
        ny = w0 * n0[i, 1] + w1 * n1[i, 1] + w2 * n2[i, 1]
        nz = w0 * n0[i, 2] + w1 * n1[i, 2] + w2 * n2[i, 2]
        nl = np.sqrt(nx * nx + ny * ny + nz * nz); nl[nl == 0] = 1
        nx /= nl; ny /= nl; nz /= nl
        lam = np.clip(nx * l[0] + ny * l[1] + nz * l[2], 0, 1)[upd]
        sp = (np.clip(nx * h[0] + ny * h[1] + nz * h[2], 0, 1) ** 28 * 0.45)[upd]
        base = FCc[i]
        sh = (0.38 + 0.70 * lam)[:, None] * base[None, :] + sp[:, None] * np.array([1.0, 0.98, 0.9])
        sub[upd] = d
        col[ya:yb, xa:xb][upd] = sh.astype(np.float32)
        cov[ya:yb, xa:xb][upd] = 1.0
    top = np.array([0.55, 0.57, 0.60]); bot = np.array([0.84, 0.85, 0.87])
    t = (np.arange(R)[:, None] / R)
    bg = (top[None, :] * (1 - t[::-1]) + bot[None, :] * t[::-1])
    bg = np.repeat(bg[:, None, :], R, axis=1).astype(np.float32)
    if crop_box is None:
        sh_img = Image.new("L", (R, R), 0)
        dr = ImageDraw.Draw(sh_img)
        th = np.linspace(0, 2 * np.pi, 90)
        gp = np.column_stack([3 + 28 * np.cos(th), 2 + 19 * np.sin(th), np.zeros(90)])
        gp2 = np.column_stack([gp @ right, gp @ vup])
        gs = (gp2 - c) / span * R + R / 2
        dr.ellipse([gs[:, 0].min(), gs[:, 1].min(), gs[:, 0].max(), gs[:, 1].max()], fill=235)
        sh_img = sh_img.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(R // 60))
        sha = np.asarray(sh_img, np.float32) / 255.0 * 0.5
        bg *= (1 - sha[:, :, None])
    out = bg * (1 - cov[:, :, None]) + col * cov[:, :, None]
    out = out[::-1]
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))
    im = im.resize((res, res), Image.LANCZOS)
    im.save(fname)
    print("saved", fname)

hero_v, hero_l = (1.0, 1.15, 0.42), (0.45, 0.65, 0.8)
render(hero_v, hero_l, "mlp_rendu_heros.png")
render((0, 1, 0.18), (-0.2, 0.55, 0.85), "mlp_rendu_profil.png")
render((1, 0.12, 0.22), (0.6, 0.1, 0.8), "mlp_rendu_face.png")
sbox = (-18, 16, 10, 25, 44, 70)
render((0.12, 1, 0.1), (0.2, 0.85, 0.55), "mlp_rendu_selle.png", res=1000, crop_box=sbox)
