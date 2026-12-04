# 本机任务生命周期

更新：2026-12-03。适用于当前Windows、DSH Web和本机Word验证环境，不代表完整发布验收。

## 已实现行为

应用计划状态为ready → running → completed；异常进入failed、cancelled或timed_out。取消先进入cancelling，等待worker退出后才落到cancelled。重开仓库将遗留running/cancelling标为interrupted，不自动续跑。失败、中断、取消、超时允许从原快照重新验证执行，completed拒绝重放。

core/WordService维护任务控制器。执行串行，取消与查询不等待执行锁，元数据单独排队原子写入。任务进入publishing后拒绝取消，卸载也等待这次已验证结果发布完成，避免把已提交结果误称取消。重试清除旧错误和结束时间。

本机worker协议为JSON Lines，阶段事件与最终响应分别解析。默认单次worker调用120秒超时，宿主环境变量WORD_TASK_TIMEOUT_MS可调整；停止时写入取消标记，允许3秒协作退出，随后结束本任务worker。取消或超时优先于迟到成功，不登记新版本、历史或下载入口。临时目录可能留下候选/验证中间件，不是已发布结果。

Web接口共用原有本机令牌、Host和Origin检查，前缀为/word-cherry-pick/：

| 方法与路径 | 用途 |
| --- | --- |
| GET tasks | 状态列表，不返回全文分析 |
| GET tasks/计划ID | 状态、阶段、错误、清理结论、结果引用 |
| POST cancel，JSON为planId | 请求停止；返回cancelling不等于已退出，应继续查询 |

阶段包括preparing、starting、aligning、building_candidate、candidate_verified、word_starting、word_owned、comparing、verifying、rendering、word_verified、publishing。当前是查询接口，未做SSE/WebSocket推送，已确认页面还未增加取消按钮。关闭面板不取消，插件卸载触发service.close停止活动应用任务。导入/Diff/分析有worker超时，尚无同等任务取消接口。

## Word进程归属

DispatchEx后从Window.Hwnd取得PID，拒绝控制启动前已存在的PID。空实例用空白探针文档取得窗口；复用原有进程时只关闭新增探针，不Quit用户实例。确认新PID后，将精确进程句柄放入worker独占的无名Windows Job，启用KILL_ON_JOB_CLOSE。

正常退出先Quit本任务Word、关闭Job；worker被强制结束时操作系统关闭Job句柄并结束绑定进程。worker另持有宿主同步句柄，宿主退出时监视线程结束worker，继而关闭Job。没有按进程名批量结束Word，也不扫描关闭用户文档。

启动到取得PID并绑定Job之间仍有窗口；若卡在此阶段，只能停止worker，无法安全确认/回收可能启动的Word，不猜测PID。cleanup=unconfirmed_startup据此解释；owned_job_closed表示持有Job随worker关闭；released表示Word适配完成清理路径；no_word_started表示未观察到启动事件。这些是执行证据，不是所有Office版本上的保证。

## 验证与复现

- npm.cmd run test:local：20项Node检查，含协议、超时、迟到成功、执行中取消、锁释放、重试、接口鉴权。
- Python原8项引擎/架构回归继续通过。
- Windows隔离测试仅创建一次性Python子进程代替Word，验证强制结束worker、宿主死亡后Job中子进程退出。
- node scripts/run-plugin-smoke.mjs：真实Word迁移两项，输出与已检查11页结果指纹一致，完成计划拒绝重放。
- node scripts/run-cancellation-smoke.mjs：以上一命令的虚构快照新建计划，Word归属确认后取消；验证cancelled、无新增历史、输入未变、专属Word PID退出。证据tmp/plugin-smoke/cancellation.json。
- node scripts/run-task-api-smoke.mjs：隔离DSH启动后，使用已有虚构案例分析新计划，经真实宿主查询ready、取消、查询cancelled，验证无令牌访问被拒绝。证据tmp/plugin-smoke/task-api.json。

未完成：启动窗口挂死回收、实际COM永久阻塞的Office故障注入、多Word版本兼容、强制断电后的事务恢复、用户端取消/进度反馈和完整卸载验收。模拟子进程测试不等同于覆盖所有Word异常。

## 依据

- [Windows Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)：Job归属与KILL_ON_JOB_CLOSE。
- [AssignProcessToJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject)：句柄权限、嵌套Job与失败条件。
- [Word Window.Hwnd](https://learn.microsoft.com/en-us/office/vba/api/word.window.hwnd)：句柄属于Window。
