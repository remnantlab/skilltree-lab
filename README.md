# skilltree-gen

**English** · [한국어](README.ko.md)

Lay out skill trees from a shape and a few numbers. **Every number is a setting**:
how many tiers, how many ways one node splits, how many lanes, how far apart
nodes stand. The same seed always gives the same tree.

Four shapes:

| Shape | Looks like |
|---|---|
| `branch` | a root splitting downwards, tier by tier (Diablo, WoW talents) |
| `zigzag` | chains swinging left and right, side by side |
| `spine` | a straight trunk with side branches that can fork again |
| `ring` | a hub, arms fanning out like wedges, bridges in the gaps between arms |

```
pip install -e .
skilltree gen examples/ring.toml -o out/ring     # out/ring/tree.json, out/ring/tree.svg
skilltree shapes
```

`tree.json` holds every node (`id`, `x`, `y`, `tier`) and edge, for any engine
to read. `tree.svg` is a preview. A node's tier is how many steps it is from
the start node. A misspelt setting is an error, not silently ignored.

## Settings

A count can be fixed (`3`) or a range (`[1, 3]`), picked from by the seed.
Distances are in node widths.

### Every shape

| Setting | Default | Meaning |
|---|---|---|
| `shape` | | `branch`, `zigzag`, `spine` or `ring` |
| `seed` | `0` | same seed, same tree |

### branch

| Setting | Default | Meaning |
|---|---|---|
| `tiers` | `4` | tiers below the root |
| `children` | `[1, 3]` | how many ways one node splits; one value for all tiers, or one per tier: `[[3], [2, 3], [1, 2]]` (the last repeats) |
| `max_width` | `8` | most nodes one tier may hold |
| `spacing_x` | `1.0` | distance between nodes of a tier |
| `spacing_y` | `1.0` | distance between tiers |

### zigzag

| Setting | Default | Meaning |
|---|---|---|
| `length` | `8` | nodes in each chain |
| `lanes` | `1` | chains side by side, all starting from one node |
| `swing` | `0.8` | how far a chain swings left and right |
| `cross_every` | `0` | link neighbouring lanes every n steps (0: never) |
| `lane_gap` | `2 × swing + 1.2` | distance between lanes |
| `step` | `1.0` | distance between steps down |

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
| `branch_drop` | `0.35` | how far below its trunk node a branch starts |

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
