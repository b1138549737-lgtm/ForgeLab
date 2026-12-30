"""Run the PCB/assembly controllers with synthetic state and no platform bridge."""
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'src/ui'
DOM = """
<div id="dock"><section id="coach68"></section><div id="markers104"></div>
<div id="scene66" hidden></div><div id="steps66"></div><div id="modelLabel66"></div>
<div id="answer66"></div><div id="reticle66"></div><svg id="svg"><path d="M0 0H48V36H0Z"/></svg></div>
<div id="build96" data-pack="fixture"></div><details id="manual96"><summary>手动步骤</summary></details>
"""
FIXTURE = """
const $=id=>document.getElementById(id)
const esc=str=>String(str??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const btn=(text,cmd,cls='')=>'<button class="'+cls+'" onclick="'+cmd+'">'+esc(text)+'</button>'
const calls=[],toast=text=>calls.push(text)
const m={id:9,pos:5,materials:[],ev:{origin66:'live',fingerprint57:'fixture'}}
const p={ref:'FPC1',side:'顶面',pads:[['1',1],['2',1]],label:'模拟 <FPC>',manual70:'demo'}
const pair=(r,n,x)=>[r,n,1,x,0]
const b={points:[p],border:'M0 0H48V36H0Z',routes72:{
  boost:[{vin:'VCC',out:'+10V',ind:'L1',diode:'D3',ic:'U2',sw:'SW',fb:'FB',high:'R1',low:'R2'}],
  nets:{SW:{ends:[pair('L1','1',3)]},FB:{ends:[pair('R1','1',4)]},GND:{ends:[pair('FPC1','2',0),pair('P1','7',10),pair('C15','2',40)]},
        VCC:{ends:[pair('FPC1','5',1),pair('P1','8',18)]},
        '+10V':{ends:[pair('FPC1','1',2),pair('C15','1',46)]}}
}}
m.points=b.points
let part=null,layer=1,mirror=false,buildState={phase:'就绪',known:true}
const host={
  ask:question=>calls.push(question),
  sheet70:async()=>({domain:'test.invalid',pages:[5],lines:['模拟手册'],status:'模拟'}),
  build96:async(_id,_pack,verb)=>{calls.push(verb);return {...buildState}},
  step67:async()=>({result:JSON.stringify({meshes:[],faces:0,nodes:[['FPC1',[1]]]})})
}
const still66=()=>true, draw=()=>{}
const ForgeScene66=window.ForgeScene66={
  mount:()=>({dispose(){},stage:()=>({count:1,total:1}),explode(){return this.open=!this.open}}),
  real:()=>({dispose(){},snapshot:()=>({skins:true}),reset(){},display71:i=>calls.push(i)})
}
"""

def exercise(browser, bundle):
    ctx = browser.new_context(offline=True, service_workers='block')
    ctx.route('**/*', lambda route: route.abort())
    errors = []
    page = ctx.new_page()
    page.set_default_timeout(3500)
    page.on('pageerror', lambda error: errors.append(str(error)))
    try:
        page.set_content(DOM)
        if bundle:
            page.add_script_tag(content=bundle)
        page.add_script_tag(content=FIXTURE)
        for name in ('board66','model67','coach68','route72','meter73','diagnose74','build96'):
            page.add_script_tag(content=(UI / (name+'.js')).read_text('utf8'))
        assert not errors, errors
        run = page.evaluate
        find = page.locator
        def click(label):
            page.get_by_role('button',name=label,exact=True).click()

        run("() => {coach68={p,guide:direction68(p),desc:'模拟 <说明>',initial:0};coachPage68(0)}")
        assert find('#pins69 button').count() == 2
        assert bool(find('#pins69 button[data-slot]').count()) == bool(bundle)
        click('联网核对手册 · demo')
        page.get_by_text('第 5 页　模拟手册').wait_for()
        click('下一步')
        assert '核对方向' in find('.head68').inner_text()
        run("""() => {
          p.pair70={board:'模拟板',left:{signals:['A','B']},right:{signals:['B','X'],ref:'J1'},
            hits:[2],reverse:true};coachPage68(4)
        }""")
        assert find('.pair70').evaluate('d=>d.open')
        assert '待核' in find('.grid70 button').first.inner_text()
        assert '同名' in find('.grid70 button').last.inner_text()
        assert run("pathStart72('VCC 信号')")
        assert find('#nets72').input_value()=='2'
        find('#nets72').select_option('0')
        assert '输入与储能' in find('.head68').inner_text()
        click('下段 1/4')
        assert '开关节点' in find('.head68').inner_text()
        click('万用表')
        assert find('.photo74 input[type=file]').count()==1
        find('#volts73').fill('OL')
        click('记录读数')
        assert '请填写' in find('#err73').inner_text()
        find('#volts73').fill('3300 mV')
        click('记录读数')
        assert find('#volts73').input_value()==''
        find('#volts73').fill('10')
        click('记录读数')
        assert '两个测点' in find('#coach68').inner_text()
        click('改读数')
        assert find('#volts73').is_visible()
        click('退出')
        click('结束预习')
        run('() => open3D66()')
        click('展开分层')
        assert find('#load67').inner_text()=='从 EDA 加载器件模型'
        click('合拢图层')
        assert find('#explode110').inner_text()=='展开分层'
        click('从 EDA 加载器件模型')
        find('#stepRefs67').wait_for()
        assert find('#stepRefs67 option').count()==2
        click('透视器件')
        page.wait_for_function("document.querySelector('#skin71 button:last-child').getAttribute('aria-pressed')==='true'")
        click('返回 2D')
        assert find('#steps66').is_hidden()
        run('() => build96()')
        click('安装依赖并编译')
        assert run("calls.at(-1)==='retry'")
        run("() => {buildState={phase:'需要处理'};return build96()}")
        click('查看手动步骤')
        assert find('#manual96').evaluate('d=>d.open')
        run("() => {buildState={phase:'完成',known:true,size:0x15ffff};return build96()}")
        assert '只剩 1 字节' in find('#build96').inner_text()
        click('保存编译结果')
        assert run("calls.includes('save')")
        assert not errors, errors
        print('PASS', 'React' if bundle else 'classic', 'coach, manual, pair, routes, meter, STEP, build')
    finally:
        ctx.close()


if __name__=='__main__':
    js=(UI/'frontend107.js').read_text('utf8')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            exercise(browser,None)
            exercise(browser,js)
        finally:
            browser.close()
