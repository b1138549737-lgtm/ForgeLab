"""Project-first desktop surface. No implicit network, purchasing or device actions."""
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import time

from src.web_intake import PET
from src.web_intake.plan import NAMES, TIPS, SOURCES, LABELS, make_plan, parse_advice, acquisition, author_question
from src.web_intake.public_page import canonicalize_public_url
from src.ui.url_intake_view import launch_worker, run_intake
from src.ui.link_actions import evidence_link, open_evidence
from src.ui.analysis_dialog import AnalysisDialog
from src.ui.agent_desk import open_desk
from src.ui.files_dialog import FilesDialog, MAIN, BOARD, BOM, LAYOUT
from src.ui.coach import button, label, WHITE, ACCENT, MINT, DIM, INK, FONT

BG = "#F2F6F5"
NAVY = "#102F36"
MUTED = "#597076"
LINE = "#D9E6E2"
LIME = "#C4F078"
VOICE = ("暂不确定", "SU-03T1", "CI-03T")


def block(parent, bg=WHITE, **kw):
    return tk.Frame(parent, bg=bg, **kw)


def dog(canvas, x, y, scale):
    # Original pixel mascot with its own display and legs.
    def r(x0, y0, w, h, color):
        canvas.create_rectangle(x+x0*scale,y+y0*scale,x+(x0+w)*scale,y+(y0+h)*scale,
                                width=0,fill=color)
    mint, white, shadow = "#81D8BC", "#E0F7EB", "#408B7D"
    r(0,22,31,1,"#214D50")
    for i in (5,19):
        r(i,15,5,5,shadow)
        r(i-1,19,6,2,white)
    r(8,12,15,5,mint)
    r(11,16,8,2,shadow)
    r(23,12,4,2,white)
    r(26,10,3,2,white)
    r(28,7,2,3,LIME)
    for i in (2,17):
        r(i,0,4,5,white)
        r(i-1,2,6,4,mint)
    r(3,3,17,11,white)
    r(2,5,19,7,white)
    r(5,5,13,7,"#092930")
    r(4,6,15,5,"#092930")
    for i in (7,14):
        r(i,7,2,3,LIME)
    r(10,10,3,1,white)
    r(4,14,3,4,white)
    r(16,14,3,4,white)
    r(19,6,1,3,mint)


def studio_reader(url,pasted_text=None):
    from src.intake.bom_file import append_linked_tables
    info=run_intake(url,pasted_text=pasted_text)
    if pasted_text:
        from src.web_intake.bom import sources
        info["bom_sources"]=sources(pasted_text,[],origin="粘贴说明")
    return append_linked_tables(info)


