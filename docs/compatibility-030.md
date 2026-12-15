# DSH 0.3.0-rc.2 兼容验证

2026-12-15。使用本机桌面 App 内置的真实 0.3.0-rc.2 CLI，以临时 DSH_HOME/Profile 安装 npm pack 生成的包，未修改用户主 Profile。

通过：Bundle 安装、独立安装副本、配置层、缺 Python 时加载界面、提供实际客户端资源、虚构 DOCX 真实 Word 迁移与下载、Profile 数据目录、卸载保留数据、重装恢复历史及再次下载、最终卸载。12 项前端/插件回归及构建检查通过。复现脚本 scripts/run-install-smoke.mjs 支持 0.2/0.3 启动时 --no-open。原始报告和全部测试文件留在被忽略的 tmp/。

图标依据新版 plugin-manager 的本地元数据契约：图像可由导出的 <specifier>/icon 提供。包已导出 ./icon 指向随包 PNG；工作台图标与插件列表图标来源不同。当前未在用户桌面上点击验证列表显示。

包名由 dsh-word-cherry-pick-demo 改为 dsh-word-cherry-pick，版本升为 0.2.0。必须先移除旧包再安装新包，避免两份插件注册。文档目录不变；已保存历史可继续读，但这不等于已覆盖任意旧版本数据迁移。兼容范围保留此前版本并精确增加 0.3.0-rc.2；未来预发布版本必须回归后增加，不承诺任意版本兼容。
