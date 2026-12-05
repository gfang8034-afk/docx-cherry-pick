# 问题与经验

继承父目录 AGENTS.md 的既有经验。这里仅追加本项目新发现且已解决的问题：现象、原因、解决办法、验证证据。

以下记录本项目新发现并处理的问题。

## 2026-12-05：区分原Skill的修订定位与新插件的受限匹配

重新核查原template-update的SKILL.md、references/ab-merge.md、_cherry_pick.py及_ab_apply_revisions.py：原执行链确实使用Word.CompareDocuments(H,B)产生比较稿，再操作Revision.Range并Accept/Reject，位置对齐由Word承担；变化预演还包含A→H段落对齐。不能把新插件整段原文匹配/单节点修改的限制，说成原Skill没有迁移定位实现，也不能据此断言必须先自建完整OOXML映射引擎。当前插件没有等价接入原执行链，是不同且更保守的路线。原链仍需核查的是A→B所选变化与H→B修订的归属匹配、依赖分组与验证，文本子串筛选不等于可靠逐项映射。尚未决定或实施引擎切换。

## 2026-12-04：安装副本不应保存业务数据或强制初始化引擎

真正通过dsh plugin add安装后，旧默认数据路径落在pnpm安装副本内部；卸载/升级会让这一路径不稳定。现在使用已核验的Cordis Loader根baseUrl定位当前Profile，将数据置于Profile/data/docx-cherry-pick，显式WORD_CHERRY_PICK_HOME仍可覆盖。开发demo脚本继续显式指定原tmp/word-app，保留已有开发数据。真实tarball安装验证了生成、移除、重装后历史和下载指纹保留；旧开发版本的数据自动迁移尚未实现。

示例初始化改为WORD_CHERRY_PICK_SEED_EXAMPLE=1显式开启。正式安装默认空工作区，不因缺Python导致插件本身无法启动；需要处理文档时仍依赖引擎，这不等于已经打包Python运行时。安装测试故意指定不存在的Python，确认页面启动参数与空状态可读后才进入有引擎的虚构案例验收。

## 2026-12-04：宿主HTTP可访问不等于插件已激活

安装验收第一次看到HTTP 200就调用插件接口，插件尚在初始化，启动参数为空。检查改为等待本插件启动参数出现；卸载场景则等待宿主ready后确认参数消失。真实tarball全链路已通过，不能用刚开始监听的HTTP端口替代插件激活证据。

## 2026-12-04：DSH plugin的help也可能初始化Profile

本机rc.6执行`plugin --profile <name> --help`会先创建Profile，再把help转给pnpm，并非无副作用的命令帮助。核查时意外创建的空Profile已校验仅含初始三文件后精确移除。后续所有安装/CLI帮助实验先把DSH_HOME设到项目tmp下，避免修改用户正常Profile。当前发布核查未将help输出当成安装成功证据。

## 2026-12-04：首次推送前确认Git仓库边界和网络代理

项目原先位于另一个Git仓库内，直接git add可能提交上层业务资料。已在本产品根目录独立初始化Git，并核对show-toplevel指向当前目录；只显式暂存源码、文档、脚本、测试与canonical虚构案例。排除tmp、环境文件、缓存、依赖、ZIP和重复案例导出目录。Windows系统已有代理但Git未自动采用，直连GitHub超时；仅在本仓库.git/config设置现有本机代理，不写全局。隐私检查脚本不内置真实机构或用户名，额外禁词改用本地环境变量。

路径扫描应给Windows盘符正则加左边界，否则`[A-Za-z]:[\\/]`会把OOXML命名空间URL中的`http:/`末尾误判为盘符。现使用否定字母数字前缀后再检测盘符，保留真实绝对路径检查。

干净克隆核查发现：通用文本LF规则会把预演HTML原有CRLF改成LF，但内嵌JSON字符串仍含转义CRLF，导致build:ui --check失败。普通文本使用LF，参考HTML单独设为-text并重新暂存，保留原文件字节；DOCX也按二进制保存。不能仅凭原工作区检查通过推断克隆后也通过。

