"""Desktop investigation: Tk owns presentation, worker owns the asynchronous agent."""
import asyncio
import json
import os
import queue
import re
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog
from urllib.parse import urlsplit

from src.ui.coach import button, label, WHITE, INK, ACCENT, MINT, FONT
from src.web_intake.public_page import canonicalize_public_url
from src.providers.compatible import GO_BASE, GO_MODEL

DARK = "#102F36"
MUTED = "#547073"
PAPER = "#F2F7F5"


def investigate(url,key,events,stop):
    try:
        os.environ.update(PYDANTIC_AI_NO_BANNER="1",PYDANTIC_AI_NO_VERSION_CHECK="1")
        from src.agent_lab.trial import analyze
        from src.agent_lab.review import safe_item

        async def run():
            job=asyncio.create_task(analyze(url,key,[],events.put))
            while not job.done():
                if stop.is_set():
                    job.cancel()
                    return
                await asyncio.sleep(.15)
            return job.result()

        data=asyncio.run(asyncio.wait_for(run(),300))
        if data:
            data=json.loads(json.dumps(data,ensure_ascii=False).replace(key,"[已隐藏]"))
            for item in data["evidence"]:
                item["show"]=safe_item(item)
            events.put(data)
    except Exception as exc:
        events.put(("error",type(exc).__name__))


