# DSH Web与真实Word接通

日期：2026-12-03。验证宿主：本机DSH 0.1.0-rc.6 Web，端口3091。不是Electron/Desktop通信适配，也不代表已验证其他版本。

架构更新：宿主路由现在调用core/WordService，应用服务注入storage/Workspace与engine/wordTask；存储不编排Word。analyze额外返回持久planId，apply必须带同一planId，绑定Diff/目标/可采用项，完成计划不能重放。UI只增加该内部协议字段，视觉设计不变。详细边界见architecture.md与ADR-0006。

## 当前实际链路

插件通过`inject=['webServer']`取得现有DSH Web服务，用`register({kind:'prefix',path,handler})`注册本地接口，`tapIndex`提供页面启动参数；没有创建第二个HTTP服务器，也不要求用户部署远程服务。接口实现依据本机已安装包的README与lib/index.js核验；[官方说明](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages/host/webserver)的新版本已演进，不能把新接口套到rc.6。

`src/ui/client.js` → 宿主`/word-cherry-pick/*`接口 → `src/core/service.mjs`编排 → storage受管ID / engine本地Python进程 → Word验证 → 受管结果 → 浏览器下载DOCX。

HTML预演仍直接使用`src/ui/preview-template.html`及原CSS。原固定六项示例、localStorage版本/Diff/历史与HTML结果说明下载已退出当前运行链路。内置虚构A/B/H是实际DOCX快照，Diff由程序读取生成，不是手填条目。

## 文件与接口

- 安装版默认数据目录为当前Profile/data/docx-cherry-pick，开发run-demo显式保留tmp/word-app；WORD_CHERRY_PICK_HOME可覆盖。store.json保存版本/Diff/历史，versions/<id>.docx保存快照，tasks保存来源与验证产物。默认安装不自动导入示例；开发入口显式开启。
- 页面导入使用浏览器文件选择器，将DOCX传给同机DSH进程；不传云端、不调用模型。当前上限25MB，校验DOCX与已有修订；导入失败不登记版本。
- `state`读取当前状态；`import`导入；`diff`比较两版；`analyze`对目标分析；`apply`按改动ID与目标指纹执行；`rename`改版本显示名；`download/<历史ID>`下载已验证Word。
- 前端只提交受管版本/Diff ID，不通过接口传任意磁盘执行路径。操作前校验版本指纹，下载前再次校验结果指纹，防止损坏/变化的结果被冒充已验证文件。
- 当前限定本机请求，检查loopback来源、Host、Origin和页面启动令牌，不开放跨域。这里只对当前Web宿主验证，不宣称通用远程部署能力。
- 修改操作串行；任务查询/取消不受执行锁阻塞。新增GET tasks、GET tasks/计划ID及POST cancel（planId），共用本机访问校验。worker默认120秒超时，停止后3秒宽限，迟到成功不发布。具体进程归属和边界见task-lifecycle.md。当前页面未增加取消控件/进度推送，关闭面板不取消本机任务。

## 实机验证

1. 页面载入实际修改集及H，未选目标时显示明确原因并禁用预演。
2. 打开真实预演，看到17项文字变化和5组未支持结构块；保留原HTML模板。
3. 只保留份数和采样间隔两项，点击“确认并生成Word”；本机Word生成并验证成功。
4. 点击“下载Word（.docx）”，实际保存文件。下载字节与受管结果一致，且与此前已渲染检查11页的两项结果完全一致；原H指纹未变。
5. 用浏览器文件选择器导入虚构H，目标选择器自动切换到该真实快照。
6. 重启隔离DSH并刷新页面，导入文件、原Diff与结果历史保留；从导入H与已生成结果在页面新建Diff，得到实际2项文字变化/0组结构变化。
7. 从重启后的应用历史打开结果，再次下载DOCX，文件指纹仍与验证快照一致。

自动检查：`npm.cmd run test:local`当前20项覆盖接口/存储/架构/计划、取消/超时/迟到成功、Job及父进程退出；Python8项覆盖引擎回归与核心导入。`npm.cmd run check`核对内嵌模板与语法。架构拆分后又经实际DSH接口完成planId分析→两项执行→DOCX下载；任务监督改动后应用服务真实迁移仍与已检查结果一致，真实Word取消验证输入不变且无结果发布。

## 运行与剩余边界

```powershell
node scripts/run-demo.mjs
```

访问`http://127.0.0.1:3091/`，点侧栏Word Cherry-pick（收起时W）。若DSH要求模型Key，选稍后配置即可，插件不需要模型。首次空工作区导入虚构资料并生成Diff；后续保留已有文件和记录，不重新重置。

正式支持边界仍以engine-prototype.md为准。尚未完成Desktop通信、完整24项支持、用户端取消反馈、完整崩溃恢复、COM启动归属确认前的挂死回收、Python依赖打包与干净机器安装。本机Python/pywin32/lxml/Word仍需已有环境，当前不是可发布版本。
