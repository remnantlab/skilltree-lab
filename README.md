# skilltree-lab

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo-dark.png"><img src="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo.png" alt="skilltree-lab" width="320"></picture></p>

**English** · [한국어](https://github.com/remnantlab/skilltree-lab/blob/main/README.ko.md) · [日本語](https://github.com/remnantlab/skilltree-lab/blob/main/README.ja.md) · [简体中文](https://github.com/remnantlab/skilltree-lab/blob/main/README.zh-CN.md)

> **Work in progress.** skilltree-lab is not finished yet: settings, file formats and the editor may still change between versions.

Lay out skill trees from a shape and a few numbers. **Every number is a setting**:
how many tiers, how many ways one node splits, how many arms, how far apart
nodes stand. The same seed always gives the same tree.

Six shapes:

| Shape | Looks like |
|---|---|
| `ring` | a hub, arms fanning out like wedges, bridges in the gaps between arms |
| `branch` | a root splitting downwards, tier by tier |
| `grid` | skills on a sparse grid, prerequisites mostly straight down, several starts (Diablo II, WoW talents) |
| `zigzag` | chains swinging left and right, side by side, never joined |
| `spine` | a straight trunk with side branches that can fork again |
| `constellation` | star figures scattered over the sky, each with its own first star (Grim Dawn) |

| ring | branch | grid |
|---|---|---|
| ![ring](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/ring.svg) | ![branch](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/branch.svg) | ![grid](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/grid.svg) |
| **zigzag** | **spine** | **constellation** |
| ![zigzag](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/zigzag.svg) | ![spine](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/spine.svg) | ![constellation](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/constellation.svg) |

It makes a skeleton, not a finished tree: generate one, then move, add, link and take away nodes by hand in
`skilltree edit` until it reads right. Skill names, effects and balance are yours to fill in.

```
pip install skilltree-lab
skilltree gen examples/ring.toml -o out/ring     # out/ring/tree.json, out/ring/tree.svg
skilltree edit examples/branch.toml             # drag nodes; Add, Connect, Delete; Save writes the hand fixes into the file
skilltree shapes
skilltree figures                               # the 88 constellations figure = can name
skilltree trace drawing.png                     # trial: a drawn figure as TOML (pip install skilltree-lab[trace])
```

`tree.json` holds every node (`id`, `x`, `y`, `tier`, `label`, `shape`, `ratio`, `cost`, `needs`, `need_all`)
and edge, for any engine to read. `needs` lists the nodes with a line into it; by default one of them is enough
to take it, all of them when `need_all` is true. `tree.svg` is a preview. A node's tier is how many steps it is from
the nearest start (`starts` in the JSON). A misspelt setting is an error, not silently ignored.

## In a game engine

`tree.json` is plain JSON, so any engine can read it. Two small examples draw a tree from it:
[`examples/godot/skill_tree.gd`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/godot/skill_tree.gd) (Godot 4, on a Node2D) and
[`examples/unity/SkillTreeView.cs`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/unity/SkillTreeView.cs) (Unity, with LineRenderer).
Each places a node at `x`, `y` times a cell size, draws its mark from `shape` and `ratio`, and a line
from every node in `needs`. Icons, names and unlocking are left to your game.

## Settings

A count can be fixed (`3`) or a range (`[1, 3]`), picked from by the seed. `arms` takes a number or the
last letter (`"p"` means a to p), at most 16. A per-arm count takes letters: `length = {a = 12, c = 20}`;
arms not named keep the default.
Distances are in node widths.

### Every shape

| Setting | Default | Meaning |
|---|---|---|
| `shape` | `"ring"` | `branch`, `grid`, `zigzag`, `spine`, `constellation` or `ring` |
| `seed` | `0` | same seed, same tree |

### Join lines (every shape but `zigzag` and `ring`)

A join gives a node a second prerequisite: a nearby node one tier above it. Joins are off unless asked for.
A join never crosses a line, never comes from the far side, never sits next to another join, and never
links two arms (the lines out of a start, or separate starts), so arms, star figures and roots stay apart.

| Setting | Default | Meaning |
|---|---|---|
| `merge` | `false` | `true` (same as `0.3`), `false`, or the chance each node gets a join |
| `merge_from` | `2` | the upper end of a join is at least this tier (the start is tier 0) |
| `merge_reach` | `2.0` | longest join, in typical line lengths |
| `joins` | `[]` | joins by hand, by label: `[["a3", "b2"]]`; a crossing line gives a warning |
| `no_joins` | `[]` | joins to take away, by label: `[["a2", "a5"]]`; a node's own line cannot go |
| `grow` | `[]` | nodes added by hand: `[{at = "b5", nodes = 2, side = "left"}]`; side is `out` (default), `left` or `right` as seen when the line runs down; new nodes count on in that arm (`b13`, `b14`) |
| `move` | `{}` | nudge nodes by label: `{a3 = [0.5, -0.2]}`, in node widths, y down |
| `shift` | `{}` | nudge a node with everything hanging off it: `{b2 = [1, 0]}` |
| `place` | `{}` | put a node at a spot: `{c1 = [4, 2]}` |
| `add` | `{}` | a new node by label with no line yet: `{n1 = [3, 2]}`; link it with `joins` (its first line is its own, grey, not a join) |
| `remove` | `[]` | take away nodes with their lines: `["b4"]`; the others keep their labels; a start cannot go |
| `cut` | `[]` | take away any line: `[["a7", "a11"]]` |
| `node_shape` | `"circle"` | the mark every node gets: `circle`, `square`, `triangle`, `diamond`, `pentagon`, `hexagon`, `octagon`, or a number of sides (`7`) |
| `node_ratio` | `[1, 1]` | the mark's width to height: a square with `[2, 1]` is a wide rectangle, a circle an oval |
| `cost` | `1` | points to take a node: one number, or a list by tier (`[1, 1, 2, 3]`, the last goes on) |
| `node_costs` | `{}` | a cost for some nodes by label: `{a5 = 4}` |
| `need_all` | `[]` | nodes that want every line into them taken first: `["bc1"]` |
| `node_shapes` | `{}` | a mark for some nodes by label: `{"0" = "hexagon", a3 = "square", b5 = {shape = "diamond", ratio = [1, 2]}}`. Both go into `tree.json` as `shape` and `ratio` |
| `meet` | `[]` | one node two others lead to: `[["c5", "b12"]]`; it takes both letters (`bc1`), so two arms may meet here on purpose |
| `made_with` | | written by `skilltree edit` on save: a fingerprint of the settings that decide the labels; leave it alone |

Every node has a label, shown in the preview and in `tree.json`. With one start, the start is `0` and
each line out of it is a letter; with several starts, each start is a letter and is itself `a0`, `b0`...
Within a letter, nodes count `a1`, `a2`, `a3`... outward. A node a join reaches reads `a3 (+b2)`.
Generate a shape, then fix what looks off by hand, in `skilltree edit` or by writing the settings above.
In the editor:

- drag a node: only it moves and its lines follow; Shift-drag: it moves with everything hanging off it (`shift`)
- click a node: a panel for its shape and ratio (`node_shapes`)
- Add, then an empty spot: a new node; Connect, then two nodes: a line (a node's first line is its own, grey; any
  more are joins, orange), the same two again take it away; Delete, then a node or a line
- the wheel zooms, dragging empty space pans, Fit shows it all; Undo, Reset and Save (Ctrl+Z, Ctrl+S)
- warnings show as you go: a node on another, lines crossing, a line over a node, trees overlapping, and a node left
  without a way to a start, which turns grey and gets tier -1 in tree.json

Labels come from the shape alone, so hand fixes never rename a node, but a new seed or a changed count does. Saving
from the editor writes `made_with`, a fingerprint of the settings that decide the labels; change the seed, counts
or shape afterwards and `skilltree gen` warns that the hand fixes may now point at other nodes.

### ring

| Setting | Default | Meaning |
|---|---|---|
| `arms` | `5` | arms out of the hub; a letter (`"e"`) or a range (`[4, 6]`) works too |
| `arm_tiers` | `[3, 6, 6, 9, 9, 9]` | nodes across an arm, tier by tier; a range in a tier (`[6, 9]`) is picked per arm by the seed |
| `bridge_tiers` | `[1, 1, 2, 3]` | nodes across a bridge, tier by tier (`[]`: no bridges); ranges are picked per bridge |
| `bridge_from` | `2` | the arm tier a bridge starts beside; a range (`[2, 4]`) is picked per bridge |
| `bridges` | `true` | a bridge in every gap (`true`), none (`false`), or each gap by this chance (`0.6`) |
| `bridge_ties` | `1` | bridge rows, from the first, that also reach both arms: `3` ties a bridge to the arms in three places; a range is picked per bridge |
| `arm_spread` | `0.55` | share of its slice an arm takes; the rest is the bridge's gap |
| `bridge_width` | `0.8` | share of the gap a bridge may fill |
| `first_radius` | `1.5` | distance from the hub to the first tier |
| `tier_gap` | `1.0` | least distance between tiers (a crowded tier moves further out) |
| `node_gap` | `1.0` | distance between nodes across a tier |
| `radii` | | every arm tier's distance by hand, e.g. `[1.5, 4, 6, 8]` |

### branch

| Setting | Default | Meaning |
|---|---|---|
| `tiers` | `4` | tiers below the root, or per arm: `{a = 6, b = 3}` |
| `arms` | | lines out of the root (sets the first tier of `children`) |
| `fan` | `0` | `0`: straight down; else degrees the tree spreads around the root (`360`: all round) |
| `children` | `[1, 3]` | how many ways one node splits; one value for all tiers, or one per tier: `[[3], [2, 3], [1, 2]]` (the last repeats) |
| `max_width` | `8` | most nodes one tier of one arm may hold |
| `widths` | | nodes in each row by hand, e.g. `[2, 3, 4, 3, 2]`; replaces `tiers` and `children` |
| `capstone` | `false` | one last node every node of the last row leads to; `true`, `false` or a chance such as `0.15`; not with `fan` |
| `spacing_x` | `1.0` | distance between neighbouring leaves; every node sits over its own children |
| `spacing_y` | `1.0` | distance between tiers |

### grid

| Setting | Default | Meaning |
|---|---|---|
| `columns` | `3` | columns |
| `rows` | `6` | rows |
| `per_row` | `[1, 2]` | skills in each row; emptier columns are picked first |
| `skip` | `1` | most empty rows a line straight down may jump |
| `capstone` | `false` | one last node every skill of the last row leads to; `true`, `false` or a chance |
| `spacing_x` | `1.5` | distance between columns |
| `spacing_y` | `1.0` | distance between rows |

A skill with nothing above it is a start: open from the beginning.

### zigzag

| Setting | Default | Meaning |
|---|---|---|
| `length` | `8` | nodes in each chain: a range gives each its own length, `{a = 12}` sets one arm |
| `arms` | `1` | chains out of the start node, side by side or fanned (`fan`) |
| `swing` | `[0.4, 1.0]` | how far each step swings left or right, picked per step |
| `lane_gap` | `2 × largest swing + 1.2` | distance between lanes |
| `step` | `[0.8, 1.2]` | distance down to the next node, picked per step |
| `fan` | `0` | `0`: arms side by side, all going down; else degrees the arms spread around the start (`360`: all round) |
| `twigs` | `0` | chance a bend grows a small cluster on its outer side |
| `twig_leaves` | `[2, 3]` | nodes fanning out at the end of a twig |
| `twig_stem` | `[0, 1]` | nodes between the bend and that fan |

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
| `capstone` | `false` | one last node below the trunk; `true`, `false` or a chance |

### constellation

Star figures scattered over the sky, each from its own first star, like devotion constellations.

| Setting | Default | Meaning |
|---|---|---|
| `arms` | `5` | figures (with `fan`, each hangs off the start node) |
| `stars` | `[4, 7]` | stars in one figure, or per arm: `{a = 9}` |
| `fork` | `0.3` | chance a star starts a short side chain |
| `bend` | `60` | most degrees a chain turns at one star |
| `room` | `5.0` | sky each figure gets |
| `fan` | `0` | `0`: figures scattered, each its own start; else one start in the middle with at most 2 figures, one star gap away, spread over this many degrees |
| `figure` | | a constellation (Sky & Telescope / IAU chart lines) by its IAU abbreviation (`"ori"`, `"uma"`), `"random"`, a drawn one `{stars = [[x, y], ...], lines = [[0, 1], ...], start = 0}`, or a list of these; replaces `arms` and `stars`. A figure keeps exactly its own lines (no joins): it starts at the first line tip drawn, numbers run along the lines in the order they were drawn (for a drawn figure, the order `lines` lists them), and a part drawn apart (Serpens) gets its own start. An asterism by name (`"big_dipper"`, `"summer_triangle"`; `skilltree figures` lists them), or any strokes of a figure, `{name = "ori", strokes = [1, 4]}` (`skilltree figures ori` lists them) |
| `star_gap` | `1.0` | distance between linked stars |

## Several trees in one file

Give each tree a `[[tree]]` block with a `name` and where it stands, `at = [x, y]` (default `[0, 0]`), and its own
shape and settings. Labels then carry the tree's name (`fire.a3`); hand fixes inside a block use the tree's own
labels (`a3`). `links = [["fire.b3", "ice.a2"]]`, before the first block, draws lines between trees; inside one
tree use its `joins`. In tree.json the second label of a link needs the first, except that a start never
needs anything: a link into a start runs out of it. `skilltree edit` opens every tree at once: Connect across two trees writes `links`, and
Move tree drags a whole tree. Add tree puts a new tree (a name and a shape, default settings) where you
click; Import brings in the trees of another file, one tree or many, to the right of what is open; Remove tree takes a
whole tree away with its links; click a tree's name in the side panel to rename it. A file of one tree that gets a second is saved as blocks, the first named after the
file. See `examples/trees.toml`.

![trees](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/trees.svg)

New nodes from the editor's Add are named `n1`, `n2`… and numbered outward along their lines, nearest the start
first; drawing them in another order renumbers them, so `n3-n1-n2` out from the start becomes `n1-n2-n3`.

## Drawn figures from a picture (trial)

`skilltree trace drawing.png` reads round stars joined by thinner lines, light on dark or dark on light,
and prints a `[figure]` block to paste into a config. Stars are what survives shaving `--erode` pixels
(default 5) off every edge, so lines must be thinner than that and stars wider. Check the result: a
line that bends or a star touching another is easily misread.

## License

MIT, except the two figure files in `skilltree_lab/data/`, which stay CC BY-SA (see
`skilltree_lab/data/NOTICE`): `snt.lines.json` holds Sky & Telescope's figures, the ones on the IAU's
constellation charts (the IAU itself defines only names and boundaries, not lines), from Stellarium's
`western_SnT` sky culture; `asterisms.lines.json` holds Stellarium's western asterisms. Star positions
come from [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3-Clause,
`skilltree_lab/data/LICENSE.d3-celestial`). `tools/build_figures.py` rebuilds both files. Tight stars are
nudged apart so no two nodes overlap.
