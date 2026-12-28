"""Local PlatformIO builds. Only reviewed archive profiles can start a build."""
import configparser
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time
from src.intake.bom_file import _archive

THREE = '0360d7cf75dd1ac5f5a5c88517f1e617db691e55f8566fb613242e11796b3ed3'
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def tool():
    local = Path.home()/'.platformio/penv/Scripts/platformio.exe'
    if local.is_file():
        return str(local)
    for d in os.environ.get('PATH', '').split(os.pathsep):
        if Path(d).is_absolute():
            p = Path(d)/'platformio.exe'
            if p.is_file():
                return str(p)
    return ''


def check(blob):
    with _archive(blob) as z:
        paths = [p for p in z.namelist() if p.split('/')[-1].lower()=='platformio.ini'
                 and not re.search(r'(^|/)(\.pio|examples?|lib|tests?)/',p,re.I)]
        if len(paths)!=1 or z.getinfo(paths[0]).file_size>65536:
            raise ValueError('请核对唯一的 PlatformIO 工程入口')
        root=paths[0][:-len('platformio.ini')]
        cfg=configparser.ConfigParser(interpolation=None,inline_comment_prefixes=(';',))
        cfg.read_string(z.read(paths[0]).decode('utf-8-sig'))
        env=cfg.get('platformio','default_envs',fallback='').strip()
        choices=[k[4:] for k in cfg if re.fullmatch(r'env:[\w.-]{1,60}',k)]
        if not env and len(choices)==1:
            env=choices[0]
        if env not in choices:
            raise ValueError('工程包含多个目标，无法确定主板。请对照作者说明。')
        section=cfg['env:'+env]
        deps=section.get('lib_deps','').strip().splitlines()
        digest=hashlib.sha256(blob).hexdigest()
        known=digest==THREE and env=='lolin_c3_mini'
        if known:
            base=root+'.pio/libdeps/'+env+'/Button2/'
            meta=json.loads(z.read(base+'.piopm'))
            if (meta['name'],meta['spec']['owner'],meta['version'])!=('Button2','lennarthennigs','2.0.0'):
                raise ValueError('随包库版本不一致')
        return dict(env=env,board=section.get('board','')[:64],count=len(deps),known=known,
                    digest=digest,filesystem=any(p.startswith(root+'data/') and not p.endswith('/') for p in z.namelist()))


def prepare(blob,path,compat):
    profile=check(blob)
    if not profile['known']:
        raise ValueError('这份工程尚未通过自动构建检查')
    with _archive(blob) as z:
        base='v1.1.0_THREE/'
        ini=configparser.ConfigParser(interpolation=None,inline_comment_prefixes=(';',))
        ini.read_string(z.read(base+'platformio.ini').decode())
        del ini['env:esp32s3']
        if compat:
            sec=ini['env:lolin_c3_mini']
            sec['lib_ldf_mode']='chain+'
            sec['build_flags']+='\n-I.pio/libdeps/lolin_c3_mini/U8g2/src'
            sec['lib_deps']=sec['lib_deps'].replace('lennarthennigs/Button2@2.0.0','').replace('NimBLE-Arduino','h2zero/NimBLE-Arduino@1.4.3').replace('max22/ESP32-BLE-MIDI @ ^0.2.2','').replace('t-vk/ESP32 BLE Keyboard@^0.3.2','t-vk/ESP32 BLE Keyboard@0.3.2').replace('Arduino@^1.2.3','Arduino@1.2.8').replace('PNGdec@^1.0.1','PNGdec@1.0.1')
        with (path/'platformio.ini').open('x',encoding='utf8') as dst:
            ini.write(dst)
        for member in z.namelist():
            if not member.startswith(base) or member.endswith('/'):
                continue
            filename=member[len(base):]
            vendor='.pio/libdeps/lolin_c3_mini/Button2/'
            if compat and filename.startswith(vendor):
                filename='lib/Button2/'+filename[len(vendor):]
            if not filename.startswith(('src/','include/','lib/','data/')) and filename!='partition_custom.csv':
                continue
            dest=path/filename
            if not filename.startswith('data/') and dest.suffix.lower() not in ('.c','.cpp','.cc','.h','.hpp','.inc','.csv','.json','.properties'):
                continue
            if not dest.resolve().is_relative_to(path.resolve()):
                raise ValueError('文件越界')
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(member))


