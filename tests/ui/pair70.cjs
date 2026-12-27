const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const card={getBoundingClientRect:()=>({top:0}),scrollTop:0}
const c={esc:s=>s,btn:s=>s, $:id=>id==='coach68'?card:id==='source70'?{getBoundingClientRect:()=>({top:136})}:null}
vm.runInNewContext(fs.readFileSync('src/ui/coach68.js','utf8'),c)
const p=c.data={ref:'FPC1',side:'顶面',pads:[['1',1],['2',1],['3',1]]}
function render(i){
 vm.runInNewContext('coach68={p:data,guide:direction68(data),desc:"test",initial:0};coachPage68('+i+')',c)
}
render(0)
assert.equal(card.scrollTop,0)
p.pair70={reverse:true,left:{signals:['A','B','C']},right:{signals:['C','D','A']},hits:[1,3],board:'peer'}
render(4)
assert.equal(card.scrollTop,130)
assert.match(card.innerHTML,/2　B.*2　D/)
assert.ok(card.innerHTML.indexOf('2　B')<card.innerHTML.indexOf('1　A'))
assert.ok(card.innerHTML.includes('setPin69(String(2))'))
delete p.pair70
p.manual70='TPS61040DBVR'
render(1)
assert.match(card.innerHTML,/联网核对手册/)
console.log('Board pairing UI OK')
