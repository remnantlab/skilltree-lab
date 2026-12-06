"""Skill tree shapes: each one lays out nodes and the edges between them.

A shape is a function (params, rng) -> Tree. Every count is a parameter; the
defaults make a small tree. Coordinates are abstract units (about one node
apart); the preview scales them. Tiers are worked out afterwards for every
shape the same way: steps from the start node.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
from collections import deque
from dataclasses import dataclass, field

from . import figures


@dataclass
class Node:
    id: int
    x: float
    y: float
    tier: int = 0
    label: str = ""   # a1, b3...: fixed by the shape, not by joins, so joins can be named by it
    look: str = "circle"                 # the mark drawn for the node: circle, square, triangle... or "5" for 5 sides
    ratio: tuple[float, float] = (1, 1)  # its width to height: [2, 1] makes a square a wide rectangle
    cost: float = 1                      # points to take it
    need_all: bool = False               # every node with a line into it first, not just one


@dataclass
class Tree:
    shape: str
    nodes: list[Node] = field(default_factory=list)
    edges: list[tuple[int, int]] = field(default_factory=list)
    starts: list[int] = field(default_factory=lambda: [0])   # where a player may begin; tier 0
    warnings: list[str] = field(default_factory=list)
    depth_first: bool = False   # number along each line to its end before the next (star figures)

    def add(self, x: float, y: float, parent: int | None = None) -> int:
        n = Node(len(self.nodes), x, y)
        self.nodes.append(n)
        if parent is not None:
            self.edges.append((parent, n.id))
        return n.id

    def link(self, a: int, b: int) -> None:
        self.edges.append((a, b))

    def set_tiers(self, strict: bool = True) -> None:
        """Tier = steps from the nearest start; a node no start reaches is an error, or tier -1 when not strict."""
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
        if strict and len(seen) != len(self.nodes):
            raise ValueError(f"{self.shape}: {len(self.nodes) - len(seen)} node(s) not reachable from a start")
        for n in self.nodes:
            n.tier = seen.get(n.id, -1)


def _range(v) -> tuple[int, int]:
    """A count given as 3, [3] or [1, 3]."""
    return (v, v) if isinstance(v, int) else (int(v[0]), int(v[-1]))


def _span(v) -> tuple[float, float]:
    """A size given as 0.8 or [0.4, 1.0]."""
    return (v, v) if isinstance(v, (int, float)) else (float(v[0]), float(v[-1]))


MAX_ARMS = 16   # a to p: past that a tree is more tangle than tree


def _arms(v) -> int | None:
    """arms = 5 or arms = "e" (a to e); at most MAX_ARMS."""
    if v is None:
        return None
    if isinstance(v, str):
        if len(v) != 1 or not "a" <= v <= "z":
            raise ValueError(f"arms = {v!r}: a number or one letter")
        v = ord(v) - 96
    if not 1 <= int(v) <= MAX_ARMS:
        raise ValueError(f"arms = {v}: from 1 to {MAX_ARMS} (a to {_letters(MAX_ARMS - 1)})")
    return int(v)


def _per_arm(v, arm: int, default):
    """A setting given once for every arm, or per arm by letter: {a = 12, c = 20}; arms not named keep default."""
    return v.get(_letters(arm), default) if isinstance(v, dict) else v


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
    tiers_v, width = p.get("tiers", 4), p.get("max_width", 8)   # tiers: 4, or per arm {a = 6, b = 3}
    widths = p.get("widths")                       # optional: nodes in each row by hand, e.g. [2, 3, 3, 2]
    capstone = _coin(p.get("capstone", False), rng)  # one last node every end leads to
    sx, sy = p.get("spacing_x", 1.0), p.get("spacing_y", 1.0)
    arms = _arms(p.get("arms"))                    # lines out of the first node
    deep = max([4, *tiers_v.values()]) if isinstance(tiers_v, dict) else tiers_v
    per_tier = _per_tier(p.get("children", [1, 3]), deep)
    t = Tree("branch")
    row = [t.add(0, 0)]
    kids: dict[int, list[int]] = {}               # own children of each node, left to right
    arm_of: dict[int, int] = {}
    for depth in range(1, (len(widths) if widths else deep) + 1):
        if widths:                                 # fixed sizes: each node hangs off the parent at the same share across
            n = widths[depth - 1]
            parents = [row[min(len(row) - 1, i * len(row) // n)] for i in range(n)]
        elif depth == 1:
            lo, hi = per_tier[0]
            parents = row * (arms or min(width, rng.randint(lo, hi)))
        else:                                      # max_width counts each arm on its own, so deep tiers still split
            lo, hi = per_tier[depth - 1]
            grow = [q for q in row if depth <= _per_arm(tiers_v, arm_of[q], 4)]
            parents, room = [], {}
            for i, parent in enumerate(grow):
                arm = arm_of[parent]
                room.setdefault(arm, width)
                left = sum(1 for q in grow[i + 1:] if arm_of[q] == arm)   # one child kept for each still to come
                k = max(1, min(rng.randint(lo, hi), room[arm] - left))
                parents += [parent] * k
                room[arm] -= k
        nxt = []
        for parent in parents:
            nid = t.add(0, depth * sy, parent)
            kids.setdefault(parent, []).append(nid)
            arm_of[nid] = arm_of.get(parent, len(nxt))
            nxt.append(nid)
        row = nxt
        if not row:
            break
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
        ends = [nd for nd in t.nodes if nd.id and nd.id not in kids]
        cap = t.add(0, max(nd.y for nd in ends) + sy)
        for nd in ends:
            t.link(nd.id, cap)
    return t


def zigzag(p: dict, rng: random.Random) -> Tree:
    """Chains that swing left and right as they go down; several can run side by side, never joined."""
    length, lanes = p.get("length", 8), _arms(p.get("arms", 1))   # length: 8, [6, 9], or per arm {a = 12}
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
        for i in range(rng.randint(*_range(_per_arm(length, lane, 8)))):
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
    skip = p.get("skip", 1)                        # most empty rows a line straight down may jump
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
            above = [rr for rr in range(r - 1, max(-1, r - 2 - skip), -1) if (rr, c) in cell]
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


def _spread(pts: list[tuple[float, float]], least: float) -> list[tuple[float, float]]:
    """Nudge stars apart until none sit closer than `least`; real figures pack some stars tight."""
    pts = [list(q) for q in pts]
    for _ in range(200):
        moved = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
                d = math.hypot(dx, dy)
                if d < least:
                    if d < 1e-9:
                        dx, dy, d = 1.0, 0.0, 1.0
                    push = (least - d) / 2 + 1e-6
                    pts[i][0] -= dx / d * push
                    pts[i][1] -= dy / d * push
                    pts[j][0] += dx / d * push
                    pts[j][1] += dy / d * push
                    moved = True
        if not moved:
            break
    return [(x, y) for x, y in pts]


def constellation(p: dict, rng: random.Random) -> Tree:
    """Star figures scattered over the sky, each a wandering chain from its own first star."""
    figs = figures.pick(p["figure"], rng) if p.get("figure") is not None else None   # real or drawn figures
    groups = len(figs) if figs else _arms(p.get("arms", 5))
    stars = p.get("stars", [4, 7])                  # stars in one figure; or per arm {a = 9}
    fork = p.get("fork", 0.3)                       # chance a star starts a short side chain
    bend = p.get("bend", 60)                        # most degrees a chain turns at one star
    room = p.get("room", 5.0)                       # sky each figure gets
    gap = p.get("star_gap", 1.0)                    # distance between linked stars
    fan = p.get("fan", 0)                           # 0: figures scattered; else around one first star, 0
    t = Tree("constellation", starts=[])
    side = room * math.ceil(math.sqrt(groups))
    if fan:
        if groups > 2:   # more than two figures on one start reads as a cross, not a constellation
            raise ValueError(f"constellation: arms = {groups} with fan; one start holds at most 2")
        hub = t.add(0.0, 0.0)
        t.starts.append(hub)
        dirs = _fan_angles(groups, fan)
        span = 2 * math.pi if fan >= 360 else math.radians(fan)
        out = gap                                    # the start sits one star gap from each first star
        wedge = span / groups / 2 * 0.85

    def free(x: float, y: float, d: float) -> bool:
        return all((n.x - x) ** 2 + (n.y - y) ** 2 >= d * d for n in t.nodes)

    if figs:
        t.depth_first = True
        cursor = 0.0
        for g, (pts, strokes, s0) in enumerate(figs):
            lines = [(a, b) for st in strokes for a, b in zip(st, st[1:])]
            lengths = sorted(math.dist(pts[a], pts[b]) for a, b in lines)
            k = gap / lengths[len(lengths) // 2] if lengths else 1.0   # a typical line is one star gap
            pts = _spread([((x - pts[s0][0]) * k, (y - pts[s0][1]) * k) for x, y in pts], 0.7 * gap)
            if fan:   # turn the figure to lie outward along its direction, its start one gap from 0
                cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
                turn = dirs[g] - math.atan2(cy, cx) if (cx, cy) != (0, 0) else 0.0
                c, sn = math.cos(turn), math.sin(turn)
                ox, oy = gap * math.cos(dirs[g]), gap * math.sin(dirs[g])
                pts = [(x * c - y * sn + ox, x * sn + y * c + oy) for x, y in pts]
            else:     # side by side, tops level
                left, top = min(x for x, _ in pts), min(y for _, y in pts)
                pts = [(x - left + cursor, y - top) for x, y in pts]
                cursor = max(x for x, _ in pts) + room * 0.6
            # walk the strokes in the order they were drawn, so numbers run along the real lines;
            # only real lines are used, and a piece drawn apart gets its own start
            ids = {s0: t.add(*pts[s0], hub if fan else None)}
            if not fan:
                t.starts.append(ids[s0])
            while len(ids) < len(pts):
                grew = True
                while grew:
                    grew = False
                    for st in strokes:
                        for seq in (st, st[::-1]):
                            for a, b in zip(seq, seq[1:]):
                                if a in ids and b not in ids:
                                    ids[b] = t.add(*pts[b], ids[a])
                                    grew = True
                if len(ids) < len(pts):
                    s1 = next(i for st in strokes for i in st if i not in ids)
                    ids[s1] = t.add(*pts[s1])
                    t.starts.append(ids[s1])
            for a, b in lines:   # lines that close a loop
                if (ids[a], ids[b]) not in t.edges and (ids[b], ids[a]) not in t.edges:
                    t.link(ids[a], ids[b])
        return t

    for g in range(groups):
        lo, hi = _range(_per_arm(stars, g, [4, 7]))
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
                    inside = not fan or (math.hypot(nx, ny) >= 0.9 * out and   # around 0: its own wedge, never back in
                                         abs((math.atan2(ny, nx) - dirs[g] + math.pi) % (2 * math.pi) - math.pi) <= wedge)
                    if inside and free(nx, ny, 0.75 * gap):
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
    a_v = p.get("arms", 5)
    arms = rng.randint(*_range(a_v)) if isinstance(a_v, list) else _arms(a_v)
    arm_tiers = p.get("arm_tiers", [3, 6, 6, 9, 9, 9])     # nodes across an arm, tier by tier; [6, 9] picks per arm
    bridge_tiers = p.get("bridge_tiers", [1, 1, 2, 3])     # nodes across a bridge, tier by tier ([] for none)
    width = lambda v: _range(v)[1]                         # the most a tier can hold sets its radius
    hang_v = p.get("bridge_from", 2)                       # the arm tier a bridge starts beside; [2, 4] picks per bridge
    ties_v = p.get("bridge_ties", 1)                       # bridge rows, from the first, that touch both arms
    bridges = p.get("bridges", True)                       # every gap gets a bridge, none, or each by this chance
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
    for n in map(width, arm_tiers):
        if fixed:
            radii.append(float(fixed[min(len(radii), len(fixed) - 1)]))
        else:
            radii.append(max(radii[-1] + gap_r if radii else first, (n - 1) * gap_n / arm_w))

    def bridge_radii(hang: int) -> list[float]:
        out: list[float] = []
        for j, n in enumerate(map(width, bridge_tiers)):
            k = hang + j                                   # sits between arm tiers k-1 and k
            base = (radii[k - 1] + radii[k]) / 2 if k < len(radii) else radii[-1] + gap_r * (k - len(radii) + 1.5)
            out.append(max(base, out[-1] + gap_r if out else 0, (n - 1) * gap_n / bridge_w))
        return out

    arm_rows: list[list[list[int]]] = []
    for a in range(arms):
        mid = a * slice_ - math.pi / 2
        rows, prev = [], [hub]
        for k, n in enumerate(arm_tiers):
            row = [t.add(x, y) for x, y in fan(rng.randint(*_range(n)), radii[k], mid, arm_w)]
            join(prev, row)
            rows.append(row)
            prev = row
        arm_rows.append(rows)
    if arms > 1 and bridge_tiers:
        for a in range(arms):
            b = (a + 1) % arms
            mid = (a + 0.5) * slice_ - math.pi / 2
            if not _coin(bridges, rng):
                continue
            hang = max(1, min(rng.randint(*_range(hang_v)), len(arm_tiers)))
            ties = rng.randint(*_range(ties_v))
            prev = None
            for j, (n, r) in enumerate(zip(bridge_tiers, bridge_radii(hang))):
                row = [t.add(x, y) for x, y in fan(rng.randint(*_range(n)), r, mid, bridge_w)]
                k = hang - 1 + j                           # the arm tier just inside this row
                if prev is None:                           # the first row: its near half to each arm, so no lines cross
                    half = (len(row) - 1) / 2
                    for i, nid in enumerate(row):
                        if i <= half:
                            t.link(arm_rows[a][k][-1], nid)
                        if i >= half:
                            t.link(arm_rows[b][k][0], nid)
                else:
                    join(prev, row)
                    if j < ties and k < len(arm_tiers):    # tied again further out: its ends reach the arms too
                        t.link(arm_rows[a][k][-1], row[0])
                        t.link(arm_rows[b][k][0], row[-1])
                prev = row
    return t


def _line_warnings(t: Tree, a: int, b: int, what: str) -> None:
    """A new line a-b that crosses another line or runs over a third node reads wrong: say so."""
    pos = {n.id: (n.x, n.y) for n in t.nodes}
    for c, d in t.edges:
        if not {c, d} & {a, b} and _cross(pos[a], pos[b], pos[c], pos[d]):
            t.warnings.append(f"{what} crosses {t.nodes[c].label}-{t.nodes[d].label}")
    for n in t.nodes:
        if n.id not in (a, b) and pos[a] != pos[b] and _off_line(pos[n.id], pos[a], pos[b]) < 0.35:
            t.warnings.append(f"{what} runs over {n.label}")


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
            if t.depth_first:
                todo.extendleft(reversed(kids.get(n, [])))
            else:
                todo.extend(kids.get(n, []))


def hand_nodes(t: Tree, grow: list, meet: list) -> None:
    """grow = [{at = "b5", nodes = 2, side = "left"}] adds nodes on b5 (side: out, left or right, as seen on
    the page when the line runs down); meet = [["c5", "b12"]] adds one node both lead to. New nodes carry on
    the labels: b5's arm counts on, a meeting node takes both letters (bc1)."""
    if not grow and not meet:
        return
    by = {n.label: n.id for n in t.nodes}
    pos = {n.id: (n.x, n.y) for n in t.nodes}
    lengths = sorted(math.dist(pos[a], pos[b]) for a, b in t.edges)
    unit = lengths[len(lengths) // 2] if lengths else 1.0
    parent = {b: a for a, b in reversed(t.edges)}

    def node(label: str) -> int:
        if label not in by:
            raise ValueError(f"{label!r}: no such node (labels look like 0, a1, b3)")
        return by[label]

    def heading(n: int) -> tuple[float, float]:   # which way the line into n runs; down for a start
        if n not in parent:
            return 0.0, 1.0
        (px, py), (x, y) = pos[parent[n]], pos[n]
        d = math.hypot(x - px, y - py) or 1.0
        return (x - px) / d, (y - py) / d

    def next_label(prefix: str) -> str:
        used = [int(lb[len(prefix):]) for lb in by if lb.startswith(prefix) and lb[len(prefix):].isdigit()]
        return f"{prefix}{max(used, default=0) + 1}"

    def put(x: float, y: float, froms: list[int], label: str) -> None:
        if any(math.dist((x, y), q) < 0.5 * unit for q in pos.values()):
            t.warnings.append(f"{label} sits on another node")
        for f in froms:
            if any(not {f} & {c, d} and _cross(pos[f], (x, y), pos[c], pos[d]) for c, d in t.edges):
                t.warnings.append(f"the line {t.nodes[f].label}-{label} crosses another")
        nid = t.add(x, y, froms[0])
        for f in froms[1:]:
            t.link(f, nid)
        t.nodes[nid].label, by[label], pos[nid] = label, nid, (x, y)

    for g in grow:
        extra = set(g) - {"at", "nodes", "side"}
        if "at" not in g or extra:
            raise ValueError(f"grow {g}: needs at, may have nodes and side")
        n, k, side = node(g["at"]), int(g.get("nodes", 1)), g.get("side", "out")
        dx, dy = heading(n)
        turn = {"out": (dx, dy), "left": (-dy, dx), "right": (dy, -dx)}
        if side not in turn:
            raise ValueError(f"grow {g}: side is out, left or right")
        ux, uy = turn[side]
        base = math.atan2(uy, ux)
        spread = min(60.0, 25.0 * (k - 1))
        prefix = g["at"].rstrip("0123456789") or _letters(len({lb.rstrip("0123456789") for lb in by}) - 1)
        for i in range(k):
            a = base + math.radians(-spread + 2 * spread * i / (k - 1) if k > 1 else 0.0)
            x, y = pos[n][0] + unit * math.cos(a), pos[n][1] + unit * math.sin(a)
            put(x, y, [n], next_label(prefix))
    for pair in meet:
        if len(pair) != 2:
            raise ValueError(f"meet {pair}: two labels, such as [\"c5\", \"b12\"]")
        a, b = node(pair[0]), node(pair[1])
        (ax, ay), (bx, by_) = pos[a], pos[b]
        hx, hy = [(u + v) / 2 for u, v in zip(heading(a), heading(b))]
        h = math.hypot(hx, hy) or 1.0
        x, y = (ax + bx) / 2 + unit * hx / h, (ay + by_) / 2 + unit * hy / h
        prefix = "".join(sorted({c for lb in pair for c in lb.rstrip("0123456789")})) or "m"
        put(x, y, [a, b], next_label(prefix))


def hand_moves(t: Tree, move: dict, shift: dict, place: dict) -> None:
    """Fix positions by label, after the shape: move = {a3 = [0.5, -0.2]} nudges one node,
    shift = {b2 = [1, 0]} nudges a node with everything hanging off it, place = {c1 = [4, 2]} puts one
    node at a spot. Distances are node widths, y grows downward."""
    if not (move or shift or place):
        return
    by = {n.label: n for n in t.nodes}
    kids: dict[int, list[int]] = {}
    seen_in: set[int] = set()
    for a, b in t.edges:
        if b not in seen_in:
            seen_in.add(b)
            kids.setdefault(a, []).append(b)

    def node(label: str, xy) -> Node:
        if label not in by:
            raise ValueError(f"{label!r}: no such node (labels look like 0, a1, b3)")
        if not (isinstance(xy, list) and len(xy) == 2):
            raise ValueError(f"{label} = {xy!r}: give [x, y]")
        return by[label]

    for label, (dx, dy) in shift.items():
        todo = [node(label, [dx, dy]).id]
        while todo:
            n = t.nodes[todo.pop()]
            n.x, n.y = n.x + dx, n.y + dy
            todo += kids.get(n.id, [])
    for label, (dx, dy) in move.items():
        n = node(label, [dx, dy])
        n.x, n.y = n.x + dx, n.y + dy
    for label, (x, y) in place.items():
        n = node(label, [x, y])
        n.x, n.y = float(x), float(y)
    moved = set(move) | set(place) | set(shift)
    for n in t.nodes:
        if n.label in moved and any((m.x - n.x) ** 2 + (m.y - n.y) ** 2 < 0.25 for m in t.nodes if m is not n):
            t.warnings.append(f"{n.label} now sits on another node")
    pos = {n.id: (n.x, n.y) for n in t.nodes}
    for i, (a, b) in enumerate(t.edges):
        for c, d in t.edges[i + 1:]:
            if not {a, b} & {c, d} and _cross(pos[a], pos[b], pos[c], pos[d]) and \
                    {t.nodes[x].label for x in (a, b, c, d)} & moved:
                t.warnings.append(f"{t.nodes[a].label}-{t.nodes[b].label} now crosses {t.nodes[c].label}-{t.nodes[d].label}")


def hand_joins(t: Tree, add: list, drop: list) -> None:
    """joins = [["a3", "b2"]] adds a line; no_joins = [["a2", "a5"]] takes away one a join made."""
    if not add and not drop:
        return
    t.set_tiers(strict=False)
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
        far = lambda i: t.nodes[i].tier if t.nodes[i].tier >= 0 else math.inf   # a loose node is furthest out
        if far(b) < far(a):   # the line runs from the nearer node out, so a loose node's first line is its own, not a join
            a, b = b, a
        _line_warnings(t, a, b, f"joins {pair}")
        t.link(a, b)


LOOKS = {"circle": 0, "triangle": 3, "square": 4, "diamond": 4, "pentagon": 5, "hexagon": 6, "octagon": 8}


def hand_looks(t: Tree, look, ratio, per: dict) -> None:
    """node_shape / node_ratio for every node; node_shapes = {a3 = "square", "0" = {shape = "hexagon", ratio = [2, 1]}} for some."""
    def check(where, lk, r):
        lk = str(lk)
        if lk not in LOOKS and not (lk.isdigit() and int(lk) >= 3):
            raise ValueError(f"{where}: shape {lk!r}; one of {', '.join(LOOKS)}, or a number of sides (3 or more)")
        if not isinstance(r, (list, tuple)) or len(r) != 2 or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in r) or min(r) <= 0:
            raise ValueError(f"{where}: ratio is two numbers above 0, width and height, e.g. [2, 1]")
        return lk, (float(r[0]), float(r[1]))
    base = check("node_shape", look, ratio)
    by = {n.label: n for n in t.nodes}
    for n in t.nodes:
        n.look, n.ratio = base
    for label, v in per.items():
        if label not in by:
            raise ValueError(f"node_shapes {label}: no such node (labels look like 0, a1, b3)")
        if isinstance(v, dict):
            if set(v) - {"shape", "ratio"}:
                raise ValueError(f"node_shapes {label}: only shape and ratio")
            v = check(f"node_shapes {label}", v.get("shape", base[0]), v.get("ratio", base[1]))
        else:
            v = check(f"node_shapes {label}", v, base[1])
        by[label].look, by[label].ratio = v


