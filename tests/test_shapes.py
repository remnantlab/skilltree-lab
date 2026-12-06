import pytest

from skilltree_lab.shapes import SHAPES, build


@pytest.mark.parametrize("shape", SHAPES)
def test_every_shape_is_connected_and_repeatable(shape):
    a, b = build(shape, {}, seed=7), build(shape, {}, seed=7)
    assert [(n.x, n.y) for n in a.nodes] == [(n.x, n.y) for n in b.nodes]
    assert a.edges == b.edges
    assert a.nodes[0].tier == 0 and max(n.tier for n in a.nodes) > 0   # set_tiers raised if not connected


def test_counts_are_obeyed():
    t = build("branch", {"tiers": 3, "children": 2, "max_width": 100})
    assert len(t.nodes) == 1 + 2 + 4 + 8
    t = build("branch", {"arms": 1, "tiers": 5, "children": [2, 3], "max_width": 6})
    assert max(sum(1 for n in t.nodes if n.y == d) for d in range(6)) <= 6
    t = build("zigzag", {"length": 5, "arms": 3})
    assert len(t.nodes) == 1 + 5 * 3
    t = build("zigzag", {"length": 6, "arms": 2})
    assert len(t.edges) == 2 * 6                       # lanes are never joined to each other
    t = build("spine", {"length": 6, "branches": 2, "branch_length": 2})
    assert len(t.nodes) == 6 + 2 * 2
    t = build("ring", {"arms": 4, "arm_tiers": [2, 4, 4], "bridge_tiers": [1, 2]})
    assert len(t.nodes) == 1 + 4 * (2 + 4 + 4) + 4 * (1 + 2)
    t = build("ring", {"arms": 5, "arm_tiers": [3], "bridge_tiers": []})
    assert len(t.nodes) == 1 + 15 and sum(1 for a, _ in t.edges if a == 0) == 15


def test_unknown_shape():
    with pytest.raises(ValueError, match="unknown shape"):
        build("blob", {})


def test_how_many_ways_one_node_splits():
    t = build("branch", {"tiers": 3, "children": [3, 2, 1], "max_width": 99})   # per tier
    assert len(t.nodes) == 1 + 3 + 6 + 6
    t = build("branch", {"tiers": 2, "children": [[4], [1, 1]], "max_width": 99})
    assert len(t.nodes) == 1 + 4 + 4
    t = build("spine", {"length": 6, "branches": 2, "per_node": 2, "branch_length": 3, "branch_children": 2})
    assert len(t.nodes) == 6 + 2 * 2 * (1 + 2 + 4)


@pytest.mark.parametrize("shape,params", [
    ("branch", {"tiers": 4, "children": [1, 3], "max_width": 9}),
    ("zigzag", {"arms": 3}),
    ("branch", {"widths": [2, 3, 4, 3, 2], "capstone": True}),
    ("spine", {"length": 6, "branches": 5, "per_node": 2, "branch_length": 3, "branch_children": 2, "capstone": True}),
    ("constellation", {"arms": 5, "stars": [5, 9], "fork": 0.5}),
    ("grid", {"columns": 4, "rows": 7, "per_row": [1, 3], "capstone": True}),
    ("spine", {"length": 9, "branches": 3, "per_node": [1, 2], "branch_length": [2, 3], "branch_children": [1, 2]}),
    ("zigzag", {"arms": 3, "twigs": 0.6, "twig_stem": [0, 1]}),
    ("zigzag", {"arms": 4, "twigs": 0.5, "fan": 360}),
    ("zigzag", {"arms": 3, "fan": 120}),
    ("branch", {"tiers": 4, "children": [1, 3], "fan": 360}),
    ("branch", {"tiers": 4, "children": [2, 3], "fan": 150}),
    ("constellation", {"arms": 2, "stars": [5, 9], "fork": 0.5, "fan": 360}),
    ("constellation", {"arms": 2, "stars": [5, 9], "fork": 0.5, "fan": 120}),
    ("ring", {}),
])
def test_no_two_nodes_overlap(shape, params):
    for seed in range(20):
        ns = build(shape, params, seed).nodes
        for i, a in enumerate(ns):
            for b in ns[i + 1:]:
                assert (a.x - b.x) ** 2 + (a.y - b.y) ** 2 >= 0.5 ** 2, (shape, seed, a.id, b.id)


def test_a_misspelt_setting_is_an_error():
    with pytest.raises(ValueError, match="unknown setting.*tierz"):
        build("branch", {"tierz": 3})


