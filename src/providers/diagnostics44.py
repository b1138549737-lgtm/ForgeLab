"""Collect a small, reversible record of reported matrix symptoms.

Only user observations from the previewed conversation are eligible. A screen
row is not a net, a designator, a signal direction or a faulty component.
"""
from __future__ import annotations

import re

LAYOUT = re.compile(r"行选|列选|行网络|列网络|公共行|公共列|行驱动|列驱动|扫描线|扫描信号|共阳|共阴|灯珠链|前级|级联|串接|串联|并联|链路|数据链|串行|DIN\b|DOUT\b|(?:LED|D|R|U|Q)\s*\d+\b", re.I)
OBSERVATION = re.compile(r"不亮|全黑|全灭|缺行|缺列|错位|缺点|黑屏|异常|没亮|不显示|亮了|亮着|只有.{0,7}亮|只亮|暗了|偏色|闪烁|花屏|坏点|熄灭|亮度不均")
SIM = re.compile(r"模拟|假设|假如|预习|没(?:有)?接.{0,5}(?:板|设备|实物)|没(?:有)?实物|未实测")
MISSING = re.compile(r"没有.{0,6}(?:原理图|板图|板级图|图纸|布局图|工程|位号图)|只有.{0,12}(?:正面|成品|实物图|项目网页)|缺.{0,4}(?:板图|图纸|工程)|找不到.{0,5}(?:设计图|原理图|板图|图纸)|没[有拿到]{0,3}(?:板图|图纸)")
HAVE = re.compile(r"(?:已打开|我有|有了|已有|已经有|已找到|拿到了|找到了|看到了|拿到|找到|打开了).{0,7}(?:灯板图|灯板的图|PCB|原理图|位号图|布局图|标注图)", re.I)
FIXED = re.compile(r"位置(?:一直|仍然?|都|保持|没有)?(?:固定|没变|不变|相同|变化不大)|位置没有变化|固定在|(?:两种|不同).{0,5}(?:模式|画面).{0,6}(?:均|都|相同|一样)|始终是同一")
MOVES = re.compile(r"位置(?:也|又|跟着|有|在|发生)?(?:改变|变化了|变了|变动|移动)|跟(?:着|随)(?:内容|画面|图案).{0,3}(?:走|移|变)|位置不固定")
ORIENTED = re.compile(r"(?:已|已经|我把).{0,5}(?:对齐|确认了?|辨认)(?:图纸|正反面|方向|朝向|丝印|板面|板图)")
UNKNOWN_FACE = re.compile(r"(?:不清楚|分不清|不确定|不知道|看不清|不明白|不懂|缺少|没有).{0,8}(?:背面|朝向|方向|正反|位号方向|标记)")
RANGE = re.compile(r"(?<!\d)第?\s*([1-8])\s*([行列]?)\s*(?:到|至|—|–|-|~|～)\s*第?\s*([1-8])\s*([行列])")
CN = str.maketrans("一二两三四五六七八", "122345678")


def grid_span(text):
    """Identify a reported dark region only when explicitly linked to a range."""
    text=text.translate(CN)
    for match in RANGE.finditer(text):
        a,u,b,v=match.groups()
        if (u and u!=v) or a>b:
            continue
        tail=text[match.end():match.end()+14]
        # Keep negation and independence of clauses. "3-8行正常，第1行不亮" is not a dark span.
        if re.match(r"\s*(?:全都|都|整行|整列|全部|一直|完全|持续|均|仍然|灯珠|的灯|出现|显示|仍|都是){0,3}(?:不亮|全灭|不显示|暗了|熄灭|异常)",tail):
            return f"第{a}至{b}{v}（共{int(b)-int(a)+1}{v}）"
    return ""


def _edge_labels(span):
    """Adjacent display positions within 1..8. These are not electrical connections."""
    m=re.fullmatch(r"第([1-8])至([1-8])([行列])（共[1-8][行列]）",span)
    if not m:
        return []
    a,b,u=int(m[1]),int(m[2]),m[3]
    return [f"第{lo}{u}和第{hi}{u}" for lo,hi in ((a-1,a),(b,b+1)) if 1<=lo<hi<=8]


