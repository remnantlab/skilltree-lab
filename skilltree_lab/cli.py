"""skilltree gen tree.toml -o out/  ->  out/tree.json, out/tree.svg"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

from .figures import as_toml, asterism_names, real_names, strokes_of, trace
from .shapes import SHAPES, build_file
from .svg import render


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="skilltree", description="Lay out a skill tree from a shape and its counts.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen", help="write tree.json and tree.svg")
    g.add_argument("config", help="a .toml file: shape = \"branch\", seed, and the shape's counts")
    g.add_argument("-o", "--out", default=".", help="output folder (default: here)")
    sub.add_parser("shapes", help="list the shapes")
    fg = sub.add_parser("figures", help="list the real constellations figure = can name, or one figure's strokes")
    fg.add_argument("name", nargs="?", help="show this figure's strokes (stars in each), to pick parts")
    tr = sub.add_parser("trace", help="trial: read a drawn figure from a picture and print it as TOML")
    tr.add_argument("picture")
    tr.add_argument("--erode", type=int, default=5, help="pixels shaved to tell stars from lines (default 5)")
    ed = sub.add_parser("edit", help="drag nodes and link them in a browser page; saving writes move, place and joins")
    ed.add_argument("config")
    ed.add_argument("--port", type=int, default=0, help="default: any free port")
    a = ap.parse_args(argv)

    if a.cmd == "edit":
        from .editor import serve
        srv = serve(a.config, a.port)
        print(f"editing {a.config} at http://127.0.0.1:{srv.server_port}/  (Ctrl+C to stop)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0

    if a.cmd == "shapes":
        for name, fn in SHAPES.items():
            print(f"{name:8} {fn.__doc__.splitlines()[0]}")
        return 0

    if a.cmd == "figures":
        if a.name:
            for i, n in enumerate(strokes_of(a.name), 1):
                print(f"stroke {i}: {n} stars")
        else:
            print("constellations:", " ".join(real_names()))
            print("asterisms:", " ".join(asterism_names()))
        return 0
    if a.cmd == "trace":
        print(as_toml(trace(a.picture, a.erode)), end="")
        return 0

    cfg = tomllib.loads(Path(a.config).read_text(encoding="utf-8"))
    seed = cfg.get("seed")
    try:
        t = build_file(cfg)
    except ValueError as e:
        sys.exit(f"{a.config}: {e}")
    for w in t.warnings:
        print(f"warning: {w}", file=sys.stderr)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = {"shape": t.shape, "seed": seed,
            "nodes": [{"id": n.id, "x": round(n.x, 3), "y": round(n.y, 3), "tier": n.tier, "label": n.label,
                       "shape": n.look, "ratio": list(n.ratio), "cost": n.cost,
                       "needs": [t.nodes[a].label for a, b in t.edges if b == n.id], "need_all": n.need_all}
                      for n in t.nodes],
            "edges": [list(e) for e in t.edges], "starts": t.starts}
    (out / "tree.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    (out / "tree.svg").write_text(render(t), encoding="utf-8")
    print(f"{t.shape}: {len(t.nodes)} nodes, {len(t.edges)} edges, {max(n.tier for n in t.nodes)} tiers -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