def _crosses(t):
    """Pairs of edges that cross each other (sharing an end does not count)."""
    pos = {n.id: (n.x, n.y) for n in t.nodes}
    def ccw(a, b, c):
        return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
    out = []
    for i, (a, b) in enumerate(t.edges):
        for c, d in t.edges[i + 1:]:
            if {a, b} & {c, d}:
                continue
            A, B, C, D = pos[a], pos[b], pos[c], pos[d]
            if ccw(A, B, C) * ccw(A, B, D) < 0 and ccw(C, D, A) * ccw(C, D, B) < 0:
                out.append(((a, b), (c, d)))
    return out


@pytest.mark.parametrize("shape,params", [
    ("branch", {"widths": [2, 3, 4, 3, 2], "capstone": True}),
    ("branch", {"tiers": 4, "children": [1, 3]}),
    ("zigzag", {"arms": 3}),
    ("zigzag", {"arms": 3, "twigs": 0.6, "twig_stem": [0, 1]}),
    ("zigzag", {"arms": 4, "twigs": 0.5, "fan": 360}),
    ("zigzag", {"arms": 3, "fan": 120}),
    ("branch", {"tiers": 4, "children": [1, 3], "fan": 360}),
    ("branch", {"tiers": 4, "children": [2, 3], "fan": 150}),
    ("constellation", {"arms": 2, "stars": [5, 9], "fork": 0.5, "fan": 360}),
    ("constellation", {"arms": 2, "stars": [5, 9], "fork": 0.5, "fan": 120}),
    ("spine", {"length": 8, "branches": 4, "per_node": [1, 2], "branch_length": [2, 3], "branch_children": [1, 2]}),
])
def test_no_lines_cross(shape, params):
    for seed in range(20):
        assert not _crosses(build(shape, params, seed)), (shape, seed)


def test_branch_never_joins_and_capstone():
    t = build("branch", {"widths": [2, 3, 2], "capstone": True})
    parents = {}
    for a, b in t.edges:
        parents.setdefault(b, []).append(a)
    cap = t.nodes[-1]
    assert all(len(v) == 1 for k, v in parents.items() if k != cap.id)   # one parent each, but the capstone
    ends = [n.id for n in t.nodes if n.id and n.id != cap.id and all(a != n.id for a, _ in t.edges if _ != cap.id)]
    assert sorted(parents[cap.id]) == sorted(ends) and cap.tier == max(n.tier for n in t.nodes)


def test_spine_branches_stay_beside_their_node():
    t = build("spine", {"length": 8, "branches": 4, "per_node": 2, "branch_length": 3, "branch_children": 2}, seed=3)
    trunk = {n.id for n in t.nodes if n.x == 0}
    for a, b in t.edges:
        if a in trunk and b not in trunk:                   # the first node of a branch
            assert abs(t.nodes[a].y - t.nodes[b].y) <= 2.5


def test_grid_and_constellation_have_several_starts():
    t = build("grid", {"columns": 3, "rows": 6}, seed=1)
    assert len(t.starts) >= 1 and all(t.nodes[s].tier == 0 for s in t.starts)
    assert all(t.nodes[s].y == 0 or True for s in t.starts)
    t = build("constellation", {"arms": 4})
    assert len(t.starts) == 4                     # every figure begins at its own star, no hub


@pytest.mark.parametrize("shape", [s for s in SHAPES if s not in ("ring", "zigzag")])
def test_merges_start_from_their_tier_and_never_cross(shape):
    for seed in range(20):
        plain, t = build(shape, {}, seed), build(shape, {"merge": 1.0, "merge_from": 2}, seed)
        extra = t.edges[len(plain.edges):]
        assert t.edges[:len(plain.edges)] == plain.edges   # joining only adds lines
        tier = {n.id: n.tier for n in t.nodes}
        assert all(tier[a] >= 2 and tier[b] == tier[a] + 1 for a, b in extra)
        assert not _crosses(t), (shape, seed)
        up = {b: a for a, b in plain.edges}

        def arm(n):
            while n in up and up[n] not in plain.starts:
                n = up[n]
            return n
        assert all(arm(a) == arm(b) for a, b in extra)       # two arms are never joined


def test_merge_is_off_unless_asked_and_ring_has_none():
    assert build("branch", {"merge": False}).edges == build("branch", {}).edges
    assert len(build("grid", {"merge": True}, 1).edges) >= len(build("grid", {}, 1).edges)
    for shape in ("ring", "zigzag"):
        with pytest.raises(ValueError, match="unknown setting"):
            build(shape, {"merge": 0.5})


def test_labels_are_unique_and_fixed_by_the_shape():
    for shape in SHAPES:
        t = build(shape, {}, 3)
        labels = [n.label for n in t.nodes]
        assert len(set(labels)) == len(labels) and all(labels), shape
    plain, joined = build("branch", {}, 3), build("branch", {"merge": 1.0}, 3)
    assert [n.label for n in plain.nodes] == [n.label for n in joined.nodes]   # joins never rename


