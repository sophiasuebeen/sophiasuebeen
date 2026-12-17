"""Contribution Garden card — picks day / golden-hour lighting from the current Seoul time.
Standard library only. Run hourly from GitHub Actions.

usage:
  python3 garden_card.py OUT_DIR [--mode auto|day|golden|night] [--theme auto|summer|winter] [--sunrise 07:30 --sunset 17:15] [--data data.json]

  --sunrise/--sunset : today's local times (e.g. from Open-Meteo daily=sunrise,sunset). Optional.
  --data             : {"weeks": [[sun..sat], ...52 weeks], "stats": {"total":137, "commits":34, "prs":14,
                         "streak":5, "busiest":"34 · Nov 6", "avg":"9.1"}}
writes OUT_DIR/garden_light.svg and OUT_DIR/garden_dark.svg (+ prints the chosen mode)
"""
import argparse, datetime, os, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Asia/Seoul")


def _hm(s, today):
    h, m = map(int, s.split(":")[-2:]) if "T" not in s else map(int, s.split("T")[1].split(":")[:2])
    return datetime.datetime.combine(today, datetime.time(h, m), TZ)


def pick_mode(now, sunrise=None, sunset=None):
    """night: 30min after sunset -> sunrise. golden: 1.5h before sunset -> 30min after, sunrise -> 1h after. day: otherwise."""
    today = now.date()
    sr = _hm(sunrise, today) if sunrise else datetime.datetime.combine(today, datetime.time(7, 30), TZ)
    ss = _hm(sunset, today) if sunset else datetime.datetime.combine(today, datetime.time(17, 30), TZ)
    if now < sr or now > ss + datetime.timedelta(minutes=30):
        return "night"
    if ss - datetime.timedelta(minutes=90) <= now <= ss + datetime.timedelta(minutes=30):
        return "golden"
    if sr <= now <= sr + datetime.timedelta(minutes=60):
        return "golden"
    return "day"


def layout(stats):
    def T(x, y, fam, w, sz, cls, txt, extra=""):
        return f'<text x="{x}" y="{y}" font-family="\'{fam}\'" font-weight="{w}" font-size="{sz}" class="{cls}" {extra}>{txt}</text>'

    def fn(theme):
        tx, ty = 1330, 560
        out = [T(tx - 4, ty, "InterD", 600, 108, "ink", stats["total"], 'letter-spacing="-2"'),
               T(tx, ty + 40, "InterT", 400, 23, "sub", "contributions in the last year")]
        rows = [("commits", stats["commits"], "pull reqs", stats["prs"]),
                ("best streak", f'{stats["streak"]} days', "per day", stats["avg"])]
        for i, (k1, v1, k2, v2) in enumerate(rows):
            y = ty + 104 + i * 84
            out += [T(tx, y, "Mono", 400, 20, "mut", k1), T(tx, y + 40, "InterT", 500, 34, "ink", v1),
                    T(tx + 190, y, "Mono", 400, 20, "mut", k2), T(tx + 190, y + 40, "InterT", 500, 34, "ink", v2)]
        y = ty + 272
        out += [T(tx, y, "Mono", 400, 20, "mut", "busiest day"), T(tx, y + 40, "InterT", 500, 34, "ink", stats["busiest"])]
        return out
    return fn


class Typo:
    def __init__(self, css, fn):
        self.css, self.fn = css, fn

    def __call__(self, theme):
        return self.fn(theme)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--mode", default="auto", choices=["auto", "day", "golden", "night"])
    ap.add_argument("--sunrise")
    ap.add_argument("--sunset")
    ap.add_argument("--data")
    ap.add_argument("--theme", default="auto", choices=["auto", "summer", "winter"],
                    help="auto = winter in Dec/Jan/Feb (Seoul), summer otherwise")
    a = ap.parse_args()

    sunrise, sunset = a.sunrise, a.sunset
    if a.data and not (sunrise and sunset):
        import json
        j = json.load(open(a.data))
        sunrise, sunset = sunrise or j.get("sunrise"), sunset or j.get("sunset")
    mode = a.mode if a.mode != "auto" else pick_mode(datetime.datetime.now(TZ), sunrise, sunset)
    os.environ["MODE"] = mode
    season = a.theme if a.theme != "auto" else ("winter" if datetime.datetime.now(TZ).month in (12, 1, 2) else "summer")
    os.environ["THEME"] = season
    if a.data:
        os.environ["GARDEN_DATA"] = os.path.abspath(a.data)
    sys.path.insert(0, HERE)
    import voxel2  # builds the world using MODE / GARDEN_DATA

    css = open(os.path.join(HERE, "assets", "fonts.css")).read()
    typo = Typo(css, layout(voxel2.STATS))
    faces = voxel2.raster_cull(voxel2.FACES)
    os.makedirs(a.out, exist_ok=True)
    for theme in ("light", "dark"):
        with open(os.path.join(a.out, f"garden_{theme}.svg"), "w") as f:
            f.write(voxel2.build(theme, faces, typo))
    print(season, mode)


if __name__ == "__main__":
    main()
