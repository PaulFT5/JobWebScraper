"""Draws docs/figures/skill_coverage.svg from the job database.

Run from the project root:  .venv\\Scripts\\python.exe docs/figures/skill_coverage.py <database>
Same ads and same counting as M4 and M6 in docs/AGENT_THESIS.md. The database is only read.
"""
import json
import math
import sqlite3
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.matching.normalization import qualifier_remover

# Settings
DOMAIN, LEVEL = "IT", "Entry"
TOP_N = 20
W, LEFT, TOP, BASE = 920, 74, 14, 430
BLUE, ORANGE, GREY, LINE, TEXT, MUTED = "#257de0", "#d9601a", "#a9afb8", "#e7e7e7", "#111", "#5f6368"

db = sqlite3.connect(f"file:{Path(sys.argv[1]).as_posix()}?mode=ro", uri=True)
rows = db.execute("""SELECT required_skills FROM Jobs WHERE domain_name = ? AND experience_level = ?
    AND required_skills IS NOT NULL AND required_skills NOT IN ('[]', '["__EXTRACTION_FAILED__"]')""", (DOMAIN, LEVEL)).fetchall()
ads_per_skill = Counter(k for r in rows for k in {qualifier_remover(s) for s in json.loads(r[0])} - {""})
freq = sorted(ads_per_skill.values(), reverse=True)
skills, mentions = len(freq), sum(freq)
cover = [0.0]                                   # cover[k] = % of all mentions covered by the k most common skills
for f in freq:
    cover.append(cover[-1] + 100 * f / mentions)
core = sum(f > 1 for f in freq)                 # skills named in 2 or more ads
rule = round(.2 * skills)                       # 20% of the skills
actual = round(cover[rule])


def ideal(k):
    """Pareto curve on which 20% of the skills cover 80% of the mentions."""
    return 100 * (k / skills) ** (math.log(.8) / math.log(.2))


def x(k):
    return LEFT + k / skills * (W - LEFT)


def y(p):
    return BASE - p / 100 * (BASE - TOP)


def pts(pairs):
    return " ".join(f"{x(k):.1f},{y(p):.1f}" for k, p in pairs)


def text(px, py, s, anchor="start", fill=TEXT, weight=400, extra=""):
    return f'<text x="{px:.1f}" y="{py:.1f}" text-anchor="{anchor}" fill="{fill}" font-size="14" font-weight="{weight}"{extra}>{s}</text>'


def dot(k, p, fill, ring="#fff"):
    return f'<circle cx="{x(k):.1f}" cy="{y(p):.1f}" r="5.5" fill="{fill}" stroke="{ring}" stroke-width="2"/>'


reference = [(i / 2, ideal(i / 2)) for i in range(2 * skills + 1)]
real = list(enumerate(cover))
out = [f'<polygon points="{pts(reference + real[::-1])}" fill="{TEXT}" fill-opacity=".06"/>',
       f'<polygon points="{pts(real[core:] + [(skills, 0), (core, 0)])}" fill="{ORANGE}" fill-opacity=".1"/>']
for p in range(0, 101, 20):
    out.append(f'<path d="M{LEFT},{y(p):.1f}H{W}" stroke="{LINE if p else GREY}"/>')
    out.append(text(LEFT - 10, y(p) + 5, f"{p}%", "end", MUTED))
near = x(TOP_N) - LEFT < 22                      # with many skills, "0" and "20" would overlap
for k, label, anchor in ((0, "" if near else "0", "middle"), (TOP_N, TOP_N, "middle"), (rule, f"{rule} (20%)", "middle"), (skills, f"{skills} (100%)", "end")):
    out.append(f'<path d="M{x(k):.1f},{BASE}v6" stroke="{GREY}"/>')
    out.append(text(x(k), BASE + 23, label, anchor, MUTED))
out += [
    text((LEFT + W) / 2, BASE + 50, "Number of different skills (most common first)", "middle", weight=600),
    text(0, 0, "Share of all skill mentions", "middle", weight=600, extra=f' transform="translate(14 {(TOP + BASE) / 2}) rotate(-90)"'),
    f'<path d="M{LEFT},{y(cover[TOP_N]):.1f}H{x(TOP_N):.1f}V{BASE}" fill="none" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="2 3.5"/>',
    f'<polyline points="{pts(reference)}" fill="none" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="6 4"/>',
    f'<path d="M{x(rule):.1f},{y(80):.1f}V{y(cover[rule]):.1f}" stroke="{TEXT}" stroke-width="1.5"/>',
    f'<polyline points="{pts(real[core:])}" fill="none" stroke="{ORANGE}" stroke-width="2.5"/>',
    f'<polyline points="{pts(real[:core + 1])}" fill="none" stroke="{BLUE}" stroke-width="2.5" stroke-linejoin="round"/>',
    dot(rule, 80, "#fff", TEXT), dot(rule, cover[rule], ORANGE if rule > core else BLUE), dot(TOP_N, cover[TOP_N], BLUE),
    text(x(rule) + 13, y(80) + 20, "80% expected", weight=600),
    text(x(rule) + 13, y((80 + cover[rule]) / 2), f"Gap: {80 - actual}%", fill=MUTED, weight=600),
    text(x(rule) + 13, y(cover[rule]) + 20, f"{actual}% actual", weight=600),
]
legend = [
    (f'<path d="M0,0h24" stroke="{BLUE}" stroke-width="3"/>', "Repeated skills", f"{core} skills, each named in 2 or more ads"),
    (f'<path d="M0,0h24" stroke="{ORANGE}" stroke-width="3"/>', "Long tail", f"{skills - core} skills, each named in only 1 ad"),
    (f'<path d="M0,0h24" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="6 3"/>', "Ideal 80/20", "If 20% of the skills covered 80% of all mentions"),
    (f'<rect y="-6" width="24" height="12" rx="3" fill="{TEXT}" fill-opacity=".12"/>', "Fragmentation gap", "How far the real ads are from 80/20"),
]
for i, (mark, name, meaning) in enumerate(legend):
    ly = BASE + 90 + i * 27
    out += [f'<g transform="translate({LEFT} {ly - 5})">{mark}</g>', text(LEFT + 38, ly, name, weight=600), text(LEFT + 186, ly, meaning, fill=MUTED)]

H = BASE + 90 + len(legend) * 27
svg = "\n".join([
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 0 {W + 20} {H}" width="{W + 20}" height="{H}" font-family="\'Schibsted Grotesk\',\'Segoe UI\',Arial,sans-serif">',
    f"<title>Share of all skill mentions covered by the most common skills, {LEVEL} {DOMAIN} ads</title>",
    f"<desc>{len(rows)} ads from {Path(sys.argv[1]).name}, drawn {date.today()} by docs/figures/skill_coverage.py</desc>",
    f'<rect x="-10" width="{W + 20}" height="{H}" fill="#fff"/>', *out, "</svg>", ""])
Path(__file__).with_suffix(".svg").write_text(svg, encoding="utf-8")
print(f"{len(rows)} ads, {skills} skills, {mentions} mentions; 20% of the skills ({rule}) cover {actual}%")
print(f"Title check: the top {TOP_N} skills cover {cover[TOP_N]:.1f}% of all mentions")
