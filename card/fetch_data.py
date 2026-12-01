"""Fetch GitHub contribution data + Seoul sunrise/sunset -> data.json for garden_card.py.
Standard library only.

env: GH_TOKEN (GITHUB_TOKEN works for public contributions; a PAT with read:user also counts private ones)
     GH_USER  (e.g. sophiasuebeen)
usage: python3 fetch_data.py data.json
"""
import datetime, json, os, sys, urllib.request

USER = os.environ.get("GH_USER", "sophiasuebeen")
TOKEN = os.environ["GH_TOKEN"]

QUERY = """
query($login:String!){ user(login:$login){ contributionsCollection{
  totalCommitContributions totalPullRequestContributions totalIssueContributions
  contributionCalendar{ totalContributions weeks{ contributionDays{ date weekday contributionCount } } }
}
  repositories(first:5, ownerAffiliations:OWNER, privacy:PUBLIC, orderBy:{field:PUSHED_AT, direction:DESC}){
    nodes{ name isFork }
  }
}}"""


def gql():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "garden-card"})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    if "errors" in j:
        raise SystemExit(j["errors"])
    u = j["data"]["user"]
    c = u["contributionsCollection"]
    # most recently pushed public repo, skipping this profile repo (the hourly bot pushes to it)
    c["recent_repo"] = next((r["name"] for r in u["repositories"]["nodes"]
                             if not r["isFork"] and r["name"].lower() != USER.lower()), None)
    return c


def seoul_weather():
    """-> (sunrise, sunset, {"temp": 3.2, "code": 0}) ; Nones if Open-Meteo is unreachable."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=37.5665&longitude=126.978"
           "&daily=sunrise,sunset&current=temperature_2m,weather_code&timezone=Asia%2FSeoul&forecast_days=1")
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            j = json.load(r)
        d, cur = j["daily"], j.get("current") or {}
        now = {"temp": cur.get("temperature_2m"), "code": cur.get("weather_code")}
        return d["sunrise"][0], d["sunset"][0], now      # "2026-12-01T07:31"
    except Exception:
        return None, None, None


def main():
    c = gql()
    cal = c["contributionCalendar"]
    weeks, days = [], []
    for w in cal["weeks"]:
        row = [0] * 7
        for d in w["contributionDays"]:
            row[d["weekday"]] = d["contributionCount"]
            days.append((d["date"], d["contributionCount"]))
        weeks.append(row)

    best = cur = 0
    for _, n in days:
        cur = cur + 1 if n > 0 else 0
        best = max(best, cur)
    bdate, bcount = max(days, key=lambda x: x[1])
    active = [n for _, n in days if n > 0]
    busiest = f'{bcount} · {datetime.date.fromisoformat(bdate).strftime("%b")} {int(bdate[-2:])}' if bcount else "—"

    sunrise, sunset, weather = seoul_weather()
    out = {
        "weeks": weeks[-52:],
        "stats": {
            "total": cal["totalContributions"],
            "commits": c["totalCommitContributions"],
            "prs": c["totalPullRequestContributions"],
            "issues": c["totalIssueContributions"],
            "streak": best,
            "busiest": busiest,
            "avg": f"{sum(active) / len(active):.1f}" if active else "0",
        },
        "sunrise": sunrise,
        "sunset": sunset,
        "weather": weather,
        "recent_repo": c.get("recent_repo"),
    }
    json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out["stats"], ensure_ascii=False), sunrise, sunset)


if __name__ == "__main__":
    main()
