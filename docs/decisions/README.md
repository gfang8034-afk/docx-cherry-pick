# 决策索引

维护日期：2026-12-01。状态指设计决定，不代表功能已实现。

| 编号 | 决定 | 状态 |
| --- | --- | --- |
| [0001](0001-local-dsh-plugin.md) | 以本地 DSH Bundle 交付，经 Cordis 接入，用户不部署远程服务器 | 已接受 |
| [0002](0002-modular-layout.md) | 按宿主接入、核心、文档引擎、界面和共享数据划分模块 | 已接受 |
| [0003](0003-project-context.md) | 以项目文档和 ADR 维护工程上下文 | 已接受 |
| [0004](0004-managed-diff-workflow.md) | Diff与Cherry-pick分离，管理Word版本、Diff与应用记录 | 已接受 |
| [0005](0005-web-host-engine-bridge.md) | 经现有DSH Web宿主调用本机worker，本地保存并下载真实Word | 已接受（Web rc.6已验证） |
| [0006](0006-core-boundaries-and-plans.md) | 实际分离plugin/core/engine/shared/storage，以持久预演计划约束执行 | 已接受（实施） |
| [0007](0007-skill-core-plugin-wrapper.md) | 以原template-update Skill为核心，复用Word修订定位/选择性接受拒绝，按现有UI架构封装插件 | 已接受，通用文字主链已接入；部分取代0006 |

| [0008](0008-complete-revision-groups.md) | 用完整且唯一的 Word 修订组证明来源变化，保护目标独立前后文 | 已接受（工程实施） |

| [0009](0009-structural-word-revisions.md) | 用完整 Word 修订接入普通段落及表格行增删，扩展独立验证投影 | 已接受（工程实施） |

| [0010](0010-desktop-backend-bootstrap.md) | 桌面静态首页通过同源握手发现当前 Host，避免依赖 HTML 注入 | 已实施 |

## 记录规则

- 状态：待定、已接受、已否决、已取代。已取代记录必须链接后继。
- 编号递增，不复用。一个 ADR 聚焦一个重要决定，不为普通实现细节逐条建档。
- 记录背景、决定、后果和验证情况；备选方案按需记录。
- 改变决定时同步当前 product.md/architecture.md；更新实现进度时同步 status.md。
- 当前设计与历史记录冲突时先核对状态、替代关系及用户最新指示，不自行恢复旧方案。

- [ADR-0011 · 位置证据与预演选择](0011-position-evidence-and-selection.md)：来源→目标有序映射、章节路径、无脚本 iframe 复选框。
