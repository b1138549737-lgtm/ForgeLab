// Intent is explicit. The model never supplies coordinates or marks a physical step complete.
let geometry68=null,coach68=null
function direction68(p){
 const pin=p.pads.filter(x=>String(x[0])==='1')
 const fpc=/^(FPC|FFC)\d/i.test(p.ref)||/\b(?:FPC|FFC)[- ]/.test(p.label||'')
 const ic=/^(?:U|IC|Q|LDO)\d/i.test(p.ref)
 const diode=/^(?:D|LED)\d/i.test(p.ref)
 const smd=p.pads.every(x=>x[1]!==12)
 const anchor=pin.length===1?'点「查 1 脚」，把高亮焊盘和封装图的 1 脚标记对齐。':'焊盘 1 未唯一标出，请打开同版封装图核对。'
 return {pin:pin.length===1,rows:[
   ['认清器件',p.ref+' 位于 PCB '+p.side+'，共有 '+p.pads.length+' 个焊盘。按 BOM 和料袋核型号，固定焊脚也可能计入焊盘数。'],
   ['核对方向',anchor+(fpc?'对照手册的插入口、固定结构和触点图，再查排线两端线序。板面不能决定排线触点朝向。':ic?'对照实物圆点或缺口与手册的顶视图，注意底视图会反向。':diode?'查具体型号的极性标记和原理图，不能只凭焊盘编号判断正负。':'先确认是否有极性或机械定位要求。')],
   ['断电试放','断开电源和电池，在放大视野下试放，逐脚对齐，检查相邻器件和外壳的空间。'+(fpc?'暂不插排线，确认插入口无遮挡。':'')+'方向或型号未确认就停在这里。'],
   ['固定与焊接',smd?(ic?'先核对是否有底部隐藏焊盘。若有，按器件手册的回流工艺处理，勿只焊外圈。':'')+'仅对可手焊的外露引脚，少量助焊剂辅助，先点固一端，复查对齐后固定另一端，再逐脚少量补锡。'+(fpc?'避开塑料件，按手册核对固定脚要求。':''):'核对插入方向和高度。仅对确定的通孔脚，从焊接面先固定一个脚，检查贴合后再焊其余脚。混合封装另查贴片脚。'],
   ['放大复查','断电检查相邻脚有无连锡、漏焊和偏移，对照原理图核对异常导通。'+(fpc?'确认固定结构完好和排线方向再装排线。':'')+'看不清或有疑点时先不要上电。']
 ]}
}
function hideCoach68(){
 coach68=null;$('coach68')?.remove()
 $('dock').classList.remove('coaching68')
}
function coachPage68(i){
 if(!coach68||i<0||i>4)return
 const {p,guide,desc}=coach68;coach68.i=i
 const node=$('coach68'),row=guide.rows[i]
 if(globalThis.pcb110){
   pcb110.coach(node,{coach:coach68,page:coachPage68,one:()=>pinOne68(),ask:askMore68,finish:hideCoach68})
   pcb110.source($('source70'),{coach:coach68,pin:setPin69,search:search70})
 }else node.innerHTML='<div class="head68"><b>'+esc(p.ref)+'　'+esc(row[0])+'</b><small>装配参考　'+(i+1)+' / 5</small></div>'+
 '<div class="meter68">'+guide.rows.map((r,j)=>'<button title="'+esc(r[0])+'" class="'+(j<=i?'lit':'')+'" onclick="coachPage68('+j+')"></button>').join('')+'</div>'+
 '<div id="pins69"></div><p>'+esc(row[1])+'</p><div id="source70">'+panel70(coach68)+'</div><details '+(i===coach68.initial?'open':'')+'><summary>助手答复与工程依据</summary><p>'+esc(desc)+'</p><small>'+esc(p.label||p.bom||'型号待核')+'</small></details>'+
 '<div class="actions68">'+(i?btn('上一步','coachPage68('+(i-1)+')'):'')+(guide.pin?btn('二维 1 脚','pinOne68()'):'')+btn('追问','askMore68()')+btn(i===4?'结束预习':'下一步',i===4?'hideCoach68()':'coachPage68('+(i+1)+')','next68')+'</div>'
 pins69();node.scrollTop=p.pair70&&i===4?$('source70').getBoundingClientRect().top-node.getBoundingClientRect().top+node.scrollTop-6:0
}
function pinOne68(n='1'){
 if(!coach68)return
 const p=coach68.p
 close3D66();layer=side66(p);mirror=layer===2;part=p
 dock(true);center()
 markPad81(p,n)
 coach68.pin=n;pins69()
}
function markPad81(p,n){
 const one=[...$('svg').querySelectorAll('[data-ref]')].filter(el=>el.dataset.ref===p.ref&&el.querySelector('title')?.textContent===p.ref+' · '+n)
 if(one.length===1){
   one[0].setAttribute('fill','#19e6ff')
   $('stamp66').textContent=p.ref+'  /  青色为焊盘 '+n+' · '+p.side
 }else toast('当前面无法唯一定位焊盘 '+n)
}
function askMore68(){
 if(coach68)host.ask((m.materials[0]?.name||'当前板')+' 的 '+coach68.p.ref+'，')
}
async function teach68(p,desc,q){
 if(!lookup64(p.ref)||!side66(p))return
 const view=scene66?($('stepRefs67')?'model':'sketch'):chatView95||'2d'
 chatView95=''
 hideCoach68()
 pick(p,true,desc)
 const initial=/排线|线序|跨板|两端|另一端|待核|需要核对/.test(q)&&(p.pair70||profile69(p)==='afc')?4:/方向|朝向|极性|\d+\s*脚|正反|插入|引脚|号脚/.test(q)?1:/焊接前|试放/.test(q)?2:/怎么焊|如何焊|焊接顺序/.test(q)?3:/焊|装配|安装/.test(q)?2:0
 coach68={p,desc,guide:direction68(p),i:initial,initial}
 coach68.guide.rows=lesson69(p,coach68.guide.rows)
 if(p.pair70){
   const pair=p.pair70,n=pair.left.signals.length
   coach68.guide.rows[4]=['对照两端','先断电核对两端 1 脚。按编号'+(pair.reverse?'倒序':'同序')+'比较有 '+pair.hits.length+'/'+n+' 个同名。不能据此决定插法。']
 }
 const owner=coach68
 const node=document.createElement('section');node.id='coach68'
 $('dock').append(node);$('dock').classList.add('coaching68')
 coachPage68(initial)
 if(host.look.sheet70&&p.manual70)search70()
 const request3d=/三维|3D/i.test(q)
 if(view==='sketch'&&!request3d){
  if(!scene66)await open3D66(true)
  return
 }
 if((view==='2d'&&!request3d)||host.look.manual3d||m.ev?.origin66!=='live'||/只看\s*2D|仅用二维|不要三维|不要\s*3D/i.test(q)){if(!pathStart72(q)){const n=pinRequest69(q);if(n)pinOne68(n)}return}
 if(!scene66)await open3D66()
 if(owner!==coach68||!scene66)return
 if($('load67'))await real67()
 if(owner!==coach68)return
 if(pathStart72(q))return
 if($('stepRefs67')?.value){
   const n=pinRequest69(q);if(n)setPin69(n)
 }else{
   const reason=$('modelLabel66').textContent
   close3D66();center()
   const n=pinRequest69(q);if(n)pinOne68(n)
   toast('已定位到 2D 焊盘。'+reason.slice(0,56))
 }
}

