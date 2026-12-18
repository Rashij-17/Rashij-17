import html, json, os, re
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone, timedelta

projects = {
    "Lecture Lens": ["lecturelens"],
    "Parellel": ["parellel", "parallel", "theparellel", "theparallel"],
    "Foresight": ["foresight"],
}

LANG_COLORS = {
    "Python": "#38bdf8",
    "JavaScript": "#facc15",
    "TypeScript": "#60a5fa",
    "C++": "#f472b6",
    "HTML": "#fb7185",
    "PHP": "#a78bfa",
}

SANS_FONT = "'Segoe UI', 'SF Pro Display', system-ui, -apple-system, sans-serif"
MONO_FONT = "'Cascadia Code', 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"


def fetch(endpoint, data=None):
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    with urlopen(Request("https://api.github.com/" + endpoint, data, headers), timeout=30) as r:
        return json.load(r)


def render_track_svg(index, name, lang, date, is_latest):
    """Render a Midnight Aurora gradient track card SVG for a project."""
    safe_name = html.escape(name)
    safe_lang = html.escape(lang)
    safe_date = html.escape(date)
    lang_dot = LANG_COLORS.get(lang, "#a855f7")
    pill_w = max(84, len(lang) * 8 + 38)
    pill_x = 616 - pill_w
    latest_svg = ""
    if is_latest:
        badge_x = 76 + len(name) * 11
        latest_svg = (
            f'<rect x="{badge_x}" y="19" width="76" height="24" rx="12" fill="#25153c" stroke="#ec4899" stroke-opacity="0.65"/>'
            f'<text x="{badge_x + 38}" y="35" text-anchor="middle" font-family="{MONO_FONT}" '
            f'font-size="10.5" font-weight="700" letter-spacing="1" fill="#f472b6">LATEST</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="62" viewBox="0 0 800 62">'
        "<defs>"
        '<linearGradient id="tbg" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#0b0d1b"/><stop offset="55%" stop-color="#12142c"/><stop offset="100%" stop-color="#1b1235"/>'
        "</linearGradient>"
        '<linearGradient id="tborder" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.5"/><stop offset="50%" stop-color="#a855f7" stop-opacity="0.5"/><stop offset="100%" stop-color="#ec4899" stop-opacity="0.5"/>'
        "</linearGradient>"
        '<linearGradient id="tarrow" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#ec4899"/>'
        "</linearGradient>"
        "</defs>"
        '<rect x="1" y="1" width="798" height="60" rx="14" fill="url(#tbg)" stroke="url(#tborder)" stroke-width="1.3"/>'
        '<rect x="16" y="13" width="36" height="36" rx="10" fill="#171936" stroke="url(#tborder)" stroke-opacity="0.7"/>'
        f'<text x="34" y="36" text-anchor="middle" font-family="{MONO_FONT}" font-size="13" font-weight="700" fill="#a5f3fc">{index:02}</text>'
        f'<text x="68" y="37" font-family="{SANS_FONT}" font-size="16.5" font-weight="700" fill="#f8fafc">{safe_name}</text>'
        f"{latest_svg}"
        f'<rect x="{pill_x}" y="17" width="{pill_w}" height="28" rx="14" fill="#171936" stroke="#2d325a"/>'
        f'<circle cx="{pill_x + 15}" cy="31" r="4.5" fill="{lang_dot}"/>'
        f'<text x="{pill_x + 26}" y="35" font-family="{MONO_FONT}" font-size="12" fill="#e2e8f0">{safe_lang}</text>'
        f'<text x="744" y="35" text-anchor="end" font-family="{MONO_FONT}" font-size="12" fill="#94a3b8">{safe_date}</text>'
        '<path d="M761 36l11-11m-8 0h8v8" fill="none" stroke="url(#tarrow)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>"
    )


def render_tracks(repos):
    """Build clickable gradient SVG track cards and HTML block for configured projects."""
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

    stat_cards = [
        ("COMMIT CONTRIBUTIONS", collection["totalCommitContributions"], "#38bdf8"),
        ("CURRENT STREAK", f"{run}d", "#c084fc"),
        ("BEST STREAK", f"{best}d", "#f472b6"),
    ]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 242" width="800" height="242">',
        "<defs>",
        '<linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0%" stop-color="#090a14"/><stop offset="55%" stop-color="#111329"/><stop offset="100%" stop-color="#1a1033"/>',
        "</linearGradient>",
        '<linearGradient id="cborder" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.65"/><stop offset="50%" stop-color="#a855f7" stop-opacity="0.6"/><stop offset="100%" stop-color="#ec4899" stop-opacity="0.65"/>',
        "</linearGradient>",
        '<linearGradient id="barGrad" x1="0" y1="1" x2="0" y2="0">',
        '<stop offset="0%" stop-color="#38bdf8"/><stop offset="55%" stop-color="#a855f7"/><stop offset="100%" stop-color="#ec4899"/>',
        "</linearGradient>",
        "</defs>",
        '<rect x="1" y="1" width="798" height="240" rx="18" fill="url(#cbg)" stroke="url(#cborder)" stroke-width="1.5"/>',
    ]
    for i, (label, value, color) in enumerate(stat_cards):
        x = 24 + i * 256
        svg.append(
            f'<rect x="{x}" y="20" width="240" height="72" rx="12" fill="#131630" stroke="#282d54"/>'
            f'<text x="{x + 18}" y="54" fill="{color}" font-family="{SANS_FONT}" font-size="28" font-weight="800">{value}</text>'
            f'<text x="{x + 18}" y="76" fill="#94a3b8" font-family="{MONO_FONT}" font-size="10.5" letter-spacing="1.5">{label}</text>'
        )
    for i, d in enumerate(days[-84:]):
        h = min(78, 4 + 6 * d["contributionCount"])
        fill = "url(#barGrad)" if h > 4 else "#1f2444"
        svg.append(
            f'<rect x="{26 + i * 8.95:.1f}" y="{186 - h}" width="5.5" height="{h}" rx="2.75" fill="{fill}">'
            f'<title>{d["date"]} · {d["contributionCount"]}</title>'
            f'<animate attributeName="opacity" values="1;.58;1" dur="4s" begin="{i * .045:.2f}s" repeatCount="indefinite"/>'
            "</rect>"
        )
    svg.append(
        f'<text x="26" y="218" font-family="{MONO_FONT}" font-size="11.5" letter-spacing="1.5" fill="#94a3b8">'
        f'DAILY CONTRIBUTIONS · 12 WEEKS ENDING {html.escape(days[-1]["date"])}</text></svg>'
    )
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
    text = path.read_text(encoding="utf8")
    before_tracks, rest = text.split("<!-- tracks -->")
    _, between = rest.split("<!-- end tracks -->")
    between, stats_rest = between.split("<!-- stats -->")
    after_stats = stats_rest.split("<!-- end stats -->", 1)[1] if "<!-- end stats -->" in stats_rest else ""
    path.write_text(
        before_tracks
        + "<!-- tracks -->\n"
        + rows
        + "\n<!-- end tracks -->"
        + between
        + '<!-- stats -->\n<img src="assets/contributions.svg" width="100%" alt="Commits, streaks and daily contributions"/>\n<!-- end stats -->'
        + after_stats,
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
