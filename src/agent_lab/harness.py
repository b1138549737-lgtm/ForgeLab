"""Conservative quantity accounting for board-to-board interface footprints."""
import io
import re
import zipfile

CATALOG={
 ('C404113','3183-10200P1T'):('36P · 1.00 mm 直插卡座','https://www.umaxconn.com/Products/info.aspx?itemid=1355'),
 ('C841669','APCI0113-P001A'):('M.2 M Key · 0.50 mm · H4.8','https://www.lcsc.com/product-detail/C841669.html'),
 ('C404109','3183-10110P1T'):('36P · 1.00 mm 直插卡座','https://www.lcsc.com/product-detail/C404109.html')
}


def display_calls(blobs):
    result=[]
    for blob in list(blobs.values())[:5]:
        if not isinstance(blob,bytes) or not blob.startswith(b'PK'):continue
        try:
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                for m in z.infolist()[:1600]:
                    if not re.fullmatch(r'(?:[\w-]+/)?src/main\.(?:cpp|c)',m.filename) or m.file_size>300000:continue
                    text=z.read(m).decode('utf8','ignore')
                    for i,line in enumerate(text.splitlines(),1):
                        line=line.strip()
                        if re.fullmatch(r'#include\s+<Adafruit_\w+\.h>|(?:matrix|led|display|tft|lcd|gfx)\w*\.(?:begin|init|drawPixel|show|setRotation|clearDisplay)\([\w ,]*\);',line,re.I):
                            result.append([m.filename+' L'+str(i),line])
                            if len(result)>=10:return result
        except (OSError,RuntimeError,ValueError,zipfile.BadZipFile):
            continue
    return result


def geometry(batch):
    return {tag:{p['ref']:p.get('pads',[]) for p in entry[3].get('points',[]) if p.get('ref')}
            for tag,entry in (batch[1] if batch else {}).items() if entry[3]}


def classify(model,pkg,pads,number):
    drilled=bool(pads) and all(len(p)>8 and p[8] for p in pads)
    faces={p[1] for p in pads if len(p)>1}
    if len(pads)>=20 and faces=={1,2} and all(len(p)>8 and not p[8] for p in pads):
        return 'hold','双面无孔焊盘，疑似板边触点。核实板边图，暂不加购插座。'
    if not pads:return 'hold','缺少焊盘证据。'
    if number and drilled and len(pads)==number:return 'slot','直插位置，核对防呆柱及板厚。'
    if 'SMD' in pkg and faces=={1}:return 'slot','贴片位置，核对键位、安装高度和固定件。'
    return 'hold','需复核封装与安装方向。'


def enrich(report,lib,counts,batch):
    board_pads=geometry(batch)
    links=report['links']
    anchors={(r['a'],r['x']) for r in links}|{(r['b'],r['y']) for r in links}
    rows=[];flags=[];support=[]
    materials=' '.join(report['materials'])
    for tag,mult in counts.items():
        if not mult:continue
        for name,model,value,pkg,code,num,refs,*_ in getattr(lib,'board_rows',{}).get(tag,[]):
            spec,url=CATALOG.get((code,model),('',''))
            pins=re.search(r'(\d+)P-P(\d+\.\d+)',pkg)
            refset=re.split('[,，、 ]+',refs)
            if not (spec or name=='M.2' or re.search('排针|排母|DW254|B2B|FPC|插座|连接器',model+name) or any(re.fullmatch('CARD[0-9]+|PCIE|CN[0-9]+',r) for r in refset)):continue
            if not spec and pins:spec=pins[1]+'P · '+pins[2]+' mm（封装标注）'
            relevant=any((tag,r) in anchors for r in refset)
            if not relevant and not spec and name!='M.2':continue
            results=[classify(model,pkg,board_pads.get(tag,{}).get(ref,[]),int(pins[1]) if pins else 0) for ref in refset]
            status,reason=results[0]
            if len(set(results))!=1 or len(refset)!=int(num) or len(set(refset))!=len(refset):
                status,reason='hold','装位数量或焊盘不一致，需逐项核对。'
            if '长排针' in materials and ('-F_' in pkg or '排母' in model):
                status,reason='hold','作者另要求长排针，不能将两端母座位置直接当作采购量。核对公母、针长和板间距。'
            if not url or not relevant:status='hold'
            rows.append(dict(tag=tag,refs=refs,model=model or name,code=code,spec=spec or pkg,qty=int(num)*mult,status=status,reason=reason,url=url))
    if '长排针' in materials:
        flags.append('另核长排针，按实际板间接口成对确认；两侧同名焊位不等于两套线束。')
    if 'B2B' in materials:
        flags.append('作者指定板对板连接器。缺两端料号、间距、合高和定位图，先索取两板源文件，不按普通排线采购。')
    if any('板边' in r['reason'] for r in rows):
        flags.append('板边触点与插槽是直插候选。核对板厚、缺口和对应插槽；不能由接口外形推断兼容标准总线。')
    src=report['source']
    for pattern,label in [(r'LCD_Init\(','LCD 初始化'),(r'wifista_config\(','Wi-Fi 配置'),(r'RTC_Init\(','RTC 初始化'),('IS31FL3731','IS31FL3731 驱动引用'),(r'\.drawPixel\(','像素绘制')]:
        hit=next((item for item in src if re.search(pattern,item[1],re.I)),None)
        if hit:support.append(label+' · '+hit[0])
    report.update(connectors=rows,harness=flags,capabilities=support)
    return report
