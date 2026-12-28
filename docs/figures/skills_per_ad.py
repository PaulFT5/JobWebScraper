"""Draws docs/figures/skills_per_ad.svg from the job database.

Run from the project root:  .venv\\Scripts\\python.exe docs/figures/skills_per_ad.py <database>
Same ads and same counting as M1 and M2 in docs/AGENT_THESIS.md. The database is only read.
"""
import json
import sqlite3
import statistics
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.matching.normalization import qualifier_remover

# Settings
DOMAIN, LEVEL = "IT", "Entry"
BIN = 5         # skills per bar
MANY = 15       # bars from here on are highlighted (a multiple of BIN)
W, TOP, BASE = 920, 62, 300
GREY, BLUE, TEXT, MUTED = "#a9afb8", "#257de0", "#111", "#5f6368"

db = sqlite3.connect(f"file:{Path(sys.argv[1]).as_posix()}?mode=ro", uri=True)
rows = db.execute("""SELECT required_skills FROM Jobs WHERE domain_name = ? AND experience_level = ?
    AND required_skills IS NOT NULL AND required_skills NOT IN ('[]', '["__EXTRACTION_FAILED__"]')""", (DOMAIN, LEVEL))
counts = sorted(len({qualifier_remover(s) for s in json.loads(r[0])} - {""}) for r in rows)
n, many = len(counts), sum(c >= MANY for c in counts)
median, mean = statistics.median(counts), statistics.mean(counts)
bins = [sum(a <= c < a + BIN for c in counts) for a in range(0, max(counts[-1], MANY) + 1, BIN)]


def x(v):
    return (v + .5) / (len(bins) * BIN) * W


def y(k):
    return BASE - k / max(bins) * (BASE - TOP)


def text(px, py, s, anchor="middle", fill=TEXT, size=14, weight=600, extra=""):
    return f'<text x="{px:.1f}" y="{py:.1f}" text-anchor="{anchor}" fill="{fill}" font-size="{size}" font-weight="{weight}"{extra}>{s}</text>'


out, labels = [], []
for i, k in enumerate(bins):
    a = i * BIN
    left, width, mid = x(a - .5) + 1, x(BIN - .5) - 2, x(a + BIN / 2 - .5)
    if k:
        out.append(f'<path fill="{BLUE if a >= MANY else GREY}" d="M{left:.1f},{BASE}V{y(k) + 4:.1f}q0,-4 4,-4h{width - 8:.1f}q4,0 4,4V{BASE}Z"/>')
        labels.append(text(mid, y(k) - 8, k, extra=' stroke="#fff" stroke-width="5" stroke-linejoin="round" paint-order="stroke"'))
    labels.append(text(mid, BASE + 22, f"{a}–{a + BIN - 1}", fill=MUTED, weight=400))
out.append(f'<path d="M0,{BASE + .5}H{W}" stroke="{GREY}"/>')

for value, name in ((median, "Median"), (mean, "Average")):
    left_side = value < mean if name == "Median" else value < median
    out.append(f'<path d="M{x(value):.1f},12V{BASE}" stroke="{TEXT}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    labels.append(text(x(value) + (-8 if left_side else 8), 24, f"{name} {round(value, 1):g}", "end" if left_side else "start"))

if many:
    b0, by = x(MANY - .5) + 1, y(max(bins[MANY // BIN:])) - 48
    out.append(f'<path d="M{b0:.1f},{by + 8:.1f}V{by:.1f}H{W - 1}V{by + 8:.1f}" fill="none" stroke="{BLUE}" stroke-width="1.5"/>')
    labels.append(text((b0 + W) / 2, by - 13, f"{many} of {n} ads list {MANY} or more skills", size=18))
labels.append(text(W / 2, BASE + 46, "Skills listed in the ad", fill=MUTED, weight=400))

svg = "\n".join([
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 0 {W + 20} {BASE + 60}" width="{W + 20}" height="{BASE + 60}" font-family="\'Schibsted Grotesk\',\'Segoe UI\',Arial,sans-serif">',
    f"<title>Skills listed per {LEVEL} {DOMAIN} ad</title>",
    f"<desc>{n} ads from {Path(sys.argv[1]).name}, drawn {date.today()} by docs/figures/skills_per_ad.py</desc>",
    f'<rect x="-10" width="{W + 20}" height="{BASE + 60}" fill="#fff"/>', *out, *labels, "</svg>", ""])
Path(__file__).with_suffix(".svg").write_text(svg, encoding="utf-8")
print(f"{n} ads, median {median:g}, average {mean:.1f}, bars {bins}")
print(f"Title check: {many} of {n} ads ({100 * many / n:.0f}%) list {MANY} or more skills")
