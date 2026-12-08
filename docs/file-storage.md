# 文件导入、存储与执行架构

更新于 2026-12-08。依据 client.js、routes.mjs、core/service.mjs、storage/workspace.mjs、engine/bridge.mjs 和 word_worker.py。这里记录当前实现及局限。

## 导入流程

```mermaid
sequenceDiagram
  actor U as 用户
  participant UI as 现有 DSH 内插件界面
  participant API as 同一 DSH 的本地接口
  participant S as WordService
  participant R as Workspace
  participant P as Python 校验进程
  U->>UI: 选择 DOCX
  UI->>UI: 验证后缀、大小并读取字节
  UI->>API: POST import，文件名及 Base64
  API->>S: 导入请求
  S->>R: 保存临时 UUID 快照
  S->>P: 读取 ZIP/OOXML，检查修订及 SHA-256
  alt 校验及保存成功
    P-->>S: 文件指纹
    S->>R: 原子更新版本索引
    S-->>UI: 新版本 ID
    UI->>API: 刷新版本列表
    UI-->>U: 显示已导入并选择版本
  else 失败
    S->>R: 移除未提交快照并记录错误阶段
    S-->>UI: 错误码、阶段、追踪编号
    UI-->>U: 固定可见的失败提示
  end
```

界面到接口的数据流是本机 DSH 的同源请求，没有另起文档服务，也没有通过插件上传云端。导入校验会启动 Python 并使用 lxml，但不启动 Microsoft Word。Word 进程用于后续比较和修订执行。

当前仅接收非空、25MB 以内的 .docx。旧 .doc、无效/加密 DOCX 和含已有修订的文件可能被当前校验器拒绝。带修订文件拒绝发生在导入阶段，这是当前实现的限制。不能据此认为它们永远无法进入版本库，也不能替用户自动接受或删除修订。

## 数据目录

默认保存于当前 Profile 的 data/docx-cherry-pick。当前桌面用户通常是 DSH_HOME/profiles/desktop/data/docx-cherry-pick。自定义 DSH_HOME 或 WORD_CHERRY_PICK_HOME 会改变实际位置。

```text
数据目录/
  store.json                 版本、Diff、计划、历史和最近导入尝试
  versions/<UUID>.docx       已导入的字节快照及已发布的结果副本
  tasks/skill-*/             A/B 来源副本和 diff.json
    preview-*/               H 副本、Word 目标/来源基线、比较稿及修订证据
  tasks/apply-*/             执行副本、验证报告、修订决策及输出
```

用户原文件不改写。每次导入生成新 UUID，原文件名仅作为显示信息，磁盘文件名使用 UUID。保存 SHA-256 后，读取版本会复核指纹。这里的不可变是应用约束，文件系统没有设置只读或加密属性。

同一内容重复导入会产生不同版本 ID，目前不按内容去重。外部原文件继续编辑后不会自动同步，必须再次导入。导入版本的 parent 为空，执行结果的 parent 指向目标版本。没有 Git 的完整分支/提交/远端仓库机制。

Diff 绑定 A/B 快照，预演计划绑定 Diff、H 及文件指纹，Word 只处理任务副本。成功结果复制进 versions 并写入历史；失败不作为成功结果发布。store.json 通过临时文件再改名保存。业务变更在单个服务实例内互斥，忙时拒绝新的变更，跨进程并发与完整迁移尚未验收。

store.json 中的计划、Diff 和任务文件可能含文档文本片段，数据目录属于用户的本机私有资料，不能作为公开调试附件上传。仅卸载插件会保留数据。tasks 中有仍被 Diff 和计划引用的持久资料，当前不能把整个目录当作可随意清空的缓存。任务保留、配额、清理、加密、备份和完整回退功能尚未完成。

## 本轮导入反馈修复

界面新增选择、读取、上传校验、成功和失败状态，失败后滚动至提示。文件选择框在处理完成后才清空。文件已保存但刷新失败会明确区分，避免误导重复导入。接口错误保留 code、stage、requestId。缺失 Python 或解析依赖时有明确提示。

store.json 的 imports 保存最近 50 次尝试的最新状态。记录追踪 ID、阶段、错误码、时间及版本 ID，不写原始文件名或正文。日志写入失败不应把已完成导入反转成失败，清理失败也不会覆盖原始错误。主机突然退出仍可能留下未提交文件，需要后续恢复及清理能力。

## 故障证据与连接修复

检查时，默认 desktop 库有 0 个版本和 0 个 DOCX 快照，安装前端与源码一致。用户确认文件选择窗口出现，选中后无反馈。随后用户提供首页和导入均提示缺少连接的错误。已从桌面启动代码确认静态首页不经过 Web HTML 注入，导致连接全局不存在，请求尚未到达导入后端。现改为主动 bootstrap，见 ADR-0010。这个连接原因已确认，原用户文件通过连接后的实际解析仍未重放。

导入反馈第一轮 32 项 Node 检查通过，覆盖导入新增用例及既有回归，未操作主桌面环境。模块测试覆盖读取失败、服务端失败、成功、刷新失败、取消、清理失败及原错误保留。前端测试使用执行实际组件事件的轻量 React/DOM 桩，不代表现有桌面窗口的实际点击验收。
