# Changelog

## Unreleased

- `ring` is the main shape and the default when `shape` is left out.
- `ring` takes a range for `arms` and for any tier of `arm_tiers` or `bridge_tiers`, picked by the seed,
  and `arms` as a letter, as the other shapes already did.
- `ring` bridges: `bridges` makes each gap's bridge a chance, `bridge_from` takes a range per bridge,
  and `bridge_ties` ties a bridge to both arms in several places. A first bridge row of two or more nodes
  no longer crosses its own lines.
- Godot and Unity examples that draw `tree.json`.

## 0.1.0

First release.

- Six shapes: `branch`, `grid`, `zigzag`, `spine`, `constellation` (88 IAU constellations with
  Sky & Telescope lines, 71 asterisms, or figures you draw) and `ring`.
- Every number is a setting; a misspelt setting is an error. The same seed gives the same tree.
- Every node has a fixed label (`0`, `a1`, `b3`...). Hand fixes by label: `move`, `shift`, `place`, `grow`,
  `meet`, `joins`, `no_joins`, `add`, `remove`, `cut`, `node_shapes`.
- Switchable join lines (`merge`); node marks of any regular polygon with a width-to-height ratio.
- `tree.json` for any engine: positions, tiers, labels, marks, `cost`, `needs`, `need_all`.
- Several trees in one file (`[[tree]]` blocks with `name` and `at`) joined by `links`.
- `skilltree edit`: a browser editor on this machine. Drag (Shift: with what hangs off it), add, connect and
  delete nodes and lines, a node panel for marks, add, import, move, rename and remove trees, zoom and pan,
  warnings as you go. Saving writes the hand fixes into the file with `made_with`, so a later change of seed
  or counts is caught.
- `skilltree trace` (trial): read a drawn figure from a picture.
