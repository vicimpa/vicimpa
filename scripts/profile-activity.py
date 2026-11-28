"""Update the profile's activity chart from the upstream-generated calendar."""
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

target = Path("assets/profile")
source = Path("dist")
names = ("bomberman-contribution-graph.svg", "bomberman-contribution-graph-dark.svg")
colors = {"#161b22": 0, "#0e4429": 1, "#006d32": 2, "#26a641": 3, "#39d353": 4}
for name in names:
    root = ET.parse(source / name).getroot()
    if not root.tag.endswith("}svg"):
        raise ValueError(f"Invalid SVG: {name}")
root = ET.parse(source / names[1]).getroot()
cells = {}
for el in root.iter():
    m = re.fullmatch(r"c-(\d+)-(\d+)", el.get("id", ""))
    if m and el.tag.endswith("}rect"):
        x, y = map(int, m.groups())
        color = el.get("fill", "").lower()
        if color not in colors or (x, y) in cells:
            raise ValueError("Unexpected calendar format")
        cells[x, y] = colors[color]
if not 350 <= len(cells) <= 378 or not all(0 <= y <= 6 for x, y in cells):
    raise ValueError("Unexpected contribution calendar size")
weeks = [sum(v > 0 for (x, y), v in cells.items() if x == i)
         for i in range(max(x for x, y in cells) + 1)]
if not 50 <= len(weeks) <= 54:
    raise ValueError("Unexpected week count")
date = datetime.now(timezone.utc).date()
for dark in (True, False):
    bg, border, fg, muted, green = (
        ("#0d1117", "#30363d", "#e6edf3", "#8b949e", "#3fb950")
        if dark else ("#ffffff", "#d0d7de", "#24292f", "#57606a", "#1a7f37"))
    def x(i): return 50 + i * 805 / (len(weeks) - 1)
    def y(n): return 161 - n * 15
    line = " ".join(f"{'M' if i == 0 else 'L'}{x(i):.2f} {y(n)}" for i, n in enumerate(weeks))
    area = line + " L855 161 L50 161 Z"
    grid = "".join(f'<line x1="50" y1="{y(n)}" x2="855" y2="{y(n)}" stroke="{border}" opacity=".65"/><text x="37" y="{y(n)+4}" fill="{muted}" font-size="11" text-anchor="end">{n}</text>' for n in (0, 2, 4, 6))
    dots = "".join(f'<circle cx="{x(i):.2f}" cy="{y(n)}" r="2" fill="{green}"/>' for i, n in enumerate(weeks))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="896" height="209" viewBox="0 0 896 209" role="img" aria-labelledby="t d">
<title id="t">Coding activity · active days per week</title><desc id="d">Weekly active days from the contribution calendar: {", ".join(map(str,weeks))}.</desc>
<rect x="1" y="1" width="894" height="207" rx="8" fill="{bg}" stroke="{border}"/>
<g font-family="system-ui,Arial,sans-serif"><text x="24" y="30" fill="{fg}" font-size="16" font-weight="600">Coding activity</text><text x="872" y="30" fill="{muted}" font-size="12" text-anchor="end">Active days per week · past year</text>
{grid}<path d="{area}" fill="{green}" opacity=".12"/><path d="{line}" fill="none" stroke="{green}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>{dots}
<text x="50" y="185" fill="{muted}" font-size="11">Earlier</text><text x="855" y="185" fill="{muted}" font-size="11" text-anchor="end">Recent</text><text x="448" y="185" fill="{muted}" font-size="11" text-anchor="middle">{sum(weeks)} active days · {date.isoformat()}</text></g></svg>
'''
    ET.fromstring(svg)
    (target / ("activity-dark.svg" if dark else "activity-light.svg")).write_text(svg, encoding="utf-8")
for name in names:
    shutil.copyfile(source / name, target / name)
for path, pattern, replacement in (
    ("README.md", r"Snapshot: \d{4}-\d{2}-\d{2}", "Snapshot: " + date.isoformat()),
    ("README.ru.md", r"Снимок от \d{2}\.\d{2}\.\d{4}", "Снимок от " + date.strftime("%d.%m.%Y")),
):
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    new, count = re.subn(pattern, replacement, text)
    if count != 1:
        raise ValueError(f"Expected one snapshot label in {path}")
    p.write_text(new, encoding="utf-8")
