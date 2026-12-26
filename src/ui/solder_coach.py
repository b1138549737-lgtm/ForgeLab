"""3Plus local coach. No remote content in the privileged page."""
from pathlib import Path
import json
from src.agent_lab.joint_review import inspect_joint
from src.providers.vault import read

class Coach:
    def inspect_joint(self,meta,design,actual):
        try:
            return inspect_joint(read(),meta,design,actual)
        except Exception:
            return dict(error='未取得可核实的回复。请检查 Go 凭据和网络后重试。')

def launch(example='3Plus-CLI-01'):
    name={'3Plus-CLI-01':'3Plus','CH32-Core-01':'CH32V003F4U6'}[example]
    import webview
    code=Path(__file__).with_name('pcb_view.html').read_text(encoding='utf8')
    data=json.loads((Path(__file__).resolve().parents[2]/'dist'/example/'coach-data.json').read_text(encoding='utf8'))
    html="""<!doctype html><meta charset=utf-8><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';img-src data:;base-uri 'none';form-action 'none'"><style>body{background:#eff3f6;margin:0}</style>"""+code+'<script>forgePCB('+json.dumps(data,ensure_ascii=False).replace('<',chr(92)+'u003c')+')</script>'
    webview.create_window(f'ForgeLab · {name} 焊接教练',html=html,js_api=Coach(),width=1300,height=880,min_size=(880,620))
    webview.start(gui='edgechromium',private_mode=True)
