"""Hello card: name, a short about row, and a little voxel lotus pond, in the garden card's type and colours. Standard library only.
Run hourly from Actions after fetch_data.py.

usage: python3 card/hello_card.py OUT_DIR [--data data.json]   -> OUT_DIR/hello_{light,dark}.svg
"""
import argparse, datetime, json, math, os, random
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Asia/Seoul")

NAME = "Hi! I&#8217;m Sophia."
ABOUT = [("Based in", "Seoul &#183; NYC"),
         ("Focus", "Software Engineering &amp; Data Science"),
         ("Currently at", "Seoul, KR")]
NAME_W = 599                 # rendered width of NAME at 96px (2x coords); places the cursor
W, H, X0 = 1760, 280, 4      # 2x coordinates, shown at 880px

THEMES = {
    "light": {"ink": "#1d3a22", "sub": "#3f6447", "mut": "#5a7a5c", "cursor": "#6fa35a"},
    "dark": {"ink": "#f4ecd4", "sub": "#d8cfae", "mut": "#a9b893", "cursor": "#a6d38a"},
}

def t(x, y, fam, w, sz, cls, txt, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="\'{fam}\', Inter, -apple-system, Segoe UI, sans-serif" '
            f'font-weight="{w}" font-size="{sz}" class="{cls}" {extra}>{txt}</text>')


# ---------- voxels ----------
def shade(hex_, k):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * k))) for v in (r, g, b))


def voxels_svg(layers, box):
    """layers: list of {(x,y,z): colour}, drawn in order with one shared transform fitted into
    box=(x0,y0,x1,y1), bottom-right aligned. Each layer is culled and depth-sorted on its own,
    so a layer can be animated (e.g. bob) without opening holes in the one beneath it."""
    cx, cy = 0.866, 0.5
    allv = [k for vox in layers for k in vox]
    xs = [(x - y + d) * cx for x, y, z in allv for d in (-1, 1)]
    ys = [v for x, y, z in allv for v in ((x + y) * cy - (z + 1), (x + y + 2) * cy - z)]
    s = min((box[2] - box[0]) / (max(xs) - min(xs)), (box[3] - box[1]) / (max(ys) - min(ys)))
    ox, oy = box[2] - max(xs) * s, box[3] - max(ys) * s

    def P(x, y, z):
        return f"{ox + (x - y) * cx * s:.1f},{oy + ((x + y) * cy - z) * s:.1f}"

    outs = []
    for vox in layers:
        out = []
        for (x, y, z) in sorted(vox, key=lambda v: (v[0] + v[1] + v[2], v[2])):
            c = vox[(x, y, z)]
            if (x, y, z + 1) not in vox:
                out.append(f'<path d="M{P(x,y,z+1)}L{P(x+1,y,z+1)}L{P(x+1,y+1,z+1)}L{P(x,y+1,z+1)}Z" fill="{c}"/>')
            if (x, y + 1, z) not in vox:
                out.append(f'<path d="M{P(x,y+1,z)}L{P(x+1,y+1,z)}L{P(x+1,y+1,z+1)}L{P(x,y+1,z+1)}Z" fill="{shade(c, .82)}"/>')
            if (x + 1, y, z) not in vox:
                out.append(f'<path d="M{P(x+1,y,z)}L{P(x+1,y+1,z)}L{P(x+1,y+1,z+1)}L{P(x+1,y,z+1)}Z" fill="{shade(c, .68)}"/>')
        outs.append("".join(out))
    return outs, (lambda x, y, z: tuple(float(v) for v in P(x, y, z).split(",")))


