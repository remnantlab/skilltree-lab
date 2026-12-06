# skilltree-lab

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo-dark.png"><img src="https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/logo.png" alt="skilltree-lab" width="320"></picture></p>

[English](https://github.com/remnantlab/skilltree-lab/blob/main/README.md) · **한국어** · [日本語](https://github.com/remnantlab/skilltree-lab/blob/main/README.ja.md) · [简体中文](https://github.com/remnantlab/skilltree-lab/blob/main/README.zh-CN.md)

> **아직 만드는 중입니다.** skilltree-lab은 완성 단계가 아닙니다. 설정, 파일 형식, 편집기는 버전마다 바뀔 수 있습니다.

모양과 숫자 몇 개로 스킬 트리를 배치합니다. **모든 수치를 설정할 수 있습니다.**
단 수, 한 칸이 몇 갈래로 갈라지는지, 줄 수, 칸 사이 간격까지 정할 수 있습니다.
시드가 같으면 언제나 같은 트리가 나옵니다.

모양은 여섯 가지입니다.

| 모양 | 생김새 |
|---|---|
| `ring` | 중심에서 팔이 부채꼴로 퍼지고, 팔 사이 빈 곳에 다리가 놓임 |
| `branch` | 뿌리에서 단마다 갈라져 내려가는 나무 |
| `grid` | 듬성듬성한 격자 위의 스킬. 선행 조건은 대부분 위에서 곧게 내려오고, 시작 칸이 여러 개 (디아블로 2, WoW 특성) |
| `zigzag` | 좌우로 꺾이며 나란히 내려가는 사슬 (줄끼리 잇지 않음) |
| `spine` | 곧은 줄기에 곁가지가 붙고, 곁가지도 다시 갈라질 수 있음 |
| `constellation` | 하늘에 흩어진 별자리 묶음, 별자리마다 시작 별이 따로 있음 (Grim Dawn) |

| ring | branch | grid |
|---|---|---|
| ![ring](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/ring.svg) | ![branch](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/branch.svg) | ![grid](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/grid.svg) |
| **zigzag** | **spine** | **constellation** |
| ![zigzag](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/zigzag.svg) | ![spine](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/spine.svg) | ![constellation](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/constellation.svg) |

완성된 트리가 아니라 뼈대를 만들어 주는 도구입니다. 만든 다음 `skilltree edit`에서 칸을 옮기고, 더하고, 잇고,
지우며 손으로 다듬어 씁니다. 스킬 이름, 효과, 밸런스는 직접 채웁니다.

```
pip install skilltree-lab
skilltree gen examples/ring.toml -o out/ring     # out/ring/tree.json, out/ring/tree.svg
skilltree edit examples/branch.toml             # 칸 끌기, Add(칸 추가), Connect(잇기), Delete(칸·선 지우기), Save로 파일에 씁니다
skilltree shapes
skilltree figures                               # figure = 로 고를 수 있는 별자리 88개
skilltree trace drawing.png                     # 시험 기능: 그린 별자리를 TOML로 (pip install skilltree-lab[trace])
```

`tree.json`에는 모든 칸(`id`, `x`, `y`, `tier`, `label`, `shape`, `ratio`, `cost`, `needs`, `need_all`)과
연결선이 들어 있어서 어느 엔진에서든 읽을 수 있습니다. `needs`는 그 칸으로 선이 들어오는 칸들이고, 기본은 그중
하나만 찍으면 되며 `need_all`이 true면 모두 찍어야 합니다. `tree.svg`는 미리 보기 그림입니다. 칸의 단(tier)은 가장 가까운 시작
칸(JSON의 `starts`)에서 몇 걸음 떨어졌는지입니다. 설정 이름을 잘못 쓰면 조용히 무시하지 않고 오류로 알려 줍니다.

## 게임 엔진에서

`tree.json`은 그냥 JSON이라 어느 엔진에서나 읽을 수 있습니다. 이 파일로 트리를 그리는 작은 예제가 둘 있습니다:
[`examples/godot/skill_tree.gd`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/godot/skill_tree.gd) (Godot 4, Node2D에 붙임)와
[`examples/unity/SkillTreeView.cs`](https://github.com/remnantlab/skilltree-lab/blob/main/examples/unity/SkillTreeView.cs) (Unity, LineRenderer 사용).
노드를 `x`, `y`에 칸 크기를 곱한 자리에 놓고, `shape`와 `ratio`로 모양을 그리고, `needs`의 노드마다
선을 긋습니다. 아이콘, 이름, 배우기 규칙은 게임 쪽에서 붙입니다.

## 설정

개수는 고정값(`3`)이나 범위(`[1, 3]`)로 줄 수 있습니다. 범위면 시드에 따라 그 안에서
고릅니다. 거리는 칸 하나의 폭이 단위입니다.
`arms`는 숫자나 마지막 글자로 정합니다(`"p"`면 a부터 p까지). 최대 16개입니다. 팔마다 다른 수는 글자로 적습니다:
`length = {a = 12, c = 20}`. 적지 않은 팔은 기본값을 씁니다.

### 모든 모양

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `shape` | `"ring"` | `branch`, `grid`, `zigzag`, `spine`, `constellation`, `ring` 중 하나 |
| `seed` | `0` | 시드가 같으면 같은 트리 |

### 합류 선 (`zigzag`, `ring` 제외 모든 모양)

합류는 칸에 선행 조건을 하나 더 붙입니다. 바로 위 단의 가까운 칸에서 선이 하나 더 들어옵니다. 따로 켜지 않으면 꺼져 있습니다.
합류 선은 다른 선과 엇갈리지 않고, 반대쪽에서 들어오지 않고, 다른 합류 바로 옆에 붙지 않습니다.
팔(시작 칸에서 나가는 선, 또는 서로 다른 시작 칸)끼리도 잇지 않으므로 팔끼리, 별자리끼리, 뿌리끼리는 떨어진 채로 남습니다.

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `merge` | `false` | `true`(`0.3`과 같음), `false`, 또는 칸마다 합류가 붙을 확률 |
| `merge_from` | `2` | 합류 선의 위쪽 끝은 이 단 이상 (시작 칸이 0단) |
| `merge_reach` | `2.0` | 합류 선의 최대 길이. 보통 선 길이의 몇 배인지 |
| `joins` | `[]` | 직접 넣는 합류. 번호로 적습니다: `[["a3", "b2"]]`. 다른 선과 엇갈리면 경고를 냅니다 |
| `no_joins` | `[]` | 빼는 합류. 번호로 적습니다: `[["a2", "a5"]]`. 칸의 원래 선은 뺄 수 없습니다 |
| `grow` | `[]` | 직접 붙이는 칸: `[{at = "b5", nodes = 2, side = "left"}]`. side는 `out`(기본), `left`, `right`이고 선이 아래로 갈 때 화면에서 본 방향입니다. 새 칸은 그 팔 번호를 이어 받습니다 (`b13`, `b14`) |
| `move` | `{}` | 번호로 칸을 옮깁니다: `{a3 = [0.5, -0.2]}`. 칸 폭 단위, y는 아래로 |
| `shift` | `{}` | 칸과 거기 매달린 칸들을 함께 옮깁니다: `{b2 = [1, 0]}` |
| `place` | `{}` | 칸을 정한 자리에 놓습니다: `{c1 = [4, 2]}` |
| `add` | `{}` | 선 없는 새 칸을 번호로 놓습니다: `{n1 = [3, 2]}`. `joins`로 이으면 그 첫 선은 합류(주황)가 아니라 제 선(회색)입니다 |
| `remove` | `[]` | 칸을 선과 함께 지웁니다: `["b4"]`. 다른 칸 번호는 그대로이고, 시작 칸은 지울 수 없습니다 |
| `cut` | `[]` | 어떤 선이든 지웁니다: `[["a7", "a11"]]` |
| `node_shape` | `"circle"` | 모든 칸의 도형입니다: `circle`(원), `square`(정사각형), `triangle`(삼각형), `diamond`(마름모), `pentagon`, `hexagon`, `octagon`, 또는 변의 수(`7`) |
| `node_ratio` | `[1, 1]` | 도형의 가로 대 세로 비율입니다. 정사각형에 `[2, 1]`을 주면 옆으로 긴 직사각형, 원은 타원이 됩니다 |
| `cost` | `1` | 칸을 찍는 데 드는 점수. 숫자 하나 또는 단마다 목록(`[1, 1, 2, 3]`, 마지막 값이 이어짐) |
| `node_costs` | `{}` | 번호로 일부 칸의 점수: `{a5 = 4}` |
| `need_all` | `[]` | 들어오는 선을 모두 찍어야 열리는 칸: `["bc1"]` |
| `node_shapes` | `{}` | 번호로 일부 칸만 다른 도형을 줍니다: `{"0" = "hexagon", a3 = "square", b5 = {shape = "diamond", ratio = [1, 2]}}`. `tree.json`에 `shape`, `ratio`로 들어갑니다 |
| `meet` | `[]` | 두 칸이 함께 이어지는 칸 하나: `[["c5", "b12"]]`. 두 글자를 다 받아 `bc1`처럼 불립니다. 팔끼리 일부러 만나게 할 때 씁니다 |
| `made_with` | | `skilltree edit`가 저장할 때 적는 값으로, 번호를 정하는 설정의 지문입니다. 손대지 않습니다 |

모든 칸에는 번호가 있고, 미리보기와 `tree.json`에 나옵니다. 시작 칸이 하나면 시작 칸이 `0`이고,
거기서 나가는 선마다 글자가 붙습니다. 시작 칸이 여럿이면 시작 칸마다 글자가 붙고, 시작 칸 자신은 `a0`, `b0`…입니다.
한 글자 안에서는 바깥으로 갈수록 `a1`, `a2`, `a3`…으로 셉니다. 합류가 들어온 칸은 `a3 (+b2)`처럼 보입니다.
모양을 만든 다음 어색한 곳은 `skilltree edit`에서 고치거나 위 설정을 직접 적어 손봅니다. 편집 화면에서는:

- 칸을 끌면 그 칸만 움직이고 선이 따라옵니다. Shift를 누르고 끌면 매달린 칸까지 함께 옮깁니다(`shift`)
- 칸을 누르면 도형과 비율을 고르는 패널이 열립니다(`node_shapes`)
- Add를 누르고 빈 곳을 누르면 새 칸, Connect를 누르고 두 칸을 누르면 선(칸의 첫 선은 제 선으로 회색, 그다음부터는
  합류로 주황), 같은 두 칸을 다시 누르면 지워집니다. Delete를 누르고 칸이나 선을 누르면 지워집니다
- 휠로 확대·축소, 빈 곳을 끌면 화면 이동, Fit은 전체 보기입니다. Undo, Reset, Save(Ctrl+Z, Ctrl+S)
- 경고는 바로 보입니다: 칸 겹침, 선 엇갈림, 칸 위를 지나는 선, 트리 겹침, 그리고 시작 칸까지 이어지지 않은 칸
  (회색이 되고 tree.json에서 tier가 -1)

번호는 모양만으로 정해지므로 손질해도 칸 번호는 바뀌지 않습니다. 다만 시드나 칸 수를 바꾸면 달라집니다. 편집
화면에서 저장하면 번호를 정하는 설정의 지문인 `made_with`가 함께 적히고, 그 뒤에 시드나 칸 수, 모양을 바꾸면
`skilltree gen`이 손질한 내용이 다른 칸을 가리킬 수 있다고 경고합니다.

### ring

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `arms` | `5` | 중심에서 나가는 팔 수. 글자(`"e"`)나 범위(`[4, 6]`)도 됩니다 |
| `arm_tiers` | `[3, 6, 6, 9, 9, 9]` | 팔의 단마다 칸 수. 단에 범위(`[6, 9]`)를 적으면 팔마다 시드로 고릅니다 |
| `bridge_tiers` | `[1, 1, 2, 3]` | 다리의 단마다 칸 수 (`[]`이면 다리 없음). 범위는 다리마다 고릅니다 |
| `bridge_from` | `2` | 다리가 시작되는 팔의 단. 범위(`[2, 4]`)면 다리마다 고릅니다 |
| `bridges` | `true` | 모든 빈 곳에 다리(`true`), 다리 없음(`false`), 또는 빈 곳마다 다리가 생길 확률(`0.6`) |
| `bridge_ties` | `1` | 첫 줄부터 몇 줄까지 양쪽 팔에 이어지는지. `3`이면 다리가 팔과 세 군데에서 이어집니다. 범위면 다리마다 고릅니다 |
| `arm_spread` | `0.55` | 팔이 자기 몫의 각도 중 차지하는 비율. 나머지가 다리 자리입니다 |
| `bridge_width` | `0.8` | 다리가 빈 곳 중 채울 수 있는 비율 |
| `first_radius` | `1.5` | 중심에서 첫 단까지 거리 |
| `tier_gap` | `1.0` | 단 사이 최소 거리 (칸이 많은 단은 더 바깥으로 밀려납니다) |
| `node_gap` | `1.0` | 같은 단 칸 사이 간격 |
| `radii` | | 팔의 단마다 거리를 직접 정합니다. 예: `[1.5, 4, 6, 8]` |

### branch

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `tiers` | `4` | 뿌리 아래 단 수. 팔마다 따로: `{a = 6, b = 3}` |
| `arms` | | 뿌리에서 나가는 팔 수 (`children`의 첫 단을 정합니다) |
| `fan` | `0` | `0`이면 아래로 곧게, 아니면 뿌리 둘레로 퍼지는 각도 (`360`이면 한 바퀴) |
| `children` | `[1, 3]` | 한 칸이 갈라지는 수. 모든 단에 하나를 주거나 단마다 줍니다: `[[3], [2, 3], [1, 2]]` (마지막 값이 반복됩니다) |
| `max_width` | `8` | 팔 하나의 한 단에 들어갈 수 있는 최대 칸 수 |
| `widths` | | 줄마다 칸 수를 직접 정합니다. 예: `[2, 3, 4, 3, 2]`. 주면 `tiers`와 `children` 대신 씁니다 |
| `capstone` | `false` | 마지막 줄의 모든 칸이 이어지는 끝 칸 하나. `true`, `false`, 또는 `0.15` 같은 확률. `fan`과 같이 쓸 수 없습니다 |
| `spacing_x` | `1.0` | 맨 끝 칸끼리의 간격. 모든 칸은 자기 자식들 위 가운데에 놓입니다 |
| `spacing_y` | `1.0` | 단 사이 간격 |

### grid

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `columns` | `3` | 열 수 |
| `rows` | `6` | 줄 수 |
| `per_row` | `[1, 2]` | 줄마다 놓이는 스킬 수. 빈 열부터 고릅니다 |
| `skip` | `1` | 곧게 내려가는 선이 건너뛸 수 있는 빈 줄 수 |
| `capstone` | `false` | 마지막 줄의 모든 스킬이 이어지는 끝 칸 하나. `true`, `false`, 또는 확률 |
| `spacing_x` | `1.5` | 열 사이 간격 |
| `spacing_y` | `1.0` | 줄 사이 간격 |

위에 아무것도 없는 스킬은 시작 칸입니다. 처음부터 찍을 수 있습니다.

### zigzag

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `length` | `8` | 사슬 하나의 칸 수. 범위로 주면 사슬마다 다르고, `{a = 12}`로 팔 하나만 정할 수 있습니다 |
| `arms` | `1` | 시작 칸에서 나가는 사슬(팔) 수. 나란히, 또는 `fan`으로 퍼져서 |
| `swing` | `[0.4, 1.0]` | 칸마다 좌우로 꺾이는 폭. 칸마다 범위 안에서 고릅니다 |
| `lane_gap` | `2 × 가장 큰 swing + 1.2` | 줄 사이 간격 |
| `step` | `[0.8, 1.2]` | 다음 칸까지 내려가는 간격. 칸마다 범위 안에서 고릅니다 |
| `fan` | `0` | `0`이면 팔이 나란히 모두 아래로, 아니면 시작 칸 둘레로 퍼지는 각도 (`360`이면 한 바퀴) |
| `twigs` | `0` | 꺾인 칸에서 바깥쪽으로 작은 곁가지가 나올 확률 |
| `twig_leaves` | `[2, 3]` | 곁가지 끝에서 부채꼴로 나오는 칸 수 |
| `twig_stem` | `[0, 1]` | 꺾인 칸과 그 부채꼴 사이의 칸 수 |

### spine

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `length` | `8` | 줄기 칸 수 |
| `branches` | `3` | 곁가지가 나는 줄기 칸 수 |
| `per_node` | `1` | 줄기 한 칸에 붙는 곁가지 수 |
| `branch_length` | `[1, 3]` | 곁가지 시작부터 끝까지 칸 수 |
| `branch_children` | `1` | 곁가지 칸이 갈라지는 수 (1이면 한 줄) |
| `sides` | `"both"` | `"left"`, `"right"`, `"both"` |
| `step` | `1.0` | 줄기 칸 사이 간격 |
| `branch_step` | `1.0` | 곁가지가 한 칸마다 옆으로 나가는 거리 |
| `branch_row` | `0.7` | 곁가지 끝 하나가 차지하는 세로 공간 |
| `capstone` | `false` | 줄기 맨 아래 끝 칸 하나. `true`, `false`, 또는 확률 |

### constellation

하늘에 흩어진 별자리 묶음입니다. 별자리마다 자기 시작 별이 있습니다.

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `arms` | `5` | 별자리(팔) 수. `fan`을 켜면 모두 시작 칸에 매달립니다 |
| `stars` | `[4, 7]` | 별자리 하나의 별 수. 팔마다 따로: `{a = 9}` |
| `fork` | `0.3` | 별에서 짧은 곁줄이 갈라질 확률 |
| `bend` | `60` | 별 하나에서 꺾이는 최대 각도 |
| `room` | `5.0` | 별자리 하나가 차지하는 하늘 넓이 |
| `fan` | `0` | `0`이면 별자리가 흩어지고 각자 시작 칸, 아니면 가운데 시작 칸 하나에 별자리 최대 2개가 별 간격만큼 떨어져 이 각도만큼 퍼집니다 |
| `figure` | | 별자리(IAU 도표의 Sky & Telescope 선)의 IAU 약자(`"ori"`, `"uma"`), `"random"`, 직접 그린 별자리 `{stars = [[x, y], ...], lines = [[0, 1], ...], start = 0}`, 또는 이것들의 목록. `arms`와 `stars` 대신 씁니다. 별자리는 원래 선만 그대로 씁니다(합류 없음). 처음 그은 선 끝 별에서 시작하고, 번호는 선을 그은 순서를 따라 붙습니다(직접 그린 별자리는 `lines`에 적은 순서). 떨어져 그려진 부분(뱀자리 등)은 따로 시작 칸을 가집니다. 성군을 이름으로(`"big_dipper"` 북두칠성, `"summer_triangle"` 여름의 대삼각형 등, `skilltree figures`로 목록을 봅니다), 또는 별자리의 획을 골라 `{name = "ori", strokes = [1, 4]}` (`skilltree figures ori`로 획 목록을 봅니다) |
| `star_gap` | `1.0` | 이어진 별 사이 거리 |

## 한 파일에 여러 트리

트리마다 `[[tree]]` 블록을 두고 `name`과 놓일 자리 `at = [x, y]`(기본 `[0, 0]`), 그리고 그 트리의 모양과 설정을
적습니다. 그러면 번호 앞에 트리 이름이 붙습니다(`fire.a3`). 블록 안의 손질 설정은 그 트리의 번호(`a3`)를 그대로
씁니다. 첫 블록 앞에 `links = [["fire.b3", "ice.a2"]]`를 적으면 트리끼리 선을 잇고, 한 트리 안에서는 `joins`를
씁니다. tree.json에서는 link의 두 번째 칸이 첫 번째 칸을 필요로 하는데, 시작 칸은 아무것도 필요로 하지 않으므로
시작 칸으로 들어가는 link는 시작 칸에서 나가는 선이 됩니다. `skilltree edit`는 모든 트리를 한 화면에 엽니다. 서로 다른 트리의 두 칸을 Connect로 이으면 `links`에
들어가고, Move tree로 트리 하나를 통째로 끌어 옮깁니다. Add tree는 누른 자리에 새 트리(이름과 모양을 고르고 설정은
기본값)를 놓고, Import는 다른 파일의 트리(하나든 여럿이든)를 지금 열린 것의 오른쪽에 들여오며, Remove tree는
트리 하나를 그 links와 함께 지웁니다. 옆 목록에서 트리 이름을 누르면 이름을 바꿉니다. 트리 하나짜리 파일에 트리가 더해지면 블록 형태로 저장되고, 처음 트리의
이름은 파일 이름이 됩니다. `examples/trees.toml`을 보세요.

![trees](https://raw.githubusercontent.com/remnantlab/skilltree-lab/main/docs/trees.svg)

편집 화면의 Add로 만든 새 칸은 `n1`, `n2`…로 이름이 붙고, 시작 칸에서 가까운 것부터 선을 따라 번호가 매겨집니다.
다른 순서로 그려도 번호를 다시 매기므로, 시작 칸에서 `n3-n1-n2`로 이어지면 `n1-n2-n3`이 됩니다.

## 그림에서 별자리 읽기 (시험 기능)

`skilltree trace drawing.png`는 둥근 별과 그보다 가는 선으로 그린 그림(어두운 바탕에 밝게, 또는 밝은 바탕에 어둡게)을
읽어서 설정 파일에 붙여 넣을 `[figure]` 블록을 출력합니다. 가장자리에서 `--erode` 픽셀(기본 5)을 깎아도 남는 것을
별로 보므로, 선은 그보다 가늘고 별은 그보다 굵어야 합니다. 휘어진 선이나 서로 닿은 별은 잘못 읽기 쉬우니 결과를 꼭 확인하세요.

## 라이선스

MIT입니다. 다만 `skilltree_lab/data/`의 별자리 파일 두 개는 CC BY-SA로 남습니다(`skilltree_lab/data/NOTICE` 참고).
`snt.lines.json`은 IAU 별자리 도표에 그려진 Sky & Telescope의 선으로, Stellarium의 `western_SnT`에서 가져왔습니다
(IAU가 공식으로 정한 것은 이름과 경계뿐이고 선은 정하지 않았습니다). `asterisms.lines.json`은 Stellarium 기본 하늘의 성군입니다.
별 위치는 [d3-celestial](https://github.com/ofrohn/d3-celestial)(BSD-3-Clause, `skilltree_lab/data/LICENSE.d3-celestial`)에서
가져왔고, `tools/build_figures.py`로 두 파일을 다시 만들 수 있습니다. 너무 붙은 별은 칸이 겹치지 않도록 조금씩 벌려 놓습니다.
