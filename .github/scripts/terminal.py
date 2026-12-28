#!/usr/bin/env python3
"""Draw the About Me terminal. The photo is embedded only if SHOW_PHOTO=true."""
import json
import os
import sys
import textwrap
from html import escape

OUT = sys.argv[1] if len(sys.argv) > 1 else "out/terminal.svg"
PURPLE, BLUE = "#c44dff", "#00d4ff"

with open(".github/scripts/about.json", encoding="utf-8") as f:
    about = json.load(f)

show = os.getenv("SHOW_PHOTO", "").lower() == "true"
photo = "".join(os.getenv("PHOTO_B64", "").split())
if show and not photo:
    raise SystemExit("SHOW_PHOTO is on but the PHOTO_B64 secret is empty.")

# (text parts, gap before) for every terminal row
rows = [([(f"{about['user']}@github:~$ ", PURPLE), ("cat about_me.txt", BLUE)], 0)]
for key, value in about["lines"]:
    wrapped = textwrap.wrap(value, 36) or [""]
    rows.append(([(f"{key}:", PURPLE)], 12))
    rows += [([("  " + part, BLUE)], 0) for part in wrapped]
rows.append(([(f"{about['user']}@github:~$ ", PURPLE), ("\u2588", BLUE)], 12))

y, delay, body = 82, 0.3, []
for i, (parts, gap) in enumerate(rows):
    y += gap
    length = sum(len(text) for text, _ in parts)
    seconds = max(0.15, length * 0.025)
    spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in parts)
    body.append(
        f'<clipPath id="r{i}"><rect x="24" y="{y - 18}" height="25" width="0">'
        f'<animate attributeName="width" from="0" to="540" begin="{delay:.2f}s" '
        f'dur="{seconds * 540 / (length * 9.6 + 1):.2f}s" fill="freeze"/></rect></clipPath>'
        f'<text x="28" y="{y}" clip-path="url(#r{i})" xml:space="preserve">{spans}</text>'
    )
    delay += seconds
    y += 24
height = max(y + 8, 420)

cx, cy, r = 705, height / 2 + 22, 140
if show:
    picture = (
        f'<clipPath id="face"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
        f'<image x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" clip-path="url(#face)" '
        f'preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{photo}"/>'
    )
else:
    # A separate 14x14 image: the real photo is never written to the file
    with open(".github/scripts/blurred-face.b64", encoding="utf-8") as f:
        blurred = f.read().strip()
    picture = (
        f'<clipPath id="face"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
        '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9"/></filter>'
        f'<g clip-path="url(#face)"><image x="{cx - r - 20}" y="{cy - r - 20}" width="{2 * r + 40}" height="{2 * r + 40}" '
        f'filter="url(#soft)" href="data:image/jpeg;base64,{blurred}"/></g>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{PURPLE}" stroke-width="2"/>'
    )
    lines = textwrap.wrap(about.get("hidden_message", "My face is on a coffee break \u2615"), 22)
    box = len(lines) * 24 + 16
    picture += f'<rect x="{cx - 125}" y="{cy - box / 2}" width="250" height="{box}" rx="10" fill="#0d1117" opacity="0.85"/>'
    picture += "".join(
        f'<text x="{cx}" y="{cy + 6 + (n - (len(lines) - 1) / 2) * 24}" text-anchor="middle" fill="{BLUE}">{escape(line)}</text>'
        for n, line in enumerate(lines)
    )

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}" width="880" height="{height}">'
    "<style>text{font:16px 'Fira Code',Consolas,Menlo,monospace}</style>"
    f'<rect x="1" y="1" width="878" height="{height - 2}" rx="12" fill="#0d1117" stroke="{PURPLE}" stroke-width="2"/>'
    f'<path d="M1 44H879" stroke="#30363d"/>'
    '<circle cx="26" cy="23" r="7" fill="#ff5f56"/><circle cx="50" cy="23" r="7" fill="#ffbd2e"/>'
    '<circle cx="74" cy="23" r="7" fill="#27c93f"/>'
    f'<text x="440" y="28" text-anchor="middle" fill="{BLUE}">about_me \u2014 zsh</text>'
    f'{"".join(body)}{picture}</svg>'
)
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print("Terminal written. Photo shown:", show)
