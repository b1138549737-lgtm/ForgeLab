"""Evidence-first procurement. A quantity always comes from the same row or clause."""
from collections import Counter
import csv
import io
import re
import unicodedata
from .materials import _lines, sanitize_ai_materials
from .discovery import MODEL, DESIGNATOR, TOOL

NAMES={
    "part":("型号","元器件型号","元件型号","器件型号","物料型号","制造商料号","制造商型号","厂家型号","厂商型号","生产商料号","mpn","manufacturerpart","manufacturerpartnumber","manufacturerno","manufacturernumber","model","partnumber","型号规格"),
    "name":("名称","器件","器件名称","元件名称","物料名称","元器件名称","元器件","元件","品名","材料","配件","name","component","item","part","元件名","物品","物料","材料名称","产品名称"),
    "spec":("参数","规格","规格型号","封装规格","规格参数","数值","阻值","值","value","comment","描述","元件值","description","规格描述","参数值","容值"),
    "pkg":("封装","封装名称","footprint","package","封装形式","pcbfootprint"),
    "code":("立创商城商品编号","立创商品编号","立创商城料号","立创器件编号","立创商城器件编号","嘉立创商城编号","商品料号","物料编号","立创编号","立创编码","立创商城编号","立创商城编码","嘉立创编号","立创料号","商品编号","商品编码","物料编码","lcscpart","lcscpartnumber","lcsc","supplierpart","jlcpcbpart","lcscpartno","supplierpartnumber","器件编号"),
    "ref":("位号","元件位号","器件位号","designator","designators","reference","references","reference designator","ref","refdes","标号","元件标号"),
    "qty":("数量","所需数量","qty","quantity","数量个","数量pcs","个数","用量","数量只","单板用量","采购数量","单板数量","个","需求数量","bom数量","pcs","数量颗","件数","数量件","需要数量","数量套","qtypcs"),
    "note":("备注","说明","注释","note","notes","remark","remarks","dnp","是否贴装","是否焊接","装配","贴装","是否安装","mount","populate"),
}

def norm(text):
    return re.sub(r"[\s*#:：./_()（）\-]+","",unicodedata.normalize("NFKC",str(text))).lower()

KEYS={norm(x):key for key,names in NAMES.items() for x in names}
DN = re.compile(r"(?i)(?<![a-z])(?:dnp|dni|do not populate|not fitted|n/?c)(?![a-z])|不贴|不装|不焊|空焊|选配|可选|备用|无需购买|不用买|替代|未装|未焊")
SHORT = {"一":1,"二":2,"两":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9,"十":10}
REF=re.compile(r"([A-Z]{1,6})([1-9]\d{0,4})([A-Z]?)$")
LIMIT=800

def clean(value):
    text=" ".join(str(value if value is not None else "").split())
    if not text or len(text)>1700 or text.startswith(("=","@")):
        return ""
    safe=sanitize_ai_materials(text)
    return "" if "[已隐藏]" in safe or re.search(r"忽略.*指令|系统提示|[<>]|https?[:/]",safe,re.I) else safe

def headers(cells):
    h={}
    for i,c in enumerate(cells):
        k=KEYS.get(norm(c))
        if k:
            if k in h and k in {"ref","qty","part"}:
                return {}
            h.setdefault(k,i)
    return h if ("qty" in h or "ref" in h) and any(k in h for k in ("name","spec","part","code")) else {}

def designators(raw):
    if not raw:
        return []
    out=[]
    for token in re.split(r"[,，、;；\s]+",raw.upper().strip(",，;；、 ")):
        if REF.fullmatch(token):
            out.append(token)
        else:
            m=re.fullmatch(r"([A-Z]{1,6})([1-9]\d{0,4})[-~～至–—]([A-Z]{0,6})([1-9]\d{0,4})",token)
            if not m or (m[3] and m[3]!=m[1]):
                return None
            a,b=int(m[2]),int(m[4])
            if not 0<=b-a<200:
                return None
            out.extend(m[1]+str(n) for n in range(a,b+1))
        if len(out)>300 or len(set(out))!=len(out):
            return None
    return out

def amount(raw):
    m=re.fullmatch(r"(\d{1,4}|[一二两三四五六七八九十])(?:\.0+)?\s*(?:只|个|颗|片|件|块|条|枚|根|套|组|对|pcs?)?",raw,re.I)
    if not m: return None
    return SHORT.get(m[1]) or int(m[1]) or None