class Studio(tk.Frame):
    def __init__(self, parent, host, reader=studio_reader):
        super().__init__(parent, bg=BG)
        self.host, self.reader = host, reader
        self.url = tk.StringVar(self)
        self.notice = tk.StringVar(self)
        self.data = self.plan = self.ai = None
        self.inventory=None
        self.imported=[]
        self.ocr_text=""
        self.dialogue={}
        self.index, self.checked, self.kit, self.voice = 0, set(), False, ""
        self.job = self.timer = None
        self.dirty = False
        self.auto = tk.BooleanVar(self, True)
        self.top = block(self, WHITE, padx=22, pady=10)
        self.top.pack(fill="x")
        brand = tk.Canvas(self.top,width=36,height=36,bg=WHITE,highlightthickness=0)
        brand.pack(side="left",padx=(0,9))
        brand.create_rectangle(1,1,35,35,fill=ACCENT,outline="")
        for y,w in ((9,17),(16,12),(23,5)):
            brand.create_rectangle(10,y,10+w,y+4,fill=WHITE,outline="")
        label(self.top,"ForgeLab",16,INK,True).pack(side="left")
        label(self.top,"    /    开源硬件复刻",10,MUTED).pack(side="left")
        button(self.top,"更多工具  ↗",lambda:self.leave("coach"),bg=MINT,fg=ACCENT).pack(side="right")
        button(self.top,"AI 设置",self.settings,bg=WHITE).pack(side="right",padx=6)
        self.content = block(self,BG)
        self.content.pack(fill="both", expand=True)
        self.home()

    def stop(self):
        if self.timer:
            self.after_cancel(self.timer)
            self.timer = None
        self.job = None

    def leave(self, route):
        if self.job:
            self.cancel()
        self.host.leave_studio(route)

    def settings(self):
        if not self.job:
            AnalysisDialog(self,settings=True)

    def clear(self):
        for child in self.content.winfo_children():
            child.destroy()

    def home(self):
        self.stop()
        self.clear()
        outer = block(self.content,BG,padx=26,pady=20)
        outer.pack(fill="both",expand=True)
        hero = tk.Canvas(outer,height=188 if self.host.window.winfo_screenheight()>=800 else 146,bg=NAVY,highlightthickness=0)
        hero.pack(fill="x")
        def redraw(e):
            w=e.width
            hero.delete("all")
            for x in range(max(320,w-370),w,18):
                for y in range(9,189,18):
                    hero.create_oval(x,y,x+2,y+2,fill="#285056",outline="")
            for y,txt,sz,col in [
                (35,"F O R G E L A B      /      0.2    •    PROJECT STUDIO",10,LIME),
                (87,"从一个链接，开始复刻。",24,WHITE),
                (140,"核对版本、整理物料，找到制作所需的文件。",11,"#C5DFDE")]:
                hero.create_text(30,int(y*e.height/188),anchor="w",text=txt,fill=col,font=(FONT,sz,"bold" if y==87 else "normal"))
            if w > 705:
                dog(hero,w-245,18,6 if e.height>170 else 5)
        hero.bind("<Configure>",redraw)
        main=block(outer,WHITE,padx=26,pady=19)
        main.pack(fill="x")
        label(main,"立创开源硬件   /   项目链接",11,INK,True).pack(anchor="w")
        entryrow=block(main)
        entryrow.pack(fill="x",pady=(8,6))
        self.agent_button=button(entryrow,"Agent 深度调查   →",lambda:open_desk(self),bg=ACCENT,fg=WHITE,pad=10)
        self.agent_button.pack(side="right",padx=(8,0))
        self.run_button=button(entryrow,"快速清单",self.start,bg=MINT,fg=ACCENT,pad=10)
        self.run_button.pack(side="right",padx=(10,0))
        self.field=tk.Entry(entryrow,textvariable=self.url,relief="flat",font=("Segoe UI",12),
                bg="#F6F9F8",fg=INK,highlightthickness=1,highlightbackground=LINE,highlightcolor=ACCENT)
        self.field.pack(fill="x",expand=True,ipady=9)
        self.field.bind("<Return>",lambda e:self.start())
        self.field.focus_set()
        self.cancel_btn=button(main,"停止等待",self.cancel,pad=4)
        self.note_label=label(main,"",9,ACCENT,width=650)
        self.note_label.configure(textvariable=self.notice)
        self.note_label.pack(anchor="w",pady=(0,3))
        self.option=tk.Checkbutton(main,text="已配置密钥时，自动准备 AI 分析（发送前确认）",
            variable=self.auto,bg=WHITE,fg=DIM,activebackground=WHITE,selectcolor=WHITE,
            font=(FONT,9),cursor="hand2",bd=0,highlightthickness=0)
        self.option.pack(anchor="w")
        row=block(outer,BG)
        row.pack(fill="x",pady=(15,0))
        button(row,"试用 STM32 桌宠  ↗",self.example,bg="#DCEFE7",fg=ACCENT).pack(side="left")
        for title,cmd in [("粘贴说明",self.paste),("打开进度",self.resume),
                          ("本地目录",lambda:self.leave("choose"))]:
            button(row,title,cmd,bg=WHITE).pack(side="left",padx=(8,0))
        self.old=button(row,"返回上个计划",self.view,bg=WHITE,fg=ACCENT)
        if self.plan:
            self.old.pack(side="right")
        bottom=label(outer,"快速清单   /   无需密钥         •         深度调查   /   网页 + GitHub + 附件",
                     10,MUTED,True,width=760)
        bottom.pack(anchor="center",pady=(24,0))
        self.notice.set("读取公开说明及最多一份立创站内 BOM 直链。不会进入网盘、登录或运行附件。")

    def example(self):
        if self.job is None:
            self.url.set(PET)
            self.start()

    def paste(self):
        if self.job:
            return
        self.editor("粘贴作者公开说明","仅在本机分析。可以包含版本、材料、组装说明及公开链接。",
                    lambda text: self.load(self.reader("",pasted_text=text)))

    def editor(self,title,note,submit):
        win=tk.Toplevel(self)
        win.title(title)
        win.transient(self.winfo_toplevel())
        inside=block(win,WHITE,padx=22,pady=18)
        inside.pack(fill="both", expand=True)
        label(inside,note,10,DIM,width=540).pack(fill="x",pady=(0,9))
        field=tk.Text(inside,width=66,height=13,wrap="word",font=(FONT,10),undo=True)
        field.pack(fill="both",expand=True)
        error=label(inside,"",9,"#99461D",width=540)
        error.pack(anchor="w")
        def done():
            raw=field.get("1.0","end-1c").strip()
            if not raw:
                error.configure(text="请先粘贴内容。")
                return
            try:
                submit(raw)
            except (ValueError,TypeError,RecursionError):
                error.configure(text="未应用。请核对项目编号、引用格式或说明内容。")
                return
            win.destroy()
        button(inside,"确认并继续   →",done,bg=ACCENT,fg=WHITE).pack(side="right")
        button(inside,"取消",win.destroy).pack(side="left")
        win.grab_set()
        field.focus_set()

    def cancel(self):
        self.stop()
        self.busy(False)
        self.notice.set("已停止等待，迟到的结果不会更新计划。")

    def busy(self,yes):
        self.run_button.configure(state="disabled" if yes else "normal")
        self.field.configure(state="readonly" if yes else "normal")
        if yes:
            self.cancel_btn.pack(anchor="w")
        else:
            self.cancel_btn.pack_forget()

    def start(self,record=None):
        if self.job:
            return
        try:
            url=canonicalize_public_url(self.url.get())
        except ValueError:
            self.notice.set("请粘贴完整的公开 HTTPS 项目链接，或选择下方「粘贴说明」。")
            return
        self.url.set(url)
        self.busy(True)
        self.notice.set("正在读取作者说明、版本和资料入口…")
        job=self.job=launch_worker(lambda:self.reader(url))
        deadline=time.monotonic()+23
        def poll():
            self.timer=None
            if self.job is not job:
                return
            if not job.done() and time.monotonic()<deadline:
                self.timer=self.after(60,poll)
                return
            self.job=None
            self.busy(False)
            if not job.done():
                self.notice.set("读取超时。可重试或粘贴项目说明，不会自动重试。")
                return
            try:
                data=job.result()
                if data.get("source_status")=="unavailable":
                    self.notice.set(data.get("source_detail","读取失败")[:110]+"  请粘贴作者说明。")
                    return
                if record is None:
                    self.load(data)
                else:
                    self.restore(data,record)
            except (ValueError,TypeError,KeyError,OSError,RuntimeError):
                self.notice.set("无法整理本次链接。请核对地址或粘贴项目说明。")
        self.timer=self.after(40,poll)

    def load(self, data):
        if self.dirty and not self.confirm_loss():
            return
        plan=make_plan(data)
        self.inventory=None
        self.imported=[]
        self.ocr_text=""
        self.dialogue={}
        self.data,self.plan=data,plan
        self.checked=set()
        self.ai=None
        self.voice,self.kit,self.dirty,self.index="",False,False,0
        self.view()
        if self.auto.get() and self.host.help and self.host.help.key.get().strip():
            self.ask()

    def confirm_loss(self):
        if not self.dirty:
            return True
        answer=messagebox.askyesnocancel("保存当前计划？","是否先保存本次勾选和选型？选择否将放弃未保存的进度。",parent=self)
        return answer is False or (answer is True and self.save())

    def select(self,i):
        if self.index!=i:
            self.index=i
            self.view()

    def configure_project(self, voice, kit):
        if (self.voice,self.kit)==(voice,kit):
            return
        if self.checked and not messagebox.askyesno("重新核对","更换选型会重置勾选和 AI 建议，继续吗？",parent=self):
            self.view()
            return
        self.voice,self.kit=voice,kit
        self.dialogue={}
        self.checked.clear()
        self.ai=None
        self.dirty=True
        self.plan=make_plan(self.data,voice,kit)
        self.view()

    def _key(self,j):
        return f"{self.index+1}.{j+1}"

    def mark(self,j):
        k=self._key(j)
        if k in self.checked:
            self.checked.remove(k)
        else:
            self.checked.add(k)
        self.dirty=True
        tile,toggle,content=self.tiles[j]
        selected=k in self.checked
        color="#F0F8F4" if selected else "#F5F8F8"
        for widget in (tile,content,*content.winfo_children()):
            widget.configure(bg=color)
        self.paint_toggle(toggle,selected)
        self.progress_label.configure(text=self.progress_text())
        self.phase_button.configure(text=self.caption(self.index))

    @staticmethod
    def paint_toggle(toggle,selected):
        bg,fg=(ACCENT,WHITE) if selected else (WHITE,DIM)
        toggle.configure(text="✓" if selected else "○",bg=bg,fg=fg,highlightbackground=bg)

    def progress_text(self):
        return f"  已勾选 {len(self.checked)} / {len(self.plan['facts'])} 项"

    def caption(self,i):
        return f"0{i+1}    {NAMES[i]}     {self.count(i)}/{len(self.plan['groups'][i])}"

    def count(self,i):
        return sum(x.startswith(str(i+1)+".") for x in self.checked)

    def show_source(self):
        from src.web_intake.references import classify_reference
        url=self.data.get("source_url","")
        ref=classify_reference(url,url,"作者项目页",authorship="source_page") if url else None
        link=evidence_link(ref,url)
        if link:
            open_evidence(self,link)
        else:
            import webbrowser
            if url and messagebox.askyesno("项目来源", "在浏览器中查看公开项目？\n"+url,parent=self):
                webbrowser.open_new_tab(canonicalize_public_url(url))

    def files(self):
        if self.inventory:
            FilesDialog(self)
            return
        folder=filedialog.askdirectory(parent=self,mustexist=True,title="选择解压后的项目文件夹")
        if folder:
            FilesDialog(self,folder)

    def local_clue(self,key):
        if not self.inventory or not self.inventory.pet or not self.plan["pet"]:
            return ""
        targets={"1.1":BOM, "1.2":LAYOUT, "2.2":BOARD, "3.1":BOARD,
                 "3.2":LAYOUT, "4.2":MAIN}
        if self.voice:
            targets["4.3"]="语音固件 · "+self.voice
        if key not in targets:
            return ""
        for title,status,paths,note in self.inventory.rows:
            if title==targets[key]:
                if not paths:
                    return f"本地 · {title.removeprefix('本地')} {status}，请核实来源。"
                first=paths[0].replace(chr(92),"/").split("/")[-1][:65]
                suffix=f"  等 {len(paths)} 份，需区分" if len(paths)>1 else ""
                return f"本地 · {status}   {first}{suffix}"
        return ""

    def view(self):
        self.stop()
        previous=self.content.winfo_children()
        self.notice.set("")
        outer=block(self.content,BG,padx=18,pady=14)
        outer.pack(fill="both",expand=True)
        sidebar=block(outer,NAVY,width=225)
        sidebar.pack(side="left",fill="y",padx=(0,14))
        sidebar.pack_propagate(False)
        label(sidebar,"   我的复刻计划",10,LIME,True).pack(anchor="w",padx=9,pady=(18,5))
        self.progress_label=label(sidebar,self.progress_text(),10,"#C8E4DD")
        self.progress_label.pack(anchor="w",padx=14,pady=(0,12))
        for i in range(len(NAMES)):
            active=self.index==i
            phase=button(sidebar,self.caption(i),lambda n=i:self.select(n),bg="#285750" if active else NAVY,
                         fg=LIME if active else "#E9F2EF",pad=9)
            phase.pack(fill="x",padx=8,pady=1)
            if active:
                self.phase_button=phase
        button(sidebar,"←  换个项目",self.home,bg=NAVY,fg=WHITE).pack(side="bottom",fill="x",padx=9,pady=8)
        button(sidebar,"保存进度",self.save,bg="#254951",fg=WHITE).pack(side="bottom",fill="x",padx=12)
        button(sidebar,"采购清单  /  导入附件",self.bom,bg=MINT,fg=ACCENT,pad=6).pack(fill="x",padx=9,pady=(12,3))
        button(sidebar,"追问这一步",self.followup,bg="#285750",fg=WHITE,pad=5).pack(fill="x",padx=9)
        main=block(outer)
        main.pack(fill="both",expand=True)
        heading=block(main,WHITE,padx=18,pady=11)
        heading.pack(fill="x")
        origin=SOURCES[self.data["source_status"]]
        title="STM32 智能桌宠   /   V1.2.1" if self.plan["pet"] else self.plan["title"]
        label(heading,title[:36],13,INK,True,width=435).pack(anchor="w")
        label(heading,origin+"    ·    "+("已分析 · 请复核每一步" if self.ai else "本地清单 · 可用 AI 补充建议"),9,ACCENT,True).pack(anchor="w")
        strip=block(main,WHITE,padx=16)
        strip.pack(fill="x")
        button(strip,"深度调查",lambda:open_desk(self),bg=MINT,fg=ACCENT,pad=5).pack(side="left",padx=(0,6))
        button(strip,"✦  AI 分析本项目",self.ask,bg=ACCENT,fg=WHITE,pad=5).pack(side="left")
        button(strip,"贴回 AI 回复",self.paste_advice,pad=5).pack(side="left",padx=6)
        if not self.plan["pet"]:
            button(strip,"问作者",self.author_help,bg=MINT,fg=ACCENT,pad=5).pack(side="left")
        if self.data.get("source_url"):
            button(strip,"项目原页 ↗",self.show_source,bg=WHITE,fg=ACCENT,pad=5).pack(side="right")
        line=label(main,"",9,"#93501B",width=590)
        line.configure(textvariable=self.notice)
        line.pack(anchor="w",padx=18)
        bar=block(main,MINT,padx=15,pady=9)
        bar.pack(side="bottom",fill="x")
        if self.index<4:
            button(bar,"下一步  ·  "+NAMES[self.index+1]+"  →",lambda:self.select(self.index+1),
                   bg=ACCENT,fg=WHITE,pad=6).pack(side="right")
        else:
            button(bar,"保存本次记录",self.save,bg=ACCENT,fg=WHITE,pad=6).pack(side="right")
        if self.index in (2,3) and self.plan["pet"]:
            tutorial=evidence_link(self.plan["groups"][1][2].ref,PET)
            if tutorial:
                button(strip,"同版教程 ↗",lambda:open_evidence(self,tutorial),bg=MINT,fg=ACCENT,pad=5).pack(side="left")
        button(bar,"查看本地文件" if self.inventory else "清点解压目录",self.files,pad=6).pack(side="left")
        if self.index>=2:
            button(bar,"排查问题",self.trouble,pad=6).pack(side="left",padx=5)
        self.canvas=tk.Canvas(main,bg=WHITE,bd=0,highlightthickness=0,width=300)
        canvas=self.canvas
        scrollbar=ttk.Scrollbar(main,command=canvas.yview)
        scrollbar.pack(side="right",fill="y")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(fill="both",expand=True)
        page=block(canvas,WHITE,padx=18,pady=4)
        panel=canvas.create_window(0,0,anchor="nw",window=page)
        wraps=[]
        def text(parent,txt,color=DIM,size=10,bold=False):
            t=label(parent,txt,size,color,bold,width=365)
            t.pack(fill="x",pady=2)
            wraps.append(t)
        def resize(e):
            canvas.itemconfigure(panel,width=e.width)
            for item in wraps:
                item.configure(wraplength=max(155,e.width-158))
        canvas.bind("<Configure>",resize)
        page.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        text(page,LABELS[self.index],INK,15,True)
        text(page,TIPS[self.index],DIM,10)
        if self.index in (0,1):
            from src.ui.procurement import summary
            text(page,summary(self),ACCENT,10,True)
        if not self.plan["pet"]:
            for warning in self.plan["cautions"][:3]:
                text(page,"先核对风险  ·  "+warning,"#99461D",9,True)
            if self.index==1:
                text(page,acquisition(self.plan),ACCENT,10,True)
            elif self.index==3:
                text(page,"本步只核对必要资料。当前未验证实物、图纸或程序，不能据此写入。","#99461D",9,True)
                if any(t.name=="确认是否需要写入" for t in self.plan["groups"][3]):
                    text(page,"原文提到了免写入或纯硬件，请先核对适用条件。",ACCENT,10,True)
            if not self.plan["context"][self.index]:
                text(page,"本阶段缺少明确依据，请先补资料。","#99461D",10,True)
        if self.inventory:
            text(page,self.inventory.stamp+"  本地清点  /  "+
                 self.inventory.summary(self.index,self.voice,self.plan["pet"]),ACCENT,9,True)
        if self.plan["pet"]:
            if self.index==0:
                choices=block(page)
                choices.pack(fill="x",pady=6)
                kit=ttk.Combobox(choices,values=("自己焊接","已焊接套件"),width=11,state="readonly")
                kit.current(int(self.kit))
                kit.pack(side="left")
                label(choices,"   语音模块  ",9).pack(side="left")
                sound=ttk.Combobox(choices,values=VOICE,width=12,state="readonly")
                sound.current(VOICE.index(self.voice or VOICE[0]))
                sound.pack(side="left")
                def update(_):
                    self.configure_project("" if sound.current()==0 else sound.get(),bool(kit.current()))
                for pick in (kit,sound):
                    pick.bind("<<ComboboxSelected>>",update)
                text(page,"采购项来自预先核过的 V1.2.1 本地物料 PDF 摘要。作者提醒多舵机同时动作可能复位，先核对供电。","#945126",9)
            elif self.index==3:
                text(page,"语音选型  /  "+(self.voice or "未选，请先核对模块丝印")+"    ·    未验证目标实物", "#945126",10,True)
            elif self.index==2:
                text(page,"当前未读取设计图内容，不能推断接口或生成具体接线。","#945126",10,True)
        if self.ai:
            key,advice=self.ai[self.index]
            box=block(page,MINT,padx=11,pady=7)
            box.pack(fill="x",pady=6)
            if isinstance(advice,tuple):
                heading=(key if key.startswith("本地") else "资料不足 · 补件提示" if key=="缺资料" else
                         "本地提示 · AI "+key if key.startswith("未采纳") else "AI 建议  ·  对照 "+key)
                text(box,heading,ACCENT,9,True)
                for title,body in zip(("先做","完成标志","还需确认"),advice):
                    text(box,title+"   "+body,INK)
            else:
                text(box,"AI 建议   ·   参考 "+key+"   /   仅供复核",ACCENT,9,True)
                text(box,advice,INK)
            if self.index==0 and self.ai_parts:
                text(box,"从原文提取，待核对",ACCENT,9,True)
                text(box,"    /    ".join(f"{part} 〔{source}〕" for part,source in self.ai_parts),INK)
        self.tiles={}
        for j,task in enumerate(self.plan["groups"][self.index]):
            k=self._key(j)
            selected=k in self.checked
            tile=block(page,"#F0F8F4" if selected else "#F5F8F8",padx=9,pady=7)
            tile.pack(fill="x",pady=4)
            toggle=button(tile,"",lambda n=j:self.mark(n),pad=4)
            toggle.configure(width=2,anchor="center")
            self.paint_toggle(toggle,selected)
            toggle.bind("<Leave>",lambda e,key=k:self.paint_toggle(e.widget,key in self.checked))
            toggle.pack(side="left",anchor="n",padx=(0,8))
            link=evidence_link(task.ref,self.data.get("source_url",""))
            if link:
                button(tile,"打开 ↗",lambda l=link:open_evidence(self,l),bg=WHITE,fg=ACCENT,
                       pad=4).pack(side="right",anchor="n")
            content=block(tile,tile.cget("bg"))
            self.tiles[j]=(tile,toggle,content)
            content.pack(fill="x",expand=True)
            text(content,k+"    "+task.name,INK,10,True)
            text(content,task.detail)
            text(content,task.source,ACCENT,9)
            clue=self.local_clue(k)
            if clue:
                text(content,clue,"#704514",9,True)
        if self.data.get("source_detail"):
            text(page,self.data["source_detail"][:180],DIM,9)
        def wheel(e):
            if page.winfo_height()>canvas.winfo_height():
                canvas.yview_scroll(-2 if e.delta>0 else 2,"units")
            return "break"
        def bind(w):
            if not isinstance(w,ttk.Combobox):
                w.bind("<MouseWheel>",wheel)
            for child in w.winfo_children():
                bind(child)
        bind(canvas)
        for child in previous:
            child.destroy()

    def trouble(self):
        coach=self.host.coach
        if coach.book.key=="start":
            coach.advance(3)
        self.leave("coach")

    def bom(self):
        from src.ui.procurement import Procurement
        Procurement(self)

    def followup(self):
        from src.ui.question import Question
        Question(self)

    def author_help(self):
        question=author_question(self.plan,self.index)
        if messagebox.askyesno("只复制到剪贴板",question+"\n\n复制这段话？不会自动发送。",parent=self):
            try:
                self.clipboard_clear()
                self.clipboard_append(question)
                self.notice.set("已复制。请在项目原页自行询问作者。")
            except tk.TclError:
                self.notice.set("剪贴板被占用，请稍后重试。")

    def ask(self):
        if self.plan and self.host.help:
            AnalysisDialog(self)

    def apply(self,raw):
        self.ai,self.ai_parts=parse_advice(raw,self.plan)
        self.view()
        kept=sum(key[0].isdigit() for key,_ in self.ai)
        self.notice.set(f"{kept} / 5 步显示 AI 建议，其他步骤保留本地提示。请对照原文复核。")

    def paste_advice(self):
        self.editor("粘贴 AI 分析结果","粘贴同一项目的完整 JSON 回复。只添加建议，不修改勾选与原资料。",self.apply)

    def save(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension=".json",
             initialfile="复刻计划.json",filetypes=[("计划记录","*.json")])
        if not path:
            return False
        record=dict(forgelab_plan=1,id=self.plan["id"],kit=self.kit,voice=self.voice,
                    step=self.index,checked=sorted(self.checked),url=self.data.get("source_url",""))
        temp=None
        try:
            dest=Path(path)
            if dest.suffix.lower()!=".json":
                raise ValueError
            if dest.exists():
                self.read_record(dest)
            from tempfile import NamedTemporaryFile
            with NamedTemporaryFile("w",encoding="utf8",dir=dest.parent,delete=False) as f:
                temp=Path(f.name)
                json.dump(record,f,ensure_ascii=False)
            temp.replace(dest)
        except (OSError,ValueError,TypeError,RecursionError):
            messagebox.showerror("保存失败","请另存为一个新的 JSON 文件。",parent=self)
            return False
        finally:
            if temp:
                temp.unlink(missing_ok=True)
        self.dirty=False
        self.notice.set("已保存链接、选型和勾选。重新打开时请重新清点本地文件。")
        return True

    @staticmethod
    def read_record(path):
        with open(path,"rb") as f:
            raw=f.read(16385)
        if len(raw)>16384:
            raise ValueError
        r=json.loads(raw)
        if not (isinstance(r,dict) and r.get("forgelab_plan")==1 and type(r.get("kit")) is bool
                and r.get("voice") in ("",*VOICE[1:]) and type(r.get("step")) is int and 0<=r["step"]<5
                and isinstance(r.get("checked"),list) and all(isinstance(x,str) for x in r["checked"])
                and isinstance(r.get("url"),str) and isinstance(r.get("id"),str)):
            raise ValueError
        return r

    def resume(self):
        if self.job:
            return
        path=filedialog.askopenfilename(parent=self,filetypes=[("计划记录","*.json")])
        if not path:
            return
        try:
            r=self.read_record(path)
            if r["url"]:
                url=canonicalize_public_url(r["url"])
                if not messagebox.askyesno("重新读取公开页","重新读取以下地址以复核内容？\n"+url,parent=self):
                    return
                self.url.set(url)
                self.start(r)
            else:
                self.editor("重新核实资料","请粘贴和上次相同的说明。只有内容相同才会恢复勾选。",
                            lambda s:self.restore(self.reader("",pasted_text=s),r))
        except (ValueError,OSError,TypeError,RecursionError):
            self.notice.set("不是有效的复刻计划。旧陪练进度请从「更多工具」继续。")

    def restore(self,data,r):
        if self.dirty and not self.confirm_loss():
            return
        self.kit,self.voice=r["kit"],r["voice"]
        self.inventory=None
        self.imported=[]
        self.ocr_text=""
        self.dialogue={}
        self.data,self.plan=data,make_plan(data,self.voice,self.kit)
        self.ai=None
        self.dirty=False
        same=self.plan["id"]==r["id"] and set(r["checked"])<=self.plan["facts"].keys()
        self.index=r["step"] if same else 0
        self.checked=set(r["checked"]) if same else set()
        self.view()
        self.notice.set("已恢复个人进度，请重新清点本地文件。" if same else "本次来源或内容变化，旧勾选未沿用。请重新核对。")
