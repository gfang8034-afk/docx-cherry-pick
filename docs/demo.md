# 当前使用入口

用户在现有桌面 DSH 的 desktop Profile 安装插件，见项目 README。下文 run-demo 和 web Profile 为开发者隔离调试记录，不是用户安装或启动要求。

# 本地DSH Web运行与验证

当前界面已接入真实Word，引擎支持范围仍有限。详细接口与验证见[Web接通说明](web-integration.md)，引擎边界见[本地入口](engine-prototype.md)。

## 启动

在本项目目录运行：

`node scripts/run-demo.mjs`

访问 http://127.0.0.1:3091/ ，点击侧栏Word Cherry-pick（收起时W）。当前脚本复用本机已有DSH 0.1.0-rc.6，隔离DSH_HOME，不修改用户原凭据。需要Python3.12、lxml、pywin32与本机Word；未提供依赖自动安装。无需模型Key或联网处理文档。

## 使用

1. 首页选择修改集与目标Word；可用内置虚构实际DOCX，或“导入目标Word”。
2. 没有修改集时，进入“还没有修改？比较两份Word”，导入并选择修改前/后两个版本，生成保存Diff。
3. 打开变化预演。报告直接用原HTML模板，内容由实际Diff和目标分析生成。点击判定标签选择；冲突/不支持项不允许强制采用。
4. 确认并生成Word，等待本机验证；结果区查看采用/未应用项并下载.docx。
5. 在管理中的历史重新查看和下载结果。原Word快照保留，结果作为新版本保存。

数据默认在tmp/word-app，可用WORD_CHERRY_PICK_HOME更换目录。旧localStorage模拟记录不混入真实库；不再提供重置全部数据的首页按钮。关闭面板不会取消已提交的本机任务。

上述默认位置属于run-demo开发入口。经DSH命令安装的版本默认使用当前Profile/data/docx-cherry-pick，普通安装为空工作区，不自动加载示例；开发脚本显式开启示例并保留旧目录。安装、移除和重装验收见installation-validation.md。

## 开发检查

修改preview-template.html后运行`npm.cmd run build:ui`。

- `npm.cmd run check`：模板同步与JS语法。
- `npm.cmd run test:local`：宿主路由与本地存储回归。
- `python -X utf8 -m unittest discover -s tests -p test_word_worker.py -v`：引擎拒绝/失败回归。
- `python -X utf8 -m unittest discover -s tests -p 'test_*.py' -v`：同时检查领域核心不依赖GUI/COM。
- `node scripts/run-plugin-smoke.mjs`：脱离UI/DSH直接验证完整应用服务、真实Word与持久执行计划。

当前后端模块修改需要重启该项目隔离实例，前端修改需刷新页面。不要结束用户其他Node/Word进程。npm安装包、Desktop通信、无依赖运行和干净机器安装尚未验证。
