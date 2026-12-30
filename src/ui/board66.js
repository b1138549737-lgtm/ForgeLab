let lensJob66=0,arrival66,scene66=null,sceneTicket66=0,infoAI66='',boardDrawn66='',frameKey66=''
function halt66(complete=false){
 cancelAnimationFrame(lensJob66);lensJob66=0
 if(complete&&arrival66)viewport(arrival66)
 arrival66=null
}
function move66(to){
 if(!to||!b)return
 halt66()
 const rect=$('reticle66')
 rect.hidden=true
 const done=()=>{
   viewport(to);arrival66=null;lensJob66=0
   if(part&&!batch104&&to!==fit){rect.hidden=false;rect.dataset.ref=part.ref}
 }
 if(still66()||!scope){done();return}
 const start=performance.now(),from=scope.slice()
 const travel=Math.hypot((to[0]+to[2]/2-from[0]-from[2]/2)/to[2],(to[1]+to[3]/2-from[1]-from[3]/2)/to[3])
 const duration=Math.min(860,380+travel*185+Math.abs(Math.log(to[2]/from[2]))*115)
 arrival66=to
 function fly(now){
   if($('dock').hidden||!b||arrival66!==to){halt66();return}
   const t=Math.max(0,Math.min(1,(now-start)/duration))
   if(t>=1){done();return}
   viewport(flight66(from,to,t));lensJob66=requestAnimationFrame(fly)
 }
 lensJob66=requestAnimationFrame(fly)
}
function center(){
 if(!part){toast('点击焊盘或输入位号，例如 '+(b?.points[0]?.ref||'U1'));return}
 const el=$('svg'),a=el.clientWidth/Math.max(el.clientHeight,1)
 const box=frame66(batch104?[...batch104].flatMap(r=>lookup64(r)?.pads||[]):part.pads,layer,!!b.std,fit,a)
 if(!box){toast('这一面没有对应焊盘');return}
 move66(box)
}
function clear66(){
 batch104=null
 hideCoach68()
 halt66();close3D66();infoAI66='';boardDrawn66='';frameKey66=''
 $('answer66').hidden=true;$('reticle66').hidden=true
 $('svg').replaceChildren();$('dock').classList.remove('expand')
}
function lookup64(ref){
 const matches=b?.points.filter(p=>p.ref.toUpperCase()===String(ref).toUpperCase())
 return matches?.length===1?matches[0]:null
}
function side66(p){
 const layer=/底|背|^B$/i.test(p.side)?2:/顶|正|前|^T$/i.test(p.side)?1:0
 if(layer&&p.pads.some(x=>x[1]===layer||x[1]===12))return layer
 const sides=[...new Set(p.pads.map(x=>x[1]).filter(x=>x===1||x===2))]
 return layer===0&&sides.length===1?sides[0]:null
}
function pick(p,zoom=true,answer='',clicked=false,batch=null){
 const target=p&&lookup64(p.ref)
 if(!target||!b){toast('没有唯一匹配的焊盘，请检查板件和位号。');return}
 let side=clicked?layer:side66(target)
 if(!side&&m.pos===3&&target.pads.length){
  const padLayer=target.pads[0][1]
  if([1,2].includes(padLayer)&&target.pads.every(p=>p[1]===padLayer))side=padLayer
 }
 if(!side){toast('装配面与焊盘信息不一致或缺失，请先核对原文件。');return}
 if(coach68&&coach68.p.ref!==p.ref)hideCoach68()
 batch104=batch
 const flip=side!==layer
 const stay=!!scene66&&!$('scene66').hidden
 if(!stay)close3D66()
 halt66()
 $('reticle66').hidden=true
 host.remember69?.(target.ref);part=target;layer=side;mirror=side===2;infoAI66=answer
 const keep=!!scope&&!!boardDrawn66&&!$('dock').hidden
 // Opposite board face uses the mirrored X coordinate for the same physical area.
 if(keep&&flip)viewport([-scope[0]-scope[2],...scope.slice(1)])
 dock(true,true,keep)
 if(zoom)center()
 if(stay){if(batch104)locateGroup104();else locate95(target)}
 if(typeof assist90==='function')assist90()
 for(const node of document.querySelectorAll('[data-part66]'))node.classList.toggle('activePart66',node.dataset.part66===target.ref)
}
function face(l){
 halt66();close3D66()
 if(layer!==l){batch104=null;hideCoach68();part=null;infoAI66='';$('reticle66').hidden=true}
 layer=l;mirror=l===2;dock(true)
}
function fromSearch66(){
 const value=$('ref66').value.trim(),p=lookup64(value)
 if(p)pick(p)
 else {
  halt66();hideCoach68();batch104=null;part=null;infoAI66='';host.remember69?.(null)
  $('reticle66').hidden=true;$('answer66').hidden=true;$('stamp66').textContent=layer===2?'背面':'正面'
  for(const n of document.querySelectorAll('.activePart66'))n.classList.remove('activePart66')
  markers104([]);draw(false);assist90()
  $('info').textContent=value?'当前板未找到唯一的 '+value.slice(0,26)+'，已清除上次定位。':'请输入位号，例如 U1。'
  toast($('info').textContent)
 }
}
let showing100=false
function dock(on,byHand=true,preserve=false){
 if(byHand&&!showing100)manual=on
 if(on&&!b){toast('先在「工程核对」关联板图，再定位焊盘。');if(byHand&&m.pos!==1)host.next(1);on=false}
 if(on&&(!showing100||innerWidth<1400))host.closeChat()
 $('pin').setAttribute('aria-expanded',String(!!on))
 if(!on&&$('dock').contains(document.activeElement))$('pin').focus()
 $('dock').hidden=!on; if(typeof assist90==='function')assist90();$('pin').textContent=on?'收起板图':'查看 PCB'
 if(!on){batch104=null;hideCoach68();halt66();close3D66();return}
 if(byHand&&innerWidth<=1100)$('dock').querySelector('[aria-label="收起板图"]').focus()
 $('bname').textContent=m.materials[0]?.name||m.name
 $('bname').title=m.name
 if(window.guide108)guide108.faces({layer,refs:b.points.map(p=>p.ref),silk,copper,face,search:fromSearch66,
   setSilk:v=>{silk=v;draw(false)},setCopper:v=>{copper=v;draw(false)}})
 else $('faces').innerHTML=btn('正面','face(1)',layer===1?'on':'')+btn('背面','face(2)',layer===2?'on':'')+
 '<input id="ref66" list="refs66" placeholder="输入位号" maxlength=40 aria-label="搜索当前板位号" onkeydown="if(event.key===&quot;Enter&quot;)fromSearch66()">'+
 '<datalist id="refs66">'+b.points.map(p=>'<option value="'+esc(p.ref)+'">').join('')+'</datalist>'+btn('查找','fromSearch66()')+
 '<wa-switch size=small '+(silk?'checked':'')+' onchange="silk=this.checked;draw(false)">丝印</wa-switch> <wa-switch size=small '+(copper?'checked':'')+' onchange="copper=this.checked;draw(false)">铜层</wa-switch>'
 $('ref66').value=part?.ref||''
 $('stamp66').textContent=[layer===1?'TOP  正面':'BOTTOM  背面',part?.ref,part?part.pads.length+' 个焊盘':''].filter(Boolean).join('    /    ')
 const group87=part&&m.ev?.tag87&&m.ev?.groups61?.find(g=>g.refs.includes(part.ref))
 $('info').textContent=group87?[part.ref,part.side,group87.label,'BOM 第 '+group87.group+' 组 · 每板 '+group87.qty+' 件'].filter(Boolean).join(' · '):(part?[part.label?.startsWith(part.ref+' · ')?'':part.ref,part.label?.includes(part.side)?'':part.side,part.label||part.bom,part.issue].filter(Boolean).join(' · '):'点击焊盘或输入位号 · 滚轮缩放 · 拖动平移')+(b.warning?'　'+b.warning:'')
 if(part&&!side66(part))$('info').textContent=part.ref+' · 仅定位焊盘，安装方向待核。请对照作者装配图。'
 $('answer66').hidden=!infoAI66
 if(infoAI66&&globalThis.pcb110)pcb110.answer($('answer66'),part.ref,infoAI66,()=>host.ask())
 else if(infoAI66)$('answer66').innerHTML='<b>复刻助手 · '+esc(part.ref)+'</b> '+esc(infoAI66)+btn('返回对话','host.ask()')
 draw(!preserve);boardDrawn66=m.name
 if(batch104){$('info').textContent=groupText104();$('stamp66').textContent='本面 '+batch104.size+' 处'}
}
function setRail66(v){mini=!!v;if(m)rail()}
function liveView66(){
 return {ref:part?.ref,layer,board:$('bname').textContent,scope,fit,active:!!lensJob66,hidden:$('dock').hidden,
         assembly:scene66?.snapshot(),origin:m?.ev?.origin66}
}
function close3D66(){
 job67?.abort();job67=null
 schedule104()
 sceneTicket66++;scene66?.dispose();scene66=null
 if(coach68?.path){coach68.path=null;coachPage68(coach68.i)}
 if(coach68){coach68.map=null;coach68.pin='';pins69()}
 $('scene66').replaceChildren();$('scene66').hidden=true
 $('steps66').hidden=true;$('modelLabel66').hidden=true
 $('dock').classList.remove('mode3D66')
}
function locate95(target){
 const picker=$('stepRefs67')
 if(picker){
  picker.value=target.ref.toUpperCase()
  if(picker.value){picker.onchange();return}
  scene66.highlight([]);scene66.reset()
 }else if(scene66?.locate95?.(target.ref)){
  if(!job67)$('modelLabel66').textContent=target.ref+' · 装配示意 · 位置来自 PCB 焊盘'
  return
 }
 if(!job67)$('modelLabel66').textContent=target.ref+' 没有独立模型，可在 2D 查看焊盘'
}
async function open3D66(sketch=false){
 if(!b?.points?.length||!b.border||b.outlineWarning){toast('需要可信板框和焊盘才能进入装配预览。');return}
 if($('dock').hidden)dock(true)
 halt66();close3D66()
 const ticket=sceneTicket66,box=$('scene66')
 markers104([])
 box.hidden=false;box.textContent='正在加载本机 3D 引擎…'
 $('dock').classList.add('mode3D66')
 try{
   if(!window.ForgeScene66){
     const src=await host.scene()
     if(ticket!==sceneTicket66)return
     const tag=document.createElement('script')
     tag.textContent=src;document.head.append(tag);tag.remove()
   }
   if(ticket!==sceneTicket66)return
   box.replaceChildren()
   const labels=['裸板','低矮器件','芯片','接口与其余器件']
   const s=$('steps66')
   if(globalThis.pcb110)pcb110.sketch(s,{labels,phase:phase66,explode:explode66,reset:()=>scene66.reset(),close:close3D66,
     load:m.ev?.origin66==='live'?()=>real67():null,cached:hasModel95()})
   else {
   s.innerHTML='<div class="row66">'+labels.map((name,i)=>btn(name,'phase66('+i+')')).join('')+'</div><div class="row66">'+
      '<button id=explode110 onclick="explode66()">展开分层</button>'+btn('重置视角','scene66.reset()')+btn('返回 2D','close3D66()','blue')+'</div><small></small>'
   if(m.ev?.origin66==='live'){
     const load=document.createElement('button')
     load.id='load67';load.textContent=hasModel95()?'查看已加载模型':'从 EDA 加载器件模型';load.onclick=()=>real67()
     s.querySelector('.row66:nth-child(2)').prepend(load)
   }
   }
   s.hidden=false
   const bounds=$('svg').querySelector('path').getBBox()
   scene66=window.ForgeScene66.mount(box,b,{x:bounds.x,y:bounds.y,width:bounds.width,height:bounds.height},layer,
       still66,()=>{if(ticket===sceneTicket66){close3D66();toast('显卡上下文已释放，已恢复 2D 板图。')}})
   $('modelLabel66').hidden=false
   phase66(3)
   if(!sketch&&hasModel95()&&$('load67'))await real67()
   else if(batch104)locateGroup104()
   else if(part)locate95(part)
 }catch(e){
   if(ticket===sceneTicket66){close3D66();toast('3D 预览不可用，保留 2D 实板定位。')}
 }
}
function phase66(n){
 if(!scene66)return
 const state=scene66.stage(n)
 $('steps66').querySelectorAll('.row66:first-child button').forEach((btn,i)=>btn.classList.toggle('on',i===n))
 $('steps66').querySelector('small').textContent='显示 '+state.count+' / '+state.total+' 个示意体'+(m.points.length>state.total?' · '+(m.points.length-state.total)+' 个位置未建模':'')+' · 拖动旋转'
}
function explode66(){
 if(scene66)$('explode110').textContent=scene66.explode()?'合拢图层':'展开分层'
}
window.addEventListener('pagehide',clear66)

