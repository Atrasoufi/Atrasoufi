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

# جمله‌های فان برنامه‌نویسی و قهوه‌ای (هر روز ۵ تا انتخاب می‌شن و هر ۴۰ ثانیه داخل SVG می‌چرخن)
DEV_QUOTES = [
    ("It works on my machine. Ship my machine!", "Every Developer Ever"),
    ("99 little bugs in the code. Take one down, patch it around... 127 little bugs in the code.", "Classic Dev Math"),
    ("A SQL query walks into a bar, sees two tables and asks: Can I JOIN you?", "Database Humor"),
    ("Programmer: A machine that turns coffee into code.", "Caffeine Driven Dev"),
    ("Debugging is like being a detective in a crime movie where you are also the murderer.", "Filipe Fortes"),
    ("Why do programmers prefer dark mode? Because light attracts bugs.", "Night Owl Logic"),
    ("There is no place like 127.0.0.1.", "Home Sweet Localhost"),
]

# تم‌های رنگی (Dark و Light)
THEMES = {
    "dark": {
        "suffix": "",
        "bg": "#0d1117",
        "card_bg": "#161b22",
        "badge_bg": "#1f1630",
        "avatar_bg": "#130e1e",
        "border": "#30363d",
        "text_main": "#e6edf3",
        "text_muted": "#8b949e",
        "grid_empty": "#161b22",
        "palette": ["#3b1d5e", "#6e40c9", "#a371f7", "#d2a8ff", "#f778ba"],
        "accent_pink": "#f778ba",
        "accent_purple": "#d2a8ff",
        "accent_mid": "#a371f7",
        "avatar_ramp": [
            (15, 11, 24),
            (38, 19, 64),
            (78, 38, 138),
            (132, 62, 168),
            (192, 86, 152),
            (235, 148, 192),
        ],
        "steam": "#d2a8ff",
    },
    "light": {
        "suffix": "-light",
        "bg": "#ffffff",
        "card_bg": "#f6f8fa",
        "badge_bg": "#f3ebff",
        "avatar_bg": "#f5f0ff",
        "border": "#d0d7de",
        "text_main": "#1f2328",
        "text_muted": "#59636e",
        "grid_empty": "#ebedf0",
        "palette": ["#d8c2ff", "#b388ff", "#8250df", "#6639ba", "#bf3989"],
        "accent_pink": "#bf3989",
        "accent_purple": "#6639ba",
        "accent_mid": "#8250df",
        "avatar_ramp": [
            (46, 22, 74),
            (91, 45, 144),
            (130, 80, 223),
            (168, 116, 232),
            (218, 130, 186),
            (248, 224, 240),
        ],
        "steam": "#8250df",
    },
}

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": f"{USERNAME}-readme-generator",
}
TOKEN = os.getenv("GITHUB_TOKEN")
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


# --- دریافت داده‌های واقعی از GitHub API (شامل Byte Count واقعی زبان‌ها) ---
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

        # محاسبه حجم واقعی کد (Byte Count)
        lang_bytes = {}
        lang_mode = "BY CODE VOLUME"
        for r in repos[:25]:
            lang_url = r.get("languages_url")
            if not lang_url:
                continue
            try:
                lr = requests.get(lang_url, headers=HEADERS, timeout=10)
                if lr.status_code == 200:
                    for k, v in lr.json().items():
                        lang_bytes[k] = lang_bytes.get(k, 0) + v
            except Exception:
                continue

        # Fallback به تعداد ریپو در صورت خالی بودن پاسخ languages_url
        if not lang_bytes:
            lang_mode = "BY REPO COUNT"
            for r in repos:
                lang = r.get("language")
                if lang:
                    lang_bytes[lang] = lang_bytes.get(lang, 0) + 1

        total_val = sum(lang_bytes.values()) or 1
        lang_percents = sorted(
            [(k, max(1, round((v / total_val) * 100))) for k, v in lang_bytes.items()],
            key=lambda x: x[1],
            reverse=True,
        )[:5]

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
            "lang_mode": lang_mode,
        }
    except Exception as exc:
        print(f"[WARN] GitHub API fallback triggered: {exc}")
        return {
            "public_repos": 18,
            "followers": 25,
            "stars": 14,
            "forks": 3,
            "languages": [("Python", 55), ("TypeScript", 20), ("SQL", 10), ("HTML", 10), ("CSS", 5)],
            "lang_mode": "BY CODE VOLUME",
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


def fetch_avatar_luminance(size: int = 42):
    try:
        resp = requests.get(f"https://github.com/{USERNAME}.png?size=400", timeout=15)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("L")
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=3))
        img = img.resize((size, size), Image.Resampling.LANCZOS)
        return [[(img.getpixel((c, r)) / 255.0) ** 1.45 for c in range(size)] for r in range(size)]
    except Exception as exc:
        print(f"[WARN] Avatar fetch failed: {exc}")
        return None


