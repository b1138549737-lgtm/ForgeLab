"""One-page, local-only source materials checklist for the Tk workbench."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PureWindowsPath
import tkinter as tk
from tkinter import filedialog, ttk

STATUS = {"found": "已找到", "candidate": "待确认", "missing": "缺失", "attention": "需注意"}
PET_DEMO = "【总资料】V1.2.1资料汇总"


def default_materials(repo):
    path = Path(repo) / "_local_imports" / PET_DEMO
    return path if path.is_dir() else None


def local_scan(path):
    from src.intake.checklist import scan
    return scan(path)


def _display_path(candidate):
    """Only scanner-provided relative, human-readable locations go into the UI."""
    if not isinstance(candidate, str) or not candidate:
        return None
    path = PureWindowsPath(candidate)
    if path.anchor or ".." in path.parts or any(ord(ch) < 32 for ch in candidate):
        return None
    return candidate


def view_rows(items):
    rows = []
    for item in items:
        paths = [path for path in map(_display_path, item.get("evidence") or []) if path]
        rows.append((str(item.get("title") or "资料"), STATUS.get(item.get("status"), "未知"),
                     paths, str(item.get("note") or "")))
    return rows


class ChecklistPane(ttk.Frame):
    def __init__(self, parent, initial=None, scanner=local_scan):
        super().__init__(parent, padding=(15, 12), style="Page.TFrame")
        self.scanner = scanner
        self.folder = None
        self.rows = []
        self.warn = []
        self.closed = False
        self.generation = 0
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.summary = tk.StringVar(value="未选择资料目录")
        self.next_action = tk.StringVar(value="选择开源硬件的资料目录，先看看手头有什么。")
        self.caption = tk.StringVar(value="只读文件名与资料位置；不解压、不执行、不烧录、不判断配套。")
        self._make()
        if initial is not None:
            self.open(initial)

    def _make(self):
        bar = ttk.Frame(self, padding=(13, 9), style="Card.TFrame")
        bar.pack(fill="x", pady=(0, 7))
        ttk.Button(bar, text="选择资料目录…", style="Accent.TButton", command=self.choose).pack(side="right")
        ttk.Button(bar, text="重扫", command=self.rescan).pack(side="right", padx=(0, 8))
        ttk.Label(bar, textvariable=self.summary, style="Heading.TLabel",
                  wraplength=535).pack(anchor="w")
        ttk.Label(bar, textvariable=self.caption, style="Hint.TLabel",
                  wraplength=535).pack(anchor="w", pady=(2, 0))

        card = ttk.Frame(self, padding=(13, 9), style="Card.TFrame")
        card.pack(fill="x", pady=(0, 7))
        ttk.Label(card, text="下一步", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=self.next_action, style="Card.TLabel",
                  wraplength=680).pack(anchor="w", pady=(2, 0))

        tablebox = ttk.Frame(self, style="Card.TFrame")
        tablebox.pack(fill="x", pady=(0, 7))
        self.table = ttk.Treeview(tablebox, columns=("title", "status", "locations"),
                                  show="headings", height=6, selectmode="browse")
        for key, title, width, stretch in [
            ("title", "需要什么资料", 185, True), ("status", "状态", 88, False),
            ("locations", "线索", 360, True)
        ]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, stretch=stretch, anchor="w")
        scrollbar = ttk.Scrollbar(tablebox, command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.table.pack(fill="x", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.show_details)

        detailbox = ttk.Frame(self, padding=(13, 8), style="Card.TFrame")
        detailbox.pack(fill="both", expand=True)
        ttk.Label(detailbox, text="依据与提醒", style="Heading.TLabel").pack(anchor="w")
        detail_scroll = ttk.Scrollbar(detailbox)
        detail_scroll.pack(side="right", fill="y")
        self.detail = tk.Text(detailbox, wrap="char", padx=2, pady=3, borderwidth=0,
                              font=("Microsoft YaHei UI", 10), background="#ffffff",
                              foreground="#172b45", height=5,
                              state="disabled", yscrollcommand=detail_scroll.set)
        detail_scroll.configure(command=self.detail.yview)
        self.detail.pack(fill="both", expand=True)
        self.show_details()

    def choose(self):
        opts = {"parent": self, "title": "选择开源硬件资料目录"}
        if self.folder is not None and self.folder.is_dir():
            opts["initialdir"] = str(self.folder)
        folder = filedialog.askdirectory(**opts)
        if folder:
            self.open(Path(folder))

    def rescan(self):
        if self.folder is not None:
            self.open(self.folder)

    def open(self, path):
        self.folder = Path(path)
        self.generation += 1
        token = self.generation
        if self.job is not None:
            self.job.cancel()
        self.summary.set(f"正在扫描：{self.folder.name}")
        self.next_action.set("等清单出现后，先核对当前可用资料。")
        self.rows, self.warn = [], []
        self.render()
        self.job = self.pool.submit(self.scanner, self.folder)
        future = self.job

        def poll():
            if self.closed or token != self.generation:
                return
            if not future.done():
                self.after(30, poll)
                return
            try:
                data = future.result()
                self.rows = view_rows(data.get("items", []))
                self.warn = [str(w) for w in data.get("warnings", [])]
                self.summary.set(str(data.get("root_name") or self.folder.name))
                self.next_action.set(str(data.get("next_action") or "检查资料是否完整，再重扫。"))
            except (OSError, ValueError, TypeError, KeyError, AttributeError, ImportError):
                self.summary.set(f"无法扫描：{self.folder.name}")
                self.next_action.set("重新选择可读取的资料目录。")
                self.warn = ["未读取到清单。原始资料未修改。"]
            self.render()
        poll()

    def render(self):
        self.table.delete(*self.table.get_children())
        for i, (title, status, paths, _note) in enumerate(self.rows):
            hint = f"{len(paths)} 项相对路径（选中查看）" if paths else "—"
            self.table.insert("", "end", iid=str(i), values=(title, status, hint))
        if self.rows:
            self.table.selection_set("0")
        self.show_details()

    def show_details(self, _event=None):
        selected = self.table.selection()
        lines = []
        if selected and int(selected[0]) < len(self.rows):
            title, status, paths, note = self.rows[int(selected[0])]
            lines.extend([f"{title} · {status}", note] if note else [f"{title} · {status}"])
            lines.extend(f"  {path}" for path in paths[:30])
            if len(paths) > 30:
                lines.append(f"  另有 {len(paths) - 30} 项未在预览展开。")
        if self.warn:
            if lines:
                lines.append("")
            lines.extend("提醒：" + warning for warning in self.warn[:8])
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", "\n".join(lines) if lines else "选中清单的一行，查看对应的相对路径和说明。")
        self.detail.configure(state="disabled")

    def close(self):
        self.closed = True
        self.pool.shutdown(wait=False, cancel_futures=True)
