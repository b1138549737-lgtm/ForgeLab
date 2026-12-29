// Synthetic inputs only. These checks do not talk to a model or a device.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const api=vm.createContext({})
for(const f of ['ledger61','workflow101','stages66','walk88'])
 vm.runInContext(fs.readFileSync('src/ui/'+f+'.js','utf8'),api)
const clone=x=>JSON.parse(JSON.stringify(x))
const part=(ref,id,extra={})=>({qty:1,valid:true,label:id+' 100nF C0603 C1234',model101:id,refs:[ref],...extra})
function board(name,id,side){
 const groups=[part('C1','ABCD123'),part('FPC1',id),part('R8','', {reason101:'缺少型号'})]
 groups.forEach((g,i)=>g.group=i+1)
 const refs=['C1','FPC1','R8']
 const pads=Object.fromEntries(refs.map(r=>[r,[[1,1]]]))
 return {board66:name,fingerprint57:'key',links57:refs.map(ref=>({ref,side})),groups61:groups,
  view59:{border:'M0 0L2 2',pads}}
}
const main=board('main','K-1234','顶面'),display=board('display','K-9876','底面')
const url='local'
const cart={material46:{evidence:main,note:'主板'},bank66:[display],files84:{digest101:'a',programs101:[{name:'firmware.bin'}],manuals:['M']}}
{
 const sw=board('panel','SW-NC-01','顶面')
 sw.groups61[1].label='SPDT NO/NC'
 sw.links57[1].value60='NO/NC'
 const read=()=>api.parts101({material46:{evidence:sw}},url).byRef.FPC1
 assert.equal(read().canTick,true)
 sw.links57[1].value60='N/C'
 assert.equal(read().canTick,false)
 sw.links57[1].value60=''
 sw.groups61[1].status='NC'
 assert.equal(read().canTick,false)
}
const data={url,firmware:{entries:[{name:'public.bin'}]}}
assert.equal(api.programFiles101(data,cart)[0].name,'firmware.bin')
assert.ok(api.boardReady101(main))
const changed=clone(main)
changed.view59.pads.C1=[]
assert.ok(!api.sameBoards101([main],[changed]))
assert.equal(api.setPart101(cart,url,display,'stock',0,true),false)
assert.equal(api.setPart101(cart,url,main,'stock',2,true),false)
assert.equal(api.setPart101(cart,url,main,'tick','R8',true),false)
assert.equal(api.setPart101(cart,url,main,'tick','C1',true),true)
assert.equal(api.setPart101(cart,url,main,'stock',0,true),true)
assert.equal(api.parts101(cart,url).tickTotal,2)
assert.match(api.reviewBlock101(cart,data,4),/1 个/)
assert.equal(api.setPart101(cart,url,main,'tick','FPC1',true),true)
assert.equal(api.reviewBlock101(cart,data,4),'')
assert.match(api.reviewBlock101(cart,data,6),/记录/)
const opts=api.progress98(cart,'采购物料还缺哪些？')
assert.equal(opts.pending101.ref,'FPC1')
assert.equal(opts.parts[0].board,'main')
assert.equal(opts.parts.length,1)
assert.equal(api.progress98(cart,'不需要充电功能，哪些可以先不买？').pending101,undefined)
assert.equal(api.progress98(cart,'两边的FPC1一样吗？').parts.length,2)
assert.equal(api.parts101(cart,url).byRef.FPC1.peers[0].model,'K-9876')
assert.equal(api.parts101(cart,url).byRef.FPC1.peers[0].side,'底面')
const rows=api.boardList80(cart,[main,display],url,null)
const tally=api.tally101(rows,[1,2])
assert.equal(tally.units,3)
assert.equal(tally.merged,1)
assert.equal(tally.parts,6)
assert.equal(tally.order.length,3)
assert.equal(tally.held.length,2)
assert.equal(tally.order[0].count,3)
assert.match(tally.text,/display × 2 · FPC1/)
assert.equal(api.tally101(rows,[1,0]).order.length,2)
for(const bad of [[-1,1],[0,0],[NaN,1],[true,2],[2,100],[1,0.9],[1]])assert.equal(api.tally101(rows,bad),null)
for(const other of ['ABCD123 100nF C0402 C1234','ABCD123 100nF C0603 C1235','ABCD123 100nF C0603']){
 const r=clone(rows);r[1].items[0].label=other
 assert.equal(api.tally101(r,[1,1]).merged,0)
}
let notes=['版本','工程','','','','程序记录','已观察'],verified=7
cart.checks88=['正常','正常','正常']
function swap(){
 const ev=cart.material46.evidence
 const stage=api.keepStage101(cart,notes,verified)
 const all=[cart.bank66[0],ev]
 const same=api.sameBoards101([ev,cart.bank66[0]],all)
 api.change80(cart,all,url)
 ;({notes,verified}=api.switched101(cart,stage,notes,verified,same))
}
swap()
assert.equal(verified,1)
assert.equal(notes[5],undefined)
assert.equal(cart.files84.digest101,undefined)
assert.equal(cart.files84.manuals[0],'M')
assert.equal(api.programFiles101(data,cart)[0].name,'public.bin')
assert.equal(api.parts101(cart,url).stock[0],false)
cart.files84.digest101='b'
cart.files84.programs101=[{name:'disp.hex'}]
cart.extraRev44=1
api.resetChecks101(cart)
notes[5]='显示板程序'
swap()
assert.equal(verified,7)
assert.equal(notes[5],'程序记录')
assert.equal(cart.files84.digest101,'a')
assert.equal(api.reviewBlock101(cart,data,6),'')
assert.equal(api.parts101(cart,url).stock[0],true)
assert.equal(api.parts101(cart,url).tick.FPC1,true)
api.supplement80(cart,{evidence:main,note:'补文字'})
assert.equal(api.parts101(cart,url).stock[0],true)
assert.equal(api.parts101(cart,url).tick.FPC1,true)
swap()
assert.equal(notes[5],'显示板程序')
assert.equal(cart.files84.digest101,'b')
api.resetChecks101(cart,true)
swap()
assert.equal(verified,1)
assert.match(api.reviewBlock101(cart,data,6),/记录/)
assert.equal(api.acceptance101(['异常','正常','不适用'],3).includes('异常'),true)
assert.ok(api.acceptance101(['不适用','不适用','不适用'],3))
assert.equal(api.acceptance101(['正常','正常','不适用'],3),'')
api.supplement80(cart,{evidence:changed})
assert.equal(cart.bank66,undefined)
assert.equal(cart.tick66,undefined)
assert.equal(cart.files84.digest101,undefined)
const mcu={groups61:[part('U1','ESP32-C3-MINI-1')]}
const bin=(s)=>({name:'firmware.bin',chip:s})
const fit=(...files)=>api.firmwareFit101(mcu,files).level
assert.equal(fit(bin('ESP32-C3')),'match')
assert.equal(fit(bin('ESP32-S3')),'conflict')
assert.equal(fit({...bin('ESP32-C3'),status:'格式异常'}),'conflict')
assert.equal(fit(bin('ESP32-S3'),bin('ESP32-C3')),'review')
assert.equal(fit({name:'examples/demo/firmware.bin',chip:'ESP32-C3'}),'unknown')
assert.equal(fit({name:'platformio.ini',targets101:['esp32-s3-devkitc-1']}),'conflict')
assert.equal(fit({name:'platformio.ini',targets101:['esp32-c3-devkitm-1','other']}),'review')
assert.equal(fit({name:'platformio.ini',env95:['esp32s3']}),'unknown')
assert.equal(api.target101('ESP32C311'),'')
assert.equal(api.target101('LOLIN_S3_MINI',true),'ESP32-S3')
assert.equal(api.target101('CH32V003F4U6'),'CH32V003')
assert.equal(api.target101('STM32F103C8T6'),'STM32F103')
console.log('workflow101 OK · board and file scope, merged order, progress, conflicts, observations')

