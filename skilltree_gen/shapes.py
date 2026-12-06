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
                nxt.append(t.add(i - (n - 1) / 2, depth, parent))
                i += 1
        row = nxt
    return t


def zigzag(p: dict, rng: random.Random) -> Tree:
    """Chains that swing left and right as they go down; several can run side by side."""
    length, swing, lanes = p.get("length", 8), p.get("swing", 0.8), p.get("lanes", 1)
    cross = p.get("cross_every", 0)              # 0: lanes never meet; n: a link every n steps
    gap = 2 * swing + 1.2
    t = Tree("zigzag")
    start = t.add((lanes - 1) * gap / 2, -1)
    lane_nodes = []
    for lane in range(lanes):
        prev, ids = start, []
        for i in range(length):
            x = lane * gap + (swing if i % 2 else -swing)   # every lane swings the same way, so none cross
            prev = t.add(x, i, prev)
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
    t = Tree("spine")
    trunk = [t.add(0, 0)]
    for i in range(1, length):
        trunk.append(t.add(0, i, trunk[-1]))
    spots = rng.sample(range(1, length), min(count, length - 1))
    ROW = 0.7                                         # vertical room one leaf of a branch takes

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
            nid = t.add(side * depth, top + h / 2 - ROW / 2, parent)
            place(c, nid, side, depth + 1, top)
            top += h

    free = {-1: 0.0, 1: 0.0}                          # first free row on each side
    k = 0
    for at in sorted(spots):
        for _ in range(rng.randint(plo, phi)):
            side = sides[k % len(sides)]
            k += 1
            branch = [grow(rng.randint(lo, hi) - 1)]
            top = max(at + 0.35, free[side])
            place(branch, trunk[at], side, 1, top)
            free[side] = top + leaves(branch) * ROW
    return t


def ring(p: dict, rng: random.Random) -> Tree:
    """Rings round a centre, arms reaching out from the outer ring, and bridges
    of parallel lanes between neighbouring arms."""
    rings, per = p.get("rings", 2), p.get("ring_nodes", 6)
    arms, arm_len = p.get("arms", 3), p.get("arm_length", 4)
    lanes, steps = min(p.get("bridge_lanes", 2), arm_len), p.get("bridge_steps", 3)
    t = Tree("ring")
    centre = t.add(0, 0)
    ring_ids: list[list[int]] = []
    for r in range(1, rings + 1):
        n = per * r                                  # outer rings hold more nodes
        ids = [t.add(r * math.cos(a), r * math.sin(a))
               for a in (2 * math.pi * i / n - math.pi / 2 for i in range(n))]
        for i in range(n):
            t.link(ids[i], ids[(i + 1) % n])
        if r == 1:
            spokes = min(p.get("centre_links", arms), n)
            for i in range(spokes):
                t.link(centre, ids[i * n // spokes])
        else:
            inner = ring_ids[-1]
            for i, node in enumerate(inner):
                t.link(node, ids[i * n // len(inner)])
        ring_ids.append(ids)
    outer = ring_ids[-1]
    arm_ids: list[list[int]] = []
    for a in range(arms):
        ang = 2 * math.pi * a / arms - math.pi / 2
        prev = outer[round(a * len(outer) / arms) % len(outer)]
        ids = []
        for j in range(arm_len):
            r = rings + 1 + j
            prev = t.add(r * math.cos(ang), r * math.sin(ang), prev)
            ids.append(prev)
        arm_ids.append(ids)
    if arms > 1:
        for a in range(arms):
            b = (a + 1) % arms
            a0 = 2 * math.pi * a / arms - math.pi / 2
            span = 2 * math.pi / arms
            for lane in range(lanes):
                j = arm_len - lanes + lane              # lanes hang off the outer part of the arms
                r = rings + 1 + j
                prev = arm_ids[a][j]
                for s in range(1, steps + 1):
                    ang = a0 + span * s / (steps + 1)
                    prev = t.add(r * math.cos(ang), r * math.sin(ang), prev)
                t.link(prev, arm_ids[b][j])
    return t


SHAPES = {"branch": branch, "zigzag": zigzag, "spine": spine, "ring": ring}


def build(shape: str, params: dict, seed: int = 0) -> Tree:
    if shape not in SHAPES:
        raise ValueError(f"unknown shape {shape!r}; one of {', '.join(SHAPES)}")
    t = SHAPES[shape](params, random.Random(seed))
    t.set_tiers()
    return t
