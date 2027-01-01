# 检查和更新折形谱

在已安装的技能根目录用 Python 3.10 或更高版本运行。每次只选一条命令。

| 需求 | 命令 |
|---|---|
| 使用技能时按当前策略检查 | `python -B scripts/update_skill.py --startup` |
| 立即查版本，不安装 | `python -B scripts/update_skill.py --check` |
| 尝试更新一次，保留原策略 | `python -B scripts/update_skill.py --apply` |
| 有新版时提醒我（默认） | `python -B scripts/update_skill.py --set-mode notify` |
| 允许启动检查时自动快进 | `python -B scripts/update_skill.py --set-mode auto` |
| 停止启动检查 | `python -B scripts/update_skill.py --set-mode off` |

设置模式只写本机并清空检查缓存。设置和缓存按安装路径保存在用户主目录的 `.flatfold-atlas/<路径摘要>/` 下，分别为 `mode.json` 和 `check.json`。移动副本后新路径默认只提醒。`off` 下仍可主动执行 `--check` 和 `--apply`。脚本只在调用时运行，无后台服务或定时任务。

启动时成功检查后通常间隔 24 小时再查，离线或更新失败后间隔 15 分钟重试。未到时间、关闭检查或无需更新时，启动命令可无输出。启动时网络连接失败会静默跳过。已发现新版但更新失败会提醒。两种情况均返回 0，继续原任务。手动操作失败返回 1。网络受限时遵守当前环境权限，不为检查申请额外权限。

## 来源和安装边界

检查通过 HTTPS 读取官方 main 的 [VERSION](https://github.com/kk-aau/flatfold-atlas/blob/main/VERSION)。先使用 GitHub API，在连接失败或响应状态异常时试用官方原始文件地址。只查询公开版本号，不上传工程、安装路径或本地版本，不跟随重定向。两个地址都不可用时沿用本地版本，网络恢复后可用 `--check` 重试。按三段十进制整数比较，例如 `2027.1.10` 高于 `2027.1.2`。维护者发布新版时应递增根目录 `VERSION`，同版本提交不会触发更新。

自动更新意味着信任官方主分支上的新技能内容。只在用户明确同意后开启。更新器自身不会运行新下载的技能脚本。成功后按提示重新加载技能并核对短提交号，避免沿用旧入口。

- **Git 克隆**需用独立仓库，`origin` 为 `https://github.com/kk-aau/flatfold-atlas.git`，当前分支为 `main`。只抓取官方主分支，核对版本和祖先关系，再次检查本地状态后用 `--ff-only --no-overwrite-ignore` 快进。禁用交互凭据和 Git 钩子。自定义仓库配置可能导致拒绝更新。
- **ZIP、复制安装及嵌在其他仓库中的普通目录**只能提醒。可从[官方仓库](https://github.com/kk-aau/flatfold-atlas)取新版放到新目录，核对版本并保留个人修改后再切换。即使设置了自动模式也不会覆盖这些副本。
- **更新被拒绝或中断**时先用 `git status` 和 `git log -1 --oneline` 核对分支、提交及文件。备份本地工作，处理未完成的合并、分叉、未跟踪或同名忽略文件，再手动重试。脚本不强推、不重置、不自动暂存或清理本地工作。若抓取成功而快进失败，Git 对象、`origin/main` 和 `FETCH_HEAD` 可能已刷新。

离线回归可运行 `python -B -m unittest discover -s tests -p test_update_skill.py`。测试在临时目录创建仓库，以本地提交替代联网抓取。