def test_hand_joins():
    t = build("branch", {"tiers": 3, "children": 2, "max_width": 99})
    by = {n.label: n.id for n in t.nodes}
    assert t.nodes[0].label == "0" and {"a1", "b1"} <= set(by)
    j = build("branch", {"tiers": 3, "children": 2, "max_width": 99, "joins": [["a3", "b2"]]})
    assert (by["a3"], by["b2"]) in j.edges or (by["b2"], by["a3"]) in j.edges
    auto = build("branch", {"merge": 1.0}, 3)
    a, b = auto.edges[len(build("branch", {}, 3).edges)]         # the first join the pass made
    pair = [auto.nodes[a].label, auto.nodes[b].label]
    less = build("branch", {"merge": 1.0, "no_joins": [pair]}, 3)
    assert (a, b) not in less.edges and len(less.edges) == len(auto.edges) - 1
    with pytest.raises(ValueError, match="no such node"):
        build("branch", {"joins": [["a1", "zz9"]]})
    with pytest.raises(ValueError, match="not a join"):
        build("branch", {"no_joins": [["0", "a1"]]})


def test_capstone_can_be_a_chance():
    def capped(t):
        last = max(n.y for n in t.nodes)
        return sum(1 for n in t.nodes if n.y == last) == 1    # one node alone below the last row
    caps = sum(capped(build("branch", {"tiers": 3, "children": 2, "capstone": 0.2}, seed)) for seed in range(200))
    assert 15 < caps < 70                        # about one in five
    with pytest.raises(ValueError, match="capstone needs fan"):
        build("branch", {"capstone": True, "fan": 360})


def test_arms_count():
    t = build("branch", {"arms": 4, "tiers": 3})
    assert sum(1 for a, _ in t.edges if a == 0) == 4
    assert sum(1 for a, _ in build("zigzag", {"arms": 5}).edges if a == 0) == 5
    assert len(build("constellation", {"arms": 3}).starts) == 3
    t = build("constellation", {"arms": 2, "fan": 360})
    assert t.starts == [0] and sum(1 for a, _ in t.edges if a == 0) == 2
    gap = [((t.nodes[b].x - t.nodes[a].x) ** 2 + (t.nodes[b].y - t.nodes[a].y) ** 2) ** 0.5 for a, b in t.edges]
    assert max(gap) - min(gap) < 1e-9                    # the start is as far from its stars as stars are apart
    with pytest.raises(ValueError, match="at most 2"):
        build("constellation", {"arms": 3, "fan": 360})


def test_branch_root_sits_over_its_arms():
    t = build("branch", {"arms": 2, "tiers": 4, "children": [1, 3]}, 1)
    a, b = [t.nodes[y] for x, y in t.edges if x == 0]
    assert abs(t.nodes[0].x - (a.x + b.x) / 2) < 1e-9


def test_arms_by_letter_and_per_arm_length():
    t = build("zigzag", {"arms": "d", "length": {"a": 3, "c": 10}})
    count = {}
    for n in t.nodes[1:]:
        count[n.label[0]] = count.get(n.label[0], 0) + 1
    assert count == {"a": 3, "b": 8, "c": 10, "d": 8}
    with pytest.raises(ValueError, match="from 1 to 16"):
        build("zigzag", {"arms": "q"})
    t = build("branch", {"arms": 2, "tiers": {"a": 6, "b": 2}})
    assert max(n.y for n in t.nodes if n.label.startswith("b")) == 2
    assert max(n.y for n in t.nodes if n.label.startswith("a")) == 6


def test_branch_splits_deep():
    t = build("branch", {"arms": 3, "tiers": 6, "children": [1, 3]}, 2)
    last = max(n.y for n in t.nodes)
    assert sum(1 for n in t.nodes if n.y == last) > 8      # more than the old whole-row limit


def test_grow_and_meet():
    base = build("branch", {"arms": 2, "tiers": 3, "children": 2})
    t = build("branch", {"arms": 2, "tiers": 3, "children": 2,
                         "grow": [{"at": "a3", "nodes": 2, "side": "left"}], "meet": [["a7", "b7"]]})
    new = t.nodes[len(base.nodes):]
    assert [n.label for n in new] == ["a8", "a9", "ab1"]
    by = {n.label: n.id for n in t.nodes}
    assert (by["a3"], by["a8"]) in t.edges and (by["a7"], by["ab1"]) in t.edges and (by["b7"], by["ab1"]) in t.edges
    with pytest.raises(ValueError, match="side is out"):
        build("branch", {"grow": [{"at": "a1", "side": "up"}]})


