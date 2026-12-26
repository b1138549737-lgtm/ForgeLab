"""Bounded, read-only serial stream. No file logging or cloud forwarding."""
from collections import deque
from pathlib import Path
import os,subprocess,threading,time
from . import esp_station as esp

SCRIPT=r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$p=[IO.Ports.SerialPort]::new($env:FL_PORT,[int]$env:FL_BAUD)
$p.Encoding=[Text.UTF8Encoding]::new($false)
try {
    $p.Open()
    [Console]::WriteLine('OPEN')
    while ($p.IsOpen) {
        $v=$p.ReadExisting()
        if ($v.Length) { [Console]::WriteLine($v.TrimEnd([char]13,[char]10)) }
        Start-Sleep -Milliseconds 100
    }
} finally {$p.Dispose()}
"""

class Monitor:
    def __init__(self):
        self.lines=deque(maxlen=300)
        self.guard=threading.Lock()
        self.child=None
        self.status='已停止'
        self.opened=False

    def poll(self):
        with self.guard:
            return dict(lines=list(self.lines),running=self.child is not None,status=self.status)

    def stop(self):
        with self.guard:
            proc=self.child
        if proc is not None:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=4)
            self.worker.join(timeout=4)
        return self.poll()

    def clear(self):
        with self.guard:self.lines.clear()
        return self.poll()

    def start(self,port,baud):
        if not esp.LOCK.acquire(False):return dict(error='请先结束当前设备操作。')
        try:
            esp.require(port in esp.devices() and baud in (9600,57600,115200,230400,460800,921600),'请选择当前串口和支持的速率。')
            with self.guard:
                self.lines.clear()
                self.status='正在连接'
                self.opened=False
                self.child=subprocess.Popen([str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),
                    '-NoProfile','-NonInteractive','-Command',SCRIPT],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW,
                    env=dict(os.environ,FL_PORT=port,FL_BAUD=str(baud)))
                self.worker=threading.Thread(target=self._read,args=(self.child,),daemon=True)
                self.worker.start()
        except Exception:
            esp.LOCK.release()
            return dict(error='请检查端口是否可用。')
        return self.poll()

    def _read(self,proc):
        try:
            for line in proc.stdout:
                with self.guard:
                    if not self.opened and line.strip()=='OPEN':
                        self.opened=True
                        self.status='监视中'
                    elif line.strip():
                        self.lines.append(time.strftime('%H:%M:%S  ')+line.rstrip()[:600])
        finally:
            proc.wait()
            proc.stdout.close()
            with self.guard:
                self.status='已停止或连接断开' if self.opened else '打开失败，检查占用或驱动'
                self.child=None
                esp.LOCK.release()
