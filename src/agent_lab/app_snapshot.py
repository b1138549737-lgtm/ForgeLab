"""Factory app snapshots. No NVS, keys, eFuses, or arbitrary address input."""
import ctypes as c
import hashlib
import struct
import tempfile
import time
from pathlib import Path
from . import esp_station as esp

BASE=0x10000
MAX_SIZE=16<<20

class Blob(c.Structure):
    _fields_=[('size',c.c_uint32),('data',c.c_void_p)]

def protect(data,decode=False):
    raw=c.create_string_buffer(data)
    incoming=Blob(len(data),c.addressof(raw))
    out=Blob()
    api=c.windll.crypt32
    fn=api.CryptUnprotectData if decode else api.CryptProtectData
    esp.require(fn(c.byref(incoming),None,None,None,None,1,c.byref(out)),
                '备份损坏或不属于本 Windows 账户。')
    try:return c.string_at(out.data,out.size)
    finally:c.windll.kernel32.LocalFree(c.c_void_p(out.data))

def digest(b):return hashlib.sha256(b).digest()

def binding(device,header):
    info,identifier=device
    return digest(f"{info['chip']}:{info['mb']}:{identifier}".encode()+header)

def seal(device,header,app):
    return b'FLAPP1'+protect(binding(device,header)+digest(app)+app)

def unseal(device,header,data):
    esp.require(data.startswith(b'FLAPP1'),'请选择 ForgeLab 应用备份。')
    raw=protect(data[6:],True)
    esp.require(len(raw)>64 and raw[:32]==binding(device,header),'备份与设备、引导区或分区表不符。')
    esp.require(digest(raw[64:])==raw[32:64],'备份摘要校验失败。')
    return raw[64:]

def transfer(exe,device,offset,size,expected=None):
    info,_=device
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'app.bin'
        args=['--chip',info['chip'].lower().replace('-',''),'--port',info['port'],'--baud','460800','--connect-attempts','3']
        time.sleep(1.2)
        if expected is not None:
            path.write_bytes(expected)
            esp.call(exe,args+['verify-flash',hex(offset),path.name],folder,240)
            return
        esp.call(exe,args+['read-flash',hex(offset),hex(size),path.name],folder,420)
        data=esp.read(path,size)
        esp.require(len(data)==size,'读回长度不足，停止。')
        return data

def layout(exe,device):
    header=transfer(exe,device,0,0x8c00)
    part=header[0x8000:]
    esp.table(part,device[0]['mb']<<20,1)
    size=next(struct.unpack_from('<I',part,i+8)[0] for i in range(0,3072,32)
              if part[i:i+4]==b'\xaaP\0\0')
    esp.require(0<size<=MAX_SIZE,'应用分区超过限制。')
    return header,size

def app_image(app):
    esp.require(len(app)>=36 and app[0]==233 and app[23]==1 and app[32:36]==b'\x32\x54\xcd\xab',
                '不支持该应用格式，仅支持未加密且带验证哈希的标准 ESP-IDF 应用。')
    pos=24
    for _ in range(app[1]):
        esp.require(pos+8<=len(app),'段表越界。')
        pos+=8+struct.unpack_from('<I',app,pos+4)[0]
    end=(pos//16+1)*16+32
    esp.require(end<=len(app) and digest(app[:end-32])==app[end-32:end],'应用摘要无效。')
    return app[:end]

def snapshot(exe,device,path,progress):
    path=Path(path)
    esp.require(path.suffix.lower()=='.flapp' and not path.exists(),'请选择新的 .flapp 文件，不覆盖旧备份。')
    progress(1,'核对引导区和分区表')
    header,size=layout(exe,device)
    progress(2,f'读取 factory 应用分区 · {size//1024} KiB')
    app=transfer(exe,device,BASE,size)
    img=app_image(app)
    esp.image(exe,img,device[0])
    progress(3,'与实板逐区校验')
    transfer(exe,device,BASE,size,app)
    time.sleep(1.2)
    esp.require(esp.detect(exe,device[0]['port'])==device,'设备变化，停止。')
    packed=seal(device,header,app)
    progress(4,'加密保存并重新打开验证')
    with path.open('xb') as f:f.write(packed)
    esp.require(unseal(device,header,path.read_bytes())==app,'保存后复核失败。')
    return dict(message='应用备份已验证 · '+path.name,details=[f'0x10000 · {size} 字节','应用 SHA-256 · '+digest(img).hex(),'仅同一设备、原引导区及当前 Windows 账户可恢复。'])

def stage(exe,device,path,restore,progress):
    progress(1,'读取现有分区布局')
    header,size=layout(exe,device)
    progress(2,'验证目标程序及地址范围')
    if restore:
        app=unseal(device,header,esp.read(Path(path),MAX_SIZE+65536))
        esp.require(len(app)==size,'应用分区长度变化。')
        img=app_image(app)
    else:
        esp.require(Path(path).name=='flasher_args.json','应用更新需要完整的 ESP-IDF 清单。')
        _,files=esp.load(exe,path,device[0])
        boot,partition,img=[f[2] for f in files]
        esp.require(header[0x8000:]==partition and header[:len(boot)]==boot,'引导程序或分区表不同，不能只更新应用。')
        esp.require(len(img)<=size,'应用过大。')
        app=img
    esp.image(exe,img,device[0])
    progress(3,'等待本人确认，未写入')
    return header,[(BASE,'factory.bin',app)],digest(img).hex()

def commit(exe,device,header,files,progress):
    esp.require(len(files)==1 and files[0][0]==BASE,'仅允许应用分区。')
    progress(1,'重查设备与引导区')
    current,size=layout(exe,device)
    esp.require(current==header and len(files[0][2])<=size,'分区或引导区已变化。')
    time.sleep(1.2)
    esp.require(esp.detect(exe,device[0]['port'])==device,'设备已变更。')
    time.sleep(1.2)
    progress(2,'正在写入应用，请勿拔线')
    esp.program(exe,device[0],files)
    progress(3,'已写入，正在校验实板')
    transfer(exe,device,BASE,len(files[0][2]),files[0][2])
    progress(4,'应用校验完成，请查看串口')
