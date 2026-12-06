"""Star figures for the constellation shape: the 88 real ones, or ones you draw.

The real lines come from d3-celestial (data/constellations.lines.json,
BSD-3-Clause, see data/LICENSE.d3-celestial). A figure here is plain
geometry: star positions on the page (y grows downward), the lines between
them, and the star the figure starts from.
"""
from __future__ import annotations

import json
import math
import random
from importlib import resources

Figure = tuple[list[tuple[float, float]], list[tuple[int, int]], int]   # stars, lines, start


def real_names() -> list[str]:
    return sorted(_real())


_cache: dict[str, list] = {}


def _real() -> dict[str, list]:
    if not _cache:
        text = resources.files("skilltree_gen").joinpath("data/constellations.lines.json").read_text("utf-8")
        for f in json.loads(text)["features"]:
            _cache.setdefault(f["id"].lower(), []).extend(f["geometry"]["coordinates"])
    return _cache


def _project(lines: list) -> tuple[list[tuple[float, float]], list[tuple[int, int]]]:
    """Sky lines (RA, Dec in degrees) to page stars and links, as seen looking up: east on the left."""
    keys: dict[tuple[float, float], int] = {}
    sky: list[tuple[float, float]] = []
    links: set[tuple[int, int]] = set()
    for line in lines:
        ids = []
        for ra, dec in line:
            k = (round(ra, 3), round(dec, 3))
            if k not in keys:
                keys[k] = len(sky)
                sky.append((math.radians(ra), math.radians(dec)))
            ids.append(keys[k])
        links |= {(min(a, b), max(a, b)) for a, b in zip(ids, ids[1:]) if a != b}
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
    return page, sorted(links)


def _start(stars: list[tuple[float, float]], lines: list[tuple[int, int]]) -> int:
    """The topmost end of a line, so the start holds one arm; the topmost star if every star is on a loop."""
    deg = [0] * len(stars)
    for a, b in lines:
        deg[a] += 1
        deg[b] += 1
    ends = [i for i, d in enumerate(deg) if d == 1] or range(len(stars))
    return min(ends, key=lambda i: (stars[i][1], stars[i][0]))


def pick(v, rng: random.Random) -> list[Figure]:
    """figure = "ori", "random", a drawn figure {stars = [[x, y], ...], lines = [[0, 1], ...], start = 0},
    or a list of those."""
    out = []
    for f in v if isinstance(v, list) else [v]:
        if isinstance(f, dict):
            extra = set(f) - {"stars", "lines", "start"}
            if extra or "stars" not in f or "lines" not in f:
                raise ValueError(f"figure {f}: needs stars and lines, may have start")
            stars = [(float(x), float(y)) for x, y in f["stars"]]
            lines = [(int(a), int(b)) for a, b in f["lines"]]
            if any(not 0 <= i < len(stars) for ab in lines for i in ab):
                raise ValueError(f"figure: a line names a star that is not there ({len(stars)} stars)")
            out.append((stars, lines, int(f.get("start", _start(stars, lines)))))
            continue
        name = str(f).lower()
        if name == "random":
            name = rng.choice(real_names())
        if name not in _real():
            raise ValueError(f"figure {f!r}: not a constellation; one of {', '.join(real_names())} or random")
        stars, lines = _project(_real()[name])
        out.append((stars, lines, _start(stars, lines)))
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
