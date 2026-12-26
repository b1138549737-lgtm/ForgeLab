"""A project-bounded AI panel, sharing the existing in-memory provider settings."""
from threading import Event
import tkinter as tk
from tkinter import ttk
import time

from src.help.summary import redact
from src.providers.compatible import GO_NAME, GO_MODEL, PRESETS, SYSTEM, ProviderError, complete, prepare
from src.ui.coach import label, button, INK, DIM, ACCENT, MINT, WHITE, FONT
from src.ui.url_intake_view import launch_worker


class AnalysisDialog(tk.Toplevel):
    def __init__(self, studio, *, settings=False):
        super().__init__(studio)
        self.studio = studio
        self.configured = studio.host.help
        self.plan = None if settings else studio.plan
        self.token = Event()
        self.future = self.poller = None
        self.title("ForgeLab · AI 设置" if settings else "ForgeLab · 项目分析")
        self.transient(studio.winfo_toplevel())
        self.configure(bg=WHITE)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.inside = tk.Frame(self, bg=WHITE, padx=22, pady=18)
        self.inside.pack(fill="both",expand=True)
        if settings:
            self.options()
        elif self.configured.key.get().strip():
            self.preview()
        else:
            self.offline()
        self.grab_set()
        self.focus_set()

    def reset(self, title, hint):
        for child in self.inside.winfo_children():
            child.destroy()
        label(self.inside,title,15,INK,True,width=530).pack(fill="x")
        label(self.inside,hint,10,DIM,width=530).pack(fill="x",pady=(4,12))
        self.note = label(self.inside,"",9,"#974E20",width=530)
        self.note.pack(side="bottom",fill="x",pady=(6,0))
        self.actions = tk.Frame(self.inside,bg=WHITE)
        self.actions.pack(side="bottom",fill="x",pady=(12,0))

    def primary(self, text, command):
        b=button(self.actions,text,command,bg=ACCENT,fg=WHITE)
        b.pack(side="right",padx=(8,0))
        return b

    def textview(self, text):
        pane=tk.Frame(self.inside,bg=WHITE)
        pane.pack(fill="both",expand=True)
        scroll=ttk.Scrollbar(pane)
        scroll.pack(side="right",fill="y")
        area=tk.Text(pane,wrap="word",width=65,height=11,font=(FONT,10),padx=9,pady=8,
                     relief="flat",background="#F2F6F5",yscrollcommand=scroll.set)
        area.insert("1.0",text)
        area.configure(state="disabled")
        area.pack(fill="both",expand=True)
        scroll.configure(command=area.yview)

    def offline(self):
        self.reset("用常用的网页 AI 分析","复制整理好的问题，发给你常用的网页助手。把完整回复贴回来，建议会按步骤显示在原计划里。")
        info="本次包含项目名、五步资料和项目编号。复制后可向网页 AI 询问该做什么、完成标志和还缺什么。不会自动上传文件。"
        label(self.inside,info,10,ACCENT,True,width=505).pack(fill="x",pady=7)
        button(self.inside,"查看将复制的内容",lambda:self.preview(web=True),bg=MINT,fg=ACCENT).pack(anchor="w")
        self.primary("复制问题",self.copy)
        button(self.actions,"贴回回复",self.paste).pack(side="right")
        button(self.actions,"配置 API",self.options,bg=WHITE).pack(side="left")

    def copy(self):
        try:
            self.clipboard_clear()
            self.clipboard_append(redact(self.plan["prompt"],self.configured.key.get()))
            self.note.configure(text="已复制。请在网页助手里发送，再回到这里点「贴回回复」。")
        except (ValueError,tk.TclError):
            self.note.configure(text="无法复制。请检查正文或关闭占用剪贴板的程序。")

    def paste(self):
        self.close()
        self.studio.paste_advice()

    def options(self):
        h=self.configured
        self.reset("连接你的模型","已预设 OpenCode Go 的 DeepSeek V4.1 Flash。密钥仅限本次运行，保存不会发送请求。")
        name=tk.StringVar(self,h.vendor.get() if h.vendor.get() in PRESETS and PRESETS[h.vendor.get()]==h.base.get() else "自定义")
        dropdown=ttk.Combobox(self.inside,textvariable=name,values=(*PRESETS,"自定义"),state="readonly")
        dropdown.pack(fill="x",ipady=3)
        base,model,key=[tk.StringVar(self,value=v.get()) for v in (h.base,h.model,h.key)]
        base.trace_add("write",lambda *_:key.set(""))
        def change(_):
            base.set(PRESETS.get(name.get(),""))
            model.set(GO_MODEL if name.get()==GO_NAME else "")
            address.configure(state="normal" if name.get()=="自定义" else "readonly")
        dropdown.bind("<<ComboboxSelected>>",change)
        for title,var in (("兼容接口地址",base),("模型 ID（服务商提供）",model),("API Key",key)):
            label(self.inside,title,10,INK,True).pack(anchor="w",pady=(8,3))
            field=ttk.Entry(self.inside,textvariable=var,show="*" if var is key else "",width=52)
            field.pack(fill="x",ipady=4)
            if var is base:
                address=field
                address.configure(state="normal" if name.get()=="自定义" else "readonly")
            if var is key:
                field.focus_set()
        def commit():
            try:
                if key.get():
                    prepare(base.get().strip(),model.get().strip(),"测试",key.get().strip())
            except (ProviderError,ValueError) as exc:
                self.note.configure(text=str(exc))
                return
            h.vendor.set(name.get() if PRESETS.get(name.get())==base.get().strip() else "自定义")
            h.address.configure(state="normal" if h.vendor.get()=="自定义" else "readonly")
            h.base.set(base.get().strip())
            h.model.set(model.get().strip())
            h.key.set(key.get().strip())
            if self.plan and h.key.get():
                self.preview()
            elif self.plan:
                self.offline()
            else:
                self.close()
        self.primary("保存并预览" if self.plan else "保存本次设置",commit)
        button(self.actions,"取消",self.close).pack(side="left")

    def preview(self,web=False):
        h=self.configured
        args=(h.base.get().strip(),h.model.get().strip(),self.plan["prompt"],h.key.get().strip())
        if web:
            self.reset("网页 AI 问题预览","只写入剪贴板，不会自动打开网页。")
            self.textview(redact(args[2],args[3]))
            self.primary("复制问题",self.copy)
            button(self.actions,"返回",self.offline).pack(side="left")
            return
        try:
            endpoint=prepare(*args)
        except (ProviderError,ValueError) as exc:
            self.options()
            self.note.configure(text=str(exc))
            return
        self.reset("确认本次分析",f"本次使用 {args[1]}。密钥仅用于鉴权，可能消耗额度。\n{endpoint}")
        self.textview(SYSTEM+"\n\n"+args[2])
        self.primary("确认发送一次",lambda:self.send(args))
        button(self.actions,"用网页 AI",self.offline).pack(side="left")
        button(self.actions,"取消",self.close).pack(side="left",padx=6)

    def send(self,args):
        if self.future or self.plan is not self.studio.plan:
            return
        h=self.configured
        if (h.base.get().strip(),h.model.get().strip(),h.key.get().strip())!=(args[0],args[1],args[3]):
            self.preview()
            return
        self.reset("正在分析五步计划","你可以停止等待。请求一旦发送，取消不一定能撤回或避免计费。")
        self.primary("停止等待",self.close)
        self.future=launch_worker(lambda:complete(*args,confirmed=True,cancel=self.token,guide=not self.plan["pet"]))
        self.deadline=time.monotonic()+50
        self.poll()

    def poll(self):
        self.poller=None
        if self.token.is_set():
            return
        if time.monotonic()>self.deadline:
            self.studio.notice.set("AI 请求超时，保留原计划。")
            self.close()
            return
        if not self.future.done():
            self.poller=self.after(100,self.poll)
            return
        try:
            result=self.future.result()
            if self.plan is self.studio.plan:
                self.studio.apply(result["text"])
                self.studio.notice.set(result["model"]+"  ·  "+self.studio.notice.get())
        except ProviderError as exc:
            self.studio.notice.set(str(exc)[:140])
        except (KeyError,OSError,RuntimeError,TypeError,ValueError,RecursionError):
            self.studio.notice.set("回复缺少对应引用或格式有误。保留原清单，不自动重试。")
        self.close()

    def close(self):
        self.token.set()
        if self.poller:
            self.after_cancel(self.poller)
        self.destroy()
