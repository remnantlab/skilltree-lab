"""skilltree edit tree.toml: drag, add, link and take away nodes in a browser page; Save writes the hand fixes back.
A file of [[tree]] blocks opens every tree at once, and lines between trees go to links."""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import tomllib
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from .shapes import BY_LABEL, LOOKS, SHAPES, build_file, stamp
from .svg import UNIT, colour, mark

KEYS = ("move", "place", "joins", "add", "remove", "cut", "shift", "node_shapes")   # what the page edits; the rest stays
DICTS = ("move", "place", "add", "shift", "node_shapes")
_BARE = re.compile(r"^[A-Za-z0-9_-]+$")
_NEW = re.compile(r"^n(\d+)$")                                 # the names the page gives new nodes


def _split(cfg: dict, name=None) -> dict:
    """One tree's settings as the page holds them: its hand fixes apart from the rest."""
    return {**{k: cfg.get(k, {} if k in DICTS else []) for k in KEYS}, "name": name if name is not None else cfg.get("name"),
            "at": cfg.get("at", [0, 0]), "settings": None}


def hand_of(cfg: dict) -> dict:
    """The page's part of a file: per tree its hand fixes (and at), where it comes from, plus links between trees.
    src is the tree's block in the file (0 for a file of one tree); a tree added on the page has src None and
    carries its own settings."""
    if "tree" in cfg:
        return {"multi": True, "links": cfg.get("links", []),
                "trees": [{**_split(tc), "src": i} for i, tc in enumerate(cfg["tree"])]}
    return {"multi": False, "links": [], "trees": [{**_split(cfg), "name": None, "src": 0}]}


def parse(text: str, stem: str) -> dict:
    """Another file's trees, ready to join the page's: each with settings of its own, src None."""
    cfg = tomllib.loads(text)
    if "tree" in cfg:
        trees = [dict(tc) for tc in cfg["tree"]]
        links = cfg.get("links", [])
    else:
        trees = [{**{k: v for k, v in cfg.items() if k != "links"}, "name": re.sub(r"[^A-Za-z0-9_-]", "_", stem) or "tree"}]
        links = []
    out = []
    for tc in trees:
        t = _split(tc)
        t["settings"] = {k: v for k, v in tc.items() if k not in KEYS + ("name", "at")}
        t["src"] = None
        out.append(t)
    return {"trees": out, "links": links}


def _fill(hand: dict) -> None:
    """Every key in place, so a page or a test that leaves an empty one out reads the same."""
    hand.setdefault("links", [])
    for h in hand["trees"]:
        for k in KEYS:
            h.setdefault(k, {} if k in DICTS else [])
        h.setdefault("at", [0, 0])


def merged(cfg: dict, hand: dict) -> dict:
    """The settings the page stands for: the file's trees it kept, the trees it added, with its hand fixes."""
    _fill(hand)
    def put(dst: dict, h: dict, keys) -> None:
        for k in keys:
            if h.get(k):
                dst[k] = h[k]
            else:
                dst.pop(k, None)
    blocks = cfg.get("tree")

    def base(h: dict) -> dict:
        if h.get("settings") is not None:
            return dict(h["settings"])
        if blocks is None:
            return {k: v for k, v in cfg.items() if k != "links"}
        if not 0 <= h["src"] < len(blocks):
            raise ValueError("the file's trees changed; press Reset")
        return dict(blocks[h["src"]])
    if not hand["multi"]:
        out = base(hand["trees"][0])
        put(out, hand["trees"][0], KEYS)
        return out
    if not hand["trees"]:
        raise ValueError("at least one tree stays")
    trees = []
    for h in hand["trees"]:
        tc = base(h)
        tc["name"] = h["name"]
        put(tc, h, KEYS + ("at",))
        trees.append(tc)
    return {"tree": trees, **({"links": hand["links"]} if hand["links"] else {})}


def _named(settings: dict) -> set[str]:
    """Labels a tree's other settings name, which renumbering cannot follow."""
    out = set(settings.get("node_costs", {})) | set(settings.get("need_all", []))
    out |= {g.get("at") for g in settings.get("grow", []) if isinstance(g, dict)}
    out |= {lb for pair in settings.get("meet", []) for lb in pair}
    return out


