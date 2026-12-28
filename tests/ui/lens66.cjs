const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const lens={}
vm.runInNewContext(fs.readFileSync('src/ui/lens66.js','utf8'),lens)
const fit=[-300,-60,600,120],pads=[['1',2,100,20,'RECT',4,30,90]]
assert.equal(lens.frame66(pads,1,false,fit,1),null)
for(const std of [false,true])for(const ratio of [.3,1,3]){
 const to=lens.frame66(pads,2,std,fit,ratio)
 assert.ok(Math.abs(to[0]+to[2]/2+100)<1e-6)
 assert.ok(Math.abs(to[1]+to[3]/2-(std?20:-20))<1e-6)
 assert.ok(to[2]>=Math.max(fit[2],fit[3]*ratio)*.30-1e-6)
 assert.equal(lens.flight66(fit,to,0),fit)
 assert.equal(lens.flight66(fit,to,1),to)
 for(let i=0;i<=100;i++){
   const v=lens.flight66(fit,to,i/100)
   assert.ok(v.every(Number.isFinite)&&v[2]>0&&v[3]>0)
 }
}

const near=lens.flight66([0,0,180,240],[40,50,180,240],.5)
assert.deepEqual([...near],[20,25,180,240])
const far=lens.flight66([0,0,180,240],[560,0,180,240],.5)
assert.ok(far[2]<=180*1.24 && Math.abs(far[2]/far[3]-.75)<1e-6)
