"""Local practice on the exported CH32 board. No network on startup."""
from pathlib import Path

UI = Path(__file__).resolve().parent
OUT = UI.parents[1] / 'dist/CH32-Core-01'


def page(native=False):
    def data(name):
        return (OUT/name).read_text('utf8').replace('<', '\\u003c')

    css = (UI/'parts.css').read_text('utf8')
    js = (UI/'parts.js').read_text('utf8').replace('/*PART_DATA*/ null', '{}' if native else data('visuals.json'))
    pcb = (UI/'pcb_view.html').read_text('utf8')
    start = """window.addEventListener('pywebviewready', async()=>{
      show()
    })""" if native else "show()"
    return """<!doctype html><html lang="zh-CN"><meta charset=utf-8>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ForgeLab · CH32 认件练习室</title><style>
    body{margin:4% auto;width:91%;max-width:1190px;font:15px Microsoft YaHei,sans-serif;background:#f5f8fa;color:#18374a}
    #guide{border:0;border-radius:18px;width:92vw;height:90vh}#guide::backdrop{background:#12283caa}
    #guide>button{padding:10px;border:0;cursor:pointer;background:#006b63;color:white;border-radius:8px}
    """+css+"""</style><body><small>FORGELAB　/　CH32V003F4U6</small>
    <h1>认件练习室</h1><div id=catalog></div>
    <dialog id=guide><button onclick="this.parentNode.close()">← 返回图鉴</button>"""+pcb+"""</dialog>
    <script>
    function el(t,text,cls){const e=document.createElement(t);e.textContent=text;if(cls)e.className=cls;return e}
    const board="""+data('coach-data.json')+"""[0]
    let started=false
    function locate(ref){
      document.getElementById('guide').showModal()
      if(!started){forgePCB([board]);started=true}
      window.focusPart(ref)
    }
    function show(){componentGuide(document.getElementById('catalog'),board,locate)}
    """+js+'\n'+start+'</script></body></html>'


class Local:
    def part_pictures(self,codes):
        from src.ui.workshop import Bridge
        return Bridge().part_pictures(codes)

    def part_photo(self,image):
        from src.agent_lab.part_reader import analyze
        return analyze(image)

    def receipt_ocr(self,image):
        from src.ui.receipt import recognize
        return recognize(image)


def launch():
    import webview
    webview.create_window('ForgeLab · 认件练习室', html=page(True), js_api=Local(), width=1150, height=810)
    webview.start(gui='edgechromium',private_mode=True)


if __name__=='__main__':
    (OUT/'Learn.html').write_text(page(),'utf8')
