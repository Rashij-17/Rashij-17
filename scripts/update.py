import html, json, os, re
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone, timedelta

projects = {
    "Lecture Lens": ["lecturelens"],
    "Parellel": ["parellel", "parallel", "theparellel", "theparallel"],
    "Foresight": ["foresight"],
}


def fetch(endpoint, data=None):
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    with urlopen(Request("https://api.github.com/" + endpoint, data, headers), timeout=30) as r:
        return json.load(r)


def render_track_svg(index, name, lang, date, is_latest):
    """Render a dark-navy project track card SVG matching the profile theme."""
    safe_name = html.escape(name)
    safe_lang = html.escape(lang)
    safe_date = html.escape(date)
    pill_w = max(64, len(lang) * 8 + 24)
    pill_x = 612 - pill_w
    latest_svg = ""
    if is_latest:
        badge_x = 76 + len(name) * 11
        latest_svg = (
            f'<rect x="{badge_x}" y="17" width="66" height="22" rx="11" fill="#182e4a" stroke="#2f527a"/>'
            f'<text x="{badge_x + 33}" y="32" text-anchor="middle" font-family="Verdana,sans-serif" '
            f'font-size="10" font-weight="bold" letter-spacing="1" fill="#82b9ed">LATEST</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="56" viewBox="0 0 800 56">'
        '<rect x="1" y="1" width="798" height="54" rx="12" fill="#0b1425" stroke="#233b59"/>'
        '<rect x="16" y="14" width="34" height="28" rx="8" fill="#182e4a"/>'
        f'<text x="33" y="33" text-anchor="middle" font-family="Verdana,sans-serif" font-size="13" '
        f'font-weight="bold" fill="#82b9ed">{index:02}</text>'
        f'<text x="66" y="34" font-family="Verdana,sans-serif" font-size="16" font-weight="bold" '
        f'fill="#e3efff">{safe_name}</text>'
        f'{latest_svg}'
        f'<rect x="{pill_x}" y="15" width="{pill_w}" height="26" rx="13" fill="#182e4a"/>'
        f'<text x="{pill_x + pill_w / 2:.1f}" y="32" text-anchor="middle" font-family="Verdana,sans-serif" '
        f'font-size="12" fill="#9db9d8">{safe_lang}</text>'
        f'<text x="748" y="33" text-anchor="end" font-family="Verdana,sans-serif" font-size="12" '
        f'fill="#9db9d8">{safe_date}</text>'
        '<path d="M764 33l10-10m-7 0h7v7" fill="none" stroke="#82b9ed" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        '</svg>'
    )


def render_tracks(repos):
    """Build clickable SVG track cards and markdown block for all configured projects."""
    entries = []
    latest_push = ""
    for i, (name, aliases) in enumerate(projects.items(), 1):
        match = next((r for r in repos if re.sub("[^a-z0-9]", "", r["name"].lower()) in aliases and not r["private"]), None)
        url = f"https://github.com/Rashij-17?tab=repositories&q={aliases[0]}"
        lang = date = "—"
        pushed_at = ""
        if match:
            url = match["html_url"]
            lang = match["language"] or "—"
            if match["pushed_at"]:
                pushed_at = match["pushed_at"]
                date = pushed_at[:10]
                if pushed_at > latest_push:
                    latest_push = pushed_at
        entries.append((i, name, url, lang, date, pushed_at))

    links = []
    track_svgs = {}
    for i, name, url, lang, date, pushed_at in entries:
        is_latest = bool(latest_push and pushed_at == latest_push)
        svg_path = f"assets/track-{i}.svg"
        track_svgs[svg_path] = render_track_svg(i, name, lang, date, is_latest)
        alt = html.escape(f"{i:02} · {name} ({lang}, {date})")
        links.append(f'<a href="{html.escape(url)}"><img src="{svg_path}" width="100%" alt="{alt}"/></a>')
    return "\n".join(links), track_svgs


def render(repos, collection):
    rows, track_svgs = render_tracks(repos)
    days = [d for w in collection["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    if not days:
        raise ValueError("No calendar data")
    run = best = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    if not days[-1]["contributionCount"]:
        run = 0
        for d in reversed(days[:-1]):
            if not d["contributionCount"]:
                break
            run += 1
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 220" width="800" height="220"><rect width="800" height="220" rx="16" fill="#0b1425"/>']
    for i, (label, value) in enumerate([("Commit contributions", collection["totalCommitContributions"]), ("Current streak", f"{run}d"), ("Best streak", f"{best}d")]):
        x = 32 + i * 255
        svg.append(f'<text x="{x}" y="50" fill="#dbebff" font-family="sans-serif" font-size="30">{value}</text><text x="{x}" y="74" fill="#9db9d8" font-family="sans-serif" font-size="15">{label}</text>')
    for i, d in enumerate(days[-84:]):
        h = min(72, 3 + 6 * d["contributionCount"])
        color = "#82b9ed" if h > 3 else "#29405e"
        svg.append(f'<rect x="{32+i*8.8:.1f}" y="{166-h}" width="5" height="{h}" rx="2" fill="{color}"><title>{d["date"]} · {d["contributionCount"]}</title><animate attributeName="opacity" values="1;.55;1" dur="4s" begin="{i*.05:.2f}s" repeatCount="indefinite"/></rect>')
    svg.append(f'<text x="32" y="199" font-family="sans-serif" font-size="14" fill="#9db9d8">Daily contributions / 12 weeks ending {days[-1]["date"]}</text></svg>')
    return rows, track_svgs, "".join(svg)


def main():
    repos = []
    for page in range(1, 101):
        batch = fetch(f"users/Rashij-17/repos?type=owner&sort=pushed&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
    now = datetime.now(timezone.utc)
    query = """query($start: DateTime!, $end: DateTime!) {
      user(login:"Rashij-17") { contributionsCollection(from:$start,to:$end) {
        totalCommitContributions contributionCalendar { weeks { contributionDays { date contributionCount } } }
      } }
    }"""
    start = (now - timedelta(days=364)).strftime("%Y-%m-%dT00:00:00Z")
    data = fetch("graphql", json.dumps(dict(query=query, variables=dict(start=start, end=now.isoformat()))).encode())
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    rows, track_svgs, svg = render(repos, data["data"]["user"]["contributionsCollection"])
    for rel_path, content in track_svgs.items():
        Path(rel_path).write_text(content, encoding="utf8")
    Path("assets/contributions.svg").write_text(svg, encoding="utf8")
    path = Path("README.md")
    before, rest = path.read_text(encoding="utf8").split("<!-- tracks -->")
    _, after = rest.split("<!-- end tracks -->")
    after = after.split("<!-- stats -->")[0]
    path.write_text(
        before
        + "<!-- tracks -->\n"
        + rows
        + "\n<!-- end tracks -->"
        + after
        + '<!-- stats -->\n<img src="assets/contributions.svg" width="100%" alt="Commits, streaks and daily contributions"/>\n',
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
