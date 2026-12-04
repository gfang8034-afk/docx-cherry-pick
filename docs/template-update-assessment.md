# template-update 复用评估

日期：2026-12-01。状态：源码静态核查完成，以下首版选择为建议，未获用户确认，未运行 Word。

2026-12-03更新：已新增受限本地worker并真实运行Word，见engine-prototype.md。复用现有读取/指纹代码与Compare/修订验证方法；不直接调用旧cherry_pick函数的子串Accept循环。下面保留最初静态评估背景，当前实现范围和验证以新文档为准。

## 核查材料

源目录：../.claude/skills/template-update/。读取 README.md、scripts/_cherry_pick.py、references/ab-merge.md，并检索 _ab_apply_revisions.py 与 references/pitfalls.md。

## 已有证据

- Python + pywin32 调用 Word COM：CompareDocuments 生成比较结果，对 Revisions 执行 Accept/Reject，SaveAs2 保存。lxml + ZIP 读取 document.xml 做文本分析。
- _cherry_pick.py 提取正文段落与顶层表格的行文本，按单元格文本拼接；不具备完整表格结构语义。
- diff 归一化去掉空白，不能作为格式/空白变化的完整比较。
- 审阅为 HTML + JSON 文件，不依赖 Better Sidebar，也没有证明已有交互式决策回写。
- README 明确无自动测试，文本比较不覆盖全部文档区域及格式。历史计数只说明特定案例，不能泛化成产品支持保证。
- cherry_pick 使用短文本子串接受修订，重复文本可能误匹配；替换的删除与插入未建立原子变更关系。循环最多八轮，异常部分吞掉，保存前未强制断言无残留修订。
- cherry_pick 使用 EnsureDispatch 且最终 Quit；另一个执行脚本尝试 DispatchEx。产品不能无条件复用或关闭用户已有 Word 实例，更不能全局杀所有 WINWORD。

## 建议首版范围（待确认）

普通模式：同源三份 .docx，正文与结构不变的普通表格中的文本修改。正文整段增删作为后续样本验证项目，不提前承诺自动应用。重复定位、目标独立修改、复杂结构均进入冲突/不支持项。

模板模式：先保护占位符、提示和变量编号；CSV ref_value 自动修改、绑定、去重、related_id 暂不进入通用 cherry-pick 首版。

不承诺纯格式变化、表格行列增删/合并拆分、图片、域、文本框、页眉页脚、脚注、复杂控件和已有未处理修订的自动迁移。未支持区域必须显式报告，不能用“全文无差异”掩盖覆盖缺口。

## 建议桥接与界面（待确认）

DSH 插件 Node/TypeScript 侧以进程参数启动本地 Python worker，通过 stdin/stdout JSON 消息交换；stderr 输出日志。worker 使用 pywin32 调用独立 Word 实例。无需远程服务或单独 HTTP server。

开发阶段复用 Python 依赖；发布阶段评估将 worker 与 Python 运行时打包成 Windows 可执行文件。安装、杀毒误报、体积和 Word 兼容性尚未验证，不声称已能免配置安装。

核心和 worker 不依赖 Better Sidebar；首版审阅入口优先验证 DSH 原生扩展能力，可先复用 HTML 报告验证体验。Better Sidebar 仅为可选适配，不作为必装项的建议。页面与插件之间决策传递尚需设计。

## 产品化前需修正

以位置、上下文和版本前置条件绑定变更；删除/插入成对提交；失败显式返回。输出前检查残留修订和占位符多重集。独立任务目录、超时与进程归属追踪，只清理本任务资源。CLI 参数替代项目默认路径；分析与应用分离。
