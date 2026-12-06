"""A preview picture of a tree: nodes coloured by tier, the start in white."""
from __future__ import annotations

from .shapes import Tree

UNIT, PAD, R = 48, 40, 9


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
        if n.id in t.starts:
            fill = "#e8e8ec"
        else:  # light blue near the start, deep blue far out
            k = n.tier / top
            fill = f"rgb({int(140 - 100 * k)},{int(200 - 90 * k)},255)"
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" fill="{fill}"><title>#{n.id} tier {n.tier}</title></circle>')
        text = n.label + (f" (+{', '.join(extra[n.id])})" if n.id in extra and len(extra[n.id]) < 3 else "")
        out.append(f'<text x="{x + R + 2:.1f}" y="{y - R:.1f}" font-size="11" font-family="sans-serif" '
                   f'fill="#c8c8d0">{text}</text>')
    out.append("</svg>")
    return "\n".join(out)
