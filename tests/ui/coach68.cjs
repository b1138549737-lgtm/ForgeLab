const assert=require('node:assert/strict')
const fs=require('node:fs'),vm=require('node:vm')
const c={}
vm.runInNewContext(fs.readFileSync('src/ui/coach68.js','utf8'),c)
const part={ref:'FPC1',side:'顶面',pads:[['1',1],['2',1],['MP',1]]}
const card=c.direction68(part)
assert.equal(card.rows.length,5)
assert.equal(card.pin,true)
assert.match(card.rows[1][1],/不能决定排线触点/)
assert.match(card.rows[3][1],/避开塑料件/)
assert.doesNotMatch(card.rows.flat().join(""),/锁扣/)
assert.match(card.rows[4][1],/不要上电/)
for(const pads of [[['MP',1]],[['1',1],[1,2]]]){
  const info=c.direction68({...part,pads})
  assert.equal(info.pin,false)
  assert.doesNotMatch(info.rows[1][1],/点「查/)
}
assert.match(c.direction68({...part,ref:'U1'}).rows[3][1],/隐藏焊盘/)
assert.match(c.direction68({...part,ref:'LED1'}).rows[1][1],/极性/)
assert.match(c.direction68({...part,ref:'J1',pads:[[1,12]]}).rows[3][1],/通孔脚/)
assert.match(c.direction68({...part,ref:'J2',label:'FFC connector'}).rows[1][1],/线序/)
console.log('Assembly cards OK')
