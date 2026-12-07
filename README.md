# docx-cherry-pick

把选中的修改带到另一份Word，保留目标文件已有的其他内容。本地运行的Word Cherry-pick实验性DSH插件。

**2026-12-07 · 开发版** 已接入 template-update 通用修订流程。预演使用 Word 比较目标与修订源，确认后按组接受所选修订并拒绝其余修订。旧 Diff 需从已存版本重新生成。当前只开放能完整核对的正文与表格文字修改。见[验证记录](docs/skill-integration.md)和[待办](docs/todo.md)。

面向用户的交付是**DSH插件安装**，GitHub用于托管源码。下面固定提交仅为旧引擎历史记录，未包含当前 Skill 适配器。旧版已在DSH Web 0.1.0-rc.6验证安装、启动、真实Word处理、移除与重装；尚未被市场收录：

```powershell
dsh plugin --profile web add github:gfang8034-afk/docx-cherry-pick#42bcfe00e1c50d2ff1e1d08010a3e7ecc43c0be7
dsh --profile web
```

插件由DSH加载，无需用户clone仓库或另行启动本项目。当前仍需本机已有Word及Python引擎依赖；运行时打包、跨版本升级和市场索引尚未完成，不是免配置发布版。见[安装验收](docs/installation-validation.md)及[发布差距](docs/release-readiness.md)。以下命令面向开发者。

源码分层：`src/plugin`宿主接入、`src/core`应用与迁移逻辑、`src/engine`本机Word桥接、`src/storage`版本/Diff/历史、`src/ui`交互。设计与决策保存在`docs/`，自动检查在`tests/`，可复现入口在`scripts/`。

当前验证环境为Windows、Microsoft Word 16.0、Python 3.12与DSH Web 0.1.0-rc.6。仍需安装本机Word及Python依赖；不是免配置安装包，也尚未发布稳定版本。

```powershell
python -m pip install -r requirements.txt
npm.cmd run check
npm.cmd run test:local
python -X utf8 -m unittest discover -s tests -p 'test_*.py' -v
```

已有上述DSH环境时，运行`node scripts/run-demo.mjs`，访问`http://127.0.0.1:3091/`。DSH CLI不在默认位置时，用环境变量`DSH_CLI`指定其`lib/bin.js`；Python可用`WORD_PYTHON`指定。安装兼容与完整启动步骤见[运行说明](docs/demo.md)。

24项虚构案例目前14项通过（含8项真实迁移）、9项未支持、1项部分验证，见[支持矩阵](docs/support-matrix.md)。`node scripts/run-support-matrix.mjs`可在已配置Word环境复现。任务数据写入被Git忽略的`tmp/`，不随源码上传；`examples/`仅含从零生成的虚构资料。生成测试资料另需`python-docx`。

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
