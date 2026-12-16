import os
import requests

from datetime import date, datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from pathlib import Path


USERNAME = "priyankasaini3927"
TIMEZONE = ZoneInfo("Asia/Kolkata")

TOKEN = os.environ.get("ANALYTICS_TOKEN") or os.environ.get("GITHUB_TOKEN")

if not TOKEN:
    raise RuntimeError("Missing ANALYTICS_TOKEN or GITHUB_TOKEN environment variable.")

today = datetime.now(TIMEZONE).date()
start_date = today - timedelta(days=364)

from_datetime = datetime.combine(
    start_date, time.min, tzinfo=TIMEZONE
).astimezone(timezone.utc)

to_datetime = (
    datetime.combine(today + timedelta(days=1), time.min, tzinfo=TIMEZONE)
    - timedelta(seconds=1)
).astimezone(timezone.utc)


QUERY = """
query($username: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $username) {
    contributionsCollection(
      from: $from,
      to: $to
    ) {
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


def fetch_contributions():

    response = requests.post(
        "https://api.github.com/graphql",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
        },
        json={
            "query": QUERY,
            "variables": {
                "username": USERNAME,
                "from": from_datetime.isoformat(),
                "to": to_datetime.isoformat(),
            },
        },
        timeout=30,
    )

    response.raise_for_status()

    result = response.json()

    if result.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {result['errors']}")

    user = result.get("data", {}).get("user")

    if not user:
        raise RuntimeError("GitHub user was not found or is inaccessible.")

    return user["contributionsCollection"]["contributionCalendar"]


def calculate_streaks(calendar):

    days = {
        start_date + timedelta(days=i): 0
        for i in range((today - start_date).days + 1)
    }

    for week in calendar["weeks"]:
        for item in week["contributionDays"]:

            day = date.fromisoformat(item["date"])

            if start_date <= day <= today:
                days[day] = item["contributionCount"]

    # Current streak
    check_date = today

    if days.get(today, 0) == 0:
        check_date = today - timedelta(days=1)

    current_streak = 0

    while check_date >= start_date and days.get(check_date, 0) > 0:
        current_streak += 1
        check_date -= timedelta(days=1)

    # Longest streak
    longest_streak = 0
    running_streak = 0

    for day in sorted(days):

        if days[day] > 0:
            running_streak += 1
            longest_streak = max(longest_streak, running_streak)
        else:
            running_streak = 0

    return current_streak, longest_streak, days


def generate_svg(current_streak, longest_streak, total_contributions, days):

    updated_at = datetime.now(TIMEZONE).strftime(
        "%d %b %Y, %I:%M %p IST"
    )

    # Last 30 days
    last_30_days = [
        today - timedelta(days=i)
        for i in reversed(range(30))
    ]

    values = [days.get(day, 0) for day in last_30_days]
    max_value = max(values) if max(values) > 0 else 1

    # Contribution heatmap
    heatmap = []

    start_x = 490
    start_y = 275
    cell_size = 17
    gap = 7

    for index, day in enumerate(last_30_days):

        value = days.get(day, 0)

        if value == 0:
            fill = "#1e293b"
        elif value <= max_value * 0.25:
            fill = "#312e81"
        elif value <= max_value * 0.50:
            fill = "#6d28d9"
        elif value <= max_value * 0.75:
            fill = "#8b5cf6"
        else:
            fill = "#38bdf8"

        col = index % 10
        row = index // 10

        x = start_x + col * (cell_size + gap)
        y = start_y + row * (cell_size + gap)

        heatmap.append(
            f"""
            <rect x="{x}" y="{y}"
                  width="{cell_size}" height="{cell_size}"
                  rx="4" fill="{fill}">
                <title>{day.strftime("%d %b %Y")}: {value} contributions</title>
            </rect>
            """
        )

    heatmap_svg = "\n".join(heatmap)

    svg = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="900" height="390" viewBox="0 0 900 390">

    <title>GitHub Contribution Streak Dashboard</title>

    <defs>

        <!-- Background -->
        <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#0b1020"/>
            <stop offset="55%" stop-color="#171638"/>
            <stop offset="100%" stop-color="#101d36"/>
        </linearGradient>

        <!-- Flame -->
        <linearGradient id="flameGradient" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#ffb347"/>
            <stop offset="50%" stop-color="#ff6b35"/>
            <stop offset="100%" stop-color="#ef4444"/>
        </linearGradient>

        <linearGradient id="innerFlame" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#fff176"/>
            <stop offset="100%" stop-color="#ff9800"/>
        </linearGradient>

        <!-- Streak Number -->
        <linearGradient id="numberGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#ffffff"/>
            <stop offset="100%" stop-color="#c4b5fd"/>
        </linearGradient>

        <!-- Purple -->
        <linearGradient id="purple" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#c084fc"/>
            <stop offset="100%" stop-color="#7c3aed"/>
        </linearGradient>

        <!-- Cyan -->
        <linearGradient id="blue" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#67e8f9"/>
            <stop offset="100%" stop-color="#3b82f6"/>
        </linearGradient>

        <!-- Accent -->
        <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#8b5cf6"/>
            <stop offset="100%" stop-color="#38bdf8"/>
        </linearGradient>

        <filter id="shadow" x="-30%" y="-30%"
                width="160%" height="160%">
            <feGaussianBlur stdDeviation="9"/>
        </filter>

    </defs>

    <!-- Background -->
    <rect width="900" height="390" rx="22"
          fill="url(#background)"/>

    <circle cx="820" cy="30" r="130"
            fill="#7c3aed" opacity="0.08"/>

    <circle cx="60" cy="340" r="130"
            fill="#2563eb" opacity="0.07"/>

    <rect x="1" y="1" width="898" height="388"
          rx="21" fill="none"
          stroke="#334155" stroke-opacity="0.8"/>

    <!-- Header -->
    <text x="38" y="43"
          fill="#f8fafc"
          font-size="22"
          font-weight="bold"
          font-family="Arial, sans-serif">
        GitHub Contribution Streak
    </text>

    <text x="38" y="66"
          fill="#94a3b8"
          font-size="12"
          font-family="Arial, sans-serif">
        Consistency is the key to progress.
    </text>

    <circle cx="817" cy="39" r="5" fill="#4ade80"/>

    <text x="830" y="43"
          fill="#86efac"
          font-size="11"
          font-family="Arial, sans-serif">
        LIVE
    </text>

    <!-- Flame Shadow -->
    <ellipse cx="208" cy="267" rx="83" ry="13"
             fill="#f97316" opacity="0.12"
             filter="url(#shadow)"/>

    <!-- Main Flame -->
    <path d="
        M 205 79
        C 188 111, 174 132, 158 151
        C 143 169, 126 192, 130 222
        C 133 258, 164 277, 205 277
        C 247 277, 280 252, 282 216
        C 284 188, 267 165, 252 145
        C 248 173, 234 186, 222 194
        C 226 160, 218 119, 205 79
        Z"
        fill="url(#flameGradient)"/>

    <!-- Inner Flame -->
    <path d="
        M 205 176
        C 194 193, 178 208, 178 228
        C 178 247, 190 259, 207 259
        C 226 259, 239 244, 237 226
        C 236 214, 228 205, 221 196
        C 218 211, 211 218, 205 221
        C 211 203, 209 190, 205 176
        Z"
        fill="url(#innerFlame)"/>

    <!-- Streak Number -->
    <text x="207" y="246"
          text-anchor="middle"
          font-size="91"
          font-weight="bold"
          font-family="Arial, sans-serif"
          fill="url(#numberGradient)"
          stroke="#ed5a32"
          stroke-width="3"
          paint-order="stroke">
        {current_streak}
    </text>

    <!-- Streak Label -->
    <text x="207" y="316"
          text-anchor="middle"
          fill="#fb923c"
          font-size="21"
          font-weight="bold"
          letter-spacing="2"
          font-family="Arial, sans-serif">
        DAY STREAK
    </text>

    <text x="207" y="337"
          text-anchor="middle"
          fill="#94a3b8"
          font-size="11"
          font-family="Arial, sans-serif">
        Keep the momentum going!
    </text>

    <!-- Divider -->
    <line x1="365" y1="95" x2="365" y2="345"
          stroke="#334155" stroke-width="1"/>

    <!-- Longest Streak Card -->
    <rect x="405" y="91" width="205" height="108"
          rx="15"
          fill="#ffffff" fill-opacity="0.055"
          stroke="#38bdf8" stroke-opacity="0.30"/>

    <text x="426" y="120"
          fill="#67e8f9"
          font-size="12"
          font-weight="bold"
          font-family="Arial, sans-serif">
        TROPHY / LONGEST STREAK
    </text>

    <text x="426" y="169"
          fill="url(#blue)"
          font-size="39"
          font-weight="bold"
          font-family="Arial, sans-serif">
        {longest_streak}
    </text>

    <text x="485" y="168"
          fill="#94a3b8"
          font-size="13"
          font-family="Arial, sans-serif">
        days
    </text>

    <!-- Total Contributions Card -->
    <rect x="630" y="91" width="230" height="108"
          rx="15"
          fill="#ffffff" fill-opacity="0.055"
          stroke="#a78bfa" stroke-opacity="0.35"/>

    <text x="652" y="120"
          fill="#c4b5fd"
          font-size="12"
          font-weight="bold"
          font-family="Arial, sans-serif">
        TOTAL CONTRIBUTIONS
    </text>

    <text x="652" y="169"
          fill="url(#purple)"
          font-size="39"
          font-weight="bold"
          font-family="Arial, sans-serif">
        {total_contributions}
    </text>

    <text x="652" y="188"
          fill="#94a3b8"
          font-size="11"
          font-family="Arial, sans-serif">
        In the last 365 days
    </text>

    <!-- Heatmap Heading -->
    <text x="405" y="235"
          fill="#f8fafc"
          font-size="15"
          font-weight="bold"
          font-family="Arial, sans-serif">
        CONTRIBUTION ACTIVITY
    </text>

    <text x="405" y="253"
          fill="#94a3b8"
          font-size="11"
          font-family="Arial, sans-serif">
        Last 30 days
    </text>

    <!-- Heatmap -->
    {heatmap_svg}

    <!-- Footer -->
    <line x1="38" y1="358" x2="862" y2="358"
          stroke="#334155"/>

    <text x="38" y="377"
          fill="#64748b"
          font-size="10"
          font-family="Arial, sans-serif">
        Updated: {updated_at}
    </text>

    <text x="862" y="377"
          text-anchor="end"
          fill="#64748b"
          font-size="10"
          font-family="Arial, sans-serif">
        @priyankasaini3927
    </text>

</svg>
"""

    output = Path("assets/contribution-streak.svg")
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(svg, encoding="utf-8")

    return output

def main():

    print("Fetching GitHub contribution data...")

    calendar = fetch_contributions()

    current_streak, longest_streak, days = calculate_streaks(calendar)

    total_contributions = calendar["totalContributions"]

    output = generate_svg(
        current_streak,
        longest_streak,
        total_contributions,
        days,
    )

    print("\n========== CONTRIBUTION REPORT ==========")
    print(f"GitHub username: {USERNAME}")
    print(f"Today's date (IST): {today}")
    print(f"Current streak: {current_streak}")
    print(f"Longest streak (365 days): {longest_streak}")
    print(f"Contributions (365 days): {total_contributions}")
    print(f"Generated file: {output}")
    print("=========================================")


if __name__ == "__main__":
    main()