"""Skill tree shapes: each one lays out nodes and the edges between them.

A shape is a function (params, rng) -> Tree. Every count is a parameter; the
defaults make a small tree. Coordinates are abstract units (about one node
apart); the preview scales them. Tiers are worked out afterwards for every
shape the same way: steps from the start node.
"""
from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass, field


@dataclass
class Node:
    id: int
    x: float
    y: float
    tier: int = 0
    label: str = ""   # a1, b3...: fixed by the shape, not by joins, so joins can be named by it


@dataclass
class Tree:
    shape: str
    nodes: list[Node] = field(default_factory=list)
    edges: list[tuple[int, int]] = field(default_factory=list)
    starts: list[int] = field(default_factory=lambda: [0])   # where a player may begin; tier 0
    warnings: list[str] = field(default_factory=list)

    def add(self, x: float, y: float, parent: int | None = None) -> int:
        n = Node(len(self.nodes), x, y)
        self.nodes.append(n)
        if parent is not None:
            self.edges.append((parent, n.id))
        return n.id

    def link(self, a: int, b: int) -> None:
        self.edges.append((a, b))

    def set_tiers(self) -> None:
        """Tier = steps from the nearest start."""
        near: dict[int, list[int]] = {n.id: [] for n in self.nodes}
        for a, b in self.edges:
            near[a].append(b)
            near[b].append(a)
        seen, todo = {s: 0 for s in self.starts}, deque(self.starts)
        while todo:
            a = todo.popleft()
            for b in near[a]:
                if b not in seen:
                    seen[b] = seen[a] + 1
                    todo.append(b)
        if len(seen) != len(self.nodes):
            raise ValueError(f"{self.shape}: {len(self.nodes) - len(seen)} node(s) not reachable from a start")
        for n in self.nodes:
            n.tier = seen[n.id]


def _range(v) -> tuple[int, int]:
    """A count given as 3, [3] or [1, 3]."""
    return (v, v) if isinstance(v, int) else (int(v[0]), int(v[-1]))


def _span(v) -> tuple[float, float]:
    """A size given as 0.8 or [0.4, 1.0]."""
    return (v, v) if isinstance(v, (int, float)) else (float(v[0]), float(v[-1]))


def _coin(v, rng: random.Random) -> bool:
    """true, false, or a chance such as 0.2."""
    return v is True or (not isinstance(v, bool) and bool(v) and rng.random() < v)