def lotus_voxels():
    """A little round pond with a stone rim, two lily pads, one open lotus and a bud.
    -> (pond, floating) voxel dicts; the floating one bobs."""
    rnd = random.Random(5)
    pond, fl = {}, {}
    R = 14
    for x in range(-17, 18):
        for y in range(-17, 18):
            r = math.hypot(x, y * 1.06)
            if r > R + .5:
                continue
            if r > R - 1.6:                                        # pale stone rim
                c = rnd.choice(["#e4ddcf", "#d8d0c0", "#ece6da"])
                pond[(x, y, 0)] = pond[(x, y, 1)] = c
            else:
                pond[(x, y, 0)] = rnd.choice(["#7cc6e2", "#6dbcdc", "#86cde6", "#74c0df"])

    def pad(cxp, cyp, rp, notch):
        for x in range(int(cxp - rp - 1), int(cxp + rp + 2)):
            for y in range(int(cyp - rp - 1), int(cyp + rp + 2)):
                dx, dy = x + .5 - cxp, y + .5 - cyp
                r = math.hypot(dx, dy)
                if r > rp:
                    continue
                ang = math.atan2(dy, dx)
                if r > 1 and abs((ang - notch + math.pi) % (2 * math.pi) - math.pi) < .3:
                    continue                                       # the lily-pad notch
                vein = r > 1.2 and min(abs((ang - k * math.pi / 4 + math.pi) % (2 * math.pi) - math.pi)
                                       for k in range(8)) * r < .45
                fl[(x, y, 1)] = "#8cc46d" if vein else rnd.choice(["#6aa956", "#72b05c", "#64a050"])

    pad(.5, .5, 10.0, .8)
    pad(8.5, -8.5, 3.2, 2.4)

    # the lotus, hand-laid on the grid so every petal is a clean pointed diamond
    ox_, oy_ = 0, 0
    def put(x, y, z, c):
        fl[(ox_ + x, oy_ + y, z)] = c

    for u in range(3, 9):                                          # 4 wide outer petals, tips curl up
        w = {3: 1, 4: 2, 5: 2, 6: 1, 7: 1, 8: 0}[u]
        z = {7: 3, 8: 4}.get(u, 2)
        c = "#f6b3cf" if u < 6 else "#f9c6db" if u < 8 else "#fde0ec"
        for v in range(-w, w + 1):
            for x, y in ((u, v), (-u, v), (v, u), (v, -u)):
                for zz in range(max(2, z - 1), z + 1):
                    put(x, y, zz, c if zz == z else "#f2a6c6")
    for i in range(1, 9):                                          # 4 diagonal petals, a little deeper pink
        for j in range(1, 9):
            d = i + j
            if not (4 <= d <= 10) or abs(i - j) > (2 if d <= 7 else 1 if d <= 9 else 0):
                continue
            z = 3 if d <= 6 else 4 if d <= 8 else 5 if d == 9 else 6
            c = "#ee93b5" if d <= 7 else "#f3abc8" if d <= 9 else "#f9cfe0"
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                for zz in range(max(3, z - 1), z + 1):
                    put(sx * i, sy * j, zz, c if zz == z else "#e8869f")
    for x in range(-2, 3):                                         # inner cup around the golden centre
        for y in range(-2, 3):
            if max(abs(x), abs(y)) == 2 and abs(x) + abs(y) < 4:
                top = 6 if 0 in (x, y) else 5
                for z in range(2, top + 1):
                    put(x, y, z, "#e2779f" if z < top else "#ec8fb0")
            elif max(abs(x), abs(y)) < 2:
                put(x, y, 2, "#7fb764")
    for x, y in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        put(x, y, 3, "#f5cf5a")
    put(0, 0, 4, "#f0b93c")

    bx, by = 8, -9                                                 # a closed bud on a stem
    for z in range(2, 7):
        fl[(bx, by, z)] = "#5f9a52"
    for x in (bx - 1, bx, bx + 1):
        for y in (by - 1, by, by + 1):
            if abs(x - bx) + abs(y - by) < 2:
                for z in (7, 8, 9):
                    fl[(x, y, z)] = ["#ec8fb6", "#f4b3cd", "#fad3e2"][z - 7]
    fl[(bx, by, 10)] = fl[(bx, by, 11)] = "#e27aa5"
    return pond, fl


# ---------- card ----------
def build(theme, css, data, now):
    c = THEMES[theme]

    style = f"""<style>{css}
.ink{{fill:{c['ink']}}}.sub{{fill:{c['sub']}}}.mut{{fill:{c['mut']}}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
@keyframes blink{{50%{{opacity:0}}}}
.name{{animation:rise 1s ease-out both}}
.about{{animation:rise 1s ease-out .3s both}}
.cursor{{fill:{c['cursor']};animation:blink 1.1s steps(1) infinite}}
@keyframes float{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
@keyframes glint{{0%,100%{{opacity:0}}50%{{opacity:.95}}}}
.float{{animation:float 3.2s ease-in-out infinite}}
.glint{{animation:glint 2.4s ease-in-out infinite}}
</style>"""

    body = [f'<g class="name">{t(X0 - 4, 110, "InterD", 600, 96, "ink", NAME, chr(32) + "letter-spacing=" + chr(34) + "-2" + chr(34))}</g>',
            f'<rect class="cursor" x="{X0 + NAME_W + 10}" y="36" width="7" height="82" rx="1"/>']

    about = []
    for (label, value), x in zip(ABOUT, (X0, X0 + 330, X0 + 960)):
        about += [t(x, 196, "InterT", 400, 24, "mut", label), t(x, 236, "InterT", 500, 30, "ink", value)]
    body.append(f'<g class="about">{"".join(about)}</g>')

    (pond_svg, float_svg), P = voxels_svg(list(lotus_voxels()), (1470, 30, 1752, H - 30))
    rnd = random.Random(3)
    glints = []
    for i in range(9):                                             # sun glints twinkling on the water
        ang, rr = rnd.uniform(0, 6.28), rnd.uniform(8, 13)
        gx, gy = P(rr * math.cos(ang), rr * math.sin(ang), 1)
        glints.append(f'<rect class="glint" x="{gx - 2:.1f}" y="{gy - 2:.1f}" width="4" height="4" fill="#ffffff" '
                      f'style="animation-delay:-{rnd.uniform(0, 2.4):.2f}s"/>')
    body.append(f'<g shape-rendering="crispEdges">{pond_svg}</g>{"".join(glints)}'
                f'<g class="float" shape-rendering="crispEdges">{float_svg}</g>')

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W // 2}" height="{H // 2}" viewBox="0 0 {W} {H}">{style}{"".join(body)}</svg>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--data")
    a = ap.parse_args()
    data = json.load(open(a.data)) if a.data else {}
    css = open(os.path.join(HERE, "assets", "fonts.css")).read()
    now = datetime.datetime.now(TZ)
    os.makedirs(a.out, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(a.out, f"hello_{theme}.svg"), "w") as f:
            f.write(build(theme, css, data, now))


if __name__ == "__main__":
    main()
