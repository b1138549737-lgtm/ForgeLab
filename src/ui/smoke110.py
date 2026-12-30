"""Hidden desktop smoke for the local release. Run only in an isolated process."""
import os
import tempfile
import time
from pathlib import Path

import webview
from src.ui.workshop import Bridge, desktop_page


def check_desktop(classic=False):
    os.environ['FORGELAB_CLASSIC_UI']='1' if classic else '0'
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['LOCALAPPDATA']=tmp
        api=Bridge()
        api.has_saved_go=lambda:False
        api._projects.path=Path(tmp)/'isolated.db'
        win=webview.create_window('ForgeLab isolated UI test',html=desktop_page(),js_api=api,
                                  hidden=True,width=1190,height=790)
        api._main=win
        passed=[]
        def check():
            try:
                for _ in range(100):
                    result=win.evaluate_js("""(()=>{
                      const doc=document.querySelector('#studio64')?.contentDocument
                      if(!doc?.querySelector('#cards .empty101'))return null
                      return [!!doc.querySelector('#rail [data-slot=button]'),
                        doc.body.innerText.includes('还没有复刻记录')]
                    })()""")
                    if result is not None:
                        passed.append(result)
                        break
                    time.sleep(.1)
                if not passed:
                    return
                def run(body):
                    return win.evaluate_js("""(()=>{
                      const doc=document.querySelector('#studio64').contentDocument
                      const button=label=>[...doc.querySelectorAll('button')].find(b=>b.textContent.includes(label))
                    """ + body + "})()")
                run("button('试一次错包核对').click();return true")
                for label in ('换用程序包 B 复查','再试错包'):
                    for _ in range(80):
                        if run("return !!button('"+label+"')"):
                            break
                        time.sleep(.1)
                    else:
                        return
                    if label=='再试错包':
                        run("doc.querySelector('#dlg').close();return true")
                    else:
                        run("button('"+label+"').click();return true")
                run("button('备份与恢复').click();button('本地诊断').click();return true")
                for _ in range(60):
                    if run("return !!doc.querySelector('#diag107')?.textContent.includes('当前会话')&&!!doc.querySelector('#diag107')?.textContent.includes('恢复上一版')"):
                        passed.append('practice+diagnostics')
                        return
                    time.sleep(.1)
            finally:
                win.destroy()
        webview.start(check,gui='edgechromium',private_mode=True)
        if passed!=[[not classic,True],"practice+diagnostics"]:
            raise RuntimeError(f'WebView2 startup failed: {passed}')
        return True
