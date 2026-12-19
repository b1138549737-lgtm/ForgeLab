"""Windows Tk/ttk evidence preview. Run from the ForgeLab checkout."""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from src.ui.checklist_view import ChecklistPane, default_materials
from src.ui.compatibility_view import CompatibilityPane, builtins
from src.ui.environment_view import EnvironmentPane
from src.ui.model import diagram_preview, package_preview
from src.ui.url_intake_view import UrlIntakePane
from src.ui.workbench import GuidePane, recommend

try:
    from src.ui.help_view import HelpPane
except ModuleNotFoundError as exc:
    if exc.name != "src.ui.help_view":
        raise
    HelpPane = None

REPO = Path(__file__).resolve().parents[2]
PALETTE = dict(bg="#eef3f9", card="#ffffff", ink="#172b45", dim="#50627a",
               blue="#215acd", tint="#e8f0ff", border="#d6e0ef")
STAMP_MS = 1700


def demo_ready(diagrams, packages, evidence_kind, inspect_package=package_preview):
    """A release directory or JSON alone is not enough to announce a usable demo."""
    if set(diagrams) != {"A", "B"} or set(packages) != {"A", "B"}:
        return False
    if evidence_kind not in {"real", "simulated"}:
        return False
    required = ("diagram.json", "capture.json", "export.net")
    if not all((path / name).is_file() for path in diagrams.values() for name in required):
        return False
    if evidence_kind == "real" and not all((path / "provenance.json").is_file() for path in diagrams.values()):
        return False
    for path in packages.values():
        result = inspect_package(path).result
        if (result.get("file_check") != "MATCH" or result.get("evidence_kind") != evidence_kind
                or result.get("build_evidence_check") != "PORTABLE_CONSISTENT"):
            return False
    return True


