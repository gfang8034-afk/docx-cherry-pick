# DSH命令安装验收

2026-12-08 用户入口已改为现有桌面 desktop Profile，见项目 README。下文旧 web Profile 命令为历史研发隔离记录，不是当前用户安装或启动要求。

2026-12-07 历史信息清理后，下列历史提交编号已换成重写后的对应编号。原验收记录保留，重写后的 Git 安装来源未重新验收。当前 Skill 版入口见 README。

日期：2026-12-04。验证宿主：Windows、本机DSH Web 0.1.0-rc.6，Word16.0、Python3.12、lxml与pywin32已存在。不是干净机器免依赖验收，不代表市场上架或新版DSH/Desktop兼容。

## 已验证用户安装入口

```powershell
dsh plugin --profile web add github:gfang8034-afk/docx-cherry-pick#c022f5df00bf921a959c14d3d29276fd767e5ac6
dsh --profile web
```

这是DSH插件安装与宿主启动，不要求clone源码或运行本项目开发脚本。固定提交是本轮实际验证的来源，文档后续提交不改变该版本的代码。本机需要可访问GitHub；验收进程使用本机现有代理，没有改全局Git/npm配置。

当前仍依赖本机Python引擎环境，尚未完成插件运行时分发。缺Python时插件可以加载空工作区，但不能处理Word。以上命令不能解释为“一条命令已安装所有文档处理依赖”。

## 验收结果

全程在项目tmp内独立DSH_HOME/Profile执行，没有使用源码开发链接或--patch覆盖来代替安装。

| 检查 | 本地tarball | GitHub固定提交 |
| --- | --- | --- |
| dsh plugin add后自动登记Bundle | 通过 | 通过 |
| 实际解析为安装副本而非源码目录 | 通过 | 通过 |
| dump-config显示插件配置层 | 通过 | 通过 |
| 不存在的Python路径下仍能加载插件空状态 | 通过 | 通过 |
| 前端client.js由安装副本提供且内容一致 | 未单独核查 | 通过 |
| 显式导入虚构案例并生成真实Word | 通过 | 通过 |
| 下载结果指纹正确 | 通过 | 通过 |
| 默认数据在Profile/data/docx-cherry-pick，包目录无业务数据 | 通过 | 通过 |
| remove后插件启动参数消失、数据保留 | 通过 | 通过 |
| 重装后历史可读，历史下载指纹一致 | 通过 | 通过 |
| 最终再次移除 | 通过 | 通过 |

真实执行仅选择副本份数与采样间隔两项，结果SHA-256为91119193ba61c8fd67f6a4e7fe0173a2d3e4423d8c15134ba91107187b085d3c，与此前渲染检查11页的结果完全一致。新版测试没有再次修改或发布另一份Word产物。

这里只证明同一版本remove/add后的恢复，不把它称为已验证跨版本升级；未通过浏览器重做完整点击验收。前端资源检查、接口执行与既有UI验收是不同证据。

## 数据与初始化规则

- 安装版默认使用当前Profile/data/docx-cherry-pick，依赖本机已核验的Cordis Loader根baseUrl确定Profile位置。不同Profile分离数据。
- 卸载保留用户数据，重装继续使用；当前未提供“彻底删除用户数据”功能。
- WORD_CHERRY_PICK_HOME显式覆盖目录。旧开发目录自动迁移尚未实现；已有开发demo继续显式使用旧tmp/word-app，未擅自移动原文件。
- 默认安装不导入示例，避免缺引擎时阻断插件加载；WORD_CHERRY_PICK_SEED_EXAMPLE=1才加载虚构示例。run-demo开发入口显式开启该选项。

## 开发者复现

```powershell
# 当前源码打包后，经真正DSH命令安装
node scripts/run-install-smoke.mjs

# 验证上面的GitHub固定来源
$env:WORD_INSTALL_SPEC = 'github:gfang8034-afk/docx-cherry-pick#c022f5df00bf921a959c14d3d29276fd767e5ac6'
node scripts/run-install-smoke.mjs
```

DSH_CLI可覆盖本机已安装DSH的lib/bin.js路径；网络需要代理时可为本次验收显式设置DSH_INSTALL_PROXY。脚本只结束自己创建的宿主进程；不删除用户Profile。命令清单、宿主日志和结果落在tmp/install-smoke/run-*/，最新机器结果为tmp/install-smoke/latest.json。记录不保存页面访问令牌。

当前21项Node检查通过；原9项Python引擎/架构检查未因本轮改动改变。后续重点是引擎运行时打包、环境检查、跨版本升级、目标新版宿主兼容和正式发布元数据。

## 2026-12-08 · 内置 0.2.2-rc.5 运行时

直接使用已安装 Desktop 内的运行时，在项目临时目录中验证。安装到临时 Profile 的 Bundle，配置层、缺 Python 时空状态、宿主公布的版本化客户端 URL、实际 Word 执行及下载、卸载保留数据、重装恢复历史均通过。未安装到用户主 desktop Profile，未重启主窗口，未做实际点击验收。

新版入口需要认证 cookie，前端资源须使用启动图公布的带 rev URL，不能构造旧版资源路径。测试脚本按实际启动图取地址，并确认有效负载与安装包源文件一致，只允许宿主追加分隔符及调试注释。本轮版本范围增加精确的 0.2.2-rc.5，未整体放开所有 0.2 版本。
