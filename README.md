# 折形谱 · 折纸设计与几何折叠

从一片枫叶反推折痕，从几条河流读出纸尖的分叉，或检查一张纸样能否包住两种长方体。先定成品、材料和允许的动作，再选择判据。平折、空间姿态、连续运动和展开分别给出证据。

《折形谱》是一套可逐条修订的折纸设计方法和计算脚本。可以直接阅读，也可以作为 Codex 项目技能 `$origami-design` 使用。

**[浏览方法目录](references/catalog.md) · [按输入选择算法](references/algorithms.md) · [阅读技能入口](SKILL.md) · [新增或修订方法](references/maintenance.md)**

## 从一个问题开始

| 你遇到的情况 | 建议先看 |
|---|---|
| 纸尖分组能否同时成立，哪两对纸尖限制尺寸 | [河流与树](methods/river-tree.md) · [纸上尺度](methods/tree-scale.md) |
| 只有折痕坐标，要找山谷改错的位置 | [批查全图内点](methods/cp-vertices.md) · [按方向消褶](methods/vertex-rays.md) |
| 能折平的单点折到一半，为什么边对不上 | [选线与山谷](methods/hinge-subset.md) · [空间折角闭合](methods/vertex-pose.md) |
| 杆系在一般位置不动，当前姿态是否特殊 | [泛型刚性](methods/bar-rigidity.md) · [一阶速度与内力](methods/bar-pose.md) |
| 要展开三角网格、拼接多边形或共用箱体纸样 | [点铰展开](methods/triangle-strip.md) · [整边粘合](methods/edge-glue.md) · [多箱体覆盖](methods/box-net.md) |
| 想先画出成品，再反推纸从哪里来、折线落在哪里 | [神谷的成品优先思路](methods/finished-form.md) · [五裂红叶与双色横画](references/finished-form-examples.md) |
| 看得懂成品，却不知道斜折从哪里来 | [读参考图](methods/read-crease-pattern.md) · [七段转向](methods/seven-crease-junction.md) |
| 想折汉字、数字或符号，一个色块要靠多片纸拼出 | [目标色区](methods/target-mask.md) · [纸边与折返](methods/boundary-route.md) |
| 原纸上的斜正方形怎样收成正向图案 | [十二线基本型](methods/diamond-core.md) · [系列图解的分支定位](references/series-base.md) |
| 汉字的四个角怎样引纸，怎样在不改字的前提下减轻卷包 | [方心分支](methods/square-core.md) · [夹层与嵌套](methods/fold-enclosure.md) · [「王」的改折实算](references/hanzi-square.md) |
| 斜笔总有一小块颜色不对，换层序能解决吗 | [固定分区的错色下界](methods/color-bound.md) · [从定位分出几种折法](references/series-base.md) |
| 两块面都摆好了，藏在背后的纸该怎么接 | [面配置和反射路径](methods/face-layout.md) · [同一张 CP 的两种顶色](references/strip-order.md) |
| 要拼接镶嵌纹样，或想把两个扭心藏到背面 | [异形接缝](methods/module-interface.md) · [方扭和褶宽](methods/twist-junction.md) · [三角孔检查](methods/boundary-distance.md) |
| 有多少双色分界真的露出了原纸边 | [逐段查材料来源](methods/edge-usage.md) · [棋盘和数字](references/edge-usage-examples.md) |
| 两种颜色都要描很长的轮廓，原纸周长似乎不够 | [EU 大于 1 的四角构造](methods/edge-shortcut.md) · [窄边的代价](references/eu-petals.md) |
| 从系列作品学习角标、斑点与嵌套翻色 | [预留翻色层](methods/color-reserve.md) · [26 件作品对照](references/duo-color-works.md) |
| 有一处过厚，想改折法并保住其他笔画 | [追踪厚区](methods/thickness.md) · [局部替换](methods/local-slant.md) · [横纵插带](methods/strip-graft.md) |
| 有分支草图，想从 ExplOri 选一个好改的 22.5° 基形 | [相近基形](methods/branch-retrieval.md) · [四分支山谷与层序](methods/branch-order.md) |
| 要判断斜线是不是 22.5° | [内部转向](methods/inner-bisector.md) · [纸角反折](methods/corner-bisector.md) · [纸边折扇](methods/edge-fan.md) |
| 一格能翻，整块棋盘能否独立翻色 | [独立翻片](methods/independent-pixels.md) · [显色与层序](methods/flat-verification.md) |

