"""Windows desktop smoke test. Run directly from the project root, never at import.

Uses an isolated SQLite copy of the two initial Studio 44 demo records.
Requires the Windows account that owns this demo, pywebview and WebView2.
No project import, EDA interaction, model request, hardware or work in the original DB.
"""
from contextlib import closing
from pathlib import Path
import json
import os
import sqlite3
import sys
import tempfile
import time
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def exercise(window):
    js = window.evaluate_js

    def wait(expr, seconds=40):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if js(expr):
                return
            time.sleep(0.18)
        raise TimeoutError(expr)

    def step(i):
        js(f"goStep({i})")
        wait(f"!!$('open44') && pos==={i}")
        assert js("document.querySelectorAll('.f39-box').length===4 && !!$('deep42')")
        assert js("!!$('noteHelp44') && !!document.querySelector('.stepNote')")

    def version(v, web):
        step(0)
        attribute = "preview43" if web else "version"
        js(f"document.querySelector('[data-{attribute}={v}]').click()")
        wait(f"cart.variant40==='{v}' && !window.pending40 && !switching")

    def check_inputs():
        for i in range(7):
            step(i)
            js("document.querySelector('.tools39').open=true")
            def note(text):
                js("(()=>{const n=document.querySelector('.stepNote');n.value=" + json.dumps(text)
                   + ";n.dispatchEvent(new Event('input',{bubbles:true}))})()")
                return js("!$('noteHelp44').hidden")
            assert note("这步卡住了")
            assert not note("没有异常，没有冒烟")
            if i>=4:
                assert note("这是模拟预习，未接实物。")
                assert js("document.querySelector('.wStatus').textContent.includes('待验证')")
                assert note("出现焦味和冒烟。")
                assert js("document.querySelector('.wStatus').textContent.includes('暂停') && !$('noteHelp44').querySelector('button')")
            assert not note("")
        for symptom in ("模拟，屏幕只亮前两行", "屏幕花屏", "只有第1列亮"):
            assert note(symptom) and js("!!$('noteHelp44').querySelector('button')"), symptom
        assert note("模拟：只有前两行亮。D:/example-private/test.txt 示范笔记XYZ")
        js("$('noteHelp44').querySelector('button').click()")
        wait("$('qa').open && !!$('question').value")
        js("$('sendq').click()")
        wait("!!$('confirm44')")
        preview = js("$('confirm44').querySelector('textarea').value")
        assert all(k not in preview for k in ("XYZ","example-private","D:/","197 件","B01 + B03"))
        js("$('confirm44').querySelector('button').click()")
        wait("!$('sendq').disabled")
        js("$('qa').close()")
        note("")
        assert js("!verified && !cart.talk44")
        print("本机笔记、危险提示、预览取消、进度隔离通过", flush=True)

    def layout():
        for width,height in ((880,610),(1180,765)):
            window.resize(width,height)
            time.sleep(.6)
            assert js("""(()=>{const b=$('sendq').getBoundingClientRect()
             return document.documentElement.scrollWidth<=innerWidth+1 &&
               b.bottom<=innerHeight && b.right<=innerWidth && $('qaout').clientHeight>=110})()""")

    def lamps44(v):
        start=js("[publicTag,JSON.stringify(pcbChecks()),verified,checked.size]")
        js("document.querySelector('[data-lamp-view]').click()")
        wait("!!document.querySelector('.lamp44 svg') || !!$('lamp44') && !$('lamp44').innerText.includes('正在读取')")
        assert js("document.querySelectorAll('.cell44').length===64"),js("$('lamp44').innerText.slice(0,120)")
        assert js("document.querySelectorAll('.cell44 .pinOne,.cell44 .pad44').length===256")
        assert js("!document.querySelector('.cell44.lit') && document.querySelector('.cell44').dataset.ref==='LED8'")
        assert js("!document.querySelector('.lampFields select').value && !document.querySelector('[data-lamp-action=recall]')"),"variant cross-over"
        js("document.querySelector('[data-lamp-action=practice]').click()")
        js("""(()=>{const [unit,a,b]=document.querySelectorAll('.lampControl:nth-child(2) select')
           b.value='8';a.value='3';a.onchange()})()""")
        assert js("document.querySelector('.lampInfo b').innerText.includes('LED7　↔　LED6')")
        assert js("document.querySelector('.lampNet').textContent.includes('$1N8631')")
        js("document.querySelector('.lampHow summary').click()")
        assert js("document.querySelector('.lampHow').innerText.includes('LED7 的 4 脚') && document.querySelector('.lampHow').innerText.includes('LED6 的 2 脚')")

        assert js("document.querySelectorAll('.cell44.lit').length===2")
        assert js("!document.querySelector('.lampNet').textContent.includes('VCC2')")
        js("document.querySelector('[data-lamp-action=single]').click()")
        js("document.querySelector('[data-ref=LED21].cell44').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        assert js("document.querySelector('.cell44.lit').dataset.ref==='LED21' && document.querySelectorAll('.cell44.lit').length===1")
        js("document.querySelector('[data-lamp-action=pair]').click()")
        assert js("document.querySelectorAll('.cell44.lit').length===2")
        js("document.querySelector('[data-lamp-action=keep]').click()")
        assert js("!!cart.lampNote44[cart.variant40].practice && !verified")
        js("document.querySelector('[data-lamp-action=recall]').click()")
        assert js("document.querySelector('.lampStatus').textContent.includes('回看') && document.querySelectorAll('.cell44.lit').length===2")
        js("document.querySelector('[data-lamp-action=reset]').click();document.querySelector('[data-lamp-action=practice]').click()")
        js("""(()=>{const [unit,a,b]=document.querySelectorAll('.lampControl:nth-child(2) select')
           unit.value='列';a.value='2';b.value='3';a.onchange()})()""")
        assert js("document.querySelector('.lampInfo b').innerText.includes('LED8　↔　LED16')")
        assert js("document.querySelector('.lampNet').textContent.includes('未找到')")
        for width,height in ((880,610),(1180,765)):
            window.resize(width,height)
            time.sleep(.5)
            assert js("$('lamp44').scrollWidth<=$('lamp44').clientWidth+1 && $('lamp44').clientHeight<=innerHeight")
        results=js("""(()=>{
        const action=t=>document.querySelector('[data-lamp-action='+t+']').click()
        const [a,b]=document.querySelectorAll('.lampControl:first-child select')
        action('reset')
        a.value='0';b.value='63';action('align')
        if(document.querySelector('.cell44.lit'))throw Error('diagonal')
        const out=[]
        for(const [left,right] of [[0,7],[0,56],[7,0],[7,63],[56,0],[56,63],[63,7],[63,56]]){
           a.value=left;b.value=right;action('align')
           const refs=[...document.querySelectorAll('.cell44')].map(g=>g.dataset.ref)
           out.push([refs[0],refs[7],new Set(refs).size])
           action('reset')
        }
        return out})()""")
        refs={0:'LED8',7:'LED64',56:'LED1',63:'LED57'}
        assert results==[[refs[i],refs[j],64] for i,j in [(0,7),(0,56),(7,0),(7,63),(56,0),(56,63),(63,7),(63,56)]],results
        js("$('lamp44').close()")
        wait("!$('lamp44')")
        assert start==js("[publicTag,JSON.stringify(pcbChecks()),verified,checked.size]")
        js("document.querySelector('[data-lamp-view]').click()")
        wait("!!document.querySelector('.lamp44 svg')")
        assert js("document.querySelector('.lampFields select').value==='63' && !document.querySelector('.cell44.lit')")
        js("$('lamp44').close()")
        wait("!$('lamp44')")
        print(v,"B03 顶面 64 颗 / 256 焊盘、八种朝向、同网与无专用同网、重复打开通过",flush=True)

    wait("window.pywebview && !!spaceKey && !spaceLoading && !switching && !$('go').disabled")
    js("window.smokeErrors=[]; window.onerror=m=>smokeErrors.push(m);window.alert=m=>smokeErrors.push(m);window.confirm=()=>true")
    assert js("!!data.hasBoard && cart.extra40?.length===18 && !cart.talk44 && !verified")
    check_inputs()
    step(0)
    js("$('simulate44').click()")
    wait("pos===6 && $('qa').open && $('question').value.includes('模拟预习')")
    assert js("!$('confirm44') && !verified && !cart.talk44")
    js("$('sendq').click()")
    wait("!!$('confirm44')")
    draft=js("document.querySelector('#confirm44 textarea').value")
    facts=json.loads(draft.split(chr(10),1)[1])["用户自述，未经验证"]
    assert "共6行" in facts["现象"] and facts["模拟或预习"]
    js("document.querySelector('#confirm44 button').click()")
    wait("!$('sendq').disabled")
    js("$('qa').close()")
    assert js("!verified && !cart.talk44")
    print("模拟按钮仅生成草稿，预览含六行，取消不发送。")
    for web in (False, True):
        if web:
            js("$('spaceListBtn').click()")
            wait("$('spaceDialog').open")
            js("[...$('spaceList').children].find(b=>b.textContent.includes('网页资料')).click()")
            wait("!spaceLoading && !$('spaceDialog').open && !data.hasBoard")
        for v in ("M412","F421"):
            version(v,web)
            if not web:
                plan = js("""(()=>{const p=current40()
                return [p.tags,p.items.length,p.items.reduce((n,r)=>n+r.qty,0),
                data.coverage.boards.filter(b=>p.tags.includes(b.tag)&&b.files.includes('gerber')).length]})()""")
                assert plan==([["B01","B03"],37,197,2] if v=="M412" else [["B02","B03"],37,195,2]),plan
            for i in range(7):
                step(i)
                assert js("$('deep42').textContent.includes('卡住时')")
                if i==3 and not web:
                    assert js("$('selector40').innerText.includes('已计入 64 颗，勿重复买')")
                if i==4:
                    assert js("$('deep42').textContent.includes('底部焊点看不全')")
                    assert not js("$('deep42').innerText.includes('实现了方向识别')")
                    if web:
                        assert js("!document.querySelector('[data-lamp-view]')")
                    if not web:
                        lamps44(v)
                        js("[...$('selector40').querySelectorAll('button')].find(b=>b.textContent.includes('查看 B03')).click()")
                        wait("!switching && publicTag==='B03' && !!linkedBoard")
                        assert js("boardData.points.length===134")
                if i==5:
                    js("$('open44').click()")
                    wait("$('qa').open")
                    if v=="M412":
                        assert js("!program44('M412').candidate && !usableGuide44(cart.deep42.M412,'M412')[5]")
                        layout()
                    else:
                        source = 'data.publicHex44' if web else 'data.kit40.files'
                        js(f"window.original44={source}.slice(); {source}.push('另一个_F421.hex'); wizard()")
                        assert js("program44('F421').ambiguous && !usableGuide44(cart.deep42.F421,'F421')[5]")
                        assert js("$('qaEvidence').textContent.includes('歧义')")
                        js(f"{source}=window.original44;wizard()")
                    js("$('qa').close()")
            assert js("!verified && !checked.size && !cart.talk44 && !smokeErrors.length")
            print("网页" if web else "工程", v, "7 步通过，预习未确认实物",flush=True)

    # Render a local simulation inside the disposable copy. Cancel the preview before any request.
    from src.providers.diagnostics44 import display_trace
    question="模拟反馈，第3到8行整行不亮。两种画面的位置固定。"
    trace=display_trace(6,question,[],False)
    reply=dict(kind="question", answer="模拟", action=trace["action"],
               follow=trace["follow"], citation="", trace=trace)
    turn=dict(q=question,reply=reply,step=6,closed=False,localOnly=False)
    js("(()=>{const t="+json.dumps(turn,ensure_ascii=False)+";"
       "t.rev=cart.extraRev44?(cart.revision?.n||0)+'/'+cart.extraRev44:cart.revision?.n||0;"
       "cart.talk44={F421:{turns:[t],open:{6:true},tracePage:6}};$('open44').click()})()")
    wait("!!document.querySelector('.range44')")
    assert js("$('qa').querySelector('.prompts').textContent.includes('有位号图了')")
    js("$('qa').querySelector('.prompts button').click()")
    assert js("$('question').value.includes('继续模拟预习') && !$('confirm44')")
    js("$('question').value='';document.querySelector('.range44 summary').click()")
    wait("!!document.querySelector('.map44')")
    assert js("document.querySelectorAll('.pixel44').length===64 && document.querySelectorAll('.pixel44.mark44').length===48")
    layout()
    assert js("$('qaout').scrollWidth<=$('qaout').clientWidth+1")
    js("""(()=>{const [unit,lo,hi]=document.querySelectorAll('.bounds44 select')
      unit.value='列';lo.value='2';hi.value='4';hi.onchange()
      document.querySelector('.mapcopy44 button').click()})()""")
    assert js("document.querySelectorAll('.pixel44.mark44').length===24")
    assert js("$('question').value.includes('模拟预习') && $('question').value.includes('第2至第4列')")
    js("$('sendq').click()")
    wait("!!$('confirm44')")
    prompt=js("document.querySelector('#confirm44 textarea').value")
    facts=json.loads(prompt.split('\n',1)[1])["用户自述，未经验证"]
    assert "共3列" in facts["现象"] and "共6行" not in facts["现象"] and facts["模拟或预习"]
    js("document.querySelector('#confirm44 button').click()")
    wait("!$('sendq').disabled")
    assert js("!verified && cart.talk44.F421.turns.length===1 && !smokeErrors.length")
    print("范围更正预览通过，48 个标记改为 24 个，取消后仍保留原记录")


def main():
    if not __debug__:
        raise RuntimeError("本测试需要启用断言。")
    os.environ["FORGELAB_OFFICIAL_ONLY"]="1"
    sys.path.insert(0,str(ROOT))
    import webview
    from src.ui import workshop, project_space
    from src.providers import deep42
    path=ROOT/"dist"/"Studio-44"/"desk44.db"
    with tempfile.TemporaryDirectory(prefix="forge44-") as td:
        copy=Path(td)/"test.db"
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(copy)) as dest:
            src.backup(dest)
        records=project_space.Projects(copy).listing()
        if len(records)!=2 or any(item.get("verified")!=0 or "music_spectrum_board_first_generation" not in item.get("url","") for item in records):
            raise RuntimeError("需要本机原始的两条零进度演示记录，不会更改已有记录。")
        # Only change selection timestamps on the temporary copy.
        with closing(sqlite3.connect(copy)) as db,db:
            db.execute("UPDATE projects SET stamp=1 WHERE id=?", (next(r["key"] for r in records if not r["hasBoard"]),))
        forbidden=[]
        completed=[]
        def stop(*args,**kwargs):
            forbidden.append(True)
            raise AssertionError("离线回归不允许导入、模型请求或 EDA 操作。")
        def run():
            try:
                exercise(webview.windows[0])
                completed.append(True)
            except Exception:
                traceback.print_exc()
            finally:
                for frame in webview.windows[:]:
                    frame.destroy()
        start=webview.start
        with patch.object(project_space,"local_path",return_value=copy), \
                patch.object(workshop.Bridge,"start",stop), \
                patch.object(workshop.Bridge,"acquire_public",stop), \
                patch.object(workshop.Bridge,"eda_scan",stop), \
                patch.object(deep42,"completion",stop), \
                patch.object(webview,"start",lambda *a,**k:start(run,gui="edgechromium",private_mode=True)):
            workshop.launch()
        if not completed or forbidden:
            raise SystemExit(1)


if __name__=="__main__":
    main()