def outside_matrix(text):
    # A list may contain a bad coordinate in the middle or at the end.
    # Keep quantities such as the number of LEDs separate from row/column indices.
    normalized=text.translate(CN).translate(str.maketrans("九零〇","900"))
    groups=re.findall(r"((?:第?\s*[\d十百]+\s*(?:、|，|,|和|及|与|至|到|—|–|-|~|～)\s*)*第?\s*[\d十百]+)\s*(?:行|列|排)",normalized)
    return any("十" in g or "百" in g or any(
        len(n)>2 or not 1<=int(n)<=8 for n in re.findall(r"\d+",g)) for g in groups)


def _observation(value):
    """A bounded continuation of user observations. No free text, photos or model claims."""
    if not isinstance(value,dict) or set(value)!={"span","motion","drawing","oriented","simulated"}:
        return None
    for k in ("drawing","oriented","simulated"):
        if type(value[k]) is not bool:
            return None
    span=value["span"]
    if not isinstance(span,str) or len(span)>16:
        return None
    if span and (not re.fullmatch(r"第[1-8]至[1-8][行列]（共[1-8][行列]）",span)
                 or grid_span(span.split("（")[0]+"不亮")!=span):
        return None
    if value["motion"] not in ("","位置固定","位置随画面变化"):
        return None
    return value


def display_trace(step,question,history,has_board,linked=False,previous=None):
    """A keyboard or firmware question does not inherit an old screen diagnosis."""
    # Only explicit step-7 continuation carries symptoms into another page.
    if step!=6 and not (linked or re.search(r"第\s*[7七]\s*步|刚才的显示|上次.{0,5}画面|接着排查",question)):
        return None
    texts=[t["用户"] for t in history if t["步骤"]=="验证效果" or
           linked and t["步骤"] in ("焊接与检查","打开设计图")]
    if step!=6 and not texts:
        return None
    new=bool(re.search(r"另一个问题|换个问题|新问题|换话题|另一块板|另一块屏",question))
    if not OBSERVATION.search(question) and (new or re.search(r"安装软件|下载器|新功能",question)):
        return None
    kept=_observation(previous) if linked and texts and not new and step in (1,4,6) else None
    if new or kept:
        texts=[]
    texts.append(question)
    if not kept and not OBSERVATION.search("\n".join(texts)):
        return None
    changes=kept["motion"] if kept else ""
    region=kept["span"] if kept else ""
    printed=kept["drawing"] if kept else bool(has_board)
    oriented=kept["oriented"] if kept else False
    sim=kept["simulated"] if kept else False
    for text in texts:
        if re.search(r"这次是实测|现在是实物|刚才是模拟.{0,5}现在是实测",text):
            if sim:
                changes=region=''
                printed=bool(has_board)
                oriented=False
            sim=False
        elif SIM.search(text):
            sim=True
        if re.search(r"更正|刚才说错|重新描述",text):
            changes=region=''
            oriented=False
        region=grid_span(text) or region
        if MOVES.search(text):
            changes='位置随画面变化'
        elif FIXED.search(text):
            changes='位置固定'
        if MISSING.search(text) or re.search(r"没(?:有)?(?:找到|拿到|看到|打开).{0,7}(?:PCB|位号图|灯板图|图纸)",text,re.I):
            printed=False
            oriented=False
        elif HAVE.search(text) and not re.search(r"怎么|怎样|如何|如果|能否|假如",text.split("图")[0]):
            printed=True
        if UNKNOWN_FACE.search(text):
            oriented=False
        elif ORIENTED.search(text) and not re.search(r"未确认|还没|没能|未对齐|没对齐|尚未|没有确认",text):
            oriented=True
    facts=[x for x in [region+'不亮或异常' if region else '',changes] if x]
    if not facts:
        facts=['已描述显示异常，范围或变化规律仍需核对']
    edges=_edge_labels(region)
    boundary=""
    if not changes:
        mode='compare'
        target=6
        need='异常区域会不会随画面移动'
        action='先对照已有的两幅画面，标出亮与不亮的区域。没有实物时只做记录练习。'
        ask='不同画面中，异常区域的位置是否一样？'
    elif changes=='位置随画面变化':
        mode='content'
        target=6
        need='同一显示模式的作者示例与实际画面'
        action='从已有记录中选同一模式的画面，与作者演示逐项对比，标出差异跟随的图案。'
        ask='差异总跟随某个图案，还是只在一个模式出现？'
    elif region and not edges:
        mode='whole'
        target=6
        need='全屏异常时的显示模式和已有的完整画面记录'
        action='记录当前显示模式和整屏现象，先对照作者演示，不在屏幕外找相邻行列。'
        ask='已有的其他模式画面也是整个屏幕异常吗？'
    elif not printed:
        mode='drawing'
        target=1
        need='共用灯板的 PCB 位号图及识别朝向的参照'
        action='先取共用灯板 PCB 位号图，找一个在成品图和板图中都能认出的标记。没有图时请向作者索取。'
        ask='有同版灯板位号图，或能定位正反面的标注照片吗？'
    elif not oriented:
        mode='orientation'
        target=4
        need='同一板面的两个方向参照，先不指认异常灯珠'
        action='先分清正反面。在灯珠面照片和同版顶视图中找相同的两个标记，如缺口和丝印，用它们对齐两张图。看不清就只按图纸预习。'
        ask='照片和同版板图中能同时辨认出哪两个标记？'
    else:
        mode='designators'
        target=4
        boundary=edges[0] if edges else ''
        alignment='同一列' if '行' in boundary else '同一行' if boundary else ''
        where='照片中'+boundary+('的'+alignment if alignment else '') if boundary else '照片上异常边界的两侧'
        need=where+'，各取一处位号再核对网络'
        action='在'+where+'各选一个相邻位置，对照已对齐的灯板图抄下位号。看不清的先标记待查。'
        ask='这两个位置的位号分别是什么？确认后再核对网络名。'
    snapshot=dict(span=region,motion=changes,drawing=printed,oriented=oriented,simulated=sim)
    return dict(mode=mode,target=target,origin=6,boundary=boundary,observed='，'.join(facts),simulated=sim,snapshot=snapshot,
                need=need,action=action,follow=ask)