def hand_add(t: Tree, add: dict) -> None:
    """add = {n1 = [3, 2]} puts a new node there with no line yet; joins = [["a3", "n1"]] then links it."""
    by = {n.label for n in t.nodes}
    for label, xy in add.items():
        if label in by:
            raise ValueError(f"add {label}: that label is taken")
        if not (isinstance(xy, list) and len(xy) == 2):
            raise ValueError(f"add {label} = {xy!r}: give [x, y]")
        t.nodes[t.add(float(xy[0]), float(xy[1]))].label = label
        by.add(label)


def hand_remove(t: Tree, remove: list, cut: list) -> None:
    """cut = [["a2", "a3"]] takes away any line; remove = ["b4"] takes away a node with its lines.
    The other nodes keep their labels; one left without a way to a start is warned about, not dropped."""
    if not remove and not cut:
        return
    by = {n.label: n.id for n in t.nodes}

    def node(label: str) -> int:
        if label not in by:
            raise ValueError(f"{label!r}: no such node (labels look like 0, a1, b3)")
        return by[label]

    for pair in cut:
        if len(pair) != 2:
            raise ValueError(f"cut {pair}: two labels, such as [\"a2\", \"a3\"]")
        a, b = node(pair[0]), node(pair[1])
        e = (a, b) if (a, b) in t.edges else (b, a)
        if e not in t.edges:
            raise ValueError(f"cut {pair}: no line there")
        t.edges.remove(e)
    gone = {node(lb) for lb in remove}
    if gone & set(t.starts):
        raise ValueError("remove: a start cannot be taken away")
    keep = [n for n in t.nodes if n.id not in gone]
    new = {n.id: i for i, n in enumerate(keep)}
    for n in keep:
        n.id = new[n.id]
    t.edges = [(new[a], new[b]) for a, b in t.edges if a in new and b in new]
    t.starts = [new[s] for s in t.starts]
    t.nodes = keep


