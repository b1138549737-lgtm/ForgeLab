'use strict'
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const vm=require('node:vm')
const ui=path.join(__dirname,'../../src/ui')
const ctx={}
vm.runInNewContext(fs.readFileSync(path.join(ui,'progress110.js'),'utf8'),ctx)
const steps=[0,0,1,0,2,3,4].map(v=>[0,0,0,0,0,v])
const apply=(state,type,value,opts={})=>ctx.reduce110(state,{type,value,...opts},steps)
const initial=apply({},'reset')
for(let pos=0;pos<7;pos++)for(let verified=0;verified<=7;verified++){
 const source=Object.freeze({...initial,verified,pos})
 for(let step=0;step<7;step++){
  const preview=apply(source,'browse',step)
  assert.equal(preview.pos,step)
  assert.equal(preview.verified,verified)
  assert.equal(preview.stage,steps[step][5])
  assert.equal(apply(source,'invalidate',step).verified,Math.min(step,verified))
  assert.equal(apply(source,'confirm',step,{allowed:false}),source)
  const next=apply(source,'confirm',step,{allowed:true})
  if(pos===verified&&pos===step){
   assert.equal(next.verified,pos+1)
   assert.equal(next.pos,Math.min(6,pos+1))
   assert.equal(next.stage,steps[next.pos][5])
  }else assert.equal(next,source)
 }
 for(const bad of [-1,7,0.5,true,'3',null,undefined,NaN]){
  for(const type of ['browse','invalidate','confirm','section']){
   assert.equal(apply(source,type,bad,{allowed:true}),source)
  }
 }
}
const changed=apply(initial,'check','R1',{on:true})
assert.equal(changed.checked.size,1)
assert.equal(initial.checked.size,0)
assert.equal(apply(changed,'check','R1',{on:false}).checked.size,0)
assert.equal(apply(initial,'note','wrong',{step:1}),initial)
const withNote=apply(initial,'note','local',{step:0})
assert.equal(initial.notes.length,0)
assert.equal(withNote.notes[0],'local')
const sample={pos:6,verified:7,stage:4,notes:[null,'记录'],done:['R1'],
 data:{title:'本机',url:'local',hasBoard:true,groups:[[],[],[],[],[]]}}
assert.equal(apply({},'load',sample).notes[0],'')
assert.equal(apply({},'load',sample).guided,true)
assert.equal(ctx.progressFile110(sample).data.hasBoard,false)
assert.equal(ctx.progressFile110(sample).progress.verified,0)
for(const bad of [{notes:[{}]},{done:{}},{done:[1]},{stage:6},{pos:7},{data:{groups:[]}}])
 assert.throws(()=>ctx.progressFile110({...sample,...bad}))
console.log('progress110: 56 view/confirmation pairs, invalid transitions, independent notes and checklist, safe import')
