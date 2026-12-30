"""Offline multi-board regression using only synthetic boards, sessions and clipboard."""
from copy import deepcopy
import sys

from parity108 import fixture, desktop_page, MOCK, sync_playwright


def board(name, key):
    # Synthetic model from the workflow101 cases, with renderable pads and layers.
    return dict(
        board66=name, origin66='live', fingerprint57=key, head=name,
        groups61=[
            dict(group=1, label='ABCD123 100nF C0603 C1234', model101='ABCD123',
                 valid=True, qty=1, refs=['C1']),
            dict(group=2, label='型号待核', model101='', qty=1, refs=['R8'],
                 valid=False, reason101='缺少型号', hold101=True),
        ],
        links57=[dict(ref=ref, side='顶面', label=ref, xy=[x, 5], matched=0)
                 for ref, x in (('C1', 8), ('R8', 20))],
        view59=dict(border='M0 0H30V20H0Z', pads={'C1': [[8, 5]], 'R8': [[20, 10]]},
                    layers={}), lines=[], issues=[], checks=[])


def walk(browser, classic):
    payload = fixture(classic)
    main = board('主板 & A', 'fixture-main')
    aux = board('副板 B', 'fixture-aux')
    payload['ui']['cart'].update(material46=dict(evidence=main), bank66=[aux])
    context = browser.new_context(offline=True, viewport=dict(width=1420, height=920),
                                  service_workers='block', reduced_motion='reduce')
    context.route('**/*', lambda route: route.abort())
    page = context.new_page()
    page.set_default_timeout(4500)
    errors, requests = [], []
    page.on('pageerror', lambda error: errors.append(error.stack[:400]))
    page.on('request', lambda r: requests.append(r.resource_type)
            if r.url.startswith(('http:', 'https:')) else None)
    try:
        page.set_content(desktop_page())
        page.evaluate(MOCK, payload)
        third = board('新板 C', 'fixture-third')
        snapshot = deepcopy(main)
        snapshot.update(origin66='snapshot', fingerprint57='snapshot-main')
        page.evaluate("""({third, snapshot})=>{
          let scans=0
          window.calls110=[]
          pywebview.api.eda57=async(id,action,key)=>{
            calls110.push([action,key])
            if(action==='list')return ++scans===1 ? {items:[]} : {items:[{title:'离线工程',key:'fixture'}]}
            if(key!=='fixture')throw Error('unexpected project')
            if(action==='identify')return {title:'离线工程',board:third.board66,key}
            if(action==='read')return third
            throw Error('unexpected operation')
          }
          pywebview.api.load_snapshot66=async()=>({items:[snapshot]})
        }""", dict(third=third, snapshot=snapshot))
        frame = page.frame_locator('#studio64')
        ui = frame.locator
        ui('#url').wait_for()
        page.evaluate('async()=>{hasDemo=true;await studio64.refresh()}')
        ui('#cards .card').click()
        ui('#step101-3[aria-current=step]').wait_for()
        ui('body').evaluate("""el=>{
          const w=el.ownerDocument.defaultView
          Object.defineProperty(w.navigator,'clipboard',{value:{writeText:async text=>{
            if(w.denyCopy)throw Error('mock unavailable')
            w.copied110=text
          }}})
        }""")
        state = lambda: page.evaluate('studio64.snapshot().ev.board66')
        assert state() == main['board66']
        search = ui('.raw87 input[type=search]')
        stock = ui('[data-row89="0"] .have89 input')
        held = ui('[data-row89="1"] .have89 input')
        assert held.is_disabled() and not stock.is_checked()
        search.fill('abcd123')
        assert stock.is_visible() and not held.is_visible()
        search.fill('xyz-missing')
        assert '没有匹配项' in ui('.raw87 small[role=status]').inner_text()
        search.fill('')
        ui('#left89').check()
        stock.check()
        assert '已没有可勾选' in ui('.raw87 small[role=status]').inner_text()
        ui('#left89').uncheck()
        assert stock.is_checked() and held.is_disabled()
        assert ui('#stock89').evaluate('e=>[e.value,e.max]') == [1, 1]
        purchase = frame.get_by_role('button', name='多板合购', exact=True)
        purchase.click()
        dialog = ui('.combine101[open]')
        fields = dialog.locator('input')
        assert fields.count() == 2
        assert bool(dialog.locator('input[data-slot=input]').count()) != classic
        save = dialog.locator('[data-save]')
        copy = dialog.locator('[data-copy]')
        for invalid in ('-1', '0.5', '100', ''):
            fields.first.fill(invalid)
            assert save.is_disabled() and copy.is_disabled(), invalid
        fields.first.fill('0')
        fields.last.fill('0')
        assert save.is_disabled() and copy.is_disabled()
        fields.first.fill('1')
        fields.last.fill('2')
        assert '3 块板 · 1 项 · 3 件 · 合并 1 组' in dialog.locator('[role=status]').inner_text()
        assert dialog.locator('.hold101').count() == 2
        copy.click()
        dialog.get_by_text('已复制', exact=True).wait_for()
        copied = ui('body').evaluate('el=>el.ownerDocument.defaultView.copied110')
        assert '主板 & A × 1' in copied and '副板 B × 2' in copied and '不计入' in copied
        ui('body').evaluate('el=>el.ownerDocument.defaultView.denyCopy=true')
        copy.click()
        manual = dialog.locator('textarea')
        assert manual.input_value() == copied and manual.evaluate('e=>e.readOnly')
        save.click()
        dialog.wait_for(state='detached')
        purchase.click()
        assert fields.last.input_value() == '2'
        dialog.locator('[data-close]').click()
        assert stock.is_checked()
        ui('#step101-4').click()
        tick = ui('input[aria-label="已核对 C1"]')
        tick.check()
        assert '已核对 1 / 1' in ui('#checked66').inner_text()
        assert ui('input[aria-label="已核对 R8"]').is_disabled()
        pager = ui('.pager90 select')
        ui('.pager90 button[aria-label="下一组"]').click()
        assert pager.input_value() == '1'
        pager.select_option('0')
        assert tick.is_checked() and tick.is_visible()
        ui('#step101-3').click()
        sel = ui('#boards90 button').nth(1)
        switch = ui('#switch66[open]')
        sel.click()
        switch.get_by_text('取消', exact=True).click()
        switch.wait_for(state='detached')
        assert state() == main['board66'] and ui('#boardSel').input_value() == '0'
        for target, marked in ((aux, False), (main, True)):
            sel.click()
            assert target['board66'] in switch.inner_text()
            switch.get_by_text('切换并重核', exact=True).click()
            page.wait_for_function('name=>studio64.snapshot().ev.board66===name', arg=target['board66'])
            assert stock.is_checked() == marked
            ui('#step101-4').click()
            assert tick.is_checked() == marked
            ui('#step101-3').click()
        ui('#step101-1').click()
        page.evaluate("async()=>await studio64.boards66('list')")
        link = ui('#boardDlg66[open]')
        assert '没有可见工程' in link.inner_text()
        link.get_by_text('重新检测', exact=True).click()
        link.locator('.refrow66').click()
        link.locator('#keep80').check()
        link.locator('.refrow66').click()
        switch.get_by_text('取消', exact=True).click()
        assert link.locator('#keep80').is_checked()
        assert len(page.evaluate('calls110')) == 3
        link.locator('.refrow66').click()
        switch.get_by_text('切换并重核', exact=True).click()
        link.wait_for(state='detached')
        assert state() == third['board66']
        assert page.evaluate('calls110.at(-1)') == ['read', 'fixture']
        assert ui('#boardSel option').count() == 3
        sel.click()
        switch.get_by_text('切换并重核', exact=True).click()
        page.wait_for_function('name=>studio64.snapshot().ev.board66===name', arg=main['board66'])
        page.evaluate("async()=>await studio64.boards66('snapshot')")
        link.locator('#keep66').check()
        assert '2 个位号' in link.locator('.refrow66').inner_text()
        link.get_by_role('button', name='关闭', exact=True).click()
        link.wait_for(state='detached')
        assert state() == main['board66']
        assert not requests, requests
        assert not errors, errors
        print('PASS stages110', 'classic' if classic else 'React',
              'BOM, assembly, combined order, switch, live/snapshot mock, 0 HTTP')
    except Exception:
        print('page errors', errors)
        print(ui('body').inner_text()[-140:])
        raise
    finally:
        context.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True, chromium_sandbox=True)
        try:
            for classic in ([True] if '--classic' in sys.argv else [True, False]):
                walk(browser, classic)
        finally:
            browser.close()
