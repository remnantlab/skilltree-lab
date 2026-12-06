"""Star figures for the constellation shape: the 88 real ones, or ones you draw.

The real lines are Sky & Telescope's, the ones on the IAU's constellation
charts (data/snt.lines.json), and the asterisms are Stellarium's western ones
(data/asterisms.lines.json); both CC BY-SA, see data/NOTICE. Star positions
come from d3-celestial (BSD-3-Clause, data/LICENSE.d3-celestial).
tools/build_figures.py rebuilds both files. A figure here is plain
geometry: star positions on the page (y grows downward), the lines between
them, and the star the figure starts from.
"""
from __future__ import annotations

import json
import math
import random
from importlib import resources

Figure = tuple[list[tuple[float, float]], list[list[int]], int]   # stars, strokes (stars in drawing order), start


def real_names() -> list[str]:
    return sorted(_real())


def asterism_names() -> list[str]:
    return sorted(_real("asterisms"))


def strokes_of(name: str) -> list[int]:
    """Stars in each stroke of a real figure, for choosing parts with {name, strokes}."""
    return [len(st) for st in _project(_real()[name.lower()])[1]]


def _keep(stars, strokes, chosen: list[int], name: str):
    """Only the chosen strokes, numbered from 1, and only the stars they use."""
    if any(not 1 <= c <= len(strokes) for c in chosen):
        raise ValueError(f"figure {name}: strokes run from 1 to {len(strokes)}")
    picked = [strokes[c - 1] for c in chosen]
    used = sorted({i for st in picked for i in st})
    new = {old: k for k, old in enumerate(used)}
    return [stars[i] for i in used], [[new[i] for i in st] for st in picked]


_cache: dict[str, dict[str, list]] = {}


def _real(kind: str = "snt") -> dict[str, list]:
    if kind not in _cache:
        text = resources.files("skilltree_gen").joinpath(f"data/{kind}.lines.json").read_text("utf-8")
        _cache[kind] = {}
        for f in json.loads(text)["features"]:
            _cache[kind].setdefault(f["id"].lower(), []).extend(f["geometry"]["coordinates"])
    return _cache[kind]


def _project(lines: list) -> tuple[list[tuple[float, float]], list[list[int]]]:
    """Sky lines (RA, Dec in degrees) to page stars and strokes, as seen looking up: east on the left."""
    keys: dict[tuple[float, float], int] = {}
    sky: list[tuple[float, float]] = []
    strokes: list[list[int]] = []
    for line in lines:
        ids: list[int] = []
        for ra, dec in line:
            k = (round(ra, 3), round(dec, 3))
            if k not in keys:
                keys[k] = len(sky)
                sky.append((math.radians(ra), math.radians(dec)))
            if not ids or ids[-1] != keys[k]:
                ids.append(keys[k])
        if len(ids) > 1:
            strokes.append(ids)
    vx = sum(math.cos(d) * math.cos(r) for r, d in sky)
    vy = sum(math.cos(d) * math.sin(r) for r, d in sky)
    vz = sum(math.sin(d) for _, d in sky)
    r0, d0 = math.atan2(vy, vx), math.atan2(vz, math.hypot(vx, vy))
    page = []
    for r, d in sky:   # gnomonic projection about the figure's middle
        c = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(r - r0)
        xi = math.cos(d) * math.sin(r - r0) / c
        eta = (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(r - r0)) / c
        page.append((-xi, -eta))
    return page, strokes


def _start(strokes: list[list[int]]) -> int:
    """The first line end drawn, so the figure starts at a tip with one arm; failing that (all loops),
    the first star drawn where no more than two lines meet (a start holds at most two arms)."""
    deg: dict[int, int] = {}
    for st in strokes:
        for a, b in zip(st, st[1:]):
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
    drawn = [i for st in strokes for i in st]
    return next((i for i in drawn if deg[i] == 1), next((i for i in drawn if deg[i] <= 2), drawn[0]))


