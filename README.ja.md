# skilltree-lab

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo-dark.png"><img src="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo.png" alt="skilltree-lab" width="320"></picture></p>

[English](https://github.com/remnantlab/skilltree-lab/blob/main/README.md) · [한국어](https://github.com/remnantlab/skilltree-lab/blob/main/README.ko.md) · **日本語** · [简体中文](https://github.com/remnantlab/skilltree-lab/blob/main/README.zh-CN.md)

> **開発中です。** skilltree-lab はまだ完成していません。設定、ファイル形式、エディタはバージョンごとに変わることがあります。

形といくつかの数値からスキルツリーを配置します。**すべての数値は設定で変えられます**。
段の数、1つのノードが何本に分かれるか、腕の数、ノードの間隔まで決められます。
同じシードからは、いつも同じツリーが生まれます。

形は6種類です。

| 形 | 見た目 |
|---|---|
| `ring` | 中心から腕が扇形に広がり、腕の間のすき間に橋が架かります |
| `branch` | 根から段ごとに分かれて下へ伸びる木 |
| `grid` | まばらな格子に並ぶスキル。前提はほぼ真上から下りてきて、開始ノードが複数あります (Diablo II、WoW のタレント) |
| `zigzag` | 左右に振れながら並んで下りる鎖。鎖同士はつなぎません |
| `spine` | まっすぐな幹に枝が付き、枝はさらに分かれることもあります |
| `constellation` | 空に散らばる星座。星座ごとに最初の星があります (Grim Dawn) |

| ring | branch | grid |
|---|---|---|
| ![ring](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/ring.svg) | ![branch](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/branch.svg) | ![grid](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/grid.svg) |
| **zigzag** | **spine** | **constellation** |
| ![zigzag](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/zigzag.svg) | ![spine](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/spine.svg) | ![constellation](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/constellation.svg) |

完成したツリーではなく、骨組みを作る道具です。生成したあと `skilltree edit` でノードを動かし、足し、
つなぎ、消して、手で仕上げてください。スキルの名前、効果、バランスはご自身で埋めます。

```
pip install skilltree-lab
skilltree gen examples/ring.toml -o out/ring     # out/ring/tree.json, out/ring/tree.svg
skilltree edit examples/branch.toml             # ノードをドラッグ。Add、Connect、Delete。Save で手直しをファイルに書きます
skilltree shapes
skilltree figures                               # figure = で選べる88の星座
skilltree trace drawing.png                     # 試験機能: 描いた星座を TOML に (pip install skilltree-lab[trace])
```

`tree.json` にはすべてのノード (`id`、`x`、`y`、`tier`、`label`、`shape`、`ratio`、`cost`、`needs`、`need_all`)
と線が入っていて、どのエンジンからでも読めます。`needs` はそのノードへ線が入ってくるノードの一覧で、
既定ではそのうち1つを取れば十分です。`need_all` が true ならすべて必要です。`tree.svg` はプレビュー画像です。
ノードの段 (tier) は、いちばん近い開始ノード (JSON の `starts`) から何歩離れているかです。
設定名を書き間違えると、黙って無視せずにエラーになります。

## ゲームエンジンで

`tree.json` はただの JSON なので、どのエンジンでも読めます。これからツリーを描く小さな例が2つあります:
[`examples/godot/skill_tree.gd`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/godot/skill_tree.gd) (Godot 4、Node2D に付けます) と
[`examples/unity/SkillTreeView.cs`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/unity/SkillTreeView.cs) (Unity、LineRenderer を使います)。
ノードを `x`、`y` にセルの大きさを掛けた位置に置き、`shape` と `ratio` で図形を描き、`needs` のノードごとに
線を引きます。アイコン、名前、習得の規則はゲーム側で付けてください。

## 設定

数は固定 (`3`) でも範囲 (`[1, 3]`) でもよく、範囲ならシードで選ばれます。`arms` は数か最後の文字で
指定します (`"p"` なら a から p まで)。最大16です。腕ごとの数は文字で書きます: `length = {a = 12, c = 20}`。
書かなかった腕は既定値のままです。距離の単位はノード1つ分の幅です。

### すべての形

| 設定 | 既定 | 意味 |
|---|---|---|
| `shape` | `"ring"` | `branch`、`grid`、`zigzag`、`spine`、`constellation`、`ring` のどれか |
| `seed` | `0` | 同じシードなら同じツリー |

### 合流線 (`zigzag` と `ring` 以外のすべての形)

合流は、ノードに2つ目の前提を与えます。近くにある1段上のノードです。頼まない限り合流はありません。
合流は線と交差せず、遠い側からは来ず、別の合流の隣には置かれず、2本の腕 (開始ノードから出る線、
または別々の開始ノード) をつなぎません。そのため腕、星座、根は離れたままです。

| 設定 | 既定 | 意味 |
|---|---|---|
| `merge` | `false` | `true` (`0.3` と同じ)、`false`、またはノードごとに合流が付く確率 |
| `merge_from` | `2` | 合流の上の端はこの段以上 (開始ノードが段 0) |
| `merge_reach` | `2.0` | いちばん長い合流。ふつうの線の長さが単位 |
| `joins` | `[]` | 番号で手で入れる合流: `[["a3", "b2"]]`。線と交差すると警告します |
| `no_joins` | `[]` | 番号で外す合流: `[["a2", "a5"]]`。ノード自身の線は外せません |
| `grow` | `[]` | 手で足すノード: `[{at = "b5", nodes = 2, side = "left"}]`。side は `out` (既定)、`left`、`right` で、線が下へ伸びるときの向きです。新しいノードはその腕の続き番号になります (`b13`、`b14`) |
| `move` | `{}` | 番号でノードを少し動かします: `{a3 = [0.5, -0.2]}`。ノード幅が単位で、y は下向き |
| `shift` | `{}` | ノードを、そこにぶら下がるノードごと動かします: `{b2 = [1, 0]}` |
| `place` | `{}` | ノードを決めた場所に置きます: `{c1 = [4, 2]}` |
| `add` | `{}` | 線のない新しいノードを番号で置きます: `{n1 = [3, 2]}`。`joins` でつなぐと、その最初の線は合流 (オレンジ) ではなく自分の線 (灰色) です |
| `remove` | `[]` | ノードを線ごと消します: `["b4"]`。ほかのノードの番号は変わりません。開始ノードは消せません |
| `cut` | `[]` | どの線でも消します: `[["a7", "a11"]]` |
| `node_shape` | `"circle"` | すべてのノードの図形: `circle`、`square`、`triangle`、`diamond`、`pentagon`、`hexagon`、`octagon`、または辺の数 (`7`) |
| `node_ratio` | `[1, 1]` | 図形の幅と高さの比。`square` に `[2, 1]` なら横長の長方形、円なら楕円 |
| `cost` | `1` | ノードを取るのに要るポイント。数1つ、または段ごとの一覧 (`[1, 1, 2, 3]`、最後の値が続きます) |
| `node_costs` | `{}` | 番号で一部のノードのポイント: `{a5 = 4}` |
| `need_all` | `[]` | 入ってくる線をすべて取らないと開かないノード: `["bc1"]` |
| `node_shapes` | `{}` | 番号で一部のノードの図形: `{"0" = "hexagon", a3 = "square", b5 = {shape = "diamond", ratio = [1, 2]}}`。どちらも `tree.json` に `shape` と `ratio` として入ります |
| `meet` | `[]` | 2つのノードが向かう1つのノード: `[["c5", "b12"]]`。両方の文字を取り (`bc1`)、2本の腕がここで意図して出会います |
| `made_with` | | `skilltree edit` が保存時に書く値で、番号を決める設定の指紋です。触らないでください |

すべてのノードに番号があり、プレビューと `tree.json` に出ます。開始ノードが1つなら開始ノードは `0` で、
そこから出る線ごとに文字が付きます。開始ノードが複数なら、開始ノードごとに文字が付き、開始ノード自身は
`a0`、`b0`… です。文字の中では外へ向かって `a1`、`a2`、`a3`… と数えます。合流が届くノードは
`a3 (+b2)` と表示されます。形を生成したら、おかしなところを `skilltree edit` か上の設定で手直しします。
エディタでは:

- ノードをドラッグすると、そのノードだけが動き、線が付いてきます。Shift を押してドラッグすると、ぶら下がるノードごと動きます (`shift`)
- ノードをクリックすると、図形と比を選ぶパネルが開きます (`node_shapes`)
- Add のあと空いた場所をクリックで新しいノード。Connect のあと2つのノードで線 (ノードの最初の線は自分の線で灰色、
  それ以降は合流でオレンジ)。同じ2つをもう一度選ぶと消えます。Delete のあとノードか線で消えます
- ホイールで拡大・縮小、空いた場所のドラッグで移動、Fit で全体表示。Undo、Reset、Save (Ctrl+Z、Ctrl+S)
- 警告はすぐに出ます: ノードの重なり、線の交差、ノードの上を通る線、ツリーの重なり、そして開始ノードまで
  つながらないノード (灰色になり、tree.json で tier が -1)

番号は形だけで決まるので、手直ししてもノードの番号は変わりません。ただしシードや数を変えると変わります。
エディタから保存すると、番号を決める設定の指紋 `made_with` が書かれます。そのあとシード、数、形を変えると、
手直しが別のノードを指しているかもしれないと `skilltree gen` が警告します。

### ring

| 設定 | 既定 | 意味 |
|---|---|---|
| `arms` | `5` | 中心から出る腕。文字 (`"e"`) や範囲 (`[4, 6]`) も使えます |
| `arm_tiers` | `[3, 6, 6, 9, 9, 9]` | 腕の横方向のノード数を段ごとに。段に範囲 (`[6, 9]`) を書くと腕ごとにシードで選ばれます |
| `bridge_tiers` | `[1, 1, 2, 3]` | 橋の横方向のノード数を段ごとに (`[]`: 橋なし)。範囲は橋ごとに選ばれます |
| `bridge_from` | `2` | 橋が始まる腕の段。範囲 (`[2, 4]`) なら橋ごとに選ばれます |
| `bridges` | `true` | すべてのすき間に橋 (`true`)、橋なし (`false`)、またはすき間ごとに橋ができる確率 (`0.6`) |
| `bridge_ties` | `1` | 最初の行から何行までが両側の腕につながるか。`3` なら橋は腕と3か所でつながります。範囲なら橋ごとに選ばれます |
| `arm_spread` | `0.55` | 自分の扇のうち腕が使う割合。残りが橋のすき間です |
| `bridge_width` | `0.8` | すき間のうち橋が使える割合 |
| `first_radius` | `1.5` | 中心から最初の段までの距離 |
| `tier_gap` | `1.0` | 段の最小の間隔 (混んだ段はさらに外へ) |
| `node_gap` | `1.0` | 同じ段のノードの間隔 |
| `radii` | | 腕の各段の距離を手で: 例 `[1.5, 4, 6, 8]` |

### branch

| 設定 | 既定 | 意味 |
|---|---|---|
| `tiers` | `4` | 根の下の段数、または腕ごと: `{a = 6, b = 3}` |
| `arms` | | 根から出る線 (`children` の最初の段を決めます) |
| `fan` | `0` | `0`: まっすぐ下。それ以外は根の周りに広がる角度 (`360`: 一周) |
| `children` | `[1, 3]` | 1つのノードが分かれる数。全段に1つの値、または段ごと: `[[3], [2, 3], [1, 2]]` (最後が繰り返されます) |
| `max_width` | `8` | 1本の腕の1段に入る最大のノード数 |
| `widths` | | 各行のノード数を手で: 例 `[2, 3, 4, 3, 2]`。`tiers` と `children` の代わりになります |
| `capstone` | `false` | 最後の行のすべてのノードが向かう最後のノード。`true`、`false`、または `0.15` のような確率。`fan` とは併用できません |
| `spacing_x` | `1.0` | 隣り合う葉の間隔。どのノードも自分の子の真上にあります |
| `spacing_y` | `1.0` | 段の間隔 |

### grid

| 設定 | 既定 | 意味 |
|---|---|---|
| `columns` | `3` | 列 |
| `rows` | `6` | 行 |
| `per_row` | `[1, 2]` | 各行のスキル数。空いている列から先に選ばれます |
| `skip` | `1` | まっすぐ下りる線が飛び越せる空の行の最大数 |
| `capstone` | `false` | 最後の行のすべてのスキルが向かう最後のノード。`true`、`false`、または確率 |
| `spacing_x` | `1.5` | 列の間隔 |
| `spacing_y` | `1.0` | 行の間隔 |

上に何もないスキルは開始ノードで、最初から開いています。

### zigzag

| 設定 | 既定 | 意味 |
|---|---|---|
| `length` | `8` | 各鎖のノード数。範囲なら鎖ごとに長さが変わり、`{a = 12}` で1本の腕を決めます |
| `arms` | `1` | 開始ノードから出る鎖。並べるか扇形に広げます (`fan`) |
| `swing` | `[0.4, 1.0]` | 1歩ごとに左右へ振れる幅。1歩ごとに選ばれます |
| `lane_gap` | `2 × 最大の振れ幅 + 1.2` | 鎖の間隔 |
| `step` | `[0.8, 1.2]` | 次のノードまで下がる距離。1歩ごとに選ばれます |
| `fan` | `0` | `0`: 腕を並べてすべて下へ。それ以外は開始ノードの周りに広がる角度 (`360`: 一周) |
| `twigs` | `0` | 曲がり角の外側に小さな房が付く確率 |
| `twig_leaves` | `[2, 3]` | 小枝の先で扇形に広がるノード |
| `twig_stem` | `[0, 1]` | 曲がり角とその扇の間のノード |

### spine

| 設定 | 既定 | 意味 |
|---|---|---|
| `length` | `8` | 幹のノード数 |
| `branches` | `3` | 枝が出る幹のノード数 |
| `per_node` | `1` | 1つの幹ノードの枝の数 |
| `branch_length` | `[1, 3]` | 枝の付け根から先までのノード数 |
| `branch_children` | `1` | 枝のノードが分かれる数 (1: ただの線) |
| `sides` | `"both"` | `"left"`、`"right"`、`"both"` |
| `step` | `1.0` | 幹のノードの間隔 |
| `branch_step` | `1.0` | 枝のノード1つごとの横の距離 |
| `branch_row` | `0.7` | 枝の先1つが取る縦の幅 |
| `capstone` | `false` | 幹の下の最後のノード。`true`、`false`、または確率 |

### constellation

空に散らばる星座で、それぞれ最初の星から始まります。献身 (devotion) の星座のような形です。

| 設定 | 既定 | 意味 |
|---|---|---|
| `arms` | `5` | 星座の数 (`fan` があれば、どれも開始ノードからぶら下がります) |
| `stars` | `[4, 7]` | 1つの星座の星の数、または腕ごと: `{a = 9}` |
| `fork` | `0.3` | 星から短い枝分かれが始まる確率 |
| `bend` | `60` | 1つの星で鎖が曲がる最大の角度 |
| `room` | `5.0` | 星座1つが使う空の広さ |
| `fan` | `0` | `0`: 星座がばらばらで、それぞれ自分の開始ノード。それ以外は中央に開始ノードが1つあり、星座は最大2つ、星1つ分離れて、この角度に広がります |
| `figure` | | 星座 (Sky & Telescope / IAU 星図の線) の IAU 略号 (`"ori"`、`"uma"`)、`"random"`、自分で描いたもの `{stars = [[x, y], ...], lines = [[0, 1], ...], start = 0}`、またはそれらの一覧。`arms` と `stars` の代わりになります。星座は自分の線だけを保ちます (合流なし)。最初に引いた線の端から始まり、番号は線を引いた順に付きます (描いた星座は `lines` に書いた順)。離れて描かれた部分 (へび座) は自分の開始ノードを持ちます。星群を名前で (`"big_dipper"`、`"summer_triangle"`。`skilltree figures` で一覧)、または星座の画を選んで `{name = "ori", strokes = [1, 4]}` (`skilltree figures ori` で一覧) |
| `star_gap` | `1.0` | つながった星の間隔 |

## 1つのファイルに複数のツリー

ツリーごとに `[[tree]]` ブロックを置き、`name` と置く場所 `at = [x, y]` (既定 `[0, 0]`)、そのツリーの形と
設定を書きます。番号の前にツリーの名前が付きます (`fire.a3`)。ブロックの中の手直しは、そのツリーの番号
(`a3`) をそのまま使います。最初のブロックの前に `links = [["fire.b3", "ice.a2"]]` と書くとツリー同士を
線でつなぎ、1つのツリーの中では `joins` を使います。tree.json では link の2番目のノードが1番目を必要と
しますが、開始ノードは何も必要としないので、開始ノードへ入る link は開始ノードから出る線になります。
`skilltree edit` はすべてのツリーを一度に開きます。別のツリーの2つのノードを Connect でつなぐと `links` に
入り、Move tree でツリーを丸ごと動かします。Add tree はクリックした場所に新しいツリー (名前と形を選び、
設定は既定値) を置き、Import はほかのファイルのツリー (1つでも複数でも) を開いているものの右に取り込み、
Remove tree はツリーを link ごと消します。横の一覧でツリーの名前をクリックすると名前を変えられます。
ツリーが1つのファイルに2つ目が加わると、ブロックの形で保存され、最初のツリーの名前はファイル名になります。
`examples/trees.toml` をご覧ください。

![trees](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/trees.svg)

エディタの Add で作った新しいノードは `n1`、`n2`… と名付けられ、開始ノードに近いものから線に沿って番号が
付きます。別の順で描いても番号を付け直すので、開始ノードから `n3-n1-n2` とつながれば `n1-n2-n3` になります。

## 絵から星座を読む (試験機能)

`skilltree trace drawing.png` は、細い線でつながった丸い星を読み取ります (暗い地に明るい絵でも、明るい地に
暗い絵でも)。そして設定に貼り付ける `[figure]` ブロックを出力します。星は、すべての縁から `--erode`
ピクセル (既定 5) を削っても残るものです。ですから線はそれより細く、星はそれより太くなければなりません。
結果を確かめてください。曲がった線や、ほかの星に触れている星は読み違えやすいです。

## ライセンス

MIT です。ただし `skilltree_lab/data/` の2つの星座ファイルは CC BY-SA のままです
(`skilltree_lab/data/NOTICE` を参照)。`snt.lines.json` は IAU の星座図に載っている Sky & Telescope の
星座線で (IAU 自体が定めるのは名前と境界だけで、線は定めていません)、Stellarium の `western_SnT` から
取っています。`asterisms.lines.json` は Stellarium の西洋の星群です。星の位置は
[d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3-Clause、`skilltree_lab/data/LICENSE.d3-celestial`)
から取っています。`tools/build_figures.py` で両方のファイルを作り直せます。近すぎる星は、ノードが重ならない
ように少し離してあります。
