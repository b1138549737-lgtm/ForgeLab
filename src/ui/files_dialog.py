"""Attach a local directory inventory only to the active plan. No file execution or cloud transfer."""
from dataclasses import dataclass
from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk, filedialog
from src.ui.checklist_view import local_scan, selection_state, view_rows
from src.ui.coach import label, button, INK, DIM, ACCENT, MINT, WHITE, FONT
from src.ui.url_intake_view import launch_worker

MAIN = "主控固件 · Project.hex"
BOARD = "本地原理图 / PCB 原工程"
BOM = "物料清单"
LAYOUT = "结构外壳"
GENERAL_BOARD = "原理图 / PCB 原工程"


@dataclass
class LocalInventory:
    root: Path
    selected: str | None
    rows: list
    warnings: tuple
    stamp: str

    @classmethod
    def from_scan(cls, root, report):
        _, selection, waiting = selection_state(report)
        if waiting:
            raise ValueError("需要选择具体工程")
        rows = view_rows(report.get("items", []))
        if not rows:
            raise ValueError("未能读取普通目录，请选已解压的本地文件夹。")
        return cls(Path(root),selection,rows,tuple(report.get("warnings", [])),time.strftime("%H:%M"))

    @property
    def pet(self):
        return any(t==MAIN for t, *_ in self.rows)

    def matching(self, stage, voice):
        if self.pet:
            audio = "语音固件 · " + voice if voice else None
            priorities = [
                (BOM, LAYOUT, BOARD), (),
                (BOARD,LAYOUT,BOM),
                (MAIN,audio,"主控源码 · Keil 工程"), (MAIN,audio)]
        else:
            priorities = [(BOM,"外壳或 3D 模型"), (),
                          (GENERAL_BOARD,"外壳或 3D 模型","说明材料"),
                          ("固件候选","发布与构建记录","升级 / OTA 候选","源码入口"), ("说明材料",)]
        by_title={row[0]:row for row in self.rows}
        return [by_title[k] for k in priorities[stage] if k in by_title] or self.rows

    def summary(self, stage, voice, expected_pet):
        if expected_pet != self.pet:
            return "目录与当前路线的特征不同，请检查是否选对项目。"
        if len(self.warnings)>1:
            return "扫描范围有限，请打开详情查看说明。"
        if self.pet and stage==3 and not voice:
            return "请先在准备材料里确认语音模块，主控与语音程序分开核对。"
        if stage==1:
            count=sum(bool(r[2]) for r in self.rows)
            return f"发现 {count} / {len(self.rows)} 类文件，目录不证明适配。"
        return "    ·    ".join(f"{title} {state}" for title,state,*_ in self.matching(stage,voice)[:2])


