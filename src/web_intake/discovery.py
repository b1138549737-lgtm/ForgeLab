"""Select short, verbatim passages by replication stage across the whole visible article."""
import re
from .materials import _lines, sanitize_ai_materials

# Patterns describe types of evidence, never site slugs, board-specific parts or quantities.
def rx(text):
    return re.compile(text,re.I)


PART = rx(r"主控|处理器|下载针|烧录针|键帽|轴体|卫星轴|隔离座|电感|铜柱|外接天线|单片机|核心板|开发板|模块|芯片|模组|传感器|电机|舵机|灯珠|蜂鸣器|按键|编码器|"
          r"屏幕|显示屏|墨水屏|点阵屏|液晶屏|OLED|LCD|电阻|电容|二极管|晶振|MOS管|电池|排针|排母|"
          r"喇叭|扬声器|接插件|插座|转串口|隔离柱|螺丝|天线|连接线|充电板|功放|麦克风")
MODEL = rx(r"(?<![a-z0-9_.])(?!(?:[vV]\d|[a-e]\d+(?![a-z0-9])))[a-z]{1,9}[-_]?\d{1,6}[a-z0-9]{0,10}(?:[-_][a-z0-9]{1,12}){0,3}(?![a-z0-9_]|\.[a-z])")
DESIGNATOR = rx(r"(?:R|C|U|L|D|Q|J|Y|X|TP|SW|CN|LED|JP|FB|RV|F|K|P|IO|GPIO|PIN)\s*\d+[a-z]?")
BOM = rx(r"物料|料单|元器件|采购|另购|下单|材料表|(?<![a-z])bom(?![a-z])|封装|选购|需购买")
TOOL = rx(r"烙铁|焊台|加热台|热风枪|万用表|示波器|热熔胶|焊锡|助焊剂|螺丝刀|烧录器|下载器|编程器")
FILE = rx(r"附件|压缩包|[.]ioc|[.]ino|[.]uvprojx|[.]sch|[.]kicad_pcb|下载链接|资料包|仓库|源代码|源码|源文件|工程文件|网盘|[.]zip|[.]rar|[.]7z|[.]eprj3|"
          r"gerber|[.]pdf|[.]stl|[.]step|github|gitee|教程|设计图|[.](?:bin|hex|uf2)\b")
ASSEMBLE = rx(r"装配|组装|安装顺序|焊|贴片|极性|引脚|针脚|针序|接线|排线|方向|插入|装上|定位|外壳|固定|对齐|正负极|原理图|丝印")
CAUTION = rx(r"不可|禁止|切勿|千万|不能同时|不要同时|注意.{0,9}(?:极性|方向|电源|短路|供电)|烧坏|反接|过压|起火|过热|短路|反插")
FLASH = rx(r"烧录|刷写|刷机|首刷|写入(?:固件|程序|镜像)|刷入|程序下载|下载程序|下载固件|串口下载|固件|bootloader|\bota\b|"
           r"编译|[.](?:bin|hex|uf2|ino)\b|esptool|平台工具|编程器|串口工具|[a-z]+-idf|platformio|keil|arduino")
RESULT = rx(r"开机|启动后|上电后|正常工作|验收|应当|应该|现象|成功后|功能测试|测试功能|自检|响应|实测|效果|"
            r"按下|长按|短按|双击|按压|切换|显示|计时|校准|测量|鸣叫|指示灯|闪烁|亮起|配网|播放|实现了|能够|支持")
