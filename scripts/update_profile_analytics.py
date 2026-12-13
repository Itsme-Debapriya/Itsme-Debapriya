#!/usr/bin/env python3
"""
Automatically fetches GitHub yearly contribution calendars and repository milestones
(from 2024 through the current year), regenerates glassmorphic dark/light SVG cards,
and updates the AUTO-ANALYTICS section of README.md.

When more than 3 years exist, only the 3 most recent years are shown directly while
older years automatically collapse into an expandable archive dropdown.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import urllib.request
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

USERNAME = "Itsme-Debapriya"
EXTRA_REPOS = ["TeamAurevia6/Aurevia"]
START_YEAR = 2024

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

START_MARKER = "<!-- AUTO-ANALYTICS:START -->"
END_MARKER = "<!-- AUTO-ANALYTICS:END -->"


def http_get(url: str) -> str:
    headers = {"User-Agent": "Itsme-Debapriya-Profile-Updater/1.0"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def fetch_year_contributions(year: int) -> dict:
    url = f"https://github.com/users/{USERNAME}/contributions?from={year}-01-01&to={year}-12-31"
    html = http_get(url)

    id_to_date: dict[str, str] = {}
    date_to_level: dict[str, int] = {}
    for m in re.finditer(r"<td[^>]+>", html):
        tag = m.group(0)
        dm = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        lm = re.search(r'data-level="(\d)"', tag)
        im = re.search(r'id="([^"]+)"', tag)
        if dm and lm:
            d, lvl = dm.group(1), int(lm.group(1))
            date_to_level[d] = lvl
            if im:
                id_to_date[im.group(1)] = d

    date_to_count: dict[str, int] = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', html, re.S):
        cid, txt = m.group(1), m.group(2).strip()
        d = id_to_date.get(cid)
        if not d:
            continue
        if txt.startswith("No contributions"):
            date_to_count[d] = 0
        else:
            cm = re.match(r"(\d+)\s+contribution", txt)
            date_to_count[d] = int(cm.group(1)) if cm else 1

    monthly: dict[str, int] = defaultdict(int)
    active_dates = []
    days_list = []
    for d in sorted(date_to_level.keys()):
        lvl = date_to_level[d]
        cnt = date_to_count.get(d, lvl)
        monthly[d[5:7]] += cnt
        if cnt > 0:
            active_dates.append({"date": d, "count": cnt, "level": lvl})
        days_list.append({"date": d, "level": lvl, "count": cnt})

    return {
        "year": year,
        "total": sum(monthly.values()),
        "active_days": len(active_dates),
        "monthly": dict(sorted(monthly.items())),
        "active_dates": active_dates,
        "days": days_list,
    }


def fetch_all_repos() -> list[dict]:
    repos = json.loads(http_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100"))
    seen = {r["full_name"] for r in repos}
    for full_name in EXTRA_REPOS:
        if full_name not in seen:
            try:
                repos.append(json.loads(http_get(f"https://api.github.com/repos/{full_name}")))
            except Exception:
                pass
    return repos


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def save_svg(filename: str, content: str) -> None:
    ET.fromstring(content.encode("utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    with open(ASSETS / filename, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def theme_tokens(mode: str) -> dict[str, str]:
    if mode == "dark":
        return {
            "canvas_bg": "#0B1120",
            "glass_top": "#FFFFFF",
            "glass_top_op": "0.10",
            "glass_bot": "#FFFFFF",
            "glass_bot_op": "0.03",
            "tile_top": "#FFFFFF",
            "tile_top_op": "0.11",
            "tile_bot": "#FFFFFF",
            "tile_bot_op": "0.04",
            "rim_end": "#94A3B8",
            "rim_end_op": "0.10",
            "orb3": "#8B5CF6",
            "text_primary": "#F8FAFC",
            "text_secondary": "#CBD5E1",
            "text_muted": "#94A3B8",
            "accent_blue": "#60A5FA",
            "accent_pink": "#F472B6",
            "accent_green": "#34D399",
            "accent_purple": "#A78BFA",
            "track_bg": "#1E293B",
            "cell_empty": "#1E293B",
            "divider": "#FFFFFF",
            "divider_op": "0.12",
            "shadow_op": "0.45",
        }
    return {
        "canvas_bg": "#F1F5F9",
        "glass_top": "#FFFFFF",
        "glass_top_op": "0.84",
        "glass_bot": "#FFFFFF",
        "glass_bot_op": "0.54",
        "tile_top": "#FFFFFF",
        "tile_top_op": "0.90",
        "tile_bot": "#F8FAFC",
        "tile_bot_op": "0.62",
        "rim_end": "#94A3B8",
        "rim_end_op": "0.35",
        "orb3": "#A78BFA",
        "text_primary": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "accent_blue": "#2563EB",
        "accent_pink": "#DB2777",
        "accent_green": "#059669",
        "accent_purple": "#7C3AED",
        "track_bg": "#E2E8F0",
        "cell_empty": "#E2E8F0",
        "divider": "#0F172A",
        "divider_op": "0.10",
        "shadow_op": "0.12",
    }


LANG_COLORS = {
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Python": "#3572A5",
    "HTML": "#E34F26",
    "CSS": "#1572B6",
    "Java": "#B07219",
    "C": "#555555",
}


def summarize_year(year: int, contrib: dict, repos: list[dict], max_total: int, current_year: int) -> dict:
    yr_str = str(year)
    created = [r for r in repos if r.get("created_at", "").startswith(yr_str)]
    pushed = [r for r in repos if r.get("pushed_at", "").startswith(yr_str)]
    active_repos = {r["name"]: r for r in (created + pushed)}

    # Build language share from repos active in that year
    lang_counts: dict[str, int] = defaultdict(int)
    for r in active_repos.values():
        lang = r.get("language")
        if lang:
            lang_counts[lang] += 1
        elif "Ecommerce" in r.get("name", ""):
            lang_counts["Excel & Data"] += 1

    if not lang_counts:
        lang_counts["GitHub"] = 1

    total_lang = sum(lang_counts.values())
    langs = []
    running = 0
    sorted_langs = sorted(lang_counts.items(), key=lambda x: -x[1])[:4]
    for idx, (lname, cnt) in enumerate(sorted_langs):
        if idx == len(sorted_langs) - 1:
            pct = max(1, 100 - running)
        else:
            pct = max(1, round((cnt / total_lang) * 100))
            running += pct
        col = "#22C55E" if "Excel" in lname else LANG_COLORS.get(lname, "#60A5FA")
        langs.append((lname, pct, col))

    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    active_months = [(month_names[int(m) - 1], c) for m, c in contrib["monthly"].items() if c > 0]
    top_month = max(active_months, key=lambda x: x[1]) if active_months else ("None", 0)

    if year == current_year:
        tag = "ACTIVE"
        accent_key = "accent_green"
    elif contrib["total"] == max_total and max_total > 0:
        tag = "PEAK YEAR"
        accent_key = "accent_pink"
    elif year == START_YEAR:
        tag = "FOUNDATION"
        accent_key = "accent_blue"
    else:
        tag = "ARCHIVE"
        accent_key = "accent_purple"

    repo_names = sorted(active_repos.keys(), key=lambda n: active_repos[n]["created_at"])
    if len(repo_names) > 4:
        repos_text = ", ".join(repo_names[:4]) + f" + {len(repo_names) - 4} more"
    elif repo_names:
        repos_text = ", ".join(repo_names)
    else:
        repos_text = "Profile & repository updates"

    note = f"{len(repo_names)} Repos • Top {top_month[0]} ({top_month[1]})" if top_month[1] else f"{len(repo_names)} Repos"
    highlight = (
        f"Active in {', '.join(m for m, _ in active_months)}; peak month {top_month[0]} ({top_month[1]} contribs)."
        if active_months
        else "GitHub contributions tracked automatically."
    )

    # Group repo milestones by month/date for detailed bullet list
    milestones = []
    for r in sorted(created, key=lambda x: x["created_at"]):
        dt = r["created_at"][:10]
        lang = r.get("language") or ("Excel Data" if "Ecommerce" in r["name"] else "GitHub")
        milestones.append(f"<li><b>{dt}:</b> Created <code>{xml_escape(r['full_name'] if r['full_name'] in EXTRA_REPOS else r['name'])}</code> ({xml_escape(lang)})</li>")
    for r in sorted(pushed, key=lambda x: x["pushed_at"]):
        if r not in created:
            dt = r["pushed_at"][:10]
            lang = r.get("language") or "Update"
            milestones.append(f"<li><b>{dt}:</b> Updated <code>{xml_escape(r['name'])}</code> ({xml_escape(lang)})</li>")

    if not milestones:
        for ad in contrib["active_dates"][:5]:
            milestones.append(f"<li><b>{ad['date']}:</b> {ad['count']} contribution(s)</li>")

    return {
        "year": str(year),
        "count": contrib["total"],
        "active_days": contrib["active_days"],
        "pct": min(1.0, contrib["total"] / max(1, max_total)),
        "tag": tag,
        "accent_key": accent_key,
        "note": note,
        "repos": repos_text,
        "langs": langs,
        "highlight": highlight,
        "milestones": milestones[:6],
        "contrib": contrib,
    }


def build_heatmap_and_monthly(year_str: str, yr_obj: dict, mode: str, t: dict, accent: str) -> str:
    days = yr_obj["days"]
    monthly = yr_obj["monthly"]
    if mode == "dark":
        palette = {
            0: t["cell_empty"],
            1: "#1E3A8A" if accent == t["accent_blue"] else ("#831843" if accent == t["accent_pink"] else "#064E3B"),
            2: "#2563EB" if accent == t["accent_blue"] else ("#BE185D" if accent == t["accent_pink"] else "#059669"),
            3: "#60A5FA" if accent == t["accent_blue"] else ("#EC4899" if accent == t["accent_pink"] else "#10B981"),
            4: "#93C5FD" if accent == t["accent_blue"] else ("#F9A8D4" if accent == t["accent_pink"] else "#34D399"),
        }
    else:
        palette = {
            0: t["cell_empty"],
            1: "#BFDBFE" if accent == t["accent_blue"] else ("#FBCFE8" if accent == t["accent_pink"] else "#A7F3D0"),
            2: "#60A5FA" if accent == t["accent_blue"] else ("#F472B6" if accent == t["accent_pink"] else "#34D399"),
            3: "#2563EB" if accent == t["accent_blue"] else ("#DB2777" if accent == t["accent_pink"] else "#059669"),
            4: "#1E40AF" if accent == t["accent_blue"] else ("#9D174D" if accent == t["accent_pink"] else "#065F46"),
        }

    jan1 = datetime.date(int(year_str), 1, 1)
    start_offset = (jan1.weekday() + 1) % 7
    parts = []
    start_x = 54
    start_y = 114
    step = 12.6
    cell = 9.8

    months_placed = set()
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for d_idx, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        parts.append(f'<text x="26" y="{start_y + d_idx * step + 8.0:.1f}" font-family="{FONT}" font-size="9" fill="{t["text_muted"]}">{lbl}</text>')

    for idx, entry in enumerate(days):
        pos = start_offset + idx
        col = pos // 7
        row = pos % 7
        cx = start_x + col * step
        cy = start_y + row * step
        lvl = int(entry["level"])
        col_hex = palette.get(lvl, palette[0])

        dt = datetime.date.fromisoformat(entry["date"])
        if dt.day <= 7 and dt.month not in months_placed and row == 0:
            months_placed.add(dt.month)
            parts.append(f'<text x="{cx:.1f}" y="{start_y - 6}" font-family="{FONT}" font-size="9" font-weight="600" fill="{t["text_muted"]}">{month_names[dt.month - 1]}</text>')

        parts.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="2.2" fill="{col_hex}"/>')

    lx = 602
    ly = 205
    parts.append(f'<text x="{lx - 6}" y="{ly + 8}" text-anchor="end" font-family="{FONT}" font-size="9" fill="{t["text_muted"]}">Less</text>')
    for lvl_i in range(5):
        parts.append(f'<rect x="{lx + lvl_i * 13}" y="{ly}" width="9.5" height="9.5" rx="2" fill="{palette[lvl_i]}"/>')
    parts.append(f'<text x="{lx + 68}" y="{ly + 8}" font-family="{FONT}" font-size="9" fill="{t["text_muted"]}">More</text>')

    parts.append(f'<text x="26" y="246" font-family="{FONT}" font-size="11" font-weight="700" fill="{t["text_primary"]}">MONTHLY CONTRIBUTIONS ({year_str})</text>')
    max_m = max(monthly.values()) if monthly else 1
    max_bar_h = 42.0
    base_y = 304.0
    for m_idx in range(12):
        m_key = f"{m_idx + 1:02d}"
        cnt = monthly.get(m_key, 0)
        bx = 34 + m_idx * 58
        bh = max(4.0, (cnt / max_m) * max_bar_h) if cnt > 0 else 4.0
        by = base_y - bh
        bcol = accent if cnt > 0 else t["cell_empty"]
        parts.append(f'<rect x="{bx}" y="{by:.1f}" width="32" height="{bh:.1f}" rx="4" fill="{bcol}"/>')
        if cnt > 0:
            parts.append(f'<text x="{bx + 16}" y="{by - 4:.1f}" text-anchor="middle" font-family="{MONO}" font-size="9.5" font-weight="700" fill="{accent}">{cnt}</text>')
        parts.append(f'<text x="{bx + 16}" y="{base_y + 14}" text-anchor="middle" font-family="{FONT}" font-size="9.5" font-weight="600" fill="{t["text_muted"]}">{month_names[m_idx]}</text>')

    return "\n  ".join(parts)


def generate_year_svgs(summaries: list[dict], latest_year: str) -> None:
    for mode in ("dark", "light"):
        t = theme_tokens(mode)
        for y in summaries:
            color = t[y["accent_key"]]
            bar_w = max(8, int(242 * y["pct"])) if y["count"] > 0 else 0

            # 1. Summary Card
            card = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 286 138" width="286" height="138" fill="none">
  <defs>
    <filter id="yBlur_{y['year']}_{mode}" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="28"/>
    </filter>
    <filter id="yShadow_{y['year']}_{mode}" x="-10%" y="-10%" width="120%" height="130%">
      <feDropShadow dx="0" dy="6" stdDeviation="10" flood-color="#020617" flood-opacity="{t['shadow_op']}"/>
    </filter>
    <linearGradient id="yGlass_{y['year']}_{mode}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['glass_top']}" stop-opacity="{t['glass_top_op']}"/>
      <stop offset="100%" stop-color="{t['glass_bot']}" stop-opacity="{t['glass_bot_op']}"/>
    </linearGradient>
    <linearGradient id="yRim_{y['year']}_{mode}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{color}" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="{t['rim_end']}" stop-opacity="{t['rim_end_op']}"/>
    </linearGradient>
    <clipPath id="yClip_{y['year']}_{mode}">
      <rect x="4" y="4" width="278" height="130" rx="18"/>
    </clipPath>
  </defs>

  <g clip-path="url(#yClip_{y['year']}_{mode})">
    <rect x="4" y="4" width="278" height="130" rx="18" fill="{t['canvas_bg']}"/>
    <g filter="url(#yBlur_{y['year']}_{mode})">
      <circle cx="220" cy="30" r="65" fill="{color}" fill-opacity="0.34"/>
    </g>
    <rect x="6" y="6" width="274" height="126" rx="16" fill="url(#yGlass_{y['year']}_{mode})" stroke="url(#yRim_{y['year']}_{mode})" stroke-width="1.3" filter="url(#yShadow_{y['year']}_{mode})"/>
  </g>

  <text x="22" y="38" font-family="{FONT}" font-size="20" font-weight="800" fill="{t['text_primary']}">{y['year']}</text>
  <rect x="164" y="20" width="100" height="22" rx="11" fill="{color}" fill-opacity="0.18" stroke="{color}" stroke-opacity="0.5" stroke-width="0.9"/>
  <text x="214" y="35" text-anchor="middle" font-family="{MONO}" font-size="9.5" font-weight="700" fill="{color}">{y['tag']}</text>

  <text x="22" y="72" font-family="{FONT}" font-size="26" font-weight="800" fill="{color}">{y['count']} <tspan font-size="12.5" font-weight="600" fill="{t['text_secondary']}">contributions</tspan></text>

  <rect x="22" y="84" width="242" height="8" rx="4" fill="{t['track_bg']}"/>
  <rect x="22" y="84" width="{bar_w}" height="8" rx="4" fill="{color}"/>

  <text x="22" y="114" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{t['text_secondary']}">{xml_escape(y['note'])}</text>
  <text x="264" y="114" text-anchor="end" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{color}">GitHub -&gt;</text>
</svg>'''
            save_svg(f"year-{y['year']}-{mode}.svg", card)

            # 2. Pill Button
            is_active = y["year"] == latest_year
            if is_active:
                fill_bg = "#2563EB" if mode == "light" else "#1D6FF2"
                stroke_c = "#60A5FA"
                txt_main = "#FFFFFF"
                txt_sub = "#DBEAFE"
                dot_c = "#34D399"
            else:
                fill_bg = f"url(#ypGlass_{y['year']}_{mode})"
                stroke_c = t["rim_end"]
                txt_main = t["text_primary"]
                txt_sub = t["text_muted"]
                dot_c = color

            pill = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 184 40" width="184" height="40" fill="none">
  <defs>
    <linearGradient id="ypGlass_{y['year']}_{mode}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['tile_top']}" stop-opacity="{t['tile_top_op']}"/>
      <stop offset="100%" stop-color="{t['tile_bot']}" stop-opacity="{t['tile_bot_op']}"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="180" height="36" rx="10" fill="{fill_bg}" stroke="{stroke_c}" stroke-opacity="0.55" stroke-width="1.1"/>
  <circle cx="18" cy="20" r="4" fill="{dot_c}"/>
  <text x="30" y="24.5" font-family="{FONT}" font-size="14" font-weight="700" fill="{txt_main}">{y['year']}</text>
  <text x="170" y="24" text-anchor="end" font-family="{MONO}" font-size="10.5" font-weight="600" fill="{txt_sub}">{y['count']} contribs</text>
</svg>'''
            save_svg(f"pill-year-{y['year']}-{mode}.svg", pill)

            # 3. Full Yearly Graph + Monthly Breakdown SVG
            bar_x = 26
            lang_rects = []
            lang_legend = []
            total_w = 708
            for l_idx, (lname, lpct, lcol) in enumerate(y["langs"]):
                seg_w = (total_w * lpct) / 100.0
                lang_rects.append(f'<rect x="{bar_x:.1f}" y="328" width="{seg_w:.1f}" height="7" fill="{lcol}"/>')
                bar_x += seg_w
                lx = 26 + l_idx * 165
                lang_legend.append(
                    f'<circle cx="{lx + 5}" cy="348" r="4" fill="{lcol}"/>'
                    f'<text x="{lx + 14}" y="352" font-family="{FONT}" font-size="10.5" font-weight="600" fill="{t["text_secondary"]}">{xml_escape(lname)} ({lpct}%)</text>'
                )

            heatmap_and_monthly = build_heatmap_and_monthly(y["year"], y["contrib"], mode, t, color)
            detail = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 368" width="760" height="368" fill="none">
  <defs>
    <filter id="ydBlur_{y['year']}_{mode}" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="40"/>
    </filter>
    <linearGradient id="ydGlass_{y['year']}_{mode}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['glass_top']}" stop-opacity="{t['glass_top_op']}"/>
      <stop offset="100%" stop-color="{t['glass_bot']}" stop-opacity="{t['glass_bot_op']}"/>
    </linearGradient>
    <linearGradient id="ydRim_{y['year']}_{mode}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{color}" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="{t['rim_end']}" stop-opacity="{t['rim_end_op']}"/>
    </linearGradient>
    <clipPath id="ydClip_{y['year']}_{mode}">
      <rect x="4" y="4" width="752" height="360" rx="20"/>
    </clipPath>
    <clipPath id="barClip_{y['year']}_{mode}">
      <rect x="26" y="328" width="708" height="7" rx="3.5"/>
    </clipPath>
  </defs>

  <g clip-path="url(#ydClip_{y['year']}_{mode})">
    <rect x="4" y="4" width="752" height="360" rx="20" fill="{t['canvas_bg']}"/>
    <g filter="url(#ydBlur_{y['year']}_{mode})">
      <circle cx="140" cy="40" r="100" fill="{color}" fill-opacity="0.32"/>
      <circle cx="640" cy="300" r="105" fill="{t['orb3']}" fill-opacity="0.28"/>
    </g>
    <rect x="8" y="8" width="744" height="352" rx="18" fill="url(#ydGlass_{y['year']}_{mode})" stroke="url(#ydRim_{y['year']}_{mode})" stroke-width="1.2"/>
  </g>

  <text x="26" y="34" font-family="{FONT}" font-size="14" font-weight="800" fill="{color}">{y['year']} YEARLY GRAPH &amp; MONTHLY ACTIVITY • {y['count']} CONTRIBUTIONS</text>
  <rect x="614" y="18" width="122" height="22" rx="11" fill="{color}" fill-opacity="0.16" stroke="{color}" stroke-opacity="0.45" stroke-width="0.9"/>
  <text x="675" y="32.5" text-anchor="middle" font-family="{MONO}" font-size="10" font-weight="700" fill="{color}">{y['active_days']} ACTIVE DAYS</text>

  <text x="26" y="58" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{t['text_primary']}">Highlight: <tspan font-weight="400" fill="{t['text_secondary']}">{xml_escape(y['highlight'])}</tspan></text>
  <text x="26" y="78" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{t['text_primary']}">Active Repos: <tspan font-weight="400" fill="{t['text_secondary']}">{xml_escape(y['repos'])}</tspan></text>

  <rect x="18" y="92" width="724" height="130" rx="12" fill="url(#ydGlass_{y['year']}_{mode})" stroke="{t['divider']}" stroke-opacity="{t['divider_op']}" stroke-width="1"/>
  {heatmap_and_monthly}

  <g clip-path="url(#barClip_{y['year']}_{mode})">
    {''.join(lang_rects)}
  </g>
  {''.join(lang_legend)}
</svg>'''
            save_svg(f"year-detail-{y['year']}-{mode}.svg", detail)


def render_year_details_html(y: dict, is_open: bool = False) -> str:
    open_attr = " open" if is_open else ""
    yr = y["year"]
    tag = xml_escape(y["tag"].title())
    milestones = "\n          ".join(y["milestones"])
    return f'''      <details{open_attr}>
        <summary><b>📅 {yr} — Graph &amp; What I Built ({y['count']} Contributions • {tag})</b></summary>
        <br/>
        <a href="https://github.com/{USERNAME}?tab=overview&from={yr}-01-01&to={yr}-12-31" target="_blank" rel="noreferrer">
          <picture>
            <source media="(prefers-color-scheme: dark)" srcset="./assets/year-detail-{yr}-dark.svg">
            <source media="(prefers-color-scheme: light)" srcset="./assets/year-detail-{yr}-light.svg">
            <img alt="{yr} Yearly Graph &amp; Monthly Activity" src="./assets/year-detail-{yr}-dark.svg" width="100%">
          </picture>
        </a>
        <ul>
          {milestones}
        </ul>
      </details>'''


def render_year_pill_html(y: dict) -> str:
    yr = y["year"]
    return f'''      <a href="https://github.com/{USERNAME}?tab=overview&from={yr}-01-01&to={yr}-12-31" target="_blank" rel="noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="./assets/pill-year-{yr}-dark.svg">
          <source media="(prefers-color-scheme: light)" srcset="./assets/pill-year-{yr}-light.svg">
          <img alt="{yr} GitHub Graph" src="./assets/pill-year-{yr}-dark.svg" width="100%">
        </picture>
      </a>'''


def build_auto_section(summaries_desc: list[dict], repo_count: int) -> str:
    """
    summaries_desc: sorted newest-first (e.g. [2027, 2026, 2025, 2024]).
    Shows at most 3 recent years directly; older years collapse into an expandable list.
    """
    recent_3 = summaries_desc[:3]
    older = summaries_desc[3:]

    # Top 3 summary cards (oldest-to-newest among the 3 recent years for left-to-right growth feel)
    top_cards = []
    for y in reversed(recent_3):
        yr = y["year"]
        top_cards.append(
            f'''    <a href="https://github.com/{USERNAME}?tab=overview&from={yr}-01-01&to={yr}-12-31" target="_blank" rel="noreferrer">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="./assets/year-{yr}-dark.svg">
        <source media="(prefers-color-scheme: light)" srcset="./assets/year-{yr}-light.svg">
        <img alt="{yr} GitHub Contributions — {y['count']}" src="./assets/year-{yr}-dark.svg" width="31%">
      </picture>
    </a>'''
        )
    cards_row = "\n    &nbsp;\n".join(top_cards)

    # Left column: top 3 recent years + optional "Older Years" dropdown
    left_blocks = [render_year_details_html(y, is_open=(i == 0)) for i, y in enumerate(recent_3)]
    if older:
        older_labels = ", ".join(y["year"] for y in older)
        older_inner = "\n".join(render_year_details_html(y, is_open=False) for y in older)
        left_blocks.append(
            f'''      <details>
        <summary><b>📂 Older Years Archive ({older_labels}) — Click to expand</b></summary>
        <br/>
{older_inner}
      </details>'''
        )

    # Right column: top 3 recent year pills + optional "More Years" pill dropdown
    right_pills = "\n      <br/><br/>\n".join(render_year_pill_html(y) for y in recent_3)
    if older:
        older_labels = ", ".join(y["year"] for y in older)
        older_pills = "\n        <br/><br/>\n".join(render_year_pill_html(y) for y in older)
        right_older_html = f'''
      <br/><br/>
      <details>
        <summary><b>📁 More Years ({older_labels})</b></summary>
        <br/>
{older_pills}
      </details>'''
    else:
        right_older_html = ""

    total_all = sum(y["count"] for y in summaries_desc)
    first_yr = summaries_desc[-1]["year"]
    last_yr = summaries_desc[0]["year"]

    return f'''{START_MARKER}
  <p align="center">
{cards_row}
  </p>
</div>

<!-- Yearly Graph & Exact Activity Dates (Left) + GitHub-Style Year Selector Pills (Right, Max 3 Direct + Archive List) -->
<table width="100%">
  <tr>
    <td width="76%" valign="top">
      <p align="right">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="./assets/hint-analytics-dark.svg">
          <source media="(prefers-color-scheme: light)" srcset="./assets/hint-analytics-light.svg">
          <img alt="Hint: Click any year below for graph and dates" src="./assets/hint-analytics-dark.svg" width="360">
        </picture>
      </p>
{chr(10).join(left_blocks)}
    </td>
    <td width="24%" valign="top" align="center">
      <b>🗓️ Select Year</b>
      <br/><br/>
{right_pills}{right_older_html}
      <br/><br/>
      <sub>Total tracked ({first_yr}–{last_yr}): <b>{total_all} contributions</b> across <b>{repo_count} repos</b>.</sub>
    </td>
  </tr>
</table>
{END_MARKER}'''


def update_readme(auto_html: str) -> None:
    content = README.read_text(encoding="utf-8")
    pattern = re.compile(rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", re.S)
    if not pattern.search(content):
        raise RuntimeError(f"Could not find {START_MARKER} ... {END_MARKER} markers in README.md")
    updated = pattern.sub(auto_html, content, count=1)
    README.write_text(updated, encoding="utf-8", newline="\n")


def main() -> None:
    current_year = datetime.date.today().year
    years = list(range(START_YEAR, current_year + 1))

    repos = fetch_all_repos()
    contribs = {yr: fetch_year_contributions(yr) for yr in years}
    max_total = max((c["total"] for c in contribs.values()), default=1)

    summaries = [summarize_year(yr, contribs[yr], repos, max_total, current_year) for yr in years]
    summaries_desc = list(reversed(summaries))

    generate_year_svgs(summaries_desc, str(current_year))
    auto_html = build_auto_section(summaries_desc, len(repos))
    update_readme(auto_html)
    print(f"Updated analytics for years {years} (latest={current_year}, repos={len(repos)})")


if __name__ == "__main__":
    main()