SHAPES = {"ring": ring, "branch": branch, "grid": grid, "zigzag": zigzag, "spine": spine, "constellation": constellation}  # ring is the main one and the default


# settings that name nodes by label, or only change how they look: neither moves a label, so a stamp leaves them out
BY_LABEL = {"grow", "meet", "move", "shift", "place", "joins", "no_joins", "add", "remove", "cut",
            "node_shapes", "node_costs", "need_all", "made_with"}
LOOK_ONLY = {"node_shape", "node_ratio", "cost"}


def stamp(settings: dict) -> str:
    """A short fingerprint of the settings that decide the labels (shape, seed, counts...). The editor writes it as
    made_with beside the hand fixes, so a later change of seed or counts, which renames nodes, is caught."""
    keep = {k: v for k, v in settings.items() if k not in BY_LABEL | LOOK_ONLY | {"name", "at"}}
    keep.setdefault("seed", 0)
    return hashlib.sha1(json.dumps(keep, sort_keys=True).encode("utf-8")).hexdigest()[:8]


def hand_costs(t: Tree, cost, per: dict, every: list) -> None:
    """cost = 1, or a list by tier ([1, 1, 2, 3]: the last goes on); node_costs = {a3 = 5} for some;
    need_all = ["bc1"]: nodes that want every line into them taken first (by default one is enough)."""
    tiers = cost if isinstance(cost, list) else [cost]
    num = lambda c: isinstance(c, (int, float)) and not isinstance(c, bool)
    if not tiers or not all(num(c) and c >= 0 for c in tiers):
        raise ValueError("cost: a number of 0 or more, or a list of them by tier")
    by = {n.label: n for n in t.nodes}
    for n in t.nodes:
        n.cost = tiers[min(max(n.tier, 0), len(tiers) - 1)]
    for label, c in per.items():
        if label not in by:
            raise ValueError(f"node_costs {label}: no such node (labels look like 0, a1, b3)")
        if not num(c) or c < 0:
            raise ValueError(f"node_costs {label}: a number of 0 or more")
        by[label].cost = c
    for label in every:
        if label not in by:
            raise ValueError(f"need_all {label}: no such node (labels look like 0, a1, b3)")
        by[label].need_all = True


