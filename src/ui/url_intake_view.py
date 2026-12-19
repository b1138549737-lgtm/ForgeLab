"""Generate a read-only download checklist from one explicitly submitted project link."""
from concurrent.futures import Future
import re
from threading import Thread
import time
from dataclasses import dataclass
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import messagebox, ttk


ORIGINS = {
    "live": ("实时公开页面", "下面的线索来自本次取得的公开页面，不代表文件已下载。"),
    "snapshot": ("本地版本快照", "未能确认当前页面；下方只反映已记录的版本，不代表网页现在仍相同。"),
    "pasted": ("你粘贴的页面正文", "只整理你给的文字；未联网核实其来源、版本或附件可用性。"),
    "unavailable": ("未能读取公开资料", "不把未知当成没有；可粘贴公开项目页的正文继续。"),
}
REQUIRED = {"essential", "required", "must", "核心", "优先", "必需", "必须", "必下", "优先下载"}
OPTIONAL = {"conditional", "optional", "recommended", "supplementary", "按需", "可选", "扩展", "备选", "补充"}
DEADLINE = 12.0
_PRIVATE = re.compile(r"(?i)[a-z]:[\\\/]|\\\\|/(?:home|users|private|tmp)/|"
                      r"(?:api[_ -]?key|authorization|token|password|密钥|令牌|密码)\s*[:=：]|"
                      r"\bbearer\s+|https?://|sk[-_][a-z0-9._-]{8,}")


def safe_notice(value):
    if not isinstance(value, str) or _PRIVATE.search(value):
        return ""
    return " ".join(value.split())[:220]


def launch_worker(analyzer, url, pasted_text):
    """A blocked DNS lookup cannot keep the Windows desktop process alive."""
    future = Future()

    def run():
        if not future.set_running_or_notify_cancel():
            return
        try:
            future.set_result(analyzer(url, pasted_text=pasted_text))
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
                         copyable_url(row.get("url")), str(row.get("note") or "")[:700])
        groups[i].append(value)
    return tuple(row for group in groups for row in group)


def run_intake(url, pasted_text=None):
    from src.web_intake import analyze
    return analyze(url, pasted_text=pasted_text)


class UrlIntakePane(ttk.Frame):
    def __init__(self, parent, on_import, analyzer=run_intake):
        super().__init__(parent, padding=(15, 11), style="Page.TFrame")
        self.on_import = on_import
        self.analyzer = analyzer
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
        self._make()
        self.url.trace_add("write", self.discard)
        self.discard()

    def _make(self):
        card = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        card.pack(fill="x", pady=(0, 7))
        ttk.Label(card, text="从项目链接列下载清单", style="Heading.TLabel").pack(anchor="w")
        line = ttk.Frame(card, style="Card.TFrame")
        line.pack(fill="x", pady=(5, 3))
        self.entry = ttk.Entry(line, textvariable=self.url)
        self.entry.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.entry.bind("<Return>", lambda _e: self.start())
        self.read = ttk.Button(line, text="生成下载清单", style="Accent.TButton", command=self.start)
        self.read.pack(side="left")
        ttk.Label(card, text="粘贴公开项目页链接。只有点生成才读取公开页面；不登录、不跟随附件、不自动下载。",
                  style="Hint.TLabel", wraplength=750).pack(anchor="w")

        metadata = ttk.Frame(self, padding=(13, 8), style="Card.TFrame")
        metadata.pack(fill="x", pady=(0, 7))
        self.paste = ttk.Button(metadata, text="改用粘贴页面正文…", command=self.paste_dialog)
        self.paste.pack(side="right", padx=(7, 0))
        ttk.Label(metadata, textvariable=self.head, style="Heading.TLabel", wraplength=570).pack(anchor="w")
        ttk.Label(metadata, textvariable=self.origin, style="Hint.TLabel", wraplength=570).pack(anchor="w", pady=(2, 0))

        tablebox = ttk.Frame(self, style="Card.TFrame")
        tablebox.pack(fill="both", expand=True, pady=(0, 7))
        self.table = ttk.Treeview(tablebox, columns=("priority", "material", "link"),
                                  show="headings", selectmode="browse", height=6)
        for key, title, width, stretch in (
            ("priority", "下载顺序", 142, False), ("material", "材料", 400, True), ("link", "出处", 130, False)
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
        ttk.Button(next_card, text="下载后，清点本地目录…", command=self.on_import).pack(side="right")
        ttk.Label(next_card, text="下一步", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(next_card, textvariable=self.next_action, style="Card.TLabel", wraplength=570).pack(anchor="w")

    def _cancel_poll(self):
        if self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    def discard(self, *_ignored):
        if self.closed:
            return
        self.generation += 1
        self.pending = False
        self._cancel_poll()
        self.job = None
        self.current = None
        self.rows = ()
        self._render_rows()
        self.head.set("尚未生成清单")
        self.origin.set("支持范围以项目页和可核实的资料为准。")
        self.next_action.set("先粘贴公开项目链接，再点「生成下载清单」。")
        self._controls()

    def _controls(self):
        text = self.url.get().strip()
        enabled = not self.pending and bool(text)
        self.read.state(["!disabled"] if enabled else ["disabled"])
        self.paste.state(["!disabled"] if enabled else ["disabled"])

    def start(self, pasted_text=None):
        url = self.url.get().strip()
        if self.closed or self.pending or not url:
            return "break"
        self.discard()
        token = self.generation
        self.pending = True
        self.head.set("正在整理项目页资料…" if pasted_text is None else "正在本地整理粘贴内容…")
        self.origin.set("旧清单已清除；切换链接后不会显示旧结果。")
        self.next_action.set("等这次整理完成，再查看需要手动下载的材料。")
        self._controls()
        lane = "network" if pasted_text is None else "local"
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
                future = self.job = self.lanes[lane] = launch_worker(self.analyzer, url, pasted_text)
            if not future.done():
                again()
                return
            self.pending = False
            self._controls()
            try:
                data = future.result()
                self.render(data)
            except ValueError:
                self.head.set("没有用到可支持的项目链接")
                self.origin.set("请粘贴项目详情页的完整公开 HTTPS 链接，不要粘贴登录或网盘链接。")
                self.next_action.set("改用支持的项目详情链接，再生成清单。")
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
                row.group, row.title, "可复制链接" if row.url else "暂无可核实链接"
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

    def paste_dialog(self):
        if self.pending or not self.url.get().strip():
            return
        dialog = tk.Toplevel(self)
        dialog.title("粘贴公开项目页正文")
        dialog.transient(self.winfo_toplevel())
        dialog.geometry("600x380")
        box = ttk.Frame(dialog, padding=12)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text="只粘贴公开的材料说明，不要粘贴账号、密钥、登录页内容或私有链接。",
                  wraplength=550).pack(anchor="w", pady=(0, 6))
        editor = tk.Text(box, width=60, height=11, wrap="word")
        editor.pack(fill="both", expand=True)
        editor.focus_set()

        def submit():
            text = editor.get("1.0", "end-1c").strip()
            if not 0 < len(text) <= 32000:
                messagebox.showinfo("检查正文", "请输入非空的公开正文，不超过 32000 字。", parent=dialog)
                return
            dialog.destroy()
            self.start(pasted_text=text)
        ttk.Button(box, text="仅在本地生成", command=submit).pack(anchor="e", pady=(8, 0))
        dialog.grab_set()

    def close(self):
        self.closed = True
        self._cancel_poll()