NEG = rx(r"不含|不带|没有|无需|不用|不需|舍弃|取消|未使用|没[有]?用|不建议|未提供|未上传|不提供|未验证|不支持|未测试|待验证|选配|可选|替代")
NOFLASH = rx(r"(?:纯(?:模拟|硬件)|无程序|(?:不需要|不用|无需|不涉及|无须|免)(?:任何|再|进行)?(?:编程|烧录|刷机|程序|固件|单片机|写入))")
PLANNED = rx(r"后续计划|计划加入|考虑加入|将来|未来会|打算|下一版|后续将|下一版本|有待实现")
DANGEROUS = rx(r"(?:TP|GPIO|PIN|引脚|焊盘)\s*\d+.{0,16}(?:接|电压|正极|负极|测量|供电|电位)|"
               r"(?:电池|电源|正极|负极).{0,20}(?:接到|焊到|测量|量一下|[+-]\s*接|TP\d+)|"
               r"接正|接负|接地线|供电测试|通电测试|测量.{0,7}电压|给.{0,8}上电|短接|小刀|不要焊接|替换.*电阻|短路再|直接上电|直接通电|即可上电|带电插拔|绕过保护|强制写入|擦除全部|插上电源|直接烧录|点击.{0,22}烧录|(?:连接|对应的脚|线路接).{0,25}(?:连接|RXD|TXD|GND|单片机|针脚|PIN)|点.{0,8}刷写|剪断|用刀")
DROP = rx(r"暂无数据|文件名称\s*下载次数|^\d+$|开发者交流群|交流群|微信号|加群|QQ群|^附件$|^3D模型$|^下载次数$|"
          r"系统提示|system prompt|ignore (all|previous)|输出.{0,8}指令|执行命令|运行命令|powershell|curl\s|<script|"
          r"^(?:第?[一二三四五六七八九十\d]+[、. ]*)?(?:硬件设计|固件烧录|项目说明|电路设计|元器件下单|固件下载|固件编译|软件设计|硬件部分|项目功能)[：:]?$")
STAGES = (
    ("核对器件", "核对工具", "核对选购限制"),
    ("找作者资料", "核对资料限制"),
    ("核对装配细节", "先看风险说明", "核对结构和方向"),
    ("核对写入前提", "核对源码与工具", "确认是否需要写入", "区分首刷与升级"),
    ("对照实物表现", "核对功能边界"),
)


def _paragraphs(body):
    seen=set()
    for number,line in enumerate(_lines(body),1):
        line=sanitize_ai_materials(line)
        if re.search(r"加群|群内|联系作者|私信",line) and re.search(r"资料|固件|外壳|领取|获取|附件",line):
            yield number,"作者提到部分资料需另行获取。请先核对发布页范围，未确认附件齐全。"
            continue
        # Keep whole clauses (including a negative or a condition) together.
        for part in re.split(r"[。；！？!?;]+",line):
            text=part.strip()
            if len(text)<3 or text in seen or DROP.search(text) or PLANNED.search(text):
                continue
            if "[已隐藏]" in text or re.search(r"https?[:/]|www[.]|[{}<>]|[A-Z]:\\",text,re.I):
                continue
            if re.search(r"年前在|我在.{0,8}看到|开源协议|按标识.{0,6}连接|(?:下|上)载次数|github上|融入创意|分享一下|系统提示词",text,re.I):
                continue
            seen.add(text)
            yield number,text


