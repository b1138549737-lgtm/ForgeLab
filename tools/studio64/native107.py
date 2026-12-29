"""Hidden WebView2 smoke with a real bridge, temporary workspace and no imports."""
import os
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.update({f'FL{i}':'1' for i in range(46,57)})
os.environ.update(PYDANTIC_AI_NO_BANNER='1',PYDANTIC_AI_NO_VERSION_CHECK='1',FORGELAB_OFFICIAL_ONLY='1')
import webview
from src.ui.workshop import Bridge, desktop_page


def main():
    classic='--classic' in sys.argv
    os.environ['FORGELAB_CLASSIC_UI']='1' if classic else '0'
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['LOCALAPPDATA']=tmp
        api=Bridge()
        api._projects.path=Path(tmp)/'isolated.db'
        win=webview.create_window('ForgeLab 107 test',html=desktop_page(),js_api=api,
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
            finally:
                win.destroy()
        webview.start(check,gui='edgechromium',private_mode=True)
        if passed!=[[not classic,True]]:
            raise RuntimeError(f'WebView2 startup failed: {passed}')
        print('PASS WebView2', 'classic' if classic else 'React')


if __name__=='__main__':
    main()