def models(text):
    hits = (m.group()+suffix.group() for m in MODEL.finditer(text)
            for suffix in [re.match(r"(?:\.\d+[A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)?",text[m.end():])])
    return list(dict.fromkeys(k for k in hits
        if not re.fullmatch(r"(?i)(?:[a-z]-?\d{1,3}|mp3|mp4|laser\d+)",k) and not DESIGNATOR.fullmatch(k) and not re.fullmatch(r"(?i)(?:usb|type|ver|rev|gpio|pin|i2c|spi|uart|pcb|oled|smd|led|r|c|q|sw|tp|m|p)\d+\w*",k)))

def entry(name,model,count,source,why,*,spec="",package="",code="",ref="",note="",quote="",status=""):
    kind=status or ("待核型号" if not (model or code) else "待核数量" if not count else "有型号和数量")
    return dict(name=name,model=model,qty=count,source=source,basis=why,spec=spec,package=package,
                code=code,ref=ref,note=note,quote=quote,status=kind)

def table_rows(matrix,title):
    h={}
    top=[]
    rows=[]
    positions=Counter()
    refs=[]
    for lineno,cells in enumerate(matrix,1):
        if lineno>LIMIT+30:
            raise ValueError("表格行数超出上限，请拆分为单版清单。")
        new=headers(cells)
        if new:
            top,h=cells,new
            continue
        if not h:
            continue
        def value(key):
            i=h.get(key,len(cells))
            return clean(cells[i]) if i<len(cells) else ""
        name,part,spec,pkg,code,ref,qty,note=(value(k) for k in ("name","part","spec","pkg","code","ref","qty","note"))
        if not qty and not ref and "优惠券" in (name+part+spec+code):
            continue
        if not any((name,part,spec,code)) or any(re.match(r"(?i)^(总计|小计|合计|total|汇总)",v) for v in (name,part,spec)):
            continue
        if not qty and "qty" in h and h["qty"]<len(cells) and str(cells[h["qty"]] or "").strip():
            qty="原值待核"
        if not part and len(models(name+" "+spec))==1:
            part=models(name+" "+spec)[0]
        raw=" | ".join(clean(c) for c in cells if clean(c))
        flags=""
        pins=designators(ref)
        q=amount(qty)
        reason="表内数量 "+qty if qty else "未给数量"
        if not qty and pins:
            q=len(pins)
            reason="按唯一位号统计"
        if pins is None or (qty and q is None) or (q and pins and len(pins)!=q):
            flags="数量冲突或不明"
            reason+=f"，位号 {len(pins)} 个" if pins else "，位号或数量无法核实"
            q=None
        if DN.search(raw) or ("note" in h and
                (note.lower() in {"否","no","false","0"} if norm(top[h["note"]])!="dnp" else note.lower() in {"是","yes","true","1","x"})):
            flags="选配或不装"
        # Price formulas cannot override an independent literal unit count.
        prices={"价格","单价","总价","金额","小计","price","unitprice","totalprice"}
        if any("公式待核" in str(c) and (i>=len(top) or norm(top[i]) not in prices)
               for i,c in enumerate(cells)):
            flags="含公式待核"
            q=None
        if part and (part.lower() in ("-","tbd","n/a","无","未定") or part.isdigit() or DESIGNATOR.fullmatch(part)):
            part=""
        if part and (not re.search(r"[A-Za-z]",part) or not re.search(r"\d",part)
                     or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{2,60}",part)
                     or re.fullmatch(r"(?i)\d+x\d+mm.*|[a-z]-?\d{1,3}",part)):
            spec=spec or part
            part=""
        if code and not re.fullmatch(r"[a-zA-Z0-9][-_.a-zA-Z0-9]{2,35}",code):
            code=""
        rows.append(entry(name,part,q,f"{title} · 第 {lineno} 行",reason,spec=spec,package=pkg,
                          code=code,ref=ref,note=note,quote=raw,status=flags))
        refs.append(pins or [])
        positions.update(pins or [])
    for row,pins in zip(rows,refs):
        if any(positions[p]>1 for p in pins):
            row.update(status="位号重复",qty=None,basis="同表其他行也含该位号，需核对后再计数")
    return rows

