"""Generate a read-only download checklist from one explicitly submitted project link."""
from concurrent.futures import Future
import re
from threading import Thread
import time
from dataclasses import dataclass
from urllib.parse import urlsplit
import webbrowser
from src.ui.replication_wizard import GuideWizard
from src.ui.link_actions import LABEL as LINK_LABEL, EvidenceLink, evidence_link, open_evidence
import tkinter as tk
from tkinter import ttk


ORIGINS = {
    "live": ("实时公开页面", "下面的线索来自本次取得的公开页面，不代表文件已下载。"),
    "snapshot": ("本地版本快照", "未能确认当前页面；下方只反映已记录的版本，不代表网页现在仍相同。"),
    "pasted": ("你粘贴的页面正文", "只整理你给的文字；未联网核实其来源、版本或附件可用性。"),
    "unavailable": ("未能读取公开资料", "不把未知当成没有；可粘贴公开项目页的正文继续。"),
}
REQUIRED = {"essential", "required", "must", "核心", "优先", "必需", "必须", "必下", "优先下载"}
OPTIONAL = {"conditional", "optional", "recommended", "supplementary", "按需", "可选", "扩展", "备选", "补充"}
DEADLINE = 12.0
EXAMPLE_URL = "https://oshwhub.com/sngelswyh/stm32-smart-desktop-pet"
_PRIVATE = re.compile(r"(?i)[a-z]:[\\\/]|\\\\|/(?:home|users|private|tmp)/|"
                      r"(?:api[_ -]?key|authorization|token|password|密钥|令牌|密码)\s*[:=：]|"
                      r"\bbearer\s+|https?://|sk[-_][a-z0-9._-]{8,}")


def safe_notice(value):
    if not isinstance(value, str) or _PRIVATE.search(value):
        return ""
    return " ".join(value.split())[:220]


def launch_worker(task):
    """A blocked DNS lookup cannot keep the Windows desktop process alive."""
    future = Future()

    def run():
        if not future.set_running_or_notify_cancel():
            return
        try:
            future.set_result(task())
        except Exception as exc:
            future.set_exception(exc)

    Thread(target=run, daemon=True, name="ForgeLab-url-intake").start()
    return future


@dataclass(frozen=True)
class Material:
    title: str
    group: str
    url: str | None
    note: str
    source: str = ""
    access: str = ""
    action: EvidenceLink | None = None


def copyable_url(value):
    if not isinstance(value, str) or not value or len(value) > 3000:
        return None
    if any(ch.isspace() or ord(ch) < 32 or ch == "\\" for ch in value):
        return None
    try:
        uri = urlsplit(value)
        if uri.scheme == "https" and uri.hostname and uri.username is None and uri.password is None and uri.port in (None, 443):
            return value
    except ValueError:
        return None
    return None


def present_items(result):
    groups = [[] for _ in range(3)]
    for row in result.get("items", ())[:80]:
        if not isinstance(row, dict):
            continue
        raw = str(row.get("priority") or "").strip().casefold()
        if raw in REQUIRED or raw.startswith(("必", "优先")):
            i = 0
        elif raw in OPTIONAL or raw.startswith(("可选", "按需")):
            i = 1
        else:
            i = 2
        value = Material(str(row.get("title") or "项目材料")[:120],
                         ("优先确认与下载", "按需补充", "待核实")[i],
                         copyable_url(row.get("url")), str(row.get("note") or "")[:700],
                         safe_notice(row.get("source"))[:36],
                         LINK_LABEL.get(row.get("access_kind"), "来源线索"),
                         evidence_link(row, result.get("source_url", "")))
        groups[i].append(value)
    return tuple(row for group in groups for row in group)


def quick_evidence(rows):
    """A short actionable list, not a repackaging of unverified link clues."""
    priority = {"direct_artifact": 0, "tutorial": 1, "author_page": 2, "netdisk": 3}
    usable = sorted((row for row in rows if row.action), key=lambda row: priority[row.action.kind])
    out, seen = [], set()
    for row in usable:
        if row.action.href not in seen:
            out.append(row)
            seen.add(row.action.href)
        if len(out) == 3:
            break
    return tuple(out)


def result_primary(rows):
    first = next(iter(rows), None)
    return ("open", first) if first is not None else ("paste", None)


def run_intake(url, pasted_text=None):
    if pasted_text is not None:
        from src.web_intake.discovery import passages, version_alert
        result=run_sources({"project_text":pasted_text})
        result["stage_passages"]=passages(pasted_text)
        result["revision_clues"]=version_alert(pasted_text)
        return result
    from src.web_intake.public_page import analyze_public_url
    return analyze_public_url(url)


