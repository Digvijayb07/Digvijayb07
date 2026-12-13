"""Render the profile's GitHub activity card with the Python standard library."""

import datetime as dt
import json
import os
from html import escape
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
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="316" viewBox="0 0 900 316" role="img" aria-labelledby="title summary">
  <title id="title">GitHub contributions over the past year</title>
  <desc id="summary">{summary}. Updated {updated} UTC.</desc>
  <style>
    text {{ fill: #c8d4f4; font: 16px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif }}
    .heading, .value {{ fill: #fff0d5; font: bold 22px Consolas, "Liberation Mono", monospace }}
    .value {{ font-size: 34px }}
    .streak {{ fill: #ffb478 }}
    .desktop {{ display: inline }}
    .mobile {{ display: none }}
    @media (max-width: 600px) {{
      .heading {{ font-size: 30px }}
      .value {{ font-size: 41px }}
      .desktop {{ display: none }}
      .mobile {{ display: inline; font-size: 32px }}
    }}
  </style>
  <path fill="#111936" d="M10 0h880v4h6v6h4v296h-4v6h-6v4H10v-4H4v-6H0V10h4V4h6z"/>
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
        '</svg>',
    ])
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
