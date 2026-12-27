const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const c={esc:x=>String(x).replaceAll('<','&lt;'),box:(t,b)=>t+b,tool:()=>'',list:()=>''}
vm.createContext(c)
for(const f of ['ledger61','stages66'])vm.runInContext(fs.readFileSync('src/ui/'+f+'.js','utf8'),c)
const point=ref=>({ref,linked:true,label:ref,pads:[1]})
const group=(group,...refs)=>({group,refs,qty:refs.length,valid:true,label:'test'})
const ev={links57:['J1','R1','R2','D1','C1'].map(point),
 groups61:[group(1,'R1','R2'),group(2,'J1','U1'),group(3,'J1'),{...group(4,'C1'),label:'<script>',qty:null,valid:false}],duplicates62:{P1:2}}
const choices=[{kind:'pair',terms:['A','B'],quote:'test',refs:['R1','R2'],countable:true}]
const cart={decisions60:{'["test",["A","B"]]':'A'}}
const before=JSON.stringify(ev)
const plan=c.reviewPlan79(ev,choices,cart)
assert.equal(plan.totals['计入'],1)
assert.equal(plan.totals['待核'],4)
assert.equal(plan.totals['留空'],1)
assert.equal(c.reviewPlan79(ev,choices,cart,{warnings:[1],notes:[]}).totals['待核'],6)
assert.equal(JSON.stringify(ev),before)
c.m={points:ev.links57,ev,purchase79:plan}
const html=c.purchase66()
for(const word of ['U1','D1','当前板图无此位号','表内未找到','P1 × 2','原表 待核','R2 · 留空','&lt;script>','BOM 位号重复'])assert.ok(html.includes(word),word)
assert.ok(!html.includes('<script>'))
assert.equal((html.match(/data-part66="J1"/g)||[]).length,1)
assert.ok(c.plan61(plan.groups,plan.totals,'x',[]).text.includes('待核 4 位'))
console.log('purchase79 OK')
