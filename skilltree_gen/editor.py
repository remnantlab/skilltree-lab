"""skilltree edit tree.toml: drag, add, link and take away nodes in a browser page; Save writes the hand fixes back.
A file of [[tree]] blocks opens every tree at once, and lines between trees go to links."""
from __future__ import annotations

import json
import math
import re
import threading
import tomllib
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from .shapes import build_file
from .svg import UNIT, colour, mark

KEYS = ("move", "place", "joins", "add", "remove", "cut")      # what the page edits; everything else is left alone
DICTS = ("move", "place", "add")
_BARE = re.compile(r"^[A-Za-z0-9_-]+$")
_NEW = re.compile(r"^n(\d+)$")                                 # the names the page gives new nodes


def hand_of(cfg: dict) -> dict:
    """The page's part of a file: per tree the KEYS (and at, for blocks), plus links between trees."""
    def one(c: dict) -> dict:
        return {k: c.get(k, {} if k in DICTS else []) for k in KEYS}
    if "tree" in cfg:
        return {"multi": True, "links": cfg.get("links", []),
                "trees": [{**one(tc), "name": tc.get("name"), "at": tc.get("at", [0, 0])} for tc in cfg["tree"]]}
    return {"multi": False, "links": [], "trees": [{**one(cfg), "name": None}]}


def merged(cfg: dict, hand: dict) -> dict:
    """The file's settings with the page's hand fixes in place of the file's."""
    def put(dst: dict, h: dict, keys) -> None:
        for k in keys:
            if h.get(k):
                dst[k] = h[k]
            else:
                dst.pop(k, None)
    cfg = dict(cfg)
    if "tree" in cfg:
        if len(hand["trees"]) != len(cfg["tree"]):
            raise ValueError("the file's trees changed; press Reset")
        cfg["tree"] = [dict(tc) for tc in cfg["tree"]]
        for tc, h in zip(cfg["tree"], hand["trees"]):
            put(tc, h, KEYS + ("at",))
        put(cfg, hand, ("links",))
    else:
        put(cfg, hand["trees"][0], KEYS)
    return cfg


def renumber(hand: dict, t) -> bool:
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
        if all(a == b for a, b in names.items()) or taken & set(names.values()):
            continue
        changed = True
        r = lambda lb: names.get(lb, lb)
        h["add"] = {r(k): v for k, v in h["add"].items()}
        h["move"] = {r(k): v for k, v in h["move"].items()}
        h["place"] = {r(k): v for k, v in h["place"].items()}
        h["joins"] = [[r(a), r(b)] for a, b in h["joins"]]
        h["cut"] = [[r(a), r(b)] for a, b in h["cut"]]
        if pre:
            rf = lambda lb: pre + r(lb[len(pre):]) if lb.startswith(pre) else lb
            hand["links"] = [[rf(a), rf(b)] for a, b in hand["links"]]
    return changed


def tree_data(cfg: dict, hand: dict) -> dict:
    """Build every tree with the page's hand fixes, renumbering new nodes first if their order is off."""
    t = build_file(merged(cfg, hand))
    if renumber(hand, t):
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
        nodes.append({"id": n.id, "x": n.x, "y": n.y, "label": n.label, "local": local,
                      "tree": names.index(name) if hand["multi"] else 0,
                      "mark": mark(n.look, n.ratio, 0, 0, colour(n, t, top), f"{n.label} tier {n.tier}")})
    return {"unit": UNIT, "warnings": t.warnings, "edges": edges, "nodes": nodes}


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
    """The file with the page's lines in place of its own; every other line stays as it was."""
    lines = text.splitlines()
    heads = [i for i, ln in enumerate(lines) if re.match(r"\s*\[", ln)]
    blocks = [i for i in heads if re.match(r"\s*\[\[tree\]\]\s*(#.*)?$", lines[i])]
    if not blocks:   # one tree: its keys must come before any [table]
        end = heads[0] if heads else len(lines)
        h = hand["trees"][0]
        return "\n".join(_rewrite(lines[:end], {k: h[k] for k in KEYS}) + lines[end:]) + "\n"
    if blocks != heads:
        raise ValueError("a file of [[tree]] blocks may hold no other [table]; write it inline to save from the editor")
    out = _rewrite(lines[:blocks[0]], {"links": hand["links"]})
    for h, s, e in zip(hand["trees"], blocks, blocks[1:] + [len(lines)]):
        at = h["at"] if any(h["at"]) else None    # at = [0, 0] is the default: no line for it
        out += [lines[s]] + _rewrite(lines[s + 1:e], {**{k: h[k] for k in KEYS}, "at": at})
    return "\n".join(out) + "\n"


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

        def do_GET(self):
            if self.path == "/":
                return self.send(200, page, "text/html")
            if self.path == "/state":
                try:
                    cfg = tomllib.loads(path.read_text(encoding="utf-8"))
                    hand = hand_of(cfg)
                    return self.send(200, {"file": path.name, "tree": tree_data(cfg, hand), "hand": hand})
                except (ValueError, tomllib.TOMLDecodeError) as e:
                    return self.send(200, {"error": str(e)})
            self.send(404, "{}")

        def do_POST(self):
            if self.path != "/build":
                return self.send(404, "{}")
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                text = path.read_text(encoding="utf-8")
                cfg, hand = tomllib.loads(text), req["hand"]
                tree = tree_data(cfg, hand)          # may renumber new nodes in hand
                if req.get("save"):
                    path.write_text(write_back(text, hand), encoding="utf-8")
                self.send(200, {"tree": tree, "hand": hand, "saved": bool(req.get("save"))})
            except (ValueError, KeyError, TypeError, tomllib.TOMLDecodeError) as e:
                self.send(200, {"error": str(e)})

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)   # this machine only
    if open_page:
        threading.Timer(0.3, webbrowser.open, [f"http://127.0.0.1:{srv.server_port}/"]).start()
    return srv
