"""Generate synthetic, public-safe A/B/H fixtures; never copy source text."""
from pathlib import Path
import json, zipfile, hashlib
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'examples' / 'equipment-procurement'
OUT.mkdir(parents=True, exist_ok=True)
W14 = 'http://schemas.microsoft.com/office/word/2010/wordml'

def el(tag, val=None):
    x = OxmlElement(tag)
    if val is not None: x.set(qn('w:val'),str(val))
    return x

def checkbox(p, checked):
    sdt=el('w:sdt'); prop=el('w:sdtPr'); prop.append(el('w:alias'))
    prop[-1].set(qn('w:val'),'扩展模块选项')
    ident=el('w:id'); ident.set(qn('w:val'),'8101'); prop.append(ident)
    cb=OxmlElement('w14:checkbox'); state=OxmlElement('w14:checked'); state.set('{'+W14+'}val','1' if checked else '0'); cb.append(state)
    for name,value in [('checkedState','2612'),('uncheckedState','2610')]:
        z=OxmlElement('w14:'+name); z.set('{'+W14+'}val',value); z.set('{'+W14+'}font','MS Gothic'); cb.append(z)
    prop.append(cb); sdt.append(prop); content=el('w:sdtContent'); r=el('w:r'); rp=el('w:rPr'); fonts=el('w:rFonts'); fonts.set(qn('w:ascii'),'MS Gothic'); fonts.set(qn('w:eastAsia'),'MS Gothic'); rp.append(fonts); r.append(rp); t=el('w:t'); t.text='☒' if checked else '☐'; r.append(t); content.append(r); sdt.append(content); p._p.append(sdt)

def p(d,text): return d.add_paragraph(text)
def table(d,rows):
    t=d.add_table(rows=0,cols=len(rows[0])); t.style='Table Grid'
    for row in rows:
        cells=t.add_row().cells
        for c,v in zip(cells,row): c.text=v
    t.rows[0]._tr.get_or_add_trPr().append(el('w:tblHeader'))
    for c in t.rows[0].cells:
        for r in c.paragraphs[0].runs:r.bold=True
    return t

