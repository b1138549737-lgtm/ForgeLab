"""Portable per-board evidence, with no credentials, paths or user photo data."""
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import json
import re


def build(report,artifacts):
    files={}
    def line(text):
        return ' '.join(str(text).split())
    lines=[line(report['title']),report['url'],'',
           '公开工程复刻核对单 · AI 内容均待核实，未验证制造、编译和实物结果。',
           '一、核对板件与版本。板号只在本项目内有效。先排除旧版、试验板和备选件。']
    for note in report.get('selection',[]):
        lines.append('作者取舍 · '+line(note))
    for e in report['boards']:
        k=e['tag']
        if not re.fullmatch('B[0-9]{2}',k):
            raise ValueError('tag')
        lines+=['',line(e['label'])]
        if e.get('geometry') is False:
            lines.append('焊盘全图未对齐，请用坐标文件并回原工程核对。')
        if e.get('gap'):
            lines.append(line(e['gap']))
        for role in e.get('roles',[])[:2]:
            lines.append('用途推测 · '+line(role['role'])+' ｜ 引用 '+line(role['quote']))
        if k not in artifacts:
            lines.append('本板无文件，需手动核对。')
            continue
        identity,raw=artifacts[k]
        files[k+'/identity.json']=json.dumps({key:identity[key] for key in ('title','project','uuid','board')},ensure_ascii=False,indent=2).encode()
        for name in ('bom','positions','gerber'):
            if name in raw:
                files[k+'/'+name+('.zip' if name=='gerber' else '.tsv')]=raw[name]
    steps=[
        ('二、取得工程','对照每个子目录的 identity.json 和原页 PCB，核对版号。',('版本',)),
        ('三、制板与结构','只对选定板的 gerber.zip 做板厂预览，核对板框、孔位、层和厚度。',('制板','加工')),
        ('四、采购','按每板 bom.tsv 的数量与位号核对。不同板的同一位号不可覆盖。空表需另核。',('采购',)),
        ('五、装配','用同目录 positions.tsv 对照焊盘和装配面。先试装、核对方向和连接关系。',('装配',)),
        ('六、程序','按目标板和芯片核对固件与作者说明。禁止跨板套用。',('软件','烧录','教程')),
        ('七、验收','按功能记录预期、观察和差异。未取得实板时不标记通过。',('验收',))]
    for i,(heading,desc,areas) in enumerate(steps,1):
        lines+=['',heading,desc]
        for task in report.get('ai',[]):
            if task.get('area') in areas:
                lines.append('待核 · '+line(task['name'])+' ｜ '+line(task['source']))
        for q in (report.get('questions') or [[]]*7)[i]:
            lines.append('缺口 · '+line(q))
    kit=report.get('kit')
    if kit:
        import csv
        from io import StringIO
        tab=StringIO()
        writer=csv.writer(tab,delimiter='\t')
        writer.writerow(['料号','型号','规格','封装','一台数量','来源','需核实'])
        for r in kit['lines']:
            cells=[r['code'],r['model'],r['spec'],r['pkg'],str(r['qty']),'；'.join(r['parts']),'是' if r['check'] else '']
            writer.writerow(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v for v in cells])
        files['一台板上用料.tsv']=tab.getvalue().encode('utf-8-sig')
        extras=StringIO()
        ew=csv.writer(extras,delimiter='\t')
        ew.writerow(['类别','线索（人工核对，勿直接购买）','来源','依据'])
        for x in kit['extras']:
            if x['kind'] in ('外购','防重','工具'):
                ew.writerow(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v
                             for v in (x['kind'],line(x['text']),x['ref'],line(x['quote']))])
        files['外购与工具核对.tsv']=extras.getvalue().encode('utf-8-sig')
        plan=['一台候选方案 · 数量不含备损，0 表示暂不计入。原始板件目录含所有版本，不要整包下单。']
        for b in kit['boards']:
            plan.append(f"{b['tag']} {b['name']} × {b['qty']} · {b['action']} · {b['reason']}")
        plan+=['工具建议 · '+s for s in kit.get('tools',[])]
        plan+=['原文选配线索 · '+s for s in kit.get('notes',[])]
        plan+=['待核 · '+s for s in kit['holds']]
        plan += [x['kind']+' · '+x['text']+' ｜ '+x['ref']+' '+x['quote'] for x in kit['extras']]
        plan+=['一般工具建议（非作者清单）：按封装核对焊接工具、放大检查工具、万用表与下载器。']
        lines[3:3]=plan
    files['复刻核对.txt']=('\n'.join(lines)+'\n').encode('utf-8-sig')
    files['SHA256.txt']=''.join(sha256(v).hexdigest()+'  '+k+'\n' for k,v in files.items()).encode()
    result=BytesIO()
    with ZipFile(result,'w') as z:
        for name,blob in files.items():
            z.writestr(name,blob)
    return result.getvalue()
