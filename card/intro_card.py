"""Intro card (name + what I code with), set in the same type and colours as the garden card.
Static: run once after editing, not from Actions.

usage: python3 card/intro_card.py assets      -> assets/intro_light.svg, assets/intro_dark.svg
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))

NAME = "Sophia Park"
LINES = ["Math and Computer Science at NYU",
         "data science · machine learning · finance"]
STACK = [  # (label, accent, items)
    ("languages", "#6fa35a", ["Python", "Java", "C", "JavaScript", "TypeScript"]),
    ("data and ml", "#b79ae0", ["PyTorch", "MySQL", "MongoDB"]),
    ("web", "#f2a7c3", ["React", "Node.js", "Spring", "HTML", "CSS"]),
    ("tools", "#5fa8a0", ["Git", "Docker"]),
]
THEMES = {
    "light": {"ink": "#1d3a22", "sub": "#3f6447", "mut": "#5a7a5c", "rule": "#1d3a22"},
    "dark": {"ink": "#f4ecd4", "sub": "#d8cfae", "mut": "#a9b893", "rule": "#f4ecd4"},
}

W, X0 = 1760, 80          # 2x coordinates, shown at 880px like the garden card


def t(x, y, fam, w, sz, cls, txt, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="\'{fam}\', Inter, -apple-system, Segoe UI, sans-serif" '
            f'font-weight="{w}" font-size="{sz}" class="{cls}" {extra}>{txt}</text>')


def build(theme, css):
    c = THEMES[theme]
    out = [t(X0 - 4, 140, "InterD", 600, 96, "ink", NAME, 'letter-spacing="-2"'),
           t(X0, 200, "InterT", 400, 28, "sub", LINES[0]),
           t(X0, 244, "InterT", 400, 28, "mut", LINES[1]),
           f'<rect x="{X0}" y="300" width="{W - 2 * X0}" height="2" class="rule" opacity=".14"/>',
           t(X0, 366, "Mono", 400, 20, "mut", "things i code with")]
    colw = (W - 2 * X0) // len(STACK)
    for i, (label, accent, items) in enumerate(STACK):
        x = X0 + i * colw
        out.append(f'<rect x="{x}" y="414" width="14" height="14" fill="{accent}"/>')
        out.append(t(x + 26, 428, "Mono", 400, 20, "mut", label))
        for j, item in enumerate(items):
            out.append(t(x, 486 + j * 46, "InterT", 500, 32, "ink", item))
    h = 486 + 4 * 46 + 40
    style = (f"<style>{css}.ink{{fill:{c['ink']}}}.sub{{fill:{c['sub']}}}"
             f".mut{{fill:{c['mut']}}}.rule{{fill:{c['rule']}}}</style>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W // 2}" height="{h // 2}" viewBox="0 0 {W} {h}">'
            f'{style}{"".join(out)}</svg>')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "assets"
    css = open(os.path.join(HERE, "assets", "fonts.css")).read()
    os.makedirs(out, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(out, f"intro_{theme}.svg"), "w") as f:
            f.write(build(theme, css))


if __name__ == "__main__":
    main()
