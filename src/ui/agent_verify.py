"""Explicit opt-in desktop integration check, never triggered by normal startup."""
def verify(urls,path,key):
    import json,time,tkinter as tk
    from src.ui.preview import Workbench
    from src.ui.agent_desk import open_desk
    if not key:
        raise ValueError
    with open(path,"x",encoding="utf8") as file:
        start=time.monotonic()
        w=tk.Tk()
        w.withdraw()
        s=Workbench(w,public_demo=True).studio
        for url in urls:
            s.field.delete(0,"end")
            s.field.insert(0,url)
            desk=open_desk(s)
            if not desk:
                continue
            w.update_idletasks()
            ready=time.monotonic()-start
            desk.key.insert(0,key)
            desk.action.invoke()
            while desk.running:
                w.update()
                time.sleep(.03)
            for tab in desk.tabs:
                desk.tabs[tab].invoke()
                w.update_idletasks()
            d=desk.result or {}
            row=dict(url=url,ready=ready,elapsed=time.monotonic()-start,state=desk.state.cget("text"),
                     title=d.get("title"),audit=d.get("audit"),passes=d.get("passes"),pages=desk.pages)
            print(json.dumps(row,ensure_ascii=False).replace(key,"[hidden]"),file=file,flush=True)
            desk.close()
            start=time.monotonic()
        w.destroy()
