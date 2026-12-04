"""Synthetic procurement fixture v2. All narrative is newly authored."""
from pathlib import Path
import json, zipfile, hashlib
from lxml import etree
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml.ns import qn
from build_fictional_case import el,checkbox

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'examples'/'equipment-procurement-v2'
OUT.mkdir(parents=True,exist_ok=True)
CASES=[]

def make(v):
    b=v=='B';h=v=='H'; d=Document();sec=d.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=sec.bottom_margin=Cm(1.8);sec.left_margin=sec.right_margin=Cm(2)
    for name,size in [('Normal',10.5),('Title',19),('Heading 1',15),('Heading 2',12)]:
        st=d.styles[name];st.font.name='Times New Roman';st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体');st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
        st.paragraph_format.space_after=Pt(5);st.paragraph_format.line_spacing=1.12
    d.styles['Title'].element.get_or_add_pPr().append(el('w:pBdr'))
    sec.header.paragraphs[0].text='澄岚实验中心  环境可靠性设备采购'+('  受控母版' if h else ('  技术修订稿' if b else ''))
    sec.header.paragraphs[0].runs[0].font.size=Pt(9)
    ft=sec.footer.paragraphs[0];ft.alignment=1;ft.add_run('CL-DEMO-2027-008  纯虚构演示资料  第 ')
    field=el('w:fldSimple');field.set(qn('w:instr'),'PAGE');r=el('w:r');t=el('w:t');t.text='1';r.append(t);field.append(r);ft._p.append(field);ft.add_run(' 页')
    def p(text):return d.add_paragraph(text)
    def head(text,new=False):
        if new:d.add_page_break()
        d.add_heading(text,1)
    def sub(text):d.add_heading(text,2)
    def tbl(rows,widths=None):
        t=d.add_table(rows=0,cols=len(rows[0]));t.style='Table Grid';t.autofit=False
        if widths:
            for col,w in zip(t.columns,widths):col.width=Cm(w)
        for k,row in enumerate(rows):
            cs=t.add_row().cells
            for j,(c,txt) in enumerate(zip(cs,row)):
                c.text=str(txt)
                if widths:c.width=Cm(widths[j])
                for par in c.paragraphs:
                    par.paragraph_format.space_after=Pt(3);par.paragraph_format.space_before=Pt(3)
                    for run in par.runs:run.font.size=Pt(10);run.bold=k==0
            # Keep each row whole; permit long tables to flow between rows.
            t.rows[-1]._tr.get_or_add_trPr().append(el('w:cantSplit'))
        t.rows[0]._tr.get_or_add_trPr().append(el('w:tblHeader'))
        return t
    def numbered(text):
        x=p(text);np=el('w:numPr');np.append(el('w:ilvl',0));np.append(el('w:numId',5));x._p.get_or_add_pPr().append(np)

    d.add_heading('环境可靠性试验设备采购文件',0)
    p('项目编号：CL-DEMO-2027-008')
    p('采购人：澄岚实验中心（虚构机构）')
    p('本文件为完全虚构的产品演示资料，不对应任何真实采购活动，不可用作实际采购或合同依据。')
    head('第一章  采购邀请与项目概况')
    p('澄岚实验中心拟建设小型环境可靠性试验单元，用于模拟温湿度变化对通用电子组件和非危险材料的影响。本次采购包括试验箱、采集终端、软件许可及配套安装服务，形成可追溯的试验记录流程。')
    p('本项目采用一个采购包，供应商应对整个采购包报价。报价应覆盖设备、标准附件、包装运输、安装调试、培训和保修服务；不得将完成基本功能所需部件列为未报价的选配项。')
    sub('1.1 采购范围与预算')
    tbl([['序号','采购内容','数量','范围说明'],['1','可编程温湿度试验箱','2台','含样品架、引线孔和安全联锁'],['2','独立数据采集终端','1套','含传感器、连接线和操作软件'],['3','安装、培训及交付资料','1项','含到货检查、现场调试和验收配合']],[1.2,5.2,1.8,8.8])
    p('演示预算总额为人民币96万元，最高响应总价不得超过该金额。所有金额仅为虚构案例数据，不用于价格判断。')
    sub('1.2 时间与沟通安排')
    p('采购文件获取期为2027年3月2日至3月8日；问题集中提交截止日为3月10日。响应文件递交截止时间为2027年3月18日10时，澄清说明将在截止前统一发送。')
    p('收货地点：澄岚市虚构园区研发楼一层试验室。到货前应与采购人确认卸货通道、门洞尺寸及室内摆放位置。')
    p('投标有效期为90天。有效期内供应商应保持报价、配置和服务承诺不变；确需延长时，双方应书面确认。')

    head('第二章  供应商须知与前附表',True)
    tbl([['条款','事项','具体安排'],['2.1','文件份数','正本一份，副本'+('两份' if b else '三份')+'，另附可检索电子版一份'],['2.2','交货周期','合同生效后'+('75' if b else '60')+'个日历日内完成到货'],['2.3','投标保证金',('免收' if h else ('人民币2万元' if b else '人民币1万元'))],['2.4','联合体','☑ 接受  □ 不接受' if b else '□ 接受  ☑ 不接受'],['2.5','现场踏勘','自愿参加；未参加不影响响应资格'],['2.6','替代方案','不接受改变设备基本用途的替代方案'],['2.7','文件语言','中文；原厂资料可附外文并提供关键内容说明']],[1.2,3,12.8])
    sub('2.8 文件编制与澄清')
    p('供应商应逐项回应技术和商务要求。引用产品手册时，应注明章节和页码；仅填写“满足”而无法定位证明材料的，应按评审要求补充说明。所有偏离统一列入响应偏离表。')
    p('同一事项在多处出现时，供应商应保持响应一致。发现文字歧义或数量不一致，应在问题截止日前提交书面询问，不得通过自行解释降低交付范围。')
    p('采购人对文件作出修改时，应说明修改位置和生效范围。修改涉及技术条件或交付时间的，供应商应同步检查报价、配置清单和实施计划。')
    sub('2.9 响应文件组成')
    for text in ['响应函、授权文件与主体资格材料。','分项报价、技术参数响应表和偏离表。','供货安装计划、培训方案和售后承诺。'] :numbered(text)
    p('供应商自行承担准备和提交文件的费用。文件不得包含无关个人身份资料；演示签署区使用角色称谓，不填写真实姓名或联系方式。')
    if h:p('母版编制备注：本项目不设置投标保证金，相关表单中的保证金材料栏应同步删除。')

    head('第三章  技术规格与工作条件',True)
    p('试验对象为非易燃、非易爆、无腐蚀性释放的电子组件。供应商应说明设备适用边界，不得将材料相容性、承载条件或安全限制隐藏在未提交的附件中。以下指标为虚构验收目标，不代表特定品牌参数。')
    sub('3.1 场地及接口条件')
    tbl([['项目','条件','责任边界'],['环境条件','室温15～30 ℃，相对湿度不超过75%','采购人提供基本使用环境'],['电源','三相380 V，50 Hz；独立保护接地','供应商提供接线需求，采购人提供接入点'],['布置空间','单机周边预留维护通道','供应商在发货前确认维护净距'],['网络','有线局域网，默认离线运行','不得依赖公网激活才能完成基础试验']],[3,7,7])
    sub('3.2 温湿度试验箱')
    tbl([['编号','指标','要求','验证方式'],['T01','工作容积','不小于400 L','测量有效工作空间'],['T02','温度范围','-40～150 ℃','分段设点检查'],['T03','温度波动','不超过±0.5 ℃','稳定阶段连续记录'],['T04','湿度范围','20%～95% RH，适用温度区间说明','典型工况验证'],['T05','搁板承载','每层不少于20 kg','静载检查'],['T06','安全保护','超温、缺水、断电恢复和门状态提示','现场模拟验证']],[1.2,3.1,8,4.7])
    x=p('数据采集分辨率为');x.add_run('0.01 ℃').bold=True;x.add_run('，记录间隔可设为');x.add_run('5秒' if b else '10秒').underline=True;x.add_run('；原始测量值与显示值均应保留单位及时间信息。')
    p('设备正常工作时不得遮挡安全出口，外露运动部件应设置防护。报警信息应能够在操作界面查看，并记录发生时间、恢复时间和操作确认。')
    if b:p('增加技术要求：断电恢复后应先提示操作员核对试验状态，不得直接恢复加热输出。')

    head('第四章  软件、数据与配置管理',True)
    p('软件用于编排试验步骤、读取采集数据和导出记录。设备控制与数据查看应区分权限，普通操作员不能修改校准系数或删除已归档记录。账号不要求绑定个人手机号。')
    sub('4.1 模块与接口')
    t=tbl([['模块','配置项','要求'],['设备控制','通信接口','Ethernet与USB' if b else 'Ethernet'],['设备控制','协议说明','提供命令、状态码和错误码清单'],['数据记录','输出格式','CSV与PDF报告'],['数据记录','记录字段','试验编号、时间、通道、数值和单位'],['权限管理','角色','管理员、操作员和只读用户']],[3,4,10])
    t.cell(1,0).merge(t.cell(2,0)).text='设备控制';t.cell(3,0).merge(t.cell(4,0)).text='数据记录'
    if b:
        cs=t.add_row().cells
        for c,txt in zip(cs,['备份模块','自动备份','允许配置本地备份目录与保留周期']):c.text=txt
    sub('4.2 软件版本与交付包')
    t=tbl([['交付项','组成与版本'],['应用软件包',''],['使用许可','永久基础许可，不以年度订阅作为基础功能启用条件']],[4,13])
    nt=t.cell(1,1).add_table(rows=3,cols=2);nt.style='Table Grid';nt.autofit=False
    for column in nt.columns:column.width=Cm(6.2)
    for row in nt.rows:
        for cell in row.cells:cell.width=Cm(6.2)
    for row,vals in zip(nt.rows,[['组件','版本'],['采集客户端','2.0' if b else '1.0'],['离线报告工具','1.0']]):
        for c,txt in zip(row.cells,vals):c.text=txt
    p('每次交付应附版本清单，标明安装包、配置文件和操作手册的对应关系。升级不得改变历史数据的时间含义、单位或通道编号；发生不兼容变化时应提供转换说明。')
    p('数据保留期限不少于'+('36' if b or h else '24')+'个月。删除操作应要求二次确认，导出文件应可在不安装控制软件的情况下阅读。')
    if h:p('内部实施要求：设备标识统一使用资产编号，软件显示名称与纸质台账保持一致。')

    head('第五章  交付、安装与培训',True)
    p('供应商在合同生效后十个工作日内提交深化配置表和进度计划。采购人确认场地条件不构成对设备设计责任的替代；供应商仍应复核设备尺寸、吊装条件和安装空间。')
    tbl([['阶段','工作内容','交付资料','完成条件'],['设计确认','核对配置与接口','配置清单、尺寸图','双方确认'],['出厂检查','外观、功能和装箱检查','出厂检验记录','具备发运条件'],['现场安装','定位、接线和基础调试','安装检查单','安全条件满足'],['培训交接','操作、维护和数据导出','培训记录、手册','指定人员完成培训']],[2.5,5.5,5.5,3.5])
    sub('5.1 包装与运输')
    if not b:p('外包装采用一次性木箱，箱体应标明重心、吊点和防倾倒要求。')
    p('供应商承担运输、保险及卸货组织责任，发运前提供装箱照片和清单。设备到场后应先核对包装状态，发现破损时共同记录，不得先拆除全部包装再补拍照片。')
    if b:p('外包装改用可回收周转箱，箱体应标明重心、吊点和防倾倒要求；运输固定件应在安装前拆除并清点。')
    p('货物数量、附件与装箱清单不一致的，应登记缺项及补交时间。到货签收只证明实物接收，不代替功能验收或最终验收。')
    sub('5.2 培训安排')
    p('提供不少于'+('3' if b else '2')+'个工作日的现场培训，内容包括安全操作、程序编排、报警处置、日常点检、数据导出和备份恢复。培训应覆盖正常操作与至少两种异常处理场景。')
    p('培训结束后进行操作演练；采购人指定人员独立完成建档、运行和报告导出后，双方签署培训记录。供应商不得以播放宣传视频替代实际操作指导。')
    if h:p('项目独立要求：每次培训保留签到记录和操作考核记录，资料存入项目交付目录。')

    head('第六章  验收方法与质量记录',True)
    p('验收分为到货检查、安装确认、功能验证和最终验收。未经检查的项目不得默认填为合格；不能现场完成的试验，应记录原因、替代证据和补验时间。')
    sub('6.1 验证条件')
    p('用于验收的测量仪器应处于有效校准周期内，记录仪器编号与证书标识。温湿度性能应在设备达到规定稳定状态后采集，不能以刚达到设定点的瞬时显示值代替稳定性数据。')
    tbl([['项目','操作方法','合格条件','记录'],['数量与附件','按装箱清单逐项核对','设备及标准附件齐全','到货记录'],['安全功能','模拟超温、缺水与开门','报警和保护动作符合说明','报警记录'],['性能试验','选取低温、常温、高温点','满足第三章指标','原始数据'],['数据导出','导出同一试验CSV和PDF','记录条数、单位和时间一致','导出样本'],['备份恢复','复制项目并恢复到测试目录','数据完整且可阅读','恢复记录']],[2.5,6,5.5,3])
    sub('6.2 试运行与问题关闭')
    p('连续试运行时间不少于'+('72' if b else '48')+'小时。试运行期间的停机、报警、人工干预与恢复过程应完整记录；供应商自行清除报警日志的，该轮试运行记录不能作为完整验收依据。')
    p('发现不合格项后，双方建立问题清单，说明现象、影响、整改措施和复验方法。仅修改报告文字而未重新取得必要数据的，不视为完成整改。')
    p('最终验收以设备功能、技术资料、培训及问题关闭情况综合确认。签署验收记录不免除保修期内对已存在缺陷的处理责任。附件二为记录格式，允许根据实际检查情况增加行。')
    x=p('未完成安全联锁检查前，不得进行带载运行。');x.runs[0].bold=b;x.runs[0].underline=b

    head('第七章  评审与响应核对',True)
    p('本章为虚构案例中的评审安排。先核查主体资格与响应完整性，再对满足基本要求的方案评分；同一证明材料不得因拆成多份附件重复计分。')
    tbl([['核查项','提交材料','核对要求'],['主体资格','虚构主体说明','名称与响应函一致'],['授权签署','角色授权文件','签署权限完整'],['报价完整','分项报价及总价','无必需功能漏项'],['实质响应','偏离表与技术证明','逐项说明差异'],['诚信声明','演示声明页','不包含真实个人资料']],[3.2,5.3,8.5])
    sub('7.1 评分表（总分100分）')
    tbl([['因素','分值','评分依据'],['价格','30','满足要求的最低有效报价/本供应商报价×30'],['技术指标','35','按明确参数与可定位证据评分；缺证据项不凭口头承诺补分'],['安装实施','15','场地复核、里程碑、异常处理与责任边界的完整性'],['售后服务','10','服务响应、备件安排和记录闭环'],['培训资料','10','实操课程、手册与考核安排']],[3.2,1.5,12.3])
    p('对技术响应存在歧义的，应要求书面澄清。澄清不能把原未提供的核心配置改为另一套设备，也不能通过重新报价补齐漏报范围。')
    sub('7.2 文件提交复核')
    p('投标有效期为'+('120' if b else '90')+'天。响应函、报价表与服务承诺中的有效期应一致，本条仅约束响应文件，不改变第一章中的演示公告文本。')
    p('报价计算结果保留两位小数，单位和数量应与采购范围一致。总价与分项合计不一致时，应列出差异，不在评审记录中静默修正。')

    head('第八章  合同商务与售后安排',True)
    p('甲方：澄岚实验中心（虚构）；乙方：成交供应商（演示角色）。合同标的为本文件采购包内设备及服务，配置清单、明确的偏离说明和双方书面变更构成合同附件。')
    sub('8.1 价款与付款')
    x=p('合同价款包括设备、运输、安装、培训和保修。到货并完成安装确认后支付合同金额的30%，最终验收合格并收到约定票据后支付70%。')
    if h:x.runs[0].bold=True;x.runs[0].font.color.rgb=RGBColor.from_string('245A81')
    p('付款申请应附对应里程碑记录。存在争议的项目应单独列明，不能用未签字的内部截图替代正式交接记录。演示合同不设置真实账户或税号。')
    sub('8.2 保修与服务')
    p('设备整机保修期为最终验收合格之日起'+('24' if b else '12')+'个月。保修范围内的设计、制造和安装缺陷，由乙方负责处理并承担必要费用；人为损坏应提供分析依据。')
    p('故障响应时间不超过'+('4' if h else '8')+'小时；需到场处理的，应在收到故障材料后确认到场计划。远程排查不得要求采购人关闭必要的安全保护。')
    p('每次服务应记录故障现象、检查步骤、更换部件和复测结果。软件升级影响试验记录格式时，应先进行数据兼容检查，再安排生产环境升级。')
    sub('8.3 变更与交接')
    p('任何配置、交付时间或验收指标的变更均应书面确认，并检查对报价、安装条件和培训资料的影响。未经确认的宣传资料更新，不自动替代双方已经确认的配置。')
    p('合同履行中的通知由约定角色收发，联系方式在实际项目另行填写。发生争议时先整理事实、交付记录与问题清单，不在本演示文件中指定真实司法或仲裁机构。')

    head('附件一  报价与技术响应格式',True)
    p('供应商名称：________________；响应日期：________________。本表供统一组织材料使用，未填写的金额与联系人不由系统自动推断。')
    tbl([['项目','数量','单价（元）','合价（元）','说明'],['温湿度试验箱','2台','待填','待填','含标准附件'],['采集终端与软件','1套','待填','待填','含基础许可'],['安装及培训','1项','待填','待填','不得遗漏'],['合计','—','—','待填','人民币含税总价']],[4.6,1.6,2.6,2.6,5.6])
    sub('选配与许可确认')
    x=p('启用扩展采集模块：');checkbox(x,b);x.add_run(' 启用。该模块为响应配置的一部分，选中后须在配置清单中列明。')
    x=p('报告语言：');sdt=el('w:sdt');pr=el('w:sdtPr');dd=el('w:dropDownList')
    for value in ['中文','中英双语']:
        item=el('w:listItem');item.set(qn('w:displayText'),value);item.set(qn('w:value'),value);dd.append(item)
    pr.append(dd);sdt.append(pr);ct=el('w:sdtContent');r=el('w:r');tx=el('w:t');tx.text='中英双语' if b else '中文';r.append(tx);ct.append(r);sdt.append(ct);x._p.append(sdt)
    sub('技术偏离表')
    tbl([['条款','采购要求','响应说明','偏离性质'],['T01','工作容积≥400 L','待供应商填写','待填'],['T03','温度波动≤±0.5 ℃','待供应商填写','待填'],['4.2','版本、数据保留与许可','待供应商填写','待填'],['8.2','整机保修及响应时间','待供应商填写','待填']],[1.4,5.2,6.5,3.9])
    if h:p('母版独立约定：供应商应提交电子资料目录，目录按设备、软件、安装、培训和验收分类。')

    head('附件二  到货及验收记录表',True)
    p('试验项目：环境可靠性设备采购；记录日期：________；设备编号：________。本表逐项记录实测和证据，不以预填“合格”代替现场检查。')
    checks=[('包装状态','检查外箱破损与倾倒指示，记录到场照片编号'),('数量清点','逐项清点两台试验箱、终端及附件'),('设备标识','核对铭牌、序列号和配置清单'),('工作空间','测量箱内有效空间和搁板数量'),('维护通道','检查门体开启、散热和维修净距'),('接地检查','按设备说明核查保护接地'),('电源接入','确认相序、电压和保护装置'),('紧急停止','模拟急停并检查复位方式'),('超温保护','模拟温度异常并确认输出切断'),('缺水保护','模拟供水异常并记录提示'),('门状态','开门时检查提示与控制状态'),('低温设点','记录稳定后的设定值与测量值'),('常温设点','记录稳定后的设定值与测量值'),('高温设点','记录稳定后的设定值与测量值'),('湿度工况','在适用温区记录湿度数据'),('程序运行','执行多段程序并核对切换记录'),('采样间隔','检查设定间隔与实际时间戳'),('数据导出','核对CSV和PDF的通道及单位'),('断电恢复','记录重新上电后的提示和输出状态'),('权限区分','分别验证管理员和普通操作员'),('备份恢复','从备份目录恢复演示项目'),('资料交付','核对手册、配置表与检验记录'),('操作培训','指定人员独立完成运行与报告导出'),('问题关闭','复核整改记录与复验数据')]
    if b:checks.insert(20,('本地自动备份','检查备份目录、触发条件和保留周期'))
    rows=[['序号','检查项目','方法与证据要求','实测/结论']]+[[str(i),a,c,'待现场填写'] for i,(a,c) in enumerate(checks,1)]
    record_table=tbl(rows,[1.1,3.2,9.4,3.3])
    for row in record_table.rows[1:]:row.height=Cm(1.1)
    p('验收结论：□ 通过  □ 整改后复验  □ 不通过。未完成项与后续安排：________________________________________________。')
    p('采购方代表（角色）：________________    供应方代表（角色）：________________')
    p('签署日期：________________')
    d.core_properties.author='Synthetic Fixture';d.core_properties.last_modified_by='Synthetic Fixture';d.core_properties.title='环境可靠性试验设备采购文件';d.core_properties.subject='Fictional example';d.core_properties.comments='Entirely fictional; no source text or personal data.'
    path=OUT/f'{v}_环境设备采购.docx';d.save(path);return path

