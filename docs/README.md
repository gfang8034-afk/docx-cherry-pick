# 工程上下文索引

2026-12-08 · 已补通用来源→目标的有序位置证据、真实章节/表格路径及预演复选框；执行仍由 Word 修订完成。旧 Diff 请重新生成。实现、验证和限制见 [ADR-0011](decisions/0011-position-evidence-and-selection.md)。当前桌面点击待使用者验收。

2026-12-08 · 首页与导入连接失败已定位为桌面静态首页未执行 Web HTML 注入，现改为主动发现当前 Host 连接。见 [ADR-0010](decisions/0010-desktop-backend-bootstrap.md)。未改动用户主环境，原用户文件待重放。

2026-12-08 · 文件导入无反馈已补状态和错误追踪，原故障原因仍待复现。文件维护流程及目录见 [文件存储与导入架构](file-storage.md)。

P1 第三轮已接入单个普通段落与表格行增删，采购 v2 的 13 项、23 条修订通过。见 [ADR-0009](decisions/0009-structural-word-revisions.md)和[原 Skill 能力差异](skill-capability-gap.md)。安装入口以项目 README 为准，最新点击验收由使用者执行。

2026-12-07 · [P1 第一轮正确性验证](p1-correctness.md)已增加独立目标基线和格式/资源保护。部分复杂修改仍会阻止，详见记录。

[仓库信息检查](privacy-audit.md)记录当前清理与历史残留状态。

本目录保存项目可持续维护的上下文，不替代源码与测试。当前设计、历史决策、实现状态分别维护。

**2026-12-07** [Skill 核心接入与验证](skill-integration.md) · [P0/P1/P2 待办](todo.md) · [当前状态](status.md)。旧候选引擎文档与矩阵仅供历史对照。

已认可的开发顺序及来源见 [插件产品化SOP](productization-sop.md)。

UI阶段已确认后的下一步见 [实施计划](implementation-plan.md)：先验证最小真实Word迁移，再接通当前界面。

已验证的本地Word入口、复用边界、运行命令与限制见 [引擎验证](engine-prototype.md)。

当前DSH页面与真实Word已接通，运行方法、接口和验证范围见 [Web接通说明](web-integration.md)。

架构是否已落地、实际模块文件、依赖图与未完成项统一见 [当前架构](architecture.md)；落实记录见[ADR-0006](decisions/0006-core-boundaries-and-plans.md)。

取消、超时、阶段查询、Word进程归属与尚未解决的启动窗口边界见[任务生命周期](task-lifecycle.md)。

24项虚构案例的真实Word执行、保护核查与未支持项见[支持矩阵](support-matrix.md)，可用`node scripts/run-support-matrix.mjs`复现。

DSH插件命令安装这一交付约束、当前架构对照与市场发布阻塞见[发布差距](release-readiness.md)。

真实DSH tarball/Git来源安装、启动、移除重装及数据保留的证据见[安装验收](installation-validation.md)。

已确认决定与状态见 [决策索引](decisions/README.md)。

首版支持范围、Python/Word 桥接与界面依赖的源码依据及待确认建议见 [template-update 复用评估](template-update-assessment.md)。

真实性案例的调研、篇幅和隐私边界见 [案例设计调研](case-design-research.md)；当前测试资料见 [v2案例说明](../examples/equipment-procurement-v2/README.md)。

| 文档 | 内容 | 更新时机 |
| --- | --- | --- |
| product.md | 当前产品范围与验收方向 | 需求确定或变化 |
| architecture.md | 当前目录和模块边界 | 架构确定或变化 |
| decisions/ | 重要决定的背景、结果、后果与状态 | 接受、否决或取代决定 |
| status.md | 已有实现、下一步、待定事项 | 完成阶段任务 |
| pitfalls.md | 已解决的问题与经验 | 解决问题后立即更新 |

后续按需增加 development.md（开发与验证命令）、release.md（构建发布和兼容矩阵）、troubleshooting.md（用户排错）；不提前编造未验证命令。

## 依据与适用范围

- Anthropic 工程上下文建议：维护精炼且按需读取的信息，而不是无限堆叠聊天历史。https://www.anthropic.com/research/effective-context-engineering-for-ai-agents
- Claude Code 项目指令与记忆说明：https://code.claude.com/docs/en/memory
- ADR 方法：一条重要决定一份短记录，被替代的记录保留并标明后继。https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- DSH Bundle 打包规范：https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/publish.md

这是本项目综合采用的轻量约定，不是 Anthropic 强制要求的插件文档标准。