def build(shape: str, params: dict, seed: int = 0) -> Tree:
    if shape not in SHAPES:
        raise ValueError(f"unknown shape {shape!r}; one of {', '.join(SHAPES)}")
    seen = _Seen(params)
    rng = random.Random(seed)
    t = SHAPES[shape](seen, rng)
    t.set_tiers()   # a shape that leaves a node unreachable is a bug: stop here
    set_labels(t)
    if shape == "constellation" and params.get("figure") is not None and params.get("merge"):
        raise ValueError("constellation: a figure keeps its own lines only; merge is off")
    if shape not in ("ring", "zigzag") and params.get("figure") is None:   # ring bridges and figures have their lines
        m = seen.get("merge", False)
        chance = 0.3 if m is True else float(m or 0)
        if chance:
            add_merges(t, chance, seen.get("merge_from", 2), seen.get("merge_reach", 2.0), rng)
    hand_nodes(t, seen.get("grow", []), seen.get("meet", []))
    hand_add(t, seen.get("add", {}))
    hand_moves(t, seen.get("move", {}), {}, {})
    hand_joins(t, seen.get("joins", []), seen.get("no_joins", []))
    # shift after the hand lines, so a node added and linked by hand hangs off its node and goes along with it;
    # place last, so a placed node stays where it was put
    hand_moves(t, {}, seen.get("shift", {}), seen.get("place", {}))
    hand_looks(t, seen.get("node_shape", "circle"), seen.get("node_ratio", [1, 1]), seen.get("node_shapes", {}))
    hand_remove(t, seen.get("remove", []), seen.get("cut", []))
    cost, node_costs, need_all = seen.get("cost", 1), seen.get("node_costs", {}), seen.get("need_all", [])
    made = seen.get("made_with")
    unknown = sorted(set(params) - seen.asked)
    if unknown:   # a misspelt setting would otherwise be ignored without a word
        raise ValueError(f"{shape}: unknown setting(s) {', '.join(unknown)}")
    t.set_tiers(strict=False)   # only hand edits can leave a node loose: the shape itself was checked above
    t.warnings += [f"{n.label} has no way to a start (tier -1)" for n in t.nodes if n.tier < 0]
    own_lines_first(t)
    hand_costs(t, cost, node_costs, need_all)
    if made is not None and made != stamp({"shape": shape, "seed": seed, **params}):
        t.warnings.append("seed, counts or shape settings changed since the hand fixes were made (made_with): "
                          "labels may now name other nodes; check the picture, then save from skilltree edit")
    return t