def main():
    records=[]
    for v in ['A','B','H']:
        path=make(v)
        with zipfile.ZipFile(path) as z:
            r=etree.fromstring(z.read('word/document.xml')); ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','w14':'http://schemas.microsoft.com/office/word/2010/wordml'}
            text=''.join(r.xpath('//w:t/text()',namespaces=ns))
            records.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'text_characters':len(text),'tables':len(r.xpath('//w:tbl',namespaces=ns)),'checkboxes':len(r.xpath('//w14:checkbox',namespaces=ns)),'dropdowns':len(r.xpath('//w:dropDownList',namespaces=ns))})
            for name in z.namelist():
                if name.endswith(('.xml','.rels')):
                    data=z.read(name).decode('utf-8')
                    for forbidden in json.loads(__import__('os').environ.get('FIXTURE_FORBIDDEN_TERMS', '[]')):
                        assert forbidden not in data,(path.name,name,forbidden)
            rels=[z.read(n).decode() for n in z.namelist() if n.endswith('.rels')]
            assert not any('TargetMode="External"' in x for x in rels)
    (OUT/'manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    cases=[
      ('R01','2.1 文件份数','三份','两份','adopt','仅副本数变化'),
      ('R02','2.2 交货周期','60日','75日','skip','H保留60日'),
      ('R03','2.3 保证金','1万元','2万元','conflict','H免收；保留免收及H独立备注，等待裁决'),
      ('R04','2.4 联合体','不接受','接受','adopt','两个文字方框成组更新'),
      ('R05','3.2 采样间隔','10秒','5秒','adopt','保留相邻0.01℃的加粗和间隔的下划线'),
      ('R06','3.2 安全条件','无断电恢复新段','新增断电提示条款','adopt','新增完整段落，不覆盖既有报警条款'),
      ('R07','4.1 通信接口','Ethernet','Ethernet与USB','adopt','保留纵向合并，不能改到协议行'),
      ('R08','4.1 备份模块','无','新增一行','adopt','保留合并和其他行'),
      ('R09','4.2 嵌套表格','采集客户端1.0','采集客户端2.0','adopt','只改内层指定单元格'),
      ('R10','4.2 数据保留','24个月','36个月','already_applied','H已有36个月，不重复新增'),
      ('R11','5.1 包装','一次性木箱','可回收周转箱及固定件清点','adopt','两段间存在未变段落；删除旧段并插入新段'),
      ('R12','5.2 培训天数','2日','3日','adopt','保留H独立签到与考核要求'),
      ('R13','6.2 试运行','48小时','72小时','adopt','其他验收文字不动'),
      ('R14','6.2 安全联锁强调','普通文字','加粗下划线','adopt','纯格式变化；无法处理须明确报告'),
      ('R15','7.2 有效期','90天','120天','adopt','第一章重复90天保留；按明确业务语境只迁移7.2'),
      ('R16','8.2 保修','12个月','24个月','adopt','不更改H独立服务响应4小时'),
      ('R17','附件一复选框','未选','已选','adopt','同时更新w14:checked和可见字形'),
      ('R18','附件一下拉','中文','中英双语','adopt','保留下拉选项及控件结构'),
      ('R19','附件二长表','24条','新增本地自动备份行','adopt','后续序号相应顺延，重复表头与签署区保留'),
      ('R20','页眉','普通标题','技术修订稿','conflict','H为受控母版，未裁决保留H'),
      ('P02','H合同格式','A/B普通付款段','未改','preserve','保留H蓝色加粗'),
      ('P03','H售后','A/B响应8小时','未改','preserve','保留H响应4小时'),
      ('P04','H新增段','A/B无资产编号、培训签到、资料目录段','未改','preserve','保留H所有独立新增段'),
      ('P05','编号与域','自动编号及PAGE字段','未改','preserve','保留结构；页码按最终内容更新')]
    payload={'status':'test_expectations_not_implementation_claims','cases':[dict(zip(['id','location','base','theirs','decision','expected'],c)) for c in cases]}
    (OUT/'expectations.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(records,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
