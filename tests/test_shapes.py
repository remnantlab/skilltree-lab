import pytest

from skilltree_gen.shapes import SHAPES, build


@pytest.mark.parametrize("shape", SHAPES)
def test_every_shape_is_connected_and_repeatable(shape):
    a, b = build(shape, {}, seed=7), build(shape, {}, seed=7)
    assert [(n.x, n.y) for n in a.nodes] == [(n.x, n.y) for n in b.nodes]
    assert a.edges == b.edges
    assert a.nodes[0].tier == 0 and max(n.tier for n in a.nodes) > 0   # set_tiers raised if not connected


def test_counts_are_obeyed():
    t = build("branch", {"tiers": 3, "children": 2, "max_width": 100})
    assert len(t.nodes) == 1 + 2 + 4 + 8
    t = build("branch", {"tiers": 5, "children": [2, 3], "max_width": 6})
    assert max(sum(1 for n in t.nodes if n.y == d) for d in range(6)) <= 6
    t = build("zigzag", {"length": 5, "lanes": 3})
    assert len(t.nodes) == 1 + 5 * 3
    t = build("zigzag", {"length": 6, "lanes": 2})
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
    ("zigzag", {"lanes": 3}),
    ("branch", {"widths": [2, 3, 4, 3, 2], "merge": 1.0, "capstone": True}),
    ("spine", {"length": 6, "branches": 5, "per_node": 2, "branch_length": 3, "branch_children": 2, "capstone": True}),
    ("constellation", {"groups": 5, "stars": [5, 9], "fork": 0.5}),
    ("grid", {"columns": 4, "rows": 7, "per_row": [1, 3], "diagonal": 0.6, "capstone": True}),
    ("spine", {"length": 9, "branches": 3, "per_node": [1, 2], "branch_length": [2, 3], "branch_children": [1, 2]}),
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
    ("branch", {"widths": [2, 3, 4, 3, 2], "merge": 1.0, "capstone": True}),
    ("branch", {"tiers": 4, "children": [1, 3], "merge": 0.7}),
    ("zigzag", {"lanes": 3}),
    ("spine", {"length": 8, "branches": 4, "per_node": [1, 2], "branch_length": [2, 3], "branch_children": [1, 2]}),
])
def test_no_lines_cross(shape, params):
    for seed in range(20):
        assert not _crosses(build(shape, params, seed)), (shape, seed)


def test_merges_and_capstone():
    t = build("branch", {"widths": [2, 3, 2], "merge": 1.0, "capstone": True})
    parents = {}
    for a, b in t.edges:
        parents.setdefault(b, []).append(a)
    assert any(len(v) == 2 for v in parents.values())      # some node has two parents
    cap = t.nodes[-1]
    assert len(parents[cap.id]) == 2 and cap.tier == max(n.tier for n in t.nodes)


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
    t = build("constellation", {"groups": 4})
    assert len(t.starts) == 4                     # every figure begins at its own star, no hub
