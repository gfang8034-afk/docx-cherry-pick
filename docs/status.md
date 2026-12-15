# 当前状态

2026-12-15 · 用户认可前向尝试策略，取代此前精确版本白名单：0.2.1 移除 engines.dsh 限制（不声明 DSH peer 范围），允许后续预发布版本加载；以运行时能力检查阻止缺少必要接口的执行。实测版本不等于全部未来版本兼容。导航/布局、路由及端口缺失报 HOST_API_UNSUPPORTED；无法确定数据目录仍报 DATA_DIRECTORY，业务错误不归咎版本。旧 tapIndex 改为可选，主连接继续使用 bootstrap。宿主加载协议若改变导致代码根本无法加载，仍只能由 DSH 报错。

2026-12-15 · 包更名 dsh-word-cherry-pick，版本 0.2.0；删除 demo 名称并导出 ./icon 供新版插件列表读取。数据仍使用原 Profile/data/docx-cherry-pick。兼容声明保留原版本并增加已核对接口的 0.3.0-rc.2，不使用无限未来版本范围；本轮隔离安装验证结果见 compatibility-030.md。

2026-12-14 · README 已重排为产品介绍、视频位、操作流程、范围、安装与工程入口；architecture.md 已改为现行模块图/时序图，旧方案移至 architecture-history.md。Demo 待作者录制，尚未补视频或声称完成桌面验收。

2026-12-14 · 已替换底部入口：注册原生 sidebar.panellist 导航项及 main 主面板，小樱桃为导航图标；工作台在主区域显示，关闭通过 layout.selectPanel(null) 回到会话。接口核验依据本机桌面 0.2.2-rc.5 内置 ui-sidebar/ui-layout/ui-plugin-manager 实现，未修改宿主 DOM 或启动另一个 Harness。桌面实际点击待验收。

2026-12-13 · 已采用用户认可的抱文件小樱桃，PNG 随插件本地分发，入口及工作台共用。底部入口改为图标+文字的轻量样式，不依赖打开工作台后才加载的 CSS。上方原生导航入口仍待版本接口核验与实施，未宣称已迁移；桌面视觉待用户验收。

2026-12-09 · 用户认可柔和主题与轻量角色反馈。已在插件首页、空版本库、处理中和结果页加入原创 SVG 文件伙伴；步骤与主要操作突出，预演原 HTML 和选择逻辑保留。角色仅辅助状态，不表示额外的验证保证；支持减少动画偏好，无外部素材或联网依赖。桌面视觉验收待用户完成。

2026-12-08 · 已补通用来源→目标的有序位置证据、真实章节/表格路径及预演复选框；执行仍由 Word 修订完成。旧 Diff 请重新生成。实现、验证和限制见 [ADR-0011](decisions/0011-position-evidence-and-selection.md)。当前桌面点击待使用者验收。

2026-12-08 · 首页与导入连接失败已定位为桌面静态首页未执行 Web HTML 注入，现改为主动发现当前 Host 连接。见 [ADR-0010](decisions/0010-desktop-backend-bootstrap.md)。未改动用户主环境，原用户文件待重放。

2026-12-08 · 文件导入无反馈已补状态和错误追踪，原故障原因仍待复现。文件维护流程及目录见 [文件存储与导入架构](file-storage.md)。

2026-12-08 已纠正交付入口为现有桌面 desktop Profile。插件复用该实例的 Web 服务及前端槽位，不要求另开 Harness。0.2.2-rc.5 内置运行时隔离安装与 Word 下载回归通过，主环境与桌面点击未操作。

P1 第三轮已接入单个普通段落与表格行增删，采购 v2 的 13 项、23 条修订通过。见 [ADR-0009](decisions/0009-structural-word-revisions.md)和[原 Skill 能力差异](skill-capability-gap.md)。安装入口以项目 README 为准，最新点击验收由使用者执行。

P1 第二轮已接入完整修订组，允许目标段落保留完整来源片段前后的独立内容。采购 v2 的 9 项、19 条修订通过，规则与限制见 [ADR-0008](decisions/0008-complete-revision-groups.md)。

2026-12-07 · [P1 第一轮正确性验证](p1-correctness.md)已增加独立目标基线和格式/资源保护。部分复杂修改仍会阻止，详见记录。

P0-S 信息检查已扫描 7 个历史提交、135 个对象及 6 份 DOCX，清理三处文本残留。历史重写已获确认，本轮替换远端并复查，详见 privacy-audit.md。

更新于 2026-12-07。P0 通用修订主链已接入本地 DSH 插件。真实 Word 和 DSH 0.1.0-rc.6 本地包安装测试通过，两个勾选项对应四条正文修订。旧 Diff 需重新生成，旧执行计划禁止复用。当前仅覆盖部分文字变化。详见[本轮证据](skill-integration.md)及[P1、P2 清单](todo.md)。

## 2026-12-05 及以前的历史记录

更新：2026-12-04。UI已获用户认可，当前重点为后端验证与交付范围。

2026-12-05现行决定：用户已明确以原template-update Skill为核心，按既定架构/UI封装插件。ADR-0007已接受，取代自建候选生成器作为迁移主线；模块化与管理外层保留。核心迁移代码尚未切换，当前安装版仍运行旧文字替换链，之前支持矩阵/安装验收不等于Skill链验收。下一步按skill-integration.md先建立原Skill基线与修订证据，再接包内适配器及已确认UI。