def protect_reply(trace,reply):
    """Don't let plausible but unverified topology or unrelated citations carry over."""
    if not trace or reply['kind']=='local':
        return reply
    text=' '.join(reply[k] for k in ('answer','action','follow'))
    todo=' '.join(reply[k] for k in ('action','follow'))
    cite=reply['citation']
    if cite and (re.search(r"刷上|胶水|点胶|胶带|粘贴|涂胶|加热|回流|烙铁|锡膏|拖焊",cite) or not re.search(r'灯板|方向|正面|背面|位号|朝向|对齐|板图|位置|故障|不亮|异常|不显示',cite)):
        reply=dict(reply,kind='question',citation='')
    def fallback(reason):
        return dict(kind='local',answer=reason,action=trace['action'],follow=trace['follow'],citation='')
    if re.search(r"(?:说明|证实|排除|证明|已知).{0,8}(?:软件|内容|画面|固件).{0,6}(?:无关|不决定|不影响|不是原因)|(?:无关|排除).{0,4}(?:软件|固件|代码|显示内容)",text):
        return fallback('位置固定只是观察结果，仍不能排除显示内容、软件或装配因素。先核对板图和照片。')
    if outside_matrix(text):
        return fallback('这块点阵从第 1 到第 8 行、第 1 到第 8 列。已略去超出画面范围的建议。')
    if trace['mode']=='whole' and re.search(r"边界两侧|边界附近|交界处|相邻的正常",text):
        return fallback('记录覆盖整屏，没有可对照的内部明暗边界。')
    if trace.get("boundary"):
        required=trace["boundary"]
        cross_unit="列" if "行" in required else "行"
        # No local LED to photo mapping was sent. The model must not select a
        # corner, opposing ends, redrawn wiring direction, or a specific column.
        explicit_end=re.search(r"最[左右上下]|[左右上下](?:边|端|角|侧|首|末)|首尾|[前后]端|对角|相对两端|第[一1]颗|最后一颗|从[上下左右]往",text)
        wrong_axis=re.search(r"(?:同一|同个|同[一1]个|同)\s*"+("行" if cross_unit=="列" else "列"),todo)
        if explicit_end or wrong_axis or re.search("方向识别|加速度传感器|转向传感器",text):
            return fallback('对齐指的是照片与板图的朝向。只在交界两侧的同一'+cross_unit+'选相邻位置，不能凭画面猜两端位号。')
        normalized=re.sub(r"同一([行列])",r"同\1",todo).translate(CN)
        for seq,u in re.findall(r"((?:第?\s*\d+\s*(?:、|，|,|和|及|与|至|到|—|–|-|~|～)\s*)*第?\s*\d+)\s*([行列])",normalized):
            if u not in required or any(n not in required for n in re.findall(r"\d+",seq)):
                return fallback('只按已描述的画面范围选择一处交界。屏幕位置不代表电路接法。')
    if LAYOUT.search(text) or re.search(r'说明.{0,6}(?:无关|损坏|故障|坏了)|排除了|可以排除|肯定是|一定是|必定|确定是|原因是|就是.{0,4}(?:问题|坏了|损坏)',text):
        return fallback('现有资料还不能把画面位置对应到具体信号或故障器件。请先补齐位置依据。')
    # Numerical claims about a reported span must agree with the range.
    shape=re.search(r'共([1-8])([行列])',trace["observed"])
    if shape:
        reported=re.findall(r"(?:共|合计|总计|总共|范围内)\s*([1-8])\s*(?:条|个)?(?:不亮|异常|全灭|故障|暗)?"+shape[2],text.translate(CN))
        reported+=re.findall(r"([1-8])\s*(?:条|个)?(?:不亮|异常|全灭|故障|暗)"+shape[2],text.translate(CN))
        if any(n!=shape[1] for n in reported):
            return fallback("数量描述与已记录的范围不一致，先沿用你提供的位置。")
    if trace['mode']!='compare' and re.search(r'(换|切换|换个|不同|更换).{0,9}(?:显示|模式|效果|画面).{0,15}(?:是否|还会|会不会|变化|移动|相同)|(?:位置|区域).{0,5}(?:是不是|是否|会不会|有没有).{0,3}(?:固定|变化|随|移动|不变)',todo):
        return fallback('已经记录过切换画面后的变化，下一步改查另一项依据。')
    if trace['mode']=='orientation':
        # At this stage the screen and the board have no established transform.
        # Asking for its corners as landmarks is useful. Guessing a pixel is not.
        landmarks=re.search(r"朝向|板面|正反|正面|背面|方向|丝印|标记|缺口|参照|两角|两个角|对齐|连接器",todo)
        mapping=re.search(r"第\s*[一二三四五六七八1-8].{0,10}[行列排]|最[左右上下]|首位|首尾|末位|对角|网络名|引脚|首颗|末颗|(?:抄下|记录|标出|找出).{0,14}(?:异常|不亮|交界).{0,14}位号|(?:LED|D)\d+",todo,re.I)
        mixed_faces=re.search(r"正反(?:两)?面.{0,12}(?:同一|各找|各选|分别找)|(?:两面|两侧|正面和背面|正面与背面).{0,8}(?:分别|各找|各看|各选)",todo)
        if not landmarks or mapping or mixed_faces:
            return fallback('还没有核对板面和朝向。先找共同参照，再把照片中的位置对应到板图。')
    if trace['mode']=='drawing' and re.search(r'找出.{0,5}位号|测量|具体.{0,3}位号|记录.{0,12}走线|哪(?:个|一颗).{0,4}(?:灯珠|器件|位号)',todo):
        return fallback('手里缺少灯板图时，暂时无法定位某颗灯。先确认能取得什么资料。')
    return reply


def clarify_network(question, trace, reply):
    if (trace["mode"]=="designators" and reply["kind"]=="local"
            and re.search(r"网络名|位号和网络|位号与网络|怎么查网络|分不清位号",question)):
        return dict(kind="local",answer="位号用来找器件，网络名用来找连在一起的引脚。两个位置相邻，不一定直接相连。",
                    action="在同版原理图中搜索第一个位号，定位板图中标明的引脚。沿线看网络标记或另一端的位号和脚号。",
                    follow="能看清这条线的另一端吗？自动生成的网络名可能没有印在图上。",citation="")
    return reply
