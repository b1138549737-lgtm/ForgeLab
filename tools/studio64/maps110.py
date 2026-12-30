"""Exercise the placement, board, project and photo views with local fixtures.

No EDA, model, billable endpoint, device or project files are accessed.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright


UI = Path(__file__).resolve().parents[2] / 'src/ui'


def asset(name):
    return (UI / name).read_text('utf8')


FIXTURES = r"""
const points=[
  {ref:'U1',side:'T',bom:'<型号 A>',x:0,y:0,index:0,stage:2,pads:[['1',1,0,0,'RECT',2,3,0]]},
  {ref:'C1',side:'T',bom:'0603',x:2,y:1,index:1,stage:1,pads:[['1',1,4,8,'RECT',2,3,0]]},
  {ref:'SW1',side:'B',bom:'轻触开关',x:8,y:1,index:2,stage:3,pads:[['2',2,8,1,'RECT',2,3,0]]}
]
const base={points,layers:{},border:'M-10 -10H40V40H-10Z'}
const boards=[
  {...base,name:'主板',lines:[
    {refs:['U1','C1'],qty:2,model:'A',spec:'测试',pkg:'QFN'},
    {refs:['SW1','TP3'],qty:2,model:'B'},
    {refs:['X1'],qty:3}
  ]},
  {...base,name:'副板',qty:3,lines:[{refs:['SW1'],qty:1,model:'C'}]},
]
const makePart=(x,y,layer)=>({xy:[x,y],layer,pins:{1:'GND',2:'VCC'},
  sch:{page:'1',model:'<模拟型号>',nets:{1:'GND',2:'3V3'}},conflicts:['2']})
const mapBoard={pcb:'PCB-A',board:'主板',passBoard:true,
  tracks:[[-10,0,10,0,1,'GND']],edges:[[[-10,-10],[10,-10],[10,10],[-10,10]]],
  parts:{SW6:makePart(0,0,1),SW1:makePart(8,1,2),USB1:makePart(-8,-1,2),U4:makePart(3,4,1)},
  topics:[{title:'按键',refs:['SW6','SW1'],nets:['VCC'],proof:'按键依据',limit:'不能确认板版'},
          {title:'接口',refs:['USB1'],nets:['GND'],proof:'接口依据',limit:'接口待确认'}]}
const project={url:'fixture',digest:'demo',selected:0,boards:[mapBoard,
  {...mapBoard,pcb:'PCB-B',board:'副板',passBoard:false,topics:[]}]}
const canvas=document.createElement('canvas')
canvas.width=240;canvas.height=180
const image=canvas.toDataURL()
const result={anchors:[[.1,.1],[.9,.1],[.1,.9],[.9,.9]],method:'模拟四点',sideHint:true,
  side:{SW6:[.1,.3],USB1:[.5,.9]},positions:{U4:[.5,.5]},
  pose:{paths:{SW6:[[.1,.3],[.2,.3],[.3,.3]]},spread:{SW6:3},tilt:2,errorPx:1}}