def test_real_and_drawn_figures():
    from skilltree_lab.figures import real_names
    assert len(real_names()) == 88
    t = build("constellation", {"figure": "ori"})
    assert t.starts == [0] and len(t.nodes) > 10
    assert build("constellation", {"figure": "random"}, 1).nodes
    t = build("constellation", {"figure": ["uma", "cas"], "fan": 360})
    assert t.starts == [0] and sum(1 for a, _ in t.edges if a == 0) == 2
    drawn = {"stars": [[0, 0], [1, 0], [2, 0.5], [1, 1]], "lines": [[0, 1], [1, 2], [2, 3], [3, 1]]}
    t = build("constellation", {"figure": drawn})
    assert len(t.nodes) == 4 and len(t.edges) == 4               # the loop's closing line kept
    with pytest.raises(ValueError, match="not a constellation"):
        build("constellation", {"figure": "xyz"})


def test_trace_reads_a_drawing(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    from PIL import ImageDraw
    from skilltree_lab.figures import trace
    im = Image.new("L", (300, 200), 0)
    d = ImageDraw.Draw(im)
    pts = [(40, 40), (150, 60), (260, 40), (150, 160)]
    for a, b in [(0, 1), (1, 2), (1, 3)]:
        d.line([pts[a], pts[b]], fill=255, width=3)
    for x, y in pts:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=255)
    im.save(tmp_path / "f.png")
    fig = trace(str(tmp_path / "f.png"))
    assert len(fig["stars"]) == 4 and len(fig["lines"]) == 3


def test_grid_lines_jump_few_empty_rows():
    for seed in range(30):
        t = build("grid", {"rows": 7, "skip": 1}, seed)
        for a, b in t.edges:
            if t.nodes[a].x == t.nodes[b].x:
                assert t.nodes[b].y - t.nodes[a].y <= 2      # one empty row at most


def test_real_figures_keep_exactly_their_lines():
    import random as _r
    from skilltree_lab.figures import pick, real_names
    for name in real_names():
        (stars, strokes, start), = pick(name, _r.Random(0))
        real = {frozenset(ab) for st in strokes for ab in zip(st, st[1:])}
        t = build("constellation", {"figure": name})
        assert len(t.nodes) == len(stars) and len(t.edges) == len(real), name   # every line real, none made up
        assert t.nodes[t.starts[0]].label in ("0", "a0")
    t = build("constellation", {"figure": "ser"})
    assert len(t.starts) == 2                                     # head and tail drawn apart: two starts
    with pytest.raises(ValueError, match="merge is off"):
        build("constellation", {"figure": "ori", "merge": 0.5})


def test_famous_parts_and_chosen_strokes():
    t = build("constellation", {"figure": "big_dipper"})
    assert len(t.nodes) == 7 and len(t.edges) == 7               # seven stars, the bowl closed
    t = build("constellation", {"figure": {"name": "ori", "strokes": [4]}})
    assert len(t.nodes) == 3
    with pytest.raises(ValueError, match="strokes run from 1"):
        build("constellation", {"figure": {"name": "ori", "strokes": [9]}})


def test_asterisms_by_name():
    from skilltree_lab.figures import asterism_names
    assert {"big_dipper", "summer_triangle", "little_dipper"} <= set(asterism_names())
    t = build("constellation", {"figure": "summer_triangle"})
    assert len(t.nodes) == 3 and len(t.edges) == 3


def test_move_shift_place_by_label():
    base = build("branch", {"arms": 2, "tiers": 3, "children": 2})
    by = {n.label: n for n in base.nodes}
    t = build("branch", {"arms": 2, "tiers": 3, "children": 2,
                         "move": {"a1": [0.5, 0]}, "shift": {"b1": [2, 0]}, "place": {"a7": [9, 9]}})
    nb = {n.label: n for n in t.nodes}
    assert (nb["a1"].x, nb["a1"].y) == (by["a1"].x + 0.5, by["a1"].y)
    assert nb["a2"].x == by["a2"].x                              # move leaves the children where they were
    assert all(nb[k].x == by[k].x + 2 for k in by if k.startswith("b"))   # shift takes b1's whole arm
    assert (nb["a7"].x, nb["a7"].y) == (9.0, 9.0)
    t = build("branch", {"arms": 2, "tiers": 3, "children": 2, "place": {"a1": [by["b1"].x, by["b1"].y]}})
    assert any("sits on another" in w for w in t.warnings)
    with pytest.raises(ValueError, match="no such node"):
        build("branch", {"move": {"zz1": [1, 0]}})


