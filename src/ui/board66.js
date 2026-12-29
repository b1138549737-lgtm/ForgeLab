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
   if(part&&to!==fit){rect.hidden=false;rect.dataset.ref=part.ref}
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
 const box=frame66(part.pads,layer,!!b.std,fit,a)
 if(!box){toast('这一面没有对应焊盘');return}
 move66(box)
}
function clear66(){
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
function pick(p,zoom=true,answer='',clicked=false){
 const target=p&&lookup64(p.ref)
 if(!target||!b){toast('没有唯一匹配的焊盘，请检查板件和位号。');return}
 let side=clicked?layer:side66(target)
 if(!side&&m.pos===3&&target.pads.length){
  const padLayer=target.pads[0][1]
  if([1,2].includes(padLayer)&&target.pads.every(p=>p[1]===padLayer))side=padLayer
 }
 if(!side){toast('装配面与焊盘信息不一致或缺失，请先核对原文件。');return}
 if(coach68&&coach68.p.ref!==p.ref)hideCoach68()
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
 if(stay)locate95(target)
 if(typeof assist90==='function')assist90()
 for(const node of document.querySelectorAll('[data-part66]'))node.classList.toggle('activePart66',node.dataset.part66===target.ref)
}
function face(l){
 halt66();close3D66()
 if(layer!==l){hideCoach68();part=null;infoAI66='';$('reticle66').hidden=true}
 layer=l;mirror=l===2;dock(true)
}
function fromSearch66(){
 const value=$('ref66').value.trim(),p=lookup64(value)
 if(p)pick(p)
 else toast('当前板未找到唯一的 '+value.slice(0,26)+'，请检查位号与板名。')
}
let showing100=false
function dock(on,byHand=true,preserve=false){
 if(byHand&&!showing100)manual=on
 if(on&&!b){toast('先在「工程核对」关联板图，再定位焊盘。');if(byHand&&m.pos!==1)host.next(1);on=false}
 if(on&&(!showing100||innerWidth<1400))host.closeChat()
 $('pin').setAttribute('aria-expanded',String(!!on))
 if(!on&&$('dock').contains(document.activeElement))$('pin').focus()
 $('dock').hidden=!on; if(typeof assist90==='function')assist90();$('pin').textContent=on?'收起板图':'查看 PCB'
 if(!on){hideCoach68();halt66();close3D66();return}
 if(byHand&&innerWidth<=1100)$('dock').querySelector('[aria-label="收起板图"]').focus()
 $('bname').textContent=m.materials[0]?.name||m.name
 $('bname').title=m.name
 $('faces').innerHTML=btn('正面','face(1)',layer===1?'on':'')+btn('背面','face(2)',layer===2?'on':'')+
 '<input id="ref66" list="refs66" placeholder="输入位号" maxlength=40 aria-label="搜索当前板位号" onkeydown="if(event.key===&quot;Enter&quot;)fromSearch66()">'+
 '<datalist id="refs66">'+b.points.map(p=>'<option value="'+esc(p.ref)+'">').join('')+'</datalist>'+btn('查找','fromSearch66()')+
 '<wa-switch size=small '+(silk?'checked':'')+' onchange="silk=this.checked;draw(false)">丝印</wa-switch> <wa-switch size=small '+(copper?'checked':'')+' onchange="copper=this.checked;draw(false)">铜层</wa-switch>'
 $('ref66').value=part?.ref||''
 $('stamp66').textContent=[layer===1?'TOP  正面':'BOTTOM  背面',part?.ref,part?part.pads.length+' 个焊盘':''].filter(Boolean).join('    /    ')
 const group87=part&&m.ev?.tag87&&m.ev?.groups61?.find(g=>g.refs.includes(part.ref))
 $('info').textContent=group87?[part.ref,part.side,group87.label,'BOM 第 '+group87.group+' 组 · 每板 '+group87.qty+' 件'].filter(Boolean).join(' · '):(part?[part.label?.startsWith(part.ref+' · ')?'':part.ref,part.label?.includes(part.side)?'':part.side,part.label||part.bom,part.issue].filter(Boolean).join(' · '):'点击焊盘或输入位号 · 滚轮缩放 · 拖动平移')+(b.warning?'　'+b.warning:'')
 if(part&&!side66(part))$('info').textContent=part.ref+' · 仅定位焊盘，安装方向待核。请对照作者装配图。'
 $('answer66').hidden=!infoAI66
 if(infoAI66)$('answer66').innerHTML='<b>复刻助手 · '+esc(part.ref)+'</b> '+esc(infoAI66)+btn('返回对话','host.ask()')
 draw(!preserve);boardDrawn66=m.name
}
function setRail66(v){mini=!!v;if(m)rail()}
function liveView66(){
 return {ref:part?.ref,layer,board:$('bname').textContent,scope,fit,active:!!lensJob66,hidden:$('dock').hidden,
         assembly:scene66?.snapshot(),origin:m?.ev?.origin66}
}
function close3D66(){
 job67?.abort();job67=null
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
   s.innerHTML='<div class="row66">'+labels.map((name,i)=>btn(name,'phase66('+i+')')).join('')+'</div><div class="row66">'+
      btn('展开分层','explode66()')+btn('重置视角','scene66.reset()')+btn('返回 2D','close3D66()','blue')+'</div><small></small>'
   if(m.ev?.origin66==='live'){
     const load=document.createElement('button')
     load.id='load67';load.textContent=hasModel95()?'查看已加载模型':'从 EDA 加载器件模型';load.onclick=()=>real67()
     s.querySelector('.row66:nth-child(2)').prepend(load)
   }
   s.hidden=false
   const bounds=$('svg').querySelector('path').getBBox()
   scene66=window.ForgeScene66.mount(box,b,{x:bounds.x,y:bounds.y,width:bounds.width,height:bounds.height},layer,
       still66,()=>{if(ticket===sceneTicket66){close3D66();toast('显卡上下文已释放，已恢复 2D 板图。')}})
   $('modelLabel66').hidden=false
   phase66(3)
   if(!sketch&&hasModel95()&&$('load67'))await real67()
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
 if(scene66)$('steps66').querySelector('.row66:nth-child(2) button').textContent=scene66.explode()?'合拢图层':'展开分层'
}
window.addEventListener('pagehide',clear66)
