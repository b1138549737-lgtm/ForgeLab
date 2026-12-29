"""ESP32-C3/S3 local workstation. No commands, paths or addresses from the web bridge."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import struct
import subprocess
import tempfile
import threading
from .flash_coach import ports,local

LOCK=threading.Lock()
from .flash_review import ESP_CHIPS as CHIPS
ROLES=('bootloader','partition-table','app')
OFFSETS=(0,0x8000,0x10000)

def executable():
    # Do not discover executables in imported projects or in the current directory.
    base=Path(os.environ['APPDATA'])/'Python'
    for exe in sorted(base.glob('Python3*/Scripts/esptool.exe'),reverse=True):
        if exe.is_file() and exe.resolve().is_relative_to(base.resolve()):return exe.resolve()
    raise ValueError('没有找到用户安装的官方 esptool 5.x，请先检查 Python 用户安装目录。')

def call(exe,args,folder,seconds=35):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('PYTHON','ESPTOOL','ESPPORT','ESPBAUD'))}
    env.update(PYTHONUTF8='1',NO_COLOR='1')
    try:
        p=subprocess.run([str(exe),*args],cwd=folder,env=env,stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=seconds,
                         creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise ValueError('工具超时。若已开始写入，板上数据可能不完整，请先核对设备。')
    text=p.stdout.decode('utf8','replace')
    if p.returncode:raise ValueError('esptool 未完成 · '+local(text)['step'])
    return text

def devices():
    return [k for k,v in ports().items() if v!='蓝牙' and re.fullmatch(r'COM[1-9]\d{0,4}',k)]

def parse_device(text,port):
    def field(pattern):
        match=re.search(pattern,text,re.I)
        if not match:raise ValueError('未能确认芯片、版本或容量。请使用官方 esptool 5.x。')
        return match[1]
    chip=field(r'Chip type:\s*(ESP32-[SC]3)\b').upper()
    size=int(field(r'Detected flash size:\s*(\d+)\s*MB'))
    rev=field(r'revision v(\d+\.\d+)')
    psram=re.search(r'Embedded PSRAM\s+(\d+MB)',text,re.I)
    mac=field(r'MAC:\s*([0-9a-f]{2}(?::[0-9a-f]{2}){5,7})')
    return dict(port=port,chip=chip,revision=rev,mb=size,psram=psram[1] if psram else '未报告',
                version=field(r'esptool v(5\.[\d.]+)')),mac

def detect(exe,port):
    if port not in devices():raise ValueError('端口不存在或已断开，请刷新端口。')
    with tempfile.TemporaryDirectory() as d:
        return parse_device(call(exe,['--port',port,'--baud','115200','--no-stub','--connect-attempts','3','flash-id'],d),port)

def require(ok,why):
    if not ok:raise ValueError(why)

def image(exe,blob,device):
    require(len(blob)>36 and blob[0]==233,'未发现可识别的 ESP 镜像头，分区表请通过清单导入。')
    chip=CHIPS.get(int.from_bytes(blob[12:14],'little'))
    require(chip,'暂只支持 ESP32-S3 与 ESP32-C3 镜像。')
    require(chip==device['chip'],f"禁止写入 · 文件目标 {chip}，连接的是 {device['chip']}。")
    with tempfile.TemporaryDirectory() as d:
        (Path(d)/'image.bin').write_bytes(blob)
        info=call(exe,['image-info','image.bin'],d)
    require('Detected image type: '+chip in info and
            re.search(r'Checksum:\s*0x\w+ \(valid\)',info) and
            re.search(r'Validation hash:\s*[a-fA-F0-9]{64} \(valid\)',info),
            '镜像类型或校验未通过，仅支持带验证哈希的镜像。')
    size=1<<(blob[3]>>4)
    require(size<=device['mb'],'镜像声明容量超过实物 Flash。')
    rev=int(device['revision'].split('.')[0])*100+int(device['revision'].split('.')[1])
    low,high=struct.unpack_from('<HH',blob,15)
    require(low<=rev and (high in (0,65535) or rev<=high),'芯片修订版超出镜像适用范围。')
    return size

def table(data,limit,appsize):
    require(len(data)==3072,'仅支持标准 3072 字节 IDF 分区表。')
    end=0x9000
    apps=[]
    for i in range(0,len(data),32):
        if data[i:i+2]==b'\xeb\xeb':
            require(data[i+16:i+32]==hashlib.md5(data[:i],usedforsecurity=False).digest()
                    and data[i+32:]==b'\xff'*(len(data)-i-32),'分区表校验失败。')
            require(len(apps)==1 and apps[0][0:2]==(0,OFFSETS[2]) and appsize<=apps[0][2],
                    '仅支持一个 factory 应用分区，且应用不能超出分区。')
            return
        magic,kind,sub,offset,size,_,flags=struct.unpack_from('<HBBII16sI',data,i)
        require(magic==0x50aa and kind in (0,1) and offset>=end and not offset%4096
                and size>0 and not size%4096 and offset+size<=limit and not flags,
                '分区重叠、超出容量或含不支持的配置。')
        if kind==0:apps.append((sub,offset,size))
        end=offset+size
    raise ValueError('缺少分区校验记录。')

def read(path,limit):
    require(path.is_file() and 0<path.stat().st_size<=limit,'文件缺失、为空或过大。')
    with path.open('rb') as f:b=f.read(limit+1)
    require(0<len(b)<=limit,'文件长度变化，请重新选择。')
    return b

def unique(pairs):
    obj=dict(pairs)
    require(len(obj)==len(pairs),'清单有重复字段。')
    return obj

def load(exe,path,device):
    path=Path(path).resolve(strict=True)
    if path.suffix.lower()=='.bin':
        data=read(path,16<<20)
        size=image(exe,data,device)
        return f"{device['chip']} 系列及镜像校验通过，声明 {size} MB。单文件未确认地址、引脚与板版，仅供检查。",[]
    require(path.name=='flasher_args.json','请选择 BIN 或 ESP-IDF 的 flasher_args.json。')
    spec=json.loads(read(path,128*1024),object_pairs_hook=unique)
    target=spec['extra_esptool_args']['chip']
    require(target==device['chip'].lower().replace('-',''),'清单目标和实物芯片不同，禁止写入。')
    settings=spec['flash_settings']
    require(settings['flash_size']==str(device['mb'])+'MB','清单 Flash 容量和实物不同。')
    mapping=spec['flash_files']
    require(len(mapping)==3,'只支持引导程序、分区表和应用三文件清单。')
    blobs=[]
    for role,addr in zip(ROLES,OFFSETS):
        row=spec[role]
        name=row['file']
        require(re.fullmatch(r'[\w.-]+(?:/[\w.-]+)*\.bin',name) and '..' not in name
                and row['encrypted'] in ('false',False) and int(row['offset'],16)==addr
                and mapping[row['offset']]==name,'清单文件、地址或加密状态不符合要求。')
        f=(path.parent/name).resolve(strict=True)
        require(f.is_relative_to(path.parent),'拒绝工程外部文件。')
        blobs.append((addr,name,read(f,16<<20)))
    boot,part,app=[x[2] for x in blobs]
    require(len(boot)<=OFFSETS[1] and app[32:36]==bytes.fromhex('3254cdab')
            and boot[32:36]!=app[32:36],'应用与引导文件类型或长度不符。')
    for b in (boot,app):
        require(image(exe,b,device)==device['mb'],'镜像头与设备容量不同。')
    require(settings['flash_mode']=={2:'dio',0:'qio'}.get(boot[2]) and
            settings['flash_freq']=={0:'40m',15:'80m'}.get(boot[3]&15),'引导参数和清单不同。')
    table(part,device['mb']<<20,len(app))
    return '芯片、容量、镜像、地址及分区核对通过。未验证外设引脚或发布者身份。',blobs

def program(exe,device,files):
    with tempfile.TemporaryDirectory() as d:
        args=['--port',device['port'],'--baud','115200','--chip',device['chip'].lower().replace('-',''),'--connect-attempts','2','write-flash']
        for i,(address,_,b) in enumerate(files):
            name=f'part{i}.bin'
            (Path(d)/name).write_bytes(b)
            args.extend([hex(address),name])
        call(exe,args,d,240)

def confirm(text):
    # System modal, default No. No JS flag can replace the operator's decision.
    return ctypes.windll.user32.MessageBoxW(None,text,'ForgeLab · 确认写入实物',0x134|0x10000)==6

def observe_console(port):
    """A fixed signature check. No arbitrary serial traffic is returned to the UI."""
    require(port in devices() and re.fullmatch(r'COM[1-9]\d{0,4}',port),'端口已变化，请重新识别。')
    script=r"""
    $ErrorActionPreference='Stop'
    $p=[System.IO.Ports.SerialPort]::new($env:FORGELAB_TEST_PORT,115200)
    $p.ReadTimeout=550
    try {
        $p.Open()
        $p.DiscardInBuffer()
        $t=[Diagnostics.Stopwatch]::StartNew()
        $first=-1
        while ($t.ElapsedMilliseconds -lt 11500) {
            try {$line=$p.ReadLine()} catch [TimeoutException] {continue}
            if ($line.Trim() -ceq 'ForgeLab ESP32-S3 USB console OK') {
                if ($first -ge 0) { Write-Output ($t.ElapsedMilliseconds-$first);break }
                $first=$t.ElapsedMilliseconds
            }
        }
    } finally {$p.Dispose()}
    """
    shell=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    p=subprocess.run([str(shell),'-NoProfile','-NonInteractive','-Command',script],
        env=dict(os.environ,FORGELAB_TEST_PORT=port),capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,timeout=18)
    require(not p.returncode,'端口未能读取，请检查连接及串口占用。')
    raw=p.stdout.strip()
    require(raw.isdigit(),'未收到两条示例消息。仅此示例支持本检查，请确认端口和程序。')
    return f'收到两条 ForgeLab ESP32-S3 USB console OK，间隔 {int(raw)/1000:.2f} 秒。'

class Station:
    def __init__(self):
        self.device=None
        self.pending=None
        self.phase=(0,"")
        from .serial_monitor import Monitor
        self.monitor=Monitor()

    def progress(self,n,label):
        self.phase=(n,label)

    def run(self,action,port='',ticket='',pick=None):
        if not LOCK.acquire(False):return dict(error='设备正在使用中。')
        try:
            self.progress(0,'')
            if action=='ports':
                self.device=self.pending=None
                return dict(ports=devices())
            if action=='probe':
                self.device=self.pending=None
                self.exe=executable()
                self.device=detect(self.exe,port)
                return dict(device=self.device[0])
            require(self.device is not None and self.device[0]['port']==port,'请重新识别实物。')
            info=self.device[0]
            if action in ('backup','restore','update'):
                from .app_snapshot import snapshot,stage
                self.pending=None
                path=pick()
                require(path,'已取消。')
                self.progress(1,'确认端口和设备身份')
                require(detect(self.exe,port)==self.device,'设备已变化，请重新识别。')
                if action=='backup':
                    return snapshot(self.exe,self.device,path,self.progress)
                header,files,fingerprint=stage(self.exe,self.device,path,action=='restore',self.progress)
                key=secrets.token_hex(16)
                title='恢复应用备份' if action=='restore' else '仅更新应用'
                details=[title+' · '+Path(path).name,'0x10000 · '+str(len(files[0][2]))+' B','应用 SHA-256 · '+fingerprint]
                self.pending=key,files,details,header
                return dict(message='只覆盖 factory 应用，不改分区表、引导区或 NVS。',details=details,ticket=key)
            if action=='observe':
                require(info['chip']=='ESP32-S3','此项仅用于 S3 USB 示例。')
                self.pending=None
                return dict(message=observe_console(port))
            if action=='inspect':
                self.pending=None
                path=pick()
                require(path,'已取消。')
                msg,files=load(self.exe,path,info)
                details=[f"0x{a:04X}  {n}  {len(b)} B  ·  {hashlib.sha256(b).hexdigest()[:12]}" for a,n,b in files]
                key=secrets.token_hex(16) if files else ''
                if key:self.pending=key,files,details
                return dict(message=msg,details=details,ticket=key)
            require(action=='write' and self.pending and self.pending[0]==ticket,'请先重新核对完整工程。')
            _,files,details,*binding=self.pending
            self.pending=None
            warning=(f"{port} · {info['chip']} · {info['mb']} MB\n"+'\n'.join(details)+
                     '\n\n将擦除并重写对应扇区，原程序会丢失，旧数据可能无法访问。请确认板卡、供电、备份和程序来源。不要换板或断电。\n是否确认现在写入？')
            if not confirm(warning):return dict(message='已取消，没有写入。请重新选包后再试。')
            require(detect(self.exe,port)==self.device,'设备身份已变化，请重新识别。')
            try:
                if binding:
                    from .app_snapshot import commit
                    commit(self.exe,self.device,binding[0],files,self.progress)
                else:
                    self.progress(2,'正在写入三文件，请勿断开')
                    program(self.exe,info,files)
                    self.progress(4,'工具返回成功')
            finally:self.device=None
            return dict(message='esptool 已完成写入。请按工程说明检查实际启动结果。',done=True)
        except ValueError as exc:
            return dict(error=str(exc) if type(exc)==ValueError and not str(exc).startswith('invalid literal') else '清单格式错误。')
        except Exception:
            return dict(error='无法读取设备、清单或工具，请核对文件和端口后重试。')
        finally:LOCK.release()
