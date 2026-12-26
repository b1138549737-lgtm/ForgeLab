"""A five-step local presenter. The only external result is user-initiated clipboard text."""
import tkinter as tk
from tkinter import ttk
from src.ui.link_actions import evidence_link, open_evidence


STAGES = [
    ("material", "1. 物料采购"), ("download", "2. 下载所需内容"),
    ("tutorial", "3. 查看视频教程"), ("verify", "4. AI 核验与购买准备"),
    ("flash", "5. 烧录前核对"),
]
LABELS = {"has_clues": "已有线索", "needs_evidence": "资料不足"}
GATES = (
    "先核实板卡修订版、主控和外设型号；仅下载作者对应版本的固件。",
    "问清作者指定的工具、接口、供电和固件文件；不要凭后缀、文件名或教程画面猜。",
    "取得作者步骤后先读完；本工具不会连接设备、启动烧录器或写入固件。",
)


def build_local_guide(analysis):
    from src.web_intake.guide import build_guide
    return build_guide(analysis or {})


def affordance(card, link_filter, source_url=""):
    """Map known evidence actions only; never interpret an action as a URL or command."""
    action = card.get("action")
    has_rows = bool(card.get("items"))
    if action == "copy_checklist" and has_rows:
        return "copy_checklist", "复制本阶段清单", None
    if action == "local_intake" and has_rows:
        if any(evidence_link(row, source_url) for row in card["items"]):
            return "open_selected", "打开选中的下载入口…", None
        return "local_intake", "已下载：选本地资料目录…", None
    if action == "open_source" and has_rows:
        if any(evidence_link(row, source_url) for row in card["items"]):
            return "open_selected", "打开选中的教程入口…", None
        actual = [link_filter(row.get("url")) for row in card.get("items", ()) if isinstance(row, dict)]
        if link := next((x for x in actual if x), None) or link_filter(source_url):
            return "copy_link", "复制教程或来源链接", link
    if action == "help":
        return "help", "预览 AI 核验与购买问题", None
    if action == "copy_flash_checklist":
        return "flash_preflight", "复制烧录前检查单", None
    return "sources", "补充作者公开资料…", None


def material_prompt(card):
    bullets = []
    for row in card.get("items", ())[:10]:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()[:125]
        note = str(row.get("note") or "").strip()[:200]
        if title:
            bullets.append(f"- {title}" + (f"：{note}" if note else ""))
    return (
        "我刚开始复刻这款开源硬件。请区分来源证据和推测；没有证据的不要代选。\n"
        "请先核对板版、BOM 料号、封装与规格，逐项标注哪些必须买、哪些能按需替换、哪些已有，"
        "再列我可自行核价的线索；不要登录、加购物车、下单或宣称替代件已适配。\n"
        + ("本阶段看到的线索：\n" + "\n".join(bullets) if bullets else "目前没有足以确定型号或数量的来源，请先列出我需要向作者确认的资料。")
    )


def checked_clipboard(text):
    from src.web_intake import sanitize_ai_materials
    return sanitize_ai_materials(text)


