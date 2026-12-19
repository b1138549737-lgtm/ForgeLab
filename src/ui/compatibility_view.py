"""F04 desktop presenter. Decisions come exclusively from the shared checker."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import ttk

DIAGRAMS = {
    "A": "ForgeLab-A-20261219T100324017224Z",
    "B": "ForgeLab-B-20261219T100708549500Z",
}
PACKAGES = {"A": "A-5993efde7d08", "B": "B-140f63d61fca"}
STATE = {
    "MATCH": "一致", "MISMATCH": "不一致", "UNKNOWN": "未知",
    "NOT_EVALUATED": "未评估", "PORTABLE_CONSISTENT": "便携摘要内部一致",
    "SCOPED_MATCH": "已核项目一致", "SIGNAL_CONFLICT": "信号冲突",
    "FILE_MISMATCH": "文件不匹配", "NOT_CHECKED": "未检查",
}


def builtins(repo):
    root = Path(repo)
    d = root / "examples" / "eda" / "evidence"
    p = root / "examples" / "firmware" / "releases"
    return ({key: d / name for key, name in DIAGRAMS.items()},
            {key: p / name for key, name in PACKAGES.items()})


def _check(diagram, package, candidates):
    from src.check.compatibility import check
    return check(diagram, package, candidates=candidates)


def state_name(value):
    if isinstance(value, dict):
        value = value.get("status")
    return STATE.get(value, str(value) if value else "未知")


def signal_rows(result):
    """Translate only presentation labels. Never infer a comparison from numbers."""
    value = lambda gpio: "—" if gpio is None else f"GPIO {gpio}"
    return [
        (row["signal"], value(row.get("diagram_gpio")), "—" if row.get("status") == "NOT_EVALUATED" else value(row.get("firmware_gpio")),
         state_name(row.get("status")), str(row.get("reason") or "—"))
        for row in result.get("signal_checks", ())
    ]


class CompatibilityPane(ttk.Frame):
    def __init__(self, parent, repo, checker=_check):
        super().__init__(parent, padding=(15, 12), style="Page.TFrame")
        self.diagrams, self.packages = builtins(repo)
        self.checker = checker
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.generation = 0
        self.current = None
        self.pending = False
        self.closed = False
        self.board = tk.StringVar(value="B")
        self.firmware = tk.StringVar(value="A")
        self.input_label = tk.StringVar()
        self.headline = tk.StringVar()
        self.axes = tk.StringVar()
        self.next_action = tk.StringVar()
        self.origin = tk.StringVar()
        self.detail = tk.StringVar()
        self._make()
        self.refresh(True)
        self.after(2300, self.tick)

    def _make(self):
        choice = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        choice.pack(fill="x", pady=(0, 7))
        ttk.Label(choice, text="ESP32-S3 · I²C 屏幕样例", style="Heading.TLabel").pack(anchor="w")
        opts = ttk.Frame(choice, style="Card.TFrame")
        opts.pack(fill="x", pady=(6, 4))
        ttk.Label(opts, text="目标图纸", style="Card.TLabel").pack(side="left")
        boards = ttk.Combobox(opts, textvariable=self.board, values=("A", "B"), state="readonly", width=4)
        boards.pack(side="left", padx=(6, 16))
        ttk.Label(opts, text="当前发布包", style="Card.TLabel").pack(side="left")
        packages = ttk.Combobox(opts, textvariable=self.firmware, values=("A", "B"), state="readonly", width=4)
        packages.pack(side="left", padx=(6, 12))
        for control in (boards, packages):
            control.bind("<<ComboboxSelected>>", lambda _e: self.refresh(True))
        ttk.Button(opts, text="重新核对", command=lambda: self.refresh(True)).pack(side="left")
        ttk.Label(choice, textvariable=self.input_label, wraplength=760, style="Hint.TLabel").pack(anchor="w")

        summary = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        summary.pack(fill="x", pady=(0, 7))
        ttk.Label(summary, textvariable=self.headline, wraplength=760,
                  style="Heading.TLabel").pack(anchor="w")
        ttk.Label(summary, textvariable=self.axes, style="Card.TLabel",
                  wraplength=760).pack(anchor="w", pady=(4, 0))
        ttk.Label(summary, textvariable=self.origin, style="Hint.TLabel",
                  wraplength=760).pack(anchor="w", pady=(4, 0))

        tablebox = ttk.Frame(self, padding=(10, 8), style="Card.TFrame")
        tablebox.pack(fill="x", pady=(0, 7))
        self.table = ttk.Treeview(tablebox, columns=("role", "diagram", "firmware", "result"),
                                  show="headings", height=2, selectmode="browse")
        for key, title, width in [
            ("role", "信号", 70), ("diagram", "图纸 GPIO", 150),
            ("firmware", "发布包 GPIO", 150), ("result", "证据结论", 160)
        ]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor="w")
        self.table.pack(fill="x")
        self.table.bind("<<TreeviewSelect>>", self.show_detail)
        ttk.Label(tablebox, textvariable=self.detail, wraplength=760,
                  style="Hint.TLabel").pack(anchor="w", pady=(3, 0))

        action = ttk.Frame(self, padding=(13, 9), style="Card.TFrame")
        action.pack(fill="x")
        ttk.Label(action, text="下一步", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(action, textvariable=self.next_action, wraplength=760,
                  style="Card.TLabel").pack(anchor="w", pady=(3, 0))
        ttk.Label(action, text="只核对文件与图上这两条信号，不证明整板、烧录安全或发布者身份。",
                  wraplength=760, style="Hint.TLabel").pack(anchor="w", pady=(5, 0))

    def invalidate(self, board, firmware):
        self.current = None
        self.generation += 1
        self.input_label.set(f"图纸 {board.name}  ·  发布包 {firmware.name}")
        self.headline.set("正在核对当前输入…")
        self.axes.set("等待读取文件与构建证据")
        self.origin.set("")
        self.next_action.set("等待这次核对完成。")
        self.detail.set("")
        for item in self.table.get_children():
            self.table.delete(item)

    def refresh(self, reset=False):
        if self.closed or (self.pending and not reset):
            return
        diagram = self.diagrams[self.board.get()]
        package = self.packages[self.firmware.get()]
        if reset:
            self.invalidate(diagram, package)
        token = self.generation
        if self.job is not None:
            self.job.cancel()
        self.pending = True
        candidates = tuple(
            path for path in self.packages.values() if path != package and path.is_dir()
        )
        self.job = self.pool.submit(self.checker, diagram, package, candidates)
        future = self.job

        def poll():
            if self.closed or token != self.generation or future is not self.job:
                return
            if not future.done():
                self.after(35, poll)
                return
            self.pending = False
            try:
                result = future.result()
                # Don't render the previous selection if async work arrives late.
                if result != self.current:
                    self.render(result)
            except (KeyError, ValueError, OSError, TypeError, RuntimeError, ImportError):
                self.render({"overall": "UNKNOWN", "headline": "未能读取本地核对资料",
                             "next_action": "检查内置图纸和发布包目录是否完整，再重新核对。"})
        poll()

    def render(self, result):
        self.current = result
        self.headline.set(str(result.get("headline") or state_name(result.get("overall"))))
        self.axes.set(f"文件字节：{state_name(result.get('file_check'))}"
                      f"　｜　构建证据：{state_name(result.get('build_evidence_check'))}"
                      "（不认证发布者）")
        evidence = {"real": "真实", "simulated": "模拟，不计实测", "mixed": "混合，不计实测"}
        rev = str(result.get("input_revision") or "")
        self.origin.set(
            f"证据来源：{evidence.get(result.get('evidence_kind'), '未知')}"
            + (f"　｜　输入标识：{rev[:12]}" if rev else "")
        )
        self.rows = signal_rows(result)
        for item in self.table.get_children():
            self.table.delete(item)
        for i, row in enumerate(self.rows):
            self.table.insert("", "end", iid=str(i), values=row[:4])
        if self.rows:
            self.table.selection_set("0")
        self.show_detail()
        recommendation = str(result.get("next_action") or "检查资料是否齐全，再重新核对。")
        replacement = result.get("replacement")
        if isinstance(replacement, str) and replacement and replacement not in recommendation:
            recommendation += f"（经核对的候选：{replacement}）"
        self.next_action.set(recommendation)

    def show_detail(self, _event=None):
        picked = self.table.selection()
        self.detail.set(self.rows[int(picked[0])][-1] if picked else "")

    def tick(self):
        if self.closed:
            return
        if self.winfo_ismapped():
            self.refresh()
        self.after(2300, self.tick)

    def close(self):
        self.closed = True
        self.pool.shutdown(wait=False, cancel_futures=True)
