"""Turn a hand-traced line drawing (SVG of straight red lines) into src/data/heroMesh.json.

Usage (from the project root):
    python tools/hero-mesh/from-svg.py [tools/hero-mesh/traced.svg]

- Line ends closer than SNAP px are merged into one point, so lines that meet move together.
- Joins the tracing missed are repaired: corners drawn twice (JOIN) are merged, and a
  line end touching nothing is attached to the nearest corner or line within REACH, and a
  line that overshoots another by under OVERSHOOT px is cut to end on it.
- The hero shows the whole drawing height (zooming in up to CROP times, which trims the
  foreground at the bottom) and centres it; narrow screens crop the sides around the river.
- The skyline (top outline) is saved for the glow behind the peaks, and the summits on it
  for the hover path to the nearest peak.
"""
import json, math, re, sys
from pathlib import Path

SNAP = 2.0      # px: line ends closer than this become the same point
JOIN = 5.0      # px: separate corners closer than this are joined (a corner drawn twice)
REACH = 12.0    # px: a loose line end is attached to the nearest corner or line this close
OVERSHOOT = 6.0 # px: a line crossing another this close to its end is cut to meet it
BORDER = 8.0    # px: line ends this close to the drawing's edge are left loose
EDGE = 13.0     # px: points this close to the left/right border are put exactly on it
MIRROR = False  # add flipped copies left and right (looks like a kaleidoscope; off)
CROP = 1.0      # how far the hero may zoom past fitting the full height (above 1 trims the bottom)

src = Path(sys.argv[1] if len(sys.argv) > 1 else 'tools/hero-mesh/traced.svg')
svg = src.read_text(encoding='utf-8')

segs = []
for m in re.finditer(r'<path stroke="#ff0000"[^>]*?d="m([-\d.]+) ([-\d.]+)l([-\d.]+) ([-\d.]+)"', svg):
    x, y, dx, dy = map(float, m.groups())
    segs.append(((x, y), (x + dx, y + dy)))

# --- merge nearby line ends into shared points -------------------------------
pts = []
def point(p):
    for i, q in enumerate(pts):
        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < SNAP * SNAP:
            return i
    pts.append(list(p))
    return len(pts) - 1

edges = set()
for a, b in segs:
    i, j = point(a), point(b)
    if i != j:
        edges.add((min(i, j), max(i, j)))

# --- repair joins the tracing missed ------------------------------------------
def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])

def neighbours():
    nb = {i: set() for i in range(len(pts))}
    for i, j in edges:
        nb[i].add(j); nb[j].add(i)
    return nb

def merge(keep, drop):
    """Replace point `drop` with `keep` in every line."""
    global edges
    out = set()
    for i, j in edges:
        i = keep if i == drop else i
        j = keep if j == drop else j
        if i != j:
            out.add((min(i, j), max(i, j)))
    edges = out

bx0 = min(p[0] for p in pts); bx1 = max(p[0] for p in pts); by1 = max(p[1] for p in pts)
def on_border(p):
    return p[0] - bx0 < BORDER or bx1 - p[0] < BORDER or by1 - p[1] < BORDER

joined = attached = 0
# 1. two separate points almost on top of each other are one corner drawn twice
changed = True
while changed:
    changed = False
    nb = neighbours()
    live = [i for i in nb if nb[i]]
    for x in live:
        for y in live:
            if x < y and y not in nb[x] and nb[y] and dist(pts[x], pts[y]) < JOIN:
                merge(x, y); joined += 1; changed = True
                break
        if changed:
            break

