"""Contribution Garden — voxel diorama (Minecraft-with-shaders look), rendered to SVG.
Standard library only.
- voxel world -> per-face sun lighting, ray-traced shadows (leaves let dappled light through), AO
- hidden faces are culled with a coarse raster buffer so the SVG stays small
- transparent background; light/dark variants only change text colour
"""
import math, random, sys, os
import os as _os
MODE = _os.environ.get("MODE", "day")
THEME = _os.environ.get("THEME", "summer")
WINTER = THEME == "winter"

# ------------------------------------------------------------------ data
DATA = {
    (21, 4): 1, (33, 3): 2,
    (47, 2): 11, (47, 3): 9, (47, 4): 12, (47, 5): 34, (47, 6): 18,
    (48, 1): 14, (48, 3): 8, (48, 4): 6,
    (49, 2): 7, (49, 5): 5,
    (50, 1): 4, (50, 3): 3,
    (51, 1): 3,
}
STATS = dict(total=137, commits=34, prs=14, streak=5, busiest="34 · Nov 6", avg="9.1")

# real data: GARDEN_DATA=path/to/data.json  ->  {"weeks": [[sun..sat counts], ...], "stats": {...}}
_p = _os.environ.get("GARDEN_DATA")
if _p:
    import json
    _j = json.load(open(_p))
    _weeks = _j["weeks"][-52:]
    _off = 52 - len(_weeks)
    DATA = {(_off + i, d): c for i, w in enumerate(_weeks) for d, c in enumerate(w) if c > 0}
    STATS.update(_j.get("stats", {}))
FONT = "'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif"

# ------------------------------------------------------------------ projection (2x units; viewBox is 2x)
VW, VH = 1760, 1100
S, T, HZ = 15, 7.5, 18
OX, OY = 560, 500
DEPTH_Z = 2 * T / HZ


def proj(x, y, z):
    return (OX + (x - y) * S, OY + (x + y) * T - z * HZ)


# ------------------------------------------------------------------ world
NX, NY, NZ = 42, 34, 40
world = {}          # (x,y,z) -> (type, base_rgb)
rng = random.Random(3)


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def jitter(h, amt=.05, r=rng):
    c = hexrgb(h)
    k = 1 + r.uniform(-amt, amt)
    return tuple(min(1, v * k) for v in c)


def put(x, y, z, typ, col):
    if -10 <= x < NX + 10 and -10 <= y < NY + 10 and 0 <= z < NZ:
        world[(x, y, z)] = (typ, col)


