#!/usr/bin/env python3
"""Put each section's heading and content inside one bordered SVG card."""
import base64
import os
import re
import urllib.request

# Edit your tech stack here (icon names from skillicons.dev)
ICONS = "python,js,ts,html,css,react,nodejs,mongodb,postgres,git,github,vscode,linux,java,cpp,c,mysql,ubuntu"
ICON_URL = f"https://skillicons.dev/icons?i={ICONS}&theme=dark&perline=6"
PURPLE, BLUE = "#c44dff", "#00d4ff"


def read(path):
    with open(path, "rb") as f:
        return f.read()


def icons():
    request = urllib.request.Request(ICON_URL, headers={"User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def ratio(svg):
    """Height divided by width, taken from the root <svg> tag."""
    tag = re.search(rb"<svg\b[^>]*>", svg)[0].decode()
    box = re.search(r"""viewBox=["']([^"']+)["']""", tag)
    if box:
        _, _, w, h = map(float, box[1].replace(",", " ").split())
    else:
        w, h = (float(re.search(rf"""\s{n}=["']([\d.]+)""", tag)[1]) for n in ("width", "height"))
    return h / w


def inline(svg, x, y, w, h):
    """Nest the SVG's own markup, which keeps its animation running."""
    text = svg.decode()
    root = re.search(r"<svg\b[^>]*>", text)
    view = re.search(r'viewBox="[^"]+"', root[0])[0]
    return (f'<svg x="{x:.0f}" y="{y:.0f}" width="{w}" height="{h:.0f}" {view}>'
            + text[root.end():])


def card(name, title, rows, animated=False):
    """rows: a list of rows, each a list of (svg bytes, width in pixels)."""
    y, images = 62, []
    for row in rows:
        x = (880 - sum(w for _, w in row) - 16 * (len(row) - 1)) / 2
        tallest = 0
        for svg, w in row:
            h = w * ratio(svg)
            data = base64.b64encode(svg).decode()
            images.append(
                inline(svg, x, y, w, h) if animated else
                f'<image x="{x:.0f}" y="{y:.0f}" width="{w}" height="{h:.0f}" '
                f'href="data:image/svg+xml;base64,{data}"/>'
            )
            x += w + 16
            tallest = max(tallest, h)
        y += tallest + 16
    height = y + 4
    with open(f"cards/{name}.svg", "w", encoding="utf-8") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height:.0f}" width="880" height="{height:.0f}">'
            f'<rect x="1" y="1" width="878" height="{height - 2:.0f}" rx="14" fill="#0d1117" stroke="{PURPLE}" stroke-width="2"/>'
            f'<text x="440" y="40" text-anchor="middle" font-family="Segoe UI,Ubuntu,Arial,sans-serif" '
            f'font-size="24" font-weight="700" fill="{BLUE}">{title}</text>{"".join(images)}</svg>'
        )
    print("Wrote", name)


os.makedirs("cards", exist_ok=True)
failed = []
for name, title, layout in [
    ("stack", "Tech Stack", lambda: [[(icons(), 420)]]),
    ("graph", "3D Contributions", lambda: [[(read("profile-3d-contrib/profile-night-rainbow.svg"), 840)]]),
    ("stats", "GitHub Stats", lambda: [
        [(read("profile/stats.svg"), 410), (read("profile/streak.svg"), 410)],
        [(read("profile/top-langs.svg"), 410)],
    ]),
    ("snake", "Contribution Snake", lambda: [[(read("profile/snake.svg"), 840)]]),
]:
    try:
        card(name, title, layout(), animated=name in ("graph", "snake"))
    except Exception as error:  # keep building the other cards
        failed.append(name)
        print(f"Could not build {name}: {error}")
if failed:
    raise SystemExit(f"Failed cards: {', '.join(failed)}")
