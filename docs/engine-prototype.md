# 本地Word入口验证

日期：2026-12-03。状态：本地CLI与Node子进程桥接已验证，并已连接DSH Web页面。宿主接通范围与验证见web-integration.md；以下侧重引擎本身。

模块化更新：领域函数位于src/core/cherry_pick.py，COM验证位于src/engine/word_com.py，JSON入口仍为word_worker.py；读取工具提取到src/shared/docx_io.py。Node应用编排位于core/service.mjs，通过注入仓库和worker接口工作，预演/执行契约见shared/contracts.mjs；运行插件不再导入word_patch或Tkinter。当前以architecture.md与ADR-0006为准。

## 原有执行链与复用边界

template-update现有流程为`diff_blocks(A,B)`提取文字差异 → `CompareDocuments(H,B)`生成全部修订 → 按变化预演/来源a、b文本的子串判断Accept/Reject → SaveAs2。特定模板还包含变量/提示词保护，不属于通用产品前提。

当前将仓库`word_patch.py`的`read_doc`与`digest`方法提取为独立shared/docx_io模块，沿用已有difflib分析、OOXML局部修改、Word Compare/接受修订/保存校验的技术路径。**没有直接调用原`cherry_pick()`函数**：原函数缺少逐项选择接口，按至少两字子串匹配会漏单字替换，亦有重复文字误匹配、异常吞掉与实例归属问题。原Skill和word_patch.py均未修改。

当前采用受限候选方式：在H副本中构建只含所选修改的候选；Word比较H副本与候选，接受全部修订并另存验证稿，核对文字与零残留修订。发布的是候选的原始OOXML包，以确保未选部件字节不变；不是将整份B覆盖H，也不是将Word规范化后的验证稿作为最终结果。

## 入口与协议

- Python入口：`src/engine/word_worker.py`。单次请求、单次JSON响应；失败退出码非零。
- Node桥接：`src/engine/bridge.mjs`导出`wordTask(request)`，使用本地子进程stdin/stdout，不起HTTP服务。`WORD_PYTHON`可指定已安装依赖的Python路径。
- CLI：`node scripts/word-task.mjs request.json`。
- `diff`请求：`base`、`revised`、`workspace`；保存A/B快照、指纹、改动ID及`diff.json`。
- `analyze`请求：`diff`、`target`；返回目标指纹与可应用/已包含/冲突/无法定位/不支持项及覆盖范围。
- `apply`请求：`diff`、`target`、`adopt`（改动ID数组）、`target_sha256`、`workspace`；重新校验，在独立目录生成候选、Word验证稿、PDF、result.docx与结果记录。失败不发布result.docx。

Python协议显式UTF-8。路径由调用方提供，仅操作本机文件；JSON可能包含正文，不自动上传。

## 可重复验证

本机验证环境为Windows、Python3.12、lxml、pywin32、Microsoft Word16.0。使用系统Python是产品桥接验证所需（bundled Python没有win32com）；文档渲染检查使用bundled Poppler/Python。间接Tkinter依赖已经通过共享读取模块提取移除，并有独立核心导入检查。

```powershell
python scripts/run_word_smoke.py
python -X utf8 -m unittest discover -s tests -p test_word_worker.py -v
```

第一条命令使用现有虚构A/B/H，保存真实Diff，再只采用份数修改；自动断言只改一个段落、未选文字及输入文件指纹不变。生成`tmp/word-smoke/latest-result.json`及可用于Node CLI的`analyze-request.json`、`apply-request.json`。后续可执行：

```powershell
node scripts/word-task.mjs tmp/word-smoke/analyze-request.json
node scripts/word-task.mjs tmp/word-smoke/apply-request.json
```

本轮还实际通过Node桥接执行一项表格份数与一项正文采样间隔修改，Word产生4条修订，接受后与候选文字一致。证据位于`tmp/word-smoke/bridge-result.json`；11页PDF已全部渲染检查，另核对第2/3页所选文字与加粗/下划线。未选正文结构通过掩去所选段落后的XML canonical比较，非正文包部件逐字节检查不变。

7项自动检查覆盖已有修订、重复原文、行标签变化、来源快照变化、过期目标/错误选择、Word失败不发布，以及依赖行增删的表格首列序号不单独迁移。它们不等于24项产品案例全量验收。

## 当前限制与下一步

仅分析document.xml段落文字。支持候选必须原文全文唯一、章节/行标签上下文一致、修改落在单个文字run；目标改动时不猜测覆盖。段落增删、格式差异、复杂控件、嵌套表格、表格行列变化和相关序号依赖暂不执行。页眉页脚等未分析区域明确披露；未选择区域保留不等于已支持其迁移。

当前可在唯一行标签证据下报告目标冲突，但不提供强制覆盖冲突。部分结构变化按不支持块报告，尚无完整依赖图。结果状态为verified_partial_scope，不表示全文变化均已迁移。

已接入DSH Web现有路由与界面，提供快照/持久Diff/结果历史及DOCX下载。后端取消/状态查询/worker超时及已绑定Job的Word清理已验证，见task-lifecycle.md。尚待用户端进度/取消反馈、完整崩溃恢复、COM启动归属确认前的挂死回收、Desktop适配和安装打包。当前不声称可发布；其他DSH版本接口需重新核验。

Word API依据：[CompareDocuments](https://learn.microsoft.com/en-us/office/vba/api/word.application.comparedocuments)、[AcceptAllRevisions](https://learn.microsoft.com/en-us/office/vba/api/word.document.acceptallrevisions)。