def pick(v, rng: random.Random) -> list[Figure]:
    """figure = "ori", "random", a drawn figure {stars = [[x, y], ...], lines = [[0, 1], ...], start = 0},
    or a list of those."""
    out = []
    for f in v if isinstance(v, list) else [v]:
        if isinstance(f, dict) and "name" in f:      # part of a real figure: {name = "ori", strokes = [1, 2]}
            if set(f) - {"name", "strokes"}:
                raise ValueError(f"figure {f}: name and strokes only")
            name = str(f["name"]).lower()
            if name not in _real():
                raise ValueError(f"figure {f['name']!r}: not a constellation")
            stars, strokes = _keep(*_project(_real()[name]), list(f.get("strokes") or range(1, len(strokes_of(name)) + 1)), name)
            out.append((stars, strokes, _start(strokes)))
            continue
        if isinstance(f, dict):
            extra = set(f) - {"stars", "lines", "start"}
            if extra or "stars" not in f or "lines" not in f:
                raise ValueError(f"figure {f}: needs stars and lines, may have start")
            stars = [(float(x), float(y)) for x, y in f["stars"]]
            lines = [(int(a), int(b)) for a, b in f["lines"]]
            if any(not 0 <= i < len(stars) for ab in lines for i in ab):
                raise ValueError(f"figure: a line names a star that is not there ({len(stars)} stars)")
            strokes = [[a, b] for a, b in lines]   # the order lines are written is the drawing order
            out.append((stars, strokes, int(f.get("start", _start(strokes)))))
            continue
        name = str(f).lower()
        if name in _real("asterisms"):
            stars, strokes = _project(_real("asterisms")[name])
            out.append((stars, strokes, _start(strokes)))
            continue
        if name == "random":
            name = rng.choice(real_names())
        if name not in _real():
            raise ValueError(f"figure {f!r}: not a constellation or asterism (skilltree figures lists them)")
        stars, strokes = _project(_real()[name])
        out.append((stars, strokes, _start(strokes)))
    return out


def trace(path: str, erode: int = 5, threshold: int = 128) -> dict:
    """Trial: read a drawing (round stars, thinner lines, light on dark or dark on light) into a figure.

    Stars are blobs that survive shaving `erode` pixels off every edge; a line is drawn between two
    stars when nearly every pixel on the straight path between them is marked and no third star sits
    on it. Needs Pillow (pip install skilltree-gen[trace]).
    """
    try:
        from PIL import Image, ImageFilter
    except ImportError as e:
        raise SystemExit("trace needs Pillow: pip install skilltree-gen[trace]") from e
    img = Image.open(path).convert("L")
    if sum(img.getdata()) / (img.width * img.height) > 128:   # dark marks on a light page
        img = img.point(lambda v: 255 - v)
    mask = img.point(lambda v: 255 if v >= threshold else 0)
    core = mask.filter(ImageFilter.MinFilter(erode)) if erode > 1 else mask
    w, h = mask.size
    on, cpx = mask.load(), core.load()
    seen: set[tuple[int, int]] = set()
    blobs: list[tuple[float, float, float]] = []                   # x, y, radius
    for y in range(h):
        for x in range(w):
            if cpx[x, y] and (x, y) not in seen:
                todo, pix = [(x, y)], []
                seen.add((x, y))
                while todo:
                    a, b = todo.pop()
                    pix.append((a, b))
                    for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= q[0] < w and 0 <= q[1] < h and cpx[q] and q not in seen:
                            seen.add(q)
                            todo.append(q)
                cx, cy = sum(a for a, _ in pix) / len(pix), sum(b for _, b in pix) / len(pix)
                blobs.append((cx, cy, math.sqrt(len(pix) / math.pi) + erode / 2))
    if len(blobs) < 2:
        raise SystemExit(f"{path}: found {len(blobs)} star(s); try a smaller --erode")
    lines = []
    for i, (ax, ay, ar) in enumerate(blobs):
        for j in range(i + 1, len(blobs)):
            bx, by, br = blobs[j]
            d = math.hypot(bx - ax, by - ay)
            if any(k not in (i, j) and _near_segment(blobs[k], (ax, ay), (bx, by)) for k in range(len(blobs))):
                continue
            steps = max(2, int(d))
            path_px = [(ax + (bx - ax) * s / steps, ay + (by - ay) * s / steps) for s in range(steps + 1)]
            path_px = [q for q in path_px if math.dist(q, (ax, ay)) > ar and math.dist(q, (bx, by)) > br]
            if path_px and sum(1 for q in path_px if on[int(q[0]), int(q[1])]) >= 0.9 * len(path_px):
                lines.append([i, j])
    lengths = sorted(math.dist(blobs[a][:2], blobs[b][:2]) for a, b in lines) or [1.0]
    unit = lengths[len(lengths) // 2]
    stars = [[round(x / unit, 2), round(y / unit, 2)] for x, y, _ in blobs]
    return {"stars": stars, "lines": lines}


def _near_segment(star, a, b) -> bool:
    x, y, r = star
    ax, ay, bx, by = *a, *b
    vx, vy = bx - ax, by - ay
    k = ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy)
    return 0 < k < 1 and math.hypot(ax + k * vx - x, ay + k * vy - y) < r


def as_toml(fig: dict) -> str:
    stars = ", ".join(f"[{x}, {y}]" for x, y in fig["stars"])
    lines = ", ".join(f"[{a}, {b}]" for a, b in fig["lines"])
    return f"[figure]\nstars = [{stars}]\nlines = [{lines}]\n"
