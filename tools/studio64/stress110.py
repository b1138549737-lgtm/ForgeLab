"""Windows protected saves and revision recovery stress test, only in a disposable DB."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
from types import SimpleNamespace as NS

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
os.environ.update(PYDANTIC_AI_NO_BANNER='1',PYDANTIC_AI_NO_VERSION_CHECK='1')
from src.ui.project_space import Projects


def run(count,root):
    path=root/'simulated.db'
    live=NS(state=dict(id=1,title='仅用于临时压测',url='local',busy=False,groups=[[],[],[],[],[]]))
    db=Projects(path)
    ui=dict(seq=1,pos=0,verified=0,stage=0,notes=['起始版本'],done=[])
    key=db.save(live,1,'',ui)
    observer=Projects(path)
    timings=[]
    def reader():
        confirmations=[]
        for _ in range(max(16,count//8)):
            rows=observer.listing()
            assert len(rows)==1 and not rows[0].get('unreadable')
            if rows[0]['previous110']:
                confirmations.append(observer.previous110(key,preview=True)['seq'])
        assert confirmations==sorted(confirmations)
        return len(confirmations)
    with ThreadPoolExecutor(max_workers=2) as workers:
        deferred=[]
        for n in range(2,count+2):
            sample=dict(ui,seq=n,pos=n%7,verified=n%8,notes=[f'记录 {n}']+['核对进度与试验数据'*60]*6,
                        done=[f'R{i}' for i in range(n%41)],cart={'values':{'trial':n}})
            start=time.perf_counter()
            assert db.save(live,1,key,sample)==key
            timings.append((time.perf_counter()-start)*1000)
            if n in (2,3):deferred.append(workers.submit(reader))
        reads=sum(task.result(timeout=90) for task in deferred)
    latest=Projects(path).open(NS(state={'id':0,'busy':False}),key)['ui']
    assert latest['seq']==count+1 and latest['notes'][0]==f'记录 {count+1}'
    info=db.previous110(key,preview=True)
    copy=db.previous110(key,expected=info['digest'])
    previous=Projects(path).open(NS(state={'id':0,'busy':False}),copy)['ui']
    assert previous['seq']==count and previous['notes'][0]==f'记录 {count}'
    with closing(db.connect()) as conn:
        assert conn.execute('SELECT count(*) FROM previous110').fetchone()[0]==1
        assert conn.execute('SELECT count(*) FROM projects').fetchone()[0]==2
        assert conn.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
    assert reads>0 and '仅用于临时压测'.encode() not in path.read_bytes()
    p95=statistics.quantiles(timings,n=100,method='inclusive')[94]
    print(f'PASS stress110: {count} Windows-protected updates, {reads} concurrent previews, '
          f'p50 {statistics.median(timings):.1f} ms, p95 {p95:.1f} ms, max {max(timings):.1f} ms, '
          f'last and previous verified, integrity OK, {path.stat().st_size} bytes')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count',type=int,default=1000)
    args=parser.parse_args()
    if not 10<=args.count<=20000 or not __debug__:
        parser.error('requires Python assertions and 10 to 20000 updates')
    with tempfile.TemporaryDirectory() as tmp:
        run(args.count,Path(tmp))