def own_lines_first(t: Tree) -> None:
    """Lines run outward, and each node's own line (from one tier nearer) comes before its joins, so 'a second
    line in is a join' holds however hand lines were drawn: n1-n2 drawn before n3-n1 must not make n3-n1 a join."""
    tier = {n.id: n.tier for n in t.nodes}
    far = lambda i: tier[i] if tier[i] >= 0 else math.inf
    edges = [(b, a) if far(a) > far(b) else (a, b) for a, b in t.edges]
    own: dict[int, int] = {}
    for i, (a, b) in enumerate(edges):
        if b not in own and tier[b] > 0 and tier[a] == tier[b] - 1:
            own[b] = i
    firsts = set(own.values())
    t.edges = [e for i, e in enumerate(edges) if i in firsts] + [e for i, e in enumerate(edges) if i not in firsts]


def build_file(cfg: dict) -> Tree:
    """A whole settings file: one tree, or [[tree]] blocks (each with a name and an at = [x, y]) joined by
    links = [["fire.a3", "ice.b2"]]. Labels of a tree in a block carry its name: fire.a3."""
    cfg = dict(cfg)
    if "tree" not in cfg:
        shape, seed = cfg.pop("shape", "ring"), cfg.pop("seed", 0)
        if not shape:
            raise ValueError(f"no shape (one of {', '.join(SHAPES)})")
        return build(shape, cfg, seed)
    links = cfg.pop("links", [])
    if set(cfg) - {"tree"}:
        raise ValueError(f"with [[tree]] blocks only links stays at the top, not {', '.join(sorted(set(cfg) - {'tree'}))}")
    out = Tree("trees", starts=[])
    for i, tc in enumerate(cfg["tree"]):
        tc = dict(tc)
        name, at = tc.pop("name", None), tc.pop("at", [0, 0])
        if not isinstance(name, str) or not re.match(r"^[A-Za-z0-9_-]+$", name):
            raise ValueError(f"tree {i + 1}: give it a name of letters, digits, _ or -")
        if any(n.label.startswith(name + ".") for n in out.nodes):
            raise ValueError(f"tree {name}: the name is used twice")
        if not (isinstance(at, list) and len(at) == 2):
            raise ValueError(f"tree {name}: at = [x, y]")
        shape, seed = tc.pop("shape", "ring"), tc.pop("seed", 0)
        if not shape:
            raise ValueError(f"tree {name}: no shape (one of {', '.join(SHAPES)})")
        try:
            t = build(shape, tc, seed)
        except ValueError as e:
            raise ValueError(f"tree {name}: {e}") from None
        base = len(out.nodes)
        for n in t.nodes:
            n.id, n.x, n.y, n.label = n.id + base, n.x + at[0], n.y + at[1], f"{name}.{n.label}"
        out.nodes += t.nodes
        out.edges += [(a + base, b + base) for a, b in t.edges]
        out.starts += [s + base for s in t.starts]
        out.warnings += [f"{name}: {w}" for w in t.warnings]
    for i, n in enumerate(out.nodes):      # trees standing on each other
        tn = n.label.split(".")[0]
        hit = next((m for m in out.nodes[i + 1:] if m.label.split(".")[0] != tn
                    and (m.x - n.x) ** 2 + (m.y - n.y) ** 2 < 0.25), None)
        if hit and not any(w.startswith(f"trees {tn} and {hit.label.split('.')[0]}") for w in out.warnings):
            out.warnings.append(f"trees {tn} and {hit.label.split('.')[0]} overlap ({n.label} on {hit.label}); move one with at")
    by = {n.label: n.id for n in out.nodes}
    for pair in links:
        if len(pair) != 2 or any(x not in by for x in pair):
            raise ValueError(f"links {pair}: no such node (labels look like fire.a3)")
        if pair[0].split(".")[0] == pair[1].split(".")[0]:
            raise ValueError(f"links {pair}: both in one tree; use that tree's joins")
        a, b = by[pair[0]], by[pair[1]]
        if (a, b) in out.edges or (b, a) in out.edges:
            raise ValueError(f"links {pair}: already linked")
        if b in out.starts and a not in out.starts:   # a start never waits on another tree: the line runs out of it
            a, b = b, a
        _line_warnings(out, a, b, f"links {pair}")
        out.link(a, b)
    return out   # tiers stay each tree's own: a link between trees is a join, not a way in


class _Seen(dict):
    """The settings, remembering which ones the shape asked for."""

    def __init__(self, d: dict):
        super().__init__(d)
        self.asked: set[str] = set()

    def get(self, key, default=None):
        self.asked.add(key)
        return super().get(key, default)
