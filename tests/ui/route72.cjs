const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const c={pinRequest69:s=>s.match(/第(\d+)脚/)?.[1]||'',toast:()=>{}}
vm.runInNewContext(fs.readFileSync('src/ui/route72.js','utf8'),c)
const row={lines:[[1,2,0,3,0],[1,0,0,1,0],[2,1,0,2,0]]}
const result=c.order72(row,['J1','1',1,0,0])
assert.equal(result.lines[0],row.lines[1])
assert.equal(result.lines[1],row.lines[2])
assert.equal(result.lines[2],row.lines[0])
assert.equal(row.lines[0][1],2)
const port={ref:'FPC4'}
const make=pin=>({ends:[['FPC4',pin,1,0,0],['U7','5',1,2,2]]})
c.coach68={p:port}
c.b={routes72:{nets:{MOSI:make('6'),VCC:make('5'),SCLK:make('7')},boost:[]}}
c.show72=()=>{}
for(const [q,pin] of [['供电','5'],['MOSI 到哪里','6'],['第7脚信号','7']]){
 assert.equal(c.pathStart72(q),true)
 const s=c.coach68.path
 assert.equal(s.list[s.index].pin,pin)
}
assert.equal(c.pathStart72('第8脚信号'),false)
assert.equal(c.pathStart72('怎么焊'),false)
console.log('Route selection OK')
