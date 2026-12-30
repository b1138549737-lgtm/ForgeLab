"""Exercise project_space with synthetic records, geometry and in-memory responses."""
from pathlib import Path

from playwright.sync_api import sync_playwright


UI = Path(__file__).resolve().parents[2] / 'src/ui'
DOM = """
<button id="spaceNew"></button><button id="spaceSave"></button>
<button id="spaceListBtn"></button><button id="spaceDismiss"></button>
<input id="url" value="https://oshwhub.com/demo/board">
<dialog id="spaceDialog"><section id="spaceList"></section></dialog>
<div id="spaceStatus"></div><section id="host"></section>
"""
FIXTURE = """
const $=id=>document.getElementById(id), host=$('host')
const el=(tag,t='',c='')=>{const n=document.createElement(tag);n.textContent=t;n.className=c;return n}
const liveButton110=node=>node.tagName==='BUTTON'?node:node.querySelector('button')
const btn=globalThis.commands110?.action||((label,fn,style)=>{const b=el('button',label,style);b.onclick=fn;return b})
const rec={key:'R1',title:'<模拟 & 记录>',url:$('url').value,pos:0,verified:0,date:'今天'}
const route=['了解项目','工程核对','PCB 打样','元件采购','焊接装配','固件烧录','通电验收'].map(t=>[t]),calls=[]
let notes=[],checked=new Set(),guided=true,stage=0
let active=false,switching=false,liveId=null,pos=0,verified=0,secret='',data={},saved={},later
const wizard=()=>calls.push('wizard')
const api={
 workspace_list:async()=>({items:[rec,{...rec,key:'R2'}]}),
 product_cards:async()=>[],
 deep42:async(id,v,preview)=>{calls.push(['guide',preview]);return preview?{steps:[]}:{preview:'<本轮提示> & X'}},
 photo_preview:async()=>'data:image/gif;base64,R0lGODlhAQABAAAAACw=',
 forget_photo:async()=>calls.push('cancel'),
 review38:async()=>{calls.push('review');return {observation:'模拟结果',signal:'unclear'}}
}
const mesh=[[0,0,0,5,0,0,5,5,1]]
const models=['底座','支架'].map(name=>({name,mesh,size:[5,5,1],unit:'mm'}))
const kit={boards:[],holds:[],materials:[],lines:[
 {parts:['B R1'],model:'电阻 <1>',qty:4,usage:{need:'功能',features:['背光'],sources:[]}},
 {parts:['B U1'],model:'驱动',qty:1,check:true}
]}
const moduleProfile={base:'A',options:[{id:'B',name:'背光'},{id:'C',name:'旋钮',needs:'B'}],
 boards:{A:{id:'A',title:'底板',rows:[['电阻','贴片','1K','0603','C123',2,'R1 R2']]},
 B:{id:'B',title:'灯板'},C:{id:'C',title:'旋钮板'}}}
"""