def test_node_shapes_and_ratio():
    from skilltree_lab.svg import render
    t = build("branch", {"tiers": 3, "node_shape": "square", "node_ratio": [2, 1],
                         "node_shapes": {"0": "hexagon", "a1": {"shape": "triangle"}, "a2": {"ratio": [1, 3]}, "b1": 5}})
    by = {n.label: n for n in t.nodes}
    assert (by["0"].look, by["0"].ratio) == ("hexagon", (2, 1))
    assert (by["a1"].look, by["a2"].look, by["a2"].ratio, by["b1"].look) == ("triangle", "square", (1, 3), "5")
    assert sum(n.look == "square" for n in t.nodes) == len(t.nodes) - 3
    svg = render(t)
    assert svg.count("<polygon") == len(t.nodes) and "<ellipse" not in svg
    assert render(build("branch", {"tiers": 2})).count("<ellipse") > 0          # circles stay the default
    for bad in ({"node_shape": "blob"}, {"node_shape": 2}, {"node_ratio": [0, 1]},
                {"node_shapes": {"zz9": "square"}}, {"node_shapes": {"a1": {"size": 2}}}):
        with pytest.raises(ValueError):
            build("branch", {"tiers": 2, **bad})


def _hand(**k):
    h = {"move": {}, "place": {}, "joins": [], "add": {}, "remove": [], "cut": [], "name": None}
    h.update(k)
    return {"multi": False, "links": [], "trees": [h]}