// Pro pad coordinates use 10 mil units, STEP uses mm. Require a complete
// one-to-one row at the package seating plane, independent of mesh order.
function contacts69(p,ids,meshes){
 const out=new Map(),pads=p.pads
 if(!ids?.length||pads.length<2||pads.length>96||new Set(pads.map(x=>String(x[0]))).size!==pads.length||
    !pads.every(x=>/^[1-9]\d*$/.test(x[0])&&x[1]===pads[0][1]&&[1,2].includes(x[1])&&x[4]==='RECT'))return out
 const sign=pads[0][1]===1?1:-1
 let z=Infinity
 for(const i of ids){
   const a=meshes[i]?.points
   if(!a?.length)return new Map()
   for(let j=2;j<a.length;j+=3)z=Math.min(z,sign*a[j])
 }
 for(const i of ids){
   let x=Infinity,y=Infinity,r=-Infinity,t=-Infinity
   const a=meshes[i].points
   for(let j=0;j<a.length;j+=3)if(sign*a[j+2]-z<.025){
     x=Math.min(x,a[j]);r=Math.max(r,a[j]);y=Math.min(y,a[j+1]);t=Math.max(t,a[j+1])
   }
   if(r-x<.025||t-y<.025)continue
   const hits=pads.filter(([,l,u,v,type,w,h,angle=0])=>{
     const c=Math.cos(angle*Math.PI/180),s=Math.sin(angle*Math.PI/180)
     const dx=(x+r)/2-u*.254,dy=(y+t)/2-v*.254
     return Math.abs(dx*c+dy*s)+(Math.abs(c)*(r-x)+Math.abs(s)*(t-y))/2<=w*.127+.07&&
       Math.abs(dy*c-dx*s)+(Math.abs(s)*(r-x)+Math.abs(c)*(t-y))/2<=h*.127+.07
   })
   if(hits.length>1)return new Map()
   if(!hits.length)continue
   const n=String(hits[0][0])
   if(out.has(n))return new Map()
   out.set(n,i)
 }
 return out.size===pads.length?out:new Map()
}
function profile69(p){
 const s=p.label||''
 if(/\bAFC24-S10FIA-00\b/i.test(s)&&p.pads.length===12&&/\bC262680\b/.test(s))return 'afc'
 if(/\bTP4054-42-SOT25-?R\b/i.test(s)&&p.pads.length===5&&/\bC32574\b/.test(s))return 'tp'
 return ''
}
function lesson69(p,rows){
 const kind=profile69(p)
 if(kind==='afc')return [
 ['辨认接口','AFC24-S10FIA-00 · 嘉立创 C262680。10 个触点，间距 0.5 mm，另有两侧固定脚。12 个焊盘不等于 12 芯排线。'],
 ['认清两端','先看 1 脚，再切到 10 脚。把插口和两侧固定脚与实物对照。目录标注无锁扣，不要撬动塑料件。'],
 ['断电试放','断开电池和外部供电，先不插线。对齐整排细脚和两侧固定片，确认插口有进线空间。若实物带活动扣，先复核型号。'],
 ['固定与焊接','先点固一侧固定片，放大看 10 脚是否逐一居中。再固定另一侧，逐脚少量上锡，避免加热塑料。偏位或连锡时暂停。'],
 ['核对排线','断电放大复查焊点。目录标注双面接触、适配厚度 0.3 mm。先核对另一端型号、两端 1 脚和线序。同面或异面未确认前不要插线。']]
 if(p.manual70==='TPS61040DBVR'&&p.pads.length===5)return [
 ['辨认升压芯片','TPS61040DBVR · SOT-23-5。先核对 DBV 封装和实物料袋，不能混用六脚 DRV 列。'],
 ['对照顶视图','TI 手册 DBV 列依次为 1 SW、2 GND、3 FB、4 EN、5 VIN。将三脚侧与焊盘对应，再对照实物标记。'],
 ['断电试放','断开电池与外部电源，确认三脚侧和两脚侧均居中。注意周围电感、二极管的空间。'],
 ['定位焊接','方向确认后先点固一角，放大检查其余四脚居中再固定对角。检查相邻引脚间有无锡桥。'],
 ['核对反馈路径','保持断电，在原理图确认 3 脚 FB 的反馈分压和 4 脚 EN 的控制来源。仅凭型号不能确认输出电压。']]
 if(kind==='tp')return [
 ['核对充电芯片','TP4054-42-SOT25R · 5 脚。对照拓微 TP4054 手册引脚说明，主板与显示板同位号不代表同型号。'],
 ['找 1 脚','按手册顶视图核对三脚侧，1 脚 CHRG、2 脚 GND、3 脚 BAT。不要把库模型上的小圆点直接当作定位证据。'],
 ['断电试放','断开电池和外部电源。三脚对三焊盘，两脚对另两焊盘。确认 4 脚 VCC 和 5 脚 PROG 位置。'],
 ['定位焊接','确认方向后先点固一角。检查五脚贴合，再固定对角并焊其余外露脚，避免锡桥。'],
 ['断电复查','对照原理图检查 BAT、VCC、GND 附近是否连锡。有疑问时保持电池断开。']]
 // Package-level fallbacks use only actual pad and BOM evidence.
 const copy=rows.map(row=>row.slice())
 if(/^R\d+$/i.test(p.ref)&&p.pads.length===2&&/\bR\d{4}\b/i.test(p.label||'')){
   copy[1]=['核对阻值','普通双端贴片电阻无需区分正负。看料袋阻值、精度和封装，不能凭颜色区分同尺寸的电阻。']
 }else if(/^C\d+$/i.test(p.ref)&&p.pads.length===2){
   copy[1]=['确认电容类型','先看料袋和型号是否明确为无极性瓷片。钽电容或电解电容要另查极性标记，不能把 1 脚一律当正极。']
 }else if(/^LED\d+/i.test(p.ref)){
   copy[1]=['核对发光二极管','对照具体型号的阴极标记与原理图 K 端。不同型号的缺口、色点含义可能不同，不能套用同一朝向。']
 }else if(/^(?:SW|USB)\d+/i.test(p.ref)){
   copy[2]=['核对机械位置','断开电源和电池。先对齐外壳开孔、板边和固定柱，检查插拔或按压空间，再核对信号焊盘。']
 }
 return copy
}
function pinLabel69(p,n){
 if(profile69(p)==='afc')return +n>10?'固定焊盘 '+n:'触点 '+n
 if(p.manual70==='TPS61040DBVR'&&p.pads.length===5)return n+' 脚 · '+['','SW','GND','FB','EN','VIN'][n]
 if(profile69(p)==='tp')return n+' 脚 · '+['','CHRG','GND','BAT','VCC','PROG'][n]
 return n+' 号焊盘'
}
function pinRequest69(s){
 const all=[...s.matchAll(/(?:第\s*)?(\d{1,3})\s*(?:号\s*)?(?:引脚|脚|焊盘)|(?:焊盘|引脚|pin)\s*(\d{1,3})/ig)]
 return all.length===1?all[0][1]||all[0][2]:''
}
function setPin69(n){
 const c=coach68
 if(!c)return
 if(!c.p.pads.some(x=>String(x[0])===n)){toast('当前器件没有此焊盘编号');return}
 const id=c.map?.get(n)
 if(id==null||!scene66){pinOne68(n);return}
 c.pin=n
 scene66.highlight([id],true)
 scene66.focus([id],side66(c.p))
 $('modelLabel66').textContent=c.p.ref+' · '+pinLabel69(c.p,n)+' · STEP 几何匹配'
 $('pins69')?.querySelector('[data-pin69="'+n+'"]')?.scrollIntoView({block:'nearest',inline:'nearest'})
 for(const el of $('coach68').querySelectorAll('[data-pin69]'))el.setAttribute('aria-pressed',String(el.dataset.pin69===n))
}
function pins69(){
 const c=coach68
 if(!c||!$('pins69'))return
 const list=c.p.pads.map(x=>String(x[0])).filter(n=>/^[1-9]\d{0,2}$/.test(n)).sort((a,b)=>a-b)
 if(list.length>96||new Set(list).size!==list.length)return
 if(globalThis.pcb110)pcb110.pins($('pins69'),{list,selected:c.pin,model:!!(scene66&&c.map?.size),label:n=>pinLabel69(c.p,n),select:setPin69})
 else $('pins69').innerHTML='<small>'+(scene66&&c.map?.size?'3D 引脚':'2D 焊盘')+'</small>'+list.map(n=>'<button data-pin69="'+n+'" aria-pressed="'+(c.pin===n)+'" title="'+esc(pinLabel69(c.p,n))+'" onclick="setPin69(\''+n+'\')">'+n+'</button>').join('')
}

