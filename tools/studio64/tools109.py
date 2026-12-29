"""Exercise EDA and project tools against synthetic data. No desktop EDA or device."""
from parity108 import fixture, desktop_page, MOCK, sync_playwright
from src.ui.workshop import Bridge


def walk(browser, classic):
    data=fixture(classic)
    ctx=browser.new_context(offline=True, service_workers='block',
                            viewport=dict(width=1300,height=880),reduced_motion='reduce')
    ctx.route('**/*',lambda route:route.abort())
    errors=[]
    try:
        page=ctx.new_page()
        page.set_default_timeout(4500)
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.set_content(desktop_page())
        page.evaluate(MOCK,data)
        page.evaluate("""scene=>Object.assign(pywebview.api,{
          eda_scan:async()=>({items:[{id:'fixture',title:'离线练习',version:'1'}]}),
          eda_identify:async()=>({target:{title:'离线练习',board:'主板',boards:['主板'],pages:['测试']}}),
          eda_export:async()=>({token:'mock',layers:[],bom:[[],[]],points:[
            {ref:'U1',side:'T',bom:'QFN',x:1,y:2},{ref:'C1',side:'B',bom:'0603',x:3,y:1}]}),
          scene66:async()=>scene
        })&&true""",Bridge.scene66(None))
        frame=page.frame_locator('#studio64')
        ui=frame.locator
        ui('#url').wait_for()
        for _ in range(2):
            frame.get_by_role('button',name='嘉立创 EDA').click()
            page.locator('#edaDlg[open]').wait_for()
            page.wait_for_function("document.getElementById('edaSession').value==='fixture'")
            page.locator('#edaProbe').click()
            page.locator('#edaRun').click()
            page.locator('#edaRefs button').first.wait_for()
            assert page.locator('#pinref').inner_text()=='U1'
            page.locator('#markeda').click()
            assert page.locator('#doneeda').inner_text().startswith('1 / 2')
            page.locator('#sidesel').select_option('B')
            assert page.locator('#pinref').inner_text()=='C1'
            page.locator('#findeda').fill('U1')
            assert page.locator('#markeda').is_disabled()
            page.locator('#findeda').fill('')
            page.locator('#mirror').click()
            assert page.locator('#mirror').inner_text().endswith('开')
            assert bool(page.locator('#edaRefs button[data-slot]').count())!=classic
            page.locator('#edaDlg').get_by_text('返回工作台',exact=True).click()
        page.evaluate("async()=>{hasDemo=true;await studio64.refresh()}")
        ui('#cards .card').click()
        ui('#step101-3[aria-current=step]').wait_for()
        page.evaluate("document.getElementById('plus').click()")
        page.locator('#extra[open]').wait_for()
        page.locator('#notes').fill('模拟本地补充')
        page.locator('#docStep').select_option('1')
        page.locator('#docStep').select_option('3')
        assert page.locator('#notes').input_value()=='模拟本地补充'
        page.locator('#apply').click()
        page.locator('#extra').wait_for(state='hidden')
        page.evaluate("document.getElementById('plus').click()")
        assert page.locator('#notes').input_value()=='模拟本地补充'
        page.locator('#extra').get_by_text('取消',exact=True).click()
        ui('body').evaluate("el=>el.ownerDocument.defaultView.files105('coach')")
        photo=ui('#files105[open] input[type=file]')
        assert bool(photo.get_attribute('data-slot'))!=classic
        ui('#files105 .back105').click()
        ui('#pin').click()
        ui('#ref66').fill('U1')
        ui('#ref66').press('Enter')
        assert 'U1' in ui('#stamp66').inner_text()
        ui('#ref66').fill('missing')
        ui('#ref66').press('Enter')
        assert '未找到' in ui('#info').inner_text()
        assert 'U1' not in ui('#stamp66').inner_text()
        ui('#angle').click()
        assert ui('#scene66').is_hidden() and ui('#svg').is_visible()
        assert '板框' in ui('#notice').inner_text()
        # Second synthetic case has a known rectangular outline in model units.
        ui('body').evaluate('''el=>{
          const app=el.ownerDocument.defaultView
          const state=app.parent.studio64.snapshot()
          const board={...state.board,border:'M0 0 H48 V36 H0 Z',outlineWarning:''}
          app.paint({...state,board,name:'模拟矩形板'})
          app.dock(true)
        }''')
        ui('#angle').click()
        ui('#scene66 canvas').first.wait_for()
        assert bool(ui('#steps66 button[data-slot]').count())!=classic
        ui('#steps66').get_by_text('裸板',exact=True).click()
        ui('#steps66').get_by_text('展开分层',exact=True).click()
        ui('#steps66').get_by_text('合拢图层',exact=True).wait_for()
        ui('#steps66').get_by_text('返回 2D',exact=True).click()
        assert ui('#scene66').is_hidden() and ui('#svg').is_visible()
        result='2D fallback + 3D controls'
        assert not errors,errors
        print('PASS', 'classic' if classic else 'React', 'EDA x2, notes, photo, search,',result)
    finally:
        ctx.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            for classic in (True,False):
                walk(b,classic)
        finally:
            b.close()
