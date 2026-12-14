# 历史架构快照（截至 2026-12-14 重整前）

仅用于追溯，现行架构见 architecture.md。以下含互相取代的历史方案。

# 当前插件架构与实现状态

2026-12-14 · 已替换底部入口：注册原生 sidebar.panellist 导航项及 main 主面板，小樱桃为导航图标；工作台在主区域显示，关闭通过 layout.selectPanel(null) 回到会话。接口核验依据本机桌面 0.2.2-rc.5 内置 ui-sidebar/ui-layout/ui-plugin-manager 实现，未修改宿主 DOM 或启动另一个 Harness。桌面实际点击待验收。

2026-12-08 · 已补通用来源→目标的有序位置证据、真实章节/表格路径及预演复选框；执行仍由 Word 修订完成。旧 Diff 请重新生成。实现、验证和限制见 [ADR-0011](decisions/0011-position-evidence-and-selection.md)。当前桌面点击待使用者验收。

2026-12-08 · 首页与导入连接失败已定位为桌面静态首页未执行 Web HTML 注入，现改为主动发现当前 Host 连接。见 [ADR-0010](decisions/0010-desktop-backend-bootstrap.md)。未改动用户主环境，原用户文件待重放。

2026-12-08 · 文件导入无反馈已补状态和错误追踪，原故障原因仍待复现。文件维护流程及目录见 [文件存储与导入架构](file-storage.md)。

2026-12-08 已纠正交付入口为现有桌面 desktop Profile。插件复用该实例的 Web 服务及前端槽位，不要求另开 Harness。0.2.2-rc.5 内置运行时隔离安装与 Word 下载回归通过，主环境与桌面点击未操作。

P1 第三轮已接入单个普通段落与表格行增删，采购 v2 的 13 项、23 条修订通过。见 [ADR-0009](decisions/0009-structural-word-revisions.md)和[原 Skill 能力差异](skill-capability-gap.md)。安装入口以项目 README 为准，最新点击验收由使用者执行。

P1 第二轮已接入完整修订组，允许目标段落保留完整来源片段前后的独立内容。采购 v2 的 9 项、19 条修订通过，规则与限制见 [ADR-0008](decisions/0008-complete-revision-groups.md)。

2026-12-07 · [P1 第一轮正确性验证](p1-correctness.md)已增加独立目标基线和格式/资源保护。部分复杂修改仍会阻止，详见记录。

## 2026-12-07 当前执行链

用户已明确以原template-update Skill为核心，按既定UI/模块边界封装DSH插件，依据[ADR-0007](decisions/0007-skill-core-plugin-wrapper.md)。原核心为A→B来源变化/预演判定，加Word.CompareDocuments(H,B)修订位置和选择性Accept/Reject。后面的自建候选生成链仅描述历史测试实现，不能作为目标架构或Skill能力完成的依据。

```mermaid
flowchart TD
  User[用户] --> UI[已确认DSH界面与原HTML预演]
  DSH[DSH / Cordis] --> Entry[plugin 装配与宿主接口]
  UI --> Entry
  Entry --> App[core 任务与用户决策编排]
  App --> Store[storage 版本 / Diff / 计划 / 结果]
  App --> Adapter[engine 包内 Skill 适配器 skill.py]
  Adapter --> Skill[复用原Skill：来源变化 / 判定 / 修订筛选]
  Adapter --> Life[独立Word生命周期 / 超时 / 取消]
  Life --> Word[本机Microsoft Word]
  Word --> Compare[CompareDocuments H与B]
  Compare --> Revision[修订比较稿：Revision.Range]
  Skill --> Decision[来源变化与修订归属及用户选择]
  Revision --> Decision
  Decision --> Execute[选择性Accept / Reject并另存]
  Execute --> Verify[执行覆盖 / H保护 / 结果可用性验证]
  Verify --> Gate{是否满足发布条件}
  Gate -->|是| Store
  Gate -->|否| Failure[保存失败 / 未决，不提供成功下载]
  Store --> UI
```

目标中Skill语义和Word执行由engine包内适配，core/service继续做任务编排；不再要求Python领域层绝不能依赖修订执行语义而另写替代算法。现有bridge、control、storage与UI可以保留，但需在新链上重新验证。具体源文件复用、正常/失败时序、稳定性与验证方案见[Skill封装实施说明](skill-integration.md)。当前适配器已支持可证明完整的文字修订组。预演存比较稿及签名，执行在副本上逆序 Accept 后 RejectAllRevisions。验证范围仅含正文文字、结构和残留修订。

## 下列内容为截至2026-12-04的实际代码

更新：2026-12-04。架构方向已确认；当前已实现下列模块边界与真实Word闭环，完整产品和发布尚未完成。依据ADR-0001/0002/0004/0005/0006。

## 交付与运行方向

以DSH Bundle交付，通过Profile/Cordis装配。运行于用户本机，不需要远程服务器；当前验证宿主为DSH Web 0.1.0-rc.6。复用宿主已有Web端口，Desktop/file://通信尚未适配。package.json、cordis.patch.yml和plugin入口已存在；npm干净安装和依赖打包未完成。

## 已落地模块