### 可直接复算的设计问题

下载仓库后，在根目录用 Python 3.10 或更高版本运行。下列脚本只用标准库，不下载数据。

| 想验证的判断 | 命令 | 核对结果 |
|---|---|---|
| 六条候选折痕中哪些可以留平 | `python -B scripts/folding.py plan_vertex --example` | 原顺序 MMVFMF，F 表示留平 |
| 四个纸尖按现有坐标最多能放多大 | `python -B scripts/folding.py plan_tree --example` | 上界 6/7，若尺度为 1，A–C 和 B–D 两对间距不足 |
| 共线三杆的中点真能抬起吗 | `python -B scripts/folding.py bar_pose --example` | 存在一阶速度，三角不等式取等使实际抬升不可能 |
| 一张 22 格的纸样能否包两种箱体 | `python -B scripts/folding.py box_net --example` | 5×1×1 与 3×2×1 的格面均恰覆盖一次 |
| 一片枫叶的五个叶裂该怎样错开 | `python -B scripts/finished_form.py --side 150` | 斜片内端上移 9.10 mm，右横片再向右、向上各移 4.55 mm。这里量的是成品位置 |
| 8×8 棋盘能否把内色界长度直接当作 EU 的分子 | `python -B scripts/boundary_route.py --checker 8 --side 28` | 内界 112，每色含外框的闭路 128，EU 均为 8/7 |
| 为什么整格统计会漏掉一段色界 | `python -B scripts/edge_usage.py` | 7373 有 √2−1 格完全没有纸边投影 |
| 已给外框与四边留白，怎样反求折线 | `python -B scripts/finished_form.py --frame 7 5 1 1 2 2` | 展开得到 9×9 方纸，先折上下，再整叠翻左右 |
| 两端的落点都对，纸面也对吗 | `python -B scripts/face_layout.py` | 单折可以对准两端，但会翻面 |
| 同样山谷能否显出两种顶色 | `python -B scripts/strip_order.py MMV` | 从上往下有 ADCB、DCAB 两解 |
| 斜方心 12 格，原纸 24 格，四角折到哪里 | `python -B scripts/folding.py diamond_core --example` | 左上纸角落到 (1.0294, 6)，另外三个纸角的落点依次旋转 90°，基本型最厚 5 层 |
| 只改层序最多能修多少错色 | `python -B scripts/folding.py color_bound --example` | 现有错色 2，限定后下界 5/4，最多再减 3/4 |
| 三道连续山折各夹了几层纸 | `python -B scripts/folding.py fold_enclosure --example` | 三道山折依次夹 3、0、5 层。内外折口嵌套，最多夹 5 层 |
| 12 格方纸上的四个方扭怎样避免超框 | `python -B scripts/twist_junction.py 9/8 9/16` | 居中后边长 15/2，覆盖 225/4 格²。加 `--cp` 可输出折痕 |
| 正方外框和扭心露出能否同时满足 | `python -B scripts/twist_order.py 23/20 23/40 --stacks` | 正面 6、18，背面 8、16。每心完整显出 529/200 格² |
| 三角孔的三边都从 12 缩到 8 就够吗 | `python -B scripts/boundary_distance.py` | 一例有 1 对点的距离平方从 39 增至 43，须重排 |

想直接观察折棱如何替代纸边，可在本地浏览器打开[四角联动演示](references/edge-motion.html)。单个脚本的核验范围写在对应方法中。书中案例、给定工坊版本的整纸结果和另求的棋盘层序是研究记录，复算这些原件要另备相应输入或工具。

