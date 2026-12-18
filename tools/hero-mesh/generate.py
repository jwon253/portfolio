"""
Generate the hero's mountain line art the way wireframe landscape prints are made:

  1. Terrain: a 3D heightfield of ridged mountains, shaped into a composition (a far range,
     valley walls, a tall wall on the right) with a river valley carved through it.
  2. Mesh: start from a coarse triangulation and keep adding the point where the mesh is
     furthest from the real terrain (measured on screen). Points gather on ridges and peaks,
     flat slopes stay as big faces, and perspective makes near triangles big and far ones small.
  3. Hidden lines: render the mesh with a depth buffer and keep only the visible parts of
     each line, so nearer mountains hide what's behind them.

Writes src/data/heroMesh.json (points, lines, skyline) for src/components/HeroMesh.astro.

Run from the project root (needs Python 3 with numpy, scipy and opencv-python):
    python tools/hero-mesh/generate.py [preview.png]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay

# ---- Composition --------------------------------------------------------------
SEED = 7
rng = np.random.default_rng(SEED)
W, H = 3600, 1000  # drawing size, px: a wide panorama (the hero fits it by height, cropping the sides)
VIEW_W = 1600  # the composition below (x -1..1) spans the middle this many px; the range continues beyond
HORIZON = 0.3  # where the flat horizon would sit (share of the height)
FOCAL = 0.62  # lens: focal length as a share of the width (smaller = wider view)
FAR = 90  # how far the terrain runs (camera height = 1)

# River: course in screen terms as [distance (0 = front, 1 = horizon), x (-1 left .. 1 right)].
RIVER = [(0, 0.06), (0.25, 0.24), (0.5, -0.06), (0.7, -0.26)]
RIVER_WIDTH = 0.13  # half-width up front, as a share of the half-width of the view

# Mountain heights, as px they rise on screen (before the ridged noise takes its share).
# Summits: (x -1..1, distance 0..1, px it rises on screen). Each is a peak whose slopes run
# down in every direction, roughened by the ridged noise.
PEAKS = [
    (-0.28, 0.86, 300), (-0.12, 0.92, 255), (0.04, 0.84, 280), (0.2, 0.9, 235), (0.36, 0.82, 205),
    (-0.88, 0.8, 190), (-0.62, 0.88, 165), (0.6, 0.86, 215), (0.84, 0.92, 255), (1.06, 0.82, 230),
    (-0.5, 0.74, 130), (0.1, 0.78, 120),
    # The range continuing to the sides (seen on wide screens).
    (-1.32, 0.86, 215), (-1.62, 0.92, 250), (-1.95, 0.83, 200), (-2.25, 0.9, 230),
    (1.38, 0.9, 200), (1.68, 0.84, 245), (1.98, 0.91, 215), (2.25, 0.85, 190),
]
FAR_BASE = 80  # lower ridges linking the summits
# Each summit gets 3-5 ridges; one points roughly at the viewer.
PEAK_SPURS = []
for _ in range(len(PEAKS)):
    n = int(rng.integers(3, 6))
    base = -np.pi / 2 + rng.uniform(-0.5, 0.5)
    PEAK_SPURS.append([base + k * 2 * np.pi / n + rng.uniform(-0.35, 0.35) for k in range(n)])
PEAK_WIDTH = 1.25  # slope: base radius / height (bigger = broader peaks)
VALLEY_WALLS = 240  # slopes rising either side of the river
RIGHT_WALL = 400  # the tall wall rising to the top right
LEFT_MASS = 80  # extra height for the mass on the left
MOUNTAIN_SIZE = 16.0  # size of the biggest mountain shapes, in world units
WALL_RIDGES = 2.6  # how many ridges run down the valley walls (more = finer)
OCTAVES = 3  # layers of terrain detail: fewer = smoother slopes, fewer lines

# Mesh detail: a point is added where the mesh is off by more than this many px on screen.
DETAIL_FAR = 5.5
DETAIL_NEAR = 34.0
MAX_POINTS = 28000
# -------------------------------------------------------------------------------

f = FOCAL * VIEW_W
y_h = HORIZON * H
z0 = f / (H - y_h + 40)  # nearest ground sits just below the bottom edge
z1 = FAR
half = (VIEW_W / 2) / f  # half-width of the composition per unit of depth
SPAN = W / VIEW_W  # how far the drawing extends beyond it (x runs -SPAN..SPAN)


def smoothstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- Noise --------------------------------------------------------------------
LAT = 96
lattices = [rng.uniform(-1, 1, (LAT, LAT)) for _ in range(6)]


def noise(k, x, y):
    """Smooth value noise in roughly [-1, 1]."""
    return map_coordinates(lattices[k], [np.mod(y, LAT), np.mod(x, LAT)], order=3, mode='grid-wrap')


def ridged(x, z):
    """Ridged multifractal noise in [0, 1]: sharp crests, smooth valleys."""
    return ridged_raw(x / MOUNTAIN_SIZE, z / MOUNTAIN_SIZE)


def ridged_raw(fx, fz):
    total, amp, weight, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(OCTAVES):
        n = 1 - np.abs(noise(o, fx * 2 ** o + 13.1 * o, fz * 2 ** o + 7.7 * o))
        n = n * n * weight
        weight = np.clip(n * 1.6, 0, 1)
        total = total + n * amp
        norm += amp
        amp *= 0.5
    return np.clip(total / norm * 1.2, 0, 1)


# ---- Terrain ------------------------------------------------------------------
def depth_t(z):
    return np.log(z / z0) / np.log(z1 / z0)


river_end = RIVER[-1][0]


def river_u(t):
    return np.interp(t, [p[0] for p in RIVER], [p[1] for p in RIVER])


def river_w(t):
    return np.where(t < river_end, RIVER_WIDTH * np.clip(1 - t / river_end, 0, 1) ** 0.7 + 0.006, 0.0)


def terrain(u, z):
    """Height (world units) at lateral position u (-1..1 across the view) and depth z."""
    t = depth_t(z)
    x = u * half * z
    d = np.abs(u - river_u(t)) - river_w(t)  # distance from the river bank, in view widths
    open_valley = 1 - smoothstep(river_end - 0.05, river_end + 0.12, t)  # the river's valley fades out in the distance

    R = ridged(x, z)
    # Ridges and gullies on the valley walls, sized relative to the view so near slopes get them too.
    G = ridged_raw(u * WALL_RIDGES + 40, np.log(z) * WALL_RIDGES * 0.8 + 40)
    walls = VALLEY_WALLS * smoothstep(0.0, 0.8, d)
    walls += RIGHT_WALL * smoothstep(0.25, 1.05, u) * (1 - smoothstep(1.5, 2.2, u)) * (1 - smoothstep(0.05, 0.5, t))
    walls += LEFT_MASS * smoothstep(-0.3, -1.0, u) * (1 - smoothstep(-1.5, -2.2, u)) * (1 - smoothstep(0.2, 0.6, t))
    walls = walls * (1 - smoothstep(0.78, 0.92, t)) + FAR_BASE * smoothstep(0.7, 0.85, t)
    carve = np.where(t < river_end + 0.15, smoothstep(0.0, 0.45, d), 1.0)
    carve = carve * open_valley + (1 - open_valley)
    h = walls * z / f * (0.2 + 0.45 * G + 0.35 * R) * carve
    for (pu, pt, prise), spurs in zip(PEAKS, PEAK_SPURS):
        pz = z0 * (z1 / z0) ** pt
        ph = prise * pz / f
        # Slightly warped distance, so slopes aren't perfectly straight.
        wx = x + 0.12 * ph * noise(5, x / ph * 1.3, z / ph * 1.3)
        wz = z + 0.12 * ph * noise(4, x / ph * 1.3 + 31, z / ph * 1.3)
        dx, dz = wx - pu * half * pz, wz - pz
        dist = np.hypot(dx, dz)
        # Ridges run out from the summit: the slope reaches furthest along them.
        ang = np.arctan2(dz, dx)
        along = np.max([np.cos(ang - a) for a in spurs], axis=0)
        reach = ph * PEAK_WIDTH * (0.55 + 0.6 * np.clip(along, 0, 1) ** 6)
        cone = ph * np.clip(1 - dist / reach, 0, 1) ** 1.5  # concave slopes: sharp summits
        h = np.maximum(h, cone * (0.8 + 0.2 * R) * carve)
    water = (d < 0) & (t < river_end)
    return np.where(water, 0.0, h), water


def project(u, z, h):
    """Screen position of a point; also the flat-ground position used for triangulating."""
    x = u * half * z
    sx = W / 2 + f * x / z
    sy = y_h + f * (1 - h) / z
    gy = y_h + f / z
    return sx, sy, gy


# Candidate points: a grid that's even relative to distance (rows get further apart in the
# distance but stay fine enough to catch every peak).
NU, NV = int(380 * SPAN), 440
uu = np.linspace(-1.06 * SPAN, 1.06 * SPAN, NU)
vv = np.linspace(np.log(z0), np.log(z1), NV)
U, V = np.meshgrid(uu, vv)
U, Z = U.ravel(), np.exp(V.ravel())
U = U + rng.uniform(-0.45, 0.45, U.shape) * (uu[1] - uu[0])  # jitter, so triangles aren't in rows
Z = np.clip(Z * np.exp(rng.uniform(-0.45, 0.45, Z.shape) * (vv[1] - vv[0])), z0, z1)
Hc, WATERc = terrain(U, Z)
SX, SY, _ = project(U, Z, Hc)

# ---- Mesh: greedy refinement ----------------------------------------------------
# Start with the frame and the river banks, then keep inserting where the error is largest.
init = set()
for k in range(0, NV, 20):
    init.add(k * NU)
    init.add(k * NU + NU - 1)
for k in range(0, NU, 12):
    init.add(k)
    init.add((NV - 1) * NU + k)
for k in rng.choice(len(U), 120, replace=False):
    init.add(int(k))  # a few random starting points (a regular pattern would show as rows)
pts = list(init)

# River banks: points along each bank, spaced evenly on screen.
bank = []
for side in (-1, 1):
    last = None
    for t in np.linspace(0, river_end, 2000):
        z = z0 * (z1 / z0) ** t
        u = river_u(t) + side * river_w(t)
        sx, sy, gy = project(u, z, 0.0)
        gap = 40 * (1 - t / river_end) + 32
        if last is None or np.hypot(sx - last[0], sy - last[1]) >= gap:
            bank.append((u, z))
            last = (sx, sy)
for pu, pt, _ in PEAKS:
    bank.append((pu, z0 * (z1 / z0) ** pt))  # each summit is a point of the mesh
bank_u = np.array([b[0] for b in bank])
bank_z = np.array([b[1] for b in bank])
U = np.concatenate([U, bank_u])
Z = np.concatenate([Z, bank_z])
Hb, Wb = terrain(bank_u, bank_z)
Hc = np.concatenate([Hc, Hb])
WATERc = np.concatenate([WATERc, np.zeros_like(Wb)])
SX, SY, _ = project(U, Z, Hc)
pts += list(range(len(U) - len(bank_u), len(U)))

threshold = DETAIL_FAR + (DETAIL_NEAR - DETAIL_FAR) * (1 - depth_t(Z)) ** 1.5
# Triangulate on the ground, measured relative to distance: across = x / depth, along = log(depth).
flat = np.column_stack([U * half, np.log(Z)])
in_mesh = np.zeros(len(U), bool)
in_mesh[pts] = True

for it in range(60):
    tri = Delaunay(flat[in_mesh])
    ids = np.nonzero(in_mesh)[0]
    cand = np.nonzero(~in_mesh)[0]
    s = tri.find_simplex(flat[cand])
    ok = s >= 0
    cand, s = cand[ok], s[ok]
    T = tri.transform[s]
    b = np.einsum('nij,nj->ni', T[:, :2], flat[cand] - T[:, 2])
    bary = np.column_stack([b, 1 - b.sum(1)])
    verts = ids[tri.simplices[s]]
    h_interp = (Hc[verts] * bary).sum(1)
    err = np.abs(Hc[cand] - h_interp) * f / Z[cand] / threshold[cand]
    # The worst point in each triangle, if it's off by more than the threshold.
    order = np.lexsort((err, s))
    last = np.r_[s[order][1:] != s[order][:-1], True]
    best = order[last]
    best = best[err[best] > 1]
    if len(best) == 0 or in_mesh.sum() >= MAX_POINTS:
        break
    room = MAX_POINTS - in_mesh.sum()
    best = best[np.argsort(-err[best])][:room]
    in_mesh[cand[best]] = True
print('points', in_mesh.sum(), 'after', it + 1, 'passes')

ids = np.nonzero(in_mesh)[0]
tri = Delaunay(flat[ids])
faces = ids[tri.simplices]
# Drop the water: triangles whose middle lies in the river.
cu = U[faces].mean(1)
cz = np.exp(np.log(Z[faces]).mean(1))
_, wet = terrain(cu, cz)
faces = faces[~wet]

# ---- Hidden lines ---------------------------------------------------------------
SS = 2  # depth buffer resolution (x the drawing)
zbuf = np.zeros((H * SS, W * SS), np.float32)  # stores 1/depth: bigger is nearer
PX, PY, PW = SX * SS, SY * SS, 1 / Z
for a, b, c in faces:
    xs, ys = PX[[a, b, c]], PY[[a, b, c]]
    x0, x1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), W * SS - 1)
    y0, y1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), H * SS - 1)
    if x0 > x1 or y0 > y1:
        continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
    if abs(den) < 1e-9:
        continue
    l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
    l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
    l2 = 1 - l0 - l1
    inside = (l0 >= -0.01) & (l1 >= -0.01) & (l2 >= -0.01)
    w = l0 * PW[a] + l1 * PW[b] + l2 * PW[c]
    region = zbuf[y0:y1 + 1, x0:x1 + 1]
    np.maximum(region, np.where(inside, w, 0), out=region)

edges = set()
for a, b, c in faces:
    for p, q in ((a, b), (b, c), (c, a)):
        edges.add((min(p, q), max(p, q)))

nodes, node_id, out_edges = [], {}, []


def node(key, x, y):
    if key not in node_id:
        node_id[key] = len(nodes)
        nodes.append((round(float(x), 1), round(float(y), 1)))
    return node_id[key]


for p, q in edges:
    L = np.hypot(SX[p] - SX[q], SY[p] - SY[q])
    n = max(2, int(L * 2))
    t = np.linspace(0, 1, n)
    x = SX[p] + (SX[q] - SX[p]) * t
    y = SY[p] + (SY[q] - SY[p]) * t
    w = PW[p] + (PW[q] - PW[p]) * t
    ix = np.clip((x * SS).astype(int), 0, W * SS - 1)
    iy = np.clip((y * SS).astype(int), 0, H * SS - 1)
    onscreen = (x >= -30) & (x <= W + 30) & (y >= -30) & (y <= H + 30)
    vis = onscreen & ((w >= zbuf[iy, ix] * 0.994) | (x < 0) | (x >= W) | (y < 0) | (y >= H))
    # Runs of visible samples become lines; tiny fragments are dropped.
    k = 0
    while k < n:
        if not vis[k]:
            k += 1
            continue
        j = k
        while j + 1 < n and vis[j + 1]:
            j += 1
        if (j - k) / 2 >= 3:
            ka = ('v', p) if k == 0 else ('c', p, q, k)
            kb = ('v', q) if j == n - 1 else ('c', p, q, j)
            out_edges.append((node(ka, x[k], y[k]), node(kb, x[j], y[j])))
        k = j + 1

# Skyline (top of the terrain) for the glow behind the peaks.
covered = zbuf > 0
sky = []
for sx in range(0, W + 1, 8):
    col = covered[:, min(sx * SS, W * SS - 1)]
    top = np.argmax(col) / SS if col.any() else H
    sky.append([sx, round(float(top), 1)])
sky_poly = cv2.approxPolyDP(np.array(sky, np.float32).reshape(-1, 1, 2), 1.5, False).reshape(-1, 2)

out = {
    'width': W,
    'height': H,
    'focus': W / 2 + f * river_u(0.3) * half,  # narrow screens stay centred on the river
    'nodes': [v for p in nodes for v in p],
    'edges': [v for e in out_edges for v in e],
    'sky': [round(float(v), 1) for p in sky_poly for v in p],
}
root = Path(__file__).resolve().parents[2]
(root / 'src/data/heroMesh.json').write_text(json.dumps(out, separators=(',', ':')))
print('lines', len(out_edges), 'points', len(nodes))

if len(sys.argv) > 1:
    img = np.full((H, W, 3), 14, np.uint8)
    for a, b in out_edges:
        cv2.line(img, (int(nodes[a][0]), int(nodes[a][1])), (int(nodes[b][0]), int(nodes[b][1])), (230, 230, 230), 1, cv2.LINE_AA)
    cv2.imwrite(sys.argv[1], img)