// A short summary for the next approved question. No raw coordinates or mesh data.
function evidence69(p){
 if(!geometry68||!m.ev?.fingerprint57||geometry68.fp!==m.ev.fingerprint57||geometry68.id!==m.id)return null
 const hits=geometry68.result.nodes.filter(([ref])=>ref.toUpperCase()===p.ref.toUpperCase())
 if(hits.length!==1)return null
 const pins=contacts69(p,hits[0][1],geometry68.result.meshes)
 if(!pins.size)return null
 return {ref:p.ref,pins:[...pins.keys()].map(Number).sort((a,b)=>a-b)}
}

function panel70(c){
 const p=c.p,pair=p.pair70
 if(p.ambiguous70)return '<small>有多组跨板候选，请先核实另一端的板名和接口。</small>'
 if(pair){
   const {left:a,right:b,reverse,hits}=pair,n=a.signals.length
   const diff=a.signals.map((_,i)=>i+1).filter(i=>!hits.includes(i))
   const order=[...diff,...hits]
   const cells=order.map(k=>{
     const i=k-1,v=a.signals[i]
     const j=reverse?n-i-1:i,match=hits.includes(i+1)
     return '<button class="'+(match?'same':'check')+'" onclick="setPin69(String('+(i+1)+'))"><span>'+(i+1)+'　'+esc(v)+'</span><span>'+(j+1)+'　'+esc(b.signals[j])+'</span><small>'+(match?'同名':'待核')+'</small></button>'
   }).join('')
   return '<details class="pair70" '+(c.i===4?'open':'')+'><summary>跨板核对 · '+esc(pair.board)+' / '+esc(b.ref)+'　'+hits.length+'/'+n+' 同名</summary>'+
   '<small>本板 → 对端 · 差异优先 · 点击定位本板</small><div class="grid70">'+cells+'</div><p>'+esc(a.model)+' · '+esc(a.side)+' ↔ '+esc(b.model)+' · '+esc(b.side)+'</p>'+
   '<small>原理图与 PCB 同名脚数　当前板 '+a.matched+' · 另一板 '+b.matched+'。未匹配不等于接错。</small></details>'
 }
 if(!p.manual70)return ''
 const r=c.manual
 return '<div class="sheet70">'+(r?'<details open><summary>'+esc(p.manual70)+' · '+esc(r.domain)+'</summary><small>'+esc(r.status)+(r.modelPage?' · 型号 p.'+r.modelPage:'')+(r.pinPage?' · 引脚 p.'+r.pinPage:'')+'</small>'+r.pages.map((v,i)=>'<p>第 '+v+' 页　'+esc(r.lines[i])+'</p>').join('')+'</details>':btn(c.searching?'正在查找厂商 PDF…':'联网核对手册 · '+esc(p.manual70),'search70()')+(c.failed?'<small>未取得对应资料，请重新读取板图或稍后重试。</small>':''))+'</div>'
}
async function search70(){
 const c=coach68
 if(!c?.p.manual70||c.searching||c.manual)return
 c.searching=true
 const update=()=>{
   if(c!==coach68||!$('source70'))return
   if(globalThis.pcb110)pcb110.source($('source70'),{coach:c,pin:setPin69,search:search70})
   else $('source70').innerHTML=panel70(c)
 }
 update()
 try{
   const r=await host.sheet70(m.ev.fingerprint57,c.p.ref)
   if(r?.domain&&Array.isArray(r.pages))c.manual=r
 }catch{}
 c.searching=false;c.failed=!c.manual;update()
}
