"""Beginner-first local guide; diagnostics and conclusions stay in the child panes."""
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk


def window_fit(screen_width, screen_height):
    """Fit the client to Tk's logical screen extent, leaving room for chrome/taskbar."""
    available_w=max(1,screen_width-24)
    available_h=max(1,screen_height-100)
    width=min(1080,available_w)
    height=min(760,available_h)
    return (width,height),(min(710,width),min(520,height))


@dataclass(frozen=True)
class Guidance:
    button: str
    route: str
    title: str
    detail: str
    badge: str


def recommend(*, context="materials", has_folder=False, scan_state="idle", report=None):
    """One recommendation, no synthesis of a new evidence verdict."""
    if context == "url":
        return Guidance("返回项目向导","url","先从公开项目网址开始",
                        "读取后按采购、下载、教程、AI 核验、烧录准备逐步走。"
                        "网址受限时可手动粘贴作者说明。","项目向导")
    if context == "demo":
        report = report or {}
        overall = report.get("overall")
        if overall == "SIGNAL_CONFLICT":
            return Guidance("查看冲突并手动选包", "comparison", "文件相符，不等于整包配套",
                            "先看哪条线冲突。只有核对结果给出可复验的替代包时，才手动换包。",
                            "配套核对")
        if overall == "SCOPED_MATCH":
            return Guidance("查看本次核对依据", "comparison", "已核对项一致，不是整板结论",
                            "检查文件、SDA、SCL 各自的证据。供电、烧录与实物功能不在本次范围内。",
                            "配套核对")
        return Guidance("打开当前配套核对", "comparison", "先查看这组样例的核对结果",
                        "核对器只读取已保存的证据。资料不足时保留未知，不猜匹配的文件名。",
                        "配套核对")
    if not has_folder:
        return Guidance("选择资料目录…", "choose", "先弄清你下载了什么",
                        "把开源硬件资料目录交给 ForgeLab。它只做清点，不执行文件、不解压，也不替你挑固件。",
                        "资料导入")
    if scan_state == "failed":
        return Guidance("重新选择资料目录…", "choose", "这次没读取到清单",
                        "请选择可读取的普通文件夹。原先的资料和报告没有被修改。",
                        "资料导入")
    if scan_state == "selection":
        return Guidance("选择要复刻的工程", "materials", "这里有多个工程入口",
                        "先选你实际需要的工程，再看对应清单。不同工程的材料不会合在一起。",
                        "资料导入")
    if scan_state == "running":
        return Guidance("查看资料清点进度", "materials", "正在读取你的资料目录",
                        "新目录扫描完再看结果；不会沿用旧目录的清单。", "资料导入")
    return Guidance("查看资料清单", "materials", "已有资料目录，先核实再选固件",
                    "清单里的「找到」只是文件线索。先确认板卡版本；只有决定自行编译，才需要检查开发环境。",
                    "资料导入")


class GuidePane(ttk.Frame):
    def __init__(self, parent, on_route, *, simulated_demo=False, demo_available=True):
        super().__init__(parent, padding=(14, 12), style="Page.TFrame")
        self.on_route = on_route
        self.simulated_demo = simulated_demo
        self.demo_available = demo_available
        self.active = None
        self.caption = tk.StringVar()
        self.hero_title = tk.StringVar()
        self.hero_detail = tk.StringVar()
        self.button_text = tk.StringVar()
        self.labels = {}
        self._build()

    def _build(self):
        card = ttk.Frame(self, padding=(17, 13), style="Card.TFrame")
        card.pack(fill="x", pady=(0, 9))
        ttk.Label(card, textvariable=self.caption, style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=self.hero_title, style="Hero.TLabel").pack(anchor="w", pady=(3, 4))
        self.description = ttk.Label(card, textvariable=self.hero_detail, style="Hint.TLabel", wraplength=700)
        self.description.pack(anchor="w")
        self.primary = ttk.Button(card, textvariable=self.button_text,
                                  command=self.go, style="Accent.TButton")
        self.primary.pack(anchor="w", pady=(10, 0))
        card.bind("<Configure>", lambda e: self.description.configure(wraplength=max(200, e.width - 56)))

        routes = ttk.Frame(self, style="Page.TFrame")
        routes.pack(fill="x", pady=(0, 9))
        # Utility entry points are visually secondary to the sole recommended action.
        choices = (
            ("粘贴网址生成清单", "url", "先从一条公开网址开始；受限页也可粘贴可见说明。"),
            ("我的开源资料", "materials", "导入目录、查缺件；不替你识别实物板型。"),
            (("样例准备说明" if not self.demo_available else
              "模拟错包演示" if self.simulated_demo else "真实错包演示"), "demo",
             ("真实证据和公开素材尚未就绪，不会给出配套结论。" if not self.demo_available else
              "公开合成输入；只演练 A/B，不代表硬件实测。" if self.simulated_demo
              else "固定 B 图纸，从 A 包冲突开始，再亲手换包。")),
            ("准备自行编译", "environment", "只有主动选择重编并点检查，才读取工具线索。"),
        )
        for i, (title, route, detail) in enumerate(choices):
            routes.columnconfigure(i, weight=1, uniform="routes")
            entry = ttk.Frame(routes, padding=(11, 9), style="Card.TFrame")
            entry.grid(row=0, column=i, sticky="nsew", padx=((0, 5) if i == 0 else ((5, 0) if i == len(choices) - 1 else 5)))
            ttk.Button(entry, text=title, command=lambda dest=route: self.on_route(dest)).pack(anchor="w")
            label = ttk.Label(entry, text=detail, style="Hint.TLabel", wraplength=190)
            label.pack(anchor="w", pady=(5, 0))
            entry.bind("<Configure>", lambda e, child=label: child.configure(wraplength=max(135, e.width - 35)))

        status = ttk.Frame(self, padding=(12, 10), style="Card.TFrame")
        status.pack(fill="x")
        ttk.Label(status, text="当前进度", style="Heading.TLabel").pack(anchor="w")
        for key, title in (("source", "资料"), ("proof", "样例"), ("environment", "环境")):
            row = ttk.Frame(status, style="Card.TFrame")
            row.pack(fill="x", pady=(4, 0))
            ttk.Label(row, text=title, width=7, style="Eyebrow.TLabel").pack(side="left")
            v = self.labels[key] = tk.StringVar()
            child = ttk.Label(row, textvariable=v, style="Hint.TLabel", wraplength=650)
            child.pack(side="left", expand=True, anchor="w", fill="x")
            row.bind("<Configure>", lambda e, widget=child: widget.configure(wraplength=max(170, e.width - 120)))

    def render(self, guidance, *, source, proof, environment):
        self.active = guidance
        self.caption.set("推荐下一步  ·  " + guidance.badge)
        self.hero_title.set(guidance.title)
        self.hero_detail.set(guidance.detail)
        self.button_text.set(guidance.button)
        for key, text in (("source", source), ("proof", proof), ("environment", environment)):
            self.labels[key].set(text)

    def go(self):
        if self.active is not None:
            self.on_route(self.active.route)
