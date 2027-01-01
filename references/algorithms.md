# 几何折叠计算指南

先选要验证的命题。比如“山谷给对了吗”“折到一半纸面对得上吗”“全张能否照这个层次叠好”要分别检查。以下入口在折形谱根目录运行，Python 3.10 及以上，只用标准库。原有的图案、层序、纸边利用率等独立脚本见[方法目录](catalog.md)。

## 从算例开始

```sh
python -B scripts/folding.py --list
python -B scripts/folding.py plan_vertex --example
python -B scripts/folding.py plan_tree --template
python -B scripts/folding.py plan_tree --input case.json
```

`--example` 运行内置算例，`--template` 只显示输入。复制模板到 UTF-8 文件，也能读带字节序标记的 UTF-16 文件。可用 `--input -` 从标准输入读。请保留字段名及其大小写。`status` 表示本方法得到的结果，`scope` 写明适用范围，`summary` 给出摘要。反例、未决或数值近似也属于正常计算。不能按退出码 0 推断设计可行。格式错误、字段重复或非法数值会报错，命令返回 2。精确算法用整数或 `"3/2"` 一类分数字符串。仅在具体方法允许时用浮点小数。

在 Python 中用 `from scripts.folding import example, run`。`run(名称, 字典)` 返回字典，输入错误抛出 `ValueError`。例如直接比较河宽对布局的影响。

```python
from scripts.folding import example, run

case = example("plan_tree")
for width in ("3/2", 1):
    case["rivers"][0]["width"] = width
    result = run("plan_tree", case)
    print(width, result["status"], result["layout"]["scale_bound"])
```

## 两条可以直接复算的设计流程

### 单点选线、配山谷和终态复核

输入 `{"angles":[70,40,60,50,80,60]}`，运行 `plan_vertex`。扇角 i 从原射线 i 量到 i+1，末项绕回射线 0。这里允许每条线留平，山谷尚未指定。若给定山谷，改用 `vertex_fold`，传入无空格的大写串，例如 `"marks":"MVVV"`。

| 步骤 | 读到什么 | 用途 |
|---|---|---|
| 1　判全折 | 交替两组角和 210° 与 150° | 全折失败。若规定六条都折，到这里就应改变构造 |
| 2　选择实际射线 | 0、1、2、4 启用，3、5 留平 | 合并出 70°、40°、110°、140° |
| 3　构造和复查山谷 | 启用部分可取 MMVM，回填后为 `MMVFMF` | F 表示确定留平，消去原编号 1、2 后还剩 0、4 |
| 4　检查终态 | 折角为 −180°、−180°、180°、0°、−180°、0° | 三轴闭合。尚未验证邻点、整纸层序或连续运动 |

第 1 步是单独运行 `vertex_fold` 的对照。组合流程只选出一个候选。`hinge_subset` 和 `plan_vertex` 可通过 `max_states` 指定动态规划状态数上限，默认 250000。达到上限后若还需要新状态，结果为未决。若另有必折、必留平或指定山谷，先按题意筛选。不能用这一候选的成功或失败替代带约束问题的判定。

### 从河流分割找到卡住尺度的纸尖

`plan_tree` 的内置例有四条长度为 1 的叶枝。宽 3/2 的河分隔 A、B 与 C、D。纸上四点依次为 (0,0)、(0,2)、(3,0)、(3,2)。假定它们都在同一完整凸纸上。

| 试法 | 输出 | 决策 |
|---|---|---|
| 指定尺度 1 | `infeasible`，A–C、B–D 均差半个单位 | 两对纸尖各距 3，树路径长 7/2 |
| 省略尺度 | `bound`，上界 6/7 | 上界只针对当前叶位 |
| 尺度改为 `"6/7"` | `feasible`，上述两条路径取等 | 同比例缩小，保留分叉比例 |
| 原尺度下把河宽改为 1 | `feasible`，上界 1 | 这会改变内部枝长，须确认能否改变成品比例 |
| 再加一条将 A、C 分到同岸的河 | `conflict` | 分割不能共存。先查两岸名单，缩小尺寸无效 |

`tree.edges` 给出有权边，`layout.checks` 的裕量是纸上距离平方减去缩放后路径长度平方。若分割冲突，不会虚构叶位检查结果。通过后仍需构造折痕、检查纸面及层序。

## 按输入选算法