def verify96(results):
    """Inspect actual artifacts from this build, never infer flash addresses for the UI."""
    import struct
    from src.agent_lab.esp_station import CHIPS
    def require(ok):
        if not ok:
            raise ValueError('构建输出与工程配置不一致，停止导出。')
    for name in ('firmware.bin','bootloader.bin'):
        data=results[name]
        require(len(data)>36 and data[0]==0xe9 and CHIPS.get(int.from_bytes(data[12:14],'little'))=='ESP32-C3')
    require(len(results['bootloader.bin'])<=0x8000)
    table=results['partitions.bin']
    require(len(table)==3072)
    entries=[]
    for i in range(0,len(table),32):
        if table[i:i+2]==b'\xeb\xeb':
            require(table[i+16:i+32]==hashlib.md5(table[:i],usedforsecurity=False).digest())
            break
        magic,kind,sub,start,size,label,flags=struct.unpack_from('<HBBII16sI',table,i)
        require(magic==0x50aa and not flags)
        entries.append((kind,sub,start,size))
    else:
        require(False)
    require(entries==[(1,2,0x9000,0x5000),(1,0,0xe000,0x2000),
                      (0,16,0x10000,0x160000),(0,17,0x170000,0x160000),
                      (1,130,0x2d0000,0x130000)])
    require(len(results['firmware.bin'])<=entries[2][3])
    require(len(results['littlefs.bin'])==entries[-1][3])


def diagnosis(log):
    if 'undefined reference' in log and 'Arduino_GFX::setFont' in log:
        return '显示库编译时未找到 U8g2 字体接口。','Arduino_GFX::setFont 链接失败，核对 U8g2 头文件路径'
    if 'esp32-hal-periman.h' in log:
        return '显示库和 Arduino 内核版本不一致。请核对 GFX 库版本。','Arduino ESP32-C3 GFX 缺少 esp32-hal-periman.h'
    if 'PNGDRAW' in log and 'invalid conversion' in log:
        return 'PNG 解码库回调类型改变，请核对 PNGdec 版本。','Arduino PNGdec PNGDRAW 回调 void 和 int 不匹配'
    if 'UnknownPackageError' in log and 'ESP32-BLE-MIDI' in log:
        return '依赖清单中的 MIDI 库无法获取。','PlatformIO 未找到 ESP32-BLE-MIDI'
    if 'UnknownPackageError' in log and 'Button2' in log:
        return ('仓库没有找到 Button2 2.0.0。作者包内有相同版本，可在临时副本中改用随包库。',
                'PlatformIO / Arduino ESP32-C3：UnknownPackageError lennarthennigs/Button2@2.0.0。随包库元数据匹配 2.0.0。')
    if re.search(r'HTTPClientError|ConnectionError|Network is unreachable|Read timed out|Max retries exceeded',log):
        return '下载中断，请检查网络后重试。','PlatformIO 下载依赖失败，网络连接异常。'
    if 'too large' in log:
        return '程序超出分区，先核对作者分区表，不要写入。','PlatformIO 程序超过应用分区。'
    miss=re.search(r'fatal error:\s*([\w.+-]{1,45}\.h): No such file',log)
    if miss:
        return '缺少 '+miss[1]+'，请核对对应依赖和作者版本。','PlatformIO Arduino ESP32-C3 缺少头文件 '+miss[1]
    return '编译没有通过，检查首条错误以及库的版本。','PlatformIO Arduino ESP32-C3 编译失败，依赖和接口需要核对。'