# island footprint: rounded rectangle
def inside_island(x, y):
    r = 6
    cx = min(max(x + .5, r), NX - r)
    cy = min(max(y + .5, r), NY - r)
    return (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r


POND = lambda x, y: ((x - 11.5) / 9.5) ** 2 + ((y - 28.5) / 4.6) ** 2 < 1
TER_X0, TER_X1 = 9, 35          # 26 weeks
BACK_Y0, FRONT_Y0 = 9, 18       # 7 days each, 2-row path between
G = 3                           # ground top height

for x in range(NX):
    for y in range(NY):
        if not inside_island(x, y):
            continue
        put(x, y, 0, "dirt", jitter("#7b5236", .06))
        put(x, y, 1, "dirt", jitter("#8a5c3b", .06))
        if POND(x, y):
            put(x, y, 2, "water", None)
        else:
            g = "#6db53c" if (x * 7 + y * 3) % 5 else "#78c045"
            put(x, y, 2, "grass", jitter(g, .06))

# terraces
for x in range(TER_X0, TER_X1):
    for y in range(BACK_Y0, FRONT_Y0 + 7):
        if y < BACK_Y0 + 7:
            put(x, y, 3, "stone", jitter("#ece2cc", .03))
            put(x, y, 4, "stone", jitter("#ece2cc", .03))
            put(x, y, 5, "lawn", jitter("#7cc246" if (x // 1) % 2 else "#6fb23d", .025))
        elif y < FRONT_Y0:
            put(x, y, 3, "path", jitter("#e6d8b8", .05))
        else:
            put(x, y, 3, "stone", jitter("#ece2cc", .03))
            put(x, y, 4, "lawn", jitter("#7cc246" if (x // 1) % 2 else "#6fb23d", .025))

# contribution bushes
for (w, d), n in DATA.items():
    x = TER_X0 + w % 26
    y = (BACK_Y0 if w < 26 else FRONT_Y0) + d
    z = 6 if w < 26 else 5
    h = 1 + int(round(math.sqrt(n) * .75))
    for k in range(h - 1):
        put(x, y, z + k, "leaf", jitter(rng.choice(["#2a5a33", "#316a3a", "#24502d"] if WINTER else ["#3f8a2a", "#4f9a2e", "#2f7326"]), .05))
    if WINTER:
        top = "#d9364f" if n >= 12 else "#f08aa8" if n >= 5 else "#fff1f3"
    else:
        top = "#f2a2c4" if n >= 12 else "#a983e6" if n >= 5 else "#c9b2f2"
    put(x, y, z + h - 1, "flower", jitter(top, .04))


# trees & bushes
LEAVES = ["#4f9a2e", "#5fae35", "#3f8a2a", "#6dbb3c", "#2f7326", "#82c845"]


def blob_fill(cx, cy, cz, rx, ry, rz, fn, noise=.22, r=rng):
    for x in range(int(cx - rx - 1), int(cx + rx + 2)):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for z in range(int(cz - rz - 1), int(cz + rz + 2)):
                d = ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 + ((z + .5 - cz) / rz) ** 2
                if d < 1 - r.uniform(0, noise):
                    fn(x, y, z, d)


P_LIME = ["#8cc84b", "#a2d65a", "#79b83f", "#b8e06a", "#6aa93a"]
P_DEEP = ["#3f7f2f", "#4c8f34", "#2f6b28", "#5a9c3a", "#376f2c"]
P_TEAL = ["#4f9a52", "#5fa95e", "#3d8746", "#6fb86a", "#2f7442"]
P_YEL = ["#9cc843", "#b4d652", "#c6df63", "#86b83a", "#d4e57a"]


def tree(cx, cy, trunk_h, R, seed, willow=False, pal=None, lobes_n=8, ltype="leaf", bark="#6b4a2f"):
    r = random.Random(seed)
    for z in range(G, G + trunk_h):
        put(cx, cy, z, "wood", jitter(bark, .06, r))
        if z == G:
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                if r.random() < .6:
                    put(cx + dx, cy + dy, z, "wood", jitter("#5e4029", .06, r))
    # branches
    for _ in range(4):
        dx, dy = r.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)])
        z = G + trunk_h - r.randint(1, 3)
        for k in range(1, 3):
            put(cx + dx * k, cy + dy * k, z + k // 2, "wood", jitter("#6b4a2f", .06, r))
    top = G + trunk_h
    lobes = [(cx, cy, top + R * .35, R, R, R * .75)]
    for _ in range(lobes_n):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(.45, .8) * R
        lobes.append((cx + math.cos(a) * d, cy + math.sin(a) * d, top + r.uniform(-.3, .6) * R,
                      R * r.uniform(.55, .75), R * r.uniform(.55, .75), R * r.uniform(.45, .6)))
    pal = pal or (["#86c247", "#9bd052", "#7ab83f", "#a8d95e", "#6aa93a"] if willow else LEAVES)
    lo, hi = top - R * .5, top + R * 1.2

    def leaf(x, y, z, d):
        if (x, y, z) in world and world[(x, y, z)][0] == "wood":
            return
        k = .82 + .32 * max(0, min(1, (z - lo) / (hi - lo)))      # brighter toward the crown
        c = jitter(r.choice(pal), .06, r)
        put(x, y, z, ltype, tuple(min(1, v * k) for v in c))
    for lb in lobes:
        blob_fill(*lb, leaf, .3, r)
    if willow:
        # hanging strands from the canopy rim
        for _ in range(int(R * R * 3.2)):
            a = r.uniform(0, 2 * math.pi)
            d = r.uniform(.75, 1.15) * R
            x, y = int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)
            z0 = int(top + R * .1)
            for k in range(r.randint(3, int(top - G - 1))):
                put(x, y, z0 - k, "leaf", jitter(r.choice(pal), .05, r))


P_SPRUCE = ["#1f4d34", "#245a3b", "#2c6643", "#1a4430", "#2f6a48"]
P_EVER = ["#2f6438", "#386f3f", "#2a5a33", "#41783f", "#335f3a"]


def spruce(cx, cy, h, R, seed):
    r = random.Random(seed)
    for z in range(G, G + h - 1):
        put(cx, cy, z, "wood", jitter("#5a3e2b", .06, r))
    z0 = G + 2
    for z in range(z0, G + h + 2):
        t = (z - z0) / (G + h + 2 - z0)
        rad = R * (1 - t) * (1 + .28 * (((z - z0) % 3) == 0)) + .3     # stepped tiers
        for x in range(int(cx - rad - 1), int(cx + rad + 2)):
            for y in range(int(cy - rad - 1), int(cy + rad + 2)):
                if (x + .5 - cx - .5) ** 2 + (y + .5 - cy - .5) ** 2 < rad * rad * (1 - r.uniform(0, .18)):
                    if world.get((x, y, z), ("",))[0] != "wood":
                        put(x, y, z, "leaf", jitter(r.choice(P_SPRUCE), .05, r))


def plum_tree(cx, cy, trunk_h, R, seed, blossoms):
    """bare dark branches with clouds of blossom (매화)"""
    r = random.Random(seed)
    for z in range(G, G + trunk_h):
        put(cx + (1 if z > G + trunk_h * .6 else 0), cy, z, "wood", jitter("#3d2b25", .06, r))
    tips = []
    for _ in range(7):
        a = r.uniform(0, 2 * math.pi)
        x, y, z = cx + .5, cy + .5, G + trunk_h * r.uniform(.55, .9)
        for k in range(int(R * 1.1)):
            x += math.cos(a) * .9; y += math.sin(a) * .9; z += r.uniform(.2, .7)
            a += r.uniform(-.4, .4)
            put(int(x), int(y), int(z), "wood", jitter("#3d2b25", .06, r))
        tips.append((x, y, z))

    def bloom(x, y, z, d):
        if r.random() < .55 and world.get((x, y, z), ("",))[0] != "wood":
            put(x, y, z, "flower", jitter(r.choice(blossoms), .05, r))
    for (x, y, z) in tips:
        blob_fill(x, y, z, R * .42, R * .42, R * .32, bloom, .3, r)


def flower_bush(cx, cy, rx, ry, rz, flower_pal, seed, density=.5):
    r = random.Random(seed)
    cells = []

    def leaf(x, y, z, d):
        if (x, y, z) not in world:
            put(x, y, z, "leaf", jitter(r.choice(["#24502d", "#2a5a33", "#1f472a", "#30613a"] if WINTER else ["#2f6b2a", "#3b7a30", "#2a5e26", "#467f33"]), .05, r))
            cells.append((x, y, z, d))
    blob_fill(cx, cy, G + rz * .55, rx, ry, rz, leaf, .25, r)
    centers = [c for c in cells if c[3] > .45 and r.random() < .06 * density * 4]
    for (fx, fy, fz, _) in centers:
        col = r.choice(flower_pal)
        for (x, y, z, d) in cells:
            if (x - fx) ** 2 + (y - fy) ** 2 + (z - fz) ** 2 <= 1.6:
                world[(x, y, z)] = ("flower", jitter(col, .06, r))


PURPLE = ["#7d5cc6", "#9472dc", "#a989e6", "#6a4bb2", "#b79cee"]
PINKS = ["#e98ab3", "#f2a6c6", "#d9709e", "#f7c3d8"]

if not WINTER:
    # back row of big trees (behind terraces) — dense and layered like the photo
    # far layer (darker, taller) then the main row — layered like the park photo
    tree(11, -3, 14, 6.0, 21, pal=P_TEAL, lobes_n=7)
    tree(25, -3, 15, 6.4, 22, pal=P_DEEP, lobes_n=7)
    tree(37, 0, 13, 5.4, 23, pal=P_TEAL, lobes_n=6)
    tree(4, 4, 11, 6.8, 1, pal=P_LIME)
    tree(18, 2, 12, 7.4, 2)
    tree(31, 2, 11, 7.0, 3, pal=P_YEL)
    tree(39, 8, 9, 6.0, 4, pal=P_DEEP)
    tree(2, 12, 8, 5.0, 6, pal=P_YEL)
    # rhododendron walls
    flower_bush(3.0, 17, 3.8, 6.0, 4.8, PURPLE, 11, 1.0)
    flower_bush(10, 5.5, 3.2, 2.2, 3.4, PURPLE + PINKS[:1], 17, .9)
    flower_bush(23, 6.5, 4.5, 2.4, 3.0, PURPLE + PINKS[:1], 12, .7)
    flower_bush(37.5, 17, 3.2, 4.5, 3.4, PURPLE, 13, .8)
    # willow over the pond (front-right of pond) and a pink bush on the bank
    tree(4, 24, 10, 5.0, 5, willow=True)
    flower_bush(22, 31, 2.4, 2.4, 2.2, PINKS, 14, 1.0)
    flower_bush(39, 22, 2.4, 3.2, 2.6, PURPLE, 15, .8)
    flower_bush(28, 30, 2.2, 2.0, 1.8, PINKS + PURPLE[:2], 16, 1.0)
else:
    CAMELLIA = ["#d9364f", "#c42a44", "#e8566b", "#f08aa8", "#fff1f3"]
    PLUM = ["#f7c6d6", "#fbe1ea", "#f4a9c2", "#fff6f8"]
    spruce(11, -2, 14, 4.4, 21)
    spruce(25, -2, 15, 4.8, 22)
    spruce(37, 1, 13, 4.0, 23)
    spruce(5, 4, 15, 5.0, 1)
    spruce(18, 2, 16, 5.4, 2)
    tree(31, 2, 10, 6.6, 3, pal=P_EVER)
    spruce(39, 8, 11, 3.8, 4)
    spruce(2, 12, 9, 3.4, 6)
    # camellia hedges
    flower_bush(3.0, 17, 3.8, 6.0, 4.8, CAMELLIA, 11, 1.0)
    flower_bush(10, 5.5, 3.2, 2.2, 3.4, CAMELLIA, 17, .9)
    flower_bush(23, 6.5, 4.5, 2.4, 3.0, CAMELLIA[:3], 12, .7)
    flower_bush(37.5, 17, 3.2, 4.5, 3.4, CAMELLIA, 13, .8)
    # plum blossom by the frozen pond
    plum_tree(4, 24, 7, 5.0, 5, PLUM)
    flower_bush(22, 31, 2.4, 2.4, 2.2, CAMELLIA[3:], 14, 1.0)
    flower_bush(39, 22, 2.4, 3.2, 2.6, CAMELLIA, 15, .8)
    flower_bush(28, 30, 2.2, 2.0, 1.8, CAMELLIA, 16, 1.0)

# pond extras (non-grid boxes): lily pads, lotus
EXTRAS = []   # (x0,y0,z0,x1,y1,z1, typ, rgb)
WATER_TOP = 2.78
for _ in range(0 if WINTER else 16):
    while True:
        x, y = rng.uniform(3, 20), rng.uniform(25, 32)
        if POND(int(x), int(y)):
            break
    s = rng.choice([.7, .9, 1.0])
    EXTRAS.append((x, y, WATER_TOP, x + s, y + s, WATER_TOP + .12, "pad", jitter("#5ea73a", .08)))
    if rng.random() < .4:
        EXTRAS.append((x + s * .3, y + s * .3, WATER_TOP + .12, x + s * .3 + .42, y + s * .3 + .42, WATER_TOP + .5,
                       "lotus", jitter(rng.choice(["#f4a9c8", "#fbd0e1", "#ee8fb7"]), .03)))

if WINTER:
    sr = random.Random(31)
    for _ in range(9):     # snow drifts on the ice
        while True:
            x, y = sr.uniform(3, 20), sr.uniform(25, 32)
            if POND(int(x), int(y)):
                break
        w = sr.uniform(.8, 1.8)
        EXTRAS.append((x, y, WATER_TOP, x + w, y + w * .7, WATER_TOP + .14, "snow", hexrgb("#f4f8fd")))
    def boxes(ox, oy, k, parts):
        for (x0, y0, z0, x1, y1, z1, t, c) in parts:
            EXTRAS.append((ox + x0 * k, oy + y0 * k, G + z0 * k, ox + x1 * k, oy + y1 * k, G + z1 * k, t, hexrgb(c)))
    W_ = "#f6f9fd"
    boxes(32.4, 27.4, 1.7, [(0, 0, 0, 1.1, 1.1, 1.0, "snow", W_), (.17, .17, 1.0, .93, .93, 1.72, "snow", W_),
                            (.3, .3, 1.72, .8, .8, 2.22, "snow", W_), (.8, .48, 1.9, 1.15, .62, 2.02, "lotus", "#f08a2c"),
                            (.25, .25, 2.22, .85, .85, 2.32, "wood", "#2b2522"), (.38, .38, 2.32, .72, .72, 2.72, "wood", "#2b2522"),
                            (.93, .2, 1.45, 1.0, .9, 1.6, "flower", "#d9364f")])
    boxes(6.6, 15.8, 1.6, [(0, 0, 0, .9, .9, .3, "stone", "#b9b4aa"), (.3, .3, .3, .6, .6, 1.2, "stone", "#b9b4aa"),
                           (.1, .1, 1.2, .8, .8, 1.75, "lamp", "#ffd27a"), (-.05, -.05, 1.75, .95, .95, 2.0, "snow", "#f4f8fd")])

tr = random.Random(77)


def tuft(x, y, ztop, dense):
    if tr.random() > dense:
        return
    for _ in range(tr.randint(2, 3)):
        ox, oy = tr.uniform(.1, .7), tr.uniform(.1, .7)
        h = tr.uniform(.28, .5)
        col = jitter(tr.choice(["#5da832", "#7cc246", "#4a9430", "#93d055"]), .05, tr)
        EXTRAS.append((x + ox, y + oy, ztop, x + ox + .2, y + oy + .2, ztop + h, "leaf", col))
    if tr.random() < .12:
        ox, oy = tr.uniform(.15, .65), tr.uniform(.15, .65)
        col = hexrgb(tr.choice(["#fffaf0", "#ffe38a", "#f7c3d8", "#e3d4ff"]))
        EXTRAS.append((x + ox, y + oy, ztop + .25, x + ox + .2, y + oy + .2, ztop + .45, "flower", col))


for (x, y, z), (typ, col) in ([] if WINTER else list(world.items())):
    if (x, y, z + 1) in world:
        continue
    if typ == "lawn":
        tuft(x, y, z + 1, .07)
    elif typ == "grass":
        tuft(x, y, z + 1, .05)

# ------------------------------------------------------------------ lighting
SUN = {"day": (0.6, -0.22, 0.7), "golden": (0.74, -0.40, 0.54), "night": (0.45, -0.35, 0.82)}[MODE]
_l = math.sqrt(sum(v * v for v in SUN)); SUN = tuple(v / _l for v in SUN)
SUNC = {"day": (1.0, 0.92, 0.74), "golden": (1.25, 0.86, 0.52), "night": (0.42, 0.52, 0.82)}[MODE]
SKY = {"day": (0.44, 0.54, 0.74), "golden": (0.50, 0.50, 0.78), "night": (0.17, 0.21, 0.38)}[MODE]
if WINTER:
    SUNC = {"day": (1.0, 0.96, 0.9), "golden": (1.25, 0.84, 0.6), "night": (0.45, 0.56, 0.9)}[MODE]
    SKY = {"day": (0.52, 0.6, 0.82), "golden": (0.52, 0.5, 0.8), "night": (0.2, 0.25, 0.46)}[MODE]
TRANS = {"leaf": .45, "flower": .45}


def occ(x, y, z):
    v = world.get((x, y, z))
    return v is not None and v[0] != "water"


def shadow(px, py, pz):
    t, vis = 0.0, 1.0
    seen = set()
    while t < 60:
        t += .35
        q = (math.floor(px + SUN[0] * t), math.floor(py + SUN[1] * t), math.floor(pz + SUN[2] * t))
        if q[2] >= NZ:
            break
        if q in seen:
            continue
        seen.add(q)
        v = world.get(q)
        if v and v[0] != "water":
            vis *= TRANS.get(v[0], 0.0)
            if vis < .03:
                return 0.0
    return vis


def ao(x, y, z, n):
    # count occupied cells around the neighbour cell in the face plane
    ax = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    nx, ny, nz = x + n[0], y + n[1], z + n[2]
    tang = [a for a in ax if a != tuple(abs(v) for v in n)]
    c = 0
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            if i == 0 and j == 0:
                continue
            p = (nx + tang[0][0] * i + tang[1][0] * j, ny + tang[0][1] * i + tang[1][1] * j, nz + tang[0][2] * i + tang[1][2] * j)
            if occ(*p):
                c += 1 if (i == 0 or j == 0) else .6
    return 1 - .075 * c


def shade(base, n, center, aof=1.0, typ=""):
    nd = max(0.0, n[0] * SUN[0] + n[1] * SUN[1] + n[2] * SUN[2])
    vis = shadow(*center) if nd > 0 else 0.0
    out = []
    amb_k = .62 if n[2] else (.48 if n[0] else .40)
    for i in range(3):
        sky = SKY[i] * amb_k
        if typ in ("leaf", "flower"):       # a little subsurface glow for foliage
            sky += .06 * (1, 1.2, .6)[i]
        v = base[i] * (sky + SUNC[i] * nd * vis * 1.05) * aof
        if MODE == "night" and typ in ("flower", "lotus"):
            v += base[i] * .32
        if typ == "lamp":
            v += base[i] * (.9 if MODE == "night" else .45)
        out.append(v)
    # gentle filmic curve + warm highlights
    out = [1 - math.exp(-2.1 * v) for v in out]
    return out, vis


def to_hex(c):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in c)


# ------------------------------------------------------------------ build faces
FACES = []   # (depth, pts, fill, opacity)


def face_pts(x0, y0, z0, x1, y1, z1, kind):
    if kind == "top":
        return [proj(x0, y0, z1), proj(x1, y0, z1), proj(x1, y1, z1), proj(x0, y1, z1)]
    if kind == "px":
        return [proj(x1, y0, z1), proj(x1, y1, z1), proj(x1, y1, z0), proj(x1, y0, z0)]
    return [proj(x0, y1, z1), proj(x1, y1, z1), proj(x1, y1, z0), proj(x0, y1, z0)]


SIDE_COL = {"lawn": "stone_side", "grass": "grass_side"}
for (x, y, z), (typ, col) in world.items():
    depth = x + y + z * DEPTH_Z
    if typ == "water":
        continue
    for kind, n in (("px", (1, 0, 0)), ("py", (0, 1, 0)), ("top", (0, 0, 1))):
        nb = world.get((x + n[0], y + n[1], z + n[2]))
        if nb is not None and nb[0] != "water":
            continue
        base = col
        ftyp = typ
        if WINTER and typ in ("grass", "lawn", "leaf", "wood", "stone", "path"):
            h_ = (x * 73856093 ^ y * 19349663 ^ z * 83492791) % 100
            if kind == "top" and (typ != "leaf" or h_ < 85):
                base, ftyp = jitter("#f3f7fc", .02), "snow"
            elif typ == "grass":
                base, ftyp = jitter("#e8eef6", .02), "snow"
        if ftyp == "snow":
            pass
        elif kind != "top" and typ == "lawn":
            base = world.get((x, y, z - 1), (None, hexrgb("#ece2cc")))[1]
        if kind != "top" and typ == "grass":
            base = tuple(v * .92 for v in col) if (x + y) % 2 else col
        c = (x + .5 + n[0] * .51, y + .5 + n[1] * .51, z + .5 + n[2] * .51)
        rgb, vis = shade(base, n, c, ao(x, y, z, n), ftyp)
        FACES.append((depth, face_pts(x, y, z, x + 1, y + 1, z + 1, kind), to_hex(rgb), 1.0, ftyp, vis, kind))

# water: a lowered translucent surface with depth tint
for (x, y, z), (typ, _) in list(world.items()):
    if typ != "water":
        continue
    dist_edge = min((abs(x + .5 - 11.5) / 9.5), 1)
    deep = 1 - (((x - 11.5) / 9.5) ** 2 + ((y - 28.5) / 4.6) ** 2)
    base = tuple(a * (1 - deep) + b * deep for a, b in zip(hexrgb("#d6eef6" if WINTER else "#6fd3c6"), hexrgb("#8fc6de" if WINTER else "#1f8a93")))
    rgb, vis = shade(base, (0, 0, 1), (x + .5, y + .5, WATER_TOP + .01))
    FACES.append((x + y + 2 * DEPTH_Z + .2, face_pts(x, y, 2, x + 1, y + 1, WATER_TOP, "top"), to_hex(rgb), .93, "water", vis, "top"))
    for kind, n in (("px", (1, 0, 0)), ("py", (0, 1, 0))):
        if (x + n[0], y + n[1], 2) not in world:
            rgb2, _ = shade(hexrgb("#a9d6e8" if WINTER else "#4cc1bd"), n, (x + .5, y + .5, 2.4))
            FACES.append((x + y + 2 * DEPTH_Z + .1, face_pts(x, y, 2, x + 1, y + 1, WATER_TOP, kind), to_hex(rgb2), .82, "water", 0, kind))

for (x0, y0, z0, x1, y1, z1, typ, col) in EXTRAS:
    depth = (x0 + x1) / 2 + (y0 + y1) / 2 + z0 * DEPTH_Z + .5
    for kind, n in (("px", (1, 0, 0)), ("py", (0, 1, 0)), ("top", (0, 0, 1))):
        c = ((x0 + x1) / 2 + n[0] * .3, (y0 + y1) / 2 + n[1] * .3, z1 + .02)
        rgb, vis = shade(col, n, c, 1.0, typ if typ in ("lamp", "snow") else "flower")
        FACES.append((depth, face_pts(x0, y0, z0, x1, y1, z1, kind), to_hex(rgb), 1.0, typ, vis, kind))

FACES.sort(key=lambda f: f[0])


# ------------------------------------------------------------------ cull hidden faces (1x raster buffer)
def raster_cull(faces, w=VW // 2, h=VH // 2):
    buf = [-1] * (w * h)
    area = {}
    for idx, f in enumerate(faces):
        if f[3] < .9:       # translucent faces never occlude
            continue
        p = [(x / 2, y / 2) for x, y in f[1]]
        ys = [q[1] for q in p]
        y0, y1 = max(0, int(math.ceil(min(ys) - .5))), min(h - 1, int(math.floor(max(ys) - .5)))
        for yy in range(y0, y1 + 1):
            cy = yy + .5
            xs = []
            for i in range(4):
                (ax, ay), (bx, by) = p[i], p[(i + 1) % 4]
                if (ay <= cy < by) or (by <= cy < ay):
                    xs.append(ax + (cy - ay) * (bx - ax) / (by - ay))
            if len(xs) < 2:
                continue
            xa, xb = max(0, int(math.ceil(min(xs) - .5))), min(w - 1, int(math.floor(max(xs) - .5)))
            row = yy * w
            area[idx] = area.get(idx, 0) + max(0, xb - xa + 1)
            for xx in range(xa, xb + 1):
                buf[row + xx] = idx
    alive = {}
    for v in buf:
        if v >= 0:
            alive[v] = alive.get(v, 0) + 1
    keep = []
    for i, f in enumerate(faces):
        if f[3] < .9 or alive.get(i, 0) >= 2:
            full = area.get(i, 0) > 0 and alive.get(i, 0) >= area[i] * .97
            keep.append(f + (full,))
    return keep


# ------------------------------------------------------------------ svg
def fmt(p):
    (x0, y0) = p[0]
    d = f"M{x0:.0f} {y0:.0f}"
    px, py = x0, y0
    for x, y in p[1:]:
        d += f"l{x - px:.0f} {y - py:.0f}"
        px, py = x, y
    return d + "z"


def build(theme, faces, typo=None):
    ink = {"light": ("#1d3a22", "#3f6447", "#5a7a5c"), "dark": ("#f4ecd4", "#d8cfae", "#a9b893")}[theme]
    # group consecutive same-colour faces into one path
    paths = []
    cur_col, cur_op, cur_d = None, None, []
    for f in faces:
        col, op = f[2], f[3]
        if col != cur_col or op != cur_op:
            if cur_d:
                paths.append((cur_col, cur_op, "".join(cur_d)))
            cur_col, cur_op, cur_d = col, op, []
        cur_d.append(fmt(f[1]))
    if cur_d:
        paths.append((cur_col, cur_op, "".join(cur_d)))
    body = "".join(f'<path d="{d}" fill="{c}"' + (f' fill-opacity="{o}"' if o < 1 else "") + "/>" for c, o, d in paths)

    rim, crease = [], []
    for f in faces:
        if len(f) < 8 or not f[7] or f[3] < 1:
            continue
        p = f[1]
        if f[6] == "top" and f[4] in ("leaf", "flower", "stone", "wood", "pad", "lotus"):
            (tx_, ty_), (rx_, ry_), (lx_, ly_) = p[0], p[1], p[3]
            rim.append(f"M{lx_ + 1.5:.0f} {ly_:.0f}L{tx_:.0f} {ty_ + 1:.0f}L{rx_ - 1.5:.0f} {ry_:.0f}")
        elif f[4] in ("leaf", "flower", "stone", "wood"):
            (ax_, ay_), (bx_, by_) = p[3] if f[6] == "px" else p[2], p[2] if f[6] == "px" else p[3]
            crease.append(f"M{ax_:.0f} {ay_ - 1:.0f}L{bx_:.0f} {by_ - 1:.0f}")
    bevel = (f'<path d="{"".join(rim)}" fill="none" stroke="#fffbe8" stroke-opacity=".3" stroke-width="1.6" stroke-linecap="round"/>'
             f'<path d="{"".join(crease)}" fill="none" stroke="#0b1f10" stroke-opacity=".22" stroke-width="2" stroke-linecap="round"/>')

    # sunlit leaf tops: bloom source + sparkle
    hi = "".join(fmt(f[1]) for f in faces if f[6] == "top" and f[4] in ("leaf", "flower") and f[5] > .85)

    # water glints along the sun reflection
    gl = {1: [], 2: []}
    gr = random.Random(9)
    for _ in range(70):
        x, y = gr.uniform(4, 19), gr.uniform(25.5, 31.5)
        if not POND(int(x), int(y)):
            continue
        sx, sy = proj(x, y, WATER_TOP)
        s = gr.uniform(1.5, 4)
        gl[gr.choice([1, 2])].append(f"M{sx:.0f} {sy - s * 2.2:.0f}l{s * .35:.1f} {s * 2.2:.1f}-{s * .35:.1f} {s * 2.2:.1f}-{s * .35:.1f}-{s * 2.2:.1f}zM{sx - s * 2.8:.0f} {sy:.0f}l{s * 2.8:.1f}-{s * .3:.1f} {s * 2.8:.1f} {s * .3:.1f}-{s * 2.8:.1f} {s * .3:.1f}z")
    glints = "".join(f'<path class="tw{k}" d="{"".join(v)}"/>' for k, v in gl.items())

    fire = ""
    if MODE == "night":
        fr = random.Random(12)
        ff = []
        for i in range(26):
            wx, wy = fr.uniform(0, 40), fr.uniform(4, 33)
            sx, sy = proj(wx, wy, fr.uniform(3.6, 9))
            d = fr.uniform(0, 5)
            ff.append(f'<circle class="ff" style="animation-delay:-{d:.1f}s;animation-duration:{fr.uniform(3.5, 6):.1f}s" cx="{sx:.0f}" cy="{sy:.0f}" r="{fr.uniform(2.2, 3.4):.1f}"/>')
        glow = "".join(fmt(f[1]) for f in faces if f[4] in ("flower", "lotus") and f[6] == "top")
        fire = (f'<path d="{glow}" fill="#ffd1e6" opacity=".45" filter="url(#bloom)"/>'
                f'<g fill="#f7ff9e" filter="url(#glow)">{"".join(ff)}</g>')

    # falling petals (summer) / snow (winter)
    petals = []
    if WINTER:
        sr2 = random.Random(8)
        for i in range(70):
            x, y = sr2.uniform(60, 1300), sr2.uniform(-40, 700)
            rr = sr2.uniform(2.2, 4.4)
            petals.append(f'<circle class="sn" style="animation-delay:-{sr2.uniform(0, 12):.1f}s;animation-duration:{sr2.uniform(9, 14):.1f}s" cx="{x:.0f}" cy="{y:.0f}" r="{rr:.1f}"/>')
        lamp = "".join(fmt(f[1]) for f in faces if f[4] == "lamp")
        petals.append(f'<path d="{lamp}" fill="#ffcf6e" opacity="{.8 if MODE == "night" else .35}" filter="url(#bloom)"/>')
    pr = random.Random(4)
    for i in range(10):
        x, y = pr.uniform(200, 1500), pr.uniform(120, 520)
        if WINTER:
            break
        petals.append(f'<rect class="pt" style="animation-delay:-{pr.uniform(0, 9):.1f}s" x="{x:.0f}" y="{y:.0f}" width="5" height="5" fill="{pr.choice(["#f7c3d8", "#e3d4ff", "#fff8e6"])}"/>')

    if typo:
        t, font_css = typo(theme), typo.css
    else:
        s = STATS
        f = f'font-family="{FONT}"'
        tx, ty = 1330, 560
        t = [f'<text x="{tx}" y="{ty}" {f} font-size="96" class="ink">{s["total"]}</text>',
             f'<text x="{tx + 4}" y="{ty + 38}" {f} font-size="25" font-style="italic" class="sub">contributions in the last year</text>']
        rows = [("COMMITS", s["commits"], "PULL REQS", s["prs"]), ("BEST STREAK", f'{s["streak"]} days', "PER DAY", s["avg"])]
        for i, (k1, v1, k2, v2) in enumerate(rows):
            y = ty + 100 + i * 82
            t += [f'<text x="{tx + 4}" y="{y}" {f} font-size="15" letter-spacing="3.5" class="mut">{k1}</text>',
                  f'<text x="{tx + 4}" y="{y + 36}" {f} font-size="34" class="ink">{v1}</text>',
                  f'<text x="{tx + 170}" y="{y}" {f} font-size="15" letter-spacing="3.5" class="mut">{k2}</text>',
                  f'<text x="{tx + 170}" y="{y + 36}" {f} font-size="34" class="ink">{v2}</text>']
        y = ty + 264
        t += [f'<text x="{tx + 4}" y="{y}" {f} font-size="15" letter-spacing="3.5" class="mut">BUSIEST DAY</text>',
              f'<text x="{tx + 4}" y="{y + 36}" {f} font-size="34" class="ink">{s["busiest"]}</text>']
        ax, ay = proj(TER_X0, BACK_Y0, 6)
        bx, by = proj(TER_X1, FRONT_Y0 + 7, 3)
        t += [] and [f'<text x="{ax - 14:.0f}" y="{ay - 10:.0f}" text-anchor="end" {f} font-size="20" font-style="italic" class="mut">a year ago</text>',
              f'<text x="{bx + 10:.0f}" y="{by + 30:.0f}" {f} font-size="20" font-style="italic" class="mut">this week</text>']

        font_css = ''
    css = (f".ink{{fill:{ink[0]}}}.sub{{fill:{ink[1]}}}.mut{{fill:{ink[2]}}}"
           "@keyframes tw{0%,100%{opacity:.1}50%{opacity:1}}.tw1{animation:tw 2.6s ease-in-out infinite}.tw2{animation:tw 3.4s ease-in-out infinite 1.2s}"
           "@keyframes fall{0%{transform:translate(0,0) rotate(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translate(-120px,260px) rotate(320deg);opacity:0}}"
           "@keyframes ff{0%,100%{opacity:0;transform:translate(0,0)}30%{opacity:1}50%{opacity:.9;transform:translate(8px,-10px)}80%{opacity:.2}}.ff{animation:ff 5s ease-in-out infinite}"
           "@keyframes sn{0%{transform:translate(0,0);opacity:0}8%{opacity:1}92%{opacity:1}100%{transform:translate(-40px,380px);opacity:0}}"
           ".sn{animation:sn 11s linear infinite;fill:#fff;stroke:#b9c6d8;stroke-width:.8}"
           ".pt{animation:fall 9s linear infinite;transform-box:fill-box;transform-origin:center}" + font_css)
    defs = ('<filter id="bloom" x="-5%" y="-5%" width="110%" height="110%">'
            '<feGaussianBlur in="SourceGraphic" stdDeviation="9" result="b"/>'
            '<feColorMatrix in="b" values="1.1 0 0 0 .04  0 1.1 0 0 .05  0 0 .9 0 0  0 0 0 .55 0"/></filter>'
            '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.5" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{VW // 2}" height="{VH // 2}" viewBox="0 0 {VW} {VH}" shape-rendering="crispEdges">\n'
            f'<defs>{defs}</defs><style>{css}</style>\n'
            f'<g shape-rendering="geometricPrecision" stroke-linejoin="round">{body}</g>\n'
            f'<path d="{hi}" fill="{ {'day': '#fff6c2', 'golden': '#ffd88a', 'night': '#bcd0ff'}[MODE] }" opacity="{ {'day': .55, 'golden': .7, 'night': .35}[MODE] }" filter="url(#bloom)" style="mix-blend-mode:screen"/>\n'
            f'<g fill="#fffdf0" filter="url(#glow)">{glints}</g>\n{fire}\n'
            f'<g>{"".join(petals)}</g>\n'
            + "\n".join(t) + "\n</svg>\n")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    print("faces before cull", len(FACES))
    faces = raster_cull(FACES)
    print("faces after cull", len(faces))
    for theme in ("light", "dark"):
        s = build(theme, faces)
        p = os.path.join(out, f"voxel2_{THEME}_{MODE}_{theme}.svg")
        open(p, "w").write(s)
        print(p, f"{len(s) / 1024:.0f} KB")