| 输入和目标 | 方法、命令名 | 能证明到哪里 |
|---|---|---|
| 段长和山谷 | [不等宽纸带](../methods/strip-crimp.md) `strip_crimp` | 一维能否全折，按从 1 开始的原折点返回步骤 |
| 成品方形边长、方纸边长或半对角线 | [十二线斜方心](../methods/diamond-core.md) `diamond_core` | 输出折线、四角定位规则和厚区。只适用于指定基本型 |
| 投影分区的面积、原稿在区内的墨面积，可附实测顶色 | [错色下界](../methods/color-bound.md) `color_bound` | 判别哪些错色必须改动几何。比色线虚切的同一面不可独立换色 |
| 折后同侧开段的折翼与层序，可附原纸截线 | [折口与卷包](../methods/fold-enclosure.md) `fold_enclosure` | 查穿插、夹层和嵌套，单列原纸同向折。没有层序时不能据 CP 猜数 |
| 内点扇角，可附完整山谷串 | [单点全折](../methods/vertex-fold.md) `vertex_fold` | 给一组山谷或指出指定串冲突 |
| 射线可留平，山谷自由 | [选线](../methods/hinge-subset.md) `hinge_subset` | 找一个非空解，最坏需要指数级空间 |
| 无序折痕方向 | [向量消褶](../methods/vertex-rays.md) `vertex_rays` | 精确处理含 √2 坐标，不吸附到网格 |
| 已拆分交点的平折图 | [逐内点筛查](../methods/cp-vertices.md) `cp_vertices` | 列出冲突的点号和首例边号，留平与山谷须确定 |
| 一圈扇角与有向折角 | [空间姿态闭合](../methods/vertex-pose.md) `vertex_pose` | 单帧三轴闭合。数值接近时查 `mode` 和 `status` |
| 纸尖长度、河宽与分组 | [重建带权树](../methods/river-tree.md) `river_tree` | 分割兼容或两河四叶冲突见证 |
| 树和固定叶位 | [尺度上界](../methods/tree-scale.md) `tree_scale` | 叶对约束。没有搜索其他布局 |
| 明确允许剪切，已有各凸面的折前后对应 | [反查刀痕](../methods/cut-trace.md) `cut_trace` | 无穷直线的正长逆像，忽略孤立触点 |
| 平面铰点数和杆表 | [图的泛型刚性](../methods/bar-rigidity.md) `bar_rigidity` | 独立约束、泛型自由度、冗余杆 |
| 真实铰点坐标和杆表 | [指定构型的刚度](../methods/bar-pose.md) `bar_pose` | 一阶速度和自应力。有限动作仍需证明 |
| 一片多边形和基杆 | [弱细长性](../methods/slender-chain.md) `slender_chain` | 单片判据。失败不能推出整链锁死 |
| 三角网格、面序及铰点 | [顶点展开](../methods/triangle-strip.md) `triangle_strip` | 按给定路线生成数值布局，允许点接触 |
| 简单多边形的整边长和内角 | [反向粘合](../methods/edge-glue.md) `edge_glue` | 组合判定，允许双层退化，不重建三维坐标 |
| 连通方格纸样及目标箱体 | [共同展开](../methods/box-net.md) `box_net` | 给定格模型的无缺格、无重叠覆盖 |
| 定长杆、转角与锥角 | [空间锥链](../methods/cone-chain.md) `cone_chain` | 一组数值构形，未求最大跨度或全路径 |

## 怎样读失败结果

- `infeasible` 只排除方法卡写明的模型和输入。`unknown` 保留未决，检查容差、病态位置和搜索范围。
- `within_tolerance` 表示达到给定数值精度。若题目要求精确证明，保留这个限制。姿态精确闭合也不保证山谷可折。
- `locally_valid` 与整纸可平折分开报告。检查顶层颜色时继续按[材料与层序复核](../methods/flat-verification.md)逐区确认。
- 设计时先保留原构造。改变河宽、允许某条线留平、把共边改成点铰或允许剪切都会改变题设，需要明确记录。

本组方法沿用 [MIT 6.849，2010 秋](https://courses.csail.mit.edu/6.849/fall10/lectures/)的部分模型。方法卡分别说明课件页码、本库推导、算例与测试。`fold_enclosure`、`diamond_core` 和 `color_bound` 来自本库的双色平折试算，讲次仅关联纸带与整纸平折主题。相应脚本是独立实现，未收录原课件。
