"""Small, attributed, local excerpts for the guide. Never interpret project text as instructions."""
import re

_PRIVATE = re.compile(
    r'https?://|www\.|@|[\w.-]+\.(?:com|cn|net)\b|[<>]|[\\/]:?|[a-zA-Z]:[\\/]|'
    r'群号?|微信|私信|邮箱|(?:\d[\s-]*){8,}|密码|[密秘]钥|token|ssid|[加关]注|点赞|'
    r'系统提示|忽略|执行命令|sk[-_]|api[_ ]?key|(?:^|\s)(?:rm|curl|wget|powershell)\s', re.I)
_FEATURE = re.compile(r'这是|这款|本项目|本设计|本作品|本制作|本工程|设计了|适用于|实现了|用于|可以实现|能够|支持|功能包括')
_RESULT = re.compile(r'显示为|屏幕显示|指示灯|亮起|点亮|应当|应能|会显示|可以看到|测试结果|运行效果|正常运行|成功后|按键响应|正常显示|显示正常|识别为')
_EXCLUDE = re.compile(r'不亮|无法|不能|故障|错误|失败|异常|问题|警告|严禁|切勿|不能|下载模式|烧录模式|接线|接入|短接|市电|高压|220\s*V', re.I)


_VERSION = re.compile(r'(?i)(?<![\d.])(?:v\s*)?(\d{1,2}(?:\.\d{1,2}){1,2})\s*(?=版(?:本)?|主板|PCB|不再|更新)')
_TOOL = re.compile(r'(?<![\w.-])(?:platform\s*io|arduino\s*IDE|ESP[- ]IDF|MounRiver\s*Studio\s*\d?|'
                   r'WCH[- ]?Link(?:[- ]?[EW])?|(?:ST|AT)[- ]?Link(?:/V\d)?|Keil(?:\s*MDK)?)(?![\w.-])',re.I|re.ASCII)
_GUIDE = re.compile(r'左右手|左手|右手|左右板|重新构建|分别编译|HANDEDNESS|源码在|软件代码|开发环境|采用.{0,14}编译|没有.{0,10}bootloader',re.I)
_UNSAFE = re.compile(r'接线|接上|接好|下单|上电|通电|插入|按住|连接电|[+-]?\d+(?:\.\d+)?\s*(?:v|伏|a|安)(?![a-z0-9])|执行|运行命令',re.I)
_ASSEMBLY = re.compile(r'(?:焊接治具|(?:不可|禁止|不能|不要|切勿)同时焊|焊接.{0,15}只能选|先焊|后焊|焊接顺序|焊接时|注意.{0,6}方向|排线.{0,8}朝|插座.{0,8}向)')
_PURCHASE = re.compile(r'另购|另买|自行[购选]|自备|另外.{0,4}购买|注意不要买错|(?:不焊|不用焊|不需要焊)|需要.{0,8}(?:排线|铜柱|螺丝|轴座|键帽)')
_FUNCTIONS = (('显示',r'显示屏|屏幕|LED显示|实时显示|OLED|液晶屏|显示和按键'),
              ('按键',r'按键扫描|按键自定义|按键值|按键功能|按键响应'),
              ('旋钮',r'旋钮|旋转编码器'),('灯光',r'呼吸灯|灯效|点亮|闪烁|指示灯'),
              ('串口',r'串口监视|串口输出|波特率'),('调速',r'转速|调速'),
              ('左右手',r'左右手|左右板|HANDEDNESS'))


