const assert=require('node:assert/strict')
const fs=require('node:fs')
const source=fs.readFileSync('src/ui/ledger61.js','utf8')
const {progress98,conflict98,invalidate98,stockKey89}=new Function(source+';return {progress98,conflict98,invalidate98,stockKey89}')()
const board=(name,label)=>({board66:name,fingerprint57:'private',links57:[{ref:'J1',side:'顶面'}],
 view59:{pads:{J1:[[10,20]]}},groups61:[{valid:true,refs:['J1'],label,qty:1}]})
const ev=board('main','A-12 连接器'), other=board('display','B-12')
const c={material46:{evidence:ev},bank66:[other],plan83:{step:3},tick66:{J1:true}}
assert.equal(conflict98(c),'J1')
assert.deepEqual(progress98(c,'先做什么？').parts,[])
const rows=progress98(c,'两边通用吗',[{q:'J1'}])
assert.deepEqual(rows.parts.map(r=>r.model),['A-12','B-12'])
assert.equal(rows.joints,1)
assert.ok(!JSON.stringify(rows).includes('private'))
c.stock89={[stockKey89(ev,ev.groups61[0])]:true}
assert.equal(progress98(c,'').stock,1)
assert.equal(conflict98(c),'')
invalidate98(c)
assert.equal(c.serial84,1)
assert.equal(c.plan83,undefined)
other.issues=['conflict']
assert.equal(progress98(c,'J1').parts.length,1)
console.log('context98 OK')
