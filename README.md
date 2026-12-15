<div align="center">
<img src="src/ui/assets/cherry-mascot.png" width="128" alt="抱文件的小樱桃">
<h1>Word Cherry-pick</h1>
<p>挑好修改，带到另一份 Word。</p>
<p>DSH 插件 · 本机 Microsoft Word · 原文件保留 · 无需模型 Key</p>
</div>

将两版 Word 之间选中的变化，迁移到指定目标 Word，尽量保留目标已有的独立加工。先检查变化预演，再生成并下载新版本。

> 当前为实验性开发版，尚未上架插件市场。复杂结构、格式和控件迁移仍有范围限制，无法可靠定位的修改会被阻止。

## 演示

演示视频待作者录制。这里将放置真实 DSH 操作视频，不使用虚构的演示链接。

<!-- DEMO_VIDEO: replace this paragraph with the uploaded GitHub video URL once available. -->

录制顺序与脱敏要求见 [Demo 录制说明](docs/demo-recording.md)。

## 怎么使用

1. 导入修改前、修改后两版 Word，生成并保存修改集（Diff）。
2. 选择修改集，以及要接收修改的目标 Word。
3. 打开预演：核对章节、来源变化及目标当前内容，勾选需要应用的项目。
4. 确认生成，验证通过后下载新 Word；目标原文件保留。

Diff 可反复应用到不同目标，不需要每次重新提供三份文件。安装后从 DSH 上方导航的“小樱桃 / Word Cherry-pick”进入，工作台在主内容区打开；最新导航改动尚待实际桌面验收。

## 当前能做什么

| 能力 | 当前范围 |
| --- | --- |
| 文字修改 | 完整、唯一且可核对的 Word 修订组 |
| 位置映射 | 原版到目标的有序段落对齐，显示章节与表格物理位置 |
| 结构修改 | 边界可确认的单个普通段落、表格行增删 |
| 目标保护 | 对照独立目标基线检查文字、结构、格式及资源等保护面；不保证全部 OOXML 语义 |
| 文件管理 | 本机版本快照、Diff、应用计划、结果及历史 |
| 冲突处理 | 显示原因，保留目标；尚不支持手工富文本合并 |

相同文字、任意重排、段落拆并、复杂控件和跨部件变化不保证自动处理。详见 [当前架构](docs/architecture.md)、[位置验证](docs/decisions/0011-position-evidence-and-selection.md)。

## 在 DSH 中安装与试用

插件作为 DSH Bundle 安装进你正在使用的桌面 DSH。当前针对 Windows、桌面 DSH 0.2.2-rc.5 与 0.3.0-rc.2 适配；0.1.0-rc.6 是历史开发环境。插件尚未进入市场索引，可以通过 DSH 从 GitHub 安装。

在 PowerShell 或终端执行以下命令，把插件追加到当前桌面端的 desktop Profile。请使用桌面 App 自带的 DSH CLI，确保管理的是同一安装和同一个 DSH_HOME。

```powershell
dsh plugin --profile desktop add github:gfang8034-afk/docx-cherry-pick#main
```

安装后按 DSH 提示重新加载，在现有窗口侧栏打开 Word Cherry-pick。若宿主提示重启，请先保存会话并自行确认。首次安装工作区为空，先导入 DOCX，用修改前后的两个版本生成 Diff，再选择目标 Word、打开变化预演、确认并下载。也可以从[虚构设备采购案例](examples/equipment-procurement-v2)下载 A/B/H 文件试用，A 为修改前、B 为修改后、H 为接收修改的目标。无需 clone 项目或另行启动本项目的服务。

上述是终端中的 DSH 插件安装命令。当前未提供可确认有效的聊天内 `/plugin install` 指令。安装机制依据 [DSH 官方 Bundle 安装说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/publish.md)。

### 本机依赖

需要本机已安装桌面版 Microsoft Word，并能从启动 DSH 的环境运行 Python。当前还未自动安装 Python 及其依赖。Python 3.12 已在开发环境验证，可在终端准备依赖。

```powershell
python -m pip install lxml pywin32
```

如有多个 Python，可在启动 DSH 前设置 WORD_PYTHON 为实际 python.exe 的绝对路径。无需模型 Key，文档在本机处理。DSH 管理插件还需要 pnpm 可用，这是宿主 CLI 的依赖。

### 更新或移除

更新和移除都操作同一个 desktop Profile。以下更新命令只调整该插件包及其 Bundle 条目，文档、模型和界面配置不应被重置。不要为此新建或启动另一套 Harness。

```powershell
dsh plugin --profile desktop remove dsh-word-cherry-pick
dsh plugin --profile desktop add github:gfang8034-afk/docx-cherry-pick#main
```

仅移除时执行第一条命令。不要执行 rescue、重新初始化 Profile 或覆盖其配置来安装本插件。历史数据保留在当前 Profile 的 data/docx-cherry-pick 目录。旧执行计划需重新预演。要使用新加入的段落/行增删，请从已导入的 A/B 重新生成 Diff；来自旧文字引擎的 Diff 也需要重新生成。main 是持续更新的开发版，反馈问题时请带上已安装提交及错误信息，避免附带真实业务文件。

2026-12-08 使用桌面 App 内置 0.2.2-rc.5 运行时完成隔离安装、实际插件资源加载、Word 处理下载及卸载重装验证。你的主 desktop Profile 未被改动，当前桌面窗口内的点击效果尚未验收。版本声明已包含 0.2.2-rc.5，无需为该版本设置 allow-version。见[使用说明](docs/demo.md)、[安装记录](docs/installation-validation.md)及[当前待办](docs/todo.md)。

## 原理与开发

核心复用 template-update 的比较修订思路：来源变化 → 目标位置与修订归属 → 用户选择 → Word 接受/拒绝修订 → 独立验证。当前没有调用模型，也未完整移植原 Skill 的全部业务分支。

- [架构与时序图](docs/architecture.md)
- [工程文档入口](docs/README.md) · [架构决策](docs/decisions/README.md)
- [当前待办](docs/todo.md) · [安装验证](docs/installation-validation.md)
- [原型使用说明](docs/legacy-prototype.md)（历史工具，非插件主入口）

```powershell
npm.cmd run check
npm.cmd run test:local
python -X utf8 -m unittest discover -s tests -p 'test_*.py' -v
```

真实 Word 验证还需本机依赖。虚构用例在 examples/，运行产物仅写入被忽略的 tmp/。当前尚未完成干净机器免配置安装、稳定版本发布与市场收录。

### 从旧 demo 包迁移

先执行 `dsh plugin --profile desktop remove dsh-word-cherry-pick-demo`，再按上面的 Git 安装命令安装新包。不要同时保留新旧包。数据目录保持为当前 Profile/data/docx-cherry-pick，改名不迁移或删除文档。当前允许后续 DSH 版本尝试加载，缺少关键接口时明确报错；未实测不等于已保证兼容。

### DSH 升级策略

0.2.1 起不再按精确版本白名单阻止加载，允许后续稳定版和预发布版尝试运行。实测基线为 0.2.2-rc.5、0.3.0-rc.2；未来版本仍待回归。启动时检查必要宿主接口，无法确定数据目录时停止；文件或 Python/Word 错误保持各自诊断，不统一标记为版本不兼容。宿主加载协议本身的变化可能发生在插件检查之前，无法保证始终提供自定义提示。
