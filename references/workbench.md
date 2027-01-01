# 折纸工坊中的设计入口

本页供另有折纸工坊迁移版源码的维护者使用。以下路径相对于 `workbench-tauri/`，均指外部工程。设计新题材时先确认用户约束，沿用一个方法不必继承该工具的界面限制。

| 问题 | 首选入口 | 特别注意 |
|---|---|---|
| 四位数字 | `docs/四位数字折纸.md`、`src/app/numberOrigami.ts`、`src/app/numberOrigamiDivisions.ts` | 数字字色面朝上，原点在左上，横向 15 × 5。先看输入实际可选等分。当前发布候选的 20 层上限只用于这类数字结果 |
| 汉字、笔画、局部斜线 | `docs/汉字网格.md`、`src/app/hanziGrid.ts` | 字形总表与当前文稿相互独立，网格编辑不会自动重算 CP。反推折纸还要单独求材料和层序 |
| 汉字方心分支、纸边够用与否、卷包和厚区 | `docs/汉字CP协作规范.md`、`tools/hanzi-grid/cp-kit/check.py` | 先按原位轮廓和层序核对单纸。只查截面可用[独立例](../methods/fold-enclosure.md)，比较整张纸需完整的分区和层序 |
| 翻片、棋盘、外圈收纸 | `docs/向心翻色板.md`、`src/app/pixelBoard.ts` | 现有向心翻色板是白面朝上打线，背色显像素，原纸和投影各以自身中心为原点。不能照搬数字工具的朝向、格数或限厚 |
| 已有 CP 或设计重开 | `src/app/numberOrigamiPaper.ts`、`src/app/numberOrigamiAnalysis.ts`、`src/core/formats.ts` | 裸 CP 不能唯一指定层序。数字工程用 `.zhezhi.json`，翻色板用 `.oripixel.json`。保留原件，用副本追踪起始面与正反面 |

## 选择小范围复核

在迁移版根目录加载项目工具链。按当前问题选择下列命令，无需每次运行全部测试。

```powershell
. .\scripts\toolchain-env.ps1

# 四位数字。只复核指定输入各自已有的等分
node --import tsx scripts/verify-number-origami.ts 2027 0284

# 局部几何、层序、角平分线和插带
node --import tsx --test tests/app/numberOblique.test.ts tests/app/numberObliquePatch.test.ts tests/app/numberOrigamiGrow.test.ts

# 只检查目标字形与变换
node --import tsx --test tests/app/hanziGrid.test.ts tests/app/hanziGridTransform.test.ts

# 检查现有像素板的几何、翻片和层序
node --import tsx --test tests/app/pixelBoard.test.ts
```

数字复核脚本省略数字会遍历全库，输出是核验数据，不能替代导出工程。需要生成实际文件时，沿用现有生成器和导出入口。保存后读回，核对原坐标、山谷、指定层序和观看方向。测试返回非零退出码要查看错误原因，不能把未完成的结果报告为通过。

## 汉字整纸复核

有任务原稿、原坐标 CP 和层序映射时，在工坊根目录执行 `python -B tools/hanzi-grid/cp-kit/check.py task.json 方案目录 --details`。按 `tools/hanzi-grid/cp-kit/返回格式.md` 准备数据。该外部工具验完整模型需要 Shapely 2.x。读 `branches` 定位方心各角首段，读 `sides` 与 `intervals` 查材料争用，读 `foldLoad` 看折口两翼层位、近距同向折数和厚区。只在同稿、相同部件范围与位置类别内比较。

仅对已经核验的映射重算统计，可运行 `python -B tools/hanzi-grid/cp-kit/fold_load.py map.json --units-per-grid 10 --details`。10 表示每原格 10 个文件单位，按实际比例修改。把同一投影开段同侧的每对折翼及该侧栈抽出，贯穿面来自两侧共同出现且实际贯穿该段的材料面，终止边须映回原纸边核实。按此可用技能的 `fold_enclosure` 另核局部。[王字对照](hanzi-square.md)只带匿名局部输入，完整工程另存。

## 22.5° 与同接口对照

在技能目录运行 `python -B scripts/branch_order.py` 枚举两个相近基形的整纸层序，运行 `python -B scripts/edge_fan.py` 校验两个三角片的局部接口。两者只用标准库。工坊中的 `src/app/numberObliqueRadical.ts` 以 (c+d√2)/2 保留精确点。若投影交点次序随绘图数值改变，应更换候选或独立精算，不能任意合并细区。新几何可用 `src/app/numberObliqueNet.ts` 与 `src/app/numberOblique.ts` 生成，重开时依据 `src/app/numberOrigamiWorkspace.ts` 核对。技能练习里的试验工程不自动写入软件生成库。

## 常见误判

- 2027 的整格七段结构与 0284 的角平分线模板有不同的材料接口，单靠角度接近不能互换。
- 4881 在 24 等分的验证库中缺项，遇到更新先查实际索引。用户锁定 24 时保留约束，搜索失败可附已验证的其他选项，不能替用户换格数。
- 只拿到目标字图不能猜定打线面。对指定正面以实际材料色、山谷和折后朝向核对，必要时把两种解释都列为待验证。
- 相同折痕存在不同层序时，参考 `docs/problems/ISSUE-20261228-22-hanzi-flat-layer-replay.md` 与 `docs/problems/ISSUE-20261228-23-number-oblique.md`，分别核对裸 CP 入口和带层序工程。
