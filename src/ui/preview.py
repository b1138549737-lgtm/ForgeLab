"""Windows Tk/ttk evidence preview. Run from the ForgeLab checkout."""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from src.ui.coach import Coach
from src.ui.studio import Studio
from src.ui.checklist_view import ChecklistPane
from src.ui.compatibility_view import CompatibilityPane, builtins
from src.ui.environment_view import EnvironmentPane
from src.ui.model import diagram_preview, package_preview
from src.ui.url_intake_view import UrlIntakePane
from src.ui.workbench import GuidePane, recommend, window_fit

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
        self.context_kind = "coach"
        self.help = None
        self._last_tab = None
        self._help_return_tab = None
        self._help_signature = None
        self.package = tk.StringVar()
        self.board = tk.StringVar(value="A")
        self.package_state = tk.StringVar(value="先选一个固件发布包")
        self.file_state = tk.StringVar(value="—")
        self.build_state = tk.StringVar(value="—")
        self.more = tk.StringVar(value="")
        self.notice = tk.StringVar(value="尚未选择发布包。")
        self.make()
        self.studio = Studio(window, self)
        self.show_studio()
        self.show_diagram()
        if self.names:
            self.package.set(next(iter(self.names)))
            self.choose_demo()
        self.window.after(STAMP_MS, self.tick)
        self.window.protocol("WM_DELETE_WINDOW", self.request_close)
        for tracked in (self.checklist.summary, self.checklist.project_note, self.compatibility.input_label,
                        self.compatibility.headline, self.compatibility.origin, self.environment.head, self.url_intake.head):
            tracked.trace_add("write", self._state_changed)
        self._state_changed()

    def make(self):
        win = self.window
        win.title("ForgeLab · 开源硬件复刻助手")
        size,minimum=window_fit(win.winfo_screenwidth(),win.winfo_screenheight())
        win.geometry(f"{size[0]}x{size[1]}")
        win.minsize(*minimum)
        win.configure(background=PALETTE["bg"])
        style = ttk.Style(win)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10))
        style.configure("Page.TFrame", background=PALETTE["bg"])
        style.configure("Card.TFrame", background=PALETTE["card"])
        style.configure("Page.TLabel", background=PALETTE["bg"], foreground=PALETTE["ink"])
        style.configure("Title.TLabel", background=PALETTE["bg"], foreground=PALETTE["ink"],
                        font=("Microsoft YaHei UI", 20, "bold"))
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
        body = ttk.Frame(win, padding=(16, 12), style="Page.TFrame")
        self.body = body
        body.pack(fill="both", expand=True)
        toolbar=ttk.Frame(body,style="Page.TFrame")
        toolbar.pack(fill="x",pady=(0,6))
        ttk.Label(toolbar,text="ForgeLab",style="Title.TLabel").pack(side="left")
        ttk.Button(toolbar, text="← 项目计划", command=self.show_studio, style="Accent.TButton").pack(side="left", padx=12)
        self.advanced_button=ttk.Menubutton(toolbar,text="高级工具")
        self.advanced_menu=tk.Menu(self.advanced_button,tearoff=False)
        self.advanced_button.configure(menu=self.advanced_menu)
        self.advanced_button.pack(side="right")
        self.parts_button = ttk.Button(toolbar, text="整理回答中的物料…", command=self.answer_to_parts)
        self.resume_button = ttk.Button(toolbar, text="← 回到复刻陪练", command=lambda:self.go("coach"))
        self.back_button=ttk.Button(toolbar,text="返回项目向导",command=self.return_from_help)
        self.top_hint=tk.StringVar(value="从一个项目链接开始；已有文件则打开本地资料。")
        hint=ttk.Label(body,textvariable=self.top_hint,style="Page.TLabel",wraplength=700)
        hint.pack(anchor="w",pady=(0,8))
        body.bind("<Configure>",lambda e:hint.configure(wraplength=max(160,e.width-42)))
        style.configure("TNotebook", background=PALETTE["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=PALETTE["tint"], padding=(12, 6))
        style.map("TNotebook.Tab", background=[("selected", PALETTE["card"])])
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        self.tabs.enable_traversal()
        self.coach = Coach(self.tabs, self.go, self.coach_ask, self.coach_inputs, self._state_changed)
        self.tabs.add(self.coach, text="复刻陪练", underline=0)
        self.guide = GuidePane(self.tabs, self.go, simulated_demo=self.use_public, demo_available=self.demo_available)
        self.url_intake = UrlIntakePane(self.tabs, lambda: self.go("choose"), on_handoff=self.receive_url_draft,
                                        on_ai_review=self.receive_url_review)
        self.tabs.add(self.url_intake, text="项目向导",underline=0)
        self.checklist = ChecklistPane(self.tabs)
        self.tabs.add(self.checklist, text="本地资料",underline=0)
        self.compatibility = CompatibilityPane(self.tabs, (self.public_diagrams["A"].parent if self.use_public else REPO))
        if self.use_public:
            self.compatibility.diagrams = self.public_diagrams
            self.compatibility.packages = self.public_packages
            self.compatibility.refresh(True)
        self.environment = EnvironmentPane(
            self.tabs, get_untrusted_roots=lambda: ((self.checklist.folder,) if self.checklist.folder else ())
        )
        if HelpPane is not None:
            self.help = HelpPane(self.tabs, context_provider=self.help_context)
            self.tabs.add(self.help,text="AI 助手",underline=0)
        evidence = self.evidence = ttk.Frame(self.tabs, padding=(10, 10), style="Page.TFrame")
        advanced=(
            ("工具总览","overview",self.guide),
            ("配套核对","comparison",self.compatibility),
            ("开发环境","environment",self.environment),
            ("固件和图纸证据预览","evidence",self.evidence),
        )
        self.advanced_tabs=tuple(pane for _,_,pane in advanced)
        for label,route,pane in advanced:
            self.tabs.add(pane,text=label)
            self.tabs.hide(pane)
            self.advanced_menu.add_command(label=label,command=lambda key=route:self.go(key))
        self.advanced_menu.add_separator()
        self.advanced_menu.add_command(label="运行 A/B 错包样例",command=lambda:self.go("demo"))
        self.tabs.select(self.coach)
        self._last_tab=self.coach
        self.top_hint.set("从你现在的位置开始。进度可保存，项目检查和实物观察分开记录。")
        self.tabs.bind("<<NotebookTabChanged>>",self.tab_changed)
        win.bind("<Control-l>",self.jump_to_url)
        win.bind("<Map>",lambda e:win.after_idle(self._focus_url_if_active) if e.widget is win else None,add="+")
        win.after_idle(self._focus_url_if_active)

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

    def coach_inputs(self):
        # Never include a local file path or project name in an automatic handoff.
        result = {}
        web = getattr(self, "url_intake", None)
        local = getattr(self, "checklist", None)
        if web and web.current and not web.pending:
            from src.web_intake import sanitize_ai_materials
            clues = []
            parts = []
            for card in ("material", "download", "tutorial"):
                for row in web.wizard.cards.get(card, {}).get("items", [])[:3]:
                    note = str(row.get("note", ""))[:230]
                    if card == "material" and note:
                        parts.append(sanitize_ai_materials(note))
                    clues.append(str(row.get("title", ""))[:55] + " " + note)
            if clues:
                result["web"] = (web.generation, web.head.get()[:90],
                    sanitize_ai_materials(web.source_badge.get() + " · " + " / ".join(clues))[:1200],
                    "\n".join(parts))
        if local and local.rows and local.project_note.get() != "请先选择":
            # Use only allowlisted categories, never names supplied by an imported project.
            from src.ui.coach import inventory_summary
            result["local"] = (local.generation, "本地目录 · " + local.summary.get()[:70],
                               inventory_summary(local.rows))
        return result

    def refresh_coach_sources(self):
        if not self.retired and self.tabs.select() == str(self.coach):
            self.coach.paint()

    def coach_ask(self, text):
        if self.help is None or not self.help.adopt_local_draft(text):
            self.coach.status.set("AI 助手有未清空的草稿或正在工作。请先处理原草稿。")
            return
        self.show_tab(self.help)

    def show_studio(self):
        self.body.pack_forget()
        self.studio.pack(fill="both",expand=True)
        if self.studio.field.winfo_exists():
            self.studio.field.focus_set()

    def leave_studio(self,route):
        self.studio.pack_forget()
        self.body.pack(fill="both",expand=True)
        self.go(route)

    def request_close(self):
        if not self.studio.confirm_loss():
            return
        if self.coach.dirty:
            answer = messagebox.askyesnocancel("保存这次复刻？",
                "要将进度和手填笔记存到本地吗？选“否”会丢弃未保存的修改。", parent=self.window)
            if answer is None or (answer and not self.coach.save()):
                return
        self.close()

    def _state_changed(self, *_args):
        if self.retired:
            return
        if self.coach.attached:
            self.coach.check_inputs()
        if self.context_kind == "coach" and _args and self.tabs.select() == str(self.coach):
            # A scan may have completed after the user returned to this tab.
            if _args[0] in (str(self.checklist.summary), str(self.url_intake.head)):
                self.window.after_idle(self.refresh_coach_sources)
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
        if route == "coach":
            self.show_tab(self.coach)
        elif route in ("demo", "comparison"):
            if route=="demo" and not self.demo_available:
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
            self.show_tab(self.compatibility)
        elif route == "url":
            self.context_kind = "url"
            self.show_tab(self.url_intake)
            self.window.after_idle(self._focus_url_if_active)
        elif route == "environment":
            self.context_kind = "environment"
            self.show_tab(self.environment)
        elif route == "overview":
            self.show_tab(self.guide)
        elif route == "evidence":
            self.context_kind="evidence"
            self.show_tab(self.evidence)
        elif route == "help":
            if self.help is not None:
                self.show_tab(self.help)
        else:
            self.context_kind = "materials"
            self.show_tab(self.checklist)
            if route == "choose":
                self.checklist.choose()
        self._state_changed()

    def show_tab(self,pane):
        if self.tabs.tab(pane,"state")=="hidden":
            self.tabs.add(pane)
        self.tabs.select(pane)
        self.tab_changed()

    def visible_tabs(self):
        return tuple(self.tabs.tab(tab,"text") for tab in self.tabs.tabs()
                     if self.tabs.tab(tab,"state")!="hidden")

    def _focus_url_if_active(self):
        if self.retired or self.tabs.select()!=str(self.url_intake):
            return
        focus=getattr(self.url_intake,"focus_url",None)
        if focus is not None:
            focus()
        else:
            self.url_intake.entry.focus_set()

    def jump_to_url(self,_event=None):
        if self.studio.winfo_manager():
            if not self.studio.job:
                if not self.studio.field.winfo_exists():
                    self.studio.home()
                self.studio.field.focus_set()
                self.studio.field.selection_range(0,"end")
        else:
            self.go("url")
        return "break"

    def answer_to_parts(self):
        if self._help_return_tab is self.coach and self.coach.book.key == "parts":
            answer = self.help.answer.get("1.0", "end-1c").strip()
            self.return_from_help()
            self.coach.paste_list(answer)

    def return_from_help(self):
        target=self._help_return_tab or self.url_intake
        if target is self.url_intake:
            self.go("url")
        else:
            self.show_tab(target)

    def tab_changed(self, _event=None):
        selected=self.tabs.select()
        if not selected or self.retired:
            return
        current=self.tabs.nametowidget(selected)
        self.parts_button.pack_forget()
        self.resume_button.pack_forget()
        if current is not self.coach and current is not self.help:
            self.resume_button.pack(side="right", padx=9)
        previous=self._last_tab
        self._last_tab=current
        # Advanced panels stay mounted, preserving work, but appear only while in use.
        for pane in self.advanced_tabs:
            if pane is not current and self.tabs.tab(pane,"state")!="hidden":
                self.tabs.hide(pane)
        if self.help is not None and current is self.help:
            if previous is not None and previous is not self.help:
                self._help_return_tab=previous
            target=self._help_return_tab
            if target is self.coach and self.coach.book.key == "parts":
                self.parts_button.pack(side="right", padx=5)
            self.back_button.configure(text=("返回复刻陪练" if target is self.coach else
                "返回本地资料" if target is self.checklist else
                "返回项目向导" if target in (None,self.url_intake) else "返回上一步"))
            self.back_button.pack(side="right",padx=(0,8))
            self.top_hint.set("网页 AI 可直接复制；在 ForgeLab 里问 AI 需自备密钥，每次发送都要确认。")
        else:
            self.back_button.pack_forget()
            if current is self.coach:
                self.context_kind = "coach"
                self.top_hint.set("从你现在的位置开始。进度可保存，项目检查和实物观察分开记录。")
                if previous is not current:
                    self.coach.paint()
            elif current is self.checklist:
                self.context_kind="materials"
                self.top_hint.set("只清点文件，不运行程序。确认项目后，回到复刻陪练添加资料摘要。")
            elif current is self.compatibility:
                self.context_kind="demo"
                self.top_hint.set("高级工具：核对固件与图纸；显示的是证据，不代表硬件实测。")
            elif current is self.url_intake:
                self.context_kind="url"
                self.top_hint.set("读取公开说明后，回到复刻陪练关联资料。实际文件请在本地资料里查看。")
                if previous is not current:
                    self.window.after_idle(self._focus_url_if_active)
            elif current is self.environment:
                self.context_kind="environment"
                self.top_hint.set("高级工具：需要自己编译时，再检查开发环境。")
            elif current is self.evidence:
                self.context_kind="evidence"
                self.top_hint.set("高级工具：查看选定固件包或样例图纸的证据。")
            else:
                self.top_hint.set("高级工具：可回项目向导继续复刻，或查看样例学习证据核对。")
        self._state_changed()

    def receive_url_draft(self, text):
        if self.context_kind != "url" or self.help is None or not self.help.adopt_local_draft(text):
            return False
        self.show_tab(self.help)
        return True

    def receive_url_review(self, review):
        if self.context_kind != "url" or self.help is None or not self.help.adopt_evidence_review(review):
            return False
        self.show_tab(self.help)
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
                    source_revision=(self.url_intake.generation if self.context_kind == "url" else
                                     ("coach", self.coach.revision) if self.context_kind == "coach" else None))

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
        self.studio.stop()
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
                        help="Open replication coach (home) or begin the A/B comparison")
    args = parser.parse_args()
    win = tk.Tk()
    if args.smoke:
        win.withdraw()
    ui = Workbench(win, public_demo=args.public_demo, demo_root=args.demo_root)
    if not args.smoke:
        if args.start_tab == "demo":
            ui.leave_studio("demo")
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
        assert ui.studio.winfo_manager() and not ui.studio.job and not ui.studio.url.get()
        from src.ui.url_intake_view import run_intake
        ui.studio.load(run_intake("", "桌面时钟 材料清单：开发板和 OLED 屏。固件：clock.bin"))
        assert len(ui.studio.plan["groups"]) == 5
        from src.ui.procurement import Procurement
        from src.ui.question import Question
        from src.intake.bom_file import decode_file
        ui.studio.imported=decode_file("demo.csv",b"Model,Qty\nABC123,2")
        inventory=Procurement(ui.studio)
        assert inventory.rows[0]["qty"]==2
        inventory.close()
        ui.studio.imported=[]
        Question(ui.studio).close()
        from openpyxl.xml import DEFUSEDXML
        assert DEFUSEDXML
        from src.web_intake.plan import PHASES
        p=ui.studio.plan
        ui.studio.apply(json.dumps({"id":p["id"], "steps":{
            name:{"依据":prefix+"1","先做":"先看原文","达标":"找到同版说明","待问":"有资料吗？"}
            for prefix,name in zip("ABCDE",PHASES)}}))
        assert ui.studio.ai[0][0].startswith("1.1") and not ui.studio.checked
        assert ui.studio.ai[2][0]=="缺资料"
        for phase in range(5):
            ui.studio.select(phase)
        print("Generic plan PASS (simulated reply, missing evidence remains local)")
        ui.studio.select(2)
        assert ui.studio.index == 2
        from src.web_intake import _snapshot
        from src.ui.analysis_dialog import AnalysisDialog
        ui.studio.load(_snapshot("离线窗口验证"))
        assert len(ui.studio.plan["facts"]) == 27
        assert ui.studio.data["source_status"] == "snapshot"
        ui.studio.configure_project("CI-03T",True)
        assert "jx_ci_03t_firmware.bin" in ui.studio.plan["prompt"]
        ui.studio.configure_project("SU-03T1",False)
        assert "jx_ci_03t_firmware.bin" not in ui.studio.plan["prompt"]
        ai_window=AnalysisDialog(ui.studio)
        ai_window.preview(web=True)
        ai_window.close()
        ui.studio.apply(json.dumps(dict(id=ui.studio.plan["id"],
                        steps=[[f"{i}.1","模拟回复"] for i in range(1,6)],parts=["SG90"])))
        assert len(ui.studio.ai)==5 and not ui.studio.checked
        from src.ui.files_dialog import LocalInventory, FilesDialog, MAIN
        ui.studio.inventory=LocalInventory.from_scan(Path("synthetic"),dict(items=[
            dict(title=MAIN,status="candidate",evidence=["sample/Project.hex"])]))
        dialog=FilesDialog(ui.studio)
        dialog.close()
        assert "Project.hex" in ui.studio.local_clue("4.2")
        ui.studio.inventory=None
        print("Studio inventory PASS (synthetic names only)")
        print("Studio desktop pet PASS; offline snapshot; voice variants; web AI preview; simulated advice")
        ui.studio.leave("coach")
        assert ui.tabs.select() == str(ui.coach), "coach navigation failed"
        assert ui.context_kind == "coach" and not ui.url_intake.pending
        ui.coach.advance(3)
        ui.coach.advance(0)
        assert ui.coach.book.key == "black"
        ui.coach.ask_here()
        assert ui.tabs.select() == str(ui.help) and ui.help.run is None
        assert "写入工具" in ui.help.draft.get("1.0", "end-1c")
        ui.return_from_help()
        assert ui.tabs.select() == str(ui.coach)
        ui.coach.back()
        ui.coach.back()
        assert ui.coach.book.key == "start"
        ui.go("url")
        assert ui.tabs.select() == str(ui.url_intake)
        assert ui.visible_tabs() == ("复刻陪练","项目向导","本地资料","AI 助手"), ui.visible_tabs()
        assert ui.context_kind=="url" and ui.url_intake.job is None and not ui.url_intake.pending
        assert ui.guide.active.route=="url"
        assert ui.url_intake.primary_mode=="read" and "网址" in ui.url_intake.intro_hint.get()
        assert ui.url_intake.read["text"]=="读取项目" and not ui.url_intake.advanced
        ui.go("environment")
        assert ui.tabs.select()==str(ui.environment) and "开发环境" in ui.visible_tabs()
        ui.go("help")
        assert tuple(ui.help.tabs.tab(t,"text") for t in ui.help.tabs.tabs()) == (
            "网页 AI（无需密钥）","软件内 AI（自填密钥）","Codex / OpenCode（MCP）")
        assert ui.back_button["text"]=="返回上一步"
        ui.return_from_help()
        assert ui.tabs.select()==str(ui.environment)
        assert ui.jump_to_url()=="break"
        assert ui.visible_tabs()==("复刻陪练","项目向导","本地资料","AI 助手")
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
            "source_url": "https://github.com/example/board",
            "public_excerpt": "作者说明：V2.0 必须下载对应原理图、PCB工程。提取码：x123",
            "items": [
                {"title": "同版物料清单 BOM", "priority": "required", "url": "https://example.com/material",
                 "note": "实际下单前先核对板版。"},
                {"title": "同版固件资料", "priority": "required",
                 "url": "https://github.com/example/board/releases/download/v2.0/app.bin",
                 "action_url": "https://github.com/example/board/releases/download/v2.0/app.bin",
                 "access_kind": "direct_artifact", "authorship": "linked_by_source"},
                {"title": "视频教程", "priority": "optional",
                 "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                 "action_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                 "access_kind": "tutorial", "authorship": "linked_by_source"}
            ],
            "next_action": "自行确认项目版本后下载。",
        }
        url.url.set("https://example.com/project")
        assert not url.table.get_children()
        url.start()
        cutoff = time.monotonic() + 5
        while url.pending and time.monotonic() < cutoff:
            win.update()
            time.sleep(.025)
        assert len(url.table.get_children()) == 3 and "本地版本快照" in url.head.get()
        assert not url.advanced and 1<=len(url.visible_result_actions)<=3
        assert {"tutorial","direct_artifact"}<={x.action.kind for x in url.visible_result_actions}
        url.toggle_advanced()
        assert url.advanced
        guide = url.wizard
        assert url.results.select() == str(guide)
        assert tuple(guide.nav.get_children()) == ("material", "download", "tutorial", "verify", "flash")
        assert guide.selected == "material" and guide.current_action[0] == "copy_checklist"
        copied = []
        guide.copy_into = copied.append
        guide.perform()
        assert copied and "物料清单" in copied[-1]
        guide.nav.selection_set("flash")
        guide.pick()
        assert "资料不足" in guide.head.get() and guide.current_action[0] == "flash_preflight"
        guide.nav.selection_set("tutorial")
        guide.pick()
        assert guide.selected_link and guide.selected_link.kind == "tutorial"
        assert guide.current_action[0] == "open_selected"
        assert url.rows[1].action.kind == "direct_artifact"
        assert url.begin_ai_review(), "cannot open in-app evidence preview"
        assert ui.tabs.select() == str(ui.help) and ui.help.run is None
        from queue import SimpleQueue
        staged = ui.help.evidence_review
        chosen = next(item["id"] for item in staged["evidence"] if item["category"] == "download")
        queue = SimpleQueue()
        queue.put((True, {"model": "mock", "text": json.dumps({
            "materials": [], "downloads": [{"evidence_id": chosen, "priority": "first"}],
            "tutorials": [], "next_actions": [{"action": "locate_release", "evidence_ids": [chosen]}],
        })}))
        delivery = {"stamp": ui.help.stamp, "evidence_review": staged, "queue": queue, "start": time.monotonic()}
        ui.help.run = delivery
        ui.help._poll(delivery)
        assert ui.help.review_result["downloads"][0]["evidence_id"] == chosen
        assert "来源核验" in ui.help.answer.get("1.0", "end-1c")
        assert ui.back_button["text"]=="返回项目向导"
        ui.return_from_help()
        assert ui.tabs.select()==str(url)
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
        assert guide.selected == "material" and guide.current_action[0] == "sources"
        opened = []
        guide.on_sources = lambda: opened.append("author")
        guide.perform()
        assert opened == ["author"]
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
        print(f"Tk {win.tk.call('info','patchlevel')} smoke PASS; startup=studio/link/five stages/coach/black screen/AI draft/project URL/no URL jobs; "
              "navigation=visible AI/back/advanced; AI paths=web/in-app/MCP; "
              "progressive=one action/details on demand; URL pane=offline snapshot/render/reset; "
              "multi-source=offline/no URL/editable draft; public excerpt=editable/redacted/reset; "
              "five-step=BOM action/fallback/no flash; actionable-links=attachment/tutorial; "
              "in-app AI=staged/validated/visible; simulated rows=2; "
              f"packages={len(ui.names)}; material rows={len(ui.checklist.rows)}; F04={f04}")
    finally:
        ui.close()


if __name__ == "__main__":
    main()
