"""Opt-in environment guidance. Entering this view never probes the machine."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import filedialog, ttk

PACKAGE = "查看现成包"
REBUILD = "我准备重新编译"
PROFILES = {"ESP-IDF（ESP32）": "esp-idf", "Keil（STM32）": "keil"}
TOOLS = {"esp-idf": {"esp-idf": "ESP-IDF", "python": "Python", "cmake": "CMake", "ninja": "Ninja"},
         "keil": {"keil": "Keil µVision"}}
STATUS = {
    "NOT_REQUIRED": "不需要检查", "NOT_FOUND": "未发现", "FOUND_UNVERIFIED": "发现但未验证",
    "READY": "已确认（未验证编译）", "TIMEOUT": "检查超时", "INVALID_PATH": "路径无效",
    "ERROR": "检查出错", "PENDING": "尚未检查"
}
OFFICIAL_HOSTS = {
    "docs.espressif.com", "docs.python.org", "www.python.org", "python.org",
    "cmake.org", "www.cmake.org", "ninja-build.org", "www.ninja-build.org",
    "www.keil.com", "keil.com", "www.keil.arm.com", "developer.arm.com", "learn.arm.com"
}


def run_check(intent, profile, manual, untrusted_roots=()):
    from src.environment.diagnostics import inspect_environment
    return inspect_environment(intent=intent, profile=profile, manual=manual,
                               untrusted_roots=untrusted_roots)


def official_source(candidate):
    if not isinstance(candidate, str) or any(ord(c) < 32 for c in candidate):
        return None
    try:
        parsed = urlsplit(candidate)
        if (parsed.scheme == "https" and parsed.hostname in OFFICIAL_HOSTS
                and parsed.username is None and parsed.password is None and parsed.port is None):
            return candidate
    except ValueError:
        pass
    return None


def label_status(code):
    return STATUS.get(code, "未知")


class EnvironmentPane(ttk.Frame):
    def __init__(self, parent, checker=run_check, get_untrusted_roots=lambda: ()):
        super().__init__(parent, padding=(15, 12), style="Page.TFrame")
        self.checker = checker
        self.get_untrusted_roots = get_untrusted_roots
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.generation = 0
        self.closed = False
        self.pending = False
        self.manual = {profile: {} for profile in PROFILES.values()}
        self.details = {}
        self.intent = tk.StringVar(value=PACKAGE)
        self.profile = tk.StringVar(value=next(iter(PROFILES)))
        self.head = tk.StringVar()
        self.next_action = tk.StringVar()
        self.description = tk.StringVar()
        self.copied = tk.StringVar()
        self._make()
        self.invalidate()

    @property
    def profile_id(self):
        return PROFILES[self.profile.get()]

    def _make(self):
        bar = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="你现在要做哪一步？", style="Heading.TLabel").pack(anchor="w")
        row = ttk.Frame(bar, style="Card.TFrame")
        row.pack(fill="x", pady=(6, 3))
        intent = ttk.Combobox(row, textvariable=self.intent, values=(PACKAGE, REBUILD),
                              state="readonly", width=15)
        intent.pack(side="left", padx=(0, 8))
        intent.bind("<<ComboboxSelected>>", lambda _e: self.invalidate())
        self.profiles = ttk.Combobox(row, textvariable=self.profile, values=list(PROFILES),
                                     state="disabled", width=17)
        self.profiles.pack(side="left", padx=(0, 8))
        self.profiles.bind("<<ComboboxSelected>>", lambda _e: self.invalidate())
        self.check_button = ttk.Button(row, text="检查开发环境", command=self.check, style="Accent.TButton")
        self.check_button.pack(side="left")
        ttk.Label(bar, textvariable=self.head, style="Hint.TLabel", wraplength=760).pack(anchor="w")

        body = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        body.pack(fill="x", pady=(0, 8))
        self.table = ttk.Treeview(body, columns=("tool", "state", "version", "source"),
                                  show="headings", selectmode="browse", height=4)
        for key, text, width in (("tool", "工具", 140), ("state", "状态", 145),
                                 ("version", "版本", 145), ("source", "来源", 150)):
            self.table.heading(key, text=text)
            self.table.column(key, width=width, anchor="w")
        self.table.pack(fill="x")
        self.table.bind("<<TreeviewSelect>>", self.show_tool)
        ttk.Label(body, textvariable=self.description, style="Hint.TLabel",
                  wraplength=760).pack(anchor="w", pady=(5, 3))
        actions = ttk.Frame(body, style="Card.TFrame")
        actions.pack(fill="x")
        self.choose_button = ttk.Button(actions, text="手动指定位置…", command=self.choose)
        self.choose_button.pack(side="left")
        self.clear_button = ttk.Button(actions, text="清除指定位置", command=self.clear)
        self.clear_button.pack(side="left", padx=8)
        self.copy_button = ttk.Button(actions, text="复制官方链接", command=self.copy)
        self.copy_button.pack(side="left")
        ttk.Label(actions, textvariable=self.copied, style="Hint.TLabel").pack(side="left", padx=8)

        next_card = ttk.Frame(self, padding=(13, 10), style="Card.TFrame")
        next_card.pack(fill="x")
        ttk.Label(next_card, text="下一步", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(next_card, textvariable=self.next_action, style="Card.TLabel",
                  wraplength=760).pack(anchor="w", pady=(3, 0))
        ttk.Label(next_card, text="只在你点击检查时读取本机资料，不运行导入脚本、不安装、不改系统设置。",
                  style="Hint.TLabel", wraplength=760).pack(anchor="w", pady=(4, 0))

    def placeholders(self):
        return [
            {"id": tool, "label": label, "status": "PENDING", "path": self.manual[self.profile_id].get(tool),
             "source": "manual" if tool in self.manual[self.profile_id] else None}
            for tool, label in TOOLS[self.profile_id].items()
        ]

    def invalidate(self):
        self.generation += 1
        self.pending = False
        if self.job is not None:
            self.job.cancel()
        self.copied.set("")
        if self.intent.get() == PACKAGE:
            self.profiles.configure(state="disabled")
            self.check_button.state(["disabled"])
            self.head.set("查看现成包不需要编译、安装 SDK 或检查本机开发环境。")
            self.next_action.set("到「开源资料清单」看现有材料；核对现成发布包不用 ESP-IDF 或 Keil。")
            self.render([])
        else:
            self.profiles.configure(state="readonly")
            self.check_button.state(["!disabled"])
            self.head.set("选择工具链后按「检查开发环境」。未在 PATH 找到不代表未安装。")
            self.next_action.set("确认作者要求的工具链，再主动检查开发环境。")
            self.render(self.placeholders())

    def check(self):
        if self.closed or self.pending or self.intent.get() != REBUILD:
            return
        self.generation += 1
        token = self.generation
        self.pending = True
        self.check_button.state(["disabled"])
        self.head.set("正在检查所选工具链…")
        self.next_action.set("等这次检查完成再按结果操作。")
        self.render(self.placeholders())
        self.job = self.pool.submit(self.checker, "rebuild", self.profile_id,
                                    dict(self.manual[self.profile_id]), tuple(self.get_untrusted_roots()))
        future = self.job

        def poll():
            if self.closed or token != self.generation or future is not self.job:
                return
            if not future.done():
                self.after(35, poll)
                return
            self.pending = False
            self.check_button.state(["!disabled"])
            try:
                result = future.result()
                self.render(result.get("tools", []))
                self.head.set("本次仅查看开发工具及可用证据；未构建、未烧录。")
                self.next_action.set(str(result.get("next_action") or "查看具体工具的状态后再决定。"))
            except (OSError, ValueError, TypeError, ImportError, AttributeError):
                self.head.set("这次检查没有完成；没有运行或安装项目程序。")
                self.next_action.set("重试检查，或按作者文档手动确认对应工具。")
        poll()

    def selected_tool(self):
        selection = self.table.selection()
        return selection[0] if selection and selection[0] in TOOLS[self.profile_id] else None

    def choose(self):
        tool = self.selected_tool()
        if self.intent.get() != REBUILD or tool is None:
            return
        options = {"parent": self, "title": f"选择 {TOOLS[self.profile_id][tool]} 的本机位置"}
        path = (filedialog.askdirectory(**options) if tool == "esp-idf"
                else filedialog.askopenfilename(**options, filetypes=[("程序", "*.exe"), ("所有文件", "*")]))
        if path:
            self.set_manual(tool, path)

    def set_manual(self, tool, path):
        if self.intent.get() != REBUILD or tool not in TOOLS[self.profile_id]:
            return
        if path:
            self.manual[self.profile_id][tool] = str(path)
        else:
            self.manual[self.profile_id].pop(tool, None)
        self.invalidate()
        if self.table.exists(tool):
            self.table.selection_set(tool)
            self.show_tool()
        self.next_action.set("已更新本机位置。点击「检查开发环境」复查。")

    def clear(self):
        tool = self.selected_tool()
        if tool is not None:
            self.set_manual(tool, None)

    def copy(self):
        url = official_source(self.details.get(self.selected_tool(), {}).get("official_url"))
        if url:
            self.clipboard_clear()
            self.clipboard_append(url)
            self.copied.set("已复制；没有打开网页。")

    def render(self, rows):
        current = self.selected_tool()
        self.details = {row["id"]: row for row in rows if row.get("id") in TOOLS[self.profile_id]}
        for item in self.table.get_children():
            self.table.delete(item)
        texts = {"manual": "手动指定", "path": "PATH", "environment": "环境记录",
                 "env": "环境记录", "none": "—"}
        for tool, row in self.details.items():
            source = row.get("source")
            self.table.insert("", "end", iid=tool, values=(
                row.get("label") or TOOLS[self.profile_id][tool],
                label_status(row.get("status")), row.get("version") or "—",
                texts.get(source, source or "—"),
            ))
        if self.details:
            self.table.selection_set(current if current in self.details else next(iter(self.details)))
        self.show_tool()

    def show_tool(self, _e=None):
        tool = self.selected_tool()
        active = self.intent.get() == REBUILD and tool is not None
        row = self.details.get(tool, {})
        url = official_source(row.get("official_url"))
        self.choose_button.state(["!disabled"] if active else ["disabled"])
        self.clear_button.state(["!disabled"] if active and tool in self.manual[self.profile_id] else ["disabled"])
        self.copy_button.state(["!disabled"] if active and url else ["disabled"])
        lines = [str(row.get("reason") or ("可指定位置，再主动复查。" if active else "没有执行检测。"))]
        if row.get("path"):
            lines.append(f"本机位置：{row['path']}")
        if url:
            lines.append("官方入口：" + url)
        self.description.set("\n".join(lines))

    def close(self):
        self.closed = True
        self.pool.shutdown(wait=False, cancel_futures=True)