{
 // Add a board without replacing the first. A changed SKU or fingerprint
 // must still invalidate only the changed board, never the other board.
 const single={material46:{evidence:main},checks88:{0:'正常',1:'正常',2:'正常'},
               files84:{digest101:'current'},bank66:[]}
 api.setPart101(single,url,main,'stock',0,true)
 api.setPart101(single,url,main,'tick','C1',true)
 let project=clone(single),record={notes:['版本','工程','PCB','备料','焊点','程序','验收'],verified:7}
 function select(boards){
  const stage=api.keepStage101(project,record.notes,record.verified)
  const same=api.sameBoards101([project.material46.evidence],[boards[0]])
  api.change80(project,boards,url)
  record=api.switched101(project,stage,record.notes,record.verified,same)
  project=clone(project)
 }
 select([display,main])
 assert.equal(record.verified,1)
 select([main,display])
 assert.equal(record.verified,7)
 assert.equal(record.notes[6],'验收')
 assert.equal(project.files84.digest101,'current')
 assert.equal(api.parts101(project,url).stock[0],true)
 assert.equal(api.parts101(project,url).tick.C1,true)
 assert.equal(project.checks88[1],'正常')
 select([display,main])
 select([changed,display])
 assert.equal(record.verified,1)
 assert.equal(api.parts101(project,url).stock[0],false)
 assert.equal(project.files84?.digest101,undefined)
}
{
 const a=board('A','K1','顶面'),b=board('B','K2','顶面')
 for(const e of [a,b])for(const p of e.links57)Object.assign(p,{linked:true,label:'完整'})
 const s={material46:{evidence:a},bank66:[b],checks88:['正常'],checkCount101:1}
 const rule={kind:'optional',refs:['C1'],quote:'可省略',countable:true}
 const key=JSON.stringify([rule.quote,['保留','省略']])
 s.decisions60={[key]:'省略'}
 s.lesson45={rev:0,url,steps:Array.from({length:7},(_,j)=>j===3?{choices60:[rule]}:{action:'旧指示'})}
 const tally=()=>api.tally101(api.boardList80(s,[a,b],url,s.lesson45),[1,1])
 assert.equal(tally().parts,3)
 const next=api.changeProgram101(s,url,['1','2','3','4','5','旧程序','旧验收'])
 assert.equal(next.length,5)
 assert.deepEqual(s.previousNotes101,['旧程序','旧验收'])
 assert.equal(s.lesson45.steps[3].choices60[0].quote,rule.quote)
 assert.equal(s.lesson45.steps[5].local,true)
 assert.equal(api.parts101(s,url).byRef.C1.status,'留空')
 assert.equal(api.parts101(s,url).byRef.C1.canTick,false)
 assert.equal(tally().parts,3)
 api.change80(s,[b,a],url)
 assert.equal(api.tally101(api.boardList80(s,[b,a],url,null),[1,1]).parts,3)
 api.change80(s,[a,b],url)
 api.supplement80(s,{evidence:a,note:'补了装配照片'})
 assert.equal(tally().parts,3)
}
assert.equal(fit(bin('ESP32-S3'),bin('ESP32-S3')),'conflict')
assert.equal(fit({name:'fw.hex',status:'格式异常'},{name:'a.uf2',status:'格式异常'}),'conflict')
assert.equal(fit({name:'partition.bin'}),'conflict')
assert.equal(fit({name:'firmware.bin'},{name:'platformio.ini',targets101:['esp32-c3-devkitm-1']}),'review')
assert.equal(fit(bin('ESP32-C3'),{name:'platformio.ini',targets101:['esp32-s3-devkitc-1']}),'conflict')
assert.equal(fit({name:'bootloader.bin'},bin('ESP32-C3')),'review')
assert.equal(fit({name:'bootloader.bin',chip:'ESP32-S3'},bin('ESP32-C3')),'conflict')
assert.equal(fit({name:'fw/bootloader.bin',chip:'ESP32-C3'},bin('ESP32-C3')),'match')
assert.match(api.reviewBlock101({material46:{evidence:mcu}},{firmware:{entries:[bin('ESP32-S3'),bin('ESP32-S3')]}},5),/ESP32-S3/)
assert.equal(fit({name:'platformio.ini',targets101:['esp32-c3-devkitm-1'],partialTarget101:true}),'review')
{
 const index={firmware:{entries:[{name:'firmware.bin',package:'v1.zip'},{name:'firmware.bin',package:'v2.zip'}]}}
 const choice={files84:{known95:true,linkedPackage101:'v1.zip',programs101:[{name:'local.bin'}]}}
 const selected=api.programFiles101(index,choice)
 assert.equal(selected.length,1)
 assert.equal(selected[0].package,'v1.zip')
 choice.files84.linkedPackage101='wrong.zip'
 assert.equal(api.programFiles101(index,choice)[0].name,'local.bin')
 delete choice.files84.linkedPackage101
 assert.equal(api.programFiles101(index,choice)[0].name,'local.bin')
}
console.log('workflow101 OK · adding a board, changing a program and rejecting mismatching sets')