class Desk(tk.Toplevel):
    def __init__(self,s,url):
        super().__init__(s,bg=PAPER)
        self.s=s
        self.url=url
        self.result=None
        self.running=False
        self.title("ForgeLab   /   复刻调查")
        self.geometry("1050x700")
        self.minsize(760,540)
        self.transient(s.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW",self.close)
        top=tk.Frame(self,bg=DARK,padx=24,pady=16)
        top.pack(fill="x")
        label(top,"FORGELAB    /    AGENT     02",9,"#BCEB94",True).pack(anchor="w")
        self.titleline=label(top,"复刻调查台",17,WHITE,True)
        self.titleline.pack(anchor="w")
        label(top,url,9,"#A1CDC4").pack(anchor="w")
        bar=tk.Frame(self,bg=WHITE,padx=20,pady=10)
        bar.pack(fill="x")
        label(bar,"OpenCode Go   /   DeepSeek V4.1 Flash",10,INK,True).pack(side="left")
        self.action=button(bar,"确认并分析  →",self.start,bg=ACCENT,fg=WHITE)
        self.action.pack(side="right")
        self.key=tk.Entry(bar,show="●",font=(FONT,10),relief="flat",bg=PAPER)
        self.key.pack(side="left",fill="x",expand=True,padx=10,ipady=7)
        h=s.host.help
        if h and h.base.get()==GO_BASE:
            self.key.insert(0,h.key.get())
        self.state=label(self,"在上方填入 Go 密钥，仅本窗口使用。确认后才会发送。",10,ACCENT,True)
        self.state.pack(anchor="w",padx=22,pady=9)
        self.prog=ttk.Progressbar(self,mode="indeterminate")
        self.prog.pack(fill="x",padx=22)
        foot=tk.Frame(self,bg=PAPER)
        foot.pack(side="bottom",fill="x",padx=22,pady=12)
        button(foot,"关闭",self.close).pack(side="right")
        self.save=button(foot,"导出复刻报告",self.export,bg=MINT,fg=ACCENT)
        self.save.pack(side="right",padx=8)
        self.save.config(state="disabled")
        label(foot,"只读调研   ·   不执行附件，不下单，不烧录",9,MUTED).pack(side="left")
        body=tk.Frame(self,bg=WHITE)
        body.pack(fill="both",expand=True,padx=22,pady=(12,0))
        self.nav=tk.Frame(body,bg="#E1F0EB",padx=9,pady=12)
        self.nav.pack(side="left",fill="y")
        self.page=tk.Text(body,wrap="word",font=(FONT,11),relief="flat",padx=22,pady=14,
                          spacing3=6,fg=INK,bg=WHITE,width=40)
        scroll=ttk.Scrollbar(body,command=self.page.yview)
        scroll.pack(side="right",fill="y")
        self.page.configure(yscrollcommand=scroll.set)
        self.page.pack(fill="both",expand=True)
        self.page.tag_configure("title",font=(FONT,15,"bold"),foreground=DARK,spacing1=8)
        self.page.tag_configure("tag",font=(FONT,10,"bold"),foreground=ACCENT,spacing1=9)
        self.page.tag_configure("note",font=(FONT,10),foreground=MUTED,spacing3=10)
        self.logs=[]
        self.show({"调查范围":[("01   公开页面","读取立创正文和表格，用独立 Edge 窗口尝试加载动态区域。无需登录。"),
          ("02   仓库与附件","按来源链接核对 GitHub 目录、README、表格和 ZIP。仅检查支持的小文件，部分内容可能截断。"),
          ("03   两轮分析","将脱敏的公开文本、文件名和表格节选分批发送给 OpenCode Go。最多 20 次模型请求，可能消耗额度。"),
          ("04   核对后再行动","引用只表示找到摘录。报告不证明电气兼容。停止后不再安排后续请求，已发出的请求可能继续计费。")]})

    def show(self,pages):
        self.pages=pages
        for c in self.nav.winfo_children():
            c.destroy()
        self.tabs={}
        for i,name in enumerate(pages,1):
            b=button(self.nav,f"{i:02}    {name}    ",lambda n=name:self.select(n),bg="#E1F0EB")
            b.pack(fill="x",pady=2)
            self.tabs[name]=b
        self.select(next(iter(pages)))

    def select(self,name):
        for n,b in self.tabs.items():
            b.configure(bg=WHITE if n==name else "#E1F0EB")
        t=self.page
        t.config(state="normal")
        t.delete("1.0","end")
        t.insert("end",name+"\n","title")
        for tag,txt in self.pages[name]:
            t.insert("end",tag+"\n","tag")
            t.insert("end",txt+"\n","note" if name=="工具记录" else "")
        t.config(state="disabled")
        t.yview_moveto(0)

    def start(self):
        if self.running:
            self.cancel.set()
            self.running=False
            self.prog.stop()
            self.action.config(text="重新分析",state="normal")
            self.state.config(text="已停止。保留已完成的报告。")
            return
        key=self.key.get().strip()
        if not re.fullmatch("oc_sk_[A-Za-z0-9_-]{20,180}",key):
            self.state.config(text="请输入有效的 OpenCode Go 密钥。")
            return
        self.running=True
        self.cancel=threading.Event()
        events=queue.Queue()
        self.logs=[]
        self.action.config(text="停止等待")
        self.prog.configure(mode="indeterminate",value=0)
        self.prog.start(16)
        self.started=time.monotonic()
        threading.Thread(target=investigate,args=(self.url,key,events,self.cancel),daemon=True).start()
        def poll():
            if not self.running or token is not self.cancel:
                return
            while not events.empty():
                obj=events.get_nowait()
                if isinstance(obj,str):
                    self.logs.append(obj)
                    if not self.result:
                        self.show({"调查进度":[(f"步骤 {i+1:02}",v) for i,v in enumerate(self.logs)]})
                        self.page.yview_moveto(1)
                    continue
                self.running=False
                self.prog.stop()
                self.action.config(text="重新分析")
                if isinstance(obj,tuple):
                    self.state.config(text="本次未完成 · "+obj[1]+"   请检查网络或链接，也可关闭后用基础清单。")
                else:
                    self.finish(obj)
                return
            self.state.config(text=f"{int(time.monotonic()-self.started)} 秒   /   "+(self.logs[-1] if self.logs else "准备分析环境…"))
            self.after(150,poll)
        token=self.cancel
        poll()

    def finish(self,data):
        self.result=data
        self.titleline.config(text=data["title"][:42])
        self.prog.config(mode="determinate",value=100)
        out={"版本与制板":[],"采购与加工":[],"装配与软件":[],"验收与教程":[],"待核对":[],"工具记录":[]}
        audit=out["工具记录"]
        missing=out["待核对"]
        for k,status,n in data["audit"]:
            kind={"W":"动态网页","G":"仓库目录","F":"文件"}[k[0]]
            info=data["provenance"].get(k,{})
            source=info.get("repo","")+" "+info.get("path","")
            audit.append((kind+"  /  "+k,source+(" · 已读取 "+str(n)+" 字符" if status=="read" else " · 未取得内容 "+str(n))))
            if status!="read":
                missing.append((kind+"  /  "+k,"未取得内容，请到原页核对。不能据此判断资源不存在。"))
        for i,p in enumerate(data["passes"]):
            if p.get("failure"):
                missing.append((["采购调查","制作调查"][i],"未完成 · "+p["failure"]))
            if p["unread"] or p["rejected"]:
                missing.append(("第 "+str(i+1)+" 轮",f"未阅 {len(p['unread'])} 段，剔除 {len(p['rejected'])} 条不匹配的引用。"))
        if data["clipped"]:
            missing.append(("资料截断","仅分析了部分原文。"))
        count=0
        for item in data["evidence"]:
            a=item["area"]
            if not item["show"]:
                missing.append((a+"  /  "+item["ref"],"操作风险或引用不足，已隐藏。请对照原始说明。"))
                continue
            count+=1
            dest=next((k for k in out if a in k),"待核对")
            out[dest].append((a+"  ·  "+item["ref"],item["task"]+"\n原文  “"+item["quote"]+"”"))
        for k,v in out.items():
            if not v:
                v.append(("资料不足","回到作者项目页确认本项是否适用。"))
        self.show(out)
        self.save.config(state="normal")
        self.state.config(text=f"{count} 条建议可复核    /    {len(missing)} 项待核对    ·    请先检查资料缺口" if count else "未获得可展示的建议，请查看待核对和工具记录。")
        if not count:
            self.select("待核对")

    def export(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".txt",filetypes=[("文本报告","*.txt")])
        if path:
            try:
                with open(path,"w",encoding="utf-8-sig") as file:
                    file.write(self.url+"\n仅供复核，未经实物验证。\n")
                    for k,rows in self.pages.items():
                        file.write("\n"+k+"\n"+"\n".join(tag+"\n"+v for tag,v in rows)+"\n")
            except OSError:
                self.state.config(text="保存失败，请更换路径。")

    def close(self):
        if self.running:
            self.cancel.set()
            self.running=False
        self.destroy()


def open_desk(s):
    try:
        url=canonicalize_public_url(s.url.get().strip())
        if urlsplit(url).hostname!="oshwhub.com":
            raise ValueError
    except ValueError:
        s.notice.set("请在项目链接框粘贴立创开源硬件平台项目网址。")
        s.field.focus_set()
        return
    return Desk(s,url)