交付进展：真实tarball与GitHub固定提交c022f5d均已通过dsh plugin add→启动→Word生成/下载→remove→重装→历史再次下载，Git安装前端资源也确认由安装副本提供。默认数据改到Profile/data/docx-cherry-pick，21项Node检查通过。缺Python时仍可加载插件空状态，但处理文档仍要求已有引擎依赖；运行时打包、新版宿主兼容与市场索引未完成，private=true仍阻止官方参考索引收录。详见installation-validation.md及release-readiness.md。

源码同步：本产品已建立独立Git仓库，目标为https://github.com/gfang8034-afk/docx-cherry-pick ，主分支main。提交范围为源码、测试、脚本、工程文档和canonical虚构案例；tmp任务数据、凭据、缓存及重复导出包排除。源码同步不代表稳定版本或安装包发布。

最新支持矩阵：24项已逐项核查，14项通过（8项实际迁移、跳过/冲突保留/已包含各1项、H保护3项）、9项未支持、1项部分验证。真实Word输出11页全部检查，未见裁切、表格越界或分页异常；页码域缓存刷新仍未验证。新Diff会具体提示等文段落OOXML变化和非正文部件变化，不宣称支持格式或页眉冲突语义。当前20项Node与9项Python回归通过。见[支持矩阵](support-matrix.md)。

最新后端可靠性更新：应用任务支持独立查询/取消、worker默认120秒超时、3秒退出宽限、迟到成功拒绝发布。Word确认新PID后绑定专属Windows Job，worker或宿主退出回收已绑定进程。20项Node及8项Python检查通过，真实Word迁移和取消均验证通过。当前页面尚未增加取消控件；启动归属确认前的挂死回收仍有边界。见[任务生命周期](task-lifecycle.md)。

架构落实：plugin/core/engine/shared/storage/ui已成为实际职责模块。编排从storage移至core/service，Python领域逻辑从worker移至core/cherry_pick，COM独立到engine/word_com；共享OOXML读取不再导入旧Tkinter模块。预演计划绑定Diff/目标指纹和可应用ID，执行状态持久化，完成计划拒绝重放。当前检查数量见上方可靠性更新。具体矩阵与依赖图见architecture.md，依据ADR-0006。

## 已实现并验证

- DSH 0.1.0-rc.6 Web插件通过宿主现有路由调用本机worker，不另起服务。
- 浏览器导入真实DOCX，保存不可变快照与指纹；两版生成持久Diff，再单独选择Diff与目标Word。
- 变化预演直接复用原HTML模板/CSS，展示真实分析及未支持项，按稳定改动ID回传选择。
- 确认后调用Word生成并验证新文件，保留目标原版；结果登记为新版本，可点击下载真实DOCX。
- 安装版数据保存在Profile/data/docx-cherry-pick；开发demo显式保留tmp/word-app。替代localStorage与固定演示，历史可再次下载。
- 原template-update Skill与word_patch.py保持未改。读取/指纹方法已提取到shared并沿用比较修订路径，插件运行不再导入旧GUI；未直接调用旧子串匹配Accept循环。

## 本轮验证证据

- 实际DSH浏览器走通预演→只选份数/采样间隔两项→Word生成→点击下载；用文件选择器导入虚构H成功。
- 下载字节与受管结果一致，只变化两段，输入H指纹未变；结果与此前已检查11页的文件字节一致。
- 重启隔离DSH后文件/Diff/历史仍在，页面实际创建第二份2项变化的Diff，并从历史再次下载，指纹一致。
- 当前20项Node接口/存储/架构/任务控制检查与8项Python引擎/架构检查通过；模板同步和JS语法检查通过。
- 架构拆分后再次通过真实DSH接口执行持久planId的两项修改并下载；字节与此前检查结果一致。Bundle打包预检包含所有实际模块，不含任务数据或Python缓存。
- 任务控制更新后重启隔离DSH，实际调用分析→查询ready→取消→查询cancelled；无令牌查询被拒绝。证据tmp/plugin-smoke/task-api.json；真实Word取消证据tmp/plugin-smoke/cancellation.json。
- 本机运行Word16.0、Python3.12、pywin32/lxml；未验证其他Word或DSH版本。

具体代码、运行方法和限制见[Web接通说明](web-integration.md)、[本地入口验证](engine-prototype.md)。历史记录见status-history-2026-12.md，不作为现行规格。

## 当前限制

- 自动执行限于唯一原文与上下文证据成立、单文字run可表达的受限文字替换。复杂表格、控件、纯格式、段落/行列增删和依赖变化尚未自动执行。
- 自动分析/执行覆盖正文段落文字；等文段落XML及非正文部件变化仅作未支持提示，没有完整格式/页眉语义分析。保留这些区域不等于支持其迁移。
- 冲突当前只保留目标，不提供强制覆盖。24项案例已建矩阵，9项仍未支持，1项部分验证，不算通过。
- 目前验证Web宿主，Electron/Desktop通信未接入。
- 后端取消、阶段查询和worker超时已实现，前端取消反馈/进度推送与完整崩溃恢复尚未完成；关闭面板不取消任务。
- 遗留running/cancelling计划标interrupted，不自动续跑；Word已绑定Job的退出清理已验证，绑定前启动挂死仍无法安全回收。未提交勾选草稿未持久化。AI工具注册与可选Skill尚未接入。
- 发布依赖打包、许可证和干净机器安装验证未完成；不是可发布版本。

## 下一步

下一步做依赖检测和安装交付验证，再按支持矩阵扩展引擎；不重新设计已确认UI。完整失败恢复、多版本兼容仍保留为未完成项。
