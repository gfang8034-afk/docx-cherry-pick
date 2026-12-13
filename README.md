# docx-cherry-pick

<img src="src/ui/assets/cherry-mascot.png" width="112" alt="抱文件的小樱桃图标">

把选中的修改带到另一份Word，保留目标文件已有的其他内容。本地运行的Word Cherry-pick实验性DSH插件。

**2026-12-08 · 开发版** 已接入 template-update 通用修订流程。预演使用 Word 比较目标与修订源，确认后按组接受所选修订并拒绝其余修订。旧 Diff 需从已存版本重新生成。当前开放可完整核对的文字修改，以及边界唯一的单个普通段落、表格行增删。复杂内容仍会提示不支持或无法定位。见[验证记录](docs/skill-integration.md)和[待办](docs/todo.md)。

2026-12-08 更新：预演使用明确的复选框，显示来源/目标文件名、章节及表格位置。新增原版→目标的有序位置映射；旧 Diff 请从已存两版重新生成，再打开新预演。详见 [位置与选择说明](docs/decisions/0011-position-evidence-and-selection.md)。当前不调用模型或读取 DSH 模型 Key。

## 在 DSH 中安装与试用

插件作为 DSH Bundle 安装进你正在使用的桌面 DSH。当前针对 Windows、桌面 DSH 0.2.2-rc.5 适配；0.1.0-rc.6 是历史开发环境。插件尚未进入市场索引，可以通过 DSH 从 GitHub 安装。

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
dsh plugin --profile desktop remove dsh-word-cherry-pick-demo
dsh plugin --profile desktop add github:gfang8034-afk/docx-cherry-pick#main
```

仅移除时执行第一条命令。不要执行 rescue、重新初始化 Profile 或覆盖其配置来安装本插件。历史数据保留在当前 Profile 的 data/docx-cherry-pick 目录。旧执行计划需重新预演。要使用新加入的段落/行增删，请从已导入的 A/B 重新生成 Diff；来自旧文字引擎的 Diff 也需要重新生成。main 是持续更新的开发版，反馈问题时请带上已安装提交及错误信息，避免附带真实业务文件。

2026-12-08 使用桌面 App 内置 0.2.2-rc.5 运行时完成隔离安装、实际插件资源加载、Word 处理下载及卸载重装验证。你的主 desktop Profile 未被改动，当前桌面窗口内的点击效果尚未验收。版本声明已包含 0.2.2-rc.5，无需为该版本设置 allow-version。见[使用说明](docs/demo.md)、[安装记录](docs/installation-validation.md)及[当前待办](docs/todo.md)。

## 开发说明

源码分层：`src/plugin`宿主接入、`src/core`应用与迁移逻辑、`src/engine`本机Word桥接、`src/storage`版本/Diff/历史、`src/ui`交互。设计与决策保存在`docs/`，自动检查在`tests/`，可复现入口在`scripts/`。

当前验证环境为Windows、Microsoft Word 16.0、Python 3.12与DSH Web 0.1.0-rc.6。仍需安装本机Word及Python依赖；不是免配置安装包，也尚未发布稳定版本。

```powershell
python -m pip install -r requirements.txt
npm.cmd run check
npm.cmd run test:local
python -X utf8 -m unittest discover -s tests -p 'test_*.py' -v
```

已有上述DSH环境时，运行`node scripts/run-demo.mjs`，访问`http://127.0.0.1:3091/`。DSH CLI不在默认位置时，用环境变量`DSH_CLI`指定其`lib/bin.js`；Python可用`WORD_PYTHON`指定。安装兼容与完整启动步骤见[运行说明](docs/demo.md)。

旧文字引擎的24项矩阵仅供历史对照，见[支持矩阵](docs/support-matrix.md)。当前 Skill 执行链以 [P1 验证记录](docs/p1-correctness.md)为准。`node scripts/run-support-matrix.mjs`可在已配置Word环境复现。任务数据写入被Git忽略的`tmp/`，不随源码上传；`examples/`仅含从零生成的虚构资料。生成测试资料另需`python-docx`。

本地DSH Web插件已接通真实Word：导入、保存Diff、预演选择、执行验证与DOCX下载可运行；plugin/core/engine/shared/storage分层已落实，完整支持与发布打包仍未完成。运行方法见[插件说明](docs/demo.md)，实现矩阵和依赖图见[当前架构](docs/architecture.md)，决策及状态见[工程上下文索引](docs/README.md)。

以下保留原Python桌面原型的运行说明；插件运行已不再依赖该GUI模块。

在 Windows 上运行 `python word_patch.py`。需要 Python 3、Tkinter、`lxml` 和 `pywin32`，原生比较还需要桌面版 Microsoft Word。可用 `python -m pip install lxml pywin32` 安装 Python 依赖。

在窗口选择功能、输入文件和输出目录。每次运行创建独立结果目录，并自动打开 HTML 报告。

| 功能 | 输入 | 结果 |
| --- | --- | --- |
| 版本比较 | 基准和目标 DOCX | Word 原生修订稿、文字对照。结构一致时额外生成补丁 JSON |
| 套用补丁 | 基准 DOCX 和补丁 JSON | 新 DOCX、未套用清单及报告 |
| 三方合并 | 共同基准、当前版本和外部版本 | 新 DOCX、冲突和未套用清单及报告 |
| 结果校验 | 结果和预期 DOCX | 正文文字及段落、表格结构的差异报告和 JSON |

原生修订稿使用 Word CompareDocuments。HTML 比较独立提取正文文字，包括表格里的段落和跨 run 的文字。补丁锁定基准 SHA-256，按段落位置和原文双重校验。等长写入保留文字的 run 分布，非等长写入可能改变行内格式。合并以当前版本为底稿，双方修改同段且结果不同时保留当前版本并列出冲突。

此版按结构一致的段落位置处理纯文本替换。段落或表格增删、跨基准重放、前端冲突裁决、提交分支和补丁台账暂未实现。校验范围为 DOCX 主正文，字体、颜色、页眉页脚等需另行核查。带域、修订、超链接等复杂内容的目标段落会列入未套用清单。
