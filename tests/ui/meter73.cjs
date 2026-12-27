const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const c={}
vm.runInNewContext(fs.readFileSync('src/ui/meter73.js','utf8'),c)
const pair=(r,p,x)=>[r,p,1,x,0]
const data={boost:[{vin:'VCC',out:'+10V',ind:'L1',diode:'D3',ic:'U2'}],nets:{
 GND:{ends:[pair('FPC1','2',0),pair('P1','7',10),pair('C15','2',40)]},
 VCC:{ends:[pair('FPC1','5',1),pair('P1','8',18)]},
 '+10V':{ends:[pair('FPC1','1',2),pair('C15','1',46)]}
}}
const p=c.plan73(data,'FPC1')
assert.equal(p.points[0].red[1],'8')
assert.equal(p.points[1].black[1],'2')
assert.equal(c.plan73(data,'FPC2'),null)
assert.equal(c.read73('3290 mV'),3.29)
for(const v of ['3.2 A','','12.2.3','2V 4V','OL','NaN','1e6','0x10'])assert.equal(c.read73(v),null)
for(const [vs,re] of [[[0],/上游/],[[-1],/停止/],[[3.29],/^$/],[[3.29,.18],/使能/],[[3.29,9.96],/初始化/],[[3.29,11.8],/分压/],[[3.29,15],/停止/]])assert.match(c.branch73(vs,p.t),re)
data.boost.push(data.boost[0])
assert.equal(c.plan73(data,'FPC1'),null)
data.boost.pop()
data.nets.GND.ends[2][3]=44
assert.equal(c.plan73(data,'FPC1'),null)
console.log('meter73 OK')
