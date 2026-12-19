"""Windows Tk/ttk evidence preview. Run from the ForgeLab checkout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from src.ui.checklist_view import ChecklistPane, default_materials
from src.ui.compatibility_view import CompatibilityPane
from src.ui.environment_view import EnvironmentPane
from src.ui.model import demo_packages, diagram_preview, package_preview

REPO = Path(__file__).resolve().parents[2]
PALETTE = dict(bg="#eef3f9", card="#ffffff", ink="#172b45", dim="#50627a",
               blue="#215acd", tint="#e8f0ff", border="#d6e0ef")
STAMP_MS = 1700


class Workbench:
    def __init__(self, window):
        self.window = window
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.generation = 0
        self.selected = None
        self.snapshot = None
        self.retired = False
        self.names = {p.name: p for p in demo_packages(REPO)}
        self.package = tk.StringVar()
        self.board = tk.StringVar(value="A")
        self.package_state = tk.StringVar(value="先选一个固件发布包")
        self.file_state = tk.StringVar(value="—")
        self.build_state = tk.StringVar(value="—")
        self.more = tk.StringVar(value="")
        self.notice = tk.StringVar(value="尚未选择发布包。")
        self.make()
        self.show_diagram()
        if self.names:
            self.package.set(next(iter(self.names)))
            self.choose_demo()
        self.window.after(STAMP_MS, self.tick)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

    def make(self):
        win = self.window
        win.title("ForgeLab · 复刻证据工作台")
        win.geometry("1000x705")
        win.minsize(820, 600)
        win.configure(background=PALETTE["bg"])
        style = ttk.Style(win)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10))
        style.configure("Page.TFrame", background=PALETTE["bg"])
        style.configure("Card.TFrame", background=PALETTE["card"])
        style.configure("Page.TLabel", background=PALETTE["bg"], foreground=PALETTE["ink"])
        style.configure("Title.TLabel", background=PALETTE["bg"], foreground=PALETTE["ink"],
                        font=("Microsoft YaHei UI", 23, "bold"))
        style.configure("Card.TLabel", background=PALETTE["card"], foreground=PALETTE["ink"])
        style.configure("Heading.TLabel", background=PALETTE["card"], foreground=PALETTE["ink"],
                        font=("Microsoft YaHei UI", 13, "bold"))
        style.configure("Hint.TLabel", background=PALETTE["card"], foreground=PALETTE["dim"])
        style.configure("Accent.TButton", background=PALETTE["blue"], foreground="white", padding=(13, 7))
        style.map("Accent.TButton", background=[("active", "#174596")])
        style.configure("TButton", padding=(10, 5))
        style.configure("Treeview", rowheight=29, fieldbackground=PALETTE["card"], foreground=PALETTE["ink"])
        style.configure("Treeview.Heading", background=PALETTE["tint"], foreground=PALETTE["ink"])
        body = ttk.Frame(win, padding=(24, 17), style="Page.TFrame")
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="ForgeLab  复刻证据工作台", style="Title.TLabel").pack(anchor="w")
        ttk.Label(body, text="本地只读   ·   仅核对有证据的样例项目   ·   不烧录、不联网",
                  style="Page.TLabel").pack(anchor="w", pady=(1, 14))
        style.configure("TNotebook", background=PALETTE["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=PALETTE["tint"], padding=(14, 7))
        style.map("TNotebook.Tab", background=[("selected", PALETTE["card"])])
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        self.checklist = ChecklistPane(self.tabs, default_materials(REPO))
        self.tabs.add(self.checklist, text="开源资料清单")
        self.compatibility = CompatibilityPane(self.tabs, REPO)
        self.tabs.add(self.compatibility, text="配套核对")
        self.environment = EnvironmentPane(
            self.tabs, get_untrusted_roots=lambda: ((self.checklist.folder,) if self.checklist.folder else ())
        )
        self.tabs.add(self.environment, text="开发环境")
        self.tabs.select(self.compatibility)
        evidence = ttk.Frame(self.tabs, padding=(10, 10), style="Page.TFrame")
        self.tabs.add(evidence, text="固件和图纸证据预览")

        fw = ttk.Frame(evidence, padding=(16, 12), style="Card.TFrame")
        fw.pack(fill="x", pady=(0, 9))
        ttk.Label(fw, text="01  固件发布包", style="Heading.TLabel").pack(anchor="w")
        opts = ttk.Frame(fw, style="Card.TFrame")
        opts.pack(fill="x", pady=(6, 5))
        combo = ttk.Combobox(opts, textvariable=self.package, values=list(self.names), state="readonly", width=24)
        combo.pack(side="left", padx=(0, 7))
        combo.bind("<<ComboboxSelected>>", self.choose_demo)
        ttk.Button(opts, text="选择发布包目录…", command=self.choose_folder, style="Accent.TButton").pack(side="left")
        ttk.Button(opts, text="重新检查", command=lambda: self.refresh(True)).pack(side="left", padx=(8, 0))
        self.status(fw, "当前输入", self.package_state)
        self.status(fw, "文件字节", self.file_state)
        self.status(fw, "构建证据", self.build_state)
        ttk.Label(fw, textvariable=self.more, style="Hint.TLabel", wraplength=755).pack(anchor="w", pady=(3, 0))

        eda = ttk.Frame(evidence, padding=(16, 12), style="Card.TFrame")
        eda.pack(fill="x", pady=(0, 9))
        header = ttk.Frame(eda, style="Card.TFrame")
        header.pack(fill="x", pady=(0, 5))
        ttk.Label(header, text="02  图纸端点示例 · 模拟网表", style="Heading.TLabel").pack(side="left")
        combo = ttk.Combobox(header, textvariable=self.board, values=("A", "B"), state="readonly", width=5)
        combo.pack(side="right")
        combo.bind("<<ComboboxSelected>>", self.show_diagram)
        self.table = ttk.Treeview(eda, columns=("signal", "screen", "net", "module", "gpio"), show="headings", height=2)
        for col, caption, width in zip(self.table["columns"],
                                       ("信号", "屏端", "网络", "模组/物理脚", "GPIO"),
                                       (65, 100, 130, 240, 70)):
            self.table.heading(col, text=caption)
            self.table.column(col, width=width, anchor="w")
        self.table.pack(fill="x")
        self.diagram_hint = tk.StringVar(value="模拟解析 ≠ 真实 EDA 导出，也不会与上方固件自动配对。")
        ttk.Label(eda, textvariable=self.diagram_hint, style="Hint.TLabel", wraplength=755).pack(anchor="w", pady=(5, 0))

        foot = ttk.Frame(evidence, padding=(16, 9), style="Card.TFrame")
        foot.pack(fill="x")
        ttk.Button(foot, text="复制补件问题", command=self.copy_question).pack(side="right")
        ttk.Label(foot, textvariable=self.notice, style="Hint.TLabel", wraplength=580).pack(side="left")

    @staticmethod
    def status(parent, title, variable):
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=1)
        ttk.Label(row, text=title, width=11, style="Hint.TLabel").pack(side="left")
        ttk.Label(row, textvariable=variable, style="Card.TLabel", wraplength=690).pack(side="left")

    def choose_demo(self, _event=None):
        if self.package.get() in self.names:
            self.select(self.names[self.package.get()])

    def choose_folder(self):
        name = filedialog.askdirectory(parent=self.window, title="选择包含 BuildManifest.json 的发布包文件夹")
        if name:
            self.package.set("")
            self.select(Path(name))

    def select(self, path):
        self.selected = path
        self.refresh(True)

    def refresh(self, reset=False):
        if self.selected is None or self.retired:
            return
        if reset:
            self.generation += 1
            self.snapshot = None
            self.package_state.set(self.selected.name)
            self.file_state.set("检查中…")
            self.build_state.set("检查中…")
            self.more.set("")
            self.notice.set("正在读取当前目录中的发布证据。")
        else:
            old = getattr(self, "job", None)
            if old is not None and not old.done():
                return
        token = self.generation
        previous = getattr(self, "job", None)
        if previous is not None:
            previous.cancel()
        future = self.pool.submit(package_preview, self.selected)
        self.job = future

        def poll():
            if self.retired or token != self.generation or future is not self.job:
                return
            if not future.done():
                self.window.after(35, poll)
                return
            if future.cancelled():
                return
            outcome = future.result()
            if self.snapshot == outcome.snapshot and not reset and outcome.snapshot:
                return
            if self.snapshot and outcome.snapshot != self.snapshot:
                self.notice.set("同一路径下的证据内容已变化；下列是重新读取的结果。")
            else:
                self.notice.set("当前只核对这一包的文件与构建摘要；不判断它是否适配图纸。")
            self.snapshot = outcome.snapshot
            result = outcome.result
            if "error" in result:
                self.file_state.set("未核对")
                self.build_state.set("未知")
                self.more.set("无法完整读取发布包：" + result["error"][:240])
                return
            kind = dict(real="构建记录标为真实", simulated="模拟", mixed="混合", unknown="来源未知")
            self.package_state.set(f"{self.selected.name}  ·  {kind.get(result['evidence_kind'], '来源未知')}")
            files = {"MATCH": "当前字节与清单指纹相符", "MISMATCH": "当前字节与清单指纹不同",
                     "UNKNOWN": "未知：缺少可核对文件或指纹"}
            self.file_state.set(files[result["file_check"]])
            ok = result["build_evidence_check"] == "PORTABLE_CONSISTENT"
            self.build_state.set("便携构建摘要内部一致（不认证发布者）" if ok else "未知：缺少或未通过摘要校验")
            if "actual_sha256" in result:
                self.more.set("当前 SHA-256  " + result["actual_sha256"])
            else:
                self.more.set((result.get("file_reason") or result.get("evidence_reason") or "")[:240])
        poll()

    def tick(self):
        if self.retired:
            return
        self.refresh()
        self.window.after(STAMP_MS, self.tick)

    def show_diagram(self, _event=None):
        for row in self.table.get_children():
            self.table.delete(row)
        try:
            data = diagram_preview(REPO, self.board.get())
            for signal in data["signals"]:
                screen, module = signal["screen"], signal["mcu"]
                self.table.insert("", "end", values=(
                    signal["signal"], f"{screen['ref'] or '—'}.{screen['pin'] or '—'}",
                    signal["net_name"] or "未知",
                    f"{module['part_number'] or '未知'} · {module['pad'] or '—'}",
                    "未知" if signal["gpio"] is None else signal["gpio"],
                ))
            self.diagram_hint.set("模拟解析 ≠ 真实 EDA 导出，也不会与上方固件自动配对。")
        except (ValueError, OSError, KeyError, TypeError) as exc:
            self.diagram_hint.set("模拟样例无法读取：" + str(exc)[:190])

    def copy_question(self):
        self.window.clipboard_clear()
        self.window.clipboard_append(
            "我想确认这份固件对应哪一版开源硬件。能提供目标板卡修订版、发布说明、"
            "原始应用 BIN、同次构建清单，以及能说明 SDA/SCL 生效配置的便携构建摘要吗？"
        )
        self.notice.set("已复制补件问题；未打开网页或发送网络请求。")

    def close(self):
        self.retired = True
        self.checklist.close()
        self.compatibility.close()
        self.environment.close()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.window.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Create Tk widgets; verify controls; close without EDA")
    args = parser.parse_args()
    win = tk.Tk()
    if args.smoke:
        win.withdraw()
    ui = Workbench(win)
    if not args.smoke:
        win.mainloop()
        return
    try:
        import time
        cutoff = time.monotonic() + 7
        while ((ui.names and ui.file_state.get() == "检查中…")
               or (ui.checklist.folder and ui.checklist.summary.get().startswith("正在扫描"))
               or ui.compatibility.pending) and time.monotonic() < cutoff:
            win.update()
            time.sleep(.025)
        assert len(ui.table.get_children()) == 2, "A did not display two signals"
        first = ui.table.item(ui.table.get_children()[0], "values")[-1]
        ui.board.set("B")
        ui.show_diagram()
        assert first != ui.table.item(ui.table.get_children()[0], "values")[-1], "B change not rendered"
        if ui.names:
            assert ui.file_state.get() == "当前字节与清单指纹相符", ui.file_state.get()
        if ui.checklist.folder:
            assert ui.checklist.rows, ui.checklist.summary.get()
            assert "选择" not in ui.checklist.summary.get(), "materials not rendered"
            assert ui.checklist.next_action.get(), "missing next action"
        assert ui.environment.intent.get() == "查看现成包"
        assert ui.environment.job is None, "viewing release packages must not inspect tools"
        pane = ui.compatibility
        f04 = "-"
        if all(path.is_dir() for path in (*pane.diagrams.values(), *pane.packages.values())):
            assert pane.current and pane.current["overall"] == "SIGNAL_CONFLICT", pane.current
            assert len(pane.table.get_children()) == 2
            wrong = pane.current["input_revision"]
            assert pane.firmware.get() == "A", "recommendation was applied automatically"
            pane.firmware.set("B")
            pane.refresh(True)
            assert not pane.table.get_children(), "old verdict still visible"
            cutoff = time.monotonic() + 7
            while pane.pending and time.monotonic() < cutoff:
                win.update()
                time.sleep(.025)
            assert pane.current and pane.current["overall"] == "SCOPED_MATCH", pane.current
            assert wrong != pane.current["input_revision"], "input identity did not change"
            f04 = "B/A conflict -> B/B scoped match"
        print(f"Tk {win.tk.call('info','patchlevel')} smoke PASS; simulated rows=2; "
              f"packages={len(ui.names)}; material rows={len(ui.checklist.rows)}; F04={f04}")
    finally:
        ui.close()


if __name__ == "__main__":
    main()
