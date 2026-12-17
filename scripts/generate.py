import html
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import requests
from PIL import Image, ImageFilter

# --- تنظیمات اصلی پروفایل ---
USERNAME = "Atrasoufi"
DISPLAY_NAME = "Atra"
TAGLINE = "Python & Django Backend Developer  •  Building • Debugging • Learning • Repeating"
LINKEDIN_URL = "https://www.linkedin.com/in/zeinab-soufi-neyestani-8a1842299/"
TELEGRAM_URL = "https://t.me/BugCoffeeWithAtra"
EMAIL = "z.soofi.n@gmail.com"
ASSETS_DIR = Path("assets")
ASSETS_DIR.mkdir(exist_ok=True)

# پالت رنگی تیره + بنفش و صورتی نئونی (شبیه Contribution Graph)
BG = "#0d1117"
CARD_BORDER = "#30363d"
TEXT_MAIN = "#e6edf3"
TEXT_MUTED = "#8b949e"
GRID_EMPTY = "#161b22"
PALETTE = ["#3b1d5e", "#6e40c9", "#a371f7", "#d2a8ff", "#f778ba"]

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": f"{USERNAME}-readme-generator",
}
TOKEN = os.getenv("GITHUB_TOKEN")
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def esc(text: str) -> str:
    """Escape special XML characters for safe use inside SVG text nodes."""
    return html.escape(str(text), quote=True)


# --- دریافت داده‌های واقعی از GitHub API ---
def fetch_github_stats():
    try:
        user_resp = requests.get(f"https://api.github.com/users/{USERNAME}", headers=HEADERS, timeout=15)
        user_resp.raise_for_status()
        user = user_resp.json()

        repos_resp = requests.get(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=updated",
            headers=HEADERS,
            timeout=15,
        )
        repos_resp.raise_for_status()
        repos = [r for r in repos_resp.json() if not r.get("fork")]

        total_stars = sum(r.get("stargazers_count", 0) for r in repos)
        total_forks = sum(r.get("forks_count", 0) for r in repos)
        lang_counts = {}
        for r in repos:
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1

        total_lang_repos = sum(lang_counts.values()) or 1
        lang_percents = sorted(
            [(k, round((v / total_lang_repos) * 100)) for k, v in lang_counts.items()],
            key=lambda x: x[1],
            reverse=True,
        )[:5]

        # نرمال‌سازی مجموع درصدها به ۱۰۰ مربع دقیق
        diff = 100 - sum(p for _, p in lang_percents)
        if lang_percents and diff != 0:
            name, val = lang_percents[0]
            lang_percents[0] = (name, max(1, val + diff))

        return {
            "public_repos": user.get("public_repos", len(repos)),
            "followers": user.get("followers", 0),
            "stars": total_stars,
            "forks": total_forks,
            "languages": lang_percents or [("Python", 55), ("JavaScript", 20), ("HTML", 15), ("CSS", 10)],
        }
    except Exception as exc:
        print(f"[WARN] GitHub API fallback triggered: {exc}")
        return {
            "public_repos": 18,
            "followers": 25,
            "stars": 14,
            "forks": 3,
            "languages": [("Python", 55), ("JavaScript", 20), ("TypeScript", 10), ("HTML", 10), ("CSS", 5)],
        }


CALENDAR_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


