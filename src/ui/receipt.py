"""Windows inbox OCR. No network or temporary files."""
import base64
import io
import os
import subprocess
from pathlib import Path

SCRIPT = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$task=([System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'})[0]
function Read-WinResult($op,$kind) {
 $work=$task.MakeGenericMethod($kind).Invoke($null,@($op))
 $work.GetAwaiter().GetResult()
}
$stream=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]::new()
$writer=[Windows.Storage.Streams.DataWriter,Windows.Storage.Streams,ContentType=WindowsRuntime]::new($stream)
$writer.WriteBytes([Convert]::FromBase64String([Console]::In.ReadToEnd()))
$null=Read-WinResult ($writer.StoreAsync()) ([uint32])
$null=$writer.DetachStream()
$stream.Seek(0)
$decoder=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$bmp=Read-WinResult ($decoder::CreateAsync($stream)) $decoder
$pic=Read-WinResult ($bmp.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
$engine=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]::TryCreateFromUserProfileLanguages()
$res=Read-WinResult ($engine.RecognizeAsync($pic)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
foreach($line in $res.Lines){[Console]::WriteLine($line.Text)}
"""

def receipt_text(image):
    from PIL import Image
    if not isinstance(image,str) or len(image)>12000000 or not image.startswith(('data:image/png;base64,','data:image/jpeg;base64,')):
        raise ValueError('format')
    with Image.open(io.BytesIO(base64.b64decode(image.split(',',1)[1],validate=True)),formats=['PNG','JPEG']) as src:
        if max(src.size)>8000 or src.width*src.height>20000000:
            raise ValueError('size')
        src.thumbnail((3200,3200))
        clean=Image.new('RGB',src.size,'white')
        clean.paste(src,mask=src.getchannel('A') if 'A' in src.getbands() else None)
        buf=io.BytesIO()
        clean.save(buf,'PNG')
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    proc=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-Command',SCRIPT],
        input=base64.b64encode(buf.getvalue()),timeout=35,creationflags=subprocess.CREATE_NO_WINDOW,
        capture_output=True,check=True)
    return proc.stdout.decode('utf8').strip()[:16000]

def recognize(image):
    try:
        return {'text':receipt_text(image)}
    except Exception:
        return {'error':'无法识别，请使用清晰 PNG 或 JPEG 截图。'}

class Local:
    def receipt_ocr(self,image):
        return recognize(image)

def launch():
    import webview,json
    here=Path(__file__).parent
    data=json.loads((here.parents[1]/'dist/CH32-Core-01/coach-data.json').read_text('utf8'))[0]
    lines=json.dumps(data['lines'],ensure_ascii=False).replace('<',chr(92)+'u003c')
    page='''<!doctype html><meta charset=utf-8><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';script-src 'unsafe-inline';base-uri 'none';form-action 'none'"><style>body{background:#edf2f4;color:#144;max-width:1150px;margin:auto;padding:20px;font:15px/1.65 Microsoft YaHei}button{cursor:pointer}'''+(here/'market.css').read_text('utf8')+'''.costGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(108px,1fr));gap:10px}.costGrid label{display:grid;gap:4px;font-size:13px}.costGrid input,.budgetWrap input{width:100%;min-width:0;box-sizing:border-box;border:1px solid #c9dad7;border-radius:7px;padding:7px;background:white;color:#143936;font:14px system-ui}.budgetWrap input{width:67px}.budgetWrap td:nth-child(7) input{width:93px}.budgetWrap input:invalid,.costGrid input:invalid{background:#ffebdd}.costSummary{background:#153f43;color:#fff;padding:14px 16px;border-radius:10px;margin:12px 0;font-size:15px;line-height:1.9;font-weight:600}.bomwrap.budgetWrap{overflow:auto;max-height:380px}.budgetWrap th{position:sticky;top:0;background:#eff6f5;z-index:1}.budgetWrap td:first-child{position:sticky;left:0;background:white}.budgetWrap td,.budgetWrap th{padding:6px;text-align:left;white-space:nowrap}.budgetWrap td small{display:block;font-weight:400;color:#637376}.budgetWrap table{border-spacing:0;border-collapse:separate;background:white;font-size:13px}.budgetWrap td{border-bottom:1px solid #e3eceb}</style><h2>ForgeLab　 /　 CH32V003 单板采购</h2><div id=cost></div><script>function el(t,text,cls){const e=document.createElement(t);e.textContent=text;if(cls)e.className=cls;return e}
'''+(here/'market.js').read_text('utf8')+chr(10)+(here/'budget.js').read_text('utf8')+';shopping(document.getElementById("cost"),budgetFor({lines:'+lines+'},true),true)</script>'
    webview.settings['ALLOW_DOWNLOADS']=True
    webview.create_window('ForgeLab · 多店比价与记账',html=page,js_api=Local(),width=1170,height=860)
    webview.start(gui='edgechromium',private_mode=True)