class GuideWizard(ttk.Frame):
    def __init__(self, parent, *, link_filter, on_sources, on_import, on_review,
                 guide_builder=build_local_guide, copy_into=None, on_ai_review=None):
        super().__init__(parent, padding=(9, 8), style="Page.TFrame")
        self.link_filter = link_filter
        self.on_sources, self.on_import, self.on_review = on_sources, on_import, on_review
        self.on_ai_review = on_ai_review
        self.selected_link = None
        self.guide_builder = guide_builder
        self.copy_into = copy_into or self._copy
        self.data, self.cards, self.items = {}, {}, []
        self.selected = STAGES[0][0]
        self.current_action = None
        self.next = tk.StringVar()
        self.head = tk.StringVar()
        self.checks = tk.StringVar()
        self.summary = tk.StringVar()
        self.phase_next = tk.StringVar()
        self.action_text = tk.StringVar()
        self.notice = tk.StringVar()
        self.link = tk.StringVar()
        self._make()

    def _make(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        nav = ttk.Frame(self, padding=(7, 8), style="Card.TFrame")
        nav.grid(row=0, column=0, sticky="nsw", padx=(0, 8))
        ttk.Label(nav, text="复刻五步", style="Heading.TLabel").pack(anchor="w", padx=4, pady=(0, 4))
        self.nav = ttk.Treeview(nav, columns=("name", "status"), show="headings",
                                height=5, selectmode="browse")
        self.nav.heading("name", text="阶段")
        self.nav.heading("status", text="证据")
        self.nav.column("name", width=167, stretch=False)
        self.nav.column("status", width=69, stretch=False)
        self.nav.pack(fill="x")
        self.nav.bind("<<TreeviewSelect>>", self.pick)
        ttk.Label(nav, text="有线索 ≠ 已完成", style="Hint.TLabel").pack(anchor="w", padx=4, pady=(4, 0))

        scroll_area = tk.Canvas(self, highlightthickness=0, background="#ffffff", width=550)
        scroll_area.grid(row=0, column=1, sticky="nsew")
        page_scroll = ttk.Scrollbar(self, command=scroll_area.yview)
        page_scroll.grid(row=0, column=2, sticky="ns")
        scroll_area.configure(yscrollcommand=page_scroll.set)
        self.scroll_area = scroll_area
        stage = ttk.Frame(scroll_area, padding=(11, 7), style="Card.TFrame")
        item = scroll_area.create_window(0, 0, window=stage, anchor="nw")
        scroll_area.bind("<Configure>", lambda e: scroll_area.itemconfigure(item, width=max(1, e.width)))
        stage.columnconfigure(0, weight=1)
        stage.rowconfigure(5, weight=1)
        ttk.Label(stage, textvariable=self.head, style="Heading.TLabel").grid(row=0, column=0, sticky="w")
        self.summary_label = ttk.Label(stage, textvariable=self.summary, style="Hint.TLabel",
                                       wraplength=485)
        self.summary_label.grid(row=1, column=0, sticky="ew", pady=(3, 4))
        self.action_note = ttk.Label(stage, textvariable=self.phase_next, style="Card.TLabel",
                                     wraplength=485)
        self.action_note.grid(row=2, column=0, sticky="ew")
        self.button = ttk.Button(stage, textvariable=self.action_text, style="Accent.TButton",
                                 command=self.perform)
        self.button.grid(row=3, column=0, sticky="w", pady=(4, 5))
        self.checks_label = ttk.Label(stage, textvariable=self.checks, style="Hint.TLabel", wraplength=485)
        self.checks_label.grid(row=4, column=0, sticky="ew", pady=(0, 4))

        results = ttk.Frame(stage, style="Card.TFrame")
        results.grid(row=5, column=0, sticky="nsew")
        self.table = ttk.Treeview(results, columns=("title", "origin"), show="headings",
                                  selectmode="browse", height=3)
        for key, label, width in (("title", "来源线索", 280), ("origin", "出处 / 版本", 165)):
            self.table.heading(key, text=label)
            self.table.column(key, width=width, stretch=True)
        scrollbar = ttk.Scrollbar(results, command=self.table.yview)
        scrollbar.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.show_item)

        row = ttk.Frame(stage, style="Card.TFrame")
        row.grid(row=6, column=0, sticky="ew", pady=(5, 0))
        link_display = ttk.Entry(row, textvariable=self.link, state="readonly")
        link_display.pack(side="left", fill="x", expand=True)
        self.copy_button = ttk.Button(row, text="复制该线索链接", command=self.copy_link)
        self.copy_button.pack(side="left", padx=(6, 0))
        self.open_button = ttk.Button(row, text="打开所选入口…", command=self.open_selected)
        self.open_button.pack(side="left", padx=(6, 0))
        self.notice_label = ttk.Label(stage, textvariable=self.notice, style="Hint.TLabel",
                                      wraplength=485)
        self.notice_label.grid(row=7, column=0, sticky="ew", pady=(3, 0))

        def resize(event):
            for label in (self.summary_label, self.action_note, self.checks_label, self.notice_label):
                label.configure(wraplength=max(230, event.width - 35))
            scroll_area.configure(scrollregion=scroll_area.bbox("all"))

        def wheel(event):
            if event.delta:
                scroll_area.yview_scroll(-max(1, abs(event.delta) // 120) * (1 if event.delta > 0 else -1), "units")
            return "break"

        def enable_wheel(widget):
            if widget not in (self.table, scrollbar):
                widget.bind("<MouseWheel>", wheel)
            for child in widget.winfo_children():
                enable_wheel(child)

        stage.bind("<Configure>", resize)
        scroll_area.bind("<MouseWheel>", wheel)
        enable_wheel(stage)

    def render(self, analysis=None):
        try:
            data = self.guide_builder(analysis)
            self.data = data if isinstance(data, dict) else {}
        except (ImportError, ValueError, TypeError, RuntimeError):
            self.data = {}
        current = self.data.get("cards") or ()
        self.cards = {item["id"]: item for item in current
                      if isinstance(item, dict) and item.get("id") in dict(STAGES)}
        self.next.set(str(self.data.get("next_action") or "先补项目链接、作者说明或物料清单。"))
        self.selected = STAGES[0][0]
        for iid in self.nav.get_children():
            self.nav.delete(iid)
        for key, title in STAGES:
            stage = self.cards.get(key, {})
            self.nav.insert("", "end", iid=key, values=(title, LABELS.get(stage.get("status"), "资料不足")))
        self.nav.selection_set(self.selected)
        self.show_stage()

    def pick(self, _e=None):
        items = self.nav.selection()
        if items and items[0] in dict(STAGES):
            self.selected = items[0]
            self.show_stage()

    def show_stage(self):
        self.scroll_area.yview_moveto(0)
        stage = self.cards.get(self.selected, {})
        status = LABELS.get(stage.get("status"), "资料不足")
        self.head.set(f"{dict(STAGES)[self.selected]}  ·  {status}")
        self.summary.set(str(stage.get("summary") or "当前没有可核实的来源。不会猜型号、下载件或烧录步骤。")[:250])
        message = stage.get("next_action") or self.next.get()
        self.phase_next.set("下一步：" + str(message)[:250])
        checks = [str(x)[:85] for x in stage.get("checks", ())[:4]]
        self.checks.set(("确认项：" + "；".join(checks)) if checks else "")
        self.current_action = affordance(stage, self.link_filter, self.data.get("source_url", ""))
        self.action_text.set(self.current_action[1])
        self.items = [row for row in stage.get("items", ())[:30] if isinstance(row, dict)]
        for iid in self.table.get_children():
            self.table.delete(iid)
        for i, row in enumerate(self.items):
            origin = " · ".join(str(row[k])[:60] for k in ("source", "version") if row.get(k))
            handoff = evidence_link(row, self.data.get("source_url", ""))
            if handoff:
                origin = f"{handoff.label} · {origin}"
            self.table.insert("", "end", iid=str(i), values=(str(row.get("title") or "材料")[:115],
                                                            origin or "仍需核实"))
        if self.items:
            self.table.selection_set("0")
        self.show_item()

    def show_item(self, _e=None):
        selected = self.table.selection()
        item = self.items[int(selected[0])] if selected and int(selected[0]) < len(self.items) else {}
        self.selected_link = evidence_link(item, self.data.get("source_url", ""))
        link = self.selected_link.href if self.selected_link else self.link_filter(item.get("url"))
        self.link.set(link or "")
        self.copy_button.state(["!disabled"] if link else ["disabled"])
        self.open_button.state(["!disabled"] if self.selected_link else ["disabled"])
        self.notice.set(str(item.get("note") or ("仅列来源；不替你下单、下载或烧录。"))[:280])

    def _copy(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)

    def copy_link(self):
        href = self.link_filter(self.link.get())
        if href:
            self.copy_into(href)
            self.notice.set("链接已复制，未打开网页。")

    def open_selected(self):
        if self.selected_link:
            opened = open_evidence(self, self.selected_link)
            self.notice.set("已交给系统浏览器；未由 ForgeLab 下载。" if opened else "未打开入口。")
        else:
            self.notice.set("此项没有可打开的核实入口，请选择带入口的行或回原作者页。")

    def perform(self):
        if self.current_action is None:
            return
        action, _label, href = self.current_action
        stage = self.cards.get(self.selected, {})
        if action == "sources":
            self.on_sources()
        elif action == "local_intake":
            self.on_import()
        elif action == "help":
            if self.on_ai_review is not None and self.on_ai_review():
                return
            question = self.data.get("ai_question")
            self.on_review(question if isinstance(question, str) and question.strip() else material_prompt(stage))
        elif action == "open_selected":
            self.open_selected()
        elif action == "copy_link":
            if href := self.link_filter(href):
                self.copy_into(href)
                self.notice.set("链接已复制；请在浏览器确认来源。未打开网页。")
        elif action in {"copy_checklist", "flash_preflight"}:
            if action == "flash_preflight":
                controls = stage.get("checks") or GATES
                raw = "烧录之前，逐项向作者核对：\n" + "\n".join(f"- {line}" for line in controls)
            else:
                parts = [str(row.get("title") or "")[:120] for row in self.items]
                checks = [str(x)[:115] for x in stage.get("checks", ())[:4]]
                raw = ("待本人核实的复刻清单（非购买/烧录指令）：\n"
                       + "\n".join(f"- {part}" for part in parts + checks))
            try:
                clean = checked_clipboard(raw)
            except (ImportError, ValueError, TypeError):
                self.notice.set("暂时无法整理可复制文本；请先看来源。")
                return
            if clean:
                self.copy_into(clean)
                self.notice.set("清单已复制；没有下单、下载或烧录。")