## 2026-12-04：独立段落XML核查使用一致的命名空间上下文

支持矩阵恢复所选段落文字后比较格式时，将深拷贝段落与仍挂在原文档树的段落直接做普通c14n，会因继承的未使用命名空间不同而误报结构变化。改用exclusive c14n排除无关声明，再核对run边界、属性与格式；整份正文仍作掩去所选段落后的结构比较，非正文部件仍逐字节核对。修正后8项真实Word结果通过检查，未放宽允许变化的业务范围。

## 2026-12-04：只按文字Diff会漏报纯格式与页眉变化

24项矩阵核查发现R14纯格式和R20页眉不会进入文字SequenceMatcher变化项；总覆盖提示不能代替具体未支持证据。现在对等文段落比较OOXML，变化时列为markup未支持块；对word/非正文部件按字节检查，变化时列出part提示，不伪称已识别页眉冲突或可迁移格式。前端适配part没有段落范围的情况，沿用原预演布局。回归已确认两类提示存在且不能作为可执行文字项；这是保守提示，非完整格式语义Diff。

## 2026-12-03：Word进程识别不能照搬其他Office应用

本机Word16.0的Application没有Hwnd，句柄属于Window；Documents.Add(Visible=False)又不会产生可取得的文档窗口。当前先读取既有窗口，空实例则建立空白探针文档，从Window.Hwnd获取PID；与启动前PID集合比对，确认是新进程后才配置Word和绑定Job。若复用了原有进程，只关闭本任务新增的空白探针，不Quit用户Word。pywin32的CreateJobObject使用空字符串作为无名Job，传None在本机报“None is not a valid string”。修正后真实两项迁移通过，结果与此前检查11页的结果指纹一致。启动到确认进程归属之间仍有窗口，不能宣称任意启动挂死都能安全回收。

## 2026-12-03：取消控制不应被任务串行锁阻塞

应用执行持有业务串行锁，如果取消也排入同一锁就无法中断。取消/状态查询走独立控制路径，元数据更新另设写入队列，避免并发写store.json.next；停止信号优先于迟到的成功响应。测试覆盖执行中取消、超时落盘、锁释放、失败重试以及强制结束worker/宿主退出后的专属Job清理。用户取消不能跨越已验证结果的发布边界，进入publishing后等待完成。

## 2026-12-03：分层不能只靠目录名判断

此前storage/workspace导入worker并编排执行，engine/word_worker同时包含领域算法和COM；从word_patch导入读取函数还会间接加载Tkinter。虽然主链路能跑，不能称为目标分层全部落地。本轮将编排移到core/service，领域处理移到core/cherry_pick，COM移到engine/word_com，OOXML读取提取到shared/docx_io；以无Tkinter/无COM导入检查和依赖边界检查防回归。旧word_patch保持原样，运行插件不再依赖它。

## 2026-12-03：DSH前缀路由注册不带尾斜杠

本机0.1.0-rc.6的webServer.match使用pathname.startsWith(prefix+'/')。注册`/word-cherry-pick/`会变成匹配双斜杠，API请求落入SPA并返回HTML，前端JSON解析失败。路由注册用不带尾斜杠的前缀；前端base和截取路径仍保留尾斜杠。应同时核对本机包源码和实际响应Content-Type，不能仅看官方新版本文档推断。

## 2026-12-03：差异对齐与表格序号依赖需分别校验

段落SequenceMatcher等长replace块也需检查来源行标签/上下文，不能仅按zip位置判定。案例中新增表格行后的22/23/24变动经核对是同一行真实顺延，不是对齐错位；但依赖未支持的行插入，不能把它当独立变化单独采用。当前入口除校验来源/目标行标签外，保守阻止表格首列纯数字修改。正文用最近章节标题作附加上下文，重复全文原文仍拒绝猜测。回归覆盖序号依赖、重复原文和目标行标签改变。