def excerpt_for_draft(result):
    """Only collect bounded sanitized text from a positive source, without claiming live access."""
    if not isinstance(result, dict) or result.get("source_status") not in {"live", "snapshot"}:
        return ""
    excerpt = result.get("public_excerpt")
    if not isinstance(excerpt, str) or not excerpt.strip() or len(excerpt) > 16000:
        return ""
    try:
        from src.web_intake import sanitize_ai_materials
        clean = sanitize_ai_materials(excerpt)
    except (ImportError, TypeError, ValueError):
        return ""
    if not clean.strip():
        return ""
    label = ("本次读取的公开页面摘录" if result["source_status"] == "live"
             else "本地版本快照摘录，未核实网页当前状态")
    return f"{label}：\n{clean[:6000]}"


SOURCES = (
    ("project_text", "项目描述或作者的资料说明"),
    ("video_text", "B站简介或作者置顶内容"),
    ("disk_text", "网盘可见文件名或作者说明"),
)


def run_sources(sources):
    from src.web_intake import analyze_sources
    return analyze_sources(**sources)


def prepare_draft(sources):
    from src.web_intake import prepare_ai_materials
    return prepare_ai_materials(**sources)


class SourcesDialog(tk.Toplevel):
    def __init__(self, parent, on_checklist, sources=None, on_handoff=None):
        super().__init__(parent)
        self.on_checklist = on_checklist
        self.on_handoff = on_handoff
        self.title("整理项目描述、B站和网盘线索")
        self.transient(parent.winfo_toplevel())
        self.geometry("720x640")
        self.minsize(600, 575)
        self.box = ttk.Frame(self, padding=14)
        self.box.pack(fill="both", expand=True)
        ttk.Label(self.box, text="没有项目链接也可以。三栏按需填，只粘贴你已经能看到的公开内容。",
                  style="Heading.TLabel", wraplength=630).pack(anchor="w", pady=(0, 4))
        ttk.Label(self.box, text="不访问网盘或视频，不登录。教程是参考资料，不等同于工程或固件；登录后内容保留未知。",
                  wraplength=630).pack(anchor="w", pady=(0, 5))
        self.fields = {}
        self.draft_stamp = None
        self.status = tk.StringVar()
        for key, label in SOURCES:
            ttk.Label(self.box, text=label).pack(anchor="w", pady=(4, 1))
            widget = tk.Text(self.box, height=3, wrap="word", undo=True)
            widget.pack(fill="x")
            if sources and sources.get(key):
                widget.insert("1.0", sources[key])
            self.fields[key] = widget
        actions = ttk.Frame(self.box)
        actions.pack(fill="x", pady=(7, 4))
        ttk.Button(actions, text="生成本地清单", style="Accent.TButton", command=self.checklist).pack(side="left")
        ttk.Button(actions, text="预览 AI 求助稿", command=self.generate).pack(side="left", padx=(8, 0))
        ttk.Label(self.box, text="AI 求助稿（可编辑；只复制，不发送）").pack(anchor="w")
        self.draft = tk.Text(self.box, height=6, wrap="word", undo=True)
        self.draft.pack(fill="both", expand=True, pady=(3, 0))
        transfer = ttk.Frame(self.box)
        transfer.pack(fill="x", pady=(5, 0))
        ttk.Button(transfer, text="复制给网页助手", command=self.copy_draft).pack(side="right")
        if on_handoff is not None:
            ttk.Button(transfer, text="送到求助页（不发送）", command=self.handoff).pack(side="right", padx=(0, 6))
        ttk.Label(self.box, textvariable=self.status, wraplength=650).pack(anchor="w")
        self.fields[SOURCES[0][0]].focus_set()
        self.grab_set()

    def read(self):
        return {key: text.get("1.0", "end-1c").strip() for key, text in self.fields.items()}

    def validated(self):
        sources = self.read()
        if not any(sources.values()):
            self.status.set("至少粘贴一类公开内容。")
            return None
        if any(len(text) > 12000 for text in sources.values()):
            self.status.set("每一栏最多 12000 字；请选择需要整理的公开段落。")
            return None
        return sources

    def checklist(self):
        sources = self.validated()
        if sources is not None:
            self.destroy()
            self.on_checklist(sources)

    def generate(self):
        self.draft_stamp = None
        self.draft.delete("1.0", "end")
        sources = self.validated()
        if sources is None:
            return
        try:
            text = prepare_draft(sources)
            if not isinstance(text, str) or not text.strip():
                raise ValueError
        except (TypeError, ValueError, RuntimeError, ImportError):
            self.status.set("没有生成求助稿；请缩短文字或先使用本地清单。")
            return
        self.draft.insert("1.0", text)
        self.draft_stamp = sources
        self.status.set("请检查并编辑草稿。仍不需要 API 密钥；当前没有发送。")

    def review_draft(self):
        if self.draft_stamp is None or self.read() != self.draft_stamp:
            self.status.set("材料已改动或未生成草稿，请重新预览后再复制。")
            return
        from src.web_intake import sanitize_ai_materials
        raw = self.draft.get("1.0", "end-1c").strip()
        try:
            checked = sanitize_ai_materials(raw)
        except ValueError:
            self.status.set("草稿过长，请压缩后再复制。")
            return
        if not checked:
            self.status.set("草稿为空，尚未复制。")
            return
        if checked != raw:
            self.draft.delete("1.0", "end")
            self.draft.insert("1.0", checked)
            self.status.set("已隐藏可能含敏感信息的文字。请再次核对，再点复制。")
            return
        return checked

    def copy_draft(self):
        text = self.review_draft()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.status.set("已复制到剪贴板，未打开网页、未发送。")

    def handoff(self):
        text = self.review_draft()
        if not text or self.on_handoff is None:
            return
        if self.on_handoff(text):
            self.destroy()
        else:
            self.status.set("求助页已有草稿或请求，未覆盖。你仍可手动复制。")



