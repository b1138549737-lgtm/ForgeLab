"""One table per source. Never add different board revisions together."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from src.ui.coach import button, label, WHITE, ACCENT, MINT, DIM, INK, FONT
from src.ui.url_intake_view import launch_worker
from src.web_intake.bom import paired, export_csv
from src.intake.bom_file import read_local, read_picture


def available(s):
    return [g for g in s.data.get("bom_sources", []) + s.imported if g["rows"]]


def summary(s):
    groups = available(s)
    if not groups:
        return "暂无可核对的数量表  ·  在「采购清单」导入作者的 BOM 或截图"
    return f"采购清单  /  {len(groups)} 份资料  ·  单份最多 {max(len(paired(g['rows'])) for g in groups)} 行含型号或编码和数量，先确认版本"


class Procurement(tk.Toplevel):
    def __init__(self, studio):
        super().__init__(studio, bg=WHITE)
        self.s = studio
        self.title("ForgeLab   /   采购清单")
        self.geometry("960x605")
        self.minsize(720, 490)
        self.transient(studio.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.close)
        head = tk.Frame(self, bg="#103D40", padx=24, pady=15)
        head.pack(fill="x")
        label(head, "采购清单", 17, WHITE, True).pack(side="left")
        label(head, "    01  选版本     /     02  对照原文     /     03  导出核对表", 10, "#BCEDD8").pack(side="left")
        bar = tk.Frame(self, bg=WHITE)
        bar.pack(fill="x", padx=22, pady=15)
        self.pick = ttk.Combobox(bar, state="readonly", font=(FONT, 10))
        self.pick.pack(side="left", fill="x", expand=True)
        self.pick.bind("<<ComboboxSelected>>", self.refresh)
        self.load = button(bar, "＋ 导入附件", self.choose, bg=ACCENT, fg=WHITE)
        self.load.pack(side="left", padx=8)
        self.save = button(bar, "导出 CSV", self.export, bg=MINT)
        self.save.pack(side="left")
        self.info = label(self, "", 10, ACCENT, True)
        self.info.pack(anchor="w", padx=23)
        self.detail = tk.Text(self, height=5, padx=16, pady=10, font=(FONT, 10), bg="#EAF6F2",
                              fg=INK, relief="flat", wrap="word")
        self.detail.pack(side="bottom", fill="x", padx=22, pady=(0,16))
        holder = ttk.Frame(self)
        holder.pack(fill="both", expand=True, padx=22, pady=12)
        style = ttk.Style(self)
        style.configure("Parts.Treeview", rowheight=31, font=(FONT,10), foreground=INK)
        style.configure("Parts.Treeview.Heading", font=(FONT,10,"bold"))
        style.map("Parts.Treeview", background=[("selected","#1D665B")], foreground=[("selected",WHITE)])
        self.table = t = ttk.Treeview(holder, style="Parts.Treeview", columns=list("abcdef"),
                                      show="headings", selectmode="browse")
        for k, title, width in zip("abcdef", ["名称 / 规格","型号","物料编码","数量","封装","核对状态"], [155,175,110,65,115,135]):
            t.heading(k,text=title)
            t.column(k,width=width,minwidth=48,anchor="center" if k=="d" else "w")
        scroll = ttk.Scrollbar(holder,command=t.yview)
        scroll.pack(side="right",fill="y")
        t.configure(yscrollcommand=scroll.set)
        t.tag_configure("check",foreground="#96551C",background="#FFF8EC")
        t.tag_configure("even",background="#F1F8F6")
        t.pack(fill="both",expand=True)
        t.bind("<<TreeviewSelect>>",self.show)
        self.reset()

    def reset(self):
        self.groups = available(self.s)
        self.pick["values"] = [f"{i+1}   /   {g['title']}" for i,g in enumerate(self.groups)]
        if self.groups:
            self.pick.current(len(self.groups)-1 if self.s.imported else max(range(len(self.groups)), key=lambda i:len(paired(self.groups[i]["rows"]))))
        self.refresh()

    def note(self, text):
        self.detail.configure(state="normal")
        self.detail.delete("1.0","end")
        self.detail.insert("end",text)
        self.detail.configure(state="disabled")

    def refresh(self, event=None):
        t = self.table
        t.delete(*t.get_children())
        self.rows = self.groups[self.pick.current()]["rows"] if self.groups else []
        n = len(paired(self.rows))
        self.info.configure(text=f"{len(self.rows)} 行    ·    {n} 行有型号或编码和数量    ·    {len(self.rows)-n} 行另核    /    各表分开，不跨版本累加")
        self.save.configure(state="normal" if self.rows else "disabled")
        for i,r in enumerate(self.rows):
            tag = ("even" if i%2==0 else "") if r["status"]=="有型号和数量" else "check"
            t.insert("", "end", iid=str(i), tags=(tag,), values=tuple(r[k] or "—" for k in
                     ("name","model","code","qty","package","status")))
            if not r["name"]:
                t.set(str(i),"a",r["spec"] or "—")
        if self.rows:
            t.selection_set("0")
            self.show()
        else:
            files = self.s.data.get("bom_files",[])
            self.note(self.s.ocr_text or (self.s.data.get("bom_notice","未读到可核对的清单。")+
                      "\n在原项目附件中找 BOM 或物料表，下载后导入 XLSX、CSV、ZIP 或图片。仅本次会话保留。"+
                      "\n"+"、".join(map(str,files[:4]))))

    def show(self,event=None):
        sel=self.table.selection()
        if not sel:
            return
        r=self.rows[int(sel[0])]
        self.note(f"{r['source']}   ·   {r['basis']}   ·   {r['status']}\n型号 {r['model'] or '待核'}   /   规格 {r['spec']}   /   位号 {r['ref']}   /   备注 {r['note']}\n原文    {r['quote'] or '请对照原表'}")

    def choose(self):
        name=filedialog.askopenfilename(parent=self,filetypes=[("物料与截图","*.xlsx *.csv *.tsv *.txt *.md *.zip *.png *.jpg *.jpeg")])
        if not name:
            return
        image=Path(name).suffix.lower() in (".png",".jpg",".jpeg")
        self.load.configure(state="disabled",text="读取中…")
        future=launch_worker(lambda: read_picture(name) if image else (read_local(name),""))
        def poll():
            if not future.done():
                self.after(100,poll)
                return
            self.load.configure(state="normal",text="＋ 导入附件")
            try:
                groups,ocr=future.result()
            except Exception:
                self.note("未导入。请检查文件大小、格式、OCR 语言包，或用 Excel 另存为 CSV。")
                return
            self.s.imported.extend(groups)
            self.s.ocr_text=ocr
            self.reset()
            if ocr or not groups:
                self.note("本次图片文字仅供对照\n"+ocr if ocr else "本次未找到型号和数量表头，原清单保留。")
        poll()

    def export(self):
        name=filedialog.asksaveasfilename(parent=self,defaultextension=".csv",filetypes=[("采购核对表","*.csv")])
        if name:
            try:
                with Path(name).open("w",encoding="utf-8-sig",newline="") as f:
                    f.write(export_csv(self.rows))
            except OSError:
                messagebox.showerror("导出失败","请检查文件是否被占用。",parent=self)

    def close(self):
        self.destroy()
        self.s.view()