for(const note of ['未写入','本次尚未写入，等待配套固件','固件版本 1.2，写入失败']){
 assert.ok(api.programResult102('written',note))
}
assert.ok(api.programResult102('failed','固件 1.2'))
assert.ok(api.programResult102('pending','已测试'))
assert.equal(api.programResult102('notNeeded','无需烧录，作者说明这是纯模拟电路'),'')
assert.equal(api.programResult102('written','固件 1.2，已写入，正常启动'),'')
for(const name of ['firmware.bootloader.bin','sub/project_bootloader.bin']){
 assert.equal(fit({name,chip:'ESP32-S3'},bin('ESP32-C3')),'conflict')
 assert.equal(fit({name,chip:'ESP32-C3'},bin('ESP32-C3')),'match')
}
assert.equal(fit({name:'bootloader.bin',chip:'ESP32-C3'},{name:'b.bootloader.bin',chip:'ESP32-C3'},bin('ESP32-C3')),'review')
assert.equal(api.firmwareFit101({groups61:[{valid:false,conflict102:'U1 型号冲突'}]},[bin('ESP32-S3')]).level,'conflict')
{
 const ev=board('test','K1','顶面')
 ev.groups61[0].refs.push('C2')
 ev.groups61[0].qty=2
 ev.links57.push({ref:'C2',side:'顶面'})
 ev.view59.pads.C2=[[1,1]]
 for(const p of ev.links57)Object.assign(p,{linked:true,label:'完整'})
 const rule={kind:'optional',refs:['C2'],quote:'可省略',countable:true}
 const key=JSON.stringify([rule.quote,['保留','省略']])
 const c={material46:{evidence:ev},decisions60:{[key]:'省略'},assembly101:{key:api.key80(ev),url,choices60:[rule]}}
 const check=()=>api.parts101(c,url).groups[0]
 assert.equal(check().count,1)
 for(const i of [0,1])assert.equal(api.setPart101(c,url,ev,'stock',i,true),true)
 assert.equal(check().ready,true)
 rule.refs=['C1']
 assert.equal(check().ready,false)
 c.decisions60[key]='保留'
 assert.equal(check().count,2)
 assert.equal(check().ready,false)
 assert.equal(api.parts101(c,url).stock[1],true)
}