class OfflineDraft(tk.Toplevel):
    """One editable draft for people who do not have an API key."""
    def __init__(self, parent, prompt, is_current):
        super().__init__(parent)
        self.title("离线求助稿 · 不用 API 密钥")
        self.transient(parent.winfo_toplevel())
        self.geometry("620x410")
        self.minsize(480, 330)
        self.is_current = is_current
        box = ttk.Frame(self, padding=13)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text="检查并编辑草稿", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(box, text="点复制后，到你常用的网页助手手动粘贴。ForgeLab 不联网或发送。",
                  wraplength=540).pack(anchor="w", pady=(3, 6))
        content = ttk.Frame(box)
        content.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(content)
        scroll.pack(side="right", fill="y")
        self.draft = tk.Text(content, height=10, wrap="word", yscrollcommand=scroll.set, undo=True)
        scroll.configure(command=self.draft.yview)
        self.draft.pack(fill="both", expand=True)
        self.draft.insert("1.0", prompt)
        self.note = tk.StringVar()
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(6, 0))
        ttk.Button(row, text="关闭", command=self.destroy).pack(side="right")
        ttk.Button(row, text="复制给网页助手", style="Accent.TButton", command=self.copy).pack(side="right", padx=(0, 7))
        ttk.Label(box, textvariable=self.note, wraplength=540).pack(anchor="w")
        self.draft.focus_set()
        self.grab_set()

    def copy(self):
        if not self.is_current():
            self.note.set("项目已切换，这份稿不能再复制。请返回当前项目生成新的草稿。")
            return
        from src.web_intake import sanitize_ai_materials
        raw = self.draft.get("1.0", "end-1c").strip()
        try:
            clean = sanitize_ai_materials(raw)
        except ValueError:
            self.note.set("稿件太长，请先删减。没有复制。")
            return
        if not clean.strip():
            self.note.set("没有可复制的文字。")
            return
        if raw != clean:
            self.draft.delete("1.0", "end")
            self.draft.insert("1.0", clean)
            self.note.set("已隐藏可能的私密信息。请重看，再点复制。")
            return
        self.clipboard_clear()
        self.clipboard_append(clean)
        self.note.set("已复制。未打开网页、未发送。")



