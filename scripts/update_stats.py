import json
import os
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ImronJazuli")
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def graphql(query: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "ImronJazuli-Profile-Updater",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    longest = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    # Current streak (allowing today to still be 0 if before first commit today)
    current = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            current += 1
        elif current == 0:
            continue
        else:
            break
    return current, longest


def main() -> None:
    if not TOKEN:
        print("No GITHUB_TOKEN provided; keeping existing SVGs.")
        return

    q = f"""
    query {{
      user(login: "{USER}") {{
        repositories(first: 100, privacy: PUBLIC, isFork: false) {{
          totalCount
          nodes {{ stargazerCount }}
        }}
        contributionsCollection {{
          contributionCalendar {{
            totalContributions
            weeks {{
              contributionDays {{
                date
                contributionCount
              }}
            }}
          }}
        }}
      }}
    }}
    """
    res = graphql(q)
    if "errors" in res:
        raise RuntimeError(f"GitHub GraphQL error: {res['errors']}")
    data = res.get("data", {}).get("user")
    if not data:
        raise RuntimeError("Unexpected GitHub GraphQL response")

    repos = data["repositories"]["totalCount"]
    stars = sum(n["stargazerCount"] for n in data["repositories"]["nodes"])
    cal = data["contributionsCollection"]["contributionCalendar"]
    total_contrib = cal["totalContributions"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur_streak, longest_streak = compute_streaks(days)
    now_str = datetime.now(timezone.utc).strftime("%b %Y")

    stats_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 140" width="100%" role="img" aria-label="{USER} GitHub Stats">
  <style>
    :root {{ --bg:#13101E; --border:#3B2854; --title:#C084FC; --label:#A799C4; --value:#E9D5FF; }}
    @media (prefers-color-scheme: light) {{ :root {{ --bg:#FAF5FF; --border:#D8B4FE; --title:#7E22CE; --label:#6B21A8; --value:#3B0764; }} }}
    .card {{ fill:var(--bg); stroke:var(--border); stroke-width:1.2; rx:12px; }}
    .t {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; font-weight:700; font-size:14px; fill:var(--title); }}
    .l {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; font-size:12px; fill:var(--label); }}
    .v {{ font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-weight:700; font-size:12px; fill:var(--value); text-anchor:end; }}
  </style>
  <rect class="card" x="1" y="1" width="378" height="138" rx="12"/>
  <text class="t" x="20" y="30">{USER}'s GitHub Stats</text>
  <text class="l" x="20" y="58">Contributions (Last Year):</text>
  <text class="v" x="360" y="58">{total_contrib}</text>
  <text class="l" x="20" y="84">Public Repositories · Stars:</text>
  <text class="v" x="360" y="84">{repos} repos · {stars} ★</text>
  <text class="l" x="20" y="110">Primary Stack:</text>
  <text class="v" x="360" y="110">Laravel · TS · Python</text>
</svg>
"""

    streak_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 396 140" width="100%" role="img" aria-label="{USER} Contribution Streak">
  <style>
    :root {{ --bg:#13101E; --border:#3B2854; --num:#F5F3FF; --sub:#A799C4; --muted:#7C6D99; --ring-bg:#3B0764; --ring:#A855F7; --accent:#E9D5FF; --tag:#C084FC; }}
    @media (prefers-color-scheme: light) {{ :root {{ --bg:#FAF5FF; --border:#D8B4FE; --num:#3B0764; --sub:#6B21A8; --muted:#7E22CE; --ring-bg:#E9D5FF; --ring:#9333EA; --accent:#581C87; --tag:#7E22CE; }} }}
    .card {{ fill:var(--bg); stroke:var(--border); stroke-width:1.2; rx:12px; }}
    .big {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; font-weight:800; font-size:22px; fill:var(--num); text-anchor:middle; }}
    .sub {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; font-size:11px; fill:var(--sub); text-anchor:middle; }}
    .mut {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; font-size:9.5px; fill:var(--muted); text-anchor:middle; }}
    .ringNum {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; font-weight:800; font-size:21px; fill:var(--accent); text-anchor:middle; }}
    .ringTag {{ font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-weight:700; font-size:9px; fill:var(--tag); text-anchor:middle; }}
  </style>
  <rect class="card" x="1" y="1" width="394" height="138" rx="12"/>
  <line x1="132" y1="26" x2="132" y2="114" stroke="var(--border)" stroke-width="1"/>
  <line x1="264" y1="26" x2="264" y2="114" stroke="var(--border)" stroke-width="1"/>
  <text class="big" x="66" y="62">{total_contrib}</text>
  <text class="sub" x="66" y="84">1Y Contributions</text>
  <text class="mut" x="66" y="101">Updated {now_str}</text>
  <circle cx="198" cy="70" r="37" fill="none" stroke="var(--ring-bg)" stroke-width="5"/>
  <circle cx="198" cy="70" r="37" fill="none" stroke="var(--ring)" stroke-width="4" stroke-dasharray="196 40" stroke-linecap="round"/>
  <text class="ringNum" x="198" y="68">{cur_streak}</text>
  <text class="ringTag" x="198" y="84">STREAK</text>
  <text class="big" x="330" y="62">{longest_streak}</text>
  <text class="sub" x="330" y="84">Longest Streak</text>
  <text class="mut" x="330" y="101">Days Active</text>
</svg>
"""

    os.makedirs("assets", exist_ok=True)
    with open("assets/stats-purple.svg", "w", encoding="utf-8") as f:
        f.write(stats_svg)
    with open("assets/streak-purple.svg", "w", encoding="utf-8") as f:
        f.write(streak_svg)
    print(f"Updated stats SVGs: total={total_contrib}, streak={cur_streak}/{longest_streak}, repos={repos}")


if __name__ == "__main__":
    main()
