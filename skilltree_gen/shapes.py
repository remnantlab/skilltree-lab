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


@dataclass
class Tree:
    shape: str
    nodes: list[Node] = field(default_factory=list)
    edges: list[tuple[int, int]] = field(default_factory=list)

    def add(self, x: float, y: float, parent: int | None = None) -> int:
        n = Node(len(self.nodes), x, y)
        self.nodes.append(n)
        if parent is not None:
            self.edges.append((parent, n.id))
        return n.id

    def link(self, a: int, b: int) -> None:
        self.edges.append((a, b))

    def set_tiers(self) -> None:
        """Tier = steps from node 0, the start."""
        near: dict[int, list[int]] = {n.id: [] for n in self.nodes}
        for a, b in self.edges:
            near[a].append(b)
            near[b].append(a)
        seen, todo = {0: 0}, deque([0])
        while todo:
            a = todo.popleft()
            for b in near[a]:
                if b not in seen:
                    seen[b] = seen[a] + 1
                    todo.append(b)
        if len(seen) != len(self.nodes):
            raise ValueError(f"{self.shape}: {len(self.nodes) - len(seen)} node(s) not reachable from the start")
        for n in self.nodes:
            n.tier = seen[n.id]


def _range(v) -> tuple[int, int]:
    """A count given as 3 or as [1, 3]."""
    return (v, v) if isinstance(v, int) else (int(v[0]), int(v[-1]))   # 3, [3] or [1, 3]


def _per_tier(v, tiers: int) -> list[tuple[int, int]]:
    """children = 2, [1, 3], or one of those per tier: [[2, 3], 2, [1, 2]] (the last repeats)."""
    if isinstance(v, list) and v and isinstance(v[0], list | int) and not (len(v) == 2 and all(isinstance(x, int) for x in v)):
        out = [_range(x) for x in v]
        return (out + [out[-1]] * tiers)[:tiers]
    return [_range(v)] * tiers


def branch(p: dict, rng: random.Random) -> Tree:
    """Diablo-style tree: a root that splits downwards, tier by tier."""
    tiers, width = p.get("tiers", 4), p.get("max_width", 8)
    sx, sy = p.get("spacing_x", 1.0), p.get("spacing_y", 1.0)
    per_tier = _per_tier(p.get("children", [1, 3]), tiers)
    t = Tree("branch")
    row = [t.add(0, 0)]
    for depth in range(1, tiers + 1):
        lo, hi = per_tier[depth - 1]
        kids: list[tuple[int, int]] = []        # (parent, how many)
        room = width
        for i, parent in enumerate(row):
            left = len(row) - i - 1              # keep one child for each parent still to come
            k = max(1, min(rng.randint(lo, hi), room - left))
            kids.append((parent, k))
            room -= k
        n = sum(k for _, k in kids)
        nxt, i = [], 0
        for parent, k in kids:
            for _ in range(k):
                nxt.append(t.add((i - (n - 1) / 2) * sx, depth * sy, parent))
                i += 1
        row = nxt
    return t


def zigzag(p: dict, rng: random.Random) -> Tree:
    """Chains that swing left and right as they go down; several can run side by side."""
    length, swing, lanes = p.get("length", 8), p.get("swing", 0.8), p.get("lanes", 1)
    cross = p.get("cross_every", 0)              # 0: lanes never meet; n: a link every n steps
    gap = p.get("lane_gap", 2 * swing + 1.2)
    step = p.get("step", 1.0)
    t = Tree("zigzag")
    start = t.add((lanes - 1) * gap / 2, -step)
    lane_nodes = []
    for lane in range(lanes):
        prev, ids = start, []
        for i in range(length):
            x = lane * gap + (swing if i % 2 else -swing)   # every lane swings the same way, so none cross
            prev = t.add(x, i * step, prev)
            ids.append(prev)
        lane_nodes.append(ids)
    if cross:
        for lane in range(lanes - 1):
            for i in range(cross - 1, length, cross):
                t.link(lane_nodes[lane][i], lane_nodes[lane + 1][i])
    return t


def spine(p: dict, rng: random.Random) -> Tree:
    """A straight trunk with side branches hanging off it."""
    length, count = p.get("length", 8), p.get("branches", 3)
    lo, hi = _range(p.get("branch_length", [1, 3]))
    plo, phi = _range(p.get("per_node", 1))          # branches on one trunk node
    clo, chi = _range(p.get("branch_children", 1))   # 1: a plain line; 2+: the branch forks
    sides = {"left": [-1], "right": [1]}.get(p.get("sides", "both"), [-1, 1])
    step, out = p.get("step", 1.0), p.get("branch_step", 1.0)   # trunk spacing; sideways per branch node
    drop = p.get("branch_drop", 0.35)                           # how far below its trunk node a branch starts
    t = Tree("spine")
    trunk = [t.add(0, 0)]
    for i in range(1, length):
        trunk.append(t.add(0, i * step, trunk[-1]))
    spots = rng.sample(range(1, length), min(count, length - 1))
    ROW = p.get("branch_row", 0.7)                    # vertical room one leaf of a branch takes

    def grow(left: int) -> list:
        """A branch as nested lists: each node is the list of its children."""
        if left <= 0:
            return []
        return [grow(left - 1) for _ in range(rng.randint(clo, chi))]

    def leaves(sub: list) -> int:
        return max(1, sum(leaves(c) for c in sub))

    def place(sub: list, parent: int, side: int, depth: int, top: float) -> None:
        """Each node sits in the middle of the rows its leaves take, so nothing overlaps."""
        for c in sub:
            h = leaves(c) * ROW
            nid = t.add(side * depth * out, top + h / 2 - ROW / 2, parent)
            place(c, nid, side, depth + 1, top)
            top += h

    free = {-1: 0.0, 1: 0.0}                          # first free row on each side
    k = 0
    for at in sorted(spots):
        for _ in range(rng.randint(plo, phi)):
            side = sides[k % len(sides)]
            k += 1
            branch = [grow(rng.randint(lo, hi) - 1)]
            top = max(at * step + drop, free[side])
            place(branch, trunk[at], side, 1, top)
            free[side] = top + leaves(branch) * ROW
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


SHAPES = {"branch": branch, "zigzag": zigzag, "spine": spine, "ring": ring}


def build(shape: str, params: dict, seed: int = 0) -> Tree:
    if shape not in SHAPES:
        raise ValueError(f"unknown shape {shape!r}; one of {', '.join(SHAPES)}")
    seen = _Seen(params)
    t = SHAPES[shape](seen, random.Random(seed))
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
