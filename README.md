# skilltree-gen

**English** · [한국어](README.ko.md)

Lay out skill trees from a shape and a few numbers. **Every number is a setting**:
how many tiers, how many ways one node splits, how many lanes, how far apart
nodes stand. The same seed always gives the same tree.

Six shapes:

| Shape | Looks like |
|---|---|
| `branch` | a root splitting downwards, tier by tier |
| `grid` | skills on a sparse grid, prerequisites mostly straight down, several starts (Diablo II, WoW talents) |
| `zigzag` | chains swinging left and right, side by side, never joined |
| `spine` | a straight trunk with side branches that can fork again |
| `constellation` | star figures scattered over the sky, each with its own first star (Grim Dawn) |
| `ring` | a hub, arms fanning out like wedges, bridges in the gaps between arms |

```
pip install -e .
skilltree gen examples/ring.toml -o out/ring     # out/ring/tree.json, out/ring/tree.svg
skilltree shapes
```

`tree.json` holds every node (`id`, `x`, `y`, `tier`) and edge, for any engine
to read. `tree.svg` is a preview. A node's tier is how many steps it is from
the nearest start (`starts` in the JSON). A misspelt setting is an error, not silently ignored.

## Settings

A count can be fixed (`3`) or a range (`[1, 3]`), picked from by the seed.
Distances are in node widths.

### Every shape

| Setting | Default | Meaning |
|---|---|---|
| `shape` | | `branch`, `grid`, `zigzag`, `spine`, `constellation` or `ring` |
| `seed` | `0` | same seed, same tree |

### Join lines (every shape but `zigzag` and `ring`)

A join gives a node a second prerequisite: a nearby node one tier above it. Joins are off unless asked for.
A join never crosses a line, never comes from the far side, never sits next to another join, and never
links two pieces grown from different starts, so star figures and separate roots stay apart.

| Setting | Default | Meaning |
|---|---|---|
| `merge` | `false` | `true` (same as `0.3`), `false`, or the chance each node gets a join |
| `merge_from` | `2` | the upper end of a join is at least this tier (the start is tier 0) |
| `merge_reach` | `2.0` | longest join, in typical line lengths |
| `joins` | `[]` | joins by hand, by label: `[["a3", "b2"]]`; a crossing line gives a warning |
| `no_joins` | `[]` | joins to take away, by label: `[["a2", "a5"]]`; a node's own line cannot go |

Every node has a label, shown in the preview and in `tree.json`. With one start, the start is `0` and
each line out of it is a letter; with several starts, each start is a letter and is itself `a0`, `b0`...
Within a letter, nodes count `a1`, `a2`, `a3`... outward. A node a join reaches reads `a3 (+b2)`.
Labels come from the shape alone, so adding or taking away joins never renames a node, but a new seed
or a changed count does: set the shape first, then the hand joins.

### branch

| Setting | Default | Meaning |
|---|---|---|
| `tiers` | `4` | tiers below the root |
| `children` | `[1, 3]` | how many ways one node splits; one value for all tiers, or one per tier: `[[3], [2, 3], [1, 2]]` (the last repeats) |
| `max_width` | `8` | most nodes one tier may hold |
| `widths` | | nodes in each row by hand, e.g. `[2, 3, 4, 3, 2]`; replaces `tiers` and `children` |
| `capstone` | `false` | one last node that every node of the last row leads to |
| `spacing_x` | `1.0` | distance between neighbouring leaves; every node sits over its own children |
| `spacing_y` | `1.0` | distance between tiers |

### grid

| Setting | Default | Meaning |
|---|---|---|
| `columns` | `3` | columns |
| `rows` | `6` | rows |
| `per_row` | `[1, 2]` | skills in each row; emptier columns are picked first |
| `diagonal` | `0.25` | chance a skill also needs the one up-left or up-right; lines never cross |
| `capstone` | `false` | one last node that every skill of the last row leads to |
| `spacing_x` | `1.5` | distance between columns |
| `spacing_y` | `1.0` | distance between rows |

A skill with nothing above it is a start: open from the beginning.

### zigzag

| Setting | Default | Meaning |
|---|---|---|
| `length` | `8` | nodes in each chain (a range gives each chain its own length) |
| `lanes` | `1` | chains side by side, all starting from one node |
| `swing` | `[0.4, 1.0]` | how far each step swings left or right, picked per step |
| `lane_gap` | `2 × largest swing + 1.2` | distance between lanes |
| `step` | `[0.8, 1.2]` | distance down to the next node, picked per step |

### spine

| Setting | Default | Meaning |
|---|---|---|
| `length` | `8` | nodes in the trunk |
| `branches` | `3` | trunk nodes that grow branches |
| `per_node` | `1` | branches on one trunk node |
| `branch_length` | `[1, 3]` | nodes from a branch's base to its tip |
| `branch_children` | `1` | how many ways a branch node splits (1: a plain line) |
| `sides` | `"both"` | `"left"`, `"right"` or `"both"` |
| `step` | `1.0` | distance between trunk nodes |
| `branch_step` | `1.0` | sideways distance per branch node |
| `branch_row` | `0.7` | vertical room one branch tip takes |
| `capstone` | `false` | one last node below the trunk |

### constellation

Star figures scattered over the sky, each from its own first star, like devotion constellations.

| Setting | Default | Meaning |
|---|---|---|
| `groups` | `5` | figures |
| `stars` | `[4, 7]` | stars in one figure |
| `fork` | `0.3` | chance a star starts a short side chain |
| `bend` | `60` | most degrees a chain turns at one star |
| `room` | `5.0` | sky each figure gets |
| `star_gap` | `1.0` | distance between linked stars |

### ring

| Setting | Default | Meaning |
|---|---|---|
| `arms` | `5` | arms out of the hub |
| `arm_tiers` | `[3, 6, 6, 9, 9, 9]` | nodes across an arm, tier by tier |
| `bridge_tiers` | `[1, 1, 2, 3]` | nodes across a bridge, tier by tier (`[]`: no bridges) |
| `bridge_from` | `2` | the arm tier a bridge starts beside |
| `arm_spread` | `0.55` | share of its slice an arm takes; the rest is the bridge's gap |
| `bridge_width` | `0.8` | share of the gap a bridge may fill |
| `first_radius` | `1.5` | distance from the hub to the first tier |
| `tier_gap` | `1.0` | least distance between tiers (a crowded tier moves further out) |
| `node_gap` | `1.0` | distance between nodes across a tier |
| `radii` | | every arm tier's distance by hand, e.g. `[1.5, 4, 6, 8]` |

## License

MIT
