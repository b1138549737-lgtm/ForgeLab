"""Keep author evidence distinct from interpretation. No electrical approval."""
import io
import re
import zipfile
from math import dist


def snapshot(model):
    return {p['ref']:{str(x[0]):x[2:4] for x in p.get('pads',[]) if len(x)>=4}
            for p in model.get('points',[]) if re.fullmatch('K[0-9]+',p.get('ref',''))}


def srd_layout(pads):
    try:
        mm=lambda a,b:dist(pads[a],pads[b])*.254
        return (len(pads)==5 and all(abs(mm(a,b)-d)<.24 for a,b,d in
            [('1','4',12),('2','3',12),('1','2',12.2),('4','3',12.2),
             ('5','1',6.325),('5','4',6.325),('5','2',15.415),('5','3',15.415)]))
    except (ValueError,TypeError,KeyError):
        return False


def source(lib):
    blobs=getattr(lib,'fw_blobs',{})
    if len(blobs)!=1:return {}
    out={}
    try:
        with zipfile.ZipFile(io.BytesIO(next(iter(blobs.values())))) as z:
            for f in z.infolist():
                key=f.filename.split('/')[-1]
                if key not in ('relay.c','SM.c','AD.c','main.c'):continue
                if key in out or f.file_size>160000:return {}
                out[key]=re.sub(r'/\*.*?\*/|//[^\r\n]*|\s+','',z.read(f).decode('latin1'),flags=re.S)
    except (ValueError,TypeError,OSError,RuntimeError,zipfile.BadZipFile):
        return {}
    return out


def trace(lib,pins,src):
    tables=getattr(lib,'schematic_nets',{})
    tags=list(getattr(lib,'purchase_nets',{}))
    if len(tags)!=1 or not pins:return []
    tag=tags[0]
    sch=tables.get(tag,{})
    pads=getattr(lib,'relay_pads',{}).get(tag,{})
    relays={s.strip() for r in getattr(lib,'board_rows',{}).get(tag,[])
            if re.search('SRD-(DC5V|05VDC)-SL-C',r[0]+' '+r[1],re.I) for s in r[6].split(',')}
    def refs(prefix):
        return [(r,p) for r,p in pins.items() if re.fullmatch(prefix+r'\d+',r) and sch.get(r)==p]
    paths=[]
    for k,v in refs('K'):
        if k not in relays or not srd_layout(pads.get(k,{})):continue
        if v.get('5')!='+5V' or v.get('4')!='+5V' or not v.get('2') or not v.get('1'):continue
        ports=[p for p,w in refs('P') if w.get('1')=='GND' and w.get('2')==v['2']]
        if len(ports)!=1:continue
        path=ports[0]+' ↔ '+k+' 公共端 +5V'
        for q,t in refs('Q'):
            if t.get('3')!=v['1'] or not t.get('1'):continue
            for r,h in refs('R'):
                if h.get('1')!=t['1'] or not re.fullmatch('PA[0-9]+',h.get('2','')):continue
                pin=h['2']
                m=re.search(r'voidRelay(\d+)_Set\([^)]*\)\{GPIO_WriteBit\(GPIOA,GPIO_Pin_'+pin[2:]+',',src.get('relay.c',''))
                if m:path+=' · Relay'+m[1]+' → '+pin+' → '+r+' → '+q
        paths.append(path)
    return sorted(paths)


def annotate(kit,lib,pins,body):
    src=source(lib)
    paths=trace(lib,pins,src)
    soil=pins.get('土壤湿度',{})
    matched=any(t.get('土壤湿度')==soil for t in getattr(lib,'schematic_nets',{}).values())
    evidence=matched and soil.get('1')=='+5V' and soil.get('4')=='PA1'
    adc=('ADC_Channel_1,2,' in src.get('AD.c','') and 'AD_Value[1]' in src.get('SM.c','')
         and 'GateSM_GetData();' in src.get('main.c',''))
    alerts=[]
    for x in kit.get('lines',[])+kit['materials']:
        info=x['selection']
        info.setdefault('notes',[])
        notes=info['notes']
        info['level']='待核' if notes or x.get('check') else '建议'
        name=x.get('item') or x.get('text') or x.get('model','')
        if info.get('blocked') and '0805' in x.get('pkg','') and any('0603' in s for s in notes):
            info.update(level='警告',author='工程料号 '+x['code']+'，焊盘 '+x['pkg'])
        if any(t in name for t in ('水泵','补光灯','土壤湿度传感器')) and info.get('url') and not info.get('model'):
            info.pop('url',None)
            info.update(hold=True,level='待核')
            notes.append('缺少对应型号，暂不推荐该链接')
        if paths and re.search('12V.*电源',name,re.I) and '触点' in x.get('quote',''):
            info.update(level='待核',hold=True)
            notes.append('作者举例的负载电压不等于另购电源的规格，不向板上端子接入外部 12V。')
            x['item']='负载电源 · 规格待核'
        if '水泵' in name or '补光灯' in name:
            pump='水泵' in name
            info['author']=next((s[:100] for s in re.split('[。；]',body) if '触点' in s and ('水泵' if pump else '补光灯') in s),x.get('quote',''))
            if paths:
                notes.append('原理图与 PCB 对应端点一致，按 SRD 孔位图推断 · '+'；'.join(paths))
                notes.append('未核定各端子的实际用途、负载电流和启动余量，不向端子引入外部 12V。')
            if pump and paths and '12V' in info['author']:
                info.update(level='警告',hold=True,alternative='FIT0910')
                notes.append('12V 泵不能按此 5V 路径直接选用。若改方案，FIT0910 标称 3–6V、150–370mA，仅供比较，尚缺启动电流与扬程验证。')
            else:
                info.update(level='待核')
                notes.append('先核额定电压、功率、断电恢复行为和供电余量。缺少具体型号不表示作者错误。')
        if '土壤湿度' in name and '传感器' in name:
            info['author']=next((s[:105] for s in re.split('[。；]',body) if '电阻式土壤湿度' in s),x.get('quote',''))
            if evidence:
                notes.append('原理图与 PCB 均为 1 脚 +5V，4 脚 PA1。'+('源码 SM.c 读取 ADC 第二顺位。' if adc else '未核固件。'))
                if re.search(r'统一\s*3\.3V\s*供电',body):
                    info.update(level='警告',hold=True,alternative='SEN0193')
                    notes.append('正文另称统一 3.3V 供电。先核原模块在实际供电下的输出上限与 ADC 参考电压。供电 5V 不等于输出 5V。')
                    notes.append('SEN0193 输出 0–3V，属于电容式替代方案，接口和标定需另核，非作者原件。')
            if adc and 'for(uint8_ti=1;i<10;i++)' in src['SM.c'] and 'TempData=TempData/10;' in src['SM.c']:
                notes.append('固件待核 · SM.c 静态检查为累加 9 次后除以 10，影响标定，未修改源码。')
        if info['level']=='警告':
            info['hold']=True
            alerts.append(name.split('，')[0]+' · '+('供电描述与板图冲突' if '土壤' in name else '12V 示例与板图路径不符' if '水泵' in name else '商品封装与焊盘冲突'))
    kit['selection_alerts']=alerts
    return kit
