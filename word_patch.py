import difflib
import hashlib
import html
import json
import os
import tempfile
import time
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from zipfile import ZipFile

from lxml import etree

PART = "word/document.xml"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def read_doc(path):
    with ZipFile(path) as archive:
        root = etree.fromstring(archive.read(PART))
    body = root.find(W + "body")
    # Keep empty paragraphs and cell/row boundaries in the alignment.
    structure = {W + tag for tag in ("body", "p", "tbl", "tr", "tc", "sdt", "sdtContent")}
    layout = [node.tag for node in body.iter() if node.tag in structure]
    paragraphs = list(body.iter(W + "p"))
    values = []
    for paragraph in paragraphs:
        tokens = []
        for node in paragraph.iter(W + "*"):
            if next(node.iterancestors(W + "p"), None) is not paragraph:
                continue
            if node.tag == W + "t":
                tokens.append(node.text or "")
            elif node.tag == W + "tab":
                tokens.append("\t")
            elif node.tag in (W + "br", W + "cr"):
                tokens.append("\n")
        values.append("".join(tokens))
    return root, paragraphs, layout, values


def digest(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def dump(folder, name, data):
    (folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def compare_word(original, revised, output):
    import pythoncom
    from pywintypes import com_error
    from win32com.client import DispatchEx

    def retry(call):
        for attempt in range(30):
            try:
                return call()
            except com_error as error:
                if error.hresult not in (-2147418111, -2147417846) or attempt == 29:
                    raise
                for _ in range(10):
                    pythoncom.PumpWaitingMessages()
                    time.sleep(0.03)

    pythoncom.CoInitialize()
    word = None
    try:
        word = retry(lambda: DispatchEx("Word.Application"))
        word.DisplayAlerts = 0
        word.AutomationSecurity = 3
        left = retry(lambda: word.Documents.Open(str(original), ReadOnly=True, AddToRecentFiles=False))
        right = retry(lambda: word.Documents.Open(str(revised), ReadOnly=True, AddToRecentFiles=False))
        # Word late binding uses positional arguments. Destination 2 creates a new document.
        result = retry(lambda: word.CompareDocuments(left, right, 2, 1, False))
        retry(lambda: result.SaveAs2(str(output), 16))
    finally:
        try:
            if word is not None:
                retry(lambda: word.Quit(0))
        finally:
            pythoncom.CoUninitialize()


def edit_text(paragraph, old, new):
    nodes = list(paragraph.iter(W + "t"))
    allowed = {W + tag for tag in ("p", "pPr", "r", "rPr", "t")}
    if any(node.tag not in allowed for node in paragraph.iter()
           if not any(parent.tag in (W + "pPr", W + "rPr") for parent in node.iterancestors())):
        return "含域、修订、超链接或其他复杂内容"
    if any(char in new for char in "\r\n\t"):
        return "含换行或制表符"
    if not nodes:
        nodes = [etree.SubElement(etree.SubElement(paragraph, W + "r"), W + "t")]
    offset = 0
    for index, node in enumerate(nodes):
        end = offset + len(node.text or "")
        node.text = new[offset:end] if len(old) == len(new) else (new if index == 0 else "")
        node.set(XML_SPACE, "preserve")
        offset = end


def change(index, old, new):
    return {"index": index, "from": old, "to": new}


def apply_patch(source, doc, patch, folder, output):
    root, paragraphs, _, values = doc
    issues = []
    matched = []
    if patch["base_fingerprint"] != digest(source):
        issues = [dict(item, reason="基准文件指纹不同") for item in patch["changes"]]
        return matched, issues
    seen = set()
    for item in patch["changes"]:
        index, old, new = item["index"], item["from"], item["to"]
        if type(index) is not int or not isinstance(old, str) or not isinstance(new, str):
            raise ValueError("补丁条目格式错误")
        if index in seen or not 0 <= index < len(values) or values[index] != old:
            issues.append(dict(item, reason="段落索引重复或原文不匹配"))
            continue
        seen.add(index)
        reason = edit_text(paragraphs[index], old, new)
        if reason:
            issues.append(dict(item, reason=reason))
        else:
            matched.append(item)
    with ZipFile(source) as original, ZipFile(folder / output, "x") as result:
        for entry in original.infolist():
            data = etree.tostring(root, encoding="UTF-8", xml_declaration=True) if entry.filename == PART else original.read(entry)
            result.writestr(entry, data)
    return matched, issues


def report(folder, title, note, rows):
    escape = html.escape
    headers = ("位置", "基准 / 原文", "目标 / 改后", "说明")
    table = "".join("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>" for row in rows)
    document = f"""<!doctype html><html lang="zh"><meta charset="utf-8">
<title>{escape(title)}</title><style>
body{{font:16px 'Microsoft YaHei',sans-serif;background:#eff3f8;color:#182a42;margin:40px}}
main{{max-width:1200px;margin:auto}} h1{{margin-bottom:8px}} p{{color:#4c6078}}
table{{width:100%;background:white;border-collapse:collapse}} th,td{{text-align:left;padding:12px;border-bottom:1px solid #dde5ef;vertical-align:top}}
td{{white-space:pre-wrap;overflow-wrap:anywhere}} td:nth-child(2){{background:#fff2f2}} td:nth-child(3){{background:#ebf8ef}}
a{{color:#1458a5;margin-right:18px}}
</style><main><h1>{escape(title)}</h1><p>{escape(note)}</p><p>
{''.join(f'<a href="{file.name}">{file.name}</a>' for file in sorted(folder.iterdir()) if file.is_file())}
</p><details open><summary>查看明细（{len(rows)} 条）</summary><table>
<tr>{''.join(f'<th>{h}</th>' for h in headers)}</tr>{table}</table></details></main></html>"""
    output = folder / "report.html"
    output.write_text(document, encoding="utf-8")
    return output


def differences(left, right):
    rows = []
    for kind, i, j, k, l in difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if kind != "equal":
            rows.append((i + 1, "\n".join(left[i:j]), "\n".join(right[k:l]),
                         {"insert": "新增", "delete": "删除", "replace": "修改"}[kind]))
    return rows


def run(mode, paths, destination):
    folder = Path(tempfile.mkdtemp(prefix=mode + "-", dir=destination))
    source = paths[0]
    base = read_doc(source)
    values = base[3]
    if mode == "apply":
        patch = json.loads(paths[1].read_text(encoding="utf-8-sig"))
        if patch.get("version") != 1:
            raise ValueError("补丁版本不受支持")
        applied, issues = apply_patch(source, base, patch, folder, "out.docx")
        dump(folder, "unmatched.json", issues)
        rows = [(c["index"] + 1, c["from"], c["to"],
                 c.get("reason", "已套用" if len(c["from"]) == len(c["to"]) else "已套用，行内格式可能变化"))
                for c in applied + issues]
        note = f"已套用 {len(applied)} 项，未套用 {len(issues)} 项。"
        if not (folder / "out.docx").exists():
            note += " 基准指纹不同，未生成 Word 文件。"
        return report(folder, "套用补丁", note, rows)

    other = read_doc(paths[1])
    same_layout = base[2] == other[2]
    if mode == "merge":
        theirs = read_doc(paths[2])
        conflicts = []
        changes = []
        if not same_layout or base[2] != theirs[2]:
            conflicts.append({"reason": "段落或表格结构不同，暂停自动合并"})
        else:
            for i, (old, ours, incoming) in enumerate(zip(values, other[3], theirs[3])):
                if ours == incoming or incoming == old:
                    continue
                if ours == old:
                    changes.append(change(i, ours, incoming))
                else:
                    conflicts.append(dict(change(i, old, incoming), ours=ours, reason="双方均有改动"))
        patch = {"version": 1, "base_fingerprint": digest(paths[1]), "changes": changes}
        applied, issues = apply_patch(paths[1], other, patch, folder, "merged.docx")
        dump(folder, "conflicts.json", conflicts)
        dump(folder, "unmatched.json", issues)
        rows = [(c.get("index", -1) + 1, c.get("from", ""), c.get("to", ""),
                 c["reason"] + ("｜当前版本 " + c["ours"] if "ours" in c else "")) for c in conflicts + issues]
        rows.extend((c["index"] + 1, c["from"], c["to"],
                     "已合并" if len(c["from"]) == len(c["to"]) else "已合并，行内格式可能变化") for c in applied)
        return report(folder, "三方合并", f"已合并 {len(applied)} 项，冲突 {len(conflicts)} 项，未套用 {len(issues)} 项。冲突处保留当前版本。", rows)

    rows = differences(values, other[3])
    if not same_layout:
        rows.insert(0, ("结构", "", "", "段落或表格结构不同"))
    if mode == "verify":
        dump(folder, "verify.json", {"equal": not rows, "differences": rows})
        return report(folder, "校验结果", "正文文字和块结构一致" if not rows else "发现差异", rows)

    note = "已生成原生修订稿。"
    try:
        compare_word(source, paths[1], folder / "revisions.docx")
    except Exception as error:
        note = f"Word 原生比较失败，文本对照仍可查看。{error}"
    if same_layout:
        patch = {"version": 1, "base_fingerprint": digest(source),
                 "changes": [change(i, old, new) for i, (old, new) in enumerate(zip(values, other[3])) if old != new]}
        dump(folder, "patch.json", patch)
    else:
        note += " 结构不同，仅生成比较报告和可用的原生修订稿。"
    return report(folder, "版本比较", note, rows)


MODES = {
    "版本比较": ("diff", ("基准文档", "目标文档")),
    "套用补丁": ("apply", ("基准文档", "补丁 JSON")),
    "三方合并": ("merge", ("共同基准", "当前版本", "外部版本")),
    "结果校验": ("verify", ("结果文档", "预期文档")),
}


def main():
    window = tk.Tk()
    window.title("Word 版本工作台")
    window.geometry("800x410")
    window.minsize(650, 410)
    style = ttk.Style(window)
    style.theme_use("clam")
    style.configure("Title.TLabel", font=("Microsoft YaHei", 20, "bold"))
    panel = ttk.Frame(window, padding=24)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(1, weight=1)
    ttk.Label(panel, text="Word 版本工作台", style="Title.TLabel").grid(row=0, columnspan=3, sticky="w")
    mode = ttk.Combobox(panel, values=list(MODES), state="readonly")
    mode.current(0)
    mode.grid(row=1, columnspan=3, sticky="w", pady=16)
    fields = [tk.StringVar() for _ in range(3)]
    destination = tk.StringVar(value=str(Path.home() / "Documents"))
    status = tk.StringVar(value="选择文件后运行，完成时自动打开报告。")
    widgets = []
    executor = ThreadPoolExecutor(max_workers=1)

    def choose(variable, folder=False, patch=False):
        selection = filedialog.askdirectory() if folder else filedialog.askopenfilename(
            filetypes=[("补丁 JSON", "*.json")] if patch else [("Word 文档", "*.docx")])
        if selection:
            variable.set(selection)

    for index, variable in enumerate(fields + [destination]):
        label = ttk.Label(panel)
        entry = ttk.Entry(panel, textvariable=variable)
        button = ttk.Button(panel, text="浏览", command=lambda i=index, v=variable:
                            choose(v, i == 3, i == 1 and MODES[mode.get()][0] == "apply"))
        widgets.append((label, entry, button))

    def update_fields(_event=None):
        labels = MODES[mode.get()][1]
        for index, group in enumerate(widgets):
            for widget in group:
                widget.grid_remove()
            if index == 3 or index < len(labels):
                group[0].configure(text="输出目录" if index == 3 else labels[index])
                for col, widget in enumerate(group):
                    widget.grid(row=index + 2, column=col, sticky="ew", padx=(0, 8), pady=5)

    def start():
        command, labels = MODES[mode.get()]
        paths = [Path(v.get()).resolve() for v in fields[:len(labels)]]
        target = Path(destination.get()).resolve()
        if not all(p.is_file() for p in paths) or not target.is_dir():
            messagebox.showerror("检查输入", "请选择有效的输入文件和输出目录。")
            return
        execute.state(["disabled"])
        status.set("正在处理…")
        task = executor.submit(run, command, paths, target)

        def poll():
            if not task.done():
                window.after(150, poll)
                return
            execute.state(["!disabled"])
            try:
                result = task.result()
                status.set(f"报告已保存至 {result.parent.name}")
                webbrowser.open(result.as_uri())
            except Exception as error:
                status.set("处理失败")
                messagebox.showerror("处理失败", str(error))

        poll()

    mode.bind("<<ComboboxSelected>>", update_fields)
    update_fields()
    execute = ttk.Button(panel, text="运行并查看报告", command=start)
    execute.grid(row=6, columnspan=3, sticky="w", pady=(16, 8))
    ttk.Label(panel, textvariable=status).grid(row=7, columnspan=3, sticky="w")
    window.mainloop()


if __name__ == "__main__":
    main()