class FilesDialog(tk.Toplevel):
    def __init__(self, studio, root=None):
        super().__init__(studio)
        self.studio=studio
        self.source=studio.plan
        self.title("本地资料  ·  只读清点")
        self.transient(studio.winfo_toplevel())
        self.geometry("760x545")
        self.minsize(540,410)
        self.configure(bg=WHITE)
        self.protocol("WM_DELETE_WINDOW",self.close)
        self.panel=tk.Frame(self,bg=WHITE,padx=18,pady=15)
        self.panel.pack(fill="both",expand=True)
        self.timer=None
        self.grab_set()
        if root:
            self.scan(Path(root))
        else:
            self.display(studio.inventory)

    def close(self):
        if self.timer:
            self.after_cancel(self.timer)
            self.timer=None
        self.destroy()

    def clear(self):
        for child in self.panel.winfo_children():
            child.destroy()

    def choose(self):
        folder=filedialog.askdirectory(parent=self,mustexist=True,title="选择解压后的项目目录")
        if folder:
            self.scan(Path(folder))

    def scan(self,root,selection=None):
        self.clear()
        label(self.panel,"正在按文件名整理材料…",15,INK,True).pack(anchor="w",pady=8)
        label(self.panel,"不读取文件正文，不上传，不启动随包程序。").pack(anchor="w")
        button(self.panel,"取消",self.close).pack(anchor="w",pady=12)
        future=launch_worker(lambda:local_scan(root,selection))
        deadline=time.monotonic()+20
        def poll():
            self.timer=None
            if self.studio.plan is not self.source:
                self.close()
                return
            if not future.done() and time.monotonic()<deadline:
                self.timer=self.after(60,poll)
                return
            self.clear()
            try:
                if not future.done():
                    raise TimeoutError
                report=future.result()
                options,_,waiting=selection_state(report)
                if waiting:
                    label(self.panel,"目录中有多个工程，请先选一个",14,INK,True).pack(anchor="w")
                    box=ttk.Combobox(self.panel,values=options,state="readonly")
                    box.pack(fill="x",pady=12)
                    def select():
                        if box.get() in options:
                            self.scan(root,box.get())
                    button(self.panel,"只清点所选工程",select,bg=ACCENT,fg=WHITE).pack(anchor="w")
                    button(self.panel,"取消",self.close).pack(anchor="w",pady=12)
                    return
                self.display(LocalInventory.from_scan(root,report))
            except (OSError,ValueError,TypeError,RuntimeError,KeyError):
                label(self.panel,"无法清点，请换一个已解压的普通目录。",12,INK,True).pack(anchor="w")
                button(self.panel,"重新选择…",self.choose).pack(anchor="w",pady=10)
                button(self.panel,"返回",self.close).pack(anchor="w")
        self.timer=self.after(50,poll)

    def display(self, inv):
        self.clear()
        s=self.studio
        label(self.panel,inv.root.name[:45]+"   /   "+inv.stamp,13,INK,True,width=480).pack(anchor="w")
        same=s.plan["pet"]==inv.pet
        if not same:
            label(self.panel,"目录与当前路线特征不符，仅供查看。请重新选择，不能关联。",10,"#914617",True).pack(anchor="w")
        elif inv.pet:
            label(self.panel,"桌宠 V1.2.1 目录特征  ·  只按文件名分类，请确认是否为本次项目。",10,ACCENT).pack(anchor="w")
        else:
            label(self.panel,"仅凭文件名不能确定版本，请先核对是否属于当前项目。",10,DIM).pack(anchor="w")
        footer=tk.Frame(self.panel,bg=WHITE)
        footer.pack(side="bottom",fill="x",pady=(8,0))
        def adopt():
            if same and s.plan is self.source:
                s.inventory=inv
                self.close()
                s.view()
                s.notice.set("已关联本次清点。不会自动勾选，文件变更后请复查。")
        if same:
            button(footer,"确认关联",adopt,bg=ACCENT,fg=WHITE).pack(side="right")
        button(footer,"换目录",self.choose).pack(side="left")
        button(footer,"重新清点",lambda:self.scan(inv.root,inv.selected),bg=MINT,fg=ACCENT).pack(side="left",padx=7)
        if s.inventory:
            def detach():
                s.inventory=None
                self.close()
                s.view()
            button(footer,"解除关联",detach).pack(side="left")
        button(footer,"返回",self.close).pack(side="right",padx=8)
        info=tk.Text(self.panel,wrap="word",height=6,width=44,bg="#EFF6F4",fg=INK,font=(FONT,10),
                     padx=10,pady=7,relief="flat")
        info.pack(side="bottom",fill="x",pady=(7,0))
        top=tk.Frame(self.panel,bg=WHITE)
        top.pack(fill="both",expand=True,pady=(8,0))
        table=ttk.Treeview(top,columns=("category","state","count"),show="headings",height=6,selectmode="browse")
        scroll=ttk.Scrollbar(top,command=table.yview)
        scroll.pack(side="right",fill="y")
        table.configure(yscrollcommand=scroll.set)
        table.pack(fill="both",expand=True)
        for name,title,w in [("category","资料类别",285),("state","按名称判断",105),("count","列出路径数",85)]:
            table.heading(name,text=title)
            table.column(name,width=w,minwidth=65)
        priority=inv.matching(s.index,s.voice) if same else []
        rows=priority+[row for row in inv.rows if row not in priority]
        for i,(name,status,paths,_) in enumerate(rows):
            table.insert("","end",iid=str(i),values=(name,status,len(paths)))
        def show(*_):
            if table.selection():
                name,_,files,note=rows[int(table.selection()[0])]
                msg=note+"\n"+"\n".join(files or ["未找到对应文件。"])+"\n"+"\n".join(inv.warnings)
                info.configure(state="normal")
                info.delete("1.0","end")
                info.insert("1.0",msg)
                info.configure(state="disabled")
        table.bind("<<TreeviewSelect>>",show)
        table.selection_set("0")
        show()
