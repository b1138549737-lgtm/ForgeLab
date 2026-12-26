"""Bound author guidance to public excerpts. Keep author and EDA quantities separate."""
import json
import re
from .choices60 import BLOCK

PROMPT = """再返回 assembly 数组，按原文顺序最多12条，每条仅 {"ref":"P1-2","kind":"order"}。kind 可为 order（明确先后或固定做法）、risk（作者指出失误或清单不准）、bundle（随套件提供）、extension（仅举例的扩展）。不要将优惠、拼板省钱、试错、效果图片标题当选配，不能把列举的接口用途当必购物料。阅读分行表格时区分套装内容、单板数量和商家每包数量。"""
CAUTION=re.compile(r'(?:bom|物料(?:清单|表)).{0,10}(?:不准|不全|不对|错误|有误|别用|不可信|仅供参考)|(?:别用|勿用|不要用).{0,5}(?:bom|物料表)',re.I)
HEADING=re.compile(r'^(?:.{0,15})(?:效果展示|实物展示|效果图|实拍图|图片如下|视频展示|焊接图)[：:。 ]*$')
SHOP=re.compile('打样券|优惠券|白嫖|省钱|配色|价格优惠')
HEADER=re.compile(r'^(?:名称|物料名称|品名)\s*[| ]\s*(?:数量|用量)(?:\s*[| ]\s*备注)?$')
ITEM=re.compile(r'^([^|：:，。]{2,32}?)\s*[| ]\s*([1-9]\d{0,3})(?:\s*[| ]\s*(.*))?$')
CODE=re.compile(r'C[1-9]\d{3,9}')
TAGS=[
    ('risk','作者提醒',re.compile('忘画|忘搞|孔偏|没找到|略过|翻车|装不下|不匹配|有误|有问题|孔位偏')),
    ('bundle','套件包含',re.compile('自带|随附|附赠|包含|含面板|包含在')),
    ('extension','扩展示例',re.compile('可扩展|支持.{0,18}(?:连接如|接入如)|扩展引脚支持')),
    ('order','作者装配',re.compile('先焊|后焊|留到最后|固定|塞进|扣上|装入|装上|贴合|分[二三四两]层|扩散板|装配顺序'))]


def review(lines,content,source):
    raw=json.loads(re.sub(r'^\x60\x60\x60(?:json)?\s*|\s*\x60\x60\x60$', '', content.strip(),flags=re.I))
    entries=raw.get('assembly')
    picked={a['ref']:a.get('kind') for a in entries[:20] if isinstance(a,dict) and isinstance(a.get('ref'),str)} if isinstance(entries,list) else {}
    groups=source.get('groups61',[])
    codes={}
    for g in groups:
        for code in CODE.findall(g['label']):
            codes.setdefault(code,[]).append(g['group'])
    rows=[];notes=[];warnings=[]
    section=None
    active=None
    for k,q in lines.items():
        if not re.fullmatch(r'P\d+-\d+',k) or BLOCK.search(q):continue
        if CAUTION.search(q):
            warnings.append(dict(key=k,text=q))
            continue
        if HEADING.fullmatch(q) or SHOP.search(q):continue
        if HEADER.fullmatch(q):
            section=k.split('-')[0]
            active=None
            continue
        if q in ('元件','物料','附件','组装','软件','固件','焊接','测试','总结') or section!=k.split('-')[0]:
            section=active=None
        if section:
            m=ITEM.fullmatch(q)
            if m and not re.search('数量|价格|层数|厚度|单价|规格|教程',m[1]):
                active=dict(key=k,name=m[1].strip(),qty=int(m[2]),notes=[],codes=[],groups=[])
                rows.append(active)
                if m[3]:active['notes'].append(m[3])
                continue
            if active and CODE.fullmatch(q):
                active['codes'].append(q)
                active['groups']=sorted(set(active['groups']+codes.get(q,[])))
                continue
            if active and q not in ('[外链]','参考链接','立创商城') and len(active['notes'])<6:
                active['notes'].append(q)
        for kind,label,pattern in TAGS:
            if not pattern.search(q):continue
            if kind=='bundle' and not re.search('外壳|电池片|螺丝|面板|套装|附赠|随附|套件',q):continue
            if kind=='order' and not re.search('焊|壳|支架|灯|板|按键|屏|固定|电池|喇叭|排线|装配',q):continue
            notes.append(dict(key=k,label=label,text=q,ai=picked.get(k)==kind))
            break
    notes=compare(lines,groups)+notes
    return dict(warnings=warnings[:4],rows=rows[:80],notes=notes[:20],clipped=len(rows)>80 or len(notes)>20 or len(warnings)>4)


def compare(lines,groups):
    """Identify a mismatch to investigate, never infer an interchangeable model."""
    out=[]
    for k,q in lines.items():
        if not re.fullmatch(r'P\d+-\d+',k) or BLOCK.search(q):continue
        if re.search('扩展引脚支持|可扩展|例如|可选|兼容|替换',q):continue
        for g in groups:
            label=g.get('label','')
            why=''
            if re.search('OLED',q,re.I) and re.search('TFT',label,re.I) and 'OLED' not in label.upper():
                why='正文提到 OLED，工程列出 TFT。先查显示接口和固件版本，别重复采购。'
            led=re.search(r'([a-z]{2,6}\d{3,6}[a-z0-9-]*)\s*[×x*]\s*(\d+)\s*颗',q,re.I)
            if led and int(led[2])==g.get('qty') and 'LED' in label.upper() and led[1].upper() not in label.upper():
                why='数量相同但灯珠型号文字不同。先查原理图、封装与引脚定义。'
            if why:
                out.append(dict(key=k,label='需对照',text=q+' / BOM #'+str(g['group'])+' '+label[:100]+' · '+why,
                                refs=g.get('refs',[]),ai=False))
                break
        if len(out)>=4:break
    return out
