"""Session-only follow-up for the active step."""
import tkinter as tk
from tkinter import messagebox
from threading import Event
from src.ui.coach import FONT, WHITE, INK, ACCENT, button, label
from src.ui.url_intake_view import launch_worker
from src.web_intake.materials import sanitize_ai_materials
from src.web_intake.plan import _safe_advice, LABELS
from src.help.summary import redact
from src.providers.compatible import complete, prepare, SYSTEM


class Question(tk.Toplevel):
    def __init__(self, studio):
        super().__init__(studio,bg=WHITE,padx=18,pady=18)
        self.s=studio
        self.plan=studio.plan
        self.step=studio.index
        self.history=studio.dialogue.setdefault(self.step,[])
        self.cancel=Event()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.title("ForgeLab   /   追问")
        self.transient(studio.winfo_toplevel())
        self.grab_set()
        label(self,LABELS[self.step],15,INK,True).pack(anchor="w")
        self.log=tk.Text(self,width=62,height=14,font=(FONT,11),wrap="word",relief="flat",
                         bg="#EDF7F5",fg=INK,padx=12,pady=12)
        self.log.pack(fill="both",expand=True,pady=12)
        self.display("本次会话保留追问。发送前可预览当前步骤和最近两轮对话。")
        self.field=tk.Entry(self,font=(FONT,11))
        self.field.pack(fill="x",ipady=6)
        self.field.focus_set()
        self.send=button(self,"预览问题",self.ask,bg=ACCENT,fg=WHITE)
        self.send.pack(side="right",pady=10)

    def display(self,msg):
        self.log.configure(state="normal")
        self.log.delete("1.0","end")
        self.log.insert("end","\n\n".join(self.history+[msg]))
        self.log.see("end")
        self.log.configure(state="disabled")

    def close(self):
        self.cancel.set()
        self.destroy()

    def ask(self):
        h=self.s.host.help
        if not h or self.plan is not self.s.plan:
            return
        base,model,key=h.base.get(),h.model.get(),h.key.get()
        try:
            q=sanitize_ai_materials(redact(self.field.get(),key))
            if not 1<=len(q.strip())<=260:
                self.display("请写下一个具体问题，最多 260 字。")
                return
            context="\n".join(t.name+" "+t.detail for t in self.plan["groups"][self.step])[:1250]
            prompt=sanitize_ai_materials(redact("\n".join([
                "只回答当前问题。给一条100字以内的中文解释，不换行。拒绝提供接线、上电或烧录参数。资料不足就说明缺什么。",
                LABELS[self.step],context,*self.history[-2:],"问题 "+q]),key))
            endpoint=prepare(base,model,prompt,key) if key else "复制给网页助手"
        except Exception:
            self.display("请检查问题中的隐私信息或模型配置。")
            return
        if not messagebox.askokcancel("确认发送一次" if key else "确认复制",endpoint+"\n"+model+"\n"+SYSTEM+"\n"+prompt,parent=self):
            return
        if not key:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.display("已复制，未联网。")
            return
        self.send.configure(state="disabled")
        self.display("正在等待模型回复…")
        job=launch_worker(lambda:complete(base,model,prompt,key,confirmed=True,guide=True,cancel=self.cancel))
        def poll():
            if not job.done():
                self.after(100,poll)
                return
            self.send.configure(state="normal")
            if self.plan is not self.s.plan:
                return
            try:
                answer=_safe_advice(job.result()["text"].strip(),context)
            except Exception:
                self.display("请求失败或回答超出资料范围。请对照原文，缩小问题后再试。")
                return
            self.history.append("我    "+q+"\nAI    "+answer)
            self.display("建议仅供核对，未更改任务状态。")
            self.field.delete(0,"end")
        poll()