def make(version):
    b=version=='B'; h=version=='H'; d=Document(); sec=d.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=sec.bottom_margin=Cm(2);sec.left_margin=sec.right_margin=Cm(2.2)
    for name in ['Normal','Title','Heading 1','Heading 2']:
        st=d.styles[name];st.font.name='Times New Roman';st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体');st.font.color.rgb=RGBColor(0,0,0)
    d.styles['Normal'].font.size=Pt(11);d.styles['Normal'].paragraph_format.space_after=Pt(5)
    d.styles['Title'].font.size=Pt(19);d.styles['Heading 1'].font.size=Pt(15)
    sec.header.paragraphs[0].text='星屿实验设备采购｜内部测试专用' if h else ('星屿实验设备采购｜模拟更新版' if b else '星屿实验设备采购｜模拟文件')
    foot=sec.footer.paragraphs[0];foot.alignment=1;foot.add_run('虚构测试资料  第 ');f=el('w:fldSimple');f.set(qn('w:instr'),'PAGE');r=el('w:r');t=el('w:t');t.text='1';r.append(t);f.append(r);foot._p.append(f);foot.add_run(' 页')
    d.add_heading('星屿实验设备采购文件',0)
    p(d,'全部名称、金额和条款均为虚构，仅用于 Word 版本迁移测试，不构成实际采购文件。')
    d.add_heading('第一章  采购须知',1)
    p(d,'项目名称：'+('{{项目名称}}' if h else '星屿微型环境试验设备采购'))
    p(d,'采购编号：DEMO-EQ-001；采购单位：星屿实验室（虚构）。')
    p(d,'投标文件应提交正本一份，副本'+('两' if b else '三')+'份。')
    p(d,'交货期限为合同生效后'+('45' if b else '30')+'个日历日。')
    p(d,'投标保证金：'+('免收。' if h else ('人民币2万元。' if b else '人民币1万元。')))
    p(d,'投标有效期为90天。')
    x=p(d,'付款方式：验收合格后支付合同价款的90%，质保期满支付余款。')
    if h:
        x.runs[0].bold=True;x.runs[0].font.color.rgb=RGBColor.from_string('245A81')
    p(d,'收货地点：'+('{{交货地点}}' if h else '星屿市模拟园区一号实验楼'))
    d.add_heading('第二章  技术要求与供货范围',1)
    table(d,[['设备','数量','质保期','备注'],['环境试验箱','2台',('24个月' if b else '12个月'),('保留独立加工：需提供安装培训' if h else '含安装')],['数据采集终端','1套','12个月','标准配置']])
    p(d,'测量精度应达到±0.5 ℃；设备应提供出厂检验记录。')
    p(d,'售后响应时间不超过'+('4小时。' if h else '8小时。'))
    d.add_page_break()
    d.add_heading('第三章  文件提交与局部修改',1)
    p(d,'投标有效期为'+('120' if b else '90')+'天。')
    x=p(d,'连续文字被分在多个 run：');x.add_run('额定').bold=True;x.add_run('电压为');x.add_run('380 V' if b else '220 V').underline=True;x.add_run('，频率为50 Hz。')
    if not b:p(d,'设备外包装应采用一次性木箱。')
    p(d,'运输费用包含在报价中。')
    if b:p(d,'新增条款：到货前五日应提交运输与吊装计划。')
    d.add_heading('第四章  选项与格式',1)
    p(d,('☑ 接受联合体   □ 不接受联合体' if b else '□ 接受联合体   ☑ 不接受联合体'))
    p(d,'以上为文字方框，不是可交互控件。')
    x=p(d,'启用扩展采集模块（原生复选框）：');checkbox(x,b);x.add_run(' 启用')
    x=p(d,'重要：安装前应完成安全交底。');x.runs[0].bold=b;x.runs[0].underline=b
    p(d,'以下条款使用原生自动编号：')
    for text in ['检查设备外观。','检查随附文件。','完成通电试验。']:
        x=p(d,text);pr=x._p.get_or_add_pPr();np=el('w:numPr');np.append(el('w:ilvl',0));np.append(el('w:numId',5));pr.append(np)
    if b:
        x=p(d,'新增编号条款：记录环境温湿度。');pr=x._p.get_or_add_pPr();np=el('w:numPr');np.append(el('w:ilvl',0));np.append(el('w:numId',5));pr.append(np)
    d.add_page_break()
    d.add_heading('第五章  复杂表格与边界',1)
    p(d,'本页用于发现能力边界；不能自动处理时必须明确报告，不能静默遗漏。')
    t=table(d,[['模块','明细','要求'],['控制模块','接口',('Ethernet与USB' if b else 'Ethernet')],['控制模块','协议','开放协议'],['记录模块','容量','不少于1 TB']]);t.cell(1,0).merge(t.cell(2,0)).text='控制模块'
    if b:
        cells=t.add_row().cells
        for c,v in zip(cells,['新增模块','备份','自动备份']):c.text=v
    p(d,'嵌套表格：外层说明不应因内层更新而丢失。')
    t=table(d,[['交付包','清单'],['软件包','']]);inn=t.cell(1,1).add_table(rows=2,cols=2);inn.style='Table Grid'
    for row,vals in zip(inn.rows,[['组件','版本'],['采集软件','2.0' if b else '1.0']]):
        for c,v in zip(row.cells,vals):c.text=v
    p(d,'保护标记：')
    x=p(d,'');x.add_run('{{S');x.add_run('075').bold=True;x.add_run('}}');x.add_run('  【S088】  ${设备名称}  &{配置选项}')
    if h:p(d,'目标版独立新增：现场培训需要保留签到记录。')
    x=p(d,'设备额定功率为'+('1.5 kW。' if b or h else '1.0 kW。'))
    d.add_heading('附件  测试边界说明',2)
    p(d,'本套实际构造了普通/合并/嵌套表格、文字方框、原生复选框、自动编号、跨run文字、页眉与页码域。文本框、图片、脚注、批注、历史修订和分节横向页面留作下一批独立案例。')
    d.core_properties.author='Fictional Fixture';d.core_properties.last_modified_by='Fictional Fixture';d.core_properties.title='虚构设备采购测试';d.core_properties.comments='Synthetic content; no source clauses copied.'
    path=OUT/f'{version}_设备采购.docx';d.save(path)
    return path

if __name__ == '__main__':
    paths=[make(v) for v in ['A','B','H']]
    manifest=[]
    for path in paths:
        with zipfile.ZipFile(path) as z:
            from lxml import etree
            r=etree.fromstring(z.read('word/document.xml'));ns={'w':qn('w:p').split('}')[0][1:],'w14':W14}
            manifest.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tables':len(r.xpath('//w:tbl',namespaces=ns)),'checkbox_controls':len(r.xpath('//w14:checkbox',namespaces=ns)),'numbered_paragraphs':len(r.xpath('//w:numPr',namespaces=ns))})
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(manifest,ensure_ascii=False,indent=2))