def map_avatar_colors(lum_grid, ramp):
    if not lum_grid:
        return None
    out = []
    for row in lum_grid:
        crow = []
        for lum in row:
            pos = lum * (len(ramp) - 1)
            idx = min(int(pos), len(ramp) - 2)
            frac = pos - idx
            r1, g1, b1 = ramp[idx]
            r2, g2, b2 = ramp[idx + 1]
            crow.append((int(r1 + (r2 - r1) * frac), int(g1 + (g2 - g1) * frac), int(b1 + (b2 - b1) * frac)))
        out.append(crow)
    return out


# --- ۱. Header: آواتار ۴۲×۴۲ Duotone + Scanline + اکلیل‌ها ---
def gen_header(t, lum_grid):
    cells = []
    grid = map_avatar_colors(lum_grid, t["avatar_ramp"])
    if grid:
        for r in range(len(grid)):
            for c in range(len(grid[r])):
                red, green, blue = grid[r][c]
                x, y = 23 + c * 4.0, 21 + r * 4.0
                delay = round(((r + c) % 18) * 0.08, 2)
                cells.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="3.5" height="3.5" rx="0.8" '
                    f'fill="rgb({red},{green},{blue})" class="pulse" style="animation-delay:{delay}s"/>'
                )

    sparkles_data = [
        (762, 38, 12, t["accent_pink"], 0.0),
        (790, 68, 8, t["accent_purple"], 0.4),
        (742, 108, 10, t["accent_mid"], 0.9),
        (652, 148, 9, t["accent_pink"], 0.6),
        (542, 158, 10, t["accent_purple"], 0.2),
        (218, 34, 8, t["accent_pink"], 0.3),
        (178, 46, 9, t["accent_pink"], 1.4),
        (42, 28, 7, t["accent_purple"], 0.5),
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
            f'<circle cx="{sx}" cy="{sy}" r="{s * 0.8:.1f}" fill="{color}" opacity="0.22"/>'
            f'<path d="{path}" fill="{color}"/>'
            f'<circle cx="{sx}" cy="{sy}" r="{max(1.5, s * 0.2):.1f}" fill="#ffffff"/>'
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
          <stop offset="0%" stop-color="{t['accent_pink']}" stop-opacity="0"/>
          <stop offset="50%" stop-color="{t['accent_pink']}" stop-opacity="0.45"/>
          <stop offset="100%" stop-color="{t['accent_mid']}" stop-opacity="0"/>
        </linearGradient>
      </defs>
      <style>
        .title {{ fill: {t['text_main']}; font-family: 'Segoe UI', monospace, sans-serif; font-size: 38px; font-weight: 800; }}
        .accent {{ fill: {t['accent_pink']}; }}
        .sub {{ fill: {t['text_muted']}; font-family: monospace; font-size: 11.5px; }}
        .badge {{ fill: {t['accent_purple']}; font-family: monospace; font-size: 11.5px; }}
        .pulse {{ animation: glow 2.8s ease-in-out infinite alternate; }}
        .ch {{ opacity: 0; animation: typeLoop 8s infinite; }}
        .scan {{ animation: scanMove 4.2s linear infinite; }}
        .sparkle {{ animation: twinkleStar 2.4s ease-in-out infinite; }}
        @keyframes typeLoop {{ 0%, 5% {{ opacity: 0; }} 10%, 78% {{ opacity: 1; }} 90%, 100% {{ opacity: 0; }} }}
        @keyframes glow {{ 0% {{ opacity: 0.72; }} 100% {{ opacity: 1; }} }}
        @keyframes scanMove {{ 0% {{ transform: translateY(-20px); }} 100% {{ transform: translateY(190px); }} }}
        @keyframes twinkleStar {{ 0%, 100% {{ opacity: 0.28; }} 50% {{ opacity: 1; }} }}
      </style>
      <rect width="820" height="210" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <rect x="20" y="18" width="174" height="174" rx="10" fill="{t['avatar_bg']}" stroke="{t['palette'][1]}"/>
      <g clip-path="url(#avatarClip)">
        {''.join(cells)}
        <rect x="20" y="18" width="174" height="22" fill="url(#scanGrad)" class="scan"/>
      </g>
      {''.join(sparkles)}
      <text x="220" y="88" class="title" xml:space="preserve">{typed}</text>
      <text x="220" y="122" class="sub">{esc(TAGLINE)}</text>
      <rect x="220" y="142" width="290" height="26" rx="6" fill="{t['badge_bg']}" stroke="{t['palette'][1]}"/>
      <text x="234" y="159" class="badge">● Open to Backend Roles &amp; Internships</text>
    </svg>
    """
    save_svg(f"01-header{t['suffix']}.svg", svg)


# --- ۲. Focus Card: $ cat .focus --coffee ---
def gen_focus(t):
    lines = [
        ("Active:", "Leading Atrasoufi/ecommerce-drf-api (DRF + PostgreSQL)", t["palette"][2]),
        ("Studying:", "Query optimization with EXPLAIN &amp; PostgreSQL indexing", t["palette"][3]),
        ("Notes:", "Sharing dev logs &amp; code bites on @BugCoffeeWithAtra ☕", t["palette"][4]),
    ]
    rows = []
    for i, (label, val, color) in enumerate(lines):
        y = 56 + i * 26
        rows.append(f"""
        <g class="fade" style="animation-delay:{i * 0.3:.2f}s">
          <circle cx="31" cy="{y - 4}" r="3.5" fill="{color}"/>
          <text x="44" y="{y}" class="lbl">{label}</text>
          <text x="122" y="{y}" class="val">{val}</text>
        </g>
        """)
    svg = f"""
    <svg width="820" height="132" viewBox="0 0 820 132" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_purple']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .lbl {{ fill: {t['accent_pink']}; font-family: monospace; font-size: 12px; font-weight: bold; }}
        .val {{ fill: {t['text_main']}; font-family: monospace; font-size: 12px; }}
        .fade {{ opacity: 0; animation: focusLoop 9s ease-in-out infinite; }}
        @keyframes focusLoop {{
          0%, 6% {{ opacity: 0; transform: translateX(-8px); }}
          16%, 78% {{ opacity: 1; transform: translateX(0); }}
          92%, 100% {{ opacity: 0; transform: translateX(0); }}
        }}
      </style>
      <rect width="820" height="132" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="30" class="hdr">☕ $ cat .focus --coffee</text>
      {''.join(rows)}
    </svg>
    """
    save_svg(f"02-focus{t['suffix']}.svg", svg)


# --- ۳. About: خط گراف عمودی متحرک ---
def gen_about(t):
    commits = [
        ("a7c91f2", "HEAD -> main", "Focused on Python, Django, DRF, PostgreSQL & Docker"),
        ("4e2b8d0", "origin/main", "Project Lead on Atrasoufi/ecommerce-drf-api"),
        ("91f0c3a", "feature/sql", "Optimizing queries with EXPLAIN & Django Debug Toolbar"),
        ("2d5e1b8", "brand/atra", "Sharing dev notes on @BugCoffeeWithAtra"),
    ]
    rows = []
    for i, (sha, ref, msg) in enumerate(commits):
        y = 58 + i * 28
        rows.append(f"""
        <g class="fade" style="animation-delay:{i * 0.35:.2f}s">
          <rect x="26" y="{y-11}" width="10" height="10" rx="2" fill="{t['palette'][min(i+1, 4)]}"/>
          <text x="46" y="{y}" class="sha">{esc(sha)}</text>
          <text x="112" y="{y}" class="ref">({esc(ref)})</text>
          <text x="235" y="{y}" class="msg">{esc(msg)}</text>
        </g>
        """)
    svg = f"""
    <svg width="820" height="175" viewBox="0 0 820 175" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_pink']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .sha {{ fill: {t['accent_purple']}; font-family: monospace; font-size: 12.5px; }}
        .ref {{ fill: {t['accent_mid']}; font-family: monospace; font-size: 11.5px; }}
        .msg {{ fill: {t['text_main']}; font-family: monospace; font-size: 12.5px; }}
        .branch {{
          stroke: {t['palette'][1]}; stroke-width: 2;
          stroke-dasharray: 100; stroke-dashoffset: 100;
          animation: drawLine 9s ease-in-out infinite;
        }}
        .fade {{ opacity: 0; animation: logLoop 9s ease-in-out infinite; }}
        @keyframes drawLine {{ 0%, 4% {{ stroke-dashoffset: 100; opacity: 0.3; }} 28%, 78% {{ stroke-dashoffset: 0; opacity: 1; }} 92%, 100% {{ stroke-dashoffset: 100; opacity: 0.3; }} }}
        @keyframes logLoop {{ 0%, 6% {{ opacity: 0; transform: translateX(-10px); }} 16%, 78% {{ opacity: 1; transform: translateX(0); }} 92%, 100% {{ opacity: 0; transform: translateX(0); }} }}
      </style>
      <rect width="820" height="175" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="30" class="hdr">$ git log --graph --oneline --decorate -n 4</text>
      <line x1="31" y1="52" x2="31" y2="140" class="branch"/>
      {''.join(rows)}
    </svg>
    """
    save_svg(f"03-about{t['suffix']}.svg", svg)


# --- ۴. Stack ---
def gen_stack(t):
    tools = [
        "Python", "Django", "DRF", "PostgreSQL", "MySQL",
        "Docker", "Git", "GitHub Actions", "Linux", "SQL",
        "React", "TypeScript", "Ruff", "Postman", "macOS / zsh",
    ]
    boxes = []
    for idx, tool in enumerate(tools):
        r, c = divmod(idx, 5)
        x, y = 26 + c * 155, 48 + r * 36
        border = t["palette"][(idx % 4) + 1]
        boxes.append(f"""
        <g class="pop" style="animation-delay:{idx * 0.12:.2f}s; transform-box: fill-box; transform-origin: center;">
          <rect x="{x}" y="{y}" width="142" height="26" rx="6" fill="{t['card_bg']}" stroke="{border}" stroke-width="1.2"/>
          <rect x="{x+7}" y="{y+8}" width="10" height="10" rx="2" fill="{border}"/>
          <text x="{x+24}" y="{y+17}" class="lbl">{esc(tool)}</text>
        </g>
        """)
    svg = f"""
    <svg width="820" height="168" viewBox="0 0 820 168" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_purple']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .lbl {{ fill: {t['text_main']}; font-family: monospace; font-size: 12px; }}
        .pop {{ opacity: 0; animation: stackLoop 10s ease-in-out infinite; }}
        @keyframes stackLoop {{ 0%, 4% {{ opacity: 0; transform: scale(0.84); }} 12%, 78% {{ opacity: 1; transform: scale(1); }} 92%, 100% {{ opacity: 0; transform: scale(0.88); }} }}
      </style>
      <rect width="820" height="168" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="29" class="hdr">// TECH STACK</text>
      {''.join(boxes)}
    </svg>
    """
    save_svg(f"04-stack{t['suffix']}.svg", svg)


# --- ۵. Stats (۶ ستون زنده) ---
def gen_stats(t, stats, contributions=None):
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
        tower = [
            f'<rect x="{base_x}" y="{128 - b * 12}" width="64" height="9" rx="2" '
            f'fill="{t["palette"][min(color_idx, 4)]}" class="rise" style="animation-delay:{b * 0.14 + idx * 0.15:.2f}s"/>'
            for b in range(blocks)
        ]
        items.append(f"""
        {''.join(tower)}
        <text x="{base_x+32}" y="156" text-anchor="middle" class="val">{esc(val)}</text>
        <text x="{base_x+32}" y="172" text-anchor="middle" class="lbl">{esc(label)}</text>
        """)
    svg = f"""
    <svg width="820" height="190" viewBox="0 0 820 190" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_pink']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .val {{ fill: {t['text_main']}; font-family: monospace; font-size: 16px; font-weight: bold; }}
        .lbl {{ fill: {t['text_muted']}; font-family: monospace; font-size: 11.5px; }}
        .rise {{ opacity: 0; animation: towerLoop 7.5s ease-in-out infinite; }}
        @keyframes towerLoop {{ 0%, 8% {{ opacity: 0; transform: translateY(10px); }} 20%, 76% {{ opacity: 1; transform: translateY(0); }} 90%, 100% {{ opacity: 0; transform: translateY(6px); }} }}
      </style>
      <rect width="820" height="190" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="29" class="hdr">// GITHUB STATS (LIVE API)</text>
      {''.join(items)}
    </svg>
    """
    save_svg(f"05-stats{t['suffix']}.svg", svg)


# --- ۶. Languages (Byte Count واقعی) ---
def gen_languages(t, stats):
    langs = stats["languages"]
    grid_colors, legend = [], []
    color_order = [t["palette"][2], t["accent_pink"], t["palette"][3], t["palette"][1], t["palette"][0]]
    for idx, (name, pct) in enumerate(langs):
        color = color_order[idx % len(color_order)]
        grid_colors.extend([color] * pct)
        lx, ly = 340 + (idx % 2) * 220, 62 + (idx // 2) * 32
        legend.append(f"""
        <rect x="{lx}" y="{ly-10}" width="12" height="12" rx="3" fill="{color}"/>
        <text x="{lx+20}" y="{ly}" class="lbl">{esc(name)} — <tspan class="pct">{esc(pct)}%</tspan></text>
        """)
    grid_colors = (grid_colors + [t["grid_empty"]] * 100)[:100]
    squares = [
        f'<rect x="{26 + (i % 20) * 14}" y="{52 + (i // 20) * 14}" width="11" height="11" rx="2" fill="{color}" '
        f'class="sq" style="animation-delay:{i * 0.03:.2f}s"/>'
        for i, color in enumerate(grid_colors)
    ]
    svg = f"""
    <svg width="820" height="145" viewBox="0 0 820 145" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_purple']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .lbl {{ fill: {t['text_main']}; font-family: monospace; font-size: 12.5px; }}
        .pct {{ fill: {t['accent_pink']}; font-weight: bold; }}
        .sq {{ opacity: 0.15; animation: langLoop 8s ease-in-out infinite; }}
        @keyframes langLoop {{ 0%, 6% {{ opacity: 0.12; }} 18%, 76% {{ opacity: 1; }} 92%, 100% {{ opacity: 0.12; }} }}
      </style>
      <rect width="820" height="145" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="29" class="hdr">// LANGUAGES ({esc(stats['lang_mode'])})</text>
      {''.join(squares)}
      {''.join(legend)}
    </svg>
    """
    save_svg(f"06-languages{t['suffix']}.svg", svg)


# --- ۷. Streak ---
def gen_streak(t, data):
    calendar = data["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    current, longest = compute_streaks(days)
    colors = {
        "NONE": t["grid_empty"],
        "FIRST_QUARTILE": t["palette"][0],
        "SECOND_QUARTILE": t["palette"][1],
        "THIRD_QUARTILE": t["palette"][2],
        "FOURTH_QUARTILE": t["palette"][4],
    }
    cells = [
        f'<rect x="{26 + week_no * 14.5:.1f}" y="{48 + (datetime.fromisoformat(day["date"]).isoweekday() % 7) * 14}" '
        f'width="11" height="11" rx="2" fill="{colors[day["contributionLevel"]]}" class="twinkle" '
        f'style="animation-delay:{(week_no % 16) * 0.08:.2f}s"/>'
        for week_no, week in enumerate(weeks) for day in week["contributionDays"]
    ]
    summary = (
        f'{calendar["totalContributions"]} contributions  •  {data["totalCommitContributions"]} commits  •  '
        f'current streak: {current}d  •  longest: {longest}d'
    )
    svg = f"""
    <svg width="820" height="176" viewBox="0 0 820 176" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_pink']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .sub {{ fill: {t['text_muted']}; font-family: monospace; font-size: 11px; }}
        .twinkle {{ animation: beat 3.2s ease-in-out infinite alternate; }}
        @keyframes beat {{ 0% {{ opacity: 0.45; }} 100% {{ opacity: 1; }} }}
      </style>
      <rect width="820" height="176" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="29" class="hdr">// CONSISTENCY &amp; STREAK</text>
      <text x="794" y="29" text-anchor="end" class="sub">last 12 months</text>
      {''.join(cells)}
      <text x="26" y="163" class="sub">{esc(summary)}</text>
    </svg>
    """
    save_svg(f"07-streak{t['suffix']}.svg", svg)


# --- ۸. Coffee & Rotating Fun Dev Quotes Widget (هر جمله ۴۰ ثانیه) ---
def gen_coffee_quote(t):
    day_seed = datetime.now(timezone.utc).timetuple().tm_yday
    rotated = DEV_QUOTES[day_seed % len(DEV_QUOTES):] + DEV_QUOTES[:day_seed % len(DEV_QUOTES)]
    selected = rotated[:5]

    slide_dur = 40  # هر جمله ۴۰ ثانیه
    total_dur = len(selected) * slide_dur  # ۲۰۰ ثانیه برای ۵ جمله
    quote_nodes = []

    for i, (quote, author) in enumerate(selected):
        if len(quote) > 70:
            split_at = quote.rfind(" ", 0, 70)
            line1 = quote[:split_at]
            line2 = quote[split_at + 1:]
        else:
            line1, line2 = quote, ""

        delay = i * slide_dur
        quote_nodes.append(f"""
        <g class="qslide" style="animation-delay:{delay}s">
          <text x="26" y="58" class="q">&quot;{esc(line1)}{"" if line2 else "&quot;"}</text>
          {f'<text x="26" y="76" class="q">{esc(line2)}&quot;</text>' if line2 else ''}
          <text x="26" y="{96 if line2 else 82}" class="auth">— {esc(author)}</text>
        </g>
        """)

    svg = f"""
    <svg width="820" height="114" viewBox="0 0 820 114" xmlns="http://www.w3.org/2000/svg">
      <style>
        .hdr {{ fill: {t['accent_purple']}; font-family: monospace; font-size: 12.5px; font-weight: bold; }}
        .q {{ fill: {t['text_main']}; font-family: monospace; font-size: 12px; font-style: italic; }}
        .auth {{ fill: {t['text_muted']}; font-family: monospace; font-size: 11px; }}
        .steam {{ stroke: {t['steam']}; stroke-width: 2.2; fill: none; stroke-linecap: round; animation: riseSteam 2.4s ease-in-out infinite; }}
        .qslide {{ opacity: 0; animation: cycleQuote {total_dur}s ease-in-out infinite; }}
        @keyframes riseSteam {{
          0% {{ opacity: 0.1; transform: translateY(3px); }}
          50% {{ opacity: 0.9; transform: translateY(-2px); }}
          100% {{ opacity: 0.1; transform: translateY(-6px); }}
        }}
        @keyframes cycleQuote {{
          0% {{ opacity: 0; transform: translateY(4px); }}
          2%, 18% {{ opacity: 1; transform: translateY(0); }}
          20%, 100% {{ opacity: 0; transform: translateY(-4px); }}
        }}
      </style>
      <rect width="820" height="114" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="30" class="hdr">☕ CURRENT STATUS: Brewing Coffee &amp; Debugging</text>
      {''.join(quote_nodes)}
      <!-- فنجون قهوه‌ی پیکسلی بخارکننده -->
      <g transform="translate(722, 24)">
        <path d="M 16,14 Q 12,7 16,1" class="steam" style="animation-delay:0s"/>
        <path d="M 28,14 Q 24,7 28,1" class="steam" style="animation-delay:0.6s"/>
        <path d="M 40,14 Q 36,7 40,1" class="steam" style="animation-delay:1.2s"/>
        <rect x="6" y="20" width="44" height="38" rx="8" fill="{t['card_bg']}" stroke="{t['accent_pink']}" stroke-width="2.5"/>
        <path d="M 50,28 Q 64,28 64,39 Q 64,50 50,50" fill="none" stroke="{t['accent_pink']}" stroke-width="2.5"/>
        <rect x="12" y="26" width="32" height="10" rx="3" fill="{t['palette'][1]}"/>
        <rect x="2" y="61" width="54" height="5" rx="2.5" fill="{t['accent_purple']}"/>
      </g>
    </svg>
    """
    save_svg(f"08-coffee{t['suffix']}.svg", svg)


# --- ۹. Projects & Links ---
PROJECTS = [
    ("ecommerce-drf-api", "Django • DRF • SimpleJWT • PostgreSQL", "Project Lead & Backend Architecture"),
    ("github-activity-visualizer", "Django • DRF • Docker • Ruff", "Fresh/Stale Caching & 31 Passing Tests"),
    ("hangman-python", "Python CLI", "Modular Game with ASCII Stages"),
    ("zeinab-portfolio", "Web Portfolio", "Personal Developer Showcase"),
]


def gen_projects(t):
    save_svg(f"09-projects{t['suffix']}.svg", f"""
    <svg width="820" height="44" viewBox="0 0 820 44" xmlns="http://www.w3.org/2000/svg">
      <rect width="820" height="44" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="27" fill="{t['accent_purple']}" font-family="monospace" font-size="13" font-weight="bold">// FEATURED REPOSITORIES</text>
    </svg>
    """)
    for i, (name, stack, desc) in enumerate(PROJECTS):
        accent = t["palette"][i + 1]
        save_svg(f"09-project-{name}{t['suffix']}.svg", f"""
        <svg width="404" height="72" viewBox="0 0 404 72" xmlns="http://www.w3.org/2000/svg">
          <rect x="0.5" y="0.5" width="403" height="71" rx="10" fill="{t['bg']}" stroke="{t['border']}"/>
          <rect width="6" height="72" rx="3" fill="{accent}"/>
          <text x="18" y="25" fill="{t['text_main']}" font-family="monospace" font-size="14" font-weight="bold">{esc(name)}</text>
          <text x="18" y="45" fill="{t['text_muted']}" font-family="monospace" font-size="11.5">{esc(desc)}</text>
          <text x="18" y="62" fill="{t['accent_pink']}" font-family="monospace" font-size="11">{esc(stack)}</text>
        </svg>
        """)


def link_buttons(t):
    buttons = [
        ("github", "GitHub · @Atrasoufi", f"https://github.com/{USERNAME}", t["palette"][2]),
        ("telegram", "Telegram · @BugCoffeeWithAtra", TELEGRAM_URL, t["accent_pink"]),
        ("linkedin", "LinkedIn · Connect", LINKEDIN_URL, t["palette"][1]),
    ]
    if EMAIL:
        buttons.append(("email", "Email · Say Hi", f"mailto:{EMAIL}", t["accent_purple"]))
    return buttons


def gen_links(t):
    for key, label, _url, border in link_buttons(t):
        width = len(label) * 8 + 32
        save_svg(f"10-link-{key}{t['suffix']}.svg", f"""
        <svg width="{width}" height="36" viewBox="0 0 {width} 36" xmlns="http://www.w3.org/2000/svg">
          <rect x="1" y="1" width="{width - 2}" height="34" rx="8" fill="{t['bg']}" stroke="{border}"/>
          <text x="{width / 2}" y="23" text-anchor="middle" fill="{t['text_main']}" font-family="monospace" font-size="12.5" font-weight="bold">{esc(label)}</text>
        </svg>
        """)


# --- ۱۰. Footer ---
def gen_footer(t):
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    bars = [
        f'<rect x="{225 + i * 14}" y="24" width="10" height="10" rx="2" fill="{t["palette"][(i % 4) + 1]}" '
        f'class="prog" style="animation-delay:{i * 0.12:.2f}s"/>'
        for i in range(14)
    ]
    svg = f"""
    <svg width="820" height="84" viewBox="0 0 820 84" xmlns="http://www.w3.org/2000/svg">
      <style>
        .cmd {{ fill: {t['text_main']}; font-family: monospace; font-size: 13px; }}
        .ok {{ fill: {t['accent_pink']}; font-family: monospace; font-size: 13px; font-weight: bold; }}
        .ts {{ fill: {t['text_muted']}; font-family: monospace; font-size: 11px; }}
        .cur {{ animation: blink 1s step-end infinite; }}
        .prog {{ opacity: 0.15; animation: progLoop 6s ease-in-out infinite; }}
        @keyframes blink {{ 50% {{ opacity: 0; }} }}
        @keyframes progLoop {{ 0%, 10% {{ opacity: 0.15; }} 22%, 75% {{ opacity: 1; }} 90%, 100% {{ opacity: 0.15; }} }}
      </style>
      <rect width="820" height="84" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>
      <text x="26" y="34" class="cmd">$ git push origin main</text>
      {''.join(bars)}
      <text x="26" y="58" class="ok">Everything up-to-date</text>
      <rect x="200" y="47" width="8" height="14" fill="{t['accent_purple']}" class="cur"/>
      <text x="794" y="58" text-anchor="end" class="ts">Auto-updated: {esc(updated)}</text>
    </svg>
    """
    save_svg(f"11-footer{t['suffix']}.svg", svg)


def main():
    stats = fetch_github_stats()
    contributions = fetch_contributions()
    lum_grid = fetch_avatar_luminance(42)

    for theme in THEMES.values():
        gen_header(theme, lum_grid)
        gen_focus(theme)
        gen_about(theme)
        gen_stack(theme)
        if stats:
            gen_stats(theme, stats, contributions)
            gen_languages(theme, stats)
        if contributions:
            gen_streak(theme, contributions)
        gen_coffee_quote(theme)
        gen_projects(theme)
        gen_links(theme)
        gen_footer(theme)

    if os.getenv("GITHUB_ACTIONS") and not (stats and contributions):
        sys.exit(1)


if __name__ == "__main__":
    main()