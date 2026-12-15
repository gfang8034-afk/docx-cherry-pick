# 当前架构

2026-12-15 · 用户认可前向尝试策略，取代此前精确版本白名单：0.2.1 移除 engines.dsh 限制（不声明 DSH peer 范围），允许后续预发布版本加载；以运行时能力检查阻止缺少必要接口的执行。实测版本不等于全部未来版本兼容。导航/布局、路由及端口缺失报 HOST_API_UNSUPPORTED；无法确定数据目录仍报 DATA_DIRECTORY，业务错误不归咎版本。旧 tapIndex 改为可选，主连接继续使用 bootstrap。宿主加载协议若改变导致代码根本无法加载，仍只能由 DSH 报错。

2026-12-15 · 包更名 dsh-word-cherry-pick，版本 0.2.0；删除 demo 名称并导出 ./icon 供新版插件列表读取。数据仍使用原 Profile/data/docx-cherry-pick。兼容声明保留原版本并增加已核对接口的 0.3.0-rc.2，不使用无限未来版本范围；本轮隔离安装验证结果见 compatibility-030.md。

更新：2026-12-14。本文描述当前执行链；已取代的方案见 [历史快照](architecture-history.md)和 [ADR](decisions/README.md)。源码已接入原生导航，最新桌面点击尚待验收；不能把自动测试等同于安装后验收。

## 运行边界

产品是安装在现有 DSH desktop Profile 的 Bundle，经 Cordis 接入。界面、宿主路由、本机 Python 与 Microsoft Word 都在用户电脑运行，不要求部署远程服务器。当前不调用模型，不读取 DSH 模型 Key。Python/lxml/pywin32 仍需预装；不是免配置安装包。

```mermaid
flowchart TB
  subgraph Local[用户本机]
    subgraph DSH[现有 DSH desktop / Cordis]
      Nav[原生侧栏导航与 main 面板] --> UI[工作台与 HTML 预演]
      UI --> Routes[宿主现有路由 / bootstrap]
      Routes --> Service[WordService 任务编排]
      Service --> Store[本地版本 / Diff / 计划 / 历史]
      Service --> Bridge[Python 子进程桥接]
    end
    Bridge --> Adapter[Skill 包内适配器]
    Adapter --> Mapping[来源 Diff / 位置映射 / 修订归属]
    Adapter --> Word[Microsoft Word COM]
    Word --> Revisions[比较稿与 Revision.Range]
    Revisions --> Mapping
    Adapter --> Verify[目标基线与结果验证]
  end
```

## 代码职责

| 模块 | 入口 | 职责 |
| --- | --- | --- |
| UI | src/ui/client.js、preview-template.html | 原生导航与主面板、导入反馈、预演复选框和下载 |
| 宿主接入 | src/plugin/index.js、routes.mjs | 装配服务、同源 bootstrap、API 与本地图标 |
| 应用编排 | src/core/service.mjs | 串行任务、计划约束、取消与结果登记 |
| 存储 | src/storage/workspace.mjs | 快照、指纹、原子索引、版本/Diff/计划/历史 |
| 执行适配 | src/engine/bridge.mjs、word_worker.py、skill.py | 子进程通信、来源变化、修订预演及 Accept/Reject |
| 定位与归属 | src/engine/position_map.py、revision_selection.py、structural.py | 有序映射、完整修订组、有限结构修改 |
| 验证与生命周期 | src/engine/verification.py、word_com.py、control.py | 独立验证、Word 隔离、超时和取消 |
| 共享读取与契约 | src/shared/ | OOXML 读取、指纹和请求检查 |

core/cherry_pick.py 和根目录 word_patch.py 属于历史实现或对照，不是当前插件迁移主链。原外部 Skill 不要求用户另装；当前包内适配未覆盖原 Skill 全部分支。

## 主流程时序

```mermaid
sequenceDiagram
  actor User as 用户
  participant UI as DSH 工作台
  participant API as WordService
  participant Store as 本地仓库
  participant Engine as 本机适配器 / Word
  User->>UI: 导入两版并生成 Diff
  UI->>API: 导入与比较请求
  API->>Store: 保存来源快照、指纹与 Diff
  User->>UI: 选择 Diff 和目标 Word
  UI->>API: 分析并生成计划
  API->>Engine: 来源位置映射 + 比较目标与修改版
  Engine-->>API: 修订组、冲突、比较稿证据
  API->>Store: 保存绑定来源/目标的预演计划
  API-->>UI: 展示来源、目标与可选项目
  User->>UI: 勾选并确认
  UI->>API: planId + 所选 ID
  API->>Engine: 校验指纹，在副本接受所选修订并拒绝其余
  Engine->>Engine: 对照独立目标基线验证
  alt 验证通过
    Engine-->>API: 新 DOCX 与审计记录
    API->>Store: 登记结果版本与历史
    API-->>UI: 可下载结果
  else 失败、取消或无法验证
    Engine-->>API: 错误与阶段
    API-->>UI: 明确失败，不发布成功结果
  end
```

## 定位与保护

来源改动保留原版段落身份；原版到目标通过有序相同区间建立映射，不能按变化区间长度强配。比较稿的修订前文字映射回目标，COM 段落先与 XML 段落对齐，再限制修订组归属。没有可靠证据时拒绝猜位置。旧 Diff 需重新生成以取得新字段。

执行仍由 Word 修订 Range 提供位置，逆序 Accept 所选组后 RejectAllRevisions，不用计算出的字符串位置直接覆写正文。验证包含输入指纹、选择资格、残留修订、预期文字与结构、目标格式和关联资源等；仅忽略确切 PAGE 域的显示缓存变化，不保证缓存页码准确。详见 [ADR-0011](decisions/0011-position-evidence-and-selection.md)。

## 数据和故障

安装数据默认位于当前 Profile 的 data/docx-cherry-pick；文件不放进插件包或 pnpm 缓存。版本快照、Diff、计划、比较稿、结果和审计记录具有持续引用，不能把 tasks/ 一律当临时缓存删除。移除插件保留数据。详见 [文件存储](file-storage.md)。

任务有超时、取消和中断状态；确认归属的 Word 进程使用专属 Job 管理，不结束用户打开的 Word。启动归属确认前的挂死回收、完整恢复和用户端取消交互仍有缺口。详见 [任务生命周期](task-lifecycle.md)。

## 尚未完成

- 最新原生导航及主面板在用户桌面的安装、点击和显示验收。
- Python 运行时/依赖自动交付、干净 Windows 安装与升级兼容验证。
- 任意重排、段落拆并、复杂控件和多部件迁移；完整冲突编辑。
- 选择草稿持久化、完整恢复、用户端取消及必要阶段反馈。
- 正式版本、许可证、发布元数据与选定市场的实际收录。
- 演示视频及最终截图。AI 辅助不是当前运行依赖，也不是已实现能力。
