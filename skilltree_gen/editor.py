"""skilltree edit tree.toml: drag nodes and link them in a browser page; saving writes move, place and joins back."""
from __future__ import annotations

import json
import re
import threading
import tomllib
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from .shapes import build
from .svg import UNIT, colour, mark

KEYS = ("move", "place", "joins", "add", "remove", "cut")      # what the page edits; everything else in the file is left alone
DICTS = ("move", "place", "add")
_BARE = re.compile(r"^[A-Za-z0-9_-]+$")


def tree_data(cfg: dict, hand: dict) -> dict:
    """Build the tree from the file's settings with the page's move, place and joins in their place."""
    cfg = {**cfg, **{k: v for k, v in hand.items() if v}}
    for k in KEYS:
        if not hand.get(k):
            cfg.pop(k, None)
    shape, seed = cfg.pop("shape", None), cfg.pop("seed", 0)
    if not shape:
        raise ValueError("no shape in the file")
    t = build(shape, cfg, seed)
    top = max(n.tier for n in t.nodes) or 1
    seen: set[int] = set()
    edges = []
    for a, b in t.edges:
        edges.append([a, b, b in seen])         # a second line into a node is a join
        seen.add(b)
    return {"unit": UNIT, "warnings": t.warnings, "edges": edges,
            "nodes": [{"id": n.id, "x": n.x, "y": n.y, "label": n.label,
                       "mark": mark(n.look, n.ratio, 0, 0, colour(n, t, top), f"{n.label} tier {n.tier}")}
                      for n in t.nodes]}


def _value(v) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k if _BARE.match(k) else json.dumps(k)} = {_value(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_value(x) for x in v) + "]"
    if isinstance(v, float):
        return repr(round(v, 3))
    return json.dumps(v)


def write_back(text: str, hand: dict) -> str:
    """The file with its move, place and joins lines replaced by the page's; other lines stay as they were."""
    lines = text.splitlines()
    out, first_table = [], None
    for line in lines:
        m = re.match(r"\s*(\w+)\s*=", line)
        if m and m.group(1) in KEYS and first_table is None:
            body = line.split("=", 1)[1]
            if body.count("[") + body.count("{") != body.count("]") + body.count("}"):
                # shortcut: only one-line values are rewritten; a value spread over lines would need a TOML writer
                raise ValueError(f"{m.group(1)} runs over several lines; put it on one line to save from the editor")
            continue
        if first_table is None and re.match(r"\s*\[", line):
            first_table = len(out)
        out.append(line)
    new = [f"{k} = {_value(hand[k])}" for k in KEYS if hand.get(k)]
    at = len(out) if first_table is None else first_table   # top-level keys must come before any [table]
    while at > 0 and not out[at - 1].strip():
        at -= 1
    out[at:at] = new
    return "\n".join(out) + "\n"


def serve(path: str | Path, port: int = 0, open_page: bool = True) -> ThreadingHTTPServer:
    path = Path(path)
    page = resources.files(__package__).joinpath("editor.html").read_text(encoding="utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):   # quiet: the terminal shows only the address
            pass

        def send(self, code: int, body: str, kind: str = "application/json") -> None:
            data = body.encode("utf-8")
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
                    hand = {k: cfg.get(k, {} if k in DICTS else []) for k in KEYS}
                    return self.send(200, json.dumps({"file": path.name, "hand": hand, "tree": tree_data(cfg, hand)}))
                except (ValueError, tomllib.TOMLDecodeError) as e:
                    return self.send(200, json.dumps({"error": str(e)}))
            self.send(404, "{}")

        def do_POST(self):
            if self.path != "/build":
                return self.send(404, "{}")
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                hand = {k: req.get(k) or ({} if k in DICTS else []) for k in KEYS}
                text = path.read_text(encoding="utf-8")
                tree = tree_data(tomllib.loads(text), hand)
                if req.get("save"):
                    path.write_text(write_back(text, hand), encoding="utf-8")
                self.send(200, json.dumps({"tree": tree, "saved": bool(req.get("save"))}))
            except (ValueError, KeyError, TypeError, tomllib.TOMLDecodeError) as e:
                self.send(200, json.dumps({"error": str(e)}))

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)   # this machine only
    if open_page:
        threading.Timer(0.3, webbrowser.open, [f"http://127.0.0.1:{srv.server_port}/"]).start()
    return srv
