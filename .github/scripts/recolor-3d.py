#!/usr/bin/env python3
"""Recolor the 3D graph, loop the bar growth and make the pie 3D.

PALETTE=reference  teal -> cherry (matches your screenshot)
PALETTE=neon       neon purple -> neon blue
"""
import os
import re

SVG = "profile-3d-contrib/profile-night-rainbow.svg"
PALETTES = {
    "reference": ["00f5d4", "40ffe4", "00d2b9", "ff0055", "cc0044", "78002d"],
    "neon": ["bc13fe", "d65cff", "8a2be2", "1f51ff", "00d4ff", "2979ff"],
}
LEVELS = [0.30, 0.45, 0.62, 0.80, 1.0]  # quiet day -> busy day
FACES = {"top": 1.0, "left": 0.82, "right": 0.65}  # fake 3D lighting


def keyframes(match, colors):
    level, face = int(match[1]), match[2]
    k = LEVELS[level] * FACES[face]
    steps = []
    for i in range(7):  # the 7th stop repeats the 1st for a seamless loop
        hex_color = colors[i % 6]
        r, g, b = (int(int(hex_color[j:j + 2], 16) * k) for j in (0, 2, 4))
        steps.append(f"{i * 100 / 6:.2f}%{{fill:rgb({r},{g},{b})}}")
    return f"@keyframes rb-l{level}-{face}{{{''.join(steps)}}}"


colors = PALETTES[os.getenv("PALETTE", "reference")]
with open(SVG, encoding="utf-8") as f:
    svg = f.read()
svg, count = re.subn(
    r"@keyframes rb-l([0-4])-(top|left|right)\{(?:[\d.]+%\{fill:[^}]*\})+\}",
    lambda m: keyframes(m, colors),
    svg,
)
if count != 15:
    raise SystemExit(f"Expected 15 animations, found {count}. The SVG format changed.")


def loop_growth(svg):
    """Rise from the base for 3s, hold for 7s, then repeat."""
    def loop(m):
        start, end = m[3].split(";")
        return (f'<{m[1]} attributeName="{m[2]}"{m[4] or ""} values="{start};{end};{end}" '
                'keyTimes="0;0.3;1" dur="10s" repeatCount="indefinite"')

    svg, n = re.subn(
        r'<(animate|animateTransform) attributeName="(transform|height)"( type="translate")? '
        r'values="([^";]+;[^";]+)" dur="3s" repeatCount="1"',
        lambda m: loop({1: m[1], 2: m[2], 3: m[4], 4: m[3]}), svg)
    if not n:
        print("Warning: no growth animations found")
    return svg


def rescale(svg, tallest=160, min_peak=5):
    """Scale bars so the busiest day of the year reaches `tallest` pixels.

    Run this before loop_growth(). `min_peak` stops a single contribution
    from filling the whole height in a very quiet year.
    """
    bar = re.compile(
        r'<g transform="translate\([^)]*\)"><animateTransform [^>]*?'
        r'values="[\d.-]+ ([\d.-]+);[\d.-]+ ([\d.-]+)".*?</g>', re.S)

    def height(m):  # pixel height the generator gave this bar
        return float(m[1]) - float(m[2]) + 3

    def count(h):  # undo the generator's log10(count / 20 + 1) * 144 + 3
        return 20 * (10 ** ((h - 3) / 144) - 1)

    peak = max([count(height(m)) for m in bar.finditer(svg)] + [min_peak])

    def resize(m):
        old = height(m)
        new = 3 + (tallest - 3) * count(old) / peak
        base = float(m[1]) + 3
        block = m[0].replace(f" {m[2]}", f" {base - new:.2f}")

        def side(v):
            return f'{float(v) * new / old:.2f}'

        block = re.sub(r'(height=")([\d.]+)(?=" transform="[^"]*" class="rb-l\d-(?:left|right))',
                       lambda a: a[1] + side(a[2]), block)
        return re.sub(r'(attributeName="height" values="[\d.]+;)([\d.]+)',
                      lambda a: a[1] + side(a[2]), block)

    return bar.sub(resize, svg)


def darken(style, k):
    hex_match = re.search(r"#([0-9a-fA-F]{6})", style)
    if hex_match:
        rgb = [int(hex_match[1][i:i + 2], 16) for i in (0, 2, 4)]
    else:
        rgb = [int(v) for v in re.search(r"rgb\((\d+), *(\d+), *(\d+)", style).groups()]
    return "fill:rgb({},{},{})".format(*(int(v * k) for v in rgb))


def pie_3d(svg, depth=30, tilt=0.62):
    """Tilt the language donut and stack darker copies below it."""
    block = re.search(
        r'<g transform="translate\((130), (130)\)">((?:<path [^>]*style="fill:[^>]*>.*?</path>)+)</g>',
        svg, re.S)
    if not block:
        print("Warning: pie chart not found, left flat")
        return svg
    slices = re.findall(r'<path d="([^"]+)" style="([^"]+)"', block[3])
    layers = "".join(
        f'<g transform="translate(0,{y})">' + "".join(
            f'<path d="{d}" style="{darken(style, 0.4 + 0.25 * (1 - y / depth))}"/>'
            for d, style in slices) + "</g>"
        for y in range(depth, 0, -2))
    new = (f'<g transform="translate({block[1]}, {block[2]}) scale(1, {tilt})">'
           f'{layers}{block[3]}</g>')
    return svg[:block.start()] + new + svg[block.end():]


svg = pie_3d(loop_growth(rescale(svg)))
with open(SVG, "w", encoding="utf-8") as f:
    f.write(svg)
print("Recolored", SVG)
