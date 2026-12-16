import os
import requests
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

USERNAME = "priyankasaini3927"
TIMEZONE = ZoneInfo("Asia/Kolkata")

TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($username: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $username) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

today = datetime.now(TIMEZONE).date()
start_date = today - timedelta(days=365)

response = requests.post(
    "https://api.github.com/graphql",
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    },
    json={
        "query": QUERY,
        "variables": {
            "username": USERNAME,
            "from": f"{start_date}T00:00:00Z",
            "to": f"{today}T23:59:59Z"
        }
    },
    timeout=30
)

response.raise_for_status()
result = response.json()

if "errors" in result:
    raise RuntimeError(result["errors"])

calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]

days = {}

for week in calendar["weeks"]:
    for item in week["contributionDays"]:
        day = date.fromisoformat(item["date"])
        days[day] = item["contributionCount"]

active_days = sorted(days)

# Calculate current streak
current_streak = 0
check_date = today

if days.get(today, 0) == 0:
    check_date = today - timedelta(days=1)

while days.get(check_date, 0) > 0:
    current_streak += 1
    check_date -= timedelta(days=1)

# Calculate longest streak
longest_streak = 0
streak = 0
previous_day = None

for day in active_days:
    if days[day] > 0:
        if previous_day == day - timedelta(days=1):
            streak += 1
        else:
            streak = 1

        longest_streak = max(longest_streak, streak)
        previous_day = day
    else:
        streak = 0
        previous_day = None

total_contributions = calendar["totalContributions"]

# Generate SVG
svg = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="900" height="230" viewBox="0 0 900 230">

  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#111827"/>
      <stop offset="100%" stop-color="#1e1b4b"/>
    </linearGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
  </defs>

  <rect width="900" height="230" rx="18" fill="url(#bg)"/>

  <text x="40" y="48" fill="#ffffff"
        font-size="23" font-weight="bold">
    GitHub Contribution Streak
  </text>

  <text x="40" y="78" fill="#94a3b8" font-size="13">
    Live contribution data · Asia/Kolkata
  </text>

  <rect x="40" y="100" width="820" height="2"
        fill="#334155"/>

  <text x="65" y="145" fill="#a78bfa"
        font-size="38" font-weight="bold">
    {current_streak}
  </text>
  <text x="65" y="175" fill="#cbd5e1" font-size="14">
    Current Streak
  </text>

  <text x="350" y="145" fill="#38bdf8"
        font-size="38" font-weight="bold">
    {longest_streak}
  </text>
  <text x="350" y="175" fill="#cbd5e1" font-size="14">
    Longest Streak
  </text>

  <text x="650" y="145" fill="#a78bfa"
        font-size="38" font-weight="bold">
    {total_contributions}
  </text>
  <text x="650" y="175" fill="#cbd5e1" font-size="14">
    Contributions
  </text>

  <rect x="40" y="205" width="820" height="4"
        rx="2" fill="url(#accent)"/>
</svg>
"""

Path("assets").mkdir(exist_ok=True)
Path("assets/contribution-streak.svg").write_text(svg, encoding="utf-8")

print(f"Current streak: {current_streak}")
print(f"Longest streak: {longest_streak}")
print(f"Total contributions: {total_contributions}")
print(f"Today's date (IST): {today}")
print(f"API contribution on Dec 8: {days.get(date(today.year, 12, 8), 'not in range')}")
