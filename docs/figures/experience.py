"""Draws docs/figures/experience.svg: minimum experience asked for in entry-level IT ads.

Run from the project root:  .venv\\Scripts\\python.exe docs/figures/experience.py
The three counts come from reading the ads (M3 in docs/AGENT_THESIS.md), so they are typed in here.
"""
from datetime import date
from pathlib import Path

# Change these after a recalculation
ADS = 46            # all ads in the sample
ONE_YEAR = 6        # ads asking for a minimum of 1 year
TWO_OR_MORE = 6     # ads asking for a minimum of 2 years or more

W, H, BAR, GAP = 920, 100, 600, 2
TEXT = "#111"
parts = [("No minimum year stated", ADS - ONE_YEAR - TWO_OR_MORE, "#a9afb8", TEXT),
         ("1 year", ONE_YEAR, "#7fb4f0", TEXT),
         ("2 years or more", TWO_OR_MORE, "#1f66bd", "#fff")]
total = round(100 * (ONE_YEAR + TWO_OR_MORE) / ADS)

out, left, key = [], 0, 0
for name, count, color, ink in parts:
    width = (BAR - 2 * GAP) * count / ADS
    out.append(f'<rect x="{left:.1f}" y="16" width="{width:.1f}" height="30" rx="4" fill="{color}"/>')
    if width > 45:
        out.append(f'<text x="{left + 10:.1f}" y="36" fill="{ink}" font-size="14" font-weight="600">{round(100 * count / ADS)}%</text>')
    out.append(f'<rect x="{key}" y="62" width="12" height="12" rx="3" fill="{color}"/>')
    out.append(f'<text x="{key + 20}" y="73" fill="{TEXT}" font-size="14">{name}</text>')
    left += width + GAP
    key += 48 + round(len(name) * 7.2)
out.append(f'<text x="640" y="69" fill="{TEXT}" font-size="64" font-weight="700" letter-spacing="-2">{total}%</text>')
out.append(f'<text x="786" y="42" fill="{TEXT}" font-size="16">ask for at least<tspan x="786" dy="21">one year</tspan></text>')

svg = "\n".join([
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 0 {W + 20} {H}" width="{W + 20}" height="{H}" font-family="\'Schibsted Grotesk\',\'Segoe UI\',Arial,sans-serif">',
    "<title>Minimum experience asked for in entry-level IT ads</title>",
    f"<desc>{ADS} ads, drawn {date.today()} by docs/figures/experience.py</desc>",
    f'<rect x="-10" width="{W + 20}" height="{H}" fill="#fff"/>', *out, "</svg>", ""])
Path(__file__).with_suffix(".svg").write_text(svg, encoding="utf-8")
print(f"{ONE_YEAR + TWO_OR_MORE} of {ADS} ads ({total}%) ask for at least one year")
