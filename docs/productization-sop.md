# 插件产品化工作流程

状态：用户已认可开发顺序；2026-12-01整理。不是某一家发布的统一标准，也不代表已安装外部开发框架。

## 来源与项目取舍

- Design Council Double Diamond：定义问题、发展原型和迭代交付的参考。用户已长期使用现有Skill，不重新要求完成全面需求发现。
  https://www.designcouncil.org.uk/resources/framework-for-innovation
- GitHub Spec Kit：规格→计划→任务→实现，适合作为AI开发文档与任务衔接的参考。它是工具包，不是DSH插件规范；本项目尚未安装或完整采用。
  https://github.com/github/spec-kit
  https://github.github.com/spec-kit/workflows/overview.html
- Anthropic Building effective agents：采用简单可组合方案，避免无必要的Agent复杂度。不能把它说成规定了本项目五步流程。
  https://www.anthropic.com/research/building-effective-agents

## 当前五步

| 阶段 | 具体产物 | 完成条件 |
| --- | --- | --- |
| 1 首版功能定义 | product.md中的输入输出、状态、用户操作、支持范围与异常规则 | 每项可用具体例子验收；未知项明确标待定 |
| 2 交互原型 | 导入、审阅、冲突和结果的可操作原型 | 用户能完成一条任务，并看懂未应用/失败状态 |
| 3 核心接口与插件骨架 | 分析/计划/应用/验证数据契约与最小DSH Bundle | 可安装加载，工具和页面连通；依赖与Word桥接经验证 |
| 4 完整流程实现 | 本机Word接入、选择保存、执行与结果检查 | 一次完整迁移不依靠修改源码或手工补文件 |
| 5 回归与发布 | 案例结果、安装验证、README、兼容范围、包 | 干净任务目录完成安装使用；失败可诊断；产物检查通过 |

按顺序推进，可因技术证据返回调整原型或范围；不要求每个实现细节都经用户批准。实际宿主加载与Word桥接等高风险技术可在原型期先做小验证，不拖到全部界面完成。

## 首版拟定功能

选择A/B/H → 检查输入 → 分析A→B并映射H → 逐项采用/跳过与冲突裁决 → 生成应用计划 → 校验输入版本 → 生成新Word → 展示成功/失败/未应用项。

该单次三版组织已由ADR-0004取代：两版生成并维护Diff；之后独立选择Diff与目标Word执行Cherry-pick。开发阶段顺序不变，新增版本库、Diff库与应用记录的规格和原型。

范围聚焦cherry-pick；不扩展为提交分支、多人协作或特定模板字段管理。细节仍需第一阶段定义，流程认可不等于所有异常策略已确认。

## 证据与维护

当前基线暂用equipment-procurement-v2三版本与24项预期；复杂案例不意味着已支持全部结构。源脚本、Word接口和安装流程按实际验证记录。需求写product.md，架构写architecture.md，重要取舍用ADR，进度写status.md，不复制完整聊天。

现有Skills分别服务于文档制作、界面原型和Skill编写，未发现当前已提供一份能直接完成本项目DSH插件产品化的端到端Skill。先执行此SOP，后续如需可将经过验证的步骤封装成项目级Skill；当前不自动创建或安装。
