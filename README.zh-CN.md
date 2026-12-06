# skilltree-lab

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo-dark.png"><img src="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo.png" alt="skilltree-lab" width="320"></picture></p>

[English](https://github.com/remnantlab/skilltree-lab/blob/main/README.md) · [한국어](https://github.com/remnantlab/skilltree-lab/blob/main/README.ko.md) · [日本語](https://github.com/remnantlab/skilltree-lab/blob/main/README.ja.md) · **简体中文**

> **开发中。** skilltree-lab 尚未完成，设置、文件格式和编辑器在不同版本之间可能会变化。

根据一种形状和几个数字排布技能树。**每个数字都可以在设置里修改**：层数、一个节点分出几条、
臂的数量、节点间距都由你决定。同一个种子 (seed) 总是生成同一棵树。

共有六种形状。

| 形状 | 样子 |
|---|---|
| `ring` | 从中心呈扇形伸出的臂，臂之间的空隙里架着桥 |
| `branch` | 从根开始逐层分叉、向下生长的树 |
| `grid` | 稀疏网格上的技能，前置几乎都从正上方下来，有多个起点 (Diablo II、WoW 天赋) |
| `zigzag` | 左右摆动、并排向下的链，链与链之间不相连 |
| `spine` | 一根笔直的主干，挂着分支，分支还可以再分叉 |
| `constellation` | 散布在天空中的星座，每个星座有自己的第一颗星 (Grim Dawn) |

| ring | branch | grid |
|---|---|---|
| ![ring](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/ring.svg) | ![branch](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/branch.svg) | ![grid](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/grid.svg) |
| **zigzag** | **spine** | **constellation** |
| ![zigzag](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/zigzag.svg) | ![spine](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/spine.svg) | ![constellation](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/constellation.svg) |

这是生成骨架的工具，不是成品技能树。生成之后用 `skilltree edit` 移动、添加、连接、删除节点，
手工完成。技能的名称、效果和平衡由你自己填写。

```
pip install skilltree-lab
skilltree gen examples/ring.toml -o out/ring     # out/ring/tree.json, out/ring/tree.svg
skilltree edit examples/branch.toml             # 拖动节点。Add、Connect、Delete。Save 把手工修改写回文件
skilltree shapes
skilltree figures                               # figure = 可选的 88 个星座
skilltree trace drawing.png                     # 实验功能：把手绘的星座转成 TOML (pip install skilltree-lab[trace])
```

`tree.json` 包含所有节点 (`id`、`x`、`y`、`tier`、`label`、`shape`、`ratio`、`cost`、`needs`、`need_all`)
和连线，任何引擎都能读取。`needs` 是连线指向该节点的那些节点，默认只需取得其中一个；
`need_all` 为 true 时需要全部取得。`tree.svg` 是预览图。
节点的层 (tier) 是它离最近的起点 (JSON 中的 `starts`) 有几步。
设置名写错时会报错，而不会被悄悄忽略。

## 在游戏引擎中

`tree.json` 是普通的 JSON，任何引擎都能读取。有两个用它画树的小例子：
[`examples/godot/skill_tree.gd`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/godot/skill_tree.gd) (Godot 4，挂在 Node2D 上) 和
[`examples/unity/SkillTreeView.cs`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/unity/SkillTreeView.cs) (Unity，使用 LineRenderer)。
它们把节点放在 `x`、`y` 乘以格子大小的位置，按 `shape` 和 `ratio` 画出图形，并从 `needs` 中的每个节点
画一条线。图标、名称和解锁规则由你的游戏来加。

## 设置

数量可以是固定值 (`3`)，也可以是范围 (`[1, 3]`)，范围由种子来选。`arms` 用数字或最后一个字母
指定 (`"p"` 表示 a 到 p)，最多 16 条。按臂设置的数量用字母写：`length = {a = 12, c = 20}`，
没写的臂保持默认值。距离以一个节点的宽度为单位。

### 所有形状

| 设置 | 默认 | 含义 |
|---|---|---|
| `shape` | `"ring"` | `branch`、`grid`、`zigzag`、`spine`、`constellation`、`ring` 之一 |
| `seed` | `0` | 种子相同，树就相同 |

### 汇合线 (除 `zigzag` 和 `ring` 之外的所有形状)

汇合给节点加上第二个前置：附近高一层的节点。不要求就没有汇合。
汇合不与连线交叉，不从远侧过来，不放在另一条汇合旁边，也不连接两条臂 (从起点出发的线，
或不同的起点)。因此臂、星座和根保持分开。

| 设置 | 默认 | 含义 |
|---|---|---|
| `merge` | `false` | `true` (等于 `0.3`)、`false`，或每个节点得到汇合的概率 |
| `merge_from` | `2` | 汇合的上端在这一层或更深 (起点为第 0 层) |
| `merge_reach` | `2.0` | 最长的汇合，以普通连线长度为单位 |
| `joins` | `[]` | 按编号手工加入的汇合：`[["a3", "b2"]]`。与连线交叉时给出警告 |
| `no_joins` | `[]` | 按编号去掉的汇合：`[["a2", "a5"]]`。节点自己的线不能去掉 |
| `grow` | `[]` | 手工添加的节点：`[{at = "b5", nodes = 2, side = "left"}]`。side 为 `out` (默认)、`left`、`right`，表示线向下延伸时的方向。新节点接续该臂的编号 (`b13`、`b14`) |
| `move` | `{}` | 按编号稍微移动节点：`{a3 = [0.5, -0.2]}`。以节点宽度为单位，y 向下 |
| `shift` | `{}` | 连同挂在下面的节点一起移动：`{b2 = [1, 0]}` |
| `place` | `{}` | 把节点放到指定位置：`{c1 = [4, 2]}` |
| `add` | `{}` | 按编号放置一个没有连线的新节点：`{n1 = [3, 2]}`。用 `joins` 连接时，它的第一条线是自己的线 (灰色)，而不是汇合 (橙色) |
| `remove` | `[]` | 连同连线删除节点：`["b4"]`。其他节点的编号不变。起点不能删除 |
| `cut` | `[]` | 删除任意一条线：`[["a7", "a11"]]` |
| `node_shape` | `"circle"` | 所有节点的图形：`circle`、`square`、`triangle`、`diamond`、`pentagon`、`hexagon`、`octagon`，或边数 (`7`) |
| `node_ratio` | `[1, 1]` | 图形的宽高比。`square` 配 `[2, 1]` 是横向长方形，圆则成为椭圆 |
| `cost` | `1` | 取得节点所需的点数。一个数，或按层的列表 (`[1, 1, 2, 3]`，最后一个值延续下去) |
| `node_costs` | `{}` | 按编号设置部分节点的点数：`{a5 = 4}` |
| `need_all` | `[]` | 必须取得所有连入的线才会解锁的节点：`["bc1"]` |
| `node_shapes` | `{}` | 按编号设置部分节点的图形：`{"0" = "hexagon", a3 = "square", b5 = {shape = "diamond", ratio = [1, 2]}}`。两者都以 `shape` 和 `ratio` 写入 `tree.json` |
| `meet` | `[]` | 两个节点共同通向的一个节点：`[["c5", "b12"]]`。它取两边的字母 (`bc1`)，两条臂有意在这里相遇 |
| `made_with` | | `skilltree edit` 保存时写入的值，是决定编号的设置的指纹。请勿修改 |

每个节点都有编号，显示在预览和 `tree.json` 中。只有一个起点时，起点是 `0`，
从它出发的每条线各有一个字母。有多个起点时，每个起点各有一个字母，起点本身是
`a0`、`b0`…。同一字母内向外依次编号 `a1`、`a2`、`a3`…。汇合到达的节点显示为
`a3 (+b2)`。生成形状后，用 `skilltree edit` 或上面的设置修正不对的地方。
在编辑器中：

- 拖动节点时只有它移动，连线跟着走。按住 Shift 拖动，挂在下面的节点一起移动 (`shift`)
- 点击节点会打开选择图形和比例的面板 (`node_shapes`)
- 按 Add 后点击空白处添加新节点。按 Connect 后点两个节点连线 (节点的第一条线是自己的线，灰色；
  之后的是汇合，橙色)，再选同样两个节点则删除。按 Delete 后点节点或线即删除
- 滚轮缩放，拖动空白处平移，Fit 显示全部。Undo、Reset、Save (Ctrl+Z、Ctrl+S)
- 警告即时显示：节点重叠、连线交叉、连线穿过节点、树与树重叠，以及无法连到起点的节点
  (显示为灰色，tree.json 中 tier 为 -1)

编号只由形状决定，所以手工修改不会改变节点编号；但改变种子或数量会改变编号。
从编辑器保存时会写入决定编号的设置的指纹 `made_with`。之后若改了种子、数量或形状，
`skilltree gen` 会警告手工修改可能指向了别的节点。

### ring

| 设置 | 默认 | 含义 |
|---|---|---|
| `arms` | `5` | 从中心出发的臂，也可以写字母 (`"e"`) 或范围 (`[4, 6]`) |
| `arm_tiers` | `[3, 6, 6, 9, 9, 9]` | 按层设置臂的横向节点数，某层写范围 (`[6, 9]`) 时按种子为每条臂选取 |
| `bridge_tiers` | `[1, 1, 2, 3]` | 按层设置桥的横向节点数 (`[]`：没有桥)，范围按每座桥选取 |
| `bridge_from` | `2` | 桥开始的臂层，写范围 (`[2, 4]`) 时每座桥单独选取 |
| `bridges` | `true` | 每个空隙都有桥 (`true`)、没有桥 (`false`)，或每个空隙出现桥的概率 (`0.6`) |
| `bridge_ties` | `1` | 从第一行起有几行同时连到两侧的臂：`3` 表示桥与臂在三处相连；写范围时每座桥单独选取 |
| `arm_spread` | `0.55` | 臂占自己扇区的比例，剩下的是桥的空隙 |
| `bridge_width` | `0.8` | 桥可以使用的空隙比例 |
| `first_radius` | `1.5` | 中心到第一层的距离 |
| `tier_gap` | `1.0` | 层的最小间距 (拥挤的层再往外放) |
| `node_gap` | `1.0` | 同一层节点的间距 |
| `radii` | | 手工指定臂每层的距离，例如 `[1.5, 4, 6, 8]` |

### branch

| 设置 | 默认 | 含义 |
|---|---|---|
| `tiers` | `4` | 根下面的层数，或按臂：`{a = 6, b = 3}` |
| `arms` | | 从根出发的线 (决定 `children` 的第一层) |
| `fan` | `0` | `0`：笔直向下。其他值为绕根展开的角度 (`360`：一整圈) |
| `children` | `[1, 3]` | 一个节点分出的数量。所有层一个值，或按层：`[[3], [2, 3], [1, 2]]` (最后一项重复) |
| `max_width` | `8` | 一条臂的一层最多容纳的节点数 |
| `widths` | | 手工指定每行节点数，例如 `[2, 3, 4, 3, 2]`。代替 `tiers` 和 `children` |
| `capstone` | `false` | 最后一行所有节点通向的最终节点。`true`、`false`，或 `0.15` 这样的概率。不能与 `fan` 同用 |
| `spacing_x` | `1.0` | 相邻叶子的间距。每个节点都在自己子节点的正上方 |
| `spacing_y` | `1.0` | 层间距 |

### grid

| 设置 | 默认 | 含义 |
|---|---|---|
| `columns` | `3` | 列数 |
| `rows` | `6` | 行数 |
| `per_row` | `[1, 2]` | 每行的技能数，优先选空着的列 |
| `skip` | `1` | 笔直向下的线最多能跨过的空行数 |
| `capstone` | `false` | 最后一行所有技能通向的最终节点。`true`、`false`，或概率 |
| `spacing_x` | `1.5` | 列间距 |
| `spacing_y` | `1.0` | 行间距 |

上方没有任何节点的技能是起点，一开始就已解锁。

### zigzag

| 设置 | 默认 | 含义 |
|---|---|---|
| `length` | `8` | 每条链的节点数。为范围时每条链长度不同，`{a = 12}` 指定一条臂 |
| `arms` | `1` | 从起点出发的链，并排或扇形展开 (`fan`) |
| `swing` | `[0.4, 1.0]` | 每一步左右摆动的幅度，每步单独选取 |
| `lane_gap` | `2 × 最大摆幅 + 1.2` | 链间距 |
| `step` | `[0.8, 1.2]` | 到下一个节点向下的距离，每步单独选取 |
| `fan` | `0` | `0`：臂并排全部向下。其他值为绕起点展开的角度 (`360`：一整圈) |
| `twigs` | `0` | 拐角外侧长出一小簇的概率 |
| `twig_leaves` | `[2, 3]` | 小枝末端扇形展开的节点 |
| `twig_stem` | `[0, 1]` | 拐角与扇形之间的节点 |

### spine

| 设置 | 默认 | 含义 |
|---|---|---|
| `length` | `8` | 主干的节点数 |
| `branches` | `3` | 长出分支的主干节点数 |
| `per_node` | `1` | 一个主干节点的分支数 |
| `branch_length` | `[1, 3]` | 从分支根部到末端的节点数 |
| `branch_children` | `1` | 分支节点分出的数量 (1：一条直线) |
| `sides` | `"both"` | `"left"`、`"right"`、`"both"` |
| `step` | `1.0` | 主干节点间距 |
| `branch_step` | `1.0` | 分支每个节点的横向距离 |
| `branch_row` | `0.7` | 每个分支末端占用的纵向宽度 |
| `capstone` | `false` | 主干下方的最终节点。`true`、`false`，或概率 |

### constellation

散布在天空中的星座，各自从第一颗星开始，类似奉献 (devotion) 星座的形状。

| 设置 | 默认 | 含义 |
|---|---|---|
| `arms` | `5` | 星座数量 (有 `fan` 时全都挂在起点下) |
| `stars` | `[4, 7]` | 一个星座的星数，或按臂：`{a = 9}` |
| `fork` | `0.3` | 从一颗星开始短分叉的概率 |
| `bend` | `60` | 链在一颗星处弯折的最大角度 |
| `room` | `5.0` | 一个星座占用的天空大小 |
| `fan` | `0` | `0`：星座分散，各有自己的起点。其他值为中央一个起点，星座最多两个、相隔一颗星，按这个角度展开 |
| `figure` | | 星座 (Sky & Telescope / IAU 星图连线) 的 IAU 缩写 (`"ori"`、`"uma"`)、`"random"`、自己画的 `{stars = [[x, y], ...], lines = [[0, 1], ...], start = 0}`，或它们的列表。代替 `arms` 和 `stars`。星座只保留自己的线 (无汇合)，从第一条线的端点开始，按画线顺序编号 (自画星座按 `lines` 中的顺序)。分开画的部分 (巨蛇座) 有自己的起点。星群用名字 (`"big_dipper"`、`"summer_triangle"`，见 `skilltree figures`)，或选取星座的笔画 `{name = "ori", strokes = [1, 4]}` (见 `skilltree figures ori`) |
| `star_gap` | `1.0` | 相连星之间的间距 |

## 一个文件里放多棵树

每棵树一个 `[[tree]]` 块，写上 `name`、放置位置 `at = [x, y]` (默认 `[0, 0]`)，以及这棵树的形状和设置。
编号前会加上树名 (`fire.a3`)。块内的手工修改直接使用该树内的编号 (`a3`)。在第一个块之前写
`links = [["fire.b3", "ice.a2"]]` 可以用线连接两棵树；同一棵树内部用 `joins`。在 tree.json 中，
link 的第二个节点需要第一个节点；但起点不需要任何节点，所以连入起点的 link 会变成从起点出发的线。
`skilltree edit` 会一次打开所有树。用 Connect 连接不同树的两个节点会写入 `links`，Move tree 整体移动一棵树。
Add tree 在点击处放一棵新树 (选择名字和形状，设置为默认值)，Import 把其他文件的树 (一棵或多棵)
导入到已打开的树右侧，Remove tree 连同 link 删除一棵树。在侧边列表中点击树名可以改名。
只有一棵树的文件加入第二棵时，会按块的形式保存，第一棵树的名字为文件名。
请参阅 `examples/trees.toml`。

![trees](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/trees.svg)

编辑器中用 Add 创建的新节点命名为 `n1`、`n2`…，按离起点由近到远沿着连线编号。
即使按其他顺序画出也会重新编号，所以从起点连成 `n3-n1-n2` 会变成 `n1-n2-n3`。

## 从图片读取星座 (实验功能)

`skilltree trace drawing.png` 读取由细线连接的圆形星星 (暗底亮图或亮底暗图均可)，
并输出可粘贴到设置中的 `[figure]` 块。星星是从所有边缘削去 `--erode` 像素 (默认 5)
之后仍然留下的部分，因此线必须比它细，星星必须比它粗。
请检查结果：弯曲的线、与其他星星相碰的星星容易读错。

## 许可证

MIT。但 `skilltree_lab/data/` 中的两个星座文件仍为 CC BY-SA
(见 `skilltree_lab/data/NOTICE`)。`snt.lines.json` 是 IAU 星座图上使用的 Sky & Telescope
星座连线 (IAU 本身只规定名称和边界，不规定连线)，取自 Stellarium 的 `western_SnT`。
`asterisms.lines.json` 是 Stellarium 的西方星群。星星位置取自
[d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3-Clause，`skilltree_lab/data/LICENSE.d3-celestial`)。
用 `tools/build_figures.py` 可以重新生成这两个文件。距离太近的星星被稍稍拉开，以免节点重叠。