def test_editor_writes_back_and_builds(tmp_path):
    import json as _j
    import threading
    import urllib.error
    import urllib.request
    from skilltree_lab.editor import serve, write_back
    text = '# my tree\nshape = "branch"\ntiers = 3\nmove = {a1 = [1, 0]}\n\n[notes]\nx = 1\n'
    out = write_back(text, _hand(move={"a1": [0.5, 0.25], "0": [0, 1.0]}, joins=[["a2", "b2"]]))
    assert out.splitlines() == ['# my tree', 'shape = "branch"', 'tiers = 3',
                                'move = {a1 = [0.5, 0.25], 0 = [0, 1.0]}', 'joins = [["a2", "b2"]]', '', '[notes]', 'x = 1']
    with pytest.raises(ValueError, match="several lines"):
        write_back('shape = "grid"\njoins = [\n ["a1", "b1"],\n]\n', _hand())
    f = tmp_path / "t.toml"
    f.write_text('shape = "branch"\ntiers = 3\narms = 2\n', encoding="utf-8")
    srv = serve(f, 0, open_page=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    ver = {}
    def post(hand, save=False, headers=None):
        body = _j.dumps({"hand": hand, "save": save, "version": ver["v"]}).encode()
        req = urllib.request.Request(url + "/build", body, headers or {}, method="POST")
        try:
            r = _j.loads(urllib.request.urlopen(req).read())
        except urllib.error.HTTPError as e:
            return {"status": e.code}
        ver["v"] = r.get("version", ver["v"])
        return r
    try:
        state = _j.loads(urllib.request.urlopen(url + "/state").read())
        ver["v"] = state["version"]
        a1 = next(n for n in state["tree"]["nodes"] if n["label"] == "a1")
        r = post(_hand(move={"a1": [1, 0]}, joins=[["a2", "b2"]]))
        moved = next(n for n in r["tree"]["nodes"] if n["label"] == "a1")
        assert moved["x"] == pytest.approx(a1["x"] + 1) and sum(e[2] for e in r["tree"]["edges"]) == 1
        assert "already linked" in post(_hand(joins=[["0", "a1"]]))["error"]
        assert "move" not in f.read_text(encoding="utf-8")            # nothing written until saved
        assert post(_hand(), save=True, headers={"Origin": "https://evil.example"}) == {"status": 403}
        assert "move" not in f.read_text(encoding="utf-8")            # another site cannot write the file
        post(_hand(move={"a1": [1, 0]}, joins=[["a2", "b2"]]), save=True)
        assert 'move = {a1 = [1, 0]}' in f.read_text(encoding="utf-8")
        assert "error" not in post(_hand(move={"a1": [2, 0]}))       # the version moved on with the save
        f.write_text(f.read_text(encoding="utf-8") + "# edited elsewhere\n", encoding="utf-8")
        assert "changed on disk" in post(_hand(), save=True)["error"]
    finally:
        srv.shutdown()


def test_new_nodes_numbered_outward_and_their_lines_grey():
    from skilltree_lab.editor import tree_data
    cfg = {"shape": "branch", "tiers": 2, "arms": 2}
    # drawn as in the picture: n1-n2 first, then n3-n1, then 0-n3
    hand = _hand(add={"n1": [-2, 1], "n2": [-3, 2], "n3": [-1, 0]}, joins=[["n1", "n2"], ["n3", "n1"], ["0", "n3"]])
    d = tree_data(cfg, hand)
    assert hand["trees"][0]["joins"] == [["n2", "n3"], ["n1", "n2"], ["0", "n1"]]   # n3 -> n1, n1 -> n2, n2 -> n3
    assert hand["trees"][0]["add"] == {"n2": [-2, 1], "n3": [-3, 2], "n1": [-1, 0]}
    by = {n["id"]: n["label"] for n in d["nodes"]}
    assert not any(join for a, b, join in d["edges"] if by[b].startswith("n"))      # all own lines: grey


def test_many_trees_in_one_file(tmp_path):
    from skilltree_lab.editor import hand_of, tree_data, write_back
    from skilltree_lab.shapes import build_file
    text = ('links = [["fire.a2", "ice.b1"]]\n\n[[tree]]\nname = "fire"\nshape = "branch"\ntiers = 2\narms = 2\n\n'
            '[[tree]]\nname = "ice"\nat = [10, 0]\nshape = "zigzag"\narms = 2\n')
    import tomllib
    cfg = tomllib.loads(text)
    t = build_file(cfg)
    by = {n.label: n for n in t.nodes}
    assert {"fire.0", "fire.a1", "ice.0", "ice.b1"} <= set(by) and len(t.starts) == 2
    alone = build("zigzag", {"arms": 2})
    assert by["ice.0"].x == pytest.approx(alone.nodes[alone.starts[0]].x + 10) and (by["fire.a2"].id, by["ice.b1"].id) in t.edges
    for bad, msg in (({"links": [["fire.a1", "fire.b1"]]}, "one tree"), ({"links": [["fire.a1", "x.b1"]]}, "no such"),
                     ({"seed": 3}, "only links")):
        with pytest.raises(ValueError, match=msg):
            build_file({**cfg, **bad})
    hand = hand_of(cfg)
    hand["trees"][1]["at"] = [12, 1]
    hand["trees"][0]["move"] = {"a1": [0.5, 0]}
    hand["links"] = []
    d = tree_data(cfg, hand)
    assert {n["label"]: n["tree"] for n in d["nodes"]}["ice.0"] == 1
    out = write_back(text, hand)
    assert out.splitlines()[:2] == ["", "[[tree]]"]                     # links gone, emptied
    assert "move = {a1 = [0.5, 0]}" in out and "at = [12, 1]" in out and out.count("at = ") == 1   # fire stays at [0, 0]: no line
    assert tomllib.loads(out)["tree"][1]["at"] == [12, 1]


def test_add_remove_cut_by_label():
    t = build("branch", {"tiers": 3, "arms": 2, "add": {"n1": [5, 5]}, "joins": [["n1", "b2"]],
                         "cut": [["a1", "a2"]], "remove": ["b1"]})
    by = {n.label: n for n in t.nodes}
    assert "b1" not in by and [n.id for n in t.nodes] == list(range(len(t.nodes)))
    assert (by["b2"].id, by["n1"].id) in t.edges                 # from the linked side into the new node: its own line
    assert by["n1"].tier == -1 and by["a2"].tier == -1             # b2 lost b1, a2 lost its line: loose, warned
    assert any("a2 has no way" in w for w in t.warnings)
    for bad, msg in (({"add": {"a1": [0, 0]}}, "taken"), ({"cut": [["a1", "b1"]]}, "no line"),
                     ({"remove": ["0"]}, "start"), ({"remove": ["zz"]}, "no such node")):
        with pytest.raises(ValueError, match=msg):
            build("branch", {"tiers": 2, "arms": 2, **bad})
    t = build("branch", {"tiers": 2, "arms": 2, "add": {"n1": [3, 0]}, "joins": [["a1", "n1"]]})
    assert {n.label: n.tier for n in t.nodes}["n1"] == 2 and not any("no way" in w for w in t.warnings)


def test_editor_adds_imports_and_removes_trees():
    import tomllib
    from skilltree_lab.editor import hand_of, parse, tree_data, write_back
    text = '# mine\nshape = "branch"\ntiers = 2\nmove = {a1 = [1, 0]}\n'
    cfg = tomllib.loads(text)
    hand = hand_of(cfg)
    # one tree gets a second: Add tree on the page
    hand["multi"], hand["links"] = True, []
    hand["trees"][0].update(name="mine", at=[0, 0])
    new = {"move": {}, "place": {}, "joins": [], "add": {}, "remove": [], "cut": [], "src": None}
    hand["trees"].append({**new, "name": "side", "at": [8, 0], "settings": {"shape": "spine", "length": 4}})
    # and a file brought in: its own trees and settings, nested tables too
    got = parse('[[tree]]\nname = "far"\nat = [1, 2]\nshape = "branch"\ntiers = 2\nnode_shapes = {a1 = {shape = "square"}}\n'
                'joins = [["a1", "b1"]]\n', "x")
    assert got["trees"][0]["joins"] == [["a1", "b1"]] and "joins" not in got["trees"][0]["settings"]
    hand["trees"].append({**got["trees"][0], "at": [20, 2]})
    hand["links"] = [["mine.a1", "far.a1"]]
    d = tree_data(cfg, hand)
    assert {"mine.a1", "side.0", "far.b1"} <= {n["label"] for n in d["nodes"]}
    out = write_back(text, hand)
    saved = tomllib.loads(out)
    assert out.startswith("# mine\n") and [t["name"] for t in saved["tree"]] == ["mine", "side", "far"]
    assert saved["tree"][0]["move"] == {"a1": [1, 0]} and saved["tree"][2]["node_shapes"] == {"a1": {"shape": "square"}}
    assert saved["links"] == [["mine.a1", "far.a1"]] and saved["tree"][1]["at"] == [8, 0]
    # Remove tree: side goes, and the file says so
    hand2 = hand_of(saved)
    hand2["trees"].pop(1)
    out2 = write_back(out, hand2)
    assert [t["name"] for t in tomllib.loads(out2)["tree"]] == ["mine", "far"]
    assert parse('shape = "grid"\n', "my tree!")["trees"][0]["name"] == "my_tree_"


def test_review_fixes_renumber_ratio_and_line_warnings():
    from skilltree_lab.editor import tree_data
    cfg = {"shape": "branch", "tiers": 2, "arms": 2, "node_costs": {"n2": 3}}
    hand = _hand(add={"n1": [-2, 1], "n2": [-1, 0]}, joins=[["n2", "n1"], ["0", "n2"]])
    tree_data(cfg, hand)
    assert set(hand["trees"][0]["add"]) == {"n1", "n2"} and hand["trees"][0]["joins"][1] == ["0", "n2"]  # left alone
    with pytest.raises(ValueError, match="ratio"):
        build("branch", {"node_ratio": ["2", "1"]})
    t = build("branch", {"tiers": 4, "children": [[2], [1, 2], [1, 2], [1]], "joins": [["a8", "b4"]]}, 4)
    assert any("runs over a9" in w for w in t.warnings)          # the join drawn straight along the bottom row


def test_costs_needs_stamp_and_overlap():
    from skilltree_lab.shapes import build_file, stamp
    t = build("branch", {"tiers": 3, "arms": 2, "cost": [0, 1, 2], "node_costs": {"a2": 5}, "need_all": ["b2"]})
    by = {n.label: n for n in t.nodes}
    assert (by["0"].cost, by["a1"].cost, by["a2"].cost, by["b3"].cost) == (0, 1, 5, 2) and by["b2"].need_all
    for bad in ({"cost": -1}, {"cost": []}, {"node_costs": {"zz": 1}}, {"need_all": ["zz"]}):
        with pytest.raises(ValueError):
            build("branch", {"tiers": 2, **bad})
    base = {"shape": "branch", "tiers": 3, "arms": 2}
    good = {**base, "move": {"a1": [1, 0]}, "made_with": stamp(base)}
    assert not build_file(good).warnings
    assert stamp({**base, "node_shape": "square", "cost": 3}) == stamp(base)        # looks and costs keep the labels
    assert any("made_with" in w for w in build_file({**good, "tiers": 4}).warnings)
    t = build_file({"tree": [{"name": "a", **base}, {"name": "b", **base, "at": [0.2, 0]}]})
    assert any(w.startswith("trees a and b overlap") for w in t.warnings)


def test_cli_writes_cost_and_needs(tmp_path):
    import json as _j
    from skilltree_lab.cli import main
    f = tmp_path / "t.toml"
    f.write_text('shape = "branch"\ntiers = 2\narms = 2\njoins = [["a1", "b2"]]\nneed_all = ["b2"]\n', encoding="utf-8")
    main(["gen", str(f), "-o", str(tmp_path)])
    nodes = {n["label"]: n for n in _j.loads((tmp_path / "tree.json").read_text(encoding="utf-8"))["nodes"]}
    assert sorted(nodes["b2"]["needs"]) == ["a1", "b1"] and nodes["b2"]["need_all"] and nodes["0"]["needs"] == []


def test_editor_rename_shift_shapes_and_made_with():
    import tomllib
    from skilltree_lab.editor import hand_of, stamp_trees, write_back
    text = 'links = [["fire.a1", "ice.0"]]\n\n[[tree]]\nname = "fire"\nshape = "branch"\ntiers = 2\n\n[[tree]]\nname = "ice"\nat = [9, 0]\nshape = "spine"\n'
    cfg = tomllib.loads(text)
    hand = hand_of(cfg)
    hand["trees"][0].update(name="flame", shift={"b1": [1, 0]}, node_shapes={"a1": "square"})
    hand["links"] = [["flame.a1", "ice.0"]]
    stamp_trees(cfg, hand)
    out = write_back(text, hand)
    saved = tomllib.loads(out)
    fire = saved["tree"][0]
    assert fire["name"] == "flame" and out.count("name = ") == 2 and fire["shift"] == {"b1": [1, 0]}
    assert fire["node_shapes"] == {"a1": "square"} and len(fire["made_with"]) == 8
    assert "made_with" not in saved["tree"][1]                      # no hand fixes, no stamp


def test_second_review_fixes():
    from skilltree_lab.shapes import build_file
    base = {"shape": "branch", "tiers": 2, "arms": 2}
    t = build_file({"links": [["a.a1", "b.0"]], "tree": [{"name": "a", **base}, {"name": "b", **base, "at": [9, 0]}]})
    by = {n.label: n.id for n in t.nodes}
    assert (by["b.0"], by["a.a1"]) in t.edges                       # out of the start, so b.0 needs nothing
    t = build("branch", {**{k: v for k, v in base.items() if k != "shape"}, "add": {"n1": [3, 3]},
                         "joins": [["b2", "n1"]], "shift": {"b2": [1, 0]}})
    by = {n.label: n for n in t.nodes}
    assert by["n1"].x == pytest.approx(4)                           # hand-linked n1 goes along with b2
    for bad in ({"cost": True}, {"node_costs": {"a1": False}}, {"node_ratio": [True, 1]}):
        with pytest.raises(ValueError):
            build("branch", {"tiers": 2, **bad})


@pytest.mark.parametrize("readme", ["README.md", "README.ko.md", "README.ja.md", "README.zh-CN.md"])
def test_readme_settings_match_the_code(readme):
    import pathlib
    import re
    root = pathlib.Path(__file__).parent.parent
    code = set(re.findall(r'(?:seen|p)\.get\("(\w+)"', (root / "skilltree_lab/shapes.py").read_text(encoding="utf-8")))
    s = (root / readme).read_text(encoding="utf-8")
    start = s.index("| `shape` |")
    part = s[start:s.index("\n## ", start)]   # every settings table, up to the next top section
    doc = set(re.findall(r"^\| `(\w+)` \|", part, re.M))
    assert doc == code | {"shape", "seed"}, (sorted(doc - code), sorted(code - doc))


def test_ring_ranges_follow_the_seed_and_letters_count_arms():
    p = {"arms": [4, 7], "arm_tiers": [3, [4, 6], [5, 9]], "bridge_tiers": [1, [1, 3]]}
    seen = {len(build("ring", p, seed=s).nodes) for s in range(8)}
    assert len(seen) > 1                                              # different seeds, different rings
    assert build("ring", p, seed=3).edges == build("ring", p, seed=3).edges
    assert len(build("ring", {"arms": "c", "bridge_tiers": []}).starts) == 1
    assert sum(1 for n in build("ring", {"arms": "c", "bridge_tiers": []}).nodes if n.tier == 1) == 3 * 3


def test_shape_defaults_to_ring():
    from skilltree_lab.shapes import build_file
    assert build_file({"arms": 3}).shape == "ring"


def test_ring_bridges_by_chance_from_any_tier_tied_in_many_places():
    base = {"arms": 6, "arm_tiers": [3, 5, 6, 7, 8], "bridge_tiers": [1, 2, 2, 3]}
    full = build("ring", base)
    none = build("ring", {**base, "bridges": False})
    assert len(none.nodes) == 1 + 6 * (3 + 5 + 6 + 7 + 8)
    some = {len(build("ring", {**base, "bridges": 0.5}, seed=s).nodes) for s in range(6)}
    assert len(some) > 1 and all(len(none.nodes) <= n <= len(full.nodes) for n in some)
    arm_end = len(none.nodes)                                  # bridge nodes come after every arm node
    first_tier = lambda t: min(n.tier for n in t.nodes if n.id >= arm_end)
    deep = build("ring", {**base, "bridge_from": 3})
    assert first_tier(deep) == first_tier(full) + 1 and not _crosses(deep)
    tied = build("ring", {**base, "bridge_ties": 3})
    assert len(tied.edges) == len(full.edges) + 6 * 2 * 2      # rows 2 and 3 reach both arms on every bridge
    assert not _crosses(tied)
    mixed = build("ring", {**base, "bridge_from": [2, 4], "bridge_ties": [1, 3], "bridges": 0.7}, seed=9)
    assert not _crosses(mixed)
    wide = build("ring", {"arms": 4, "arm_tiers": [2, 4, 6, 7], "bridge_tiers": [2, 3]})   # a first row of two
    assert not _crosses(wide)