def passages(body):
    """Scan the bounded input first, then reserve space for late warnings and validation."""
    pool=[[] for _ in STAGES]
    for n,t in _paragraphs(body):
        def add(stage,label,score):
            pool[stage].append((score,n,STAGES[stage][label],t))
        if re.search(r"(?:清除|清空|擦除|丢失|抹掉|覆盖).{0,24}(?:数据|配置|参数|NVS|全部)|(?:数据|配置|NVS).{0,15}(?:丢失|清空|擦除)",t,re.I):
            pool[3].append((15,n,"留意数据丢失","原文提到清除或丢失数据的风险。先核实适用版本、备份与恢复说明，暂停写入。"))
            continue
        if t.startswith("作者提到部分资料需另行"):
            add(1,1,15)
            continue
        risk=CAUTION.search(t)
        if DANGEROUS.search(t) or len(t)>195:
            if risk or DANGEROUS.search(t):
                pool[2].append((9,n,"回原页核对风险","原段涉及风险或操作细节，未转述。请先核对同版图纸和厂商说明。"))
            continue
        part,model=PART.search(t),MODEL.search(t)
        neg=NEG.search(t)
        tool=TOOL.search(t)
        misleading=re.search(r"程序使用|绘图|建模|设计软件|睡眠|代码中|烧录教程|刷写教程|软件设计|拨动|宣称|外壳设计|决定为|断电检查|修改为|上电后",t)
        if not misleading and (tool or BOM.search(t) or part or model):
            if not re.search(r"上电|刷入|烧录地址|下单平台|红色箭头|正常显示|固件下载|复位键|转接教程",t):
                if tool:
                    add(0,1,6)
                elif part or BOM.search(t) or (model and re.search(r"选用|基于|使用|采用|搭载|配置|用到|[×*]",t)):
                    add(0,2 if neg else 0, 2+2*bool(model)+3*bool(part and model)+
                        2*bool(BOM.search(t))+4*bool(re.search(r"主控|采用|选用|数量|记得要买|[×*]\s*\d",t)))
        if FILE.search(t) and not re.fullmatch(r"[\W\d]*(?:固件)?(?:烧录|刷机|装配)?教程[：:]?",t):
            add(1,int(bool(neg)),4+2*bool(re.search(r"附件|[.]\w{2,5}|压缩包|网盘",t)))
        if risk:
            add(2,1,12)
        elif ASSEMBLE.search(t) and not re.search(r"多路供电|面供电|方向拨动|充电状态|USB插入|可以调整",t,re.I):
            orientation=re.search(r"方向|极性|正负|顺序|先别|朝向|未验证|对齐|千万|注意|先.{1,10}再",t)
            add(2,2 if orientation else 0,3+4*bool(orientation)+int(len(t)>12))
        if NOFLASH.search(t):
            add(3,2,12)
        elif FLASH.search(t):
            kind=3 if re.search(r"OTA|升级|首刷|bootloader",t,re.I) else 1 if re.search(r"源码|编译|idf|keil|arduino|platformio",t,re.I) else 0
            add(3,kind,3+2*bool(kind)+3*bool(re.search(r"串口|[.](?:bin|hex|uf2)|下载器|写入|烧录工具|烧录器|烧录方式",t))+2*bool(neg))
        if RESULT.search(t) and not re.search(r"方向|箭头|供电接口|设置为|目前没|热传导|实际效果|示意图|编译|烧录|写入|驱动安装|后续|计划|开源协议|许可|支持一下|请支持|厂商",t):
            add(4,int(bool(neg)),3+3*bool(re.search(r"按压|按下|长按|短按|开机|启动后|成功后|计时|闪烁|显示.+[时温度]|响应|配网",t)))
    groups=[]
    for stage,rows in enumerate(pool):
        best=sorted(rows,key=lambda row:(-row[0],row[1]))
        picked=[]
        # Preserve at least one entry per distinct theme before filling remaining places.
        first={}
        for row in best:
            first.setdefault(row[2],row)
        for row in [*first.values(),*best]:
            if any(row[3] in x[3] or x[3] in row[3] for x in picked):
                continue
            if stage==0 and row[2]=="核对工具" and any(x[2]==row[2] for x in picked):
                continue
            if len(picked)<(6,3,4,4,3)[stage]:
                picked.append(row)
        groups.append([(n,label,t) for score,n,label,t in sorted(picked,key=lambda r:(-r[0],r[1]))])
    return groups


def version_alert(body):
    versions=[]
    for _,t in _paragraphs(body):
        for m in re.finditer(r"(?i)(?<![a-z0-9])v\d{1,2}(?:\.\d{1,3}){0,2}(?![a-z0-9.])",t):
            if not re.search(r"(?i)版本|版次|固件|主控|PCB|硬件|板卡|设计|方案|芯片|修订|改版|开发板|[.]bin",t):
                continue
            v=m.group().upper()
            if v not in versions:
                versions.append(v)
    return versions[:6] if len(versions)>1 else []


def material_hint(label,quote):
    if label not in STAGES[0]:
        return label
    terms=[]
    for match in (TOOL.finditer(quote) if label=="核对工具" else
                  [*MODEL.finditer(quote),*PART.finditer(quote)]):
        term=match.group()
        if DESIGNATOR.fullmatch(term) or term in ("主控","芯片","模块","单片机","处理器") or term in terms:
            continue
        terms.append(term)
    return label+("  ·  "+"、".join(terms[:3]) if terms else "")
