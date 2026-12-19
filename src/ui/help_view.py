"""F08/F09 standalone ttk pane. No network or file access on open, generate, edit or copy."""
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from src.help.summary import build_draft, redact
from src.providers.compatible import PRESETS, SYSTEM, ProviderError, complete, prepare


class HelpPane(ttk.Frame):
    def __init__(self,parent,context_provider=None):
        super().__init__(parent)
        self.context_provider=context_provider or (lambda:{})
        self.stamp=None
        self.source_draft=False
        self.run=None
        self.worker=None
        self.closed=False
        self.target=tk.StringVar(self,value="作者")
        self.symptom=tk.StringVar(self)
        self.vendor=tk.StringVar(self,value=next(iter(PRESETS)))
        self.base=tk.StringVar(self,value=next(iter(PRESETS.values())))
        self.model=tk.StringVar(self)
        self.key=tk.StringVar(self)
        self.note=tk.StringVar(self,value="默认离线。先生成草稿，再决定复制给谁。")
        self.columnconfigure(0,weight=1)
        self.rowconfigure(1,weight=1)
        bar=ttk.Frame(self)
        bar.grid(row=0,column=0,sticky="ew",padx=8,pady=4)
        self.tabs=ttk.Notebook(self)
        self.tabs.grid(row=1,column=0,sticky="nsew",padx=8,pady=4)
        draft=ttk.Frame(self.tabs,padding=8)
        cloud=ttk.Frame(self.tabs,padding=8)
        self.tabs.add(draft,text="1  离线求助稿")
        self.tabs.add(cloud,text="2  可选：自备密钥咨询")
        draft.columnconfigure(0,weight=1)
        draft.rowconfigure(2,weight=1)
        for label in ("作者","AI"):
            ttk.Radiobutton(bar,text="问"+label,variable=self.target,value=label,command=self.invalidate_context).pack(side="left")
        ttk.Label(bar,text="  现象（选填）").pack(side="left")
        ttk.Entry(bar,textvariable=self.symptom,width=27).pack(side="left",fill="x",expand=True)
        ttk.Button(bar,text="生成草稿",command=self.generate).pack(side="left",padx=4)
        ttk.Label(draft,text="正文可编辑。只带选定状态，不带源文件、原始日志、绝对路径或密钥；复制不会打开网站。",wraplength=620).grid(row=0,column=0,sticky="w")
        ttk.Button(draft,text="复制预览正文",command=self.copy).grid(row=1,column=0,sticky="w",pady=4)
        self.draft=tk.Text(draft,wrap="word",height=9,undo=False)
        self.draft.grid(row=2,column=0,sticky="nsew")
        cloud.columnconfigure(1,weight=1)
        cloud.rowconfigure(6,weight=1)
        ttk.Label(cloud,text="服务商").grid(row=0,column=0,sticky="w")
        cb=ttk.Combobox(cloud,textvariable=self.vendor,values=(*PRESETS,"自定义"),state="readonly",width=24)
        cb.grid(row=0,column=1,sticky="w")
        cb.bind("<<ComboboxSelected>>",self._preset)
        for n,(caption,var) in enumerate([("HTTPS API 根地址",self.base),("模型 ID / 版本",self.model),("API Key（仅内存）",self.key)],1):
            ttk.Label(cloud,text=caption).grid(row=n,column=0,sticky="w")
            e=ttk.Entry(cloud,textvariable=var,show="*" if n==3 else "",width=40)
            e.grid(row=n,column=1,sticky="ew")
            if n==1:
                self.address=e
        self.address.configure(state="readonly")
        self.base.trace_add("write",lambda *args:self.key.set(""))
        actions=ttk.Frame(cloud)
        actions.grid(row=4,column=0,columnspan=2,sticky="w",pady=4)
        ttk.Button(actions,text="测试连接…",command=lambda:self._begin(True)).pack(side="left")
        ttk.Button(actions,text="预览并发送…",command=lambda:self._begin(False)).pack(side="left",padx=4)
        ttk.Button(actions,text="取消等待",command=self.cancel).pack(side="left")
        ttk.Label(cloud,text="AI 建议（不是 ForgeLab 证据，不会执行命令，也不会改写报告）").grid(row=5,column=0,columnspan=2,sticky="w")
        self.answer=tk.Text(cloud,wrap="word",height=5,state="disabled")
        self.answer.grid(row=6,column=0,columnspan=2,sticky="nsew")
        ttk.Label(self,textvariable=self.note,wraplength=660).grid(row=2,column=0,sticky="w",padx=8,pady=3)
        self.bind("<Destroy>",lambda e:self.close() if e.widget is self else None,add="+")

    def _preset(self,event=None):
        self.base.set(PRESETS.get(self.vendor.get(),""))
        self.model.set("")
        self.address.configure(state="normal" if self.vendor.get()=="自定义" else "readonly")

    @staticmethod
    def _stamp(c):
        c=c if isinstance(c,dict) else {}
        r=c.get("report")
        rev=r.get("input_revision",r.get("report_id")) if isinstance(r,dict) else c.get("source_revision")
        return (build_draft(c,"author"),rev)

    def _snapshot(self):
        return self._stamp(self.context_provider())

    def _set_draft(self,text):
        self.draft.delete("1.0","end")
        self.draft.insert("1.0",text)

    def _answer(self,text):
        self.answer.configure(state="normal")
        self.answer.delete("1.0","end")
        self.answer.insert("1.0",text)
        self.answer.configure(state="disabled")

    def invalidate_context(self):
        self.cancel()
        self.stamp=None
        self.source_draft=False
        self._set_draft("")
        self._answer("")
        self.note.set("上下文或求助对象已改变；请重新生成草稿。")

    def adopt_local_draft(self, text):
        """Explicit handoff into an empty editor; never overwrite or send."""
        if self.closed or self.run is not None or self.draft.get("1.0","end-1c").strip():
            return False
        from src.web_intake import sanitize_ai_materials
        text=sanitize_ai_materials(text)
        if not text.strip():
            return False
        self.target.set("AI")
        self.stamp=self._snapshot()
        self.source_draft=True
        self._set_draft(text)
        self._answer("")
        self.tabs.select(0)
        self.note.set("已接收本地草稿，尚未发送。可编辑或复制；联网仍需逐次预览确认。")
        return True

    def generate(self):
        self.source_draft=False
        try:
            self.cancel()
            context=self.context_provider()
            self.stamp=self._stamp(context)
            self._set_draft(build_draft(context,"author" if self.target.get()=="作者" else "ai",self.symptom.get()))
        except (TypeError,ValueError,RuntimeError):
            self.invalidate_context()
            self.note.set("不能生成草稿；请检查现象长度或重新载入资料。")
            return
        self._answer("")
        self.tabs.select(0)
        self.note.set("已生成本地草稿。请人工删去不想公开的文字；自动脱敏不能识别所有隐私。")

    def _review(self):
        if self.stamp is None or self._snapshot()!=self.stamp:
            self.invalidate_context()
            raise ValueError("请先根据当前资料生成新的求助稿。")
        sent=self.draft.get("1.0","end-1c")
        clean=redact(sent,self.key.get())
        if self.source_draft is True:
            from src.web_intake import sanitize_ai_materials
            clean=sanitize_ai_materials(clean)
        if clean!=sent:
            self._set_draft(clean)
            self.tabs.select(0)
            raise ValueError("已更新脱敏预览，尚未复制或发送。请核对后再点一次。")
        if not clean:
            raise ValueError("正文为空。")
        return clean

    def copy(self):
        try:
            text=self._review()
            self.clipboard_clear()
            self.clipboard_append(text)
            self.note.set("已复制到系统剪贴板。没有联网；请自行选择粘贴对象。")
        except (ValueError,RuntimeError,tk.TclError) as exc:
            self.note.set(str(exc) if isinstance(exc,ValueError) else "剪贴板或本地资料暂不可用。")

    def cancel(self):
        if self.run is not None:
            self.run["cancel"].set()
            self.run=None
            self.note.set("已停止等待；已送达的请求可能仍由服务商处理或计费。")

    def _begin(self,probe=False):
        if self.run is not None or (self.worker is not None and self.worker.is_alive()):
            self.note.set("上一连接尚未退出（可能正在解析地址）；请稍后再试，不会重复发送。")
            return
        try:
            if not probe and self.target.get()!="AI":
                raise ValueError("当前是给作者的草稿。请选择“问 AI”，然后重新生成。")
            text="请只回复：连接正常。" if probe else self._review()
            base,model,key=self.base.get().strip(),self.model.get().strip(),self.key.get()
            url=prepare(base,model,text,key)
        except (ValueError,ProviderError,RuntimeError) as exc:
            self.note.set(str(exc) if isinstance(exc,(ValueError,ProviderError)) else "当前资料暂不可用。")
            return
        # Preview is a scrollable readonly view: do not clip long bodies in a native dialog.
        pop=tk.Toplevel(self)
        pop.title("确认本次联网咨询（可能计费）")
        pop.transient(self.winfo_toplevel())
        pop.columnconfigure(0,weight=1)
        pop.rowconfigure(1,weight=1)
        ttk.Label(pop,text=f"将向 {url} 发送一次请求和所填密钥。模型：{model}\n请确认服务商可信。测试连接也可能计费，不会自动重试。",wraplength=520).grid(row=0,column=0,sticky="w",padx=8,pady=5)
        view=tk.Text(pop,width=64,height=12,wrap="word")
        view.grid(row=1,column=0,sticky="nsew",padx=8)
        scroll=ttk.Scrollbar(pop,command=view.yview)
        scroll.grid(row=1,column=1,sticky="ns")
        view.configure(yscrollcommand=scroll.set)
        view.insert("1.0","系统说明：\n"+SYSTEM+"\n\n用户正文：\n"+text)
        view.configure(state="disabled")
        actions=ttk.Frame(pop)
        actions.grid(row=2,column=0,padx=8,pady=4,sticky="e")
        def confirm():
            pop.destroy()
            if self.closed or self.run is not None:
                return
            try:
                if (not probe and self._review()!=text) or (base,model,key)!=(self.base.get().strip(),self.model.get().strip(),self.key.get()):
                    raise ValueError("配置或正文有变化，请重新确认。")
            except (ValueError,RuntimeError):
                self.note.set("资料、配置或正文已变化，本次未发送。")
                return
            state={"queue":queue.SimpleQueue(),"cancel":threading.Event(),"start":time.monotonic(),"stamp":None if probe else self.stamp}
            self.run=state
            self._answer("")
            self.note.set("已确认并开始等待。取消不会撤回已经送达的请求。")
            def worker():
                try:
                    result=complete(base,model,text,key,confirmed=True,cancel=state["cancel"])
                    state["queue"].put((True,result))
                except ProviderError as exc:
                    state["queue"].put((False,str(exc)))
                except Exception:
                    state["queue"].put((False,"连接失败，未记录敏感详情。"))
            self.worker=threading.Thread(target=worker,daemon=True)
            self.worker.start()
            self.after(100,self._poll,state)
        ttk.Button(actions,text="返回修改",command=pop.destroy).pack(side="left")
        ttk.Button(actions,text="确认发送一次",command=confirm).pack(side="left",padx=4)
        pop.grab_set()

    def _poll(self,state):
        if self.closed or self.run is not state:
            return
        if time.monotonic()-state["start"]>=25:
            self.cancel()
            self.note.set("等待超时，不显示迟到回复；服务商可能已经收到请求。")
            return
        try:
            ok,value=state["queue"].get_nowait()
        except queue.Empty:
            self.after(100,self._poll,state)
            return
        self.run=None
        if state["stamp"] is not None and self._snapshot()!=state["stamp"]:
            self.invalidate_context()
            return
        if ok:
            self._answer("服务商返回模型："+value["model"]+"\n\n"+value["text"])
            self.note.set("已收到 AI 建议；原始证据和结论未变。")
        else:
            self.note.set(value+" 如需重试请再次手动确认。")

    def close(self):
        if self.closed:
            return
        self.closed=True
        self.cancel()
        self.key.set("")
