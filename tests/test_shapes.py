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
    t = build("zigzag", {"length": 6, "lanes": 2, "cross_every": 2})
    assert len(t.edges) == 2 * 6 + 3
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
    ("zigzag", {"lanes": 3, "cross_every": 2}),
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