class Build:
    def __init__(self):
        self.lock=threading.Lock()
        self.state={}
        self.stop=threading.Event()
        self.artifacts={}
        self.key=None

    def update(self,**kw):
        with self.lock:
            self.state.update(kw)

    def dispatch(self,key,blob,op):
        with self.lock:
            if self.key==key and op=='status':
                return dict(self.state)
            if self.key==key and op=='cancel':
                self.stop.set()
                return dict(self.state)
            if self.state.get('busy'):
                return dict(busy=True,phase='等待',msg='正在处理另一项构建')
            if op not in ('status','start','retry','inspect'):
                return {}
            self.key=key
            self.stop.clear()
            self.artifacts={}
            self.state=dict(phase='检查',busy=True,msg='正在识别工程与本机工具…')
            threading.Thread(target=self.run,args=(blob,op),daemon=True).start()
            return dict(self.state)

    def run(self,blob,op):
        try:
            profile=check(blob)
            self.update(**profile)
            exe=tool()
            if not exe:
                self.update(phase='缺少工具',msg='请先安装 PlatformIO Core，安装后重新检查。')
                return
            version=subprocess.check_output([exe,'--version'],timeout=18,creationflags=NO_WINDOW,stderr=subprocess.STDOUT).decode('utf8','replace')
            match=re.search(r'PlatformIO Core, version ([\d.]+)',version)
            if not match:
                raise ValueError()
            self.update(version=match[1])
            if not profile['known']:
                self.update(phase='需核对',msg='已识别环境。当前版本仅自动构建经过检查的源码包，请使用下方手动步骤。')
                return
            if op not in ('start','retry'):
                self.update(phase='就绪',msg='按作者默认配置编译。只在临时目录安装项目库，不连接设备。')
                return
            with tempfile.TemporaryDirectory(prefix='fl96-') as tmp:
                path=Path(tmp)
                prepare(blob,path,op=='retry')
                self.update(compat=op=='retry')
                for phase,args in [('安装依赖',['pkg','install']),('编译',['run','-j',str(min(10,os.cpu_count() or 2))]),('打包资源',['run','-t','buildfs'])]:
                    if self.stop.is_set():raise InterruptedError()
                    self.update(phase=phase,msg='正在准备 '+profile['env'])
                    if not self.command(path,exe,args+['-e',profile['env']]):return
                if self.stop.is_set():raise InterruptedError()
                out=path/'.pio/build'/profile['env']
                results={}
                for name in ('firmware.bin','bootloader.bin','partitions.bin','littlefs.bin'):
                    results[name]=(out/name).read_bytes()
                app=results['firmware.bin']
                verify96(results)
                if self.stop.is_set():raise InterruptedError()
                self.artifacts=results
                self.update(phase='完成',size=len(app),sha=hashlib.sha256(app).hexdigest(),
                            msg='编译通过。C3 应用文件已生成，尚未烧录。')
        except InterruptedError:
            self.update(phase='已停止',msg='已停止，未写入设备。' if self.stop.is_set() else '构建超时，已停止，未写入设备。')
        except Exception as exc:
            self.update(phase='未完成',msg=str(exc) if type(exc)==ValueError and str(exc).startswith(('请核对','工程包含','构建输出')) else '检查工具、源码压缩包和可用空间后重试。')
        finally:
            self.update(busy=False)


    def command(self,path,exe,args):
        log=path/'build.log'
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(('PLATFORMIO_','SCONS','PYTHON'))}
        env.update(PLATFORMIO_SETTING_ENABLE_TELEMETRY='no',PYTHONIOENCODING='utf-8')
        end=time.monotonic()+900
        with log.open('wb') as stream:
            proc=subprocess.Popen([exe,*args],cwd=path,stdout=stream,stderr=subprocess.STDOUT,
                                  stdin=subprocess.DEVNULL,creationflags=NO_WINDOW,env=env)
            while proc.poll() is None:
                if self.stop.wait(.5) or time.monotonic()>end:
                    subprocess.run([str(Path(os.environ['SystemRoot'])/'System32/taskkill.exe'),'/T','/F','/PID',str(proc.pid)],
                                   creationflags=NO_WINDOW,capture_output=True)
                    proc.wait(timeout=10)
                    raise InterruptedError()
                with log.open('rb') as src:
                    src.seek(max(0,log.stat().st_size-4096))
                    lines=src.read().decode('utf8','replace').splitlines()
                for line in reversed(lines):
                    if line.startswith(('Library Manager: Installing ','Compiling ','Linking ','Building ','Downloading ','Unpacking ','Archiving ')):
                        text=line.replace('Library Manager: Installing ','正在安装 ').replace('Compiling ','正在编译 ').replace('Downloading ','下载 ').replace('Unpacking ','解压 ')
                        self.update(msg=text[:108])
                        break
        if proc.returncode:
            text=log.read_text('utf8','replace')
            msg,brief=diagnosis(text)
            self.update(phase='需要处理',msg=msg,brief=brief,fix='Button2' in brief and not self.state.get('compat'))
            return False
        return True

    def save(self,host,key):
        import webview
        import zipfile
        with self.lock:
            files=self.artifacts
            if key!=self.key or self.state.get('phase')!='完成' or not files:return '请先完成编译'
            manifest={k:self.state[k] for k in ('env','board','digest','version','compat','sha')}
        dest=host._main.create_file_dialog(webview.FileDialog.SAVE,save_filename='3Plus-C3-build.zip')
        if not dest:return '已取消'
        path=Path(dest if isinstance(dest,str) else dest[0])
        if path.suffix.lower()!='.zip' or ':' in path.name:return '请使用 ZIP 文件'
        if key!=self.key or self.artifacts is not files or key[0]!=host.state.get('id'):return '项目已变更'
        with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED) as archive:
            for name,data in files.items():
                archive.writestr(name,data)
            manifest['files']={n:hashlib.sha256(v).hexdigest() for n,v in files.items()}
            archive.writestr('build.json',json.dumps(manifest,indent=2))
        return '已保存应用、引导程序、分区表、资源和构建记录。'
