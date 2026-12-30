"""Offline Edge checks for motion, focus and the bridge fallback."""
from parity108 import fixture, desktop_page, MOCK, sync_playwright


def walk(browser, mode, fallback=False):
    data=fixture(False)
    if fallback=='partial':
        data['bundle']['js'] += "\nconst originalDesktop=window.shell108.desktop;window.shell108.desktop=()=>{originalDesktop();throw Error('fixture')}"
    elif fallback:
        data["bundle"]=None
    ctx=browser.new_context(offline=True, service_workers='block',
                            viewport=dict(width=1220,height=820),reduced_motion=mode)
    ctx.route('**/*', lambda route: route.abort())
    errors=[]
    try:
        page=ctx.new_page()
        page.set_default_timeout(5000)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.set_content(desktop_page())
        page.evaluate(MOCK,data)
        frame=page.frame_locator('#studio64')
        frame.locator('#url').wait_for()
        assert bool(frame.locator('#url[data-slot=input]').count())!=fallback
        if fallback:
            frame.get_by_role('button',name='偏好设置',exact=True).click()
            page.locator('#settings[open] #vendor46').wait_for()
            assert not errors,errors
            assert page.evaluate("!window.shell108 && !window.commands110 && !window.assistant110 && !window.space110")
            assert page.evaluate("!!document.getElementById('studio64').contentWindow.customElements.get('wa-button')")
            print('PASS fallback',fallback)
            return
        frame.locator('#url').evaluate('el=>el.ownerDocument.defaultView.pending(true)')
        busy=frame.locator('form[aria-busy=true] [type=submit]')
        assert busy.is_disabled() and busy.get_attribute('aria-label')=='正在读取项目'
        assert busy.evaluate("el=>getComputedStyle(el,'::after').content!=='none'")
        frame.locator('#url').evaluate('el=>el.ownerDocument.defaultView.pending(false)')
        frame.locator('.heroControl66').click()
        frame.locator('.hero.open66').wait_for()
        frame.locator('.heroControl66').click()
        frame.locator('.hero.open66').wait_for(state='detached')
        page.evaluate("async()=>{hasDemo=true;await studio64.refresh()}")
        card=frame.locator('#cards .card')
        card.hover()
        page.wait_for_timeout(380)
        offset=card.evaluate('el=>getComputedStyle(el).translate')
        assert ('-4px' in offset)==(mode=='no-preference'),offset
        frame.locator('#palette66').click()
        frame.locator('#still66').check()
        frame.get_by_role('button',name='完成',exact=True).click()
        card.hover()
        assert card.evaluate('el=>getComputedStyle(el).translate')=='none'
        frame.locator('#palette66').click()
        frame.locator('#still66').uncheck()
        frame.get_by_role('button',name='完成',exact=True).click()
        card.click()
        frame.locator('#step101-3[aria-current=step]').wait_for()
        frame.locator('#step101-4').click()
        frame.locator('#step101-4[aria-current=step]').wait_for()
        frame.locator('#step101-3').click()
        frame.locator('#step101-3[aria-current=step]').wait_for()
        frame.locator('#assistant108').click()
        page.locator('#qa[open] #question').wait_for()
        page.wait_for_timeout(350)
        assert page.locator('#qa').evaluate("e=>getComputedStyle(e).animationName")==('slide108' if mode=='no-preference' else 'none')
        page.locator('#qa button[aria-label="关闭对话"]').click()
        assert not errors,errors
        print('PASS motion',mode)
    finally:
        ctx.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            walk(browser,'no-preference')
            walk(browser,'reduce')
            walk(browser,'no-preference',True)
            walk(browser,'no-preference','partial')
        finally:
            browser.close()