def fetch_contributions():
    if not TOKEN:
        print("[WARN] GITHUB_TOKEN not set, keeping previous streak SVG")
        return None
    try:
        resp = requests.post(
            "https://api.github.com/graphql",
            json={"query": CALENDAR_QUERY, "variables": {"login": USERNAME}},
            headers=HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        body = resp.json()
        if body.get("errors"):
            raise RuntimeError(body["errors"])
        return body["data"]["user"]["contributionsCollection"]
    except Exception as exc:
        print(f"[WARN] GraphQL request failed, keeping previous streak SVG: {exc}")
        return None


def compute_streaks(days):
    """محاسبه (current, longest) از روی لیست روزها به ترتیب زمانی."""
    longest = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        longest = max(longest, run)
    if days and not days[-1]["contributionCount"]:
        days = days[:-1]
    current = 0
    for day in reversed(days):
        if not day["contributionCount"]:
            break
        current += 1
    return current, longest


def save_svg(filename: str, content: str):
    path = ASSETS_DIR / filename
    cleaned = content.strip()
    ET.fromstring(cleaned)
    path.write_text(cleaned + "\n", encoding="utf-8")
    print(f"[OK] Generated {path}")


# --- ۱. Header: آواتار ۴۲×۴۲ Duotone + Scanline نئونی + اکلیل‌های پرنور ---
def fetch_avatar_grid(size: int = 42):
    try:
        resp = requests.get(f"https://github.com/{USERNAME}.png?size=400", timeout=15)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("L")
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=3))
        img = img.resize((size, size), Image.Resampling.LANCZOS)

        ramp = [
            (15, 11, 24),
            (38, 19, 64),
            (78, 38, 138),
            (132, 62, 168),
            (192, 86, 152),
            (235, 148, 192),
        ]

        grid = []
        for r in range(size):
            row = []
            for c in range(size):
                raw = img.getpixel((c, r)) / 255.0
                lum = raw ** 1.45
                pos = lum * (len(ramp) - 1)
                idx = min(int(pos), len(ramp) - 2)
                frac = pos - idx
                r1, g1, b1 = ramp[idx]
                r2, g2, b2 = ramp[idx + 1]
                rgb = (
                    int(r1 + (r2 - r1) * frac),
                    int(g1 + (g2 - g1) * frac),
                    int(b1 + (b2 - b1) * frac),
                )
                row.append(rgb)
            grid.append(row)
        return grid
    except Exception as exc:
        print(f"[WARN] Avatar fetch failed, using fallback pattern: {exc}")
        return None


