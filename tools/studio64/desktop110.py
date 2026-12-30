"""Check the full desktop including the detailed view behind the studio iframe."""
from parity108 import MOCK, fixture, desktop_page, sync_playwright


def exercise(browser, classic):
    ctx=browser.new_context(viewport=dict(width=1240,height=820),offline=True,service_workers='block')
    errors,network,observations=[],[],[]
    ctx.route('**/*',lambda r:(network.append(r.request.method),r.abort()))
    try:
        payload=fixture(classic)
        page=ctx.new_page()
        page.set_default_timeout(4000)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.set_content(desktop_page())
        page.evaluate(MOCK,payload)
        ui=page.frame_locator('#studio64')
        ui.locator('#url').wait_for()
        js,find=page.evaluate,page.locator

        def click(label):
            page.get_by_role('button',name=label,exact=True).click()

        def snapshot(selector):
            assert not errors,errors
            node=find(selector)
            if not classic:
                missing=node.locator('button:not([data-slot]),input:not([data-slot]),textarea:not([data-slot]),select:not([data-slot])')
                assert not missing.count(),(selector,missing.evaluate_all("ns=>ns.map(n=>n.outerHTML.slice(0,100))"))
            observations.append(node.evaluate(r"""n=>[n.textContent.replace(/\s+/g,''),
              [...n.querySelectorAll('button,input,select,textarea')].map(c=>[c.tagName,c.value,c.disabled,c.checked])]"""))

        assert js("!!document.querySelector('#studio64').contentWindow.customElements.get('wa-button')")==classic
        js("async()=>{window.hasDemo=true;await studio64.refresh()}")
        ui.locator('#cards .card').click()
        ui.locator('#step101-3[aria-current=step]').wait_for()
        assert not errors,errors
        js("""()=>{
          document.body.classList.remove('full64')
          $('studio64').hidden=true
          document.head.append(Object.assign(document.createElement('style'),{textContent:'#studio64{display:none!important}'}))
          window.calls=[]
          Object.assign(api,{
            video48:async(id,op,arg)=>{
              calls.push(op)
              return op==='open'?{timeline:{rows:[{start:1,end:4,text:'焊接定位'},{start:8,end:10,text:'烧路核对'}],
                length:10,count:2,source:'测试字幕'},tag:'mock'}:{}
            },
            flash_local:async()=>({title:'模拟诊断',step:'暂停复查',kind:'test',question:['端口可见吗','核对型号','检查连接']}),
            locate_design:async()=>{calls.push('design');return '定位完成'},
            export_board:async(id,name)=>{calls.push(name);return '模拟已导出'},
            local_boards86:async()=>({items:[{title:'练习',active:'A',boards:['A','B'],key:'local'}]}),
            acquire_public:async(token,key)=>key?{label:'本地读取完成',text:'已选副本'}:{error:'需本人核对'},
            forget_photo:async()=>{}
          })
          liveId=data.id
          data.groups=[
            [{name:'U1 <芯片>',text:'测试 & BOM',source:'本机',bom:[['主控','T1','3V','QFN','C1',1,'U1','待核']],inventory:['备件'],design:true,package:'board.zip'}],
            [{name:'读图',text:'核对板号',source:'说明',links:[[0,0]],tableName:'U1 <芯片>'}],
            [{name:'试装',text:'模拟',source:'照片',hold:true,visual:'P1'}],[],[]]
          data.coverage={total:2,sent:0,images:1,failed:['缺少资料'],boards:[]}
          data.logs=['模拟来源']
          pictures={P1:'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='}
          stage=0;guided=false;render()
        }""")
        snapshot('#nav')
        snapshot('#list')
        snapshot('#sourceReport')
        assert '<芯片>' in find('#list').inner_text()
        find('#list input').check()
        assert find('#counter').inner_text()=='1 / 3'
        click('定位原页设计入口 ↗')
        click('保存 board.zip 原包')
        assert js("calls.join()")=='design,board.zip'
        find('.bomwrap button').click()
        snapshot('#list')
        find('.matches button').click()
        assert find('.bomwrap tr.located').count()==1 and find('#list input').is_checked()
        find('#nav button').nth(2).click()
        snapshot('#journey')
        find('#journey .photos button').click()
        find('#photozoom[open]').wait_for()
        page.keyboard.press('Escape')
        find('#evidence').click()
        assert '模拟来源' in find('#logs').inner_text()
        js("() => {stage=0;render();$('videoEntry48').click()}")
        find('#watch48[open]').wait_for()
        snapshot('#watch48')
        find('#local48').click()
        find('#hits48').wait_for()
        find('#watch48 input[placeholder^=按字幕]').fill('烧录')
        click('筛选')
        assert find('#hits48 option').count()==1
        click('加入选中字幕')
        assert '烧路核对' in find('#watch48 textarea').input_value(), (find('#watch48').inner_text(),find('#watch48 textarea').input_value(),errors)
        page.keyboard.press('Escape')
        js("""()=>{window.testFw={entries:[{name:'app.bin',chip:'ESP32-C3'}],components:[],warnings:[],tools:[],
          boards:[{board:'练习板',chips:['ESP32-C3'],candidates:['app.bin'],status:'核对'}],packages:[],
          shots:[{id:'X',settings:['练习'],files:['app.bin → 0x1000']}]}
          const host=el('div','');host.id='flashSample';document.body.append(host)
          flashCoach(host,testFw,globalThis.commands110?.action||((name,fn,cls)=>{const b=el('button',name,cls);b.onclick=fn;return b}))
        }""")
        snapshot('#flashSample')
        find('#flashCoach select').select_option('ESP32-S3')
        assert '不一致' in find('#flashCoach .fcResult').first.inner_text()
        find('#flashCoach select').select_option('ESP32-C3')
        find('#flashCoach input[type=checkbox]').check()
        click('3 参数')
        address=find('#flashCoach input[type=text]')
        address.fill('0x1010')
        assert '不一致' in find('#flashCoach').inner_text()
        address.fill('0x1000')
        assert '与图一致' in find('#flashCoach').inner_text()
        snapshot('#flashSample')
        click('4 结果')
        click('打开报错排查')
        find('#flashCoach textarea').fill('模拟报错')
        click('本地分析')
        page.get_by_text('端口可见吗',exact=True).wait_for()
        click('否')
        assert '检查连接' in find('#flashCoach').inner_text()
        js("""async()=>{await preview(false,{text:'示例',images:pictures,token:'token',flash:['P1'],noBoard:true})}""")
        snapshot('#photos')
        assert find('#photos input').is_disabled()
        find('#readOpened').click()
        find('#localResult86 button').wait_for()
        snapshot('#localResult86')
        find('#localResult86 button').click()
        find('#captureState button').wait_for()
        assert find('#excerpt').input_value()=='已选副本'
        find('#backpage').click()
        js("()=>{guided=true;render()}")
        assert find('#wizard .rail button').count()==8
        find('#wizard .fold63').evaluate("e=>e.click()")
        assert find('#wizard .fold63').get_attribute('aria-expanded')=='false'
        find('#wizard .fold63').evaluate("e=>e.click()")
        assert find('#wizard .fold63').get_attribute('aria-expanded')=='true'
        assert not errors and not network,(errors,network)
        return observations
    finally:
        ctx.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            before,after=exercise(b,True),exercise(b,False)
            assert len(before)==len(after)>0
            for i,(a,c) in enumerate(zip(before,after)):
                assert a==c,(i,a,c)
            print('PASS desktop110',len(before),'states in each renderer, checklist, cross-links, sources, flash, video, 0 HTTP')
        finally:
            b.close()