def walk(browser, bundle):
    ctx = browser.new_context(offline=True, service_workers='block', viewport=dict(width=1120,height=860))
    ctx.route('**/*', lambda route: route.abort())
    errors = []
    snapshots = []
    try:
        page = ctx.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.set_default_timeout(3000)
        page.set_content(DOM)
        if bundle:
            page.add_script_tag(content=bundle)
        page.add_script_tag(content=FIXTURE)
        page.add_script_tag(content=(UI / 'progress110.js').read_text('utf8'))
        page.add_script_tag(content=(UI / 'project_space.js').read_text('utf8'))
        run = page.evaluate
        find = page.locator
        label = page.get_by_label

        def click(name):
            page.get_by_role('button', name=name, exact=True).click()

        def snapshot(selector='#host'):
            node = find(selector)
            assert not errors, errors
            assert node.locator('input,button,select,textarea').count()
            if bundle:
                # Parent-provided command buttons are tested with the production bundle.
                assert run('!!window.commands110')
                assert not node.locator(':is(input,select,textarea,button):not([data-slot])').count(), selector
            else:
                assert not node.locator('[data-slot]').count(), selector
            snapshots.append(node.evaluate("""el=>[
              el.textContent.replace(/\\s/g,''),
              [...el.querySelectorAll('input,button,select,textarea')].map(n=>[
                n.type,n.value,n.disabled,n.checked,n.readOnly,n.getAttribute('aria-pressed')
              ])
            ]"""))

        assert run('!!spaceUI') == bool(bundle)
        run("saveNotice101('模拟冲突','concurrent')")
        snapshot('#saveNotice101')
        run("saveNotice101('模拟故障')")
        click('重试保存')
        run("saveNotice101('')")
        run("listSpaces()")
        assert find('.spaceRow').count() == 2
        snapshot('#spaceDialog')
        page.keyboard.press('Escape')
        run("window.result=undefined;void resume38().then(r=>window.result=r)")
        find('#resume38[open]').wait_for()
        snapshot('#resume38')
        click('重新读取图文与附件')
        page.wait_for_function('window.result===false')
        run("drawShopping(host,btn,kit)")
        snapshot()
        assert label('电阻 <1>用量').is_editable() is False
        label('电阻 <1>已有').fill('2')
        assert '购 2' in find('.buyLine').first.inner_text()
        click('仅基础')
        assert label('电阻 <1> 采购状态').is_disabled()
        label('筛选物料').select_option('功能已关闭')
        assert find('.buyLine:visible').count() == 1
        click('全部功能')
        label('筛选物料').select_option('全部物料')
        label('驱动 采购状态').select_option('需购买')
        assert '3 件' in find('.shopping > strong').inner_text()
        snapshot()
        run("host.replaceChildren();data={moduleProfile};modulesUI(host,btn)")
        find('[data-module=C]').check()
        assert run("modulePlan().ids.join(',')") == 'A,B,C'
        run("host.replaceChildren();modulesUI(host,btn)")
        label('改键软件').select_option('via')
        assert run("cart.moduleChoice.branch") == 'via'
        snapshot()
        run("host.replaceChildren();pos=3;modulesUI(host,btn)")
        find('#module29 input').first.check()
        assert run('Object.values(cart.moduleSeen)[0]')
        run("host.replaceChildren();pos=4;modulesUI(host,btn)")
        find('#module29 input').first.check()
        assert run('cart.moduleChecks.A')
        run("""host.replaceChildren();pos=0;data={autoModules:{items:[
          {tag:'A',name:'主板',kind:'base',label:'A',needs:[]},
          {tag:'B',name:'扩展',kind:'option',label:'B',needs:['A']}]}}
          cart.want30=['B'];autoUI(host,btn)""")
        assert find('[data-tag=A]').is_disabled()
        find('#auto30 input[type=number]').last.fill('3')
        snapshot()
        run("host.replaceChildren();mesh33(host,models,{key:'K',set:s=>saved=s},btn)")
        click('下一件')
        assert run('saved.i===1&&saved.seen.length===2')
        label('结构零件').select_option('0')
        assert run('saved.i===0')
        snapshot()
        run("host.replaceChildren();calc34(host,JSON.stringify({defaults:{points:3}}))")
        points = find('.c34-control[name=points]')
        assert points.input_value() == '3'
        points.fill('-1')
        assert points.get_attribute('aria-invalid') == 'true'
        points.fill('4')
        find('[name=thread]').select_option(index=1)
        find('[name=screwsPerPoint]').fill('2')
        assert '螺钉 8 颗' in find('.c34-live').inner_text()
        snapshot()
        click('清空重填')
        assert points.input_value() == ''
        run("window.demo=view35(host,{parts:models})")
        click('下一件 ›')
        assert run('demo.state.step===1')
        click('爆炸图')
        assert run('demo.state.exploded')
        snapshot()
        click('退出爆炸图')
        click('↻ 重播')
        assert run('demo.state.step===0&&!demo.state.exploded')
        run("demo.destroy()")
        run("""guide36(host,{parts:[{ref:'U1',label:'主控'}],
          poses:[{angle:90,hits:[{ref:'U1',point:[1,2,3]},{ref:'U2'}]}],
          steps:[{title:'检查一'},{title:'检查二'}]})""")
        click('90°')
        assert '(1.00, 2.00, 3.00)' in find('.g36-coord').inner_text()
        find('.g36-hit').last.click()
        assert 'U2' in find('.g36-coord').inner_text()
        click('下一步 →')
        assert find('.g36-step-title').inner_text() == '检查二'
        snapshot()
        click('0°')
        assert not find('.g36-hit').count()
        run("""host.className='';panel37(host,{rows:[{ref:'H2',model:7,limit:7.3}],steps:[{title:'实测'}]})""")
        label('H2 实测高度 mm').fill('7.5')
        assert find('.p37 .row').first.get_attribute('data-state') == 'danger'
        find('.p37 [type=checkbox]').check()
        snapshot()
        run("""feedback38(host,{},s=>{saved=structuredClone(s)},()=>new Promise(r=>{later=r}))""")
        label('H2（mm）').fill('8')
        assert find('.fb38-badge').inner_text() == '暂停'
        click('分析照片')
        click('清空')
        run("later({observation:'迟到结果',signal:'blocked'})")
        assert find('.fb38-badge').inner_text() == '仅模型'
        assert not find('.fb38-item').count()
        click('局部对齐')
        snapshot()
        run("spaceUI?.unmount110(host);host.replaceChildren();secret='mock';show38(host,{})")
        click('分析照片')
        click('取消')
        page.wait_for_function("calls.includes('cancel')")
        assert not run("calls.includes('review')")
        click('分析照片')
        click('确认发送给 OpenCode Go（DeepSeek）')
        find('.fb38-item').wait_for()
        assert run("calls.filter(x=>x==='review').length") == 1
        click('移除')
        assert not find('.fb38-item').count()
        run("focus39(host,{steps:[{title:'准备'},{title:'核对'}],verified:1},v=>calls.push(v))")
        assert not errors, errors
        click('下一步')
        click('回到待办')
        assert run("calls.slice(-2).join(',')") == 'next,resume'
        snapshot()
        run("table40(host,[{label:'电阻',refs:['R1','R2']},{label:'电容',refs:['C1']}])")
        label('搜索采购清单').fill('r2')
        assert find('.t40 tbody tr').count() == 1
        snapshot()
        label('搜索采购清单').fill('missing')
        assert find('.t40 .empty').inner_text() == '没有匹配项'
        run("spaceUI?.unmount110(host);host.replaceChildren();pos=0;cart.variant40='M412';deep42(host,btn,{selected:'M412',web:true,tags:[]})")
        click('预览并生成七步建议')
        assert find('#deepPreview textarea').input_value() == '<本轮提示> & X'
        click('取消')
        page.wait_for_function("window.deepBusy===false")
        assert run("calls.filter(x=>x[0]==='guide').length") == 1
        click('预览并生成七步建议')
        click('确认发送')
        page.wait_for_function("window.deepBusy===false")
        assert run("calls.filter(x=>x[0]==='guide').at(-1)[1]") == '<本轮提示> & X'
        assert not errors, errors
        return snapshots
    finally:
        ctx.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True, chromium_sandbox=True)
        try:
            baseline = walk(browser,None)
            views = walk(browser,(UI / 'frontend107.js').read_text('utf8'))
            assert len(views) == len(baseline)
            for i, (old,new) in enumerate(zip(baseline,views)):
                assert old == new, (i,old,new)
            print('PASS space110: purchase, snapshots, modules, 3D, measurements, feedback, dialogs,',
                  len(views), 'states, both renderers')
        finally:
            browser.close()
