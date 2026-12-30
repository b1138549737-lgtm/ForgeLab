"""Keyboard, orientation and recall on a synthetic 8 x 8 lamp board."""
from pathlib import Path
from playwright.sync_api import sync_playwright

UI = Path(__file__).resolve().parents[2] / "src/ui"
SETUP = """
const $=id=>document.getElementById(id)
const el=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n}
let liveId=5,active=false,switching=false,verified=0,changes=0,cart={variant40:'fixture'}
const current40=()=>({tags:['LOGIC','LED'],selected:cart.variant40}), spaceChanged=()=>changes++
const leds=Array.from({length:64},(_,i)=>{
 const x=i%8*6,y=-(i>>3)*6
 return {ref:'D'+(i+1),x,y,pads:[['1',x,y,1,1,0,'VCC',64],['2',x+1,y,1,1,0,'N'+(i>>1),2]]}
})
let fixture={layout:'synthetic board',tag:'LED',dx:6,dy:6,leds},resolve110
const api={matrix_board44:async()=>fixture}
"""


def run(browser, classic):
    ctx = browser.new_context(offline=True, service_workers='block', viewport=dict(width=1040,height=780))
    requests, errors = [], []
    ctx.route('**/*', lambda r: (requests.append(r.request.method),r.abort()))
    try:
        p = ctx.new_page()
        p.set_default_timeout(3500)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content('<html lang="zh-CN"><body></body></html>')
        p.add_style_tag(content=(UI / 'matrix44.css').read_text('utf8'))
        for code in ([SETUP] if classic else [(UI / 'frontend107.js').read_text('utf8'), SETUP]):
            p.add_script_tag(content=code)
        p.add_script_tag(content=(UI / 'matrix44.js').read_text('utf8'))
        find, js = p.locator, p.evaluate

        def action(key):
            return find('[data-lamp-action=' + key + ']')

        def show():
            js("lamp44.show({simulated:true,snapshot:{span:'第2至3列（共2列）'}})")
            assert not errors, errors
            assert find('.cell44').count() == 64
            assert bool(find('#lamp44 [data-slot=button]').count()) != classic
            if not classic:
                assert not find('#lamp44 :is(button,select):not([data-slot])').count()

        def close():
            find('.lampClose').click()
            find('#lamp44').wait_for(state='detached')

        show()
        corners = find('.lampControl').first.locator('select')
        corners.nth(0).select_option('0')
        corners.nth(1).select_option('63')
        action('align').click()
        assert '相邻' in find('.lampNote').first.inner_text()
        assert js('changes') == 0
        action('practice').click()
        assert find('.cell44.lit').count() == 2 and 'N0' in find('.lampNet').first.inner_text()
        assert 'VCC' not in find('.lampNet').first.inner_text()
        action('single').click()
        assert find('.cell44.lit').count() == 1
        find('.cell44').first.press('ArrowRight')
        assert find('.cell44:focus').get_attribute('data-ref') == 'D2'
        p.keyboard.press('Enter')
        assert 'D2' in find('.lampInfo b').inner_text()
        action('pair').click()
        action('keep').click()
        assert js('cart.lampNote44.fixture.practice && verified===0 && changes===1')
        action('recall').click()
        assert '回看' in find('.lampStatus').inner_text() and action('pair').is_disabled()
        action('reset').click()
        corners.nth(0).select_option('7')
        corners.nth(1).select_option('63')
        action('align').click()
        assert find('.cell44').first.get_attribute('data-ref') == 'D8'
        action('clear').click()
        assert action('pair').is_disabled()
        close()
        show()
        assert corners.nth(0).input_value()=='7' and not action('practice').is_disabled()
        close()
        js("cart.variant40='another'")
        show()
        assert not corners.nth(0).input_value() and not action('recall').count()
        close()
        js("fixture={...fixture,leds:leds.slice(0,63)};lamp44.show()")
        assert not find('.cell44').count() and '64' in find('.lampStatus').inner_text()
        close()
        js("() => {api.matrix_board44=()=>new Promise(r=>resolve110=r);lamp44.show()}")
        close()
        js("resolve110({...fixture,leds})")
        assert not find('#lamp44').count()
        assert js("verified===0 && changes===2")
        assert not errors and not requests,(errors,requests)
        print('PASS lamp110', 'classic' if classic else 'React', '64 lamps, keyboard, rotate, recall, invalid data, stale result')
    finally:
        ctx.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            for classic in (True,False):
                run(browser,classic)
        finally:
            browser.close()
