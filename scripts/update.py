import json, os, re
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone, timedelta

projects = {"Lecture Lens":["lecturelens"], "Parellel":["parellel","parallel","theparellel","theparallel"], "Foresight":["foresight"]}
def fetch(endpoint, data=None):
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    with urlopen(Request("https://api.github.com/"+endpoint, data, headers), timeout=30) as r:
        return json.load(r)

def render(repos, collection):
    rows = ["| Track | Project | Language | Last push (UTC) |","|:--|:--|:--|:--|"]
    found = []
    for i,(name,aliases) in enumerate(projects.items(),1):
        match = next((r for r in repos if re.sub('[^a-z0-9]', '', r['name'].lower()) in aliases and not r['private']),None)
        url = f"https://github.com/Rashij-17?tab=repositories&q={aliases[0]}"
        lang = date = "—"
        if match:
            url = match['html_url']
            lang = match['language'] or "—"
            if match['pushed_at']:
                date = match['pushed_at'][:10]
                found.append((match['pushed_at'],name,url))
        rows.append(f"| {i:02} | [{name}]({url}) | {lang} | {date} |")
    if found:
        _,name,url = max(found)
        rows.extend(["",f"Most recent push on this playlist · [{name}]({url})"])
    days = [d for w in collection['contributionCalendar']['weeks'] for d in w['contributionDays']]
    if not days: raise ValueError("No calendar data")
    run = best = 0
    for d in days:
        run = run + 1 if d['contributionCount'] else 0
        best = max(best,run)
    if not days[-1]['contributionCount']:
        run = 0
        for d in reversed(days[:-1]):
            if not d['contributionCount']: break
            run += 1
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 220" width="800" height="220"><rect width="800" height="220" rx="16" fill="#0b1425"/>']
    for i,(label,value) in enumerate([("Commit contributions",collection['totalCommitContributions']),("Current streak",f"{run}d"),("Best streak",f"{best}d")]):
        x = 32+i*255
        svg.append(f'<text x="{x}" y="50" fill="#dbebff" font-family="sans-serif" font-size="30">{value}</text><text x="{x}" y="74" fill="#9db9d8" font-family="sans-serif" font-size="15">{label}</text>')
    for i,d in enumerate(days[-84:]):
        h = min(72, 3+6*d['contributionCount'])
        color = "#82b9ed" if h>3 else "#29405e"
        svg.append(f'<rect x="{32+i*8.8:.1f}" y="{166-h}" width="5" height="{h}" rx="2" fill="{color}"><title>{d["date"]} · {d["contributionCount"]}</title><animate attributeName="opacity" values="1;.55;1" dur="4s" begin="{i*.05:.2f}s" repeatCount="indefinite"/></rect>')
    svg.append(f'<text x="32" y="199" font-family="sans-serif" font-size="14" fill="#9db9d8">Daily contributions / 12 weeks ending {days[-1]["date"]}</text></svg>')
    return "\n".join(rows), "".join(svg)

def main():
    repos = []
    for page in range(1,101):
        batch = fetch(f"users/Rashij-17/repos?type=owner&sort=pushed&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch)<100: break
    now = datetime.now(timezone.utc)
    query = """query($start: DateTime!, $end: DateTime!) {
      user(login:"Rashij-17") { contributionsCollection(from:$start,to:$end) {
        totalCommitContributions contributionCalendar { weeks { contributionDays { date contributionCount } } }
      } }
    }"""
    start = (now-timedelta(days=364)).strftime('%Y-%m-%dT00:00:00Z')
    data = fetch("graphql", json.dumps(dict(query=query, variables=dict(start=start,end=now.isoformat()))).encode())
    if data.get('errors'): raise RuntimeError(data['errors'])
    rows,svg = render(repos,data['data']['user']['contributionsCollection'])
    path = Path('README.md')
    before,rest = path.read_text(encoding='utf8').split('<!-- tracks -->')
    _,after = rest.split('<!-- end tracks -->')
    after = after.split('<!-- stats -->')[0]
    Path('assets/contributions.svg').write_text(svg, encoding='utf8')
    path.write_text(before+'<!-- tracks -->\n'+rows+'\n<!-- end tracks -->'+after+'<!-- stats -->\n<img src="assets/contributions.svg" width="100%" alt="Commits, streaks and daily contributions"/>\n',encoding='utf8')

if __name__ == '__main__':
    main()