class Workbench:
    def __init__(self, window, *, public_demo=False, demo_root=None):
        self.window = window
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.generation = 0
        self.selected = None
        self.snapshot = None
        self.retired = False
        trusted_diagrams, trusted_packages = builtins(REPO)
        force_public = public_demo or demo_root is not None
        local_ready = not force_public and demo_ready(trusted_diagrams, trusted_packages, "real")
        self.use_public = not local_ready
        demo = Path(demo_root) if demo_root is not None else REPO / "examples" / "public" / "demo"
        self.public_diagrams = {r: demo / f"Diagram-{r}" for r in ("A", "B")}
        self.public_packages = {r: demo / f"Package-{r}" for r in ("A", "B")}
        self.demo_available = (demo_ready(self.public_diagrams, self.public_packages, "simulated")
                               if self.use_public else local_ready)
        packages = (self.public_packages if self.use_public else trusted_packages).values()
        self.names = {p.name: p for p in packages} if self.demo_available else {}
        self.context_kind = "materials"
        self.help = None
        self._help_signature = None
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
        for tracked in (self.checklist.summary, self.checklist.project_note, self.compatibility.input_label,
                        self.compatibility.headline, self.compatibility.origin, self.environment.head, self.url_intake.head):
            tracked.trace_add("write", self._state_changed)
        self._state_changed()

    def make(self):
        win = self.window
        win.title("ForgeLab · 复刻证据工作台")
        win.geometry("1020x720")
        win.minsize(850, 650)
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
        style.configure("Hero.TLabel", background=PALETTE["card"], foreground=PALETTE["ink"],
                        font=("Microsoft YaHei UI", 19, "bold"))
        style.configure("Eyebrow.TLabel", background=PALETTE["card"], foreground=PALETTE["blue"],
                        font=("Microsoft YaHei UI", 10, "bold"))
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
        ttk.Label(body, text="本地核对 · 不执行、不烧录 · 公开链接只在你点生成时读取",
                  style="Page.TLabel").pack(anchor="w", pady=(1, 14))
        style.configure("TNotebook", background=PALETTE["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=PALETTE["tint"], padding=(14, 7))
        style.map("TNotebook.Tab", background=[("selected", PALETTE["card"])])
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        self.guide = GuidePane(self.tabs, self.go, simulated_demo=self.use_public, demo_available=self.demo_available)
        self.tabs.add(self.guide, text="开始复刻")
        self.url_intake = UrlIntakePane(self.tabs, lambda: self.go("choose"), on_handoff=self.receive_url_draft)
        self.tabs.add(self.url_intake, text="链接下载清单")
        self.checklist = ChecklistPane(self.tabs, None if self.use_public else default_materials(REPO))
        self.tabs.add(self.checklist, text="开源资料清单")
        self.compatibility = CompatibilityPane(self.tabs, (self.public_diagrams["A"].parent if self.use_public else REPO))
        if self.use_public:
            self.compatibility.diagrams = self.public_diagrams
            self.compatibility.packages = self.public_packages
            self.compatibility.refresh(True)
        self.tabs.add(self.compatibility, text="配套核对")
        self.environment = EnvironmentPane(
            self.tabs, get_untrusted_roots=lambda: ((self.checklist.folder,) if self.checklist.folder else ())
        )
        self.tabs.add(self.environment, text="开发环境")
        if HelpPane is not None:
            self.help = HelpPane(self.tabs, context_provider=self.help_context)
            self.tabs.add(self.help, text="求助")
        self.tabs.select(self.guide)
        self.tabs.bind("<<NotebookTabChanged>>", self.tab_changed)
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

    def _state_changed(self, *_args):
        if self.retired:
            return
        summary = self.checklist.summary.get()
        selection = self.checklist.project_note.get()
        state = ("running" if summary.startswith("正在扫描") else
                 "failed" if summary.startswith("无法扫描") else
                 "selection" if selection == "请先选择" else "idle")
        report = self.compatibility.current
        proof = ("样例证据未就绪 · 请查看 README 的公开演示步骤。" if not self.demo_available else
                 "模拟样例 · 与真实实测分开。" if self.use_public else
                 "真实留存样例 · 只查发布包和两条信号。")
        if report and report.get("headline"):
            proof += " " + str(report["headline"])
        self.guide.render(recommend(context=self.context_kind, has_folder=self.checklist.folder is not None,
                                    scan_state=state, report=report),
                          source=summary, proof=proof, environment=self.environment.head.get())
        if self.help is not None:
            signature = self.help_context()
            if signature != self._help_signature:
                self._help_signature = signature
                self.help.invalidate_context()

    def go(self, route):
        if route in ("demo", "comparison"):
            if not self.demo_available:
                messagebox.showinfo(
                    "样例证据未就绪",
                    "当前副本没有完整的 A/B 实测输入或可核对的公开演示包。"
                    "请按 README 的「公开演示」命令生成合成样例，再重新打开软件。",
                    parent=self.window,
                )
                return
            self.context_kind = "demo"
            if route == "demo":
                # Starting this named demo is explicit; a recommendation never auto-selects B.
                self.compatibility.board.set("B")
                self.compatibility.firmware.set("A")
                self.compatibility.refresh(True)
            self.tabs.select(self.compatibility)
        elif route == "url":
            self.context_kind = "url"
            self.tabs.select(self.url_intake)
            self.url_intake.entry.focus_set()
        elif route == "environment":
            self.context_kind = "environment"
            self.tabs.select(self.environment)
        else:
            self.context_kind = "materials"
            self.tabs.select(self.checklist)
            if route == "choose":
                self.checklist.choose()
        self._state_changed()

    def tab_changed(self, _event=None):
        selected = self.tabs.select()
        if selected == str(self.checklist):
            self.context_kind = "materials"
        elif selected == str(self.compatibility):
            self.context_kind = "demo"
        elif selected == str(self.url_intake):
            self.context_kind = "url"
        elif selected == str(self.environment):
            self.context_kind = "environment"
        self._state_changed()

    def receive_url_draft(self, text):
        if self.context_kind != "url" or self.help is None or not self.help.adopt_local_draft(text):
            return False
        self.tabs.select(self.help)
        return True

    def help_context(self):
        """No path, original file content, username or model credential enters the handoff."""
        report = intake = environment = None
        if self.context_kind == "demo" and self.compatibility.current:
            src = self.compatibility.current
            pin_states = {"MATCH", "MISMATCH", "UNKNOWN", "NOT_EVALUATED"}
            report = {key: src.get(key) for key in ("overall", "evidence_kind")}
            rev = src.get("input_revision")
            if isinstance(rev, str) and re.fullmatch(r"[0-9a-f]{64}", rev):
                report["input_revision"] = rev
            for key in ("file_check", "build_evidence_check"):
                value = src.get(key)
                if isinstance(value, dict):
                    value = value.get("status")
                report[key] = {"status": value if value in pin_states | {"PORTABLE_CONSISTENT"} else "UNKNOWN"}
            report["signal_checks"] = [
                {"signal": row["signal"], "status": row["status"],
                 **{k: row[k] for k in ("diagram_gpio", "firmware_gpio") if type(row.get(k)) is int}}
                for row in src.get("signal_checks", ())
                if row.get("signal") in {"SDA", "SCL"} and row.get("status") in pin_states
            ]
        elif self.context_kind == "materials" and self.checklist.folder:
            if not self.checklist.summary.get().startswith(("正在扫描", "无法扫描")):
                statuses = {"已找到": "found", "待确认": "candidate", "缺失": "missing", "需注意": "attention"}
                # No titles from the imported directory become free text in the handoff.
                categories = {
                    "主控固件 · Project.hex", "主控源码 · Keil 工程", "语音固件 · CI-03T", "语音固件 · CI-03T OTA",
                    "语音固件 · SU-03T1", "语音固件 · SU-03T1 update", "物料清单", "结构外壳",
                    "本地原理图 / PCB 原工程", "随包工具和驱动", "原理图 / PCB 原工程", "源码入口", "固件候选",
                    "升级 / OTA 候选", "发布与构建记录", "外壳或 3D 模型", "说明材料", "随包程序 / 驱动"
                }
                intake = {
                    "requires_selection": self.checklist.project_note.get() == "请先选择",
                    "items": [{"title": title, "status": statuses[status]}
                              for title, status, _paths, _note in self.checklist.rows
                              if title in categories and status in statuses],
                }
        elif (self.context_kind == "environment" and not self.environment.pending
              and self.environment.job is not None and self.environment.intent.get() == "我准备重新编译"):
            allowed = {"NOT_REQUIRED", "NOT_FOUND", "FOUND_UNVERIFIED", "READY", "TIMEOUT", "INVALID_PATH", "ERROR"}
            rows = [{"id": key, "label": item["label"], "status": item["status"]}
                    for key, item in self.environment.details.items() if item.get("status") in allowed]
            if rows:
                environment = {"profile": self.environment.profile_id, "intent": "rebuild", "tools": rows}
        return dict(report=report, intake=intake, environment=environment,
                    source_revision=self.url_intake.generation if self.context_kind == "url" else None)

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
            if self.use_public:
                record = self.public_diagrams[self.board.get()] / "diagram.json"
                data = json.loads(record.read_text(encoding="utf-8-sig"))
                if data.get("evidence_kind") != "simulated":
                    raise ValueError("公开样例未明确标记为模拟")
            else:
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
        self.url_intake.close()
        if self.help is not None:
            self.help.close()
        self.pool.shutdown(wait=False, cancel_futures=True)
        for timer in self.window.tk.call("after", "info"):
            # Leave registered Tcl commands for their owning widgets to delete.
            self.window.tk.call("after", "cancel", timer)
        self.window.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Create Tk widgets; verify controls; close without EDA")
    parser.add_argument("--public-demo", action="store_true", help="Use synthetic public inputs; never load private imports")
    parser.add_argument("--demo-root", type=Path, help="Path to generated public synthetic inputs")
    parser.add_argument("--start-tab", choices=("home", "demo"), default="home",
                        help="Open home or begin the A/B comparison")
    args = parser.parse_args()
    win = tk.Tk()
    if args.smoke:
        win.withdraw()
    ui = Workbench(win, public_demo=args.public_demo, demo_root=args.demo_root)
    if not args.smoke:
        if args.start_tab == "demo":
            ui.go("demo")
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
        assert ui.tabs.select() == str(ui.guide), "beginner guide was not the first view"
        assert ui.guide.active.route in {"choose", "materials"}
        if ui.use_public:
            assert ui.checklist.folder is None, "public demo loaded private materials"
        if ui.demo_available:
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
        if ui.demo_available:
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
        ui.go("url")
        url = ui.url_intake
        assert ui.tabs.select() == str(url) and url.job is None
        url.analyzer = lambda link, *, pasted_text=None: {
            "title": "合成网页条目（界面测试，不联网）", "source_status": "snapshot",
            "public_excerpt": "作者说明：V2.0 必须下载对应原理图、PCB工程。提取码：x123",
            "items": [{"title": "可复刻资料", "priority": "required",
                       "url": "https://example.com/material", "note": "只测展示"}],
            "next_action": "自行确认项目版本后下载。",
        }
        url.url.set("https://example.com/project")
        assert not url.table.get_children()
        url.start()
        cutoff = time.monotonic() + 5
        while url.pending and time.monotonic() < cutoff:
            win.update()
            time.sleep(.025)
        assert len(url.table.get_children()) == 1 and "本地版本快照" in url.head.get()
        assert url.link.get() == "https://example.com/material"
        assert not url.preview_ai.instate(["disabled"])
        review = url.open_excerpt_draft()
        review.withdraw()
        assert review.draft_stamp and review.draft.get("1.0", "end-1c")
        assert "本地版本快照" in review.fields["project_text"].get("1.0", "end-1c")
        assert "x123" not in review.fields["project_text"].get("1.0", "end-1c")
        review.destroy()
        url.url.set("https://example.com/another")
        assert not url.table.get_children() and not url.link.get()
        assert url.preview_ai.instate(["disabled"])
        url.url.set("")
        assert not url.paste.instate(["disabled"]) and url.read.instate(["disabled"])
        dialog = url.paste_dialog()
        dialog.withdraw()
        dialog.fields["project_text"].insert("1.0", "作者说明：V2.0 必须下载对应原理图、PCB工程。")
        dialog.fields["video_text"].insert("1.0", "B站教程：这里是装配演示，网盘需登录，看不到目录。")
        dialog.fields["disk_text"].insert("1.0", "网盘可见文件名：V2.0-结构外壳.step")
        dialog.generate()
        assert dialog.draft_stamp is not None and dialog.draft.get("1.0", "end-1c")
        dialog.checklist()
        cutoff = time.monotonic() + 5
        while url.pending and time.monotonic() < cutoff:
            win.update()
            time.sleep(.025)
        assert url.current and url.current["source_status"] == "pasted", url.head.get()
        assert len(url.rows) >= 2 and any(row.source for row in url.rows), url.rows
        print(f"Tk {win.tk.call('info','patchlevel')} smoke PASS; URL pane=offline snapshot/render/reset; "
              "multi-source=offline/no URL/editable draft; public excerpt=editable/redacted/reset; simulated rows=2; "
              f"packages={len(ui.names)}; material rows={len(ui.checklist.rows)}; F04={f04}")
    finally:
        ui.close()


if __name__ == "__main__":
    main()