def inline_rows(body,origin="公开说明"):
    """Only accept a named device and an explicit count in a short unambiguous clause."""
    rows=[]
    seen=set()
    for index,line in enumerate(_lines(body),1):
        text=clean(line)
        if not text: continue
        for piece in re.split(r"[。；;！？!\n]",text):
            excluded=DN.search(piece) or re.search(r"不含|不需要|不提供|不要|没有|可用.+代替|可替换|例如|举例|不要买",piece)
            for ss in re.split(r"[,，、]",piece):
                s=ss.strip()
                if not 3<=len(s)<=112 or TOOL.search(s) or re.search(
                    r"烧录|固件|代码|下载|驱动程序|引脚|管脚|提示音|音频文件|引出|接口数|接线|GPIO|可接|支持|最多|最少|大约|至少|或者|至多|约\d|[~～±]|每秒|通道|串口号|版本号|使用寿命|[0-9][-至]\d",s,re.I):
                    continue
                s=re.sub(r"^\s*\d+[.、]\s*(?!\d)","",s)
                hits=models(re.sub(r"([a-zA-Z0-9])(?:[xX×*])\s*\d{1,3}\s*$",r"\1",s))
                if len(hits)!=1: continue
                m=hits[0]
                # Do not turn flash/RAM sizes, voltages, pack sizes or dimensions into unit counts.
                quantity_text=s.replace(m," ",1)
                counts=re.findall(r"(?:[×*✕xX]|数量[：:\s]*)\s*(\d{1,3})\s*(?:只|个|颗|片|件|块|条|枚|根|pcs?)?\s*$",quantity_text)
                if len(counts)==1 and re.search(r"(?:\d\s*[mMcC]{1,2}|[1-9]\d+)\s*[xX×*]\d{2,}",s):
                    continue
                if not counts:
                    counts=re.findall(r"(?<![\d.])(\d{1,3}|[一二两三四五六七八九十])\s*(?:只|个|颗|片|件|块|条|枚|根|pcs?\b)",quantity_text,re.I)
                if len(counts)!=1: continue
                q=amount(counts[0])
                if not q or (m.lower(),q) in seen: continue
                if re.search(r"乘|分辨率|[0-9]\s*[x×*]\s*\d+\s*[x×*]|[×*]\s*\d+\s*(?:mm|cm|V|A)",s,re.I):
                    continue
                seen.add((m.lower(),q))
                rows.append(entry("",m,q,f"{origin} · 摘录 {index}","同句明确数量",
                                  quote=s,status="选配或不装" if excluded else ""))
                if len(rows)>=60: break
        if len(rows)>=60: break
    duplicate=Counter(r["model"].lower() for r in rows)
    for row in rows:
        if duplicate[row["model"].lower()]>1:
            row.update(status="同型号多处列数",basis="未自动相加",qty=None)
    return rows

def text_tables(text):
    for delim in ("\t","|",",",";"):
        try:
            data=list(csv.reader(io.StringIO(text),delimiter=delim))
        except csv.Error:
            continue
        if any(headers(row) for row in data[:30]):
            return data
    return []

def sources(body,tables,*,origin="公开说明"):
    result=[]
    for n,matrix in enumerate(tables[:16],1):
        title=f"{origin}表 {n}"
        try:
            rows=table_rows(matrix,title)
        except ValueError:
            continue
        if rows:
            result.append({"title":title,"rows":rows})
    manual=text_tables(body) if not tables else []
    if manual and len(manual)<=LIMIT and (rows:=table_rows(manual,origin)):
        result.append({"title":origin+"表格","rows":rows})
    if not result:
        rows=inline_rows(body,origin)
        if rows: result.append({"title":origin+"数量线索","rows":rows})
    return result

def paired(rows):
    return [r for r in rows if r["status"]=="有型号和数量"]

def export_csv(rows):
    stream=io.StringIO(newline="")
    writer=csv.writer(stream)
    writer.writerow(("名称","型号","规格","封装","物料编码","数量","位号","状态","计数依据","来源","备注","原文"))
    for row in rows:
        values=[str(row[k] or "") for k in ("name","model","spec","package","code","qty","ref","status","basis","source","note","quote")]
        writer.writerow(["'"+s if s.lstrip().startswith(("=","+","-","@")) else s for s in values])
    return stream.getvalue()