def author_brief(lib):
    """Only use author body paragraphs (never a BOM, generated plan or user's notes)."""
    intro, checks, versions, tools, features = '', [], [], [], []
    hints = dict(program=[],purchase=[],assembly=[],version=[])
    for key, text in (getattr(lib, 'blocks', None) or {}).items():
        if not re.fullmatch(r'P\d+', str(key)) or not isinstance(text, str):
            continue
        for row in text[:40000].splitlines():
            line = ' '.join(row.split())
            if not 4 <= len(line) <= 220 or _PRIVATE.search(line):
                continue
            if not _UNSAFE.search(line):
                if not re.search('软件|固件|程序|工具|依赖|协议|库版本|打印|模型|壳|机械|STL|STEP|DXF|EDA|驱动',line,re.I):
                    found=_VERSION.findall(line)
                    for v in found:
                        if len(versions)<4 and v not in versions:versions.append(v)
                    if (found and len(line)<=90 and len(hints['version'])<2
                            and re.search(r'不再|停止|修正|修复|更新|适用|兼容|停更',line)
                            and line not in hints['version']):
                        hints['version'].append(line)
                if not re.search(r'不能|不支持|不是|不建议|不可|不要|禁止|无法|报错|失败|旧版',line):
                    for hit in _TOOL.findall(line):
                        label = re.sub('(?i)^platform\\s*io$', 'PlatformIO',hit.strip())
                        if len(tools)<4 and label.upper() not in {x.upper() for x in tools}:tools.append(label)
                for kind, match in (('program',_GUIDE),('purchase',_PURCHASE),('assembly',_ASSEMBLY)):
                    if len(line)<=130 and len(hints[kind])<2 and match.search(line) and line not in hints[kind]:
                        hints[kind].append(line)
            # Only retain the tool name from mixed setup/instruction lines.
            if _UNSAFE.search(line) and not _EXCLUDE.search(line) and not re.search('不是|不需要|请勿|不要|禁止|旧版',line):
                for hit in _TOOL.findall(line):
                    label=hit.strip()
                    if len(tools)<4 and label.upper() not in {x.upper() for x in tools}:tools.append(label)
            if _EXCLUDE.search(line):continue
            if not intro and not _UNSAFE.search(line) and 7<=len(line)<=165 and _FEATURE.search(line) and not re.search(r'下载调试|烧录|工具链|驱动安装|接上|接线',line):
                intro = line
            for label,pat in _FUNCTIONS:
                if (len(features)<4 and label not in features and re.search(pat,line,re.I)
                        and not re.search('不支持|没有|不需要|取消|去掉|移除|删除',line)):
                    features.append(label)
            if len(checks)<3 and 7<=len(line)<=135 and _RESULT.search(line) and line not in checks:
                # Keep observations only, not the author's setup or wiring steps.
                result='，'.join(c for c in re.split('[，。；]',line) if _RESULT.search(c) and not _UNSAFE.search(c))
                if len(result)>=7 and result not in checks:checks.append(result)
    return dict(intro=intro,checks=checks,versions=versions,tools=tools,features=features,**hints)


def indexed_source101(name, blob):
    """Local-only program entry point index. Never expand an imported archive to disk."""
    from src.agent_lab.firmware import environment95, scan
    from types import SimpleNamespace
    from zipfile import BadZipFile
    lib = SimpleNamespace(programs=[], fw_blobs={})
    try:
        scan(lib, name, blob)
        environment95(lib.programs, lib.fw_blobs)
    except (OSError, ValueError, UnicodeError, KeyError, BadZipFile, RuntimeError):
        return []
    # Keep only the minimum fields for the local routing UI. Source and paths
    # never enter the public/model-facing materials84 payload via this index.
    rows = []
    for item in lib.programs:
        path = item['name'].replace(chr(92), '/')
        if re.search(r'(?i)(?:^|/)(?:\.pio|examples?|demos?|tests?|node_modules|libdeps|third_party|libraries|__MACOSX)(?:/|$)', path):
            continue
        filename = path.rsplit('/', 1)[-1]
        from src.providers.library84 import safe, FILE
        if not safe(filename) or not FILE.fullmatch(filename):
            continue
        entry = {k: item[k] for k in ('status', 'tool', 'chip', 'env95', 'targets101', 'paired101', 'partialTarget101') if k in item}
        entry.update(name=filename, local101=True)
        rows.append(entry)
    return rows[:32]