# 2. a line end that touches nothing else: attach it to the nearest point or line
nb = neighbours()
for e in [i for i in nb if len(nb[i]) == 1 and not on_border(pts[i])]:
    if len(nb[e]) != 1:
        continue
    (a,) = nb[e]
    best = None
    for n in nb:
        if n not in (e, a) and nb[n] and n not in nb[a]:
            d = dist(pts[e], pts[n])
            if d < REACH and (best is None or d < best[0]):
                best = (d, 'point', n)
    for i, j in edges:
        if e in (i, j):
            continue
        P, Q = pts[i], pts[j]
        vx, vy = Q[0] - P[0], Q[1] - P[1]
        L2 = vx * vx + vy * vy
        if L2 == 0:
            continue
        t = ((pts[e][0] - P[0]) * vx + (pts[e][1] - P[1]) * vy) / L2
        if 0.08 < t < 0.92:
            foot = (P[0] + t * vx, P[1] + t * vy)
            d = dist(pts[e], foot)
            # prefer an existing corner unless the line is clearly closer
            if d < REACH and (best is None or d + 3 < best[0]):
                best = (d, 'line', (i, j), foot)
    if best is None:
        continue
    if best[1] == 'point':
        merge(best[2], e)
    else:
        i, j = best[2]
        pts[e][:] = best[3]                 # move the end onto the line...
        edges.discard((i, j))               # ...and split that line there
        edges.add((min(i, e), max(i, e))); edges.add((min(j, e), max(j, e)))
    attached += 1
    nb = neighbours()

# 3. a line that pokes just past another line (or crosses it right by its end):
#    end it exactly on that line, or on the line's corner if one is that close
def crossing(a, b, c, d):
    r = (b[0] - a[0], b[1] - a[1]); q = (d[0] - c[0], d[1] - c[1])
    den = r[0] * q[1] - r[1] * q[0]
    if abs(den) < 1e-9:
        return None
    t = ((c[0] - a[0]) * q[1] - (c[1] - a[1]) * q[0]) / den
    u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
    return (t, u) if 0 < t < 1 and 0 < u < 1 else None

trimmed = 0
for _ in range(500):
    hit = None
    E = sorted(edges)
    for x in range(len(E)):
        i, j = E[x]
        for k, l in E[x + 1:]:
            if len({i, j, k, l}) < 4:
                continue
            r = crossing(pts[i], pts[j], pts[k], pts[l])
            if not r:
                continue
            t, u = r
            La, Lb = dist(pts[i], pts[j]), dist(pts[k], pts[l])
            # which line end is closest to the crossing?
            ends = [(t * La, i, (k, l)), ((1 - t) * La, j, (k, l)),
                    (u * Lb, k, (i, j)), ((1 - u) * Lb, l, (i, j))]
            near, end, other = min(ends)
            if near < OVERSHOOT:
                cross = (pts[i][0] + t * (pts[j][0] - pts[i][0]), pts[i][1] + t * (pts[j][1] - pts[i][1]))
                hit = (end, other, cross)
                break
        if hit:
            break
    if not hit:
        break
    end, (k, l), cross = hit
    corner = min((k, l), key=lambda c: dist(pts[c], cross))
    if dist(pts[corner], cross) < 4:
        merge(corner, end)                 # end the line on the nearby corner
    else:
        pts[end][:] = cross                # end it on the line, splitting that line
        edges.discard((min(k, l), max(k, l)))
        edges.add((min(k, end), max(k, end))); edges.add((min(l, end), max(l, end)))
    trimmed += 1

used = sorted({k for e in edges for k in e})
remap = {old: new for new, old in enumerate(used)}
pts = [pts[k] for k in used]
edges = {(remap[i], remap[j]) for i, j in edges}
print(f'repaired: {joined} doubled corners joined, {attached} loose ends attached, {trimmed} overshoots trimmed')

# --- crop to the drawing and square up the side borders -----------------------
x0 = min(p[0] for p in pts); x1 = max(p[0] for p in pts)
y0 = min(p[1] for p in pts); y1 = max(p[1] for p in pts)
for p in pts:
    p[0] -= x0; p[1] -= y0
w, h = x1 - x0, y1 - y0
for p in pts:
    if p[0] < EDGE: p[0] = 0.0
    if p[0] > w - EDGE: p[0] = w

