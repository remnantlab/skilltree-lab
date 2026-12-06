"""A preview picture of a tree: nodes coloured by tier, the start in white."""
from __future__ import annotations

import math

from .shapes import LOOKS, Tree

UNIT, PAD, R = 48, 40, 9


def colour(n, t: Tree, top: int) -> str:
    """The start in white; light blue near it, deep blue far out."""
    if n.id in t.starts:
        return "#e8e8ec"
    if n.tier < 0:      # loose: no way to a start yet
        return "#77777f"
    k = n.tier / top
    return f"rgb({int(140 - 100 * k)},{int(200 - 90 * k)},255)"


def mark(look: str, ratio, x: float, y: float, fill: str, tip: str) -> str:
    """The node's mark, its longer side R across from the middle."""
    sx, sy = R * ratio[0] / max(ratio), R * ratio[1] / max(ratio)
    sides = LOOKS.get(look, 0) if look in LOOKS else int(look)
    if not sides:
        return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{sx:.1f}" ry="{sy:.1f}" fill="{fill}"><title>{tip}</title></ellipse>'
    turn = -math.pi / 2 + (math.pi / sides if sides % 2 == 0 and look != "diamond" else 0)  # a corner up, or a flat top
    k = 1 / math.cos(math.pi / sides) if sides % 2 == 0 and look != "diamond" else 1         # flat sides reach R, as a circle does
    pts = " ".join(f"{x + sx * k * math.cos(turn + 2 * math.pi * i / sides):.1f},"
                   f"{y + sy * k * math.sin(turn + 2 * math.pi * i / sides):.1f}" for i in range(sides))
    return f'<polygon points="{pts}" fill="{fill}"><title>{tip}</title></polygon>'


def render(t: Tree) -> str:
    xs = [n.x for n in t.nodes]
    ys = [n.y for n in t.nodes]
    x0, y0 = min(xs), min(ys)
    w = (max(xs) - x0) * UNIT + 2 * PAD
    h = (max(ys) - y0) * UNIT + 2 * PAD
    top = max(n.tier for n in t.nodes) or 1
    pos = {n.id: ((n.x - x0) * UNIT + PAD, (n.y - y0) * UNIT + PAD) for n in t.nodes}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" '
           f'width="{w:.0f}" height="{h:.0f}"><rect width="100%" height="100%" fill="#0c0c0e"/>']
    for a, b in t.edges:
        (ax, ay), (bx, by) = pos[a], pos[b]
        out.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" '
                   f'stroke="#55555f" stroke-width="3"/>')
    extra: dict[int, list[str]] = {}                # nodes a join reaches, and from where
    seen: set[int] = set()
    for a, b in t.edges:
        if b in seen:
            extra.setdefault(b, []).append(t.nodes[a].label)
        seen.add(b)
    for n in t.nodes:
        x, y = pos[n.id]
        out.append(mark(n.look, n.ratio, x, y, colour(n, t, top), f"#{n.id} tier {n.tier}"))
        text = n.label + (f" (+{', '.join(extra[n.id])})" if n.id in extra and len(extra[n.id]) < 3 else "")
        out.append(f'<text x="{x + R + 2:.1f}" y="{y - R:.1f}" font-size="11" font-family="sans-serif" '
                   f'fill="#c8c8d0">{text}</text>')
    out.append("</svg>")
    return "\n".join(out)