def gen_header():
    cells = []
    size = 42
    cell_step = 4.0
    cell_size = 3.5
    start_x, start_y = 23, 21

    grid = fetch_avatar_grid(size)
    if grid:
        for r in range(size):
            for c in range(size):
                red, green, blue = grid[r][c]
                x = start_x + c * cell_step
                y = start_y + r * cell_step
                color = f"rgb({red},{green},{blue})"
                delay = round(((r + c) % 18) * 0.08, 2)
                cells.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size}" height="{cell_size}" rx="0.8" '
                    f'fill="{color}" class="pulse" style="animation-delay:{delay}s"/>'
                )
    else:
        pattern = [
            [0, 1, 2, 3, 2, 1, 0],
            [1, 3, 4, 4, 4, 3, 1],
            [2, 4, 1, 4, 1, 4, 2],
            [2, 4, 4, 3, 4, 4, 2],
            [1, 3, 2, 4, 2, 3, 1],
            [0, 2, 3, 3, 3, 2, 0],
            [0, 1, 2, 1, 2, 1, 0],
        ]
        for r, row in enumerate(pattern):
            for c, val in enumerate(row):
                x = 34 + c * 21
                y = 32 + r * 21
                color = GRID_EMPTY if val == 0 else PALETTE[val]
                delay = round((r + c) * 0.1, 2)
                cells.append(
                    f'<rect x="{x}" y="{y}" width="17" height="17" rx="4" fill="{color}" '
                    f'class="pulse" style="animation-delay:{delay}s"/>'
                )

    # اکلیل‌های پرنور و بیشتر (با هاله نور + هسته سفید درخشان)
    sparkles_data = [
        # (x, y, size, color, delay)
        (762, 38, 12, "#ffffff", 0.0),
        (790, 68, 8,  "#f778ba", 0.4),
        (742, 108, 10, "#d2a8ff", 0.9),
        (700, 42, 7,  "#ffd6eb", 1.3),
        (652, 148, 9, "#f778ba", 0.6),
        (595, 36, 8,  "#a371f7", 1.7),
        (542, 158, 11, "#ffffff", 0.2),
        (485, 42, 6,  "#f778ba", 1.1),
        (430, 168, 8, "#d2a8ff", 1.5),
        (360, 38, 7,  "#ffd6eb", 0.8),
        (295, 174, 6, "#a371f7", 1.9),
        (218, 34, 9,  "#f778ba", 0.3),
        (206, 176, 8, "#ffffff", 1.2),
        (42, 28, 7,   "#ffd6eb", 0.5),
        (178, 46, 9,  "#f778ba", 1.4),
        (174, 168, 7, "#d2a8ff", 0.7),
        (778, 152, 9, "#ffd6eb", 1.6),
        (625, 92, 6,  "#ffffff", 2.0),
    ]
    sparkles = []
    for sx, sy, s, color, delay in sparkles_data:
        path = (
            f"M {sx},{sy - s} Q {sx},{sy} {sx + s},{sy} "
            f"Q {sx},{sy} {sx},{sy + s} Q {sx},{sy} {sx - s},{sy} "
            f"Q {sx},{sy} {sx},{sy - s} Z"
        )
        sparkles.append(
            f'<g class="sparkle" style="animation-delay:{delay}s">'
            f'<circle cx="{sx}" cy="{sy}" r="{s * 0.85:.1f}" fill="{color}" opacity="0.28"/>'
            f'<path d="{path}" fill="{color}"/>'
            f'<circle cx="{sx}" cy="{sy}" r="{max(1.5, s * 0.22):.1f}" fill="#ffffff"/>'
            f'</g>'
        )

    title = f"{DISPLAY_NAME} @{USERNAME}"
    typed = "".join(
        f'<tspan class="ch{" accent" if i > len(DISPLAY_NAME) else ""}" '
        f'style="animation-delay:{i * 0.09:.2f}s">{esc(ch)}</tspan>'
        for i, ch in enumerate(title)
    )

    svg = f"""
    <svg width="820" height="210" viewBox="0 0 820 210" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <clipPath id="avatarClip">
          <rect x="20" y="18" width="174" height="174" rx="10"/>
        </clipPath>
        <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#f778ba" stop-opacity="0"/>
          <stop offset="50%" stop-color="#f778ba" stop-opacity="0.45"/>
          <stop offset="100%" stop-color="#a371f7" stop-opacity="0"/>
        </linearGradient>
      </defs>
      <style>
        .title {{ fill: {TEXT_MAIN}; font-family: 'Segoe UI', monospace, sans-serif; font-size: 38px; font-weight: 800; }}
        .accent {{ fill: #f778ba; }}
        .sub {{ fill: {TEXT_MUTED}; font-family: monospace; font-size: 11.5px; }}
        .badge {{ fill: #d2a8ff; font-family: monospace; font-size: 11.5px; }}
        .pulse {{ animation: glow 2.8s ease-in-out infinite alternate; }}
        .ch {{ opacity: 0; animation: typeLoop 8s infinite; }}
        .scan {{ animation: scanMove 4.2s linear infinite; }}
        .sparkle {{ animation: twinkleStar 2.4s ease-in-out infinite; }}
        @keyframes typeLoop {{
          0%, 5% {{ opacity: 0; }}
          10%, 78% {{ opacity: 1; }}
          90%, 100% {{ opacity: 0; }}
        }}
        @keyframes glow {{
          0% {{ opacity: 0.72; }}
          100% {{ opacity: 1; }}
        }}
        @keyframes scanMove {{
          0% {{ transform: translateY(-20px); }}
          100% {{ transform: translateY(190px); }}
        }}
        @keyframes twinkleStar {{
          0%, 100% {{ opacity: 0.25; }}
          50% {{ opacity: 1; }}
        }}
      </style>
      <rect width="820" height="210" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <rect x="20" y="18" width="174" height="174" rx="10" fill="#130e1e" stroke="#3b1d5e"/>
      <g clip-path="url(#avatarClip)">
        {''.join(cells)}
        <rect x="20" y="18" width="174" height="22" fill="url(#scanGrad)" class="scan"/>
      </g>
      {''.join(sparkles)}
      <text x="220" y="88" class="title" xml:space="preserve">{typed}</text>
      <text x="220" y="122" class="sub">{esc(TAGLINE)}</text>
      <rect x="220" y="142" width="290" height="26" rx="6" fill="#1f1630" stroke="#6e40c9"/>
      <text x="234" y="159" class="badge">● Open to Backend Roles &amp; Internships</text>
    </svg>
    """
    save_svg("01-header.svg", svg)