# --- mirror copies left and right --------------------------------------------
nodes, out_edges = [], []
copies = [-1, 1, -1] if MIRROR else [1]  # mirrored | original | mirrored
shift_all = w if MIRROR else 0
index, at = {}, {}  # position -> point; (copy, point) -> point
for c, flip in enumerate(copies):
    left = [0, w, 2 * w][c] if MIRROR else 0
    for i, p in enumerate(pts):
        x = left + (w - p[0] if flip < 0 else p[0])
        key = (round(x, 1), round(p[1], 1))
        if key not in at:              # border points are shared between copies
            at[key] = len(nodes)
            nodes.append(key)
        index[(c, i)] = at[key]
    for i, j in edges:
        out_edges.append((index[(c, i)], index[(c, j)]))
out_edges = sorted({(min(a, b), max(a, b)) for a, b in out_edges if a != b})
total_w = 3 * w if MIRROR else w

# --- skyline: the exact top outline of the lines ------------------------------
# It can only turn at a point or where two lines cross, so test the height just either side
# of each of those x positions and keep the corners.
def top_at(x):
    top = None
    for a, b in out_edges:
        (ax, ay), (bx, by) = nodes[a], nodes[b]
        if ax == bx:
            continue
        if min(ax, bx) <= x <= max(ax, bx):
            y = ay + (x - ax) / (bx - ax) * (by - ay)
            top = y if top is None else min(top, y)
    return top

xs = {n[0] for n in nodes}
segs2 = [(nodes[a], nodes[b]) for a, b in out_edges]
for k in range(len(segs2)):
    (p1, p2) = segs2[k]
    for p3, p4 in segs2[k + 1:]:
        r = crossing(p1, p2, p3, p4)
        if r:
            xs.add(p1[0] + r[0] * (p2[0] - p1[0]))
cand = sorted({min(max(x + d, 0.0), total_w) for x in xs for d in (-1e-4, 0.0, 1e-4)})
sky = [(x, top_at(x)) for x in cand]
sky = [p for p in sky if p[1] is not None]
out = []
for q in sky:  # drop points on a straight run
    if len(out) >= 2:
        (ax, ay), (bx, by) = out[-2], out[-1]
        if abs((bx - ax) * (q[1] - ay) - (by - ay) * (q[0] - ax)) < 0.05 * max(1e-9, q[0] - ax):
            out[-1] = q
            continue
    out.append(q)
sky = [[round(x, 2), round(y, 2)] for x, y in out]

# --- summits: skyline tops that stand out from the ridge ------------------------
# A top counts if, walking along the skyline either way, it drops at least PEAK_DIP px
# before reaching anything higher (or the edge). Used for the hover path to the nearest peak.
PEAK_DIP = 5
def sky_y(x):
    for (ax, ay), (bx, by) in zip(sky, sky[1:]):
        if ax <= x <= bx and bx > ax:
            return ay + (x - ax) / (bx - ax) * (by - ay)
    return None
ridge = sorted((nodes[i][0], nodes[i][1], i) for i in range(len(nodes))
               if (t := sky_y(nodes[i][0])) is not None and abs(t - nodes[i][1]) < 0.6)
def dip(k, step):
    """How far the skyline falls from ridge[k] before something higher (step = -1 left, 1 right)."""
    y, low, j = ridge[k][1], ridge[k][1], k + step
    while 0 <= j < len(ridge):
        if ridge[j][1] < y - 0.05:
            return low - y
        low = max(low, ridge[j][1])
        j += step
    return float('inf')
peaks = [i for k, (x, y, i) in enumerate(ridge)
         if min(dip(k, -1), dip(k, 1)) >= PEAK_DIP]

# the river runs between the two foreground banks, a little right of centre
focus = shift_all + w * 0.5

data = {
    'width': round(total_w, 1),
    'height': round(h, 1),
    'focus': round(focus, 1),
    'nodes': [v for n in nodes for v in n],
    'edges': [v for e in out_edges for v in e],
    'sky': [v for p in sky for v in p],
    'peaks': peaks,
    'crop': CROP,
}
Path('src/data/heroMesh.json').write_text(json.dumps(data, separators=(',', ':')))
print(f'{len(segs)} traced lines -> {len(pts)} points, {len(edges)} lines'
      f' ({len(nodes)} points, {len(out_edges)} lines with mirrors); {total_w:.0f}x{h:.0f}')