## 2026-12-03：本地Python进程协议显式使用UTF-8

本机Python3.12在PowerShell管道下可能默认GBK，真实Word验证已完成后，输出含☑的JSON仍会UnicodeEncodeError；Node写入UTF-8中文路径也可能被错误解码。worker入口显式设置stdin/stdout UTF-8，桥接进程设置PYTHONIOENCODING，试运行脚本同样设置stdout。不能以最后打印失败误判文件迁移失败，应核查已写出的result.json；随后重跑验证完整退出状态。

## 2026-12-03：用户要求直接复用时不要再次仿制

即使抄了CSS数值，React重写仍会引入宿主样式、行高、布局和多余控件，不能称为直接使用原HTML。此处改为提取原HTML模板并在iframe中渲染，原style逐字节核对；只替换数据与交互脚本。选择回传时不重建srcDoc，避免丢失滚动和筛选状态；sandbox不开放同源能力，父页只接收来自当前iframe的有效改动ID与决策。

## 2026-12-03：复用HTML必须先核对用户指定的成品

此前仅看同名生成脚本并移植“红绿/章节/理由”概念，做出了较宽松的新表格，用户指出不符合原格式。应先读取用户指定HTML的实际CSS与DOM结构，再逐项核对页头、筛选、列宽、分组、字号、留白与滚动方式。此次按指定成品恢复15%章节栏与紧凑分组块；只复用展示结构，不复制私有业务内容到Demo。

## 2026-12-03：预演返回时重置滚动位置

同一可滚动main中切换预演/首页会继承旧scrollTop，导致返回后顶部来源和目标被截掉。页面切换时通过React ref将main.scrollTop重置为0；不能只检查DOM存在就认定首屏信息可见。本轮已补此处理，并以浏览器截图确认返回后顶部标题和选择器可见；另实机验证更换目标会清除旧确认。

## 2026-12-01：旧版DSH的前端模块发现依赖package.json导出

本机0.1.0-rc.6的client-modules按启用entry包名解析package.json；直接挂载文件URL或未导出./package.json时，宿主可启动但前端入口不出现。改为隔离profile/node_modules中的本地开发链接、按包名挂载并导出./package.json后，浏览器实际出现Word Cherry-pick入口。overlay相对路径在此版本按profile解析，不能套用新版文档。原凭据格式与此旧版不兼容，采用项目隔离DSH_HOME而不改用户凭据。

## 2026-12-01：只追加取代声明仍会污染当前规格

将三版任务改为受管Diff后，仅追加新模型，旧F01仍写“选择三版”，用户再次读到矛盾。已原地更新当前输入、功能表与架构数据流；历史理由交由ADR-0004记录。当前规范不能同时保留两套冲突流程并要求读者自行判断。

## 2026-12-01：嵌套表格默认宽度超出外层单元格

新案例中内表沿用默认网格宽度，Word预览显示右边框越过外层。固定内表列宽和单元格宽度，使总宽小于外层可用宽，再重建并渲染。不能只设置外层表格列宽就假定嵌套表格自动适配。

## 2026-12-01：预览依赖必须等待导出完成

后台Word导出尚未结束时开始栅格化，PDF可能报压缩流或xref错误。等待导出进程完成再重新渲染；当前runtime缺少pdftotext.exe，不假定Poppler全部工具齐全，页数以实际导出PNG核对。

## 2026-12-01：bundled 文档运行时不包含 LibreOffice

render_docx.py 报 soffice.exe not found on PATH；检查本次 runtime 的 native 目录也未找到 soffice.exe。不是仅调整 TEMP 就能解决。此案例改用本机 Word 只读打开并 ExportAsFixedFormat 导出预览，不回写源文件；以 PDF 渲染检查版面，并在交付中说明替代验证方式。bundled Python 同时不含 win32com，使用 PowerShell COM 完成导出。不能声称标准 LibreOffice 渲染成功。