def renumber(hand: dict, t, settings: list[dict]) -> bool:
    """New nodes (n1, n2...) numbered outward along their lines, nearest the start first, so a line drawn
    n3-n1-n2 out from the start reads n1-n2-n3. Renames them everywhere in hand; True if any changed."""
    tier = {n.label: n.tier for n in t.nodes}
    changed = False
    for h in hand["trees"]:
        pre = f"{h['name']}." if hand["multi"] else ""
        new = sorted((lb for lb in h["add"] if _NEW.match(lb)),
                     key=lambda lb: (tier.get(pre + lb, -1) if tier.get(pre + lb, -1) >= 0 else math.inf,
                                     int(_NEW.match(lb).group(1))))
        names = {old: f"n{i}" for i, old in enumerate(new, 1)}
        taken = {lb[len(pre):] for lb in tier if lb.startswith(pre)} - set(h["add"])   # arm n of a 14-arm shape
        if all(a == b for a, b in names.items()) or taken & set(names.values()) or \
                _named(settings[hand["trees"].index(h)]) & set(names):   # node_costs = {n3 = ...} would go astray
            continue
        changed = True
        r = lambda lb: names.get(lb, lb)
        h["add"] = {r(k): v for k, v in h["add"].items()}
        h["move"] = {r(k): v for k, v in h["move"].items()}
        h["place"] = {r(k): v for k, v in h["place"].items()}
        h["shift"] = {r(k): v for k, v in h["shift"].items()}
        h["node_shapes"] = {r(k): v for k, v in h["node_shapes"].items()}
        h["joins"] = [[r(a), r(b)] for a, b in h["joins"]]
        h["cut"] = [[r(a), r(b)] for a, b in h["cut"]]
        if pre:
            rf = lambda lb: pre + r(lb[len(pre):]) if lb.startswith(pre) else lb
            hand["links"] = [[rf(a), rf(b)] for a, b in hand["links"]]
    return changed


def tree_data(cfg: dict, hand: dict) -> dict:
    """Build every tree with the page's hand fixes, renumbering new nodes first if their order is off."""
    m = merged(cfg, hand)
    t = build_file(m)
    if renumber(hand, t, m.get("tree", [m])):
        t = build_file(merged(cfg, hand))
    top = max(n.tier for n in t.nodes) or 1
    seen: set[int] = set()
    edges = []
    for a, b in t.edges:
        edges.append([a, b, b in seen])         # a second line into a node is a join
        seen.add(b)
    names = [h["name"] for h in hand["trees"]]
    nodes = []
    for n in t.nodes:
        name, _, local = n.label.rpartition(".") if hand["multi"] else (None, "", n.label)
        nodes.append({"id": n.id, "x": n.x, "y": n.y, "label": n.label, "local": local, "look": n.look, "ratio": list(n.ratio),
                      "tree": names.index(name) if hand["multi"] else 0,
                      "mark": mark(n.look, n.ratio, 0, 0, colour(n, t, top), f"{n.label} tier {n.tier}")})
    ratios = [list(tc.get("node_ratio", [1, 1])) for tc in m.get("tree", [m])]   # each tree's default, for the node panel
    return {"unit": UNIT, "warnings": t.warnings, "edges": edges, "nodes": nodes, "ratios": ratios}


