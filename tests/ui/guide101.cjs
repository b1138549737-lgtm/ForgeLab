// Offline state checks. Browser layout and native EDA are checked separately.
const assert=require('node:assert/strict')
const fs=require('node:fs'),vm=require('node:vm')
const read=name=>fs.readFileSync('src/ui/'+name,'utf8')
const html=read('guide64.html'),js=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'))
// Transforming the scrolling content can break hit testing after a board dialog in WebView2.
assert.doesNotMatch(js.slice(js.indexOf('function paint(model)')),/\btarget\.animate\(/)
const scripts='common66 lens66 board66 model67 coach68 route72 meter73 diagnose74 stages66 walk88 build96'.split(' ')
const addons=scripts.map(name=>read(name+'.js')).join('\n').replace(read('model67.js').split('// VIEW67')[0],'')
new vm.Script(js.replace('host.loaded(window,',()=>addons+'\nhost.loaded(window,'))
const nodes={rail:{addEventListener(){}},advance:{},check64:{checked:true},lock:{},unlock101:{},notice:{}}
let tests=[],saved=[],attempts=0
const context=vm.createContext({
 document:{querySelectorAll(selector){
   const rows=tests.map((value,i)=>({value,closest:()=>({getAttribute:()=>['启动','主要功能','复测'][i]+' · 预期'})}))
   return selector.includes('异常')?rows.filter(n=>n.value==='异常'):rows
 }},
 $:id=>nodes[id],host:{snapshot:()=>({can:true}),stock89(){attempts++;return false},
   tick66(...args){saved=args;return false}},setTimeout(){},clearTimeout(){},b:null,part:null
})
const run=source=>vm.runInContext(source,context)
run(js.slice(js.indexOf('const icons='),js.indexOf('function paint(model)')))
for(const name of ['ledger61','stages66','walk88'])run(read(name+'.js'))
const model={id:'one',title:'可调电源 <实验>',url:'https://oshwhub.com/demo/supply',materials:[],points:[],stock:[],
 board:null,boards:[],lines:[],ev:null,files:[],group:[],route:['','','','已核对'],checks88:{},metrics:{chars:320,links:2},
 author101:{intro:'使用 <测试> 模块',checks:['原文 <片段>']},pos:0,verified:0}
context.model=model
run('m=model')
const page=i=>{model.pos=i;return run('step88(m.pos)')}
for(let k=0;k<7;k++){
 const step=page(k)
 assert.match(step,/class="main88"/)
 assert.doesNotMatch(step,/undefined|<实验>|<片段>|<测试>|pcb_disp|旋钮|升级模式/)
 assert.equal((step.match(/id="notes"/g)||[]).length,1)
}
assert.match(page(0),/使用 &lt;测试&gt; 模块/)
assert.match(page(0),/2 个附件入口/)
model.author101.version=['2.0 版本已更新','1.0版本不再提供更新']
assert.match(page(0),/2.0 版本已更新.*1.0版本不再提供更新/)
delete model.author101.version
assert.match(page(0),/class="hero88".*?<\/section><div class="row88"/)
assert.match(page(1),/读取已打开的 PCB/)
assert.match(page(2),/去工程核对/)
assert.match(page(2),/class="path92"/)
assert.match(page(3),/补充工程与 BOM/)
assert.match(page(4),/先准备可定位的板图/)
assert.match(page(5),/find95-public/)
assert.match(page(6),/原文 &lt;片段&gt;/)
assert.equal(run('acceptanceRows101().length'),3)
assert.equal(run('role92({name:"pcb_disp"})'),'显示板 · pcb_disp')
assert.equal(run('role92({name:"pcb_disp_adapter"})'),'pcb_disp_adapter')
const url=model.url
model.url='https://oshwhub.com/kakaka/3Plus/?from=local'
assert.equal(run('acceptanceRows101().length'),4)
assert.match(page(6),/旋钮/)
assert.match(run('role92({name:"pcb_disp"})'),/显示板/)
model.url=''
assert.doesNotMatch(page(0),/host\.source\(\)/)
assert.doesNotMatch(page(5),/find95-public/)
assert.match(page(5),/find95-source/)
model.url=url
model.name='已有工程';context.b={border:'M1 1'}
assert.match(page(1),/已有工程 · 当前板/)
assert.match(page(1),/打开 PCB/)
assert.match(page(2),/查看当前板图/)
context.b=null
const group=(ref,label,group)=>({refs:[ref],valid:true,qty:1,label,group})
const pads={R1:[['1',1]],D1:[['1',1]],C1:[['1',1]],U1:[['1',1]]}
const ev={board66:'A&B',fingerprint57:'v1',links57:Object.keys(pads).map(ref=>({ref,side:'顶面'})),
 groups61:[group('R1','10K',1),group('D1','DNP',2),group('C1','100nF',3),group('C1','100nF',4),group('U1','未知',5)],view59:{pads}}
Object.assign(model,{ev,materials:[{name:ev.board66,refs:4,groups:5}],
 points:ev.links57.map(p=>({...p,pads:pads[p.ref]}))})
model.parts101=run('parts101({material46:{evidence:m.ev}},m.url)')
model.stock=model.parts101.stock;model.tick=model.parts101.tick
assert.equal(model.parts101.stockTotal,1)
assert.equal(model.parts101.tickTotal,1)
assert.doesNotMatch(page(1),/打开 PCB</)
context.b={border:'M1 1'}
const purchase=page(3),assembly=page(4)
for(const section of [purchase,assembly]){
 assert.equal((section.match(/disabled/g)||[]).length,4)
 assert.match(section,/位号重复/)
 assert.match(section,/data-part66="D1"/)
}
assert.match(purchase,/A&amp;B/)
assert.doesNotMatch(purchase,/A&amp;amp;/)
assert.match(assembly,/class="fold88 joints88" open/)
context.control={checked:true,disabled:true,closest:()=>({dataset:{row89:'1'}})}
run('mark89(control)')
assert.equal(attempts,0)
assert.equal(context.control.checked,false)
context.control={checked:true}
run('ticked66(0,true,control)')
assert.equal(context.control.checked,false)
assert.equal(saved[2],ev)
assert.equal(model.tick.R1,undefined)
// A shared BOM row can include one fitted position and a second one marked DNP.
const pair={...ev,links57:[ev.links57[0],{...ev.links57[1],value60:'DNP'}],
 groups61:[{group:1,refs:['D1','R1'],label:'10K',qty:2,valid:true}]}
model.ev=pair
model.parts101=run('parts101({material46:{evidence:m.ev}},m.url)')
assert.equal(model.parts101.groups[0].count,1)
assert.deepEqual([...run('countedRefs101(m.ev.groups61[0])')],['R1'])
assert.match(page(3),/D1 · 留空/)
assert.match(page(3),/× 1/)
assert.doesNotMatch(page(3),/× 2/)
assert.equal(run('canTick101("D1")'),false)
assert.equal(run('canTick101("R1")'),true)
const button=nodes.nextJoint101={dataset:{}}
context.document.querySelector=s=>s.includes('.joints88')&&!s.includes('[open]')?{dataset:{part66:'R1'}}:null
run('suggestJoint101()')
assert.equal(button.hidden,false)
assert.equal(button.dataset.ref,'R1')
assert.equal(model.tick.R1,undefined)
context.document.querySelector=()=>null
run('suggestJoint101()')
assert.equal(button.hidden,true)
model.files=[{name:'platformio.ini',package:'source.zip'}];model.packs95=['source.zip']
assert.match(page(5),/id="build96"/)
model.fit101={level:'conflict',message:'目标冲突 <旧板>'}
const conflict=page(5)
assert.match(conflict,/目标冲突 &lt;旧板&gt;/)
assert.match(conflict,/find95-source/)
assert.match(conflict,/补充固件或源码/)
assert.doesNotMatch(conflict,/id="build96"|espEntry|save95\(/)
run('guard()')
assert.equal(nodes.advance.disabled,true)
assert.match(nodes.lock.textContent,/目标冲突/)
model.fit101=null
model.pos=model.verified=6
assert.match(run('footer91(6,m.route)'),/id=check64/)
for(const [values,disabled,reason] of [
 [['正常','异常','未测试'],true,/主要功能异常/],
 [['正常','正常','未测试'],true,/未测试/],
 [['不适用','不适用','不适用'],true,/没有正常实测项/],
 [['正常','正常','不适用'],false,/^$/]
]){
 tests=values;run('guard()')
 assert.equal(nodes.advance.disabled,disabled)
 assert.match(nodes.lock.textContent,reason)
}
run('guard({can:false,lock:"补齐记录"})')
assert.equal(nodes.advance.disabled,true)
assert.equal(nodes.lock.textContent,'补齐记录')
run('guard({can:false,lock:"请先关联真实 PCB，或使用预习浏览。"})')
assert.equal(nodes.unlock101.hidden,false)
assert.equal(nodes.unlock101.textContent,'去工程核对')
run('guard({can:false,lock:"请补充当前版的物料表。"})')
assert.equal(nodes.unlock101.textContent,'补充物料表')
nodes.check64.checked=false;run('guard()')
assert.equal(nodes.advance.disabled,true)
model.verified=1
assert.doesNotMatch(run('footer91(6,m.route)'),/id=advance/)
assert.match(run('footer91(6,m.route)'),/回到第 2 步/)
// Navigation from the assistant must not mark anything or accept arbitrary targets.
const seen=[]
const target={isConnected:true,getClientRects:()=>[{}],
 scrollIntoView:options=>seen.push(options.behavior),animate:()=>seen.push('animation'),
 classList:{add:cls=>seen.push(cls),remove(){}}}
nodes.content={querySelector:selector=>selector==='.hero88 + .row88'?target:null}
context.document.documentElement={dataset:{motion:'reduce'}}
context.still66=()=>false
model.pos=0
assert.equal(run('display100({target:"version"})'),true)
assert.deepEqual(seen,['instant','target101'])
assert.equal(run('display100({target:"unknown"})'),false)
assert.equal(run('display100({target:"constructor"})'),false)
assert.equal(run('display100({target:"stock"})'),false)
assert.equal(model.verified,1)
context.document.documentElement.dataset.motion=''
context.still66=()=>true
assert.equal(run('display100({target:"version"})'),true)
assert.deepEqual(seen.slice(-2),['instant','target101'])
context.still66=()=>false
assert.equal(run('display100({target:"version"})'),true)
assert.deepEqual(seen.slice(-2),['smooth','animation'])
console.log('guide101 OK · seven stages, empty inputs, live board, stock, assembly, firmware conflict, acceptance and preview')
