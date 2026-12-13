"""Render the profile's GitHub activity card with the Python standard library."""

import datetime as dt
import json
import os
from html import escape
from math import ceil, sqrt
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}"""

COLORS = {
    "NONE": "#243359",
    "FIRST_QUARTILE": "#4969ad",
    "SECOND_QUARTILE": "#88a5ff",
    "THIRD_QUARTILE": "#ce9dff",
    "FOURTH_QUARTILE": "#ffbc77",
}
DAY = dt.timedelta(days=1)


def streaks(days, today):
    """Return the current and longest runs within the calendar, in days."""
    active = {date for date, count in days.items() if count and date <= today}
    longest = run = 0
    for date in sorted(active):
        run = run + 1 if date - DAY in active else 1
        longest = max(longest, run)

    # Give the user the rest of today to extend yesterday's streak.
    date = today if today in active else today - DAY
    current = 0
    while date in active:
        current += 1
        date -= DAY
    return current, longest


def skyline(weeks, step):
    """Align one tower with each calendar column and light its windows by week."""
    counts = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks]
    peak = max(counts)
    # Three windows per floor, up to 17 floors. Preserve exact counts whenever
    # they fit. For very busy calendars the caption uses a qualitative scale.
    unit = max(1, ceil(peak / 51))
    legend = "1 lit window = 1 contribution" if unit == 1 else "More lights for busier weeks"
    scene = [f"""  <defs>
    <clipPath id="scene"><path d="M0 312h900v144h-4v6h-6v4H10v-4H4v-6H0Z"/></clipPath>
    <linearGradient id="dusk" x2="0" y2="1">
      <stop stop-color="#111936"/><stop offset=".33" stop-color="#273878"/>
      <stop offset=".64" stop-color="#625bb4"/><stop offset=".84" stop-color="#d67daa"/>
      <stop offset="1" stop-color="#ffb97a"/>
    </linearGradient>
    <linearGradient id="beam">
      <stop stop-color="#ffe49b" stop-opacity=".8"/><stop offset="1" stop-color="#ffe49b" stop-opacity="0"/>
    </linearGradient>
    <pattern id="windows" width="4" height="4" patternUnits="userSpaceOnUse">
      <path fill="#344579" d="M2 0h2v2H2z"/>
    </pattern>
    <pattern id="bridge" width="96" height="14" y="456" patternUnits="userSpaceOnUse">
      <path fill="#344574" d="M0 0h8v14H0zM14 1h5l12 12h-5zM87 1h-5L70 13h5z"/>
      <path fill="#6180bd" d="M1 0h2v14H1z"/>
    </pattern>
    <g id="car">
      <path fill="#0b1129" d="M0 5h90v17h-6v3H72v-3H18v3H6v-3H0z"/>
      <path fill="#8a98c7" d="M3 3h84v2H3zM15 1h18v2H15zm42 0h18v2H57z"/>
      <path fill="#ebdece" d="M2 5h86v16H2z"/>
      <path fill="#526191" d="M2 6h86v9H2zM10 5h9v16h-9zm61 0h9v16h-9z"/>
      <path fill="#ff9163" d="M2 15h86v3H2z"/>
      <path fill="#ffe49b" d="M3 7h5v6H3zM12 8h5v5h-5zM21 7h10v6H21zM33 7h10v6H33zM45 7h10v6H45zM57 7h12v6H57zM73 8h5v5h-5zM82 7h5v6h-5z"/>
      <path fill="#955976" d="M24 11h2v2h-2zm15-1h2v3h-2zm12 1h2v2h-2zm9-1h3v3h-3z"/>
      <path fill="#131c41" d="M14 6h1v15h-1zm61 0h1v15h-1zM2 18h86v1H2z"/>
    </g>
  </defs>
  <g clip-path="url(#scene)">
    <path fill="url(#dusk)" d="M0 312h900v110H0z"/>
    <path fill="#77e6cb" d="M28 331v-7h4v7zm6 0v-13h4v13zm6 0v-9h4v9z"/>
    <text class="caption" x="54" y="332">Weekly contributions</text>
    <text class="caption" x="872" y="332" text-anchor="end" style="fill:#ffda9d">{legend}</text>
    <g shape-rendering="crispEdges">
      <path fill="#ffdaaf" d="M762 348h4v4h4v9h-4v4h-4v2h-10v-2h-4v-4h-2v-3h5v3h8v-3h4v-7h-1z"/>
      <path fill="#d1ccff" d="M15 358h2v2h-2zM97 370h2v2h-2zM228 351h2v2h-2zM301 361h2v2h-2zM370 373h2v2h-2zM419 357h2v2h-2zM512 347h2v2h-2zM619 358h2v2h-2zM732 348h2v2h-2zM812 362h2v2h-2zM884 353h2v2h-2z"/>
      <path class="stars" fill="#fff4cb" d="M67 350h2v3h3v2h-3v3h-2v-3h-3v-2h3zM344 349h2v3h3v2h-3v3h-2v-3h-3v-2h3zM580 368h2v3h3v2h-3v3h-2v-3h-3v-2h3zM848 348h2v3h3v2h-3v3h-2v-3h-3v-2h3z"/>
      <path fill="#f8a1bc" opacity=".65" d="M0 378h22v-4h19v4h10v3H0zm44 9h42v2H44zm249-5h46v2h-46zm10-3h8v-4h14v4h8v3h-30zm134 10h34v2h-34zm236-14h27v-5h17v3h14v3h12v3h-70zm110 7h52v3h-52zm50-6h17v-3h12v-4h38v9h-67z"/>
      <path fill="#343778" d="M0 387h34v5h15v5h20v-3h14v4h29v8h20v3h86v-7h20v-5h21v-7h30v4h11v5h45v4h61v-6h21v-5h32v6h30v-5h33v10h141v-4h31v-6h14v-4h29v5h31v-6h22v6h42v-5h47v-5h21v39H0Z"/>"""]

    for i, (week, count) in enumerate(zip(weeks, counts)):
        # A square-root scale keeps quieter weeks legible beside the busiest.
        floors = 2 + round(15 * sqrt(count / peak)) if peak else 2
        height = 6 + floors * 4
        left = round(27 + i * step)
        if not week["contributionDays"]:
            continue
        start = week["contributionDays"][0]["date"]
        label = escape(f"Week of {start} · {count} contribution{'s' if count != 1 else ''}")
        scene.append(f'      <g transform="translate({left} {420-height})"><title>{label}</title>')
        scene.append(f'        <path fill="#111b42" d="M0 0h14v{height}H0z"/>')
        scene.append(f'        <path fill="url(#windows)" d="M1 4h12v{floors*4}H1z"/>')
        if count:
            lights = max(1, round(count / unit))
            slots = 3 * floors
            windows = []
            for k in range(lights):
                row, col = divmod((k * slots // lights + i * 5) % slots, 3)
                windows.append(f"M{2+4*col} {4+4*row}h2v2h-2z")
            scene.append(f'        <path fill="#ffda93" d="{"".join(windows)}"/>')
            scene.append('        <path fill="#b0bcfc" d="M0 0h14v1H0z"/>')
        if 10 <= floors < 17:
            scene.append('        <path fill="#131d42" d="M3 0v-3h3v-5h2v5h3v3z"/>')
            scene.append('        <path class="stars" fill="#ff947e" d="M6-9h2v2H6z"/>')
        scene.append('      </g>')

    scene.append("""      <path fill="#202f5c" d="M0 420h900v46H0z"/>
      <path fill="#0e1536" d="M0 443h900v23H0z"/>
      <path fill="#495884" d="M0 427h900v2H0zM0 450h900v6H0z"/>
      <path fill="#5371a5" d="M0 420h900v1H0z"/>
      <path fill="#101733" d="M10 450v-32h2v-4h2v-3h2v3h2v4h2v32zM880 450v-32h2v-4h2v-3h2v3h2v4h2v32z"/>
      <path fill="#ff936e" d="M13 420h4v6h-4zm870 0h4v6h-4z"/>
      <path fill="url(#bridge)" d="M0 456h900v10H0z"/>
      <path fill="#96a4db" d="M0 450h900v2H0z"/>
      <g transform="translate(0 425)">
        <g class="train">
          <use xlink:href="#car"/><use xlink:href="#car" x="90"/><use xlink:href="#car" x="180"/>
          <path fill="#748cbb" d="M38 3v-2h3v-2h3v-2h-3v-2h-5v-1h13v1h-5v1h3v4h-3v2h-3v1zM218 3v-2h3v-2h3v-2h-3v-2h-5v-1h13v1h-5v1h3v4h-3v2h-3v1z"/>
          <path fill="#dddfee" d="M0 8h3v12H0zM266 4h4v1h6v2h3v3h3v4h2v7h-18z"/>
          <path fill="#25355d" d="M269 7h6v2h3v3h2v2h-11z"/>
          <path fill="#ff9163" d="M266 15h18v3h-18z"/>
          <path fill="#fff4b8" d="M280 15h4v3h-4z"/>
          <path fill="url(#beam)" d="M284 15h9v-2h12v-3h27v14h-27v-3h-12v-3h-9z"/>
          <path fill="#ff4a65" d="M0 15h4v3H0z"/>
        </g>
      </g>
    </g>
  </g>""")
    return scene


def render(collection, today):
    calendar = collection["contributionCalendar"]
    weeks = calendar["weeks"]
    days = {
        dt.date.fromisoformat(day["date"]): day["contributionCount"]
        for week in weeks for day in week["contributionDays"]
    }
    if not days or min(days) > today:
        raise ValueError("Empty contribution calendar")

    current, longest = streaks(days, today)
    metrics = [
        ("Contributions", "Total", f'{calendar["totalContributions"]:,}'),
        ("Commits", "Commits", f'{collection["totalCommitContributions"]:,}'),
        ("Pull requests", "PRs", f'{collection["totalPullRequestContributions"]:,}'),
        ("Current streak", "Streak", f"{current}d"),
        ("Longest streak", "Best", f"{longest}d"),
    ]
    summary = ", ".join(f"{value} {label.lower()}" for label, _, value in metrics)
    updated = today.strftime("%d %b %Y")
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="900" height="466" viewBox="0 0 900 466" role="img" aria-labelledby="title summary">
  <title id="title">GitHub contributions over the past year</title>
  <desc id="summary">{summary}. Updated {updated} UTC. Each tower represents one week. Busier weeks have taller buildings and more lit windows.</desc>
  <style>
    text {{ fill: #c8d4f4; font: 16px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif }}
    .heading, .value {{ fill: #fff0d5; font: bold 22px Consolas, "Liberation Mono", monospace }}
    .value {{ font-size: 34px }}
    .streak {{ fill: #ffb478 }}
    .train {{ transform: translateX(308px) }}
    @media (prefers-reduced-motion: no-preference) {{
      .train {{ animation: commute 16s linear -8s infinite }}
      .stars {{ animation: glow 2s ease-in-out infinite alternate }}
    }}
    @keyframes commute {{ from {{ transform: translateX(-332px) }} to {{ transform: translateX(908px) }} }}
    @keyframes glow {{ from {{ opacity: .35 }} to {{ opacity: 1 }} }}
    .desktop {{ display: inline }}
    .mobile {{ display: none }}
    @media (max-width: 600px) {{
      .heading {{ font-size: 30px }}
      .caption {{ font-size: 28px }}
      .value {{ font-size: 41px }}
      .desktop {{ display: none }}
      .mobile {{ display: inline; font-size: 32px }}
    }}
  </style>
  <path fill="#111936" d="M10 0h880v4h6v6h4v306H0V10h4V4h6z"/>
  <path fill="#77e6cb" d="M28 22h10v10h-3v6h9v-6h-3V22h10v10h-3v10H35v3h3v10H28V45h3V32h-3Z"/>
  <text class="heading" x="66" y="46">GitHub · past year</text>
  <text class="desktop" x="872" y="44" text-anchor="end">Updated {updated} UTC</text>
  <text class="mobile" x="872" y="46" text-anchor="end">{updated}</text>
  <path stroke="#304470" d="M28 68h844M186 85v58M362 85v58M538 85v58M714 85v58"/>
  <g text-anchor="middle">"""]
    for i, (label, short, value) in enumerate(metrics):
        x = 98 + i * 176
        style = "value streak" if i >= 3 else "value"
        svg.extend([
            f'    <text class="{style}" x="{x}" y="113">{value}</text>',
            f'    <text class="desktop" x="{x}" y="141">{label}</text>',
            f'    <text class="mobile" x="{x}" y="148">{short}</text>',
        ])
    svg.append("  </g>")

    # Keep partial weeks at both ends, including years that span 54 columns.
    step = min(16, 848 / len(weeks))
    for i, week in enumerate(weeks):
        x = round(28 + i * step, 2)
        for day in week["contributionDays"]:
            y = 170 + day["weekday"] * 16
            color = COLORS[day["contributionLevel"]]
            title = escape(f'{day["date"]}: {day["contributionCount"]} contributions')
            svg.append(
                f'  <rect x="{x}" y="{y}" width="12" height="12" fill="{color}">'
                f'<title>{title}</title></rect>'
            )

    svg.extend([
        '  <g class="desktop">',
        f'    <text x="28" y="302">{min(days):%d %b %Y} – {max(days):%d %b %Y}</text>',
        '    <text x="693" y="302">Less</text>',
    ])
    for i, color in enumerate(COLORS.values()):
        svg.append(f'    <rect x="{739 + 17*i}" y="290" width="12" height="12" fill="{color}"/>')
    svg.extend([
        '    <text x="872" y="302" text-anchor="end">More</text>',
        '  </g>',
    ])
    svg.extend(skyline(weeks, step))
    svg.append('</svg>')
    return "\n".join(svg) + "\n"


def main():
    token = os.environ["GH_TOKEN"]
    login = os.environ.get("PROFILE_LOGIN", "Digvijayb07")
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-activity-refresh",
        },
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors") or not (result.get("data") or {}).get("user"):
        raise RuntimeError("GitHub GraphQL returned no usable profile data")

    today = dt.datetime.now(dt.timezone.utc).date()
    output = Path(__file__).resolve().parents[1] / "assets" / "activity.svg"
    output.write_text(render(result["data"]["user"]["contributionsCollection"], today), encoding="utf-8")


if __name__ == "__main__":
    main()