const examples={
  sI1:{label:'按键照',image,result},
  sI3:{label:'遮挡照',image,result:{...result,sideHint:false}},
  s250:{label:'视频帧',image,at:250,result},
  panel:{label:'屏幕照',image,detail:{panel:[[.4,.5]]}},
  slow:{label:'延迟样例'}
}
window.samples53={digest:'demo',examples,audit:true}
let pos=5,liveId=1,cart={story49:{tag:'demo',series51:{tag:'demo',cards:['1']}}},data={url:'fixture'}
let consent=false, calls=[],saved=0,release
const spaceChanged=()=>saved++
window.confirm=()=>consent
const api={
  import52:async()=>project,
  review52:async(id,b,series,preview)=>{
    calls.push(['review',preview])
    return preview?{review:{fel:'模拟按键',firmware:'模拟程序',verify:'模拟验收'},tokens:12}:{preview:'模拟 <待发送> 摘要'}
  },
  photo53:async(id,op,arg)=>{
    calls.push([op,arg])
    if(op==='manual'||op==='analyze')return result
    if(op==='track')return {image,result}
    return {image,ticket:'fixture'}
  },
  best54:async()=>{calls.push(['best']);return {frames:20,found:[{at:99,result}]}},
  sample53:()=>new Promise(resolve=>{release=resolve})
}
"""


def exercise(browser, bundle=None):
    ctx = browser.new_context(offline=True, service_workers='block', viewport=dict(width=1300, height=920))
    ctx.route('**/*', lambda route: route.abort())
    try:
        errors = []
        page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: errors.append('network') if r.url.startswith(('http:', 'https:')) else None)
        page.set_content('<style>' + asset('fusion52.css') + asset('photo53.css') + '</style>' +
                         '<dialog id="edaDlg" style="width:95vw;height:90vh">' +
                         asset('placement.html') + asset('pcb_view.html') + '</dialog><div id="project"></div>')
        if bundle:
            page.add_script_tag(content=bundle)
        for script in (FIXTURES, asset('fusion52.js'), asset('photo53.js')):
            page.add_script_tag(content=script)
        run, find = page.evaluate, page.locator

        def click(label):
            page.get_by_role('button', name=label, exact=True).click()

        def check_controls(selector):
            fields = find(selector)
            assert fields.count(), selector
            assert all(bool(value) == bool(bundle) for value in fields.evaluate_all(
                'list => list.map(e=>e.dataset.slot)')), selector

        run("() => {edaDlg.showModal();loadBoards([...boards,{name:'空板',points:[]}])}")
        check_controls('#edaRefs button')
        find('#edaRefs button').nth(1).click()
        assert find('#pinref').inner_text() == 'C1'
        find('#markeda').click()
        find('#nexteda').click()
        assert find('#pinref').inner_text() == 'U1'
        assert '✓ C1' in find('#edaRefs').inner_text()
        find('#boardsel').select_option('1')
        assert '✓' not in find('#edaRefs').inner_text()
        find('#boardsel').select_option('2')
        assert find('#markeda').is_disabled() and not find('#edaRefs button').count()
        find('#boardsel').select_option('0')
        assert '✓ C1' in find('#edaRefs').inner_text()
        find('#sidesel').select_option('B')
        assert find('#pinref').inner_text() == 'SW1'

        run('() => forgePCB(boards)')
        check_controls('#flist button, #frows button, #frows input, #fqty input')
        assert find('#ftotal').inner_text().startswith('按物料行计算 5 个 · 另有 5 个')
        assert find('#frows').get_by_text('X1', exact=True).is_disabled()
        find('#fqty input').first.fill('2')
        find('#fqty input').first.press('Tab')
        assert find('#ftotal').inner_text().startswith('按物料行计算 10 个 · 另有 10 个')
        find('#frows input').nth(1).uncheck()
        assert find('#ftotal').inner_text().startswith('按物料行计算 14 个 · 另有 6 个')
        find('#frows tr').last.locator('button').click()
        assert find('#fboard').input_value() == '1' and find('#fref').inner_text() == 'SW1'
        assert find('#frows tr.active').count() == 1
        assert find('#fqty input').first.input_value() == '2'
        find('#fcheck').click()
        assert run('pcbChecks()') == ['1-SW1']
        find('#ffind').fill('0603')
        assert find('#flist').inner_text() == 'C1'
        find('#flist button').click()
        assert find('#fref').inner_text() == 'C1'
        run("() => focusFunction('<电源>', ['U1','SW1'], '示意', [['U1','1'],['SW1','2']])")
        check_controls('#fgroup21 button')
        assert 'U1.1' in find('#fpathStatus').inner_text()
        click('SW1 · 背')
        assert 'SW1.2' in find('#fpathStatus').inner_text()
        click('清除分组')
        assert not find('#fgroup21 button').count()
        run("() => {forgePCB(boards);focusFunction('重开', ['C1'], '说明')}")
        assert find('#fqty input').first.input_value() == '1'
        assert find('#frows input').nth(1).is_checked()
        click('返回功能讲解')
        assert not find('#edaDlg').is_visible()

        run("() => mount52(document.getElementById('project'))")
        click('导入专业版 .epro2 定位器件')
        find('.photo53 .anchor53').first.wait_for()
        check_controls('#project button, #project select, #project input')
        assert find('.side52 b').inner_text().startswith('SW6')
        assert find('.side52 tr.diff52').count() == 1
        assert '<模拟型号>' in find('.side52').inner_text()
        click('接口')
        assert find('.side52 select').input_value() == 'USB1'
        click('翻到背面')
        find('.main52 canvas').click()
        assert find('.side52 select').input_value() == 'SW6'
        click('回到顶面')
        find('.map52 > div:last-child select').select_option('boe')
        assert run("project.screen==='boe' && saved>=2")
        assert '0.6 / boe' in find('.map52').inner_text()
        find('.head52 select').select_option('1')
        assert find('.photo53').count() == 0 and find('.tabs52 button').count() == 0
        find('.head52 select').select_option('0')
        assert find('.photo53').count() == 1 and run("project.screen===''")
        click('预览本版联合复核 · DeepSeek 官方')
        check_controls('.preview51 textarea, .preview51 button')
        assert find('.preview51 textarea').input_value() == '模拟 <待发送> 摘要'
        click('取消')
        assert run('calls') == [['review', '']]
        click('预览本版联合复核 · DeepSeek 官方')
        click('确认发送')
        find('.ai52').wait_for()
        assert '模拟按键' in find('.ai52').inner_text()
        assert run('calls') == [['review', ''], ['review', ''], ['review', '模拟 <待发送> 摘要']]

        click('找按键 · 作者照')
        click('6 mm')
        assert find('.view53 .target53').evaluate('e=>e.style.left') == '30%'
        find('.view53 img').click()
        check_controls('.zoom53 button')
        assert find('.zoom53 .anchor53').count() == 4
        click('关闭')
        click('主控')
        assert find('.view53 .inside53').count() == 1
        click('在 PCB 上查看 U4')
        assert find('.side52 select').input_value() == 'U4'
        click('位置对不上')
        assert '先停下操作' in find('.photo53').inner_text()
        click('与我的实物一致')
        assert '盖板遮挡' in find('.photo53').inner_text()
        click('斜视对照 · 作者照')
        assert not find('.view53 .target53').count()
        assert '遮挡' in find('.msg53').inner_text()
        click('看屏幕 · 整片筛选')
        assert '液晶屏' in find('.info53').inner_text()
        find('.photo53 select').select_option('slow')
        click('找接口 · 旧参考帧')
        run("() => release(image)")
        assert find('.info53 h3').inner_text().startswith('USB1')
        click('本地追踪下一秒')
        assert '追踪至 251 秒' in find('.photo53').inner_text()
        click('导入本机正面照')
        assert '仅本次显示' in find('.photo53').inner_text()
        click('本机手动标四角')
        for x,y in ((24,18), (216,18), (24,162), (216,162)):
            find('.view53 img').click(position=dict(x=x, y=y))
        assert run("calls.at(-1)[0]==='manual' && calls.at(-1)[1].points.length===4")
        assert find('.view53 .anchor53').count() == 4
        find('input[title="视频秒数"]').fill('13')
        click('取视频帧')
        assert run("calls.at(-1)[0]==='video' && calls.at(-1)[1].at===13")
        click('AI 自动对齐')
        click('为当前视频选帧')
        assert run("!calls.some(([op])=>['analyze','best'].includes(op))")
        run("() => {consent=true}")
        click('AI 自动对齐')
        click('为当前视频选帧')
        assert run("calls.slice(-2).map(c=>c[0])") == ['analyze', 'best']
        assert '本次筛选 · 99 秒' in find('.photo53 select').text_content()
        find('.photo53 select').select_option(label='本次筛选 · 99 秒')
        assert run("calls.at(-1)[1].at===99")
        click('重新选择 .epro2')
        assert find('.photo53').count() == 1 and find('.map52 canvas').count() == 1
        assert not errors, errors
        print('PASS', 'React' if bundle else 'classic', 'placement, board, BOM, map, preview, photos, late result')
    finally:
        ctx.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True, chromium_sandbox=True)
        try:
            exercise(browser)
            exercise(browser, asset('frontend107.js'))
        finally:
            browser.close()
