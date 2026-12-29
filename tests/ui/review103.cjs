const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const api=vm.createContext({})
for(const file of ['workflow101','ledger61','walk88'])
 vm.runInContext(fs.readFileSync('src/ui/'+file+'.js','utf8'),api)
for(const name of ['ESP32C3','ESP32C3FH4','ESP32-C3']){
 const ev={groups61:[{label:name,valid:true}]}, files=[{name:'app.bin',chip:'ESP32-C3'}]
 const fit101=api.firmwareFit101(ev,files)
 assert.equal(fit101.level,'match')
 assert.doesNotMatch(JSON.stringify(api.route97(api.firmware95(files),{ev,fit101,esp:true})),/不一致/)
}
for(const value60 of ['不焊','DNP','N/C','NO/NC']){
 const ev={board66:'A',fingerprint57:'a',groups61:[{valid:true,label:'10K',qty:2,refs:['R1','R2']}],
 links57:['R1','R2'].map(ref=>({ref,side:'顶面',linked:true,label:ref,value60:ref==='R2'?value60:''}))}
 const cart={material46:{evidence:ev}}, n=value60==='NO/NC'?2:1
 assert.equal(api.ledger61(ev,[]).groups[0].count,n)
 assert.equal(api.parts101(cart,'').groups[0].count,n)
 assert.equal(api.boardList80(cart,[ev,{...ev,board66:'B'}],'',null)[0].total,n)
 ev.inferred103=true
 assert.equal(api.parts101(cart,'').groups[0].canStock,false)
}
