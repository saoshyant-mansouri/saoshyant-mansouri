"""Draws assets/telemetry.svg from live GitHub data (Mansouri Systems theme).

Runs in GitHub Actions with the built-in GITHUB_TOKEN. Standard library only.
Usage: python .github/telemetry/telemetry.py [--demo]
"""
import base64, datetime, json, os, sys, urllib.request
from xml.sax.saxutils import escape as e

USER = os.environ.get("TELEMETRY_USER", "saoshyant-mansouri")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "telemetry.svg")

INK, INK2, PAPER, PAPER2, PAPER3 = "#17150f", "#24221b", "#ece2c9", "#d8caa6", "#c4b48c"
GREEN, GREEN_L, ORANGE, YELLOW = "#2f5e50", "#467a69", "#e4572e", "#f2c84b"

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  pullRequests{totalCount}
  repositories(ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC, first:100){
    totalCount
    nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name } } } }
  }
  contributionsCollection{ totalCommitContributions contributionCalendar{ totalContributions } }
}}"""


def fetch():
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok:
        raise SystemExit("GITHUB_TOKEN is required")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "telemetry-svg"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    u = data["data"]["user"]
    langs = {}
    for r in u["repositories"]["nodes"]:
        for ed in r["languages"]["edges"]:
            langs[ed["node"]["name"]] = langs.get(ed["node"]["name"], 0) + ed["size"]
    for drop in ("HTML", "CSS", "SCSS", "Dockerfile", "Shell", "HCL", "Batchfile", "Makefile", "Procfile"):
        langs.pop(drop, None)
    return {
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "followers": u["followers"]["totalCount"],
        "prs": u["pullRequests"]["totalCount"],
        "commits": u["contributionsCollection"]["totalCommitContributions"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
    }


def font(name, fam):
    b = base64.b64encode(open(os.path.join(HERE, "fonts", name), "rb").read()).decode()
    return f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b}) format('woff2');}}"


def draw(d):
    W, H = 1200, 330
    s = []
    s.append(f'<rect width="{W}" height="{H}" fill="{INK2}"/>')
    # band
    s.append(f'<rect width="{W}" height="64" fill="{PAPER}"/><rect x="24" y="12" width="58" height="40" fill="{ORANGE}" stroke="{INK}" stroke-width="2"/>')
    s.append(f'<text x="53" y="44" text-anchor="middle" class="a" font-size="30" fill="{INK}">05</text><text x="98" y="46" class="a" font-size="36" fill="{INK}" letter-spacing="1">TELEMETRY</text>')
    synced = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    s.append(f'<text x="{W-24}" y="38" text-anchor="end" class="b" font-size="11" fill="{INK}" letter-spacing="1.5">LIVE FROM GITHUB · LAST SYNC {e(synced)}</text>')
    s.append(f'<line x1="0" y1="63" x2="{W}" y2="63" stroke="{INK}" stroke-width="2"/><line x1="0" y1="58" x2="{W}" y2="58" stroke="{INK}" stroke-width="1" opacity=".5"/>')
    # readouts
    cells = [("CONTRIBUTIONS", d["contribs"], "LAST 12 MONTHS"), ("COMMITS", d["commits"], "LAST 12 MONTHS"),
             ("PULL REQUESTS", d["prs"], "ALL TIME"), ("PUBLIC REPOS", d["repos"], "OWNED"),
             ("STARS", d["stars"], "EARNED"), ("FOLLOWERS", d["followers"], "CREW")]
    cw, x0, y0 = 182, 24, 88
    for i, (lab, val, sub) in enumerate(cells):
        x = x0 + i * (cw + 15)
        s.append(f'<rect x="{x}" y="{y0}" width="{cw}" height="112" fill="{INK}" stroke="{PAPER3}" stroke-width="1.5"/>')
        s.append(f'<text x="{x+14}" y="{y0+24}" class="b" font-size="10.5" fill="{YELLOW if i % 2 == 0 else ORANGE}" letter-spacing="1.5">{e(lab)}</text>')
        s.append(f'<text x="{x+14}" y="{y0+80}" class="a" font-size="50" fill="{PAPER}">{e(f"{val:,}")}</text>')
        s.append(f'<text x="{x+14}" y="{y0+100}" class="m" font-size="9.5" fill="{PAPER2}">{e(sub)}</text>')
        s.append(f'<circle class="led{i%3}" cx="{x+cw-16}" cy="{y0+20}" r="4" fill="{ORANGE}"/>')
    # fuel mix
    fy = 230
    s.append(f'<text x="24" y="{fy}" class="b" font-size="11" fill="{PAPER}" letter-spacing="2">FUEL MIX · LANGUAGES BY CODE SIZE</text>')
    langs = d["langs"][:6]
    tot = sum(v for _, v in langs) or 1
    fills = [ORANGE, YELLOW, PAPER, GREEN_L, "url(#hatchL)", PAPER3]
    bx, bw, by = 24, W - 48, fy + 14
    s.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="30" fill="{INK}" stroke="{PAPER2}" stroke-width="1.5"/>')
    x = bx
    for (name, v), f in zip(langs, fills):
        w = bw * v / tot
        s.append(f'<rect x="{x:.1f}" y="{by}" width="{w:.1f}" height="30" fill="{f}" stroke="{INK}" stroke-width="1.5"/>')
        x += w
    lx, ly = 24, by + 62
    for (name, v), f in zip(langs, fills):
        label = f"{name} {v / tot * 100:.0f}%"
        s.append(f'<rect x="{lx}" y="{ly-11}" width="14" height="14" fill="{f}" stroke="{PAPER2}" stroke-width="1"/><text x="{lx+22}" y="{ly}" class="m" font-size="12" fill="{PAPER}">{e(label)}</text>')
        lx += 22 + len(label) * 12 * 0.612 + 30
    if not langs:
        s.append(f'<text x="{bx+12}" y="{by+20}" class="m" font-size="12" fill="{PAPER2}">no language data yet</text>')

    css = (font("anton.woff2", "Anton") + font("mono.woff2", "SMono") + font("monob.woff2", "SMonoB") +
           ".a{font-family:'Anton',Impact,sans-serif}.m{font-family:'SMono','Courier New',monospace}"
           ".b{font-family:'SMonoB','Courier New',monospace;font-weight:700}"
           ".led0{animation:l 1.4s steps(1) infinite}.led1{animation:l 1.4s steps(1) .45s infinite}.led2{animation:l 1.4s steps(1) .9s infinite}"
           "@keyframes l{50%{fill:#5a2a1a}}")
    grain = ('<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="17" stitchTiles="stitch"/>'
             '<feColorMatrix type="matrix" values="0 0 0 0 .93  0 0 0 0 .89  0 0 0 0 .79  0 0 0 2.6 -1.55"/></filter>'
             f'<pattern id="hatchL" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="{INK}"/><line x1="0" y1="0" x2="0" y2="7" stroke="{PAPER}" stroke-width="2"/></pattern>')
    s.append(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity=".3"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub telemetry for {USER}">'
            f'<title>GitHub telemetry for {e(USER)}</title><defs><style>{css}</style>{grain}</defs>' + "".join(s) + "</svg>")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        data = {"repos": 0, "stars": 0, "followers": 0, "prs": 0, "commits": 0, "contribs": 0, "langs": []}
    else:
        data = fetch()
    open(OUT, "w").write(draw(data))
    print("wrote", OUT, {k: v for k, v in data.items() if k != "langs"}, data["langs"][:6])
