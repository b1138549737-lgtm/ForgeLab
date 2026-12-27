const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm')
const c={}
vm.runInNewContext(fs.readFileSync('src/ui/coach68.js','utf8'),c)
const pads=[['2',1,10,0,'RECT',2,4],['1',1,0,0,'RECT',2,4]]
const mesh=(x,z=1.6)=>({points:[x-.1,-.1,z,x+.1,.1,z,x,0,z+.5]})
const data=[mesh(0),mesh(2.54),mesh(0,2)]
const fit=(ps,ms=data)=>c.contacts69({pads:ps},ms.map((_,i)=>i).reverse(),ms)
assert.deepEqual([...fit(pads)].map(pair=>[...pair]).sort(),[['1',0],['2',1]])
assert.equal(fit(pads,[...data,mesh(0)]).size,0)
assert.equal(fit(pads,[mesh(0),mesh(3)]).size,0)
assert.equal(fit([pads[0],pads[0]]).size,0)
assert.equal(fit([pads[0],['1',12,0,0,'RECT',2,4]]).size,0)
assert.equal(c.pinRequest69('FPC1 第10脚怎么判断方向？'),'10')
assert.equal(c.pinRequest69('第1脚和第10脚'),'')
assert.equal(c.pinRequest69('FPC1'),'')
const info={label:'AFC24-S10FIA-00 C262680',pads:Array(12)}
assert.match(c.lesson69(info,[])[1][1],/无锁扣/)
assert.equal(c.profile69({...info,pads:Array(10)}),'')
assert.equal(c.pinLabel69(info,'11'),'固定焊盘 11')
console.log('Pin mapping OK')

for(const ref of ['LED1','R2','C3','USB1','SW1']){
 const rows=c.lesson69({ref,pads,label:'R0603'},Array.from({length:5},()=>['x','y']))
 assert.ok(rows.some(row=>row[0]!=='x'))
}
