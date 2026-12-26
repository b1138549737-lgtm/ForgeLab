import json
import shutil
import subprocess
import unittest
from pathlib import Path
from src.providers import choices60 as f, silk61


class Assembly(unittest.TestCase):
    def test_silk(self):
        doc=[('STRING',None,dict(text=name,x=15,y=y,fontSize=40,layerId=3,origin='LEFT_BOTTOM'))
             for name,y in [('正向',0),('反向',80)]]
        parts={'R1':dict(layer=1,xy=(0,20)),'R2':dict(layer=1,xy=(0,100))}
        for r,signal in zip(parts,['IN2','IN1']):
            parts[r].update(pins={'1':signal,'2':'$n'},value60='100R')
        for bad in [doc+doc,doc[:1],[doc[0],('STRING',None,dict(doc[1][2],angle=90))]]:
            silk61.directions(bad,parts)
            self.assertNotIn('row61',parts['R1'])
        silk61.directions(doc,parts)
        for r,signal in zip(parts,['IN2','IN1']):
            parts[r].update(signal60=signal,value60='100R',linked=True,issue='',matched=1,two60=True,
                            shared60=list(set(parts)-{r}))
        row=f.pair_choice('正反向电阻二选一','P1-2',parts)
        self.assertEqual(row['refs'],['R1','R2'])
        self.assertTrue(row['confirm61'])

    def test_extras(self):
        lines={'P1-1':'作者用了外壳','U1-1':'电池'}
        raw=json.dumps(dict(extras=[dict(ref=k,name=n) for k,n in [
            ('P1-1','外壳'),('P1-1','外壳'),('P1-1','电池'),('U1-1','电池')]]))
        self.assertEqual([p['name'] for p in f.extras(lines,raw)],['外壳'])

    @unittest.skipUnless(shutil.which('node'),'Node unavailable')
    def test_recalculate(self):
        src=Path(__file__).resolve().parents[2]/'src/ui/ledger61.js'
        subprocess.run(['node','-'],input=src.read_text('utf8')+"""
const assert=require('node:assert/strict')
const refs=['R1','R2','R3'], terms=['A','B']
const ev={links57:refs.map(ref=>({ref,label:ref,linked:true})),groups61:[{refs,valid:true}]}
const row={refs:refs.slice(0,2),terms,quote:'Q',kind:'pair',countable:true,confirm61:true}
const key=JSON.stringify([row.quote,terms])
function run(choice,confirm=true){
 return ledger61(ev,[row],{[key]:choice},{[key]:confirm})
}
assert.equal(ledger61(ev,[],{},{},true).totals['待核'],3)
assert.equal(ledger61(ev,[],{},{},false,new Set(['R1'])).totals['待核'],1)
assert.equal(run('A',false).totals['待核'],2)
for(const c of ['A','B','A']){
 const r=run(c)
 const plan=plan61(r.groups,r.totals,'test',[])
 assert.ok(plan.text.includes('留空 1 位 · '+refs[1-terms.indexOf(c)]))
 assert.equal(r.groups[0].count,2)
 assert.equal(r.groups[0].items[terms.indexOf(c)].status,'计入')
 assert.equal(r.totals['留空'],1)
}
assert.equal(run('').groups[0].count,1)
row.countable=false;row.defaults61=['R1']
ev.links57[1].value60='NC'
assert.equal(run('A').totals['计入'],2)
assert.equal(run('B').totals['待核'],2)
ev.links57.push({ref:'C1',linked:false})
assert.equal(run('A').totals['待核'],1)
assert.deepEqual(refs,['R1','R2','R3'])
""",encoding='utf8',check=True)
