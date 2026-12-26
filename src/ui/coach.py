"""First-run coach. The user's project and the bundled A/B example stay separate."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from src.ui.journal import Journal, PHASES, PART_STATES

NAV = "#142F38"
AQUA = "#85E5CA"
ACCENT = "#087560"
INK = "#18323B"
DIM = "#4A6269"
MINT = "#E9F6F1"
WHITE = "#FFFFFF"
FONT = "Microsoft YaHei UI"


def label(parent, text, size=10, color=INK, bold=False, width=0, **kw):
    return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color, anchor="w",
                    font=(FONT, size, "bold" if bold else "normal"),
                    justify="left", wraplength=width, **kw)


def button(parent, text, command, *, bg="#EFF4F5", fg=INK, pad=7):
    b = tk.Button(parent, text=text, command=command, bd=0, relief="flat", anchor="w",
                  font=(FONT, 10, "bold"), padx=13, pady=pad, bg=bg, fg=fg, cursor="hand2",
                  activebackground="#CDEFE4", activeforeground=INK, highlightthickness=1,
                  highlightcolor=ACCENT, highlightbackground=bg)
    b.bind("<Enter>", lambda e: b.configure(bg="#D7F2E9", fg=INK))
    b.bind("<Leave>", lambda e: b.configure(bg=bg, fg=fg))
    b.bind("<Return>", lambda e: b.invoke())
    return b


def inventory_summary(rows):
    safe = {"物料清单", "本地原理图 / PCB 原工程", "原理图 / PCB 原工程", "源码入口",
            "固件候选", "升级 / OTA 候选", "发布与构建记录", "外壳或 3D 模型", "说明材料",
            "随包程序 / 驱动", "主控固件 · Project.hex", "主控源码 · Keil 工程"}
    return "本地资料 · " + (" / ".join(f"{title} {status}" for title, status, *_ in rows
        if title in safe and status in {"已找到", "待确认", "缺失", "需注意"})[:500] or "未提取通用类别")


class Coach(ttk.Frame):
    def __init__(self, parent, navigate, ask, inputs, changed):
        super().__init__(parent, style="Page.TFrame", padding=(0, 9, 0, 0))
        self.navigate, self.ask, self.inputs, self.changed = navigate, ask, inputs, changed
        self.book = Journal()
        self.revision = 0
        self.dirty = False
        self.attached = {}
        self.note = tk.StringVar(self)
        self.item = tk.StringVar(self)
        self.status = tk.StringVar(self)
        self.register_entry = self.register(lambda val: len(val) <= 240 and
                                              all(c.isprintable() for c in val))
        self.wrap = []
        nav = tk.Frame(self, bg=NAV)
        nav.pack(side="left", fill="y", padx=(0, 12))
        self.rail_canvas = tk.Canvas(nav, width=222, bg=NAV, highlightthickness=0)
        self.rail_canvas.pack(side="left", fill="y")
        self.rail = tk.Frame(self.rail_canvas, bg=NAV)
        self.rail_canvas.create_window(0, 0, anchor="nw", window=self.rail, width=222)
        self.rail.bind("<Configure>", lambda e:self.rail_canvas.configure(scrollregion=self.rail_canvas.bbox("all")))
        self.rail_canvas.bind("<MouseWheel>", self.rail_wheel)
        self.scroller = tk.Canvas(self, bg=WHITE, highlightthickness=0, width=350)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.scroller.yview)
        self.scroller.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.scroller.pack(side="left", expand=True, fill="both")
        self.card = tk.Frame(self.scroller, bg=WHITE, padx=22, pady=17)
        self.container = self.scroller.create_window(0, 0, anchor="nw", window=self.card)
        self.scroller.bind("<Configure>", self.resize)
        self.card.bind("<Configure>", lambda e: self.scroller.configure(
            scrollregion=self.scroller.bbox("all")))
        self.paint()
        self.note.trace_add("write", self.edit)

    def resize(self, event):
        self.scroller.itemconfigure(self.container, width=event.width)
        for widget in self.wrap:
            widget.configure(wraplength=max(180, event.width-96))

    def rail_wheel(self, event):
        if self.rail.winfo_height() > self.rail_canvas.winfo_height():
            self.rail_canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def wheel(self, event):
        if self.card.winfo_height() > self.scroller.winfo_height():
            self.scroller.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def touch(self):
        self.dirty = True
        self.revision += 1
        self.changed()

    def edit(self, *_):
        text = self.note.get().strip()
        if text != self.book.notes.get(self.book.key, ""):
            if text:
                self.book.notes[self.book.key] = text
            else:
                self.book.notes.pop(self.book.key, None)
            self.touch()

    def advance(self, index):
        try:
            self.book.choose(index)
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.item.set("")
        self.touch()
        self.paint()

    def back(self):
        if len(self.book.path) > 1:
            self.book.path.pop()
            self.item.set("")
            self.touch()
            self.paint()

    def confirm_replace(self):
        return not self.dirty or messagebox.askyesno("尚未保存", "放弃当前未保存的进度？", parent=self)

    def replace(self, book):
        self.book = book
        self.attached.clear()
        self.item.set("")
        self.touch()
        self.dirty = False
        self.paint()

    def reset(self):
        if self.confirm_replace():
            self.replace(Journal())

    def save(self):
        path = filedialog.asksaveasfilename(parent=self, title="保存本地笔记 · 含你填写的文字，请勿填入密钥",
            defaultextension=".json", initialfile="我的复刻进度.json", filetypes=[("复刻进度", "*.json")])
        if not path:
            return False
        tmp = None
        try:
            dest = Path(path)
            if dest.suffix.lower() != ".json":
                raise ValueError
            if dest.exists():
                Journal.load(dest)  # Never replace a manifest or unrelated file.
            from tempfile import NamedTemporaryFile
            with NamedTemporaryFile("w", encoding="utf-8", dir=dest.parent,
                                    prefix=".forge-", delete=False) as stream:
                tmp = Path(stream.name)
                stream.write(self.book.dumps())
            tmp.replace(dest)
        except (OSError, ValueError, RecursionError):
            messagebox.showerror("未保存", "请选择可写目录中的新 JSON 文件。不能覆盖其他类型的资料。", parent=self)
            return False
        finally:
            if tmp is not None and tmp.exists():
                tmp.unlink(missing_ok=True)
        self.dirty = False
        self.status.set("进度已保存。下次点「继续上次」选择这份文件。")
        return True

    def resume(self):
        path = filedialog.askopenfilename(parent=self, title="打开以前保存的复刻进度",
                                          filetypes=[("复刻进度", "*.json")])
        if path:
            try:
                book = Journal.load(path)
            except (OSError, ValueError, RecursionError):
                messagebox.showerror("未打开", "文件无效或无法读取。当前进度保留。", parent=self)
                return
            if self.confirm_replace():
                self.replace(book)
                self.status.set("已恢复用户笔记。网页和文件需重新关联，未恢复任何工程结论。")

    def check_inputs(self):
        current = self.inputs()
        stale = [key for key, value in self.attached.items() if current.get(key) != value]
        for key in stale:
            del self.attached[key]
        if stale:
            self.revision += 1
        return current

    def attach(self, key):
        current = self.check_inputs()
        if key in self.attached:
            del self.attached[key]
        elif key in current:
            self.attached[key] = current[key]
        self.revision += 1
        self.changed()
        self.paint()

    def ask_here(self):
        self.check_inputs()
        try:
            text = self.book.prompt("\n".join(v[2] for v in self.attached.values()))
        except ValueError:
            self.status.set("请缩短备注，去除隐私信息后再试。")
            return
        self.ask(text)

    def part(self, index=None, remove=False):
        parts = self.book.parts
        if index is None:
            value = self.item.get().strip()
            try:
                self.book.add_lines(value)
            except ValueError as exc:
                self.status.set(str(exc))
                return
            self.item.set("")
        elif remove:
            parts.pop(index)
        else:
            row = parts[index]
            row[1] = PART_STATES[(PART_STATES.index(row[1])+1) % len(PART_STATES)]
        self.touch()
        pos = self.scroller.yview()[0]
        self.paint()
        self.scroller.yview_moveto(pos)

    def entry(self, parent, var):
        validate = self.register_entry
        return ttk.Entry(parent, textvariable=var, validate="key",
                         validatecommand=(validate, "%P"), width=16, font=(FONT, 10))

    def paste_list(self, source=""):
        window = tk.Toplevel(self)
        window.title("整理物料")
        window.transient(self.winfo_toplevel())
        panel = tk.Frame(window, bg=WHITE, padx=22, pady=20)
        panel.pack(fill="both", expand=True)
        label(panel, "粘贴作者清单或 AI 整理的材料", 13, INK, True).pack(anchor="w")
        label(panel, "每行一项，可直接粘贴表格。删掉表头、链接和隐私信息。"
              "记录均标为待确认，不代表可以购买。", 10, DIM, width=465).pack(fill="x", pady=8)
        box = tk.Text(panel, font=(FONT, 10), width=62, height=10, wrap="word", undo=True)
        box.pack(fill="both", expand=True)
        if source:
            box.insert("1.0", source[:8000])
        warning = label(panel, "", 9, "#A44214")
        warning.pack(fill="x", pady=6)
        def apply():
            try:
                self.book.add_lines(box.get("1.0", "end-1c"))
            except ValueError as exc:
                warning.configure(text=str(exc))
                return
            window.destroy()
            self.touch()
            self.paint()
        button(panel, "加入待确认清单", apply, bg=ACCENT, fg=WHITE).pack(side="right")
        button(panel, "取消", window.destroy).pack(side="left")
        window.grab_set()
        box.focus_set()

    def inventory(self):
        self.text("我的物料表　·　点状态可切换待确认、还缺、已备齐", 10, ACCENT, True)
        row = tk.Frame(self.card, bg=WHITE)
        row.pack(fill="x", pady=(5, 8))
        entry = self.entry(row, self.item)
        entry.pack(side="left", fill="x", expand=True, ipady=4)
        entry.bind("<Return>", lambda e: self.part())
        button(row, "批量粘贴", self.paste_list, pad=4).pack(side="right")
        button(row, "＋ 添加", self.part, pad=4).pack(side="right", padx=(6, 0))
        if self.book.parts:
            self.text("    /    ".join(f"{s}  {sum(t == s for _, t in self.book.parts)}" for s in PART_STATES), 9)
        for i, (name, status) in enumerate(self.book.parts):
            row = tk.Frame(self.card, bg=WHITE)
            row.pack(fill="x", pady=2)
            button(row, "移除", lambda j=i: self.part(j, True), pad=3).pack(side="right")
            button(row, status, lambda j=i: self.part(j), bg=MINT, fg=ACCENT,
                   pad=3).pack(side="right", padx=5)
            label(row, name, width=235).pack(side="left", fill="x", expand=True)

    def text(self, txt, size=10, color=DIM, bold=False, parent=None, pady=2):
        widget = label(parent or self.card, txt, size, color, bold,
                       width=max(180, self.scroller.winfo_width()-96))
        self.wrap.append(widget)
        widget.pack(fill="x", pady=pady)
        return widget

    def sidebar(self):
        rail = self.rail
        box = tk.Frame(rail, bg=NAV, padx=15, pady=15)
        box.pack(fill="x")
        label(box, "我的复刻   /   个人进度", 10, AQUA, True).pack(anchor="w")
        project = self.book.notes.get("start", "新项目")
        label(box, project[:16] + ("…" if len(project)>16 else ""), 12, WHITE, True, 188).pack(
            anchor="w", pady=(7, 9))
        for i, name in enumerate(PHASES):
            active = i == self.book.step.phase
            t = label(box, f"  {i+1:02}    {name}" + ("    ‹" if active else ""), 10,
                      AQUA if active else "#C7D9DB", active, pady=3)
            if active:
                t.configure(bg="#23505A")
            t.pack(fill="x")
        for title, command in [("保存进度", self.save), ("继续上次…", self.resume), ("新项目", self.reset)]:
            button(box, title, command, bg="#244951", fg=WHITE, pad=4).pack(fill="x", pady=(5, 0))

    def paint(self):
        self.wrap = []
        for parent in (self.card, self.rail):
            for child in parent.winfo_children():
                child.destroy()
        self.sidebar()
        book = self.book
        step = book.step
        self.status.set("")
        self.note.set(book.notes.get(book.key, ""))
        top = tk.Frame(self.card, bg=WHITE)
        top.pack(fill="x")
        if len(book.path) > 1:
            button(top, "← 上一步", self.back, pad=4).pack(side="right")
        label(top, "当前任务   /   " + PHASES[step.phase], 10, ACCENT, True).pack(side="left")
        self.text(step.title, 16, INK, True, pady=(5, 3))
        self.text(step.why, pady=(0, 8))
        in_focus = book.key in ("start", "plan", "missing", "parts", "which", "release", "board")
        if in_focus:
            self.resources()
        if book.key in ("build", "error"):
            button(self.card, "检查编译环境  ↗", lambda:self.navigate("environment")).pack(anchor="w", pady=4)
        if book.key == "parts":
            self.inventory()
        self.text(step.question + ("　·　可选" if book.key not in ("start", "result") else ""),
                  9, DIM, True)
        self.field = self.entry(self.card, self.note)
        self.field.pack(fill="x", ipady=4, pady=(1, 7))
        self.buttons = []
        for i, (name, _) in enumerate(step.choices):
            btn = button(self.card, "  " + name + "    →", lambda j=i: self.advance(j),
                         bg=ACCENT if not i else "#F0F5F6", fg=WHITE if not i else INK)
            btn.pack(fill="x", pady=2)
            self.wrap.append(btn)
            self.buttons.append(btn)
        alert = self.text("", 9, "#9D4715", True)
        alert.configure(textvariable=self.status)
        hint = tk.Frame(self.card, bg=MINT, padx=12, pady=8)
        hint.pack(fill="x", pady=(2, 5))
        self.text(step.hint, 10, "#24594E", parent=hint)
        button(hint, "问 AI 这一步  ↗", self.ask_here, bg="#CDECE0", fg="#064E41", pad=5).pack(
            anchor="w", pady=(4, 0))
        self.text("只生成可编辑草稿。复制免费，使用自己的 API 需单独确认。", 9)
        if not in_focus:
            self.resources()
        self.text("保存文件包含你的手填笔记和材料，不含网页、目录和密钥设置。请勿填入敏感信息。", 9, pady=(10, 5))
        if book.history():
            self.text("本次路径", 10, INK, True)
            self.text("  →  ".join(book.history()[-6:]), 9)
        def bind_tree(widget):
            widget.bind("<MouseWheel>", self.wheel)
            for child in widget.winfo_children():
                bind_tree(child)
        bind_tree(self.card)
        self.scroller.yview_moveto(0)
        self.rail_canvas.yview_moveto(0)
        for container in self.rail.winfo_children():
            container.bind("<MouseWheel>", self.rail_wheel)
            for child in container.winfo_children():
                child.bind("<MouseWheel>", self.rail_wheel)

    def suggest_parts(self):
        self.check_inputs()
        if "web" not in self.attached:
            self.status.set("原资料已变化，请重新选择。")
            return
        self.paste_list(self.attached["web"][3])

    def resources(self):
        book = self.book
        tools = tk.Frame(self.card, bg=WHITE)
        tools.pack(fill="x")
        for name, route in [("读项目链接", "url"), ("选本地目录", "choose")]:
            button(tools, name, lambda x=route:self.navigate(x), pad=5).pack(side="left", padx=(0, 6))
        if book.key in ("which","compare","release"):
            button(self.card, "打开 A/B 配套实验  ·  独立样例，不代表你的板子",
                   lambda:self.navigate("demo"), pad=5).pack(anchor="w", pady=4)
        for key, (_, title, evidence, *more) in self.check_inputs().items():
            linked = key in self.attached
            self.text(("已关联  ·  " if linked else "可选资料  ·  ") + title, 10, INK, True, pady=(8, 1))
            self.text(evidence[:165] + ("…" if len(evidence) > 165 else ""), 9)
            if linked and key == "web" and book.key == "parts" and more and more[0]:
                button(self.card, "从作者的物料线索整理清单…", self.suggest_parts, pad=4).pack(anchor="w", pady=3)
            caption = "取消关联" if linked else "是同一项目，加入提问"
            button(self.card, caption, lambda k=key:self.attach(k), bg=MINT, fg=ACCENT, pad=4).pack(anchor="w")
