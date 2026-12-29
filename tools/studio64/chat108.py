"""Offline assistant flow with a synthetic answer. No native bridge or live requests."""
from parity108 import MOCK, desktop_page, fixture, sync_playwright


REPLY = dict(kind='reference',
             answer='模拟长回答。' + '请对照当前板件的物料清单与丝印，保留未知状态。\n'*60 + '长回答结束。',
             action='查看本地物料表。', follow='是否找到对应条目？',
             citation='离线依据 · 主板 V1 模拟物料表第 1 行')
QUESTION = '模拟问题，怎样核对物料清单？'
BRIDGE = """reply=>{
  window.chatCalls={previews:0,confirmed:0}
  window.pywebview.api.companion44=async(id,request,approved)=>{
    const preview='你是复刻规划器 · 离线模拟预览 · '+request.q
    if(!approved){++chatCalls.previews;return {preview}}
    if(approved!==preview)throw Error('wrong preview')
    ++chatCalls.confirmed
    return {reply}
  }
}"""


def check(browser, classic):
    data = fixture(classic)
    context = browser.new_context(offline=True, viewport=dict(width=1190, height=790),
                                  reduced_motion='reduce', service_workers='block')
    context.route('**/*', lambda route: route.abort())
    page = context.new_page()
    page.set_default_timeout(5000)
    errors = []
    requests = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: requests.append(r.resource_type)
            if r.url.startswith(('http:', 'https:')) else None)
    try:
        page.set_content(desktop_page())
        page.evaluate(MOCK, data)
        page.evaluate(BRIDGE, REPLY)
        frame = page.frame_locator('#studio64')
        frame.locator('#url').wait_for()
        frame.locator('#palette66').click()
        frame.locator('#night66').check()
        frame.get_by_role('button', name='完成', exact=True).click()
        page.evaluate('async()=>{window.hasDemo=true;await studio64.refresh()}')
        frame.locator('#cards .card').click()
        frame.locator('body.dark #step101-3[aria-current=step]').wait_for()
        frame.locator('header').get_by_text('助手', exact=False).first.click()
        qa = page.locator('#qa[open]')
        draft = qa.locator('#question')
        draft.wait_for()
        assert bool(draft.get_attribute('data-slot')) != classic
        assert page.evaluate('studio64.look.dark')
        page.set_viewport_size(dict(width=880, height=610))
        qa.locator('.prompts button:visible').first.click()
        assert draft.input_value().strip()
        assert page.evaluate('chatCalls') == dict(previews=0, confirmed=0)
        draft.fill(QUESTION)
        submit = qa.locator('#sendq')
        submit.click()
        preview = page.locator('#confirm44[open]')
        area = preview.locator('textarea')
        assert area.evaluate('e=>e.readOnly') and QUESTION in area.input_value()
        assert '按量计费' in preview.inner_text()
        assert '最多 8 次请求' in preview.inner_text()
        assert '不发送本地备注' in preview.inner_text()
        assert bool(area.get_attribute('data-slot')) != classic
        preview.get_by_role('button', name='返回修改').click()
        preview.wait_for(state='hidden')
        page.wait_for_function("!document.getElementById('sendq').disabled")
        assert page.evaluate('chatCalls') == dict(previews=1, confirmed=0)
        assert draft.input_value() == QUESTION
        assert not qa.locator('.answer44').count()
        submit.click()
        preview.get_by_role('button', name='确认发送').click()
        answer = qa.locator('.answer44')
        answer.wait_for()
        assert page.evaluate('chatCalls') == dict(previews=2, confirmed=1)
        assert draft.input_value() == ''
        assert answer.locator('p').first.text_content() == REPLY['answer']
        if not classic:
            assert answer.locator('.body108').count() == 1
            assert qa.locator('#qaout[role=log]').count() == 1
        answer.get_by_text('查看引用资料', exact=True).click()
        answer.get_by_text(REPLY['citation'], exact=True).wait_for()
        assert qa.locator('#qaout').evaluate('e=>e.scrollHeight>e.clientHeight')
        for control in (draft, submit, qa.locator('#clearChat')):
            assert control.evaluate("""e=>{
              const r=e.getBoundingClientRect()
              return r.width>0&&r.height>0&&r.x>=-1&&r.right<=innerWidth+1&&r.y>=-1&&r.bottom<=innerHeight+1
            }"""), control
        page.once('dialog', lambda dialog: dialog.dismiss())
        qa.locator('#clearChat').click()
        assert answer.is_visible()
        page.once('dialog', lambda dialog: dialog.accept())
        qa.locator('#clearChat').click()
        answer.wait_for(state='detached')
        assert not qa.locator('#qaout .mine').count()
        assert page.evaluate('studio64.snapshot().verified') == 3
        assert page.evaluate('chatCalls') == dict(previews=2, confirmed=1)
        assert not requests, requests
        assert not errors, errors
        print('PASS chat108', 'classic' if classic else 'React', '0 HTTP requests')
    finally:
        context.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True, chromium_sandbox=True)
        try:
            for classic in (True, False):
                check(browser, classic)
        finally:
            browser.close()
