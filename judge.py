"""ForgeLab: offline referee and optional explanation. No EDA or board commands."""
from pathlib import Path
import argparse
from contextlib import contextmanager
import shutil
from tempfile import TemporaryDirectory
import json

from examples.public.make_demo import create_demo, STATES
from src.check.compatibility import check, REPO
from src.help.summary import build_draft
from src.providers.compatible import complete, PRESETS

LABELS={'T1':'正确配套','T2':'整包错版','T2-recheck':'换包复查','T3':'同名文件替换','T4':'缺少证据'}
FILE=['MATCH','MATCH','MATCH','MISMATCH','UNKNOWN']
def prompt(r):
    return build_draft({'report':r},target='ai').strip()+'\n请用不超过120字说明证据和下一步，保留已知 GPIO 数字。'

def explain(r,key):
    return complete(PRESETS['DeepSeek'],'deepseek-flash',prompt(r),key,confirmed=True,guide=True)

@contextmanager
def inputs(real=False):
    with TemporaryDirectory(prefix='ForgeLab-') as tmp:
        base=Path(tmp)
        if not real:
            root=create_demo(base/'demo')
            yield {name:root/name for row in STATES.values() for name in row[:2]}
            return
        from src.ui.compatibility_view import builtins
        d,p=builtins(REPO)
        paths={**{'Diagram-'+k:v for k,v in d.items()},**{'Package-'+k:v for k,v in p.items()}}
        for k in 'AB':
            r=check(d[k],p[k])
            if r['overall']!='SCOPED_MATCH' or r['evidence_kind']!='real':
                raise ValueError('真实证据未通过预检，请在完整开发目录核对 A/B 输入。')
        def copy(name,files):
            dst=base/name
            dst.mkdir()
            for f in files:shutil.copyfile(p['B']/f,dst/f)
            paths[name]=dst
            return dst
        app='forgelab_display.bin'
        wrong=copy('Package-SameNameMismatch',['BuildManifest.json','portable-evidence.json'])
        shutil.copyfile(p['A']/app,wrong/app)
        copy('Package-MissingEvidence',[app])
        yield paths

def replay(paths,key):
    d,p,_=STATES[key]
    return check(paths[d],paths[p],(paths['Package-B'],) if key=='T2' else ())

def validate(rows,real):
    for i,(k,(_,_,expected)) in enumerate(STATES.items()):
        r=rows[k]
        lines={s['signal']:(s['status'],s.get('diagram_gpio'),s.get('firmware_gpio')) for s in r['signal_checks']}
        if r['overall']!=expected or (r['file_check']['status']!=('MATCH' if i==4 and not real else FILE[i])):
            raise ValueError(k+' 文件或判定错误')
        if i<3:
            if r['evidence_kind']!=('real' if real else 'simulated'):raise ValueError(k+' 来源错误')
            if lines!={'SDA':('MISMATCH' if i==1 else 'MATCH',8 if i==0 else 10,10 if i==2 else 8),'SCL':('MATCH',9,9)}:
                raise ValueError(k+' 信号错误')
        elif len(lines)!=2 or any(a!=('NOT_EVALUATED' if i==3 else 'UNKNOWN') or c is not None for a,b,c in lines.values()):
            raise ValueError(k+' 错误推断了引脚')
    if rows['T2']['input_revision']==rows['T2-recheck']['input_revision']:raise ValueError('换包未刷新')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--real',action='store_true')
    p.add_argument('--deepseek',action='store_true',help='Send only the displayed fixed summaries to DeepSeek')
    p.add_argument('--report',type=Path)
    a=p.parse_args()
    with inputs(a.real) as paths:
        rows={k:replay(paths,k) for k in STATES}
        for k,r in rows.items():print(k,r['overall'],r['file_check']['status'],r['evidence_kind'])
        validate(rows,a.real)
        record=dict(mode='real + controlled T3/T4' if a.real else 'simulated',reports=rows,ai={})
        failed=False
        if a.deepseek:
            import os
            token=os.environ.get('FORGELAB_DEEPSEEK_KEY','')
            if not token:
                from src.providers.vault import read
                token=read('deepseek')
            if not token:raise ValueError('没有 DeepSeek 密钥，离线检查已完成。')
            from src.providers.compatible import ProviderError
            for k,r in rows.items():
                print(k,prompt(r),flush=True)
                try:
                    response=explain(r,token)
                    record['ai'][k]=response
                except ProviderError as exc:
                    record['ai'][k]=dict(error=str(exc))
                    failed=True
        if a.report:
            with a.report.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
        if failed:raise SystemExit('模型请求未全部成功，请查看单项结果。')

if __name__=='__main__':main()