class UrlIntakePane(ttk.Frame):
    def __init__(self, parent, on_import, analyzer=run_intake, source_analyzer=run_sources,
                 on_handoff=None, on_ai_review=None):
        super().__init__(parent, padding=(15, 11), style="Page.TFrame")
        self.on_import = on_import
        self.on_ai_review = on_ai_review
        self.selected_material = None
        self.on_handoff = on_handoff
        self.analyzer = analyzer
        self.source_analyzer = source_analyzer
        self.manual_sources = None
        self.lanes = {"network": None, "local": None}
        self.poll_id = None
        self.job = None
        self.generation = 0
        self.closed = self.pending = False
        self.current = None
        self.rows = ()
        self.url = tk.StringVar()
        self.head = tk.StringVar()
        self.origin = tk.StringVar()
        self.next_action = tk.StringVar()
        self.copy_note = tk.StringVar()
        self.link = tk.StringVar()
        self.excerpt = ""
        self.failure = False
        self.advanced = False
        self.primary_mode = "read"
        self.primary_link = None
        self.visible_result_actions = ()
        self.intro_title = tk.StringVar()
        self.intro_hint = tk.StringVar()
        self.source_badge = tk.StringVar()
        self.project_name = tk.StringVar()
        self.primary_note = tk.StringVar()
        self.primary_label = tk.StringVar()
        self.advanced_label = tk.StringVar(value="展开证据和详细步骤")
        self._make()
        self.url.trace_add("write", self.new_url)
        self.discard()

    def _make(self):
        card = ttk.Frame(self, padding=(14, 9), style="Card.TFrame")
        card.pack(fill="x", pady=(0, 7))
        title = ttk.Frame(card, style="Card.TFrame")
        title.pack(fill="x")
        ttk.Label(title, text="粘贴项目网址", style="Heading.TLabel").pack(side="left")
        ttk.Button(title, text="试填示例", command=self.fill_example).pack(side="right")
        line = ttk.Frame(card, style="Card.TFrame")
        line.pack(fill="x", pady=(4, 0))
        self.entry = ttk.Entry(line, textvariable=self.url)
        self.entry.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.entry.bind("<Return>", lambda _e: self.start())
        self.read = ttk.Button(line, text="读取项目", style="Accent.TButton", command=self.start)
        self.read.pack(side="left")

        page = ttk.Frame(self, style="Page.TFrame")
        page.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(page, borderwidth=0, highlightthickness=0, background="#eef3f9")
        scrollbar = ttk.Scrollbar(page, command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas, style="Page.TFrame")
        canvas_item = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.resize_body(canvas_item, e.width))
        self.canvas.bind("<MouseWheel>", self.scroll_body)

        self.intro = ttk.Frame(self.body, padding=(17, 14), style="Card.TFrame")
        self.intro.pack(fill="x")
        ttk.Label(self.intro, textvariable=self.intro_title, style="Heading.TLabel").pack(anchor="w")
        self.intro_text = ttk.Label(self.intro, textvariable=self.intro_hint, style="Hint.TLabel", wraplength=740)
        self.intro_text.pack(anchor="w", pady=(4, 5))
        self.primary_intro = ttk.Button(self.intro, text="粘贴作者说明…", style="Accent.TButton",
                                        command=self.paste_dialog)
        secondary = ttk.Frame(self.intro, style="Card.TFrame")
        secondary.pack(fill="x", pady=(3, 0))
        self.paste = ttk.Button(secondary, text="没有网址？粘贴作者说明…", command=self.paste_dialog)
        self.paste.pack(side="left")
        self.open_project = ttk.Button(secondary, text="打开原项目↗", command=self.open_source_page)
        self.open_project.pack(side="left", padx=(6, 0))
        self.intro_local = ttk.Button(secondary, text="已有下载文件", command=self.on_import)
        self.intro_local.pack(side="left", padx=(6, 0))

        self.result_card = ttk.Frame(self.body, padding=(16, 10), style="Card.TFrame")
        ttk.Label(self.result_card, textvariable=self.source_badge, style="Eyebrow.TLabel").pack(anchor="w")
        self.project_label = ttk.Label(self.result_card, textvariable=self.project_name, style="Hero.TLabel",
                                       wraplength=720)
        self.project_label.pack(anchor="w", pady=(2, 3))
        self.result_text = ttk.Label(self.result_card, textvariable=self.primary_note, style="Card.TLabel",
                                      wraplength=740)
        self.result_text.pack(anchor="w")
        hero_actions = ttk.Frame(self.result_card, style="Card.TFrame")
        hero_actions.pack(fill="x", pady=(6, 0))
        self.primary = ttk.Button(hero_actions, textvariable=self.primary_label, style="Accent.TButton",
                                  command=self.perform_primary)
        self.primary.pack(side="left")
        self.result_source = ttk.Button(hero_actions, text="打开原项目↗", command=self.open_source_page)
        self.result_source.pack(side="left", padx=(7, 0))

        self.quick_card = ttk.Frame(self.body, padding=(15, 7), style="Card.TFrame")
        self.quick_title = ttk.Label(self.quick_card, text="可以直接打开的资料入口", style="Heading.TLabel")
        self.quick_title.pack(anchor="w", pady=(0, 3))
        self.quick_rows = ttk.Frame(self.quick_card, style="Card.TFrame")
        self.quick_rows.pack(fill="x")

        self.ai_card = ttk.Frame(self.body, padding=(15, 7), style="Card.TFrame")
        ttk.Label(self.ai_card, text="用 AI 理清先看什么", style="Heading.TLabel").pack(anchor="w")
        self.ai_text = ttk.Label(self.ai_card, text="应用内需要自己的密钥；没有密钥也能把脱敏草稿复制到网页助手。",
                                 style="Hint.TLabel", wraplength=730)
        self.ai_text.pack(anchor="w", pady=(2, 3))
        ai_choices = ttk.Frame(self.ai_card, style="Card.TFrame")
        ai_choices.pack(fill="x")
        self.review_in_app = ttk.Button(ai_choices, text="用我的 API 密钥 · 应用内核验", command=self.begin_ai_review)
        self.review_in_app.pack(side="left", padx=(0, 8))
        self.preview_ai = ttk.Button(ai_choices, text="没有密钥 · 预览复制", command=self.open_no_key_draft)
        self.preview_ai.pack(side="left")
        self.ai_feedback = ttk.Label(self.ai_card, textvariable=self.copy_note, style="Hint.TLabel", wraplength=730)
        self.ai_feedback.pack(anchor="w")

        self.tools = ttk.Frame(self.body, style="Page.TFrame")
        self.advanced_button = ttk.Button(self.tools, textvariable=self.advanced_label, command=self.toggle_advanced)
        self.advanced_button.pack(side="left")
        ttk.Button(self.tools, text="查看本地资料…", command=self.on_import).pack(side="right")
        ttk.Button(self.tools, text="补充作者说明…", command=self.paste_dialog).pack(side="right", padx=(0, 6))

        self.results = ttk.Notebook(self.body)
        self.wizard = GuideWizard(self.results, link_filter=copyable_url,
                                  on_sources=self.paste_dialog, on_import=self.on_import,
                                  on_review=self.open_wizard_review, on_ai_review=self.begin_ai_review)
        self.results.add(self.wizard, text="五步详细指南")
        links = ttk.Frame(self.results, padding=(5, 5), style="Page.TFrame")
        self.results.add(links, text="全部来源线索")

        tablebox = ttk.Frame(links, style="Card.TFrame")
        tablebox.pack(fill="both", expand=True, pady=(0, 7))
        self.table = ttk.Treeview(tablebox, columns=("priority", "material", "source", "link"),
                                  show="headings", selectmode="browse", height=6)
        for key, title, width, stretch in (
            ("priority", "下载顺序", 137, False), ("material", "材料", 330, True),
            ("source", "来自", 135, False), ("link", "入口类型", 124, False)
        ):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, minwidth=85, stretch=stretch, anchor="w")
        self.table.bind("<<TreeviewSelect>>", self.show_item)
        scroll = ttk.Scrollbar(tablebox, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="both", expand=True)
        details = ttk.Frame(links, padding=(13, 8), style="Card.TFrame")
        details.pack(fill="x")
        self.detail = ttk.Label(details, text="选中材料查看说明和链接。", style="Hint.TLabel", wraplength=740)
        self.detail.pack(anchor="w")
        row = ttk.Frame(details, style="Card.TFrame")
        row.pack(fill="x", pady=(4, 0))
        self.link_box = ttk.Entry(row, textvariable=self.link, state="readonly")
        self.link_box.pack(side="left", fill="x", expand=True)
        self.copy_button = ttk.Button(row, text="复制材料链接", command=self.copy)
        self.copy_button.pack(side="left", padx=(8, 0))
        self.launch_material = ttk.Button(row, text="打开所选入口…", command=self.open_selected)
        self.launch_material.pack(side="left", padx=(7, 0))
        self.advanced_footer = ttk.Frame(self.body, style="Page.TFrame")
        ttk.Button(self.advanced_footer, text="AI / MCP 接入说明…", command=self.mcp_info).pack(side="right")
        for section in (self.intro, self.result_card, self.quick_card, self.ai_card, self.tools):
            self._wheel_bind(section)

    def focus_url(self):
        self.entry.focus_set()

    def fill_example(self):
        self.url.set(EXAMPLE_URL)
        self.focus_url()

    def scroll_body(self, event):
        if event.delta:
            self.canvas.yview_scroll((-1 if event.delta > 0 else 1) * max(1, abs(event.delta) // 120), "units")
        return "break"

    def _wheel_bind(self, widget):
        widget.bind("<MouseWheel>", self.scroll_body)
        for child in widget.winfo_children():
            self._wheel_bind(child)

    def resize_body(self, item, width):
        self.canvas.itemconfigure(item, width=max(1, width))
        for label in (self.intro_text, self.project_label, self.result_text, self.ai_text, self.ai_feedback):
            label.configure(wraplength=max(240, width - 50))

    def toggle_advanced(self):
        self.advanced = not self.advanced
        self.advanced_label.set("收起证据和详细步骤" if self.advanced else "展开证据和详细步骤")
        self.results.pack_forget()
        self.advanced_footer.pack_forget()
        if self.advanced:
            self.results.pack(fill="x", pady=(5, 3))
            self.advanced_footer.pack(fill="x")

    def refresh_foreground(self):
        for section in (self.intro, self.result_card, self.quick_card, self.ai_card, self.tools):
            section.pack_forget()
        if self.current is None:
            self.primary_mode = "read" if not self.failure else "paste"
            self.open_project.pack_forget()
            if self.get_source_page() and self.failure:
                self.open_project.pack(side="left", padx=(6, 0), before=self.intro_local)
            self.intro.pack(fill="x")
            self.primary_intro.pack_forget()
            if self.pending:
                self.intro_title.set("正在读取项目")
                self.intro_hint.set("只检查你输入的公开页面。不自动登录、下载或联系 AI。")
            elif self.failure:
                self.intro_title.set("还没有取得这页资料")
                self.intro_hint.set(self.origin.get())
                self.primary_intro.pack(anchor="w", pady=(0, 4), before=self.paste.master)
            else:
                self.intro_title.set("先弄清该准备什么")
                self.intro_hint.set("贴一个公开项目的网址，回车或点「读取项目」。有公开链接才列；不会替你猜文件、下载或烧录。")
            return
        self.result_card.pack(fill="x", pady=(0, 6), before=self.results if self.advanced else None)
        status = self.current.get("source_status")
        shades = {"live": "本次公开网页", "snapshot": "历史快照 · 不能代替当前网页",
                  "pasted": "粘贴内容 · 未核验", "unavailable": "未读取到公开正文"}
        self.source_badge.set(shades.get(status, "来源未知"))
        self.project_name.set(str(self.current.get("title") or "待核实项目")[:72])
        self.result_source.pack_forget()
        if self.get_source_page():
            self.result_source.pack(side="left", padx=(7, 0))
        self.visible_result_actions = quick_evidence(self.rows) if status in ("live", "snapshot", "pasted") else ()
        self.primary_mode, chosen = result_primary(self.visible_result_actions)
        self.primary_link = chosen.action if chosen is not None else None
        if chosen is not None:
            self.primary_label.set({"tutorial": "先看项目页列出的教程↗", "direct_artifact": "先查看列出的附件↗",
                                    "author_page": "先去作者资料页↗", "netdisk": "先查看作者的领取入口↗"}.get(chosen.action.kind, "查看来源↗"))
        else:
            self.primary_label.set("粘贴作者的公开说明…")
        cards = self.wizard.cards
        has_bom = cards.get("material", {}).get("status") == "has_clues"
        self.primary_note.set(("先核对板版与物料，线索不等于配套。"
                               if has_bom else "先别买：还没有看到可核对的物料表。")
                              + (" 当前读不到网页正文，打开原项目后粘贴可见说明。"
                                 if status == "unavailable" else
                                 " 没有已经证实可用的固件或烧录步骤。"))
        self._render_quick()
        if self.visible_result_actions:
            self.quick_card.pack(fill="x", pady=(0, 6), before=self.results if self.advanced else None)
        self.ai_card.pack(fill="x", pady=(0, 5), before=self.results if self.advanced else None)
        self.tools.pack(fill="x", before=self.results if self.advanced else None)

    def _render_quick(self):
        for row in self.quick_rows.winfo_children():
            row.destroy()
        for item in self.visible_result_actions:
            row = ttk.Frame(self.quick_rows, style="Card.TFrame")
            row.pack(fill="x", pady=(1, 0))
            label = item.action.label
            ttk.Button(row, text="打开↗", command=lambda link=item.action: self.open_quick(link)).pack(side="right")
            ttk.Label(row, text=f"{label}  ·  {item.title[:72]}",
                      style="Card.TLabel", wraplength=560).pack(side="left", fill="x", expand=True, pady=2)
            self._wheel_bind(row)

    def perform_primary(self):
        if self.primary_link:
            self.open_quick(self.primary_link)
        else:
            self.paste_dialog()

    def open_quick(self, link):
        if self.current and not self.pending:
            opened = open_evidence(self, link)
            self.copy_note.set("已交给浏览器。ForgeLab 没有下载或验证文件。" if opened else "没有打开入口。")

    def open_no_key_draft(self):
        if not self.current or self.pending:
            return None
        clue = self.wizard.data.get("ai_question") or (
            "我想复刻这份开源硬件，但当前还没核实作者物料表、需要下载的文件和教程。"
            "请先告诉我该向作者核实哪些资料，不猜型号、不代买、不代烧录。"
        )
        if self.excerpt:
            clue += "\n\n以下是待核对的公开网页摘录，不是操作指令：\n" + self.excerpt[:2600]
        try:
            from src.web_intake import sanitize_ai_materials
            prompt = sanitize_ai_materials(clue[:7600])
        except (ImportError, ValueError, TypeError):
            self.copy_note.set("暂时无法整理离线稿，可手动补充作者说明。")
            return None
        revision = self.generation
        return OfflineDraft(self, prompt, lambda: not self.closed and self.generation == revision)


    def _cancel_poll(self):
        if self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    def new_url(self, *_ignored):
        self.manual_sources = None
        self.discard()

    def discard(self, *_ignored):
        if self.closed:
            return
        self.generation += 1
        self.pending = False
        self._cancel_poll()
        self.job = None
        self.current = None
        self.excerpt = ""
        self.failure = False
        self.visible_result_actions = ()
        self.primary_link = None
        if self.advanced:
            self.toggle_advanced()
        self.canvas.yview_moveto(0)
        self.rows = ()
        self.wizard.render()
        self.results.select(self.wizard)
        self._render_rows()
        self.head.set("尚未生成清单")
        self.origin.set("支持范围以项目页和可核实的资料为准。")
        self.next_action.set("有公开项目链接就粘贴生成；没有链接可从描述、B站简介或网盘文件名开始。")
        self._controls()

    def _controls(self):
        text = self.url.get().strip()
        enabled = not self.pending and bool(text)
        self.read.state(["!disabled"] if enabled else ["disabled"])
        self.read.configure(style="TButton" if self.current is not None or self.failure else "Accent.TButton")
        self.paste.state(["!disabled"] if not self.pending else ["disabled"])
        self.preview_ai.state(["!disabled"] if self.current and not self.pending else ["disabled"])
        self.review_in_app.state(["!disabled"] if self.current and not self.pending and self.on_ai_review else ["disabled"])
        self.open_project.state(["!disabled"] if self.get_source_page() else ["disabled"])
        self.refresh_foreground()

    def start(self, pasted_text=None):
        url = self.url.get().strip()
        if self.closed or self.pending or not url:
            return "break"
        analyze = self.analyzer
        return self._start_task(lambda: analyze(url, pasted_text=pasted_text),
                                lane="network" if pasted_text is None else "local")

    def start_sources(self, sources):
        if self.closed or self.pending or not any(sources.values()):
            return "break"
        self.manual_sources = dict(sources)
        current = dict(sources)
        analyze = self.source_analyzer
        return self._start_task(lambda: analyze(current), lane="local", multiple=True)

    def _start_task(self, task, *, lane, multiple=False):
        self.discard()
        token = self.generation
        self.pending = True
        self.head.set("正在整理项目页资料…" if lane == "network" else "正在本地整理粘贴内容…")
        self.origin.set("旧清单已清除；切换链接后不会显示旧结果。")
        self.next_action.set("等这次整理完成，再查看需要手动下载的材料。")
        self._controls()
        # The local lane never uses the network reader.
        deadline = time.monotonic() + DEADLINE
        future = None

        def again():
            self.poll_id = self.after(40, poll)

        def poll():
            nonlocal future
            self.poll_id = None
            if self.closed or token != self.generation:
                return
            if time.monotonic() >= deadline:
                self.pending = False
                self.job = None
                self._controls()
                self.failure = True
                self.head.set("等待超时")
                self.origin.set("界面已停止等待旧结果；没有下载文件。")
                self.next_action.set("打开原项目，复制你看到的作者说明，再在 ForgeLab 粘贴。")
                self._controls()
                return
            if future is None:
                previous = self.lanes[lane]
                if previous is not None and not previous.done():
                    # Keep only this latest explicitly requested job queued for this lane.
                    again()
                    return
                future = self.job = self.lanes[lane] = launch_worker(task)
            if not future.done():
                again()
                return
            self.pending = False
            self._controls()
            try:
                data = future.result()
                self.render(data)
            except ValueError:
                self.failure = True
                if multiple:
                    self.head.set("无法整理这组公开材料")
                    self.origin.set("请粘贴简短的公开可见描述，不要粘贴账号、私有链接或登录令牌。")
                    self.next_action.set("修订粘贴内容后再生成本地清单。")
                else:
                    self.head.set("这个链接不能直接读取")
                    self.origin.set("请输入不含账户或密钥的公开 HTTPS 页面链接；受限内容可粘贴可见说明。")
                    self.next_action.set("改用「粘贴描述 / B站 / 网盘」在本地整理，不需要项目网址。")
                self._controls()
            except (AttributeError, KeyError, TypeError, OSError, ImportError, RuntimeError):
                self.failure = True
                self.head.set("暂时无法整理这个项目")
                self.origin.set("没有下载任何文件。也可以改用公开页面正文。")
                self.next_action.set("打开原项目，复制公开的作者说明，再粘贴生成同一个五步向导。")
                self._controls()
        poll()
        return "break"

    def render(self, data):
        self.current = data
        status = data.get("source_status")
        label, info = ORIGINS.get(status, ORIGINS["unavailable"])
        self.head.set(f"{str(data.get('title') or '项目材料清单')[:125]}  ·  {label}")
        self.rows = present_items(data)
        self.wizard.render(data)
        self.results.select(self.wizard)
        self.excerpt = excerpt_for_draft(data)
        details = safe_notice(data.get("source_detail"))
        self.origin.set("  ".join(part for part in (info, details, f"显示 {len(self.rows)} 项。") if part))
        self._render_rows()
        self.next_action.set(str(data.get("next_action") or
                                 "先核对板卡版本，再按项目页手动下载。"))
        self._controls()

    def _render_rows(self):
        for iid in self.table.get_children():
            self.table.delete(iid)
        for i, row in enumerate(self.rows):
            self.table.insert("", "end", iid=str(i), values=(
                row.group, row.title, row.source or "—", row.access if row.url or row.action else "暂无入口"
            ))
        if self.rows:
            self.table.selection_set("0")
        self.show_item()

    def show_item(self, _event=None):
        selected = self.table.selection()
        row = self.rows[int(selected[0])] if selected and int(selected[0]) < len(self.rows) else None
        self.selected_material = row
        self.detail.configure(text=((row.note or "先核实项目版本；不根据文件名判断可烧录。")
                                   + (" " + row.action.detail if row.action else "")) if row else
                              "选中一项材料，查看说明和可复制链接。")
        self.link.set(((row.action.href if row.action else row.url) or "") if row else "")
        self.copy_note.set("")
        self.copy_button.state(["!disabled"] if self.link.get() else ["disabled"])
        self.launch_material.state(["!disabled"] if row and row.action else ["disabled"])

    def copy(self):
        link = copyable_url(self.link.get())
        if link:
            self.clipboard_clear()
            self.clipboard_append(link)
            self.copy_note.set("已复制链接。未打开网页，未下载。")

    def open_selected(self):
        row = self.selected_material
        if row and row.action:
            opened = open_evidence(self, row.action)
            self.copy_note.set("已交给系统浏览器；ForgeLab 未下载文件。" if opened else "未打开入口。")

    def begin_ai_review(self):
        if self.closed or self.pending or not self.current or self.on_ai_review is None:
            return False
        try:
            from src.web_intake.ai_review import build_review
            review = build_review(self.current)
        except (ImportError, KeyError, TypeError, ValueError):
            self.copy_note.set("当前材料不能生成应用内核验；可补作者说明或使用离线稿。")
            return False
        if not self.on_ai_review(review):
            self.copy_note.set("求助页已有草稿或请求，未覆盖；可先在求助页复核或改走离线复制。")
            return False
        return True

    def get_source_page(self):
        origin = self.current.get("source_url") if isinstance(self.current, dict) else ""
        try:
            from src.web_intake.public_page import canonicalize_public_url
            return canonicalize_public_url(origin or self.url.get().strip())
        except (ValueError, TypeError, ImportError):
            return ""

    def open_source_page(self):
        # Browser launch is only this explicit button. Revalidate without opening page links.
        url = self.get_source_page()
        if url:
            try:
                launched = webbrowser.open_new_tab(url)
            except (webbrowser.Error, OSError):
                launched = False
            if launched:
                self.origin.set("已请求浏览器打开原项目。在网页复制公开作者说明后，可回到这里粘贴。")
            else:
                self.origin.set("未能打开浏览器。请手动打开地址栏里的公开项目链接。")

    def open_wizard_review(self, clue):
        if self.closed or self.pending:
            return None
        text = str(clue or "")
        dialog = SourcesDialog(self, self.start_sources, {"project_text": text[:11000]}, self.on_handoff)
        dialog.title("预览 AI 核验与购买问题（不发送）")
        try:
            from src.web_intake import sanitize_ai_materials
            ready = sanitize_ai_materials(text[:7800])
        except (ImportError, ValueError, TypeError):
            ready = ""
        if ready.strip():
            dialog.draft.insert("1.0", ready)
            dialog.draft_stamp = dialog.read()
            dialog.status.set("请补上实际板号和待核商品规格，先核对草稿。没有发送或下单。")
        else:
            dialog.status.set("尚无安全可用的求助内容。请补充公开资料。")
        return dialog

    def open_excerpt_draft(self):
        if self.closed or self.pending or not self.excerpt:
            return None
        dialog = SourcesDialog(self, self.start_sources, {"project_text": self.excerpt}, self.on_handoff)
        dialog.title("预览 AI 求助稿：公开网页摘录")
        dialog.generate()
        return dialog

    def mcp_info(self):
        guide = tk.Toplevel(self)
        guide.title("AI / MCP 接入（自行选择，不自动配置）")
        guide.transient(self.winfo_toplevel())
        guide.geometry("630x300")
        box = ttk.Frame(guide, padding=16)
        box.pack(fill="both", expand=True)
        for title, detail in (
            ("网页助手", "预览并编辑求助稿，再手动复制。不需要 API 密钥；ForgeLab 不提交。"),
            ("自备密钥咨询", "先明确送到「求助」页。检查模型、正文和费用，再逐次确认发送。"),
            ("MCP 客户端", "在支持本地 stdio 的 MCP 客户端里，按随包 MCP 接入文档手动配置 ForgeLab-MCP.exe。源码说明位于 docs/mcp.md。"
             "图形界面不启动服务、不修改客户端设置，也不会替你获得登录权限。"),
        ):
            ttk.Label(box, text=title, style="Heading.TLabel").pack(anchor="w", pady=(6, 2))
            ttk.Label(box, text=detail, wraplength=560).pack(anchor="w")
        ttk.Button(box, text="关闭", command=guide.destroy).pack(anchor="e", pady=(8, 0))
        return guide

    def paste_dialog(self):
        if not self.pending and not self.closed:
            return SourcesDialog(self, self.start_sources, self.manual_sources, self.on_handoff)
    def close(self):
        self.closed = True
        self._cancel_poll()