### 例子 · 怎样选 2027 的等分

同一幅 15 × 5 的数字图案，用一张正方形双色纸。有没有更薄的结果，取决于你关心平均厚度还是手上最难压平的那一小块。

| 每边等分 | 平均层数 | 最厚处 | 打线方法 |
|---|---:|---:|---|
| 20 | 5.33 | 12 层 | 五等分后连续对折两次 |
| 21 | 5.88 | 12 层 | 三等分后逐份七等分 |
| 22 | 6.45 | 12 层 | 十一等分后逐份对折 |

三组数据对应折纸工坊 0.13.53-tauri.135 的静态平折复核，详见[验证入口与局限](references/workbench.md)。早一版的 20 等分为 14 层。新布局降到 12 层，同峰时 20 等分平均更薄。实际纸厚、折叠步骤和实纸手感需要另验。

## 发现新版

第一次使用技能时，助手调用[更新脚本](scripts/update_skill.py)。默认每 24 小时至多成功检查一次，发现新版时提醒。可直接说“把折形谱改成自动更新”“关闭版本检查”或“现在检查折形谱”。没有后台常驻进程。ZIP 安装支持提醒，独立的官方 Git 克隆支持快进升级。

| 在技能目录里执行 | 作用 |
|---|---|
| `python -B scripts/update_skill.py --check` | 立即检查，保留当前安装 |
| `python -B scripts/update_skill.py --apply` | 仅这一次尝试升级 |
| `python -B scripts/update_skill.py --set-mode auto` | 以后使用时检查并尝试升级 |
| `python -B scripts/update_skill.py --set-mode notify` | 恢复默认的新版提醒 |
| `python -B scripts/update_skill.py --set-mode off` | 关闭使用时检查 |

升级前会核对来源、分支与本地改动。详见[更新与故障处理](references/updates.md)。

## 在一个项目里使用

使用本版时将完整的 `origami-design` 文件夹放入目标项目的 `.agents/skills/`，确认 `.agents/skills/origami-design/SKILL.md` 存在。若是就地更新旧版，先核实旧目录指向，保留已有修改。不要在同一项目并列安装两份内容相同的技能。

首次使用可从项目根目录执行下列命令。已有同一仓库的本地副本时，先用 `git status` 查看改动，干净的工作树可在技能目录用 `git pull --ff-only` 更新。

```sh
git clone https://github.com/kk-aau/flatfold-atlas.git .agents/skills/origami-design
```

原仓库名 `flatfold-atlas` 保留。技能标识由 `flat-origami-design` 变更为 `origami-design`，原有方法文件名、算例和调用脚本继续使用。发现机制见 [Codex 技能文档](https://developers.openai.com/codex/skills/)。

> 用 $origami-design 分析这张双面异色的数字 CP。保留正方纸，标出最厚区来自哪里，再判断能否靠局部转向减层。

> 用 $origami-design 检查这个四射线折点的中间姿态。区分一帧的折角闭合与全程可动，标出需要额外验证的碰撞。

本仓库提供方法、维护工具和验证案例。引用的原作及其作者保有各自的署名和使用条件。读图结论、独立构造和试验数据按条目标明来源。折纸工坊的生成器、布局数据和用户工程由各自项目管理。没有工坊源码也可以查阅方法、运行目录校验和独立测试。调用技能不会自动安装应用、改写工程或推送到 GitHub。

## 维护与复核

使用 Python 3.10 或更高版本，在本仓库根目录运行。以下检查只使用标准库。

```sh
python -B scripts/methods.py check
python -B -m unittest discover -s tests
```

新增方法先登记为候选。补齐前提、做法、反例和证据，再按[维护规范](references/maintenance.md)更新状态。用 `python -B scripts/methods.py index` 重建目录，运行检查并审阅差异。保留原有方法的标识和修订历史。公开提交请用匿名化输入或经授权的材料。
