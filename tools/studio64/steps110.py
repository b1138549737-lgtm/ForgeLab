"""Differential walkthrough of alternate step bodies. No attached devices or real files."""
from parity108 import MOCK, fixture, desktop_page, sync_playwright, SNAP

CASES = [
    ('source',0,dict(author101=dict(intro='研发 <em>文本</em> & 数据',features=['前面板'],versions=['A','B'],
              version=['A & B'],tools=['PlatformIO']),metrics=dict(chars=1280,links=4,partial=True),
              lesson=dict(steps=[dict(local=True),dict(local=False,corrected82='新版')]))),
    ('no board',1,dict(board=None,ev=None,points=[],materials=[])),
    ('no gerber',2,dict(board=None,boards=[],fab88={})),
    ('no parts',3,dict(ev=None,board=None,lines=[],kit=None,purchase79=None)),
    ('no pads',4,dict(board=None,points=[])),
    ('conflict',5,dict(fit101=dict(level='conflict',message='芯片目标冲突'),files=[dict(name='app.bin')])),
    ('two binaries',5,dict(files=[dict(name='a.bin'),dict(name='b.bin')])),
    ('bootloader',5,dict(files=[dict(name='bootloader.bin')])),
    ('two configs',5,dict(files=[dict(name='a/platformio.ini'),dict(name='b/platformio.ini')])),
    ('single config',5,dict(files=[dict(name='p/platformio.ini',env95=['esp32s3']),dict(name='p/src/main.cpp')])),
    ('incomplete source',5,dict(files=[dict(name='src/main.cpp')],previousNotes101='旧板记录')),
    ('no firmware',5,dict(routes97=['skip'],ev=None,files=[],files84={},fit101={},clues95=[])),
    ('failed',6,dict(checks88={'0':'异常','1':'正常','2':'正常'},author101=dict(checks=['检查灯光'],features=['指示灯']))),
    ('untested',6,dict(checks88={})),
    ('not applicable',6,dict(checks88={str(n):'不适用' for n in range(4)})),
    ('tasks',0,dict(branches84=[dict(board='B',key='mock',done=['备料'],note='备注 "草稿"')],
        labels84=['备料','装配'],plan83=dict(branch='B',step=1,title='核对',action='找资料',gaps=['型号'],
        fact='资料摘录',citation='引文',next='复查',tasks=[dict(board='B',checks=['读图'])]))),
]


def walk(browser, classic):
    payload=fixture(classic)
    ctx=browser.new_context(offline=True,service_workers='block',reduced_motion='reduce',
                            viewport=dict(width=1250,height=800))
    ctx.route('**/*',lambda route:route.abort())
    errors=[]
    try:
        p=ctx.new_page()
        p.set_default_timeout(4500)
        p.on('pageerror',lambda error: errors.append(str(error)))
        p.set_content(desktop_page())
        p.evaluate(MOCK,payload)
        ui=p.frame_locator('#studio64').locator
        ui('#url').wait_for()
        p.evaluate('async()=>{window.hasDemo=true;await studio64.refresh()}')
        ui('#cards .card').click()
        ui('#step101-3[aria-current=step]').wait_for()
        if not classic:
            # New mode must not call the classic string renderers, even indirectly.
            ui('body').evaluate("""el=>{
              const app=el.ownerDocument.defaultView
              for(const key of ['step88','flash88','boardPanel66','sourceBom87','tasks84','planPanel83','accept88'])
                app[key]=()=>{throw new Error('classic renderer '+key)}
            }""")
        results={}
        for name,step,props in CASES:
            ui('body').evaluate("""(el,[step,props])=>{
              const app=el.ownerDocument.defaultView
              app.paint({...app.parent.studio64.snapshot(), pos:step,verified:step,
                fit101:{},routes97:[],files:[],esp:false,...props})
            }""",[step,props])
            content=ui('#content')
            if name in ('conflict','failed','untested','not applicable'):
                ui('#check64').check()
                assert ui('#advance').evaluate('el=>el.disabled'),name
                assert ui('#lock').inner_text().strip(),name
            if name=='source':
                assert ui('.quote101 em').count()==0
                assert '<em>文本</em>' in ui('.quote101').inner_text()
            if name=='tasks':
                assert ui('.memo84').input_value()=='备注 "草稿"'
            if not classic:
                missing=content.locator('button:not([data-slot]),textarea:not([data-slot]),input:not([data-slot]),select:not([data-slot])')
                assert not missing.count(),(name,missing.first.evaluate('e=>e.outerHTML'))
                assert not content.locator('[onclick],[oninput],[onchange]').count(),name
            # Include the collapsed evidence, material and plan panels as well.
            results[name]=content.evaluate(r"""el=>({
                text:el.textContent.replace(/\s+/g,''),
                controls:[...el.querySelectorAll('input,textarea,button,wa-button,select')].map(e=>
                  [e.id,e.getAttribute('aria-label'),!!e.disabled,!!e.checked,e.placeholder||''])
            })""")
            assert not errors,(name,errors)
        return results
    finally:
        ctx.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            original=walk(browser,True)
            current=walk(browser,False)
            for key in original:
                for field,expected in original[key].items():
                    actual=current[key][field]
                    if actual!=expected:
                        i=next((i for i,(a,b) in enumerate(zip(expected,actual)) if a!=b),min(len(actual),len(expected)))
                        raise AssertionError((key,field,i,expected[i:i+30],actual[i:i+30]))
            print('PASS', len(CASES),'alternate states including closed panels')
        finally:
            browser.close()
