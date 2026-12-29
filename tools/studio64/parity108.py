"""Compare classic and React under identical synthetic data in offline Edge.

No Windows credentials, user database, real links or native tools are used.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.update({f'FL{i}': '1' for i in range(46, 57)})
os.environ.update(PYDANTIC_AI_NO_BANNER='1', PYDANTIC_AI_NO_VERSION_CHECK='1',
                  FORGELAB_OFFICIAL_ONLY='1')
from playwright.sync_api import sync_playwright
from src.eda.standard63 import combine
from src.ui.workshop import Bridge, desktop_page


def fixture(classic):
    os.environ['FORGELAB_CLASSIC_UI'] = str(int(classic))
    shape = ('LIB~0~0~package`QFN`Manufacturer Part`ESP32-C3`Supplier Part`C12345'
             '#@$TEXT~P~~~~~~~~~U1#@$PAD~RECT~20~20~2~3~1~N~1~0~~90'
             '#@$PAD~RECT~27~20~2~3~1~N~2~0~~90')
    board = json.dumps(dict(head={'docType': '3'}, shape=[shape])).encode()
    ev = combine([('test.json', board)], allow_single=True)
    ev.update(board66='主板 V1', origin66='standard')
    item = dict(key='demo', title='离线样板 & 旋钮', pos=3, verified=3,
                date='12 月 29 日', hasEvidence=True)
    data = dict(id=1, title=item['title'], url='https://oshwhub.com/test/board',
                groups=[[] for _ in range(5)], logs=[], firmware=dict(entries=[]))
    ui = dict(seq=1, done=[], notes=['']*7, guided=True, pos=3, stage=0, verified=3,
              cart=dict(values={}, sources={}, material46=dict(evidence=ev), bank66=[]))
    bridge = object.__new__(Bridge)
    return dict(item=item, data=data, ui=ui, bundle=bridge.frontend107(),
                practice={r: bridge.practice103(r) for r in 'AB'})


MOCK = """({item, data, ui, bundle, practice})=>{
  window.hasDemo=false
  const prefs=new Map()
  window.pywebview={api:{
    diagnostic_report107:async()=>'本地会话', diagnostic_clear107:async()=>'已清空',
    frontend107:async()=>bundle, practice103:async rev=>practice[rev],
    workspace_list:async()=>({items:hasDemo?[item]:[]}),
    workspace_open:async()=>({data,ui}), workspace_save:async()=>({key:item.key}),
    preference64:async(k,v)=>{if(v!=null)prefs.set(k,v);return prefs.get(k)||false},
    has_saved_go:async()=>false, title65:async()=>false, labels56:async()=>[],
    appearance66:async()=>true, photo93:async()=>({status:'unavailable'})
  }}
  window.dispatchEvent(new Event('pywebviewready'))
}"""


# Capture text and accessible controls independently. This detects dropped actions
# even when the surrounding text is identical. Compare geometry in CSS pixels.
SNAP = r"""root=>{
  // The fold and star glyphs use SVG equivalents. Check their button labels and state.
  const norm=s=>(s||'').replace(/[\s☆★☰]/g,'')
  const vis=e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden'
  const controls=[...root.querySelectorAll('button,input,select,textarea,wa-button,wa-switch,summary,a[href]')]
    .filter(vis).map(el=>{
      if(el.matches('wa-switch,input[role=switch]'))return [
        'switch',norm(el.closest('label')?.innerText||el.innerText),!!el.disabled,!!el.checked
      ]
      const pressed=el.matches('#faces button')&&['正面','背面'].includes(el.innerText.trim())
          ? String(el.classList.contains('on')) : el.getAttribute('aria-pressed')
      return [
      el.matches('button,wa-button')?'button':el.localName,
      norm(el.matches('select')?el.innerText:el.getAttribute('aria-label')||el.placeholder||el.innerText||el.title||el.id),
      !!el.disabled,!!el.checked,el.getAttribute('aria-expanded'),pressed,
      el.matches('select')?el.value:null,el.matches('input')?el.type:null
    ]})
  const geometry={}
  for(const key of ['#rail','#url','#cards','#content','#dock','#headline101','#advance','#notes',
                    '#vendor46','#model47','#question','#dlg[open]','#settings[open]','#qa[open]']){
    const el=root.matches(key)?root:root.querySelector(key)
    if(el&&vis(el)){
      const {x,y,width,height}=el.getBoundingClientRect()
      geometry[key]=[x,y,width,height].map(Math.round)
    }
  }
  return {text:norm(root.innerText),controls,geometry}
}"""


def walk(browser, classic):
    payload = fixture(classic)
    ctx = browser.new_context(viewport=dict(width=1190, height=790),
                              offline=True, reduced_motion='reduce')
    ctx.route('**/*', lambda route: route.abort())
    p = ctx.new_page()
    p.set_default_timeout(4500)
    errors = []
    p.on('pageerror', lambda error: errors.append(str(error)[:200]))
    p.set_content(desktop_page())
    p.evaluate(MOCK, payload)
    frame = p.frame_locator('#studio64')
    locator = frame.locator
    results = {}

    def snap(name, node=None):
        root = node if node is not None else locator('body')
        root.wait_for()
        root.evaluate('el=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))')
        if not classic:
            missing=root.evaluate('''node=>[...node.querySelectorAll("button,input,textarea,select,wa-switch,wa-button")]
              .filter(el=>el.getClientRects().length && !el.dataset.slot)
              .map(el=>el.id||el.outerHTML.slice(0,90))''')
            assert not missing, (name, missing[:6])
        results[name] = root.evaluate(SNAP)
        assert not errors, (name, errors)

    def button(label):
        return frame.get_by_role('button', name=label, exact=True).first

    def close(dialog):
        p.keyboard.press('Escape')
        dialog.wait_for(state='hidden')

    try:
        frame.get_by_text('还没有复刻记录', exact=True).wait_for()
        assert bool(locator('#rail [data-slot=button]').count()) != classic
        assert bool(locator('#url[data-slot=input]').count()) != classic
        snap('空工作台')
        button('工作台外观').click()
        palette = locator('#lookPanel66[open]')
        palette.locator('#night66').check()
        palette.locator('[data-key=jade]').click()
        locator('body.dark').wait_for()
        snap('外观设置', palette)
        button('完成').click()
        palette.wait_for(state='hidden')
        button('工作台外观').click()
        assert palette.locator('#night66').is_checked()
        assert palette.locator('[data-key=jade]').get_attribute('aria-pressed') == 'true'
        palette.locator('#night66').uncheck()
        palette.locator('[data-key=blue]').click()
        button('完成').click()
        palette.wait_for(state='hidden')
        locator('#url').fill('invalid')
        locator('#url').press('Enter')
        assert locator('#url').evaluate('el=>!!el.validationMessage')
        locator('#url').fill('')
        dialog = locator('#dlg[open]')
        button('使用指南').click()
        snap('使用指南', dialog)
        close(dialog)
        button('试一次错包核对').click()
        button('换用程序包 B 复查').wait_for()
        snap('错包练习', dialog)
        button('换用程序包 B 复查').click()
        button('再试错包').wait_for()
        snap('复查练习', dialog)
        close(dialog)
        button('备份与恢复').click()
        snap('备份与恢复', dialog)
        button('本地诊断').click()
        frame.get_by_text('本地会话', exact=True).wait_for()
        snap('本地诊断', dialog)
        close(dialog)
        button('偏好设置').click()
        settings = p.locator('#settings[open]')
        snap('偏好设置', settings)
        vendor = settings.locator('#vendor46')
        assert bool(vendor.get_attribute('data-slot')) != classic
        vendor.select_option('openai')
        settings.locator('#model47').fill('offline-test')
        temporary = settings.locator('input[type=password]')
        temporary.fill('offline-dummy')
        snap('切换文字助手', settings)
        vendor.select_option('gemini')
        assert temporary.input_value() == ''
        settings.get_by_role('button', name='取消').click()
        settings.wait_for(state='hidden')
        button('偏好设置').click()
        assert vendor.input_value() == 'deepseek'
        close(settings)
        locator('#url').fill('https://oshwhub.com/test/board')
        p.evaluate('async()=>{window.hasDemo=true;await studio64.refresh()}')
        assert locator('#url').input_value() == 'https://oshwhub.com/test/board'
        snap('有项目的工作台')
        locator('#url').press('Control+k')
        locator('#query').fill('旋钮')
        locator('#found button').wait_for()
        snap('搜索弹窗', dialog)
        close(dialog)
        button('已收藏').click()
        frame.get_by_text('还没有收藏的项目', exact=True).wait_for()
        snap('收藏')
        button('我的项目').click()
        button('新建复刻').click()
        locator('#newurl').wait_for()
        snap('新建复刻', dialog)
        close(dialog)
        search = frame.get_by_placeholder('按名称或分类筛选')
        search.fill('不存在的项目')
        assert '没有匹配' in locator('#cards').inner_text()
        snap('无匹配项目')
        button('清空搜索').click()
        locator('#cards .card').wait_for()
        button('列表视图').click()
        locator('#cards.list .card').wait_for()
        snap('列表视图')
        locator('#cards .card').click()
        locator('#step101-3').focus()
        p.keyboard.press('End')
        locator('#step101-6:focus').wait_for()
        locator('#fold101').click()
        locator('#fold101[aria-expanded=false]').wait_for()
        snap('折叠导航')
        locator('#fold101').click()
        for step in range(7):
            locator(f'#step101-{step}').click()
            locator(f'#step101-{step}[aria-current=step]').wait_for()
            assert locator('#headline101').inner_text().strip()
            snap(f'步骤{step+1}')
        locator('#step101-3').click()
        locator('#step101-3[aria-current=step]').wait_for()
        assert bool(locator('#advance[data-slot=button]').count()) != classic
        assert locator('#advance').evaluate('el=>el.disabled')
        locator('#check64').check()
        snap('采购复核状态')
        locator('#check64').uncheck()
        assert locator('#advance').evaluate('el=>el.disabled')
        button('项目资料').click()
        files = locator('#files105[open]')
        snap('项目资料', files)
        button('返回本步').click()
        files.wait_for(state='hidden')
        locator('#helpBoard101').click()
        help_page = p.locator('#local85[open]')
        for n in range(3):
            assert help_page.locator('footer small').inner_text().strip() == f'{n+1} / 3'
            snap(f'本地打开指南{n+1}', help_page)
            help_page.locator('footer button').last.click()
        help_page.wait_for(state='hidden')
        locator('header').get_by_text('助手', exact=False).first.click()
        qa = p.locator('#qa[open]')
        snap('助手', qa)
        assert bool(qa.locator('#question[data-slot=textarea]').count()) != classic
        qa.locator('#question').fill('离线草稿，不发送')
        qa.get_by_role('button', name='关闭对话').click()
        qa.wait_for(state='hidden')
        p.set_viewport_size(dict(width=880, height=610))
        button('查看 PCB').click()
        locator('#dock').wait_for()
        snap('窄窗板图')
        button('背面').click()
        assert '背面' in locator('#stamp66').inner_text()
        layers = locator('#faces > wa-switch,#faces > label > input[role=switch]')
        assert layers.count() == 2
        for idx in range(2):
            switch = layers.nth(idx)
            initial = switch.evaluate('el=>el.checked')
            switch.click()
            assert switch.evaluate('el=>el.checked') != initial
        snap('板图背面及图层', locator('#dock'))
        button('正面').click()
        assert '正面' in locator('#stamp66').inner_text()
        for idx in range(2):
            assert not layers.nth(idx).evaluate('el=>el.checked')
            layers.nth(idx).click()
        before = locator('#svg').get_attribute('viewBox')
        button('放大').click()
        assert locator('#svg').get_attribute('viewBox') != before
        button('展开或还原板图').click()
        locator('#dock.expand').wait_for()
        snap('展开板图', locator('#dock'))
        button('收起板图').click()
        locator('#dock').wait_for(state='hidden')
        button('← 首页').click()
        locator('#url').wait_for()
        snap('返回首页')
        assert not errors, errors
        return results
    finally:
        ctx.close()


def compare(a, b):
    assert a.keys() == b.keys()
    failures = []
    for name, ref in a.items():
        new = b[name]
        if ref['text'] != new['text']:
            start = next((i for i,(x,y) in enumerate(zip(ref['text'], new['text'])) if x!=y),
                         min(len(ref['text']), len(new['text'])))
            failures.append((name,'text',ref['text'][start:start+50],new['text'][start:start+50]))
        old_controls, new_controls = (Counter(map(tuple, v['controls'])) for v in (ref, new))
        if old_controls != new_controls:
            failures.append((name, 'controls', old_controls-new_controls, new_controls-old_controls))
        for key in ref['geometry'].keys() | new['geometry'].keys():
            old_rect = ref['geometry'].get(key)
            new_rect = new['geometry'].get(key)
            if not old_rect or not new_rect or max(abs(x-y) for x,y in zip(old_rect,new_rect))>12:
                failures.append((name,key,old_rect,new_rect))
    if failures:
        for error in failures:
            print(*error)
        raise AssertionError(f'{len(failures)} differences')
    print('PASS',len(a),'states',sum(len(s['controls']) for s in a.values()),'control observations')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True, chromium_sandbox=True)
        try:
            compare(walk(browser, True), walk(browser, False))
        finally:
            browser.close()