let batch104=null,pending104=0
function groupText104(){
 return (layer===1?'正面':'背面')+' · 本组高亮 '+batch104.size+' 处 · 点击单个位号单独查看'
}
function group104(index,side){
 const refs=[...new Set(m.ev.groups61[index].refs)]
 const valid=refs.map(lookup64).filter(p=>p&&side66(p))
 if(!valid.length){toast('没有能确认板面和焊盘的位号');return}
 side=side|| (valid.some(p=>side66(p)===layer)?layer:side66(valid[0]))
 const here=valid.filter(p=>side66(p)===side)
 const other=valid.length-here.length
 hideCoach68()
 pick(here[0],true,'',false,new Set(here.map(p=>p.ref)))
 const button=document.querySelector('.joints88[open] .all104')
 if(button&&other){
  button.textContent='全部高亮 · 切到'+(side===1?'背面':'正面')+' · '+other+' 处'
  button.onclick=()=>group104(index,3-side)
 }
 if(valid.length<refs.length||other)toast('本面 '+here.length+' 处，另一面 '+other+' 处，无法定位 '+(refs.length-valid.length)+' 处')
}
function locateGroup104(){
 const refs=[...batch104]
 const ok=scene66.batch104?scene66.batch104(refs):scene66.locate95(refs[0],refs)&&scene66.snapshot().marked104===refs.length
 if(!ok){close3D66();toast('本组部分器件缺少模型，已用 2D 焊盘定位');return}
 $('modelLabel66').textContent=groupText104()
}
function schedule104(){
 if(pending104)return
 pending104=requestAnimationFrame(()=>{
  pending104=0
  if(!$('scene66').hidden)return
  const root=$('svg'),points=[]
  if(part&&b&&!$('dock').hidden&&root.clientWidth){
   const matrix=root.getScreenCTM(),rect=root.getBoundingClientRect()
   if(matrix)for(const ref of batch104||[part.ref]){
    const p=lookup64(ref)
    const v=p&&frame66(p.pads,layer,!!b.std,fit)
    if(!v)continue
    const pt=new DOMPoint(v[0]+v[2]/2,v[1]+v[3]/2).matrixTransform(matrix)
    points.push([ref,(pt.x-rect.left)/rect.width,(pt.y-rect.top)/rect.height])
   }
  }
  markers104(points)
 })
}
function markers104(points){
 const root=$('markers104'),w=root.clientWidth,h=root.clientHeight
 const used=[],dense=points.length>1
 root.classList.toggle('dense104',dense)
 const cells=new Map()
 function cell(x,y){return Math.floor(x/24)+','+Math.floor(y/24)}
 for(const [,u,v] of points){
  const k=cell(u*w,v*h)
  if(!cells.has(k))cells.set(k,[])
  cells.get(k).push([u*w,v*h])
 }
 function crowded(x,y){
  for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){
   if(cells.get(cell(x+i*24,y+j*24))?.some(([l,t])=>Math.hypot(l-x,t-y)<18))return true
  }
  return false
 }
 let i=0
 for(const [ref,u,v] of points){
  if(!(u>=0&&u<=1&&v>=0&&v<=1))continue
  const x=u*w,y=v*h
  let el=root.children[i++]
  if(!el){el=document.createElement('span');el.append(document.createElement('i'));root.append(el)}
  el.dataset.ref=ref
  el.style.transform='translate('+x+'px,'+y+'px)'
  const dirs=[0,180,90,270,45,315,135,225]
  const angle=dirs.find(a=>{
   const dx=x+27*Math.sin(a*Math.PI/180),dy=y-27*Math.cos(a*Math.PI/180)
   if(dx<10||dy<12||dx>w-10||dy>h-12||crowded(dx,dy)||used.some(([l,t])=>Math.hypot(dx-l,dy-t)<20))return false
   used.push([dx,dy]);return true
  })??(y<35?180:0)
  el.firstChild.style.rotate=angle+'deg'
 }
 while(root.children.length>i)root.lastChild.remove()
}