def _fan_angles(n: int, fan: float) -> list[float]:
    """n directions spread over `fan` degrees around straight down (360: all the way round)."""
    if fan >= 360:
        return [math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
    half = math.radians(fan) / 2
    return [math.pi / 2 + (-half + 2 * half * i / (n - 1) if n > 1 else 0.0) for i in range(n)]


def _per_tier(v, tiers: int) -> list[tuple[int, int]]:
    """children = 2, [1, 3], or one of those per tier: [[2, 3], 2, [1, 2]] (the last repeats)."""
    if isinstance(v, list) and v and not (len(v) == 2 and all(isinstance(x, int) for x in v)):
        out = [_range(x) for x in v]
        return (out + [out[-1]] * tiers)[:tiers]
    return [_range(v)] * tiers


def branch(p: dict, rng: random.Random) -> Tree:
    """Diablo-style tree on a grid: rows that split, never join, and can end in one capstone."""
    tiers, width = p.get("tiers", 4), p.get("max_width", 8)
    widths = p.get("widths")                       # optional: nodes in each row by hand, e.g. [2, 3, 3, 2]
    capstone = _coin(p.get("capstone", False), rng)  # one last node every node of the last row leads to
    sx, sy = p.get("spacing_x", 1.0), p.get("spacing_y", 1.0)
    per_tier = _per_tier(p.get("children", [1, 3]), tiers)
    if p.get("arms"):                              # lines out of the first node; the first tier of children
        per_tier[0] = (p.get("arms"), p.get("arms"))
    t = Tree("branch")
    row = [t.add(0, 0)]
    kids: dict[int, list[int]] = {}               # own children of each node, left to right
    for depth in range(1, (len(widths) if widths else tiers) + 1):
        if widths:                                 # fixed sizes: each node hangs off the parent at the same share across
            n = widths[depth - 1]
            parents = [row[min(len(row) - 1, i * len(row) // n)] for i in range(n)]
        else:
            lo, hi = per_tier[depth - 1]
            parents, room = [], width
            for i, parent in enumerate(row):
                left = len(row) - i - 1            # keep one child for each parent still to come
                k = max(1, min(rng.randint(lo, hi), room - left))
                parents += [parent] * k
                room -= k
            n = len(parents)
        nxt = []
        for parent in parents:
            nid = t.add(0, depth * sy, parent)
            kids.setdefault(parent, []).append(nid)
            nxt.append(nid)
        row = nxt
    # each node sits over its own children, so a lone child hangs straight down; leaves get one slot each
    slot = 0

    def place(a: int) -> None:
        nonlocal slot
        if a in kids:
            for c in kids[a]:
                place(c)
            t.nodes[a].x = (t.nodes[kids[a][0]].x + t.nodes[kids[a][-1]].x) / 2
        else:
            t.nodes[a].x, slot = slot * sx, slot + 1

    place(0)
    mid = t.nodes[0].x                             # read once: the loop moves node 0 first
    for nd in t.nodes:
        nd.x -= mid
    fan = p.get("fan", 0)                          # 0: straight down; else degrees spread around the first node
    if fan:
        if capstone:
            raise ValueError("branch: capstone needs fan = 0")
        lo = min(nd.x for nd in t.nodes)
        width = max(nd.x for nd in t.nodes) - lo
        span = 2 * math.pi if fan >= 360 else math.radians(fan)
        slots = width + sx if fan >= 360 else max(width, sx)   # all the way round leaves one slot free
        per = span * sx / slots                     # angle between neighbouring leaves
        k = max(sy, 0.9 * sx / per)                 # rings far enough out that neighbours keep apart
        for nd in t.nodes:
            a = math.pi / 2 + ((nd.x - lo) / slots * span if fan >= 360 else ((nd.x - lo) / slots - 0.5) * span)
            r = nd.y / sy * k
            nd.x, nd.y = r * math.cos(a), r * math.sin(a)
    if capstone:
        cap = t.add(0, (len(widths) if widths else tiers) * sy + sy)
        for nid in row:
            t.link(nid, cap)
    return t


def zigzag(p: dict, rng: random.Random) -> Tree:
    """Chains that swing left and right as they go down; several can run side by side, never joined."""
    length, lanes = p.get("length", 8), p.get("arms", 1)
    swing, step = _span(p.get("swing", [0.4, 1.0])), _span(p.get("step", [0.8, 1.2]))
    twigs = p.get("twigs", 0.0)                     # chance a bend grows a small cluster on its outer side
    leaves = _range(p.get("twig_leaves", [2, 3]))   # nodes fanning out at the end of a twig
    stem = _range(p.get("twig_stem", [0, 1]))       # nodes between the bend and that fan
    reach = stem[1] * 0.9 + 0.8 if twigs else 0.0
    gap = p.get("lane_gap", 2 * (swing[1] + reach) + 1.2)   # wider than two full swings, so lanes never touch
    fan = p.get("fan", 0)                           # 0: lanes side by side; else degrees they spread around 0
    t = Tree("zigzag")
    if fan:
        dirs = _fan_angles(lanes, fan)
        apart = min(abs(b - a) for a, b in zip(dirs, dirs[1:] + [dirs[0] + 2 * math.pi])) if lanes > 1 else 1.0
        bare = p.get("lane_gap", 2 * swing[1] + 0.6)   # twigs wait until there is room, so arms start close
        r0 = max(1.0, bare / apart)

        def room(v: float) -> bool:
            return lanes == 1 or (v + r0) * apart >= gap

        def at(lane: int, u: float, v: float) -> tuple[float, float]:
            d = dirs[lane]
            return (v + r0) * math.cos(d) - u * math.sin(d), (v + r0) * math.sin(d) + u * math.cos(d)
        start = t.add(0.0, 0.0)
    else:
        def at(lane: int, u: float, v: float) -> tuple[float, float]:
            return lane * gap + u, v
        start = t.add((lanes - 1) * gap / 2, -1.0)
    for lane in range(lanes):
        prev, v, side, last = start, 0.0, rng.choice((-1, 1)), -9
        for i in range(rng.randint(*_range(length))):
            u = side * rng.uniform(*swing)
            prev = t.add(*at(lane, u, v), prev)
            if twigs and i > 0 and i - last > 2 and (not fan or room(v)) and rng.random() < twigs:   # never two twigs close on one side
                last, cu, base = i, u, prev
                for _ in range(rng.randint(*stem)):
                    cu += side * 0.9
                    base = t.add(*at(lane, cu, v), base)
                k = rng.randint(*leaves)
                for n in range(k):
                    f = math.radians(-50 + 100 * n / (k - 1)) if k > 1 else 0.0
                    t.add(*at(lane, cu + side * 0.8 * math.cos(f), v + 0.8 * math.sin(f)), base)
            v += rng.uniform(*step)
            side = -side
    return t


def spine(p: dict, rng: random.Random) -> Tree:
    """A straight trunk with side branches beside the node they grow from; the trunk spreads to make room."""
    length, count = p.get("length", 8), p.get("branches", 3)
    lo, hi = _range(p.get("branch_length", [1, 3]))
    plo, phi = _range(p.get("per_node", 1))          # branches on one trunk node
    clo, chi = _range(p.get("branch_children", 1))   # 1: a plain line; 2+: the branch forks
    sides = {"left": [-1], "right": [1]}.get(p.get("sides", "both"), [-1, 1])
    step, out = p.get("step", 1.0), p.get("branch_step", 1.0)   # least trunk spacing; sideways per branch node
    row = p.get("branch_row", 0.7)                   # vertical room one branch tip takes
    capstone = _coin(p.get("capstone", False), rng)  # one last node below the trunk

    def grow(left: int) -> list:
        """A branch as nested lists: each node is the list of its children."""
        return [] if left <= 0 else [grow(left - 1) for _ in range(rng.randint(clo, chi))]

    def leaves(sub: list) -> int:
        return max(1, sum(leaves(c) for c in sub))

    # decide every branch first, so each trunk node's band can be as tall as what hangs off it
    hangs: dict[int, list[tuple[int, list]]] = {}
    k = 0
    for at in sorted(rng.sample(range(1, length), min(count, length - 1))):
        for _ in range(rng.randint(plo, phi)):
            hangs.setdefault(at, []).append((sides[k % len(sides)], [grow(rng.randint(lo, hi) - 1)]))
            k += 1
    need = [max([sum(leaves(b) * row for s, b in hangs.get(i, []) if s == side) for side in (-1, 1)] + [step])
            for i in range(length)]

    t = Tree("spine")
    trunk, y = [], 0.0
    for i in range(length):
        if i:
            y += (need[i - 1] + need[i]) / 2           # half of each neighbouring band
        trunk.append(t.add(0, y, trunk[-1] if trunk else None))

    def place(sub: list, parent: int, side: int, depth: int, top: float) -> None:
        """Each node sits in the middle of the rows its leaves take, so nothing overlaps."""
        for c in sub:
            h = leaves(c) * row
            nid = t.add(side * depth * out, top + h / 2 - row / 2, parent)
            place(c, nid, side, depth + 1, top)
            top += h

    for at, items in hangs.items():
        for side in (-1, 1):
            mine = [b for s, b in items if s == side]
            top = t.nodes[trunk[at]].y - (sum(leaves(b) for b in mine) * row - row) / 2
            for b in mine:
                place(b, trunk[at], side, 1, top)
                top += leaves(b) * row
    if capstone:
        t.add(0, y + max(step, need[-1]), trunk[-1])
    return t


def grid(p: dict, rng: random.Random) -> Tree:
    """Diablo II-style: skills on a sparse grid, prerequisites mostly straight down, several starts."""
    cols, rows = p.get("columns", 3), p.get("rows", 6)
    per_row = _range(p.get("per_row", [1, 2]))    # skills in one row
    capstone = _coin(p.get("capstone", False), rng)
    sx, sy = p.get("spacing_x", 1.5), p.get("spacing_y", 1.0)
    t = Tree("grid", starts=[])
    cell: dict[tuple[int, int], int] = {}
    used = [0] * cols
    for r in range(rows):
        picked, free = [], list(range(cols))
        for _ in range(min(cols, rng.randint(*per_row))):  # emptier columns are likelier, so no column runs dry
            c = rng.choices(free, [1 / (1 + used[c]) ** 2 for c in free])[0]
            free.remove(c)
            picked.append(c)
            used[c] += 1
        picked.sort()
        for c in picked:
            nid = t.add((c - (cols - 1) / 2) * sx, r * sy)
            cell[r, c] = nid
            above = [rr for rr in range(r - 1, -1, -1) if (rr, c) in cell]
            if above:                              # straight down from the nearest skill in the column
                t.link(cell[above[0], c], nid)
            for side in (-1, 1) if not above else ():  # else a diagonal from the row just above, never crossing
                src = (r - 1, c + side)
                crossing = (r - 1, c) in cell and (r, c + side) in cell and \
                    (cell[r - 1, c], cell[r, c + side]) in t.edges
                if src in cell and not crossing:
                    t.link(cell[src], nid)
                    break
            if not any(e[1] == nid for e in t.edges):
                t.starts.append(nid)               # nothing above: a skill open from the start
    if capstone:
        cap = t.add(0, rows * sy)
        last = max(r for r, _ in cell)
        for (r, c), nid in cell.items():
            if r == last:
                t.link(nid, cap)
    return t


def constellation(p: dict, rng: random.Random) -> Tree:
    """Star figures scattered over the sky, each a wandering chain from its own first star."""
    groups = p.get("arms", 5)
    lo, hi = _range(p.get("stars", [4, 7]))         # stars in one figure
    fork = p.get("fork", 0.3)                       # chance a star starts a short side chain
    bend = p.get("bend", 60)                        # most degrees a chain turns at one star
    room = p.get("room", 5.0)                       # sky each figure gets
    gap = p.get("star_gap", 1.0)                    # distance between linked stars
    fan = p.get("fan", 0)                           # 0: figures scattered; else around one first star, 0
    t = Tree("constellation", starts=[])
    side = room * math.ceil(math.sqrt(groups))
    if fan:
        hub = t.add(0.0, 0.0)
        t.starts.append(hub)
        dirs = _fan_angles(groups, fan)
        span = 2 * math.pi if fan >= 360 else math.radians(fan)
        out = max(2 * gap, 0.5 * room * groups / span)  # figures only move outward, so they start close

    def free(x: float, y: float, d: float) -> bool:
        return all((n.x - x) ** 2 + (n.y - y) ** 2 >= d * d for n in t.nodes)

    for g in range(groups):
        if fan:                                     # each figure starts out along its own direction from 0
            head = t.add(out * math.cos(dirs[g]), out * math.sin(dirs[g]), hub)
            chains = [(head, dirs[g], rng.randint(lo, hi) - 1)]
        else:
            for _ in range(200):                    # a first star well away from every other star
                x, y = rng.uniform(0, side), rng.uniform(0, side)
                if free(x, y, room * 0.6):
                    break
            head = t.add(x, y)
            t.starts.append(head)
            chains = [(head, rng.uniform(0, 2 * math.pi), rng.randint(lo, hi) - 1)]
        while chains:
            prev, ang, left = chains.pop()
            while left > 0:
                for _ in range(12):                 # a few tries at a spot that is not on another star
                    na = ang + math.radians(rng.uniform(-bend, bend))
                    nx = t.nodes[prev].x + gap * math.cos(na)
                    ny = t.nodes[prev].y + gap * math.sin(na)
                    away = not fan or math.hypot(nx, ny) > math.hypot(t.nodes[prev].x, t.nodes[prev].y)
                    if away and free(nx, ny, 0.75 * gap):   # around 0, figures only move outward
                        break
                else:
                    break                           # boxed in: the chain ends here
                prev, ang, left = t.add(nx, ny, prev), na, left - 1
                if left > 1 and rng.random() < fork:
                    chains.append((prev, ang + math.radians(rng.choice([-70, 70])), rng.randint(1, left - 1)))
                    left -= 1
    return t


def ring(p: dict, rng: random.Random) -> Tree:
    """A hub with arms fanning out like wedges, and bridges filling the gaps between neighbouring arms."""
    arms = p.get("arms", 5)
    arm_tiers = p.get("arm_tiers", [3, 6, 6, 9, 9, 9])     # nodes across an arm, tier by tier
    bridge_tiers = p.get("bridge_tiers", [1, 1, 2, 3])     # nodes across a bridge, tier by tier ([] for none)
    hang = min(p.get("bridge_from", 2), len(arm_tiers))    # the arm tier a bridge starts beside
    spread = p.get("arm_spread", 0.55)                     # share of an arm's slice the arm itself takes
    slice_ = 2 * math.pi / arms
    first, gap_r, gap_n = p.get("first_radius", 1.5), p.get("tier_gap", 1.0), p.get("node_gap", 1.0)
    fixed = p.get("radii")                                 # optional: every arm tier's radius by hand
    t = Tree("ring")
    hub = t.add(0, 0)

    def fan(n: int, r: float, mid: float, width: float) -> list[tuple[float, float]]:
        """n spots on radius r across an angle centred on mid, about one unit apart, never wider than width."""
        step = min(gap_n / r, width / max(n - 1, 1))
        return [(r * math.cos(a), r * math.sin(a))
                for a in (mid + (i - (n - 1) / 2) * step for i in range(n))]

    def join(prev: list[int], cur: list[int]) -> None:
        """Each node links back to the node of the row before that stands at the same share of the way across."""
        for i, nid in enumerate(cur):
            t.link(prev[min(len(prev) - 1, i * len(prev) // len(cur))], nid)

    # each tier goes out far enough for its row to fit its wedge one unit apart, and at least one unit past the last
    arm_w, bridge_w = slice_ * spread, slice_ * (1 - spread) * p.get("bridge_width", 0.8)
    radii: list[float] = []
    for n in arm_tiers:
        if fixed:
            radii.append(float(fixed[min(len(radii), len(fixed) - 1)]))
        else:
            radii.append(max(radii[-1] + gap_r if radii else first, (n - 1) * gap_n / arm_w))
    b_radii: list[float] = []
    for j, n in enumerate(bridge_tiers):
        k = hang + j                                       # sits between arm tiers k-1 and k
        base = (radii[k - 1] + radii[k]) / 2 if k < len(radii) else radii[-1] + gap_r * (k - len(radii) + 1.5)
        b_radii.append(max(base, b_radii[-1] + gap_r if b_radii else 0, (n - 1) * gap_n / bridge_w))

    arm_rows: list[list[list[int]]] = []
    for a in range(arms):
        mid = a * slice_ - math.pi / 2
        rows, prev = [], [hub]
        for k, n in enumerate(arm_tiers):
            row = [t.add(x, y) for x, y in fan(n, radii[k], mid, arm_w)]
            join(prev, row)
            rows.append(row)
            prev = row
        arm_rows.append(rows)
    if arms > 1 and bridge_tiers:
        for a in range(arms):
            b = (a + 1) % arms
            mid = (a + 0.5) * slice_ - math.pi / 2
            prev = None
            for j, n in enumerate(bridge_tiers):
                row = [t.add(x, y) for x, y in fan(n, b_radii[j], mid, bridge_w)]
                if prev is None:                           # the first bridge node touches both arms' facing edges
                    for nid in row:
                        t.link(arm_rows[a][hang - 1][-1], nid)
                        t.link(arm_rows[b][hang - 1][0], nid)
                else:
                    join(prev, row)
                prev = row
    return t


def _cross(A, B, C, D) -> bool:
    def ccw(P, Q, R):
        return (Q[0] - P[0]) * (R[1] - P[1]) - (Q[1] - P[1]) * (R[0] - P[0])
    return ccw(A, B, C) * ccw(A, B, D) < 0 and ccw(C, D, A) * ccw(C, D, B) < 0


def _off_line(P, A, B) -> float:
    """Distance from point P to the segment A-B."""
    ax, ay, bx, by = B[0] - A[0], B[1] - A[1], P[0] - A[0], P[1] - A[1]
    k = max(0.0, min(1.0, (ax * bx + ay * by) / (ax * ax + ay * ay)))
    return math.dist(P, (A[0] + k * ax, A[1] + k * ay))


def add_merges(t: Tree, chance: float, first: int, reach: float, rng: random.Random) -> None:
    """Join lines: a node may also need a nearby node one tier above it, whose tier is at least `first`.

    The line is at most `reach` typical line lengths long, comes from the same side as the node's own
    line, crosses no line, passes no node, leaves every line it meets at a clear angle, and keeps one
    node away from any other join, so it reads as a second prerequisite, not a ladder or a tangle.
    """
    t.set_tiers()
    pos = {n.id: (n.x, n.y) for n in t.nodes}
    lengths = sorted(math.dist(pos[a], pos[b]) for a, b in t.edges)
    unit = lengths[len(lengths) // 2]

    def clear(a: int, b: int) -> bool:
        A, B = pos[a], pos[b]
        for c, d in t.edges:
            if {c, d} & {a, b}:
                shared = a if a in (c, d) else b       # lines meeting at a node must not lie along each other
                other = pos[d if c == shared else c]
                far_end = B if shared == a else A
                u = (far_end[0] - pos[shared][0], far_end[1] - pos[shared][1])
                v = (other[0] - pos[shared][0], other[1] - pos[shared][1])
                cos = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
                if cos > math.cos(math.radians(25)):
                    return False
            elif _cross(A, B, pos[c], pos[d]):
                return False
        return all(_off_line(pos[n], A, B) > 0.35 * unit for n in pos if n not in (a, b))

    parent = {b: a for a, b in reversed(t.edges)}       # each node's own (first) line in
    touch: dict[int, set[int]] = {n.id: {n.id} for n in t.nodes}
    for a, b in t.edges:
        touch[a].add(b)
        touch[b].add(a)
    busy: set[int] = set()                               # joins and the nodes next to them

    def piece(n: int) -> int:                            # the arm a node grew on; arms never join
        while n in parent and parent[n] not in t.starts:
            n = parent[n]
        return n

    def same_side(m: int, n: int) -> bool:
        P, M, N = pos[parent[n]], pos[m], pos[n]
        return (N[0] - M[0]) * (N[0] - P[0]) + (N[1] - M[1]) * (N[1] - P[1]) > 0

    for n in t.nodes:
        if n.tier - 1 < first or n.id in busy or n.id not in parent or rng.random() >= chance:
            continue
        near = [m for m in t.nodes if m.tier == n.tier - 1 and (m.id, n.id) not in t.edges and m.id not in busy
                and piece(m.id) == piece(n.id) and math.dist(pos[m.id], pos[n.id]) <= reach * unit and same_side(m.id, n.id)]
        near.sort(key=lambda m: math.dist(pos[m.id], pos[n.id]))
        for m in near:
            if clear(m.id, n.id):
                t.link(m.id, n.id)
                busy |= touch[m.id] | touch[n.id]
                break


def _letters(i: int) -> str:
    """0 -> a, 25 -> z, 26 -> aa."""
    out = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        out = chr(97 + r) + out
    return out


def set_labels(t: Tree) -> None:
    """One start: it is 0, each line out of it is a letter. Several starts: each start is a letter, itself x0.
    Within a letter, nodes count 1, 2, 3... outward along their own lines (first line in), nearest first."""
    kids: dict[int, list[int]] = {}
    has_parent: set[int] = set()
    for a, b in t.edges:
        if b not in has_parent and b not in t.starts:
            has_parent.add(b)
            kids.setdefault(a, []).append(b)
    if len(t.starts) == 1:
        t.nodes[t.starts[0]].label = "0"
        heads = kids.get(t.starts[0], [])
    else:
        heads = t.starts
    for i, head in enumerate(heads):
        letter, k = _letters(i), 0
        todo = deque([head])
        if len(t.starts) > 1:
            t.nodes[head].label = letter + "0"
            todo = deque(kids.get(head, []))
        while todo:
            n = todo.popleft()
            k += 1
            t.nodes[n].label = f"{letter}{k}"
            todo.extend(kids.get(n, []))


def hand_joins(t: Tree, add: list, drop: list) -> None:
    """joins = [["a3", "b2"]] adds a line; no_joins = [["a2", "a5"]] takes away one a join made."""
    if not add and not drop:
        return
    t.set_tiers()
    by = {n.label: n.id for n in t.nodes}
    pos = {n.id: (n.x, n.y) for n in t.nodes}

    def ids(pair) -> tuple[int, int]:
        if len(pair) != 2 or any(x not in by for x in pair):
            raise ValueError(f"join {pair}: no such node (labels look like 0, a1, b3)")
        return by[pair[0]], by[pair[1]]

    first_in: set[tuple[int, int]] = set()
    seen_in: set[int] = set()
    for a, b in t.edges:
        if b not in seen_in:
            first_in.add((a, b))
            seen_in.add(b)
    for pair in drop:
        a, b = ids(pair)
        e = (a, b) if (a, b) in t.edges else (b, a)
        if e not in t.edges or e in first_in:
            raise ValueError(f"no_joins {pair}: not a join (a node's own line cannot be taken away)")
        t.edges.remove(e)
    for pair in add:
        a, b = ids(pair)
        if (a, b) in t.edges or (b, a) in t.edges:
            raise ValueError(f"joins {pair}: already linked")
        if t.nodes[b].tier < t.nodes[a].tier:   # the line runs from the nearer node out
            a, b = b, a
        for c, d in t.edges:
            if not {c, d} & {a, b} and _cross(pos[a], pos[b], pos[c], pos[d]):
                t.warnings.append(f"joins {pair} crosses {t.nodes[c].label}-{t.nodes[d].label}")
        t.link(a, b)


SHAPES = {"branch": branch, "grid": grid, "zigzag": zigzag, "spine": spine, "constellation": constellation, "ring": ring}


def build(shape: str, params: dict, seed: int = 0) -> Tree:
    if shape not in SHAPES:
        raise ValueError(f"unknown shape {shape!r}; one of {', '.join(SHAPES)}")
    seen = _Seen(params)
    rng = random.Random(seed)
    t = SHAPES[shape](seen, rng)
    set_labels(t)
    if shape not in ("ring", "zigzag"):            # the ring's bridges already join its arms; zigzag lanes never join
        m = seen.get("merge", False)
        chance = 0.3 if m is True else float(m or 0)
        if chance:
            add_merges(t, chance, seen.get("merge_from", 2), seen.get("merge_reach", 2.0), rng)
    hand_joins(t, seen.get("joins", []), seen.get("no_joins", []))
    unknown = sorted(set(params) - seen.asked)
    if unknown:   # a misspelt setting would otherwise be ignored without a word
        raise ValueError(f"{shape}: unknown setting(s) {', '.join(unknown)}")
    t.set_tiers()
    return t


class _Seen(dict):
    """The settings, remembering which ones the shape asked for."""

    def __init__(self, d: dict):
        super().__init__(d)
        self.asked: set[str] = set()

    def get(self, key, default=None):
        self.asked.add(key)
        return super().get(key, default)
