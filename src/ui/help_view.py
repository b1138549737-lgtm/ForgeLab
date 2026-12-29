"""F08/F09 standalone ttk pane. No network or file access on open, generate, edit or copy."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from src.help.summary import build_draft, redact
from src.providers.compatible import GO_NAME, GO_MODEL, PRESETS, SYSTEM, ProviderError, complete, prepare


def mcp_path():
    if getattr(sys,"frozen",False):
        path=Path(sys.executable).with_name("ForgeLab-MCP.exe")
    else:
        root=Path(__file__).resolve().parents[2]
        path=root/'dist'/('ForgeLab-'+(root/'VERSION').read_text('ascii').strip())/'ForgeLab-MCP.exe'
    return path

def mcp_snippet(client):
    command=str(mcp_path())
    if client=="codex":
        return '[mcp_servers.forgelab]\ncommand = '+json.dumps(command,ensure_ascii=False)+"\n"
    if client=="opencode":
        return json.dumps({"mcp":{"servers":{"forgelab":{"type":"local","command":[command]}}}},
                          ensure_ascii=False,indent=2)+"\n"
    raise ValueError("未知 MCP 客户端。")


class HelpPane(ttk.Frame):
    def __init__(self,parent,context_provider=None):
        super().__init__(parent)
        self.context_provider=context_provider or (lambda:{})
        self.stamp=None
        self.source_draft=False
        self.evidence_review=None
        self.review_result=None
        self.run=None
        self.worker=None
        self.closed=False
        self.target=tk.StringVar(self,value="AI")
        self.symptom=tk.StringVar(self)
        self.vendor=tk.StringVar(self,value=next(iter(PRESETS)))
        self.base=tk.StringVar(self,value=next(iter(PRESETS.values())))
        self.model=tk.StringVar(self,value=GO_MODEL)
        self.key=tk.StringVar(self)
        self.note=tk.StringVar(self,value="没有服务商密钥？先选网页 AI 方式，不用在 ForgeLab 填账号。")
        self.draft_state=tk.StringVar(self)
        self.columnconfigure(0,weight=1)
        self.rowconfigure(1,weight=1)
        ttk.Label(self,text="选一种 AI 用法",font=("Microsoft YaHei UI",13,"bold")).grid(
            row=0,column=0,sticky="w",padx=12,pady=(4,2))
        self.tabs=ttk.Notebook(self)
        self.tabs.grid(row=1,column=0,sticky="nsew",padx=8,pady=4)
        self.offline=ttk.Frame(self.tabs,padding=10)
        self.cloud=ttk.Frame(self.tabs,padding=10)
        self.mcp=ttk.Frame(self.tabs,padding=10)
        self.tabs.add(self.offline,text="网页 AI（无需密钥）")
        self.tabs.add(self.cloud,text="软件内 AI（自填密钥）")
        self.tabs.add(self.mcp,text="Codex / OpenCode（MCP）")
        self._build_offline()
        self._build_cloud()
        self._build_mcp()
        self.tabs.bind("<<NotebookTabChanged>>",lambda _e:self._draft_availability(),add="+")
        ttk.Label(self,textvariable=self.note,wraplength=705).grid(row=2,column=0,sticky="w",padx=12,pady=(2,4))
        self.bind("<Destroy>",lambda e:self.close() if e.widget is self else None,add="+")

    @staticmethod
    def _scroll_text(parent,row,column=0,span=1,*,height=6):
        area=ttk.Frame(parent)
        area.grid(row=row,column=column,columnspan=span,sticky="nsew")
        area.columnconfigure(0,weight=1)
        area.rowconfigure(0,weight=1)
        text=tk.Text(area,wrap="word",height=height,width=48,undo=False,padx=7,pady=6)
        text.grid(row=0,column=0,sticky="nsew")
        scroll=ttk.Scrollbar(area,command=text.yview)
        scroll.grid(row=0,column=1,sticky="ns")
        text.configure(yscrollcommand=scroll.set)
        return text

    def _build_offline(self):
        frame=self.offline
        frame.columnconfigure(0,weight=1)
        frame.rowconfigure(3,weight=1)
        ttk.Label(frame,text="用已有的网页 AI：看预览 → 复制 → 到网页粘贴。ForgeLab 不登录、不代发。",
                  wraplength=690).grid(row=0,column=0,sticky="w",pady=(0,5))
        bar=ttk.Frame(frame)
        bar.grid(row=1,column=0,sticky="ew")
        for label in ("AI","作者"):
            ttk.Radiobutton(bar,text="问"+label,variable=self.target,value=label,
                            command=self.invalidate_context).pack(side="left")
        ttk.Label(bar,text="遇到的问题（选填）").pack(side="left",padx=(10,3))
        ttk.Entry(bar,textvariable=self.symptom,width=18).pack(side="left",fill="x",expand=True)
        ttk.Button(bar,text="生成问题预览",command=self.generate).pack(side="left",padx=(5,0))
        ttk.Label(frame,text="预览可编辑；复制前请删去不想分享的内容。",wraplength=690).grid(
            row=2,column=0,sticky="w",pady=(6,3))
        self.draft=self._scroll_text(frame,3)
        self.copy_button=ttk.Button(frame,text="复制预览内容（不联网）",style="Accent.TButton",command=self.copy)
        self.copy_button.grid(row=4,column=0,sticky="w",pady=(7,0))

    def _build_cloud(self):
        frame=self.cloud
        frame.columnconfigure(1,weight=1)
        frame.rowconfigure(8,weight=1)
        ttk.Label(frame,text="在 ForgeLab 看 AI 答复。在服务商控制台查模型 ID、创建 API 密钥；网页 AI 订阅不等于 API 额度，发送按服务商计费。",
                  wraplength=685).grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,4))
        draft=ttk.Frame(frame)
        draft.grid(row=1,column=0,columnspan=2,sticky="ew")
        ttk.Label(draft,textvariable=self.draft_state,wraplength=550).pack(side="left")
        ttk.Button(draft,text="查看或编辑问题",command=lambda:self.tabs.select(self.offline)).pack(side="left",padx=(6,0))
        ttk.Label(frame,text="1. 选择 API 服务商").grid(row=2,column=0,sticky="w")
        cb=ttk.Combobox(frame,textvariable=self.vendor,values=(*PRESETS,"自定义"),state="readonly",width=24)
        cb.grid(row=2,column=1,sticky="w")
        cb.bind("<<ComboboxSelected>>",self._preset)
        for n,(caption,var) in enumerate((("HTTPS API 地址（预设自动填写）",self.base),("2. 填该服务商的模型 ID",self.model),
                                          ("3. 填 API 密钥（仅内存）",self.key)),3):
            ttk.Label(frame,text=caption).grid(row=n,column=0,sticky="w",padx=(0,10))
            field=ttk.Entry(frame,textvariable=var,show="*" if n==5 else "",width=36)
            field.grid(row=n,column=1,sticky="ew",pady=1)
            if n==3:
                self.address=field
            if n==5:
                self.key_entry=field
        self.address.configure(state="readonly")
        self.base.trace_add("write",lambda *args:self.key.set(""))
        actions=ttk.Frame(frame)
        actions.grid(row=6,column=0,columnspan=2,sticky="w",pady=5)
        self.preview_button=ttk.Button(actions,text="预览本次发送内容",style="Accent.TButton",
                                       command=lambda:self._begin(False))
        self.preview_button.pack(side="left")
        ttk.Button(actions,text="取消等待",command=self.cancel).pack(side="left",padx=6)
        ttk.Label(frame,text="答复在这里显示。AI 建议不会替换项目证据，也不会替你打开链接或下单。",
                  wraplength=675).grid(row=7,column=0,columnspan=2,sticky="w",pady=(1,3))
        self.answer=self._scroll_text(frame,8,span=2,height=4)
        self.answer.configure(state="disabled")
        self._draft_availability()

    def _build_mcp(self):
        frame=self.mcp
        frame.columnconfigure(0,weight=1)
        frame.rowconfigure(2,weight=1)
        ttk.Label(frame,text="进阶：让已经安装的 Codex 或 OpenCode 调用 ForgeLab 的只读工具。不需要给 MCP 填密钥。"
                  "客户端模型的登录或额度仍由客户端管理，ForgeLab 不会安装或改写配置。",
                  wraplength=685).grid(row=0,column=0,sticky="w",pady=(0,5))
        ttk.Label(frame,text="保留整个解压目录 → 复制对应片段到客户端配置（合并，不覆盖） → 重启客户端。"
                  "在 AI 对话里说：“用 ForgeLab 分析这个项目，并标注证据出处。”",
                  wraplength=685).grid(row=1,column=0,sticky="w",pady=(0,5))
        self.mcp_example=self._scroll_text(frame,2,height=5)
        if not mcp_path().is_file():
            self.mcp_example.insert("1.0","当前版本未检测到 ForgeLab-MCP.exe。桌面预览版未捆绑 MCP，请使用单独构建的同版 MCP 工具。")
            self.mcp_example.configure(state="disabled")
            return
        self.mcp_example.insert("1.0","Codex · config.toml\n"+mcp_snippet("codex")+
                                "\nOpenCode 2 · opencode.json(c)\n"+mcp_snippet("opencode"))
        self.mcp_example.configure(state="disabled")
        actions=ttk.Frame(frame)
        actions.grid(row=3,column=0,sticky="w",pady=(6,0))
        ttk.Button(actions,text="复制 Codex 配置片段",command=lambda:self._copy_mcp("codex")).pack(side="left")
        ttk.Button(actions,text="复制 OpenCode 2 配置片段",command=lambda:self._copy_mcp("opencode")).pack(
            side="left",padx=(6,0))

    def _copy_mcp(self,client):
        try:
            if not mcp_path().is_file():
                self.note.set("缺少 ForgeLab-MCP.exe，未复制配置。")
                return
            self.clipboard_clear()
            self.clipboard_append(mcp_snippet(client))
            self.note.set("已复制配置片段，未改动任何客户端设置。请合并到已有配置，不要覆盖。")
        except tk.TclError:
            self.note.set("暂时不能访问剪贴板；可手动选中配置片段复制。")

    def _draft_availability(self):
        if not hasattr(self,"draft") or self.closed:
            return
        available=self.stamp is not None and bool(self.draft.get("1.0","end-1c").strip())
        status=("已有项目问题草稿，发送前还会单独预览。" if available else
                "先生成问题预览，或从项目向导带入资料。")
        self.draft_state.set(status)

    def _preset(self,event=None):
        self.base.set(PRESETS.get(self.vendor.get(),""))
        self.model.set(GO_MODEL if self.vendor.get()==GO_NAME else "")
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
        self._draft_availability()

    def _answer(self,text):
        self.answer.configure(state="normal")
        self.answer.delete("1.0","end")
        self.answer.insert("1.0",text)
        self.answer.configure(state="disabled")

    def invalidate_context(self):
        self.cancel()
        self.stamp=None
        self.source_draft=False
        self.evidence_review=None
        self.review_result=None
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
        self.evidence_review=None
        self.review_result=None
        self._set_draft(text)
        self._answer("")
        self.tabs.select(0)
        self.note.set("已接收本地草稿，尚未发送。可编辑或复制；联网仍需逐次预览确认。")
        return True

    def adopt_evidence_review(self, review):
        """Stage a structured request locally; never transmit or replace an existing draft."""
        if self.closed or self.run is not None or self.draft.get("1.0","end-1c").strip():
            return False
        if not isinstance(review,dict) or not isinstance(review.get("prompt"),str):
            return False
        try:
            from src.web_intake import sanitize_ai_materials
            prompt=sanitize_ai_materials(review["prompt"])
        except (ImportError, TypeError, ValueError):
            return False
        if not prompt.strip():
            return False
        self.target.set("AI")
        self.stamp=self._snapshot()
        self.source_draft=True
        self.evidence_review=deepcopy(review)
        self.review_result=None
        self._set_draft(prompt)
        self._answer("")
        self.tabs.select(self.cloud)
        self.note.set("项目核验问题已准备，未发送。填服务商配置后预览确认；不想填密钥，可切到网页 AI 复制。")
        return True

    def generate(self):
        self.source_draft=False
        self.evidence_review=None
        self.review_result=None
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
        evidence_review = self.evidence_review if not probe and isinstance(self.evidence_review,dict) else None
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
                if (not probe and (self._review()!=text or self.evidence_review is not evidence_review)) or (base,model,key)!=(self.base.get().strip(),self.model.get().strip(),self.key.get()):
                    raise ValueError("配置或正文有变化，请重新确认。")
            except (ValueError,RuntimeError):
                self.note.set("资料、配置或正文已变化，本次未发送。")
                return
            state={"queue":queue.SimpleQueue(),"cancel":threading.Event(),"start":time.monotonic(),
                   "stamp":None if probe else self.stamp, "evidence_review":evidence_review}
            self.run=state
            self.tabs.select(self.cloud)
            self.review_result=None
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
        if ok and state.get("evidence_review") is not None:
            if self.evidence_review is not state["evidence_review"]:
                self.invalidate_context()
                return
            try:
                from src.web_intake.ai_review import format_review, parse_review
                parsed=parse_review(value["text"],state["evidence_review"])
                visible=format_review(parsed)
                if not visible.strip():
                    raise ValueError
            except (ImportError, KeyError, TypeError, ValueError):
                self.review_result=None
                self._answer("模型结果未通过引用或格式核验，未展示，也未更改本地证据。")
                self.note.set("仍可查看原网页线索，或修改预览后手动重试。请求已经发出，可能计费。")
                return
            self.review_result=parsed
            self._answer("应用内 AI 来源核验（非新的原始证据）\n\n"+visible)
            self.tabs.select(self.cloud)
            self.note.set("已在 ForgeLab 内显示结构化建议和缺项；未操作链接、下载或烧录。")
        elif ok:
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