# --- ۲. About: خط گراف عمودی متحرک (git log --graph) ---
def gen_about():
    commits = [
        ("a7c91f2", "HEAD -> main", "Focused on Python, Django, DRF, PostgreSQL & Docker"),
        ("4e2b8d0", "origin/main", "Project Lead on Atrasoufi/ecommerce-drf-api"),
        ("91f0c3a", "feature/sql", "Optimizing queries with EXPLAIN & Django Debug Toolbar"),
        ("2d5e1b8", "brand/atra", "Sharing dev notes on @BugCoffeeWithAtra"),
    ]
    rows = []
    for i, (sha, ref, msg) in enumerate(commits):
        y = 58 + i * 28
        delay = round(i * 0.35, 2)
        rows.append(f"""
        <g class="fade" style="animation-delay:{delay}s">
          <rect x="26" y="{y-11}" width="10" height="10" rx="2" fill="{PALETTE[min(i+1, 4)]}"/>
          <text x="46" y="{y}" class="sha">{esc(sha)}</text>
          <text x="112" y="{y}" class="ref">({esc(ref)})</text>
          <text x="235" y="{y}" class="msg">{esc(msg)}</text>
        </g>
        """)

    svg = f"""
    <svg width="820" height="175" viewBox="0 0 820 175" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: #f778ba; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .sha {{ fill: #d2a8ff; font-family: monospace; font-size: 12.5px; }}
        .ref {{ fill: #a371f7; font-family: monospace; font-size: 11.5px; }}
        .msg {{ fill: {TEXT_MAIN}; font-family: monospace; font-size: 12.5px; }}
        .branch {{
          stroke: #6e40c9;
          stroke-width: 2;
          stroke-dasharray: 100;
          stroke-dashoffset: 100;
          animation: drawLine 9s ease-in-out infinite;
        }}
        .fade {{ opacity: 0; animation: logLoop 9s ease-in-out infinite; }}
        @keyframes drawLine {{
          0%, 4% {{ stroke-dashoffset: 100; opacity: 0.3; }}
          28%, 78% {{ stroke-dashoffset: 0; opacity: 1; }}
          92%, 100% {{ stroke-dashoffset: 100; opacity: 0.3; }}
        }}
        @keyframes logLoop {{
          0%, 6% {{ opacity: 0; transform: translateX(-10px); }}
          16%, 78% {{ opacity: 1; transform: translateX(0); }}
          92%, 100% {{ opacity: 0; transform: translateX(0); }}
        }}
      </style>
      <rect width="820" height="175" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="30" class="hdr">$ git log --graph --oneline --decorate -n 4</text>
      <line x1="31" y1="52" x2="31" y2="140" class="branch"/>
      {''.join(rows)}
    </svg>
    """
    save_svg("02-about.svg", svg)


# --- ۳. Stack: کارت‌های موجی چرخه‌ای ---
def gen_stack():
    tools = [
        "Python", "Django", "DRF", "PostgreSQL", "MySQL",
        "Docker", "Git", "GitHub Actions", "Linux", "SQL",
        "React", "TypeScript", "Ruff", "Postman", "macOS / zsh",
    ]
    boxes = []
    cols = 5
    for idx, tool in enumerate(tools):
        r, c = divmod(idx, cols)
        x = 26 + c * 155
        y = 48 + r * 36
        border = PALETTE[(idx % 4) + 1]
        delay = round(idx * 0.12, 2)
        boxes.append(f"""
        <g class="pop" style="animation-delay:{delay}s; transform-box: fill-box; transform-origin: center;">
          <rect x="{x}" y="{y}" width="142" height="26" rx="6" fill="#161b22" stroke="{border}" stroke-width="1.2"/>
          <rect x="{x+7}" y="{y+8}" width="10" height="10" rx="2" fill="{border}"/>
          <text x="{x+24}" y="{y+17}" class="lbl">{esc(tool)}</text>
        </g>
        """)

    svg = f"""
    <svg width="820" height="168" viewBox="0 0 820 168" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: #d2a8ff; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .lbl {{ fill: {TEXT_MAIN}; font-family: monospace; font-size: 12px; }}
        .pop {{ opacity: 0; animation: stackLoop 10s ease-in-out infinite; }}
        @keyframes stackLoop {{
          0%, 4% {{ opacity: 0; transform: scale(0.84); }}
          12%, 78% {{ opacity: 1; transform: scale(1); }}
          92%, 100% {{ opacity: 0; transform: scale(0.88); }}
        }}
      </style>
      <rect width="820" height="168" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="29" class="hdr">// TECH STACK</text>
      {''.join(boxes)}
    </svg>
    """
    save_svg("03-stack.svg", svg)


