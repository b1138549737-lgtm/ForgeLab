"""Generate a read-only download checklist from one explicitly submitted project link."""
from concurrent.futures import Future
import re
from threading import Thread
import time
from dataclasses import dataclass
from urllib.parse import urlsplit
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
                         safe_notice(row.get("source"))[:36])
        groups[i].append(value)
    return tuple(row for group in groups for row in group)


def run_intake(url, pasted_text=None):
    if pasted_text is not None:
        return run_sources({"project_text": pasted_text})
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



class UrlIntakePane(ttk.Frame):
    def __init__(self, parent, on_import, analyzer=run_intake, source_analyzer=run_sources, on_handoff=None):
        super().__init__(parent, padding=(15, 11), style="Page.TFrame")
        self.on_import = on_import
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
        self._make()
        self.url.trace_add("write", self.new_url)
        self.discard()

    def _make(self):
        card = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        card.pack(fill="x", pady=(0, 7))
        ttk.Label(card, text="粘贴公开网页链接，列下载清单", style="Heading.TLabel").pack(anchor="w")
        line = ttk.Frame(card, style="Card.TFrame")
        line.pack(fill="x", pady=(5, 3))
        self.entry = ttk.Entry(line, textvariable=self.url)
        self.entry.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.entry.bind("<Return>", lambda _e: self.start())
        self.read = ttk.Button(line, text="生成下载清单", style="Accent.TButton", command=self.start)
        self.read.pack(side="left")
        ttk.Button(line, text="填入示例", command=lambda: self.url.set(EXAMPLE_URL)).pack(side="left", padx=(6, 0))
        ttk.Label(card, text="公开 HTTPS 项目页不限平台。点击生成才读取这一页；不读取登录内容、不自动跟随附件或下载。",
                  style="Hint.TLabel", wraplength=750).pack(anchor="w")

        metadata = ttk.Frame(self, padding=(13, 8), style="Card.TFrame")
        metadata.pack(fill="x", pady=(0, 7))
        actions = ttk.Frame(metadata, style="Card.TFrame")
        actions.pack(side="right", padx=(7, 0))
        self.paste = ttk.Button(actions, text="粘贴描述 / B站 / 网盘…", command=self.paste_dialog)
        self.paste.pack(anchor="e")
        self.preview_ai = ttk.Button(actions, text="预览 AI 求助稿", command=self.open_excerpt_draft)
        self.preview_ai.pack(anchor="e", pady=(3, 0))
        ttk.Label(metadata, textvariable=self.head, style="Heading.TLabel", wraplength=570).pack(anchor="w")
        ttk.Label(metadata, textvariable=self.origin, style="Hint.TLabel", wraplength=570).pack(anchor="w", pady=(2, 0))

        tablebox = ttk.Frame(self, style="Card.TFrame")
        tablebox.pack(fill="both", expand=True, pady=(0, 7))
        self.table = ttk.Treeview(tablebox, columns=("priority", "material", "source", "link"),
                                  show="headings", selectmode="browse", height=6)
        for key, title, width, stretch in (
            ("priority", "下载顺序", 137, False), ("material", "材料", 330, True),
            ("source", "来自", 135, False), ("link", "链接", 124, False)
        ):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, minwidth=85, stretch=stretch, anchor="w")
        self.table.bind("<<TreeviewSelect>>", self.show_item)
        scroll = ttk.Scrollbar(tablebox, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="both", expand=True)

        details = ttk.Frame(self, padding=(13, 8), style="Card.TFrame")
        details.pack(fill="x", pady=(0, 7))
        self.detail = ttk.Label(details, text="选中一项材料，查看说明和可复制链接。",
                                style="Hint.TLabel", wraplength=740)
        self.detail.pack(anchor="w")
        row = ttk.Frame(details, style="Card.TFrame")
        row.pack(fill="x", pady=(4, 0))
        self.link_box = ttk.Entry(row, textvariable=self.link, state="readonly")
        self.link_box.pack(side="left", fill="x", expand=True)
        self.copy_button = ttk.Button(row, text="复制材料链接", command=self.copy)
        self.copy_button.pack(side="left", padx=(8, 0))
        ttk.Label(details, textvariable=self.copy_note, style="Hint.TLabel").pack(anchor="w")

        next_card = ttk.Frame(self, padding=(13, 8), style="Card.TFrame")
        next_card.pack(fill="x")
        foot_actions = ttk.Frame(next_card, style="Card.TFrame")
        foot_actions.pack(side="right", padx=(5, 0))
        ttk.Button(foot_actions, text="下载后，清点本地目录…", command=self.on_import).pack(side="right")
        ttk.Button(foot_actions, text="AI / MCP 接入", command=self.mcp_info).pack(side="right", padx=(0, 6))
        ttk.Label(next_card, text="下一步", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(next_card, textvariable=self.next_action, style="Card.TLabel", wraplength=570).pack(anchor="w")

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
        self.rows = ()
        self._render_rows()
        self.head.set("尚未生成清单")
        self.origin.set("支持范围以项目页和可核实的资料为准。")
        self.next_action.set("有公开项目链接就粘贴生成；没有链接可从描述、B站简介或网盘文件名开始。")
        self._controls()

    def _controls(self):
        text = self.url.get().strip()
        enabled = not self.pending and bool(text)
        self.read.state(["!disabled"] if enabled else ["disabled"])
        self.paste.state(["!disabled"] if not self.pending else ["disabled"])
        self.preview_ai.state(["!disabled"] if self.excerpt and not self.pending else ["disabled"])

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
                self.head.set("等待超时")
                self.origin.set("界面已停止等待旧结果；没有下载文件。")
                self.next_action.set("用公开项目页正文生成清单，或稍后再试。")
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
                if multiple:
                    self.head.set("无法整理这组公开材料")
                    self.origin.set("请粘贴简短的公开可见描述，不要粘贴账号、私有链接或登录令牌。")
                    self.next_action.set("修订粘贴内容后再生成本地清单。")
                else:
                    self.head.set("这个链接不能直接读取")
                    self.origin.set("请输入不含账户或密钥的公开 HTTPS 页面链接；受限内容可粘贴可见说明。")
                    self.next_action.set("改用「粘贴描述 / B站 / 网盘」在本地整理，不需要项目网址。")
            except (AttributeError, KeyError, TypeError, OSError, ImportError, RuntimeError):
                self.head.set("暂时无法整理这个项目")
                self.origin.set("没有下载任何文件。也可以改用公开页面正文。")
                self.next_action.set("粘贴该公开项目页的正文，再试本地整理。")
        poll()
        return "break"

    def render(self, data):
        self.current = data
        status = data.get("source_status")
        label, info = ORIGINS.get(status, ORIGINS["unavailable"])
        self.head.set(f"{str(data.get('title') or '项目材料清单')[:125]}  ·  {label}")
        self.rows = present_items(data)
        self.excerpt = excerpt_for_draft(data)
        self._controls()
        details = safe_notice(data.get("source_detail"))
        self.origin.set("  ".join(part for part in (info, details, f"显示 {len(self.rows)} 项。") if part))
        self._render_rows()
        self.next_action.set(str(data.get("next_action") or
                                 "先核对板卡版本，再按项目页手动下载。"))

    def _render_rows(self):
        for iid in self.table.get_children():
            self.table.delete(iid)
        for i, row in enumerate(self.rows):
            self.table.insert("", "end", iid=str(i), values=(
                row.group, row.title, row.source or "—", "可复制链接" if row.url else "暂无可核实链接"
            ))
        if self.rows:
            self.table.selection_set("0")
        self.show_item()

    def show_item(self, _event=None):
        selected = self.table.selection()
        row = self.rows[int(selected[0])] if selected and int(selected[0]) < len(self.rows) else None
        self.detail.configure(text=(row.note or "先核实项目版本；不根据文件名判断可烧录。") if row else
                              "选中一项材料，查看说明和可复制链接。")
        self.link.set(row.url if row and row.url else "")
        self.copy_note.set("")
        self.copy_button.state(["!disabled"] if self.link.get() else ["disabled"])

    def copy(self):
        link = copyable_url(self.link.get())
        if link:
            self.clipboard_clear()
            self.clipboard_append(link)
            self.copy_note.set("已复制链接。未打开网页，未下载。")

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
