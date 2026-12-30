"""Offline recovery UI, real protected progress in a private test folder, simulated confirmation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from parity108 import Bridge, MOCK, desktop_page, fixture, sync_playwright
from src.ui.project_space import Projects
from src.ui import diagnostics107


def exercise(browser,classic,root):
    diagnostics107.clear()
    ctx=browser.new_context(viewport=dict(width=890,height=620),offline=True,service_workers='block')
    errors,network,dialogs=[],[],[]
    ctx.route('**/*',lambda r:(network.append(r.request.method),r.abort()))
    try:
        bridge=object.__new__(Bridge)
        bridge._projects=Projects(root/'local.db')
        bridge._interrupted110=True
        def confirm(title,text):
            dialogs.append((title,text))
            return len(dialogs)>1
        bridge._main=NS(create_confirmation_dialog=confirm)
        seed=fixture(classic)
        bridge.state=dict(seed['data'],busy=False,title='临时 <测试> & 工程 '+('长标题'*15))
        save=bridge._projects.save
        base=dict(seed['ui'],seq=1,verified=1,notes=['上一版的笔记'])
        key=save(bridge,1,'',base)
        save(bridge,1,key,dict(base,seq=2,verified=3,notes=['当前版本']))
        page=ctx.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.set_default_timeout(5000)
        page.expose_function('listing110',bridge.workspace_list)
        page.expose_function('previous110',bridge.recover110)
        page.expose_function('frame110',bridge.first_frame110)
        page.expose_function('report110',bridge.diagnostic_report107)
        page.set_content(desktop_page())
        page.evaluate(MOCK.replace("window.dispatchEvent", """Object.assign(window.pywebview.api,{
          workspace_list:listing110,recover110:previous110,first_frame110:frame110,diagnostic_report107:report110})
          window.dispatchEvent"""),seed)
        home=page.frame_locator('#studio64')
        button=home.locator('.recovery110')
        button.wait_for()
        assert '检查进度' in button.inner_text()
        assert button.evaluate('b=>b.getBoundingClientRect().right<=innerWidth')
        button.click()
        panel=home.locator('#dlg[open]')
        row=panel.locator('.archiveRow110')
        assert row.count()==1 and '<测试>' in row.inner_text()
        assert panel.evaluate('p=>p.scrollWidth<=p.clientWidth+2')
        assert row.evaluate('p=>p.scrollWidth<=p.clientWidth+2')
        panel.get_by_text('本地诊断',exact=True).click()
        home.locator('#diag107').filter(has_text='发现先前窗口').wait_for()
        assert '首页首次绘制估算：共 1 次' in home.locator('#diag107').inner_text()
        panel.get_by_text('返回备份与恢复',exact=True).click()
        panel.get_by_text('恢复上一版',exact=True).click()
        home.locator('#toast').filter(has_text='已取消').wait_for()
        assert len(dialogs)==1 and len(bridge._projects.listing())==1
        assert '已确认 1/7' in dialogs[0][1] and '独立副本' in dialogs[0][0]
        button.click()
        panel.get_by_text('恢复上一版',exact=True).click()
        home.locator('#toast').filter(has_text='上一版已恢复').wait_for()
        home.locator('#cards .card').nth(1).wait_for()
        rows=bridge._projects.listing()
        assert len(dialogs)==2 and len(rows)==2
        assert sum(bool(r['previous110']) for r in rows)==1
        assert {r['verified'] for r in rows}=={1,3}
        assert not errors and not network,(errors,network)
    finally:
        ctx.close()


if __name__=='__main__':
    with TemporaryDirectory() as root,sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True)
        try:
            for classic in (True,False):
                exercise(browser,classic,Path(root)/str(classic))
            print('PASS recovery110: previous session, first frame, 890px layout, cancel, new protected copy, both renderers, 0 HTTP')
        finally:
            browser.close()
