"""Offline Edge with Python workspace calls, disposable SQLite and real Windows protection."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS

from parity108 import Bridge, MOCK, desktop_page, fixture, sync_playwright
from src.ui.project_space import Projects


def exercise(browser,classic,path):
    seed=fixture(classic)
    bridge=object.__new__(Bridge)
    bridge._station=NS(monitor=NS(poll=lambda:dict(running=False)))
    bridge._projects=Projects(path)
    keys=[]
    for index,name in enumerate(['甲','乙']):
        groups=[[dict(name='R1',text='核对型号',source='图纸')],[],[],[],[]]
        bridge.state=dict(seed['data'],title=name,groups=groups,id=index+1,busy=False)
        ui=dict(seq=1,pos=0,stage=0,verified=index,notes=['记录'+name],done=[],guided=True)
        keys.append(bridge._projects.save(bridge,index+1,'',ui))
    ctx=browser.new_context(viewport=dict(width=1260,height=850),offline=True,service_workers='block')
    errors,network=[],[]
    ctx.route('**/*',lambda r:(network.append(r.request.method),r.abort()))
    try:
        page=ctx.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.set_default_timeout(5000)
        page.expose_function('open110',bridge.workspace_open)
        page.expose_function('save110',bridge.workspace_save)
        page.set_content(desktop_page())
        js=page.evaluate
        js(MOCK,seed)
        page.frame_locator('#studio64').locator('#url').wait_for()
        js("""keys=>{
          window.keys110=keys
          document.body.classList.remove('full64')
          document.head.append(Object.assign(document.createElement('style'),{textContent:'#studio64{display:none!important}'}))
          window.reads110=[]
          Object.assign(api,{
            workspace_open:async key=>{reads110.push(key);return await open110(key)},
            workspace_save:save110
          })
        }""",keys)
        assert js("()=>Promise.all([openSpace(keys110[0]),openSpace(keys110[1])])")==[True,False]
        assert js('[reads110.length,data.title,notes[0],verified]')==[1,'甲','记录甲',0]
        js("()=>{goStep(6);goStep(-1);goStep(7)}")
        assert js('[pos,verified]')==[6,0]
        page.locator('#wizard textarea.stepNote').fill('第七步预习')
        # Exact save-on-switch, no debounce wait.
        assert js('()=>openSpace(keys110[1])')
        assert js('[data.title,pos,verified,notes[0]]')==['乙',0,1,'记录乙']
        page.get_by_role('button',name='撤回此步及后续确认',exact=True).click()
        assert js('verified')==0
        js("()=>$('switchMode').click()")
        page.locator('#list input[type=checkbox]').check()
        assert js("checked.has('R1') && !guided")
        assert js('()=>openSpace(keys110[0])')
        assert js('[data.title,notes[0],notes[6],verified,pos,checked.size]')==['甲','记录甲','第七步预习',0,6,0]
        assert js('()=>openSpace(keys110[1])')
        assert js('[guided,verified,checked.size]')==[False,0,1]
        assert page.locator('#list input[type=checkbox]').is_checked()
        assert not js("()=>openSpace('missing')")
        assert js("spaceKey===keys110[1]&&data.title==='乙'&&checked.size===1")
        # A malformed public progress file must not reset the existing project.
        bad=dict(data=seed['data'],stage=0,done=3)
        page.locator('#file').set_input_files(dict(name='bad.json',mimeType='application/json',buffer=json.dumps(bad).encode()))
        page.wait_for_function("()=>$('msg').textContent.includes('当前项目已保留')")
        assert js("spaceKey===keys110[1]&&data.title==='乙'&&checked.has('R1')")
        # Another window commits first. Newer local edits must only save as a copy.
        other=NS(state={'busy':False,'id':1})
        second=Projects(path)
        loaded=second.open(other,keys[1])
        winner=dict(loaded['ui'],seq=loaded['ui']['seq']+1,notes=['获胜的版本'])
        second.save(other,other.state['id'],keys[1],winner)
        assert not js("()=>{dispatch110('note','我的版本',{step:0});return openSpace(keys110[0])}")
        assert js("spaceKey===keys110[1]&&notes[0]==='我的版本'")
        page.locator('#saveNotice101 button').click()
        page.wait_for_function("()=>spaceKey!==keys110[1]&&!$('saveNotice101')")
        copy=js('spaceKey')
        assert copy not in keys
        assert second.open(other,copy)['ui']['notes'][0]=='我的版本'
        assert second.open(other,keys[1])['ui']['notes'][0]=='获胜的版本'
        public=dict(data=seed['data'],pos=6,stage=4,verified=7,notes=[None,'仅笔记'],done=['R1'])
        page.locator('#file').set_input_files(dict(name='ok.json',mimeType='application/json',buffer=json.dumps(public).encode()))
        page.wait_for_function("()=>liveId===null&&pos===6&&notes[1]==='仅笔记'")
        assert js("verified===0&&!data.hasBoard&&!spaceKey&&checked.has('R1')")
        assert not errors and not network,(errors,network)
        assert len(second.listing())==3
    finally:
        ctx.close()


if __name__=='__main__':
    with TemporaryDirectory() as root, sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            for classic in (True,False):
                exercise(browser,classic,Path(root)/f'{classic}.db')
            print('PASS state110: both renderers, Windows-protected SQLite, rapid switch, notes, checklist, withdraw, invalid/valid import, second writer and copy, 0 HTTP')
        finally:
            browser.close()