def _value(v) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k if _BARE.match(k) else json.dumps(k)} = {_value(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_value(x) for x in v) + "]"
    if isinstance(v, float):
        return repr(round(v, 3))
    return json.dumps(v)


def _rewrite(seg: list[str], values: dict) -> list[str]:
    """seg with the lines of values' keys taken out and the new ones put at its end (before blank lines)."""
    out = []
    for line in seg:
        m = re.match(r"\s*(\w+)\s*=", line)
        if m and m.group(1) in values:
            body = line.split("=", 1)[1]
            if body.count("[") + body.count("{") != body.count("]") + body.count("}"):
                # shortcut: only one-line values are rewritten; a value spread over lines would need a TOML writer
                raise ValueError(f"{m.group(1)} runs over several lines; put it on one line to save from the editor")
            continue
        out.append(line)
    at = len(out)
    while at > 0 and not out[at - 1].strip():
        at -= 1
    out[at:at] = [f"{k} = {_value(v)}" for k, v in values.items() if v]
    return out


def write_back(text: str, hand: dict) -> str:
    """The file with the page's lines in place of its own; every other line stays as it was. Trees the page took
    away lose their block, trees it added get one, and a file of one tree that got a second becomes blocks."""
    _fill(hand)
    lines = text.splitlines()
    heads = [i for i, ln in enumerate(lines) if re.match(r"\s*\[", ln)]
    blocks = [i for i in heads if re.match(r"\s*\[\[tree\]\]\s*(#.*)?$", lines[i])]
    if not hand["multi"]:   # one tree: its keys must come before any [table]
        end = heads[0] if heads else len(lines)
        h = hand["trees"][0]
        return "\n".join(_rewrite(lines[:end], {**{k: h[k] for k in KEYS}, "made_with": h.get("made_with")})
                         + lines[end:]) + "\n"
    if blocks != heads:
        raise ValueError("a file of [[tree]] blocks may hold no other [table]; write it inline to save from the editor")
    if blocks:
        top = lines[:blocks[0]]
        src = {i: (lines[s], lines[s + 1:e]) for i, (s, e) in enumerate(zip(blocks, blocks[1:] + [len(lines)]))}
    else:   # the one tree's settings move into a block of their own; comments above them stay on top
        first = next((i for i, ln in enumerate(lines) if re.match(r"\s*[\w\"-]+\s*=", ln)), len(lines))
        top, src = lines[:first], {0: ("[[tree]]", lines[first:])}
    out = _rewrite(top, {"links": hand["links"]})
    for h in hand["trees"]:
        if h.get("settings") is None:
            head, body = src[h["src"]]
            if not blocks:
                body = [f"name = {json.dumps(h['name'])}"] + body
            else:   # a renamed tree: its name line changes where it stands
                body = [f"name = {json.dumps(h['name'])}" if re.match(r"\s*name\s*=", ln) else ln for ln in body]
        else:
            head = "[[tree]]"
            body = [f"name = {json.dumps(h['name'])}"] + [f"{k if _BARE.match(k) else json.dumps(k)} = {_value(v)}"
                                                         for k, v in h["settings"].items()]
        at = h["at"] if any(h["at"]) else None    # at = [0, 0] is the default: no line for it
        if out and out[-1].strip():
            out.append("")
        out += [head] + _rewrite(body, {**{k: h[k] for k in KEYS}, "at": at, "made_with": h.get("made_with")})
    return "\n".join(out).rstrip("\n") + "\n"


def stamp_trees(cfg: dict, hand: dict) -> None:
    """made_with for every tree that has hand fixes, from the settings that decide its labels; none for the rest."""
    m = merged(cfg, hand)
    for h, tc in zip(hand["trees"], m.get("tree", [m])):
        fixed = any(h.get(k) for k in KEYS) or any(tc.get(k) for k in BY_LABEL - {"made_with"})
        h["made_with"] = stamp(tc) if fixed else None


def version(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def serve(path: str | Path, port: int = 0, open_page: bool = True) -> ThreadingHTTPServer:
    path = Path(path)
    page = resources.files(__package__).joinpath("editor.html").read_text(encoding="utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):   # quiet: the terminal shows only the address
            pass

        def send(self, code: int, body: dict | str, kind: str = "application/json") -> None:
            data = (body if isinstance(body, str) else json.dumps(body)).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def foreign(self) -> bool:
            """A request from another site (or a rebound name) instead of this page: refused, so no web page
            the user has open can read or rewrite the file."""
            me = f"127.0.0.1:{self.server.server_port}"
            origin = self.headers.get("Origin")
            if self.headers.get("Host") != me or (origin is not None and origin != f"http://{me}"):
                self.send(403, {"error": "refused: not the editor page"})
                return True
            return False

        def do_GET(self):
            if self.foreign():
                return
            if self.path == "/":
                return self.send(200, page, "text/html")
            if self.path == "/state":
                try:
                    text = path.read_text(encoding="utf-8")
                    cfg = tomllib.loads(text)
                    hand = hand_of(cfg)
                    return self.send(200, {"file": path.name, "stem": path.stem, "shapes": list(SHAPES), "looks": list(LOOKS),
                                           "version": version(text),
                                           "tree": tree_data(cfg, hand), "hand": hand})
                except (ValueError, tomllib.TOMLDecodeError) as e:
                    return self.send(200, {"error": str(e)})
            self.send(404, "{}")

        def do_POST(self):
            if self.foreign():
                return
            if self.path not in ("/build", "/parse"):
                return self.send(404, "{}")
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                if self.path == "/parse":     # a file the page read from disk, to bring in as more trees
                    return self.send(200, parse(req["text"], req.get("stem", "tree")))
                text = path.read_text(encoding="utf-8")
                if req.get("version") != version(text):   # the page's trees map to blocks of the text it loaded
                    raise ValueError(f"{path.name} changed on disk since it was opened; press Reset (unsaved work is lost)")
                cfg, hand = tomllib.loads(text), req["hand"]
                tree = tree_data(cfg, hand)          # may renumber new nodes in hand
                if req.get("save"):
                    stamp_trees(cfg, hand)
                    text = write_back(text, hand)
                    path.write_text(text, encoding="utf-8")
                self.send(200, {"tree": tree, "hand": hand, "saved": bool(req.get("save")), "version": version(text)})
            except (ValueError, KeyError, TypeError, tomllib.TOMLDecodeError) as e:
                self.send(200, {"error": str(e)})

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)   # this machine only
    if open_page:
        threading.Timer(0.3, webbrowser.open, [f"http://127.0.0.1:{srv.server_port}/"]).start()
    return srv