| 层 | 实际代码 | 职责 |
| --- | --- | --- |
| plugin | src/plugin/index.js、routes.mjs、seed-example.mjs | Cordis装配、Web适配、示例初始化 |
| core应用服务 | src/core/service.mjs | 导入/生成Diff/生成计划/执行/发布编排，统一串行边界 |
| core领域处理 | src/core/cherry_pick.py | Diff、对齐、适用性/冲突、候选生成及保留范围验证 |
| engine | src/engine/bridge.mjs、word_worker.py、word_com.py、control.py | JSON Lines子进程、超时/停止、父进程监视和Word专属Job生命周期 |
| shared | src/shared/contracts.mjs、docx_io.py | 运行时数据契约、OOXML读取、指纹和包格式检查 |
| storage | src/storage/workspace.mjs | 文件快照、完整性、原子元数据、计划与历史持久化 |
| ui | src/ui/client.js、preview-template.html | 已确认交互，直接承载原HTML预演模板 |

这些是实际文件，不是空目录。Node编排与Python领域/Word适配是当前技术选择，不要求所有模块成为Cordis插件，也不要求全部改成TypeScript。

## 依赖与调用边界

```mermaid
flowchart TD
  Host[DSH / Cordis] --> Plugin[plugin 宿主装配]
  UI[已确认界面] --> Routes[plugin Web适配]
  Plugin --> Service[core 应用服务]
  Routes --> Service
  Service --> Repo[storage 仓库]
  Service --> Port[注入的 worker 调用接口]
  Port --> Worker[engine JSON适配]
  Worker --> Domain[core Python领域处理]
  Domain --> Verify[注入的 verify 回调]
  Verify --> Word[engine Word COM适配]
  Domain --> Shared[shared OOXML与指纹]
```

plugin装配WordService、Workspace与wordTask，注入webServer和loader。data-directory.mjs使用本机已核验的Loader根ctx.baseUrl确定当前Profile路径。core/service不导入DSH、UI、具体engine或具体storage实现；storage不调用worker。Python核心不导入Word COM、DSH、Tkinter或旧GUI。worker负责将Word验证回调注入核心。Word对象只出现在word_com.py。

shared/contracts验证应用请求、分析响应与已验证结果；shared/docx_io从旧word_patch抽取读取方法，消除间接GUI依赖。原word_patch.py和外部template-update Skill保持未改，不再是插件运行依赖。

## 数据与执行

1. A/B导入为带指纹的本地快照，生成持久Diff及来源证据。
2. 独立选择Diff与目标H，核心分析后保存ready预演计划：Diff ID/指纹、目标ID/指纹、可采用项和分析范围。
3. 用户提交planId及采用ID，核心再次校验来源、目标、计划状态和选择资格。没有计划或更换目标不能直接执行。
4. 计划进入running后调用本机worker；在H副本中构造仅含所选变化的候选，经Word比较、接受修订和输出校验。
5. 只有已验证且指纹一致的结果可登记为新版本并下载；记录关联planId。完成计划不能原样重放，失败明确标failed。
6. 取消独立于执行锁，先cancelling再cancelled，超时进入timed_out，不发布迟到结果。重开将遗留running/cancelling标interrupted，不自动续跑。确认新Word PID后绑定专属Job，worker退出回收已绑定进程；归属确认前的启动挂死仍无法安全回收。见[任务生命周期](task-lifecycle.md)。

当前存储为本地文件与JSON。安装版默认位于当前Profile/data/docx-cherry-pick，避免业务数据进入插件包或pnpm store；WORD_CHERRY_PICK_HOME可显式覆盖。开发demo脚本继续指定旧tmp/word-app并开启虚构示例，保留已有开发数据。普通安装默认空工作区，不自动启动Python；示例仅在WORD_CHERRY_PICK_SEED_EXAMPLE=1时导入。旧开发目录自动迁移尚未完成。支持旧schema 1兼容读取，产品操作由WordService串行。

## 尚未完整实现

- 全24项案例支持、复杂结构和格式变化迁移、强制冲突裁决与完整依赖图。
- AI工具注册与可选Skill接入；未来应调用同一WordService，不另建执行逻辑。
- 草稿勾选保存、用户端取消/进度反馈、完整崩溃恢复；COM启动归属确认前的挂死回收与多版本兼容。
- Desktop适配、依赖运行时打包、干净机器安装、许可证与发布验证。

skills、.github等目标交付目录按需建设，不以创建空文件充当完成。当前模块化已落地，不等于上述能力已经实现。

## 验证依据

20项Node与9项Python检查覆盖契约/计划/边界、取消超时、Job与父进程退出、非文字变化披露及原有回归。`node scripts/run-plugin-smoke.mjs`真实迁移两项，完成计划拒绝重放；真实取消验证无新增历史、输入不变且专属进程退出。`node scripts/run-support-matrix.mjs`按24项外部预期执行8项真实修改并验证保留范围：14项通过、9项未支持、1项部分验证，输出11页已检查。新Diff的markup/part未支持块经原预演模板展示，旧持久Diff不自动重写。详见support-matrix.md、web-integration.md及engine-prototype.md。
