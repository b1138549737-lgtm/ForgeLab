"""Offline OCR via the Windows 10+ WinRT broker. The script never receives executable input."""
import os
from pathlib import Path
import subprocess
import stat

SCRIPT=r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq ('IAsyncOperation' + [char]96 + '1')
} | Select-Object -First 1
function Read-ForgeLabOperation($Op, $Type) {
    $task=$asTask.MakeGenericMethod($Type).Invoke($null,@($Op))
    $task.GetAwaiter().GetResult()
}
$file=Read-ForgeLabOperation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:FORGELAB_PICTURE)) ([Windows.Storage.StorageFile])
$stream=Read-ForgeLabOperation ($file.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType])
try {
    $decoder=Read-ForgeLabOperation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $max=[Windows.Media.Ocr.OcrEngine]::MaxImageDimension
    if ($decoder.PixelWidth -gt $max -or $decoder.PixelHeight -gt $max -or $decoder.PixelWidth*$decoder.PixelHeight -gt 16000000) {throw 'size'}
    $bmp=Read-ForgeLabOperation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    try {
        $engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
        $result=Read-ForgeLabOperation ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
        foreach($line in $result.Lines) {[Console]::WriteLine($line.Text)}
    } finally {$bmp.Dispose()}
} finally {$stream.Dispose()}
"""

def recognize(path):
    p=Path(path)
    if not p.is_absolute() or str(p).startswith("\\\\") or ":" in str(p)[2:] or p.suffix.lower() not in {".jpg",".jpeg",".png"}:
        raise ValueError("仅支持本机 PNG / JPEG")
    for node in (*p.parents,p):
        info=node.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0)&0x400:
            raise ValueError("不接受链接")
    if not stat.S_ISREG(info.st_mode) or info.st_size>8*1024*1024:
        raise ValueError("图片过大")
    env={k:os.environ[k] for k in ("SystemRoot","TEMP","TMP","LOCALAPPDATA","USERPROFILE") if k in os.environ}
    env["FORGELAB_PICTURE"]=str(p)
    ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    raw=subprocess.run([str(ps),"-NoLogo","-NoProfile","-NonInteractive","-Command",SCRIPT],env=env,
        stdin=subprocess.DEVNULL,capture_output=True,timeout=18,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    return raw.stdout.decode("utf-8-sig").strip()[:19000]
