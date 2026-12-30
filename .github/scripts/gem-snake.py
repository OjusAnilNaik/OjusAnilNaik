#!/usr/bin/env python3
"""Replace contribution snake tiles with the six glowing pixel-art gems
and apply a glowing purple-blue progress bar.

Uses only the Python standard library so it runs directly in GitHub Actions
with zero extra dependencies.
"""
import base64
import os
import re

SNAKE_PATH = "profile/snake.svg"
GEMS_DIR = "assets/gems"
GEM_NAMES = ["purple", "blue", "red", "orange", "green", "yellow"]


def load_gem_b64():
    gems = {}
    for name in GEM_NAMES:
        path = os.path.join(GEMS_DIR, f"{name}.png")
        with open(path, "rb") as f:
            gems[name] = base64.b64encode(f.read()).decode("ascii")
    return gems


def transform(svg):
    if 'id="gem-purple"' in svg:
        print("profile/snake.svg already contains gem tiles; skipping.")
        return svg

    style_match = re.search(r"<style>(.*?)</style>", svg, re.S)
    if not style_match:
        raise ValueError("Could not find <style> block in profile/snake.svg")
    style_text = style_match.group(1)

    # Read total animation duration dynamically so it stays in sync as contributions grow
    dur_match = re.search(r"animation:none(?:\s+linear)?\s+([\d.]+m?s)", style_text)
    duration = dur_match.group(1) if dur_match else "22300ms"

    # Parse each active cell's eat timestamp from @keyframes c<id>{<eat>%...}
    eat_times = {}
    for m in re.finditer(
        r"@keyframes (c[0-9a-z]+)\{([\d.]+)%\{fill:var\(--c[1-4]\)\}", style_text
    ):
        eat_times[m.group(1)] = float(m.group(2))

    active_ids = sorted(eat_times.keys())

    # Determine full progress bar width dynamically from the .u rects
    bar_max_x = 0.0
    for m in re.finditer(r'<rect class="u u[0-3]"[^>]*>', svg):
        tag = m.group(0)
        x_m = re.search(r'x="([\d.]+)"', tag)
        w_m = re.search(r'width="([\d.]+)"', tag)
        if x_m and w_m:
            bar_max_x = max(bar_max_x, float(x_m.group(1)) + float(w_m.group(1)))
    if bar_max_x <= 0:
        bar_max_x = 848.6

    gem_b64 = load_gem_b64()
    gem_defs = [
        f'<image id="gem-{name}" width="12" height="12" '
        f'href="data:image/png;base64,{gem_b64[name]}"/>'
        for name in GEM_NAMES
    ]
    bar_defs = (
        f'<linearGradient id="neonBar" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{bar_max_x:.1f}" y2="0">'
        '<stop offset="0%" stop-color="#c44dff"/>'
        '<stop offset="35%" stop-color="#8b5cf6"/>'
        '<stop offset="70%" stop-color="#3b82f6"/>'
        '<stop offset="100%" stop-color="#00d4ff"/>'
        "</linearGradient>"
        f'<clipPath id="barClip"><rect x="0" y="145" width="{bar_max_x:.1f}" height="10" rx="5" ry="5"/></clipPath>'
        '<filter id="barGlow" x="-5%" y="-120%" width="110%" height="340%">'
        '<feGaussianBlur stdDeviation="2.2" result="blur"/>'
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        "</filter>"
    )
    defs_block = "<defs>" + bar_defs + "".join(gem_defs) + "</defs>"

    gem_keyframes = []
    gem_classes = []
    gem_uses = []

    cell_rect_pattern = re.compile(
        r'<rect class="c (c[0-9a-z]+)" x="([\d.]+)" y="([\d.]+)" rx="2" ry="2"/>'
    )

    def replace_cell(m):
        cid, x, y = m.group(1), float(m.group(2)), float(m.group(3))
        idx = active_ids.index(cid) if cid in active_ids else 0
        gem = GEM_NAMES[idx % len(GEM_NAMES)]
        eat = eat_times.get(cid, 50.0)
        fade_end = min(99.98, eat + 0.02)
        gem_keyframes.append(
            f"@keyframes g_{cid}{{0%,{eat:.2f}%{{opacity:1}}{fade_end:.2f}%,100%{{opacity:0}}}}"
        )
        gem_classes.append(f".g_{cid}{{animation:g_{cid} {duration} linear infinite}}")
        gem_uses.append(
            f'<use class="g_{cid}" href="#gem-{gem}" x="{x:.1f}" y="{y:.1f}"/>'
        )
        return f'<rect class="c" x="{x:g}" y="{y:g}" rx="2" ry="2"/>'

    new_svg = cell_rect_pattern.sub(replace_cell, svg)

    # Build continuous light-blue buffer bar keyframes that always stay >=4% ahead of discrete jumps
    events = []
    for m in re.finditer(
        r'<rect class="u (u[0-3])" height="[^"]+" width="([\d.]+)" x="([\d.]+)" y="[^"]+"/>', svg
    ):
        uid, w, x = m.group(1), float(m.group(2)), float(m.group(3))
        kf_m = re.search(rf"@keyframes {uid}\{{(.*?)\}}\.u\.{uid}", svg)
        if not kf_m:
            continue
        for sm in re.finditer(r"([\d.]+)%\{transform:scale\(([\d.]+),1\)\}", kf_m.group(1)):
            events.append((float(sm.group(1)), (x + w * float(sm.group(2))) / bar_max_x))

    jump_times = sorted(set(t for t, _ in events if t < 99.9))
    discrete_at = []
    max_so_far = 0.0
    for t in jump_times:
        vals = [f for tt, f in events if tt <= t]
        max_so_far = max(max_so_far, max(vals) if vals else 0.0)
        discrete_at.append((t, max_so_far))

    cont_keyframes = [(0.0, 0.0)]
    best_val = 0.0
    for i, (t, _) in enumerate(discrete_at):
        post_f = discrete_at[i + 1][1] if i + 1 < len(discrete_at) else 1.0
        best_val = max(best_val, min(1.0, post_f + 0.04))
        cont_keyframes.append((t, best_val))
    cont_keyframes.append((100.0, 1.0))

    kf_body = "".join(f"{t:.2f}%{{transform:scale({v:.3f},1)}}" for t, v in cont_keyframes)
    cont_css = (
        f"@keyframes u_cont{{{kf_body}}}"
        f".u-cont{{fill:#7dd3fc;fill-opacity:0.32;transform-origin:0 0;animation:u_cont {duration} linear infinite}}"
    )

    extra_css = (
        "".join(gem_keyframes)
        + "".join(gem_classes)
        + ".u.u0,.u.u1,.u.u2,.u.u3{fill:url(#neonBar)}"
        + cont_css
    )
    new_svg = new_svg.replace("</style>", extra_css + "</style>" + defs_block, 1)
    new_svg = new_svg.replace(
        '<rect class="s s0"', "".join(gem_uses) + '<rect class="s s0"', 1
    )

    # Wrap progress bar segments inside a rounded dark track + continuous light-blue bar + glowing discrete bar
    u_pattern = re.compile(r'((?:<rect class="u u[0-3]"[^>]*/>\s*)+)')

    def wrap_bar(m):
        rects = re.sub(r'height="12"', 'height="10"', m.group(1))
        rects = re.sub(r'y="144"', 'y="145"', rects)
        return (
            f'<rect x="0" y="145" width="{bar_max_x:.1f}" height="10" rx="5" ry="5" '
            'fill="#161b22" stroke="#30363d" stroke-width="1"/>'
            f'<g clip-path="url(#barClip)"><rect class="u-cont" x="0" y="145" width="{bar_max_x:.1f}" height="10"/></g>'
            f'<g filter="url(#barGlow)"><g clip-path="url(#barClip)">{rects}</g></g>'
        )

    new_svg = u_pattern.sub(wrap_bar, new_svg, count=1)
    print(f"Applied {len(gem_uses)} gem tiles (duration={duration}, bar_width={bar_max_x:.1f})")
    return new_svg


def main():
    with open(SNAKE_PATH, "r", encoding="utf-8") as f:
        svg = f.read()
    updated = transform(svg)
    with open(SNAKE_PATH, "w", encoding="utf-8") as f:
        f.write(updated)


if __name__ == "__main__":
    main()