# --- ۴. Stats: برج‌های آماری ۶ ستونی زنده (شامل PRها و Issueها) ---
def gen_stats(stats, contributions=None):
    commits = contributions["totalCommitContributions"] if contributions else 0
    prs = contributions.get("totalPullRequestContributions", 0) if contributions else 0
    issues = contributions.get("totalIssueContributions", 0) if contributions else 0

    metrics = [
        ("Commits", commits, 4),
        ("PRs", prs, 3),
        ("Issues", issues, 2),
        ("Repos", stats["public_repos"], 4),
        ("Stars", stats["stars"], 3),
        ("Followers", stats["followers"], 2),
    ]
    max_val = max([m[1] for m in metrics] + [1])
    items = []
    for idx, (label, val, color_idx) in enumerate(metrics):
        base_x = 46 + idx * 124
        blocks = max(1, min(8, round((val / max_val) * 8)))
        tower = []
        for b in range(blocks):
            by = 128 - b * 12
            delay = round(b * 0.14 + idx * 0.15, 2)
            tower.append(
                f'<rect x="{base_x}" y="{by}" width="64" height="9" rx="2" '
                f'fill="{PALETTE[min(color_idx, 4)]}" class="rise" style="animation-delay:{delay}s"/>'
            )
        items.append(f"""
        {''.join(tower)}
        <text x="{base_x+32}" y="156" text-anchor="middle" class="val">{esc(val)}</text>
        <text x="{base_x+32}" y="172" text-anchor="middle" class="lbl">{esc(label)}</text>
        """)

    svg = f"""
    <svg width="820" height="190" viewBox="0 0 820 190" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: #f778ba; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .val {{ fill: {TEXT_MAIN}; font-family: monospace; font-size: 16px; font-weight: bold; }}
        .lbl {{ fill: {TEXT_MUTED}; font-family: monospace; font-size: 11.5px; }}
        .rise {{ opacity: 0; animation: towerLoop 7.5s ease-in-out infinite; }}
        @keyframes towerLoop {{
          0%, 8% {{ opacity: 0; transform: translateY(10px); }}
          20%, 76% {{ opacity: 1; transform: translateY(0); }}
          90%, 100% {{ opacity: 0; transform: translateY(6px); }}
        }}
      </style>
      <rect width="820" height="190" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="29" class="hdr">// GITHUB STATS (LIVE API)</text>
      {''.join(items)}
    </svg>
    """
    save_svg("04-stats.svg", svg)


# --- ۵. Languages: ۱۰۰ مربع موجی (بر اساس تعداد ریپازیتوری‌ها) ---
def gen_languages(stats):
    langs = stats["languages"]
    grid_colors = []
    legend = []
    for idx, (name, pct) in enumerate(langs):
        if idx == 0:
            color = "#a371f7"
        elif idx == 1:
            color = "#f778ba"
        elif idx == 2:
            color = "#d2a8ff"
        elif idx == 3:
            color = "#6e40c9"
        else:
            color = "#3b1d5e"
        grid_colors.extend([color] * pct)
        lx = 340 + (idx % 2) * 220
        ly = 62 + (idx // 2) * 32
        legend.append(f"""
        <rect x="{lx}" y="{ly-10}" width="12" height="12" rx="3" fill="{color}"/>
        <text x="{lx+20}" y="{ly}" class="lbl">{esc(name)} — <tspan class="pct">{esc(pct)}%</tspan></text>
        """)

    grid_colors = (grid_colors + [GRID_EMPTY] * 100)[:100]
    squares = []
    for i, color in enumerate(grid_colors):
        r, c = divmod(i, 20)
        x = 26 + c * 14
        y = 52 + r * 14
        delay = round(i * 0.03, 2)
        squares.append(
            f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{color}" '
            f'class="sq" style="animation-delay:{delay}s"/>'
        )

    svg = f"""
    <svg width="820" height="145" viewBox="0 0 820 145" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: #d2a8ff; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .lbl {{ fill: {TEXT_MAIN}; font-family: monospace; font-size: 12.5px; }}
        .pct {{ fill: #f778ba; font-weight: bold; }}
        .sq {{ opacity: 0.15; animation: langLoop 8s ease-in-out infinite; }}
        @keyframes langLoop {{
          0%, 6% {{ opacity: 0.12; }}
          18%, 76% {{ opacity: 1; }}
          92%, 100% {{ opacity: 0.12; }}
        }}
      </style>
      <rect width="820" height="145" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="29" class="hdr">// LANGUAGES (BY REPO COUNT)</text>
      {''.join(squares)}
      {''.join(legend)}
    </svg>
    """
    save_svg("05-languages.svg", svg)


# --- ۶. Streak: تقویم واقعی یک سال اخیر (GraphQL) ---
def gen_streak(data):
    calendar = data["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    current, longest = compute_streaks(days)
    colors = {
        "NONE": GRID_EMPTY,
        "FIRST_QUARTILE": PALETTE[0],
        "SECOND_QUARTILE": PALETTE[1],
        "THIRD_QUARTILE": PALETTE[2],
        "FOURTH_QUARTILE": PALETTE[4],
    }
    cells = []
    for week_no, week in enumerate(weeks):
        for day in week["contributionDays"]:
            weekday = datetime.fromisoformat(day["date"]).isoweekday() % 7
            cells.append(
                f'<rect x="{26 + week_no * 14.5:.1f}" y="{48 + weekday * 14}" width="11" height="11" rx="2" '
                f'fill="{colors[day["contributionLevel"]]}" class="twinkle" '
                f'style="animation-delay:{(week_no % 16) * 0.08:.2f}s"/>'
            )
    summary = (
        f'{calendar["totalContributions"]} contributions  •  {data["totalCommitContributions"]} commits  •  '
        f'current streak: {current}d  •  longest: {longest}d'
    )

    svg = f"""
    <svg width="820" height="176" viewBox="0 0 820 176" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: #f778ba; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .sub {{ fill: {TEXT_MUTED}; font-family: monospace; font-size: 11px; }}
        .twinkle {{ animation: beat 3.2s ease-in-out infinite alternate; }}
        @keyframes beat {{ 0% {{ opacity: 0.45; }} 100% {{ opacity: 1; }} }}
      </style>
      <rect width="820" height="176" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="29" class="hdr">// CONSISTENCY &amp; STREAK</text>
      <text x="794" y="29" text-anchor="end" class="sub">last 12 months</text>
      {''.join(cells)}
      <text x="26" y="163" class="sub">{esc(summary)}</text>
    </svg>
    """
    save_svg("06-streak.svg", svg)


# --- ۷. Projects: عنوان + ۴ کارت جدا (قابل کلیک در README) ---
PROJECTS = [
    ("ecommerce-drf-api", "Django • DRF • SimpleJWT • PostgreSQL", "Project Lead & Backend Architecture"),
    ("github-activity-visualizer", "Django • DRF • Docker • Ruff", "Fresh/Stale Caching & 31 Passing Tests"),
    ("hangman-python", "Python CLI", "Modular Game with ASCII Stages"),
    ("zeinab-portfolio", "Web Portfolio", "Personal Developer Showcase"),
]


def gen_projects():
    save_svg("07-projects.svg", f"""
    <svg width="820" height="44" viewBox="0 0 820 44" xmlns="http://www.w3.org/2000/svg">
      <rect width="820" height="44" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="27" fill="#d2a8ff" font-family="monospace" font-size="13" font-weight="bold">// FEATURED REPOSITORIES</text>
    </svg>
    """)
    for i, (name, stack, desc) in enumerate(PROJECTS):
        accent = PALETTE[i + 1]
        save_svg(f"07-project-{name}.svg", f"""
        <svg width="404" height="72" viewBox="0 0 404 72" xmlns="http://www.w3.org/2000/svg">
          <style>
            .name {{ fill: {TEXT_MAIN}; font-family: monospace; font-size: 14px; font-weight: bold; }}
            .desc {{ fill: {TEXT_MUTED}; font-family: monospace; font-size: 11.5px; }}
            .stack {{ fill: #f778ba; font-family: monospace; font-size: 11px; }}
            .bar {{ animation: barGlow 2.6s ease-in-out infinite alternate; }}
            @keyframes barGlow {{ 0% {{ opacity: 0.55; }} 100% {{ opacity: 1; }} }}
          </style>
          <rect x="0.5" y="0.5" width="403" height="71" rx="10" fill="{BG}" stroke="{CARD_BORDER}"/>
          <rect width="6" height="72" rx="3" fill="{accent}" class="bar" style="animation-delay:{i * 0.25:.2f}s"/>
          <text x="18" y="25" class="name">{esc(name)}</text>
          <text x="18" y="45" class="desc">{esc(desc)}</text>
          <text x="18" y="62" class="stack">{esc(stack)}</text>
        </svg>
        """)


# --- ۸. Links: هر دکمه یک فایل جدا (قابل کلیک در README) ---
def link_buttons():
    buttons = [
        ("github", "GitHub · @Atrasoufi", f"https://github.com/{USERNAME}", "#a371f7"),
        ("telegram", "Telegram · @BugCoffeeWithAtra", TELEGRAM_URL, "#f778ba"),
        ("linkedin", "LinkedIn · Connect", LINKEDIN_URL, "#6e40c9"),
    ]
    if EMAIL:
        buttons.append(("email", "Email · Say Hi", f"mailto:{EMAIL}", "#d2a8ff"))
    return buttons


def gen_links():
    for key, label, _url, border in link_buttons():
        width = len(label) * 8 + 32
        save_svg(f"08-link-{key}.svg", f"""
        <svg width="{width}" height="36" viewBox="0 0 {width} 36" xmlns="http://www.w3.org/2000/svg">
          <rect x="1" y="1" width="{width - 2}" height="34" rx="8" fill="{BG}" stroke="{border}"/>
          <text x="{width / 2}" y="23" text-anchor="middle" fill="{TEXT_MAIN}" font-family="monospace" font-size="12.5" font-weight="bold">{esc(label)}</text>
        </svg>
        """)


# --- ۹. Footer: ترمینال + نوار پیشرفت مربعی چرخه‌ای ---
def gen_footer():
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    bars = []
    for i in range(14):
        x = 225 + i * 14
        delay = round(i * 0.12, 2)
        bars.append(
            f'<rect x="{x}" y="24" width="10" height="10" rx="2" fill="{PALETTE[(i % 4) + 1]}" '
            f'class="prog" style="animation-delay:{delay}s"/>'
        )
    svg = f"""
    <svg width="820" height="84" viewBox="0 0 820 84" xmlns="http://www.w3.org/2000/svg">
      <style>
        .cmd {{ fill: {TEXT_MAIN}; font-family: monospace; font-size: 13px; }}
        .ok {{ fill: #f778ba; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .ts {{ fill: {TEXT_MUTED}; font-family: monospace; font-size: 11px; }}
        .cur {{ animation: blink 1s step-end infinite; }}
        .prog {{ opacity: 0.15; animation: progLoop 6s ease-in-out infinite; }}
        @keyframes blink {{ 50% {{ opacity: 0; }} }}
        @keyframes progLoop {{
          0%, 10% {{ opacity: 0.15; }}
          22%, 75% {{ opacity: 1; }}
          90%, 100% {{ opacity: 0.15; }}
        }}
      </style>
      <rect width="820" height="84" rx="14" fill="{BG}" stroke="{CARD_BORDER}"/>
      <text x="26" y="34" class="cmd">$ git push origin main</text>
      {''.join(bars)}
      <text x="26" y="58" class="ok">Everything up-to-date</text>
      <rect x="200" y="47" width="8" height="14" fill="#d2a8ff" class="cur"/>
      <text x="794" y="58" text-anchor="end" class="ts">Auto-updated: {esc(updated)}</text>
    </svg>
    """
    save_svg("09-footer.svg", svg)


def main():
    stats = fetch_github_stats()
    contributions = fetch_contributions()
    gen_header()
    gen_about()
    gen_stack()
    if stats:
        gen_stats(stats, contributions)
        gen_languages(stats)
    if contributions:
        gen_streak(contributions)
    gen_projects()
    gen_links()
    gen_footer()
    if os.getenv("GITHUB_ACTIONS") and not (stats and contributions):
        sys.exit(1)


if __name__ == "__main__":
    main()