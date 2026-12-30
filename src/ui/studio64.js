// One state owner: this shell projects the existing wizard, never advances it directly.
;window.studio64=(()=>{
 const starred=new Set()
 const frame=el('iframe','')
 frame.id='studio64';frame.title='ForgeLab 工作区'
 const clean=s=>typeof s==='string'&&s.length<1600000&&/^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(s)?s:''
 let screen='',child=null,serial=0,reading=false
 function mount105(){
   document.body.classList.add('full64')
   frame.hidden=false
 }
 function tools(node){child?.toast(node?.textContent||'项目未保存，已保留当前步骤。请重试。')}
 function tool(id){
   if(id==='local85'){window.showLocal85();return}
   if(id==='lesson'&&$('make45')){if($('make45').disabled||window.lessonBusy66)child?.toast('正在生成，请稍候');else $('make45').click();return}
   if(id==='scan'&&screen==='guide'){boards66('list');return}
   if(id==='config'||id==='edaEntry'||id==='espEntry'){$(id).click();return}
   if(id==='note'&&child?.document.getElementById('notes')){
    const n=child.document.getElementById('notes')
    for(let d=n;d;d=d.parentElement)if(d.tagName==='DETAILS')d.open=true
    n.focus();return
   }
   if(child?.files105)child.files105(id)
   else child?.toast('请先选择项目。')
 }
 // Decode just the selected view. The workspace never leaves process memory.
 const views101={home:'__HOME64__',guide:'__GUIDE64__'}
 const pages101=new Map()
 let request101=0
 const classicSource110='__CLASSIC110__'
 let classic110
 function classicControls110(){
   return classic110??=decode110(classicSource110)
 }
 async function decode110(encoded){
   const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))
   const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
   return new Response(stream).text()
 }
 async function unpack101(encoded){
   const text=await decode110(encoded)
   if(!text.includes('host.loaded(window,'))throw Error('Missing studio view')
   const source=window.shell108?'':await classicControls110()
   return text.replace('/*CLASSIC110*/',()=>source)
 }
 async function show(which){
   if(screen===which)return
   const request=++request101
   screen=which;child=null
   frame.setAttribute('aria-busy','true')
   try{
     if(!pages101.has(which))pages101.set(which,unpack101(views101[which]))
     const page=await pages101.get(which)
     if(request===request101&&screen===which)frame.srcdoc=page
   }catch{
     pages101.delete(which)
     if(request===request101){
       screen=''
       frame.srcdoc='<p>工作区未能加载。请更新 WebView2 后重新启动 ForgeLab。</p>'
     }
   }finally{
     if(request===request101)frame.removeAttribute('aria-busy')
   }
 }
 function status(){
   const ev=cart.material46?.evidence,board=linkedBoard&&boardData
   const view=ev?.view59
   const points=view?(ev.links57||[]).map(x=>({...x,pads:view.pads?.[x.ref]||[]})):ev?.links57||board?.points||[]
   const lesson=cart.lesson45
   const sheet=lesson?.url===data.url&&lesson.rev===revision80(cart)&&lesson.steps?.length===7?lesson.steps[pos]:null
   const local=data.guide39?.[pos]||{}
   const proof=proof55(data,publicTag,linkedBoard,cart,pos,verified,localDocs())
   const confirm=[...document.querySelectorAll('#wizard .wActions button')].find(x=>/^确认并继续|^确认自查完成/.test(x.textContent))
   const extra=cart.bank66||[],bank=ev?[ev,...extra]:[]
   const parts=parts101(cart,data.url),files=[...programFiles101(data,cart)]
   const report=cart.files84?.report105
   const reports=[...(report?[report]:data.reports105||[]),...(cart.table105?[cart.table105]:[])]
   if(!cart.files84?.digest101)for(const r of reports)for(const entry of r.programs||[]){
     if(!files.some(x=>x.name===entry.name&&x.package===r.name))files.push({...entry,package:r.name})
   }
   const fit=firmwareFit101(ev,files)
   return {reports105:reports,photos103:cart.photos103===true,author101:data.author101||{},fit101:fit,parts101:parts,fabViews92:pos===2?bank:[],fab88:data.fab88||{},checks88:cart.checks88||{},id:liveId,branches84:branches84(cart),labels84:milestones84,files84:materials84(cart),known95:!!(cart.files84?.known95||cart.files84?.programs101?.length),plan83:cart.plan83?.rev===revision80(cart)&&cart.plan83.done===verified?cart.plan83:null,metrics:data.metrics66||{},partial:data.partialMaterials||{},lesson:sheet?cart.lesson45:null,
     boards80:pos===3?boardList80(cart,bank,data.url,sheet?cart.lesson45:null):[],
     materials:bank.map(x=>({name:boardName(x),refs:x.links57?.length||0,groups:x.groups61?.length||0,origin:x.origin66||'file'})),
     stock:parts.stock,tick:parts.tick,url:data.url,key:spaceKey,cover:clean(data.cover),pos,verified,star:star(spaceKey),
     title:(data.title||'本机项目').split(' - 立创')[0].slice(0,90),route:route[pos],proof,
     step:sheet||local,ai:!!sheet,ev,points,
     purchase79:pos===3&&ev?.groups61?.length&&ev.links57?.length&&!sheet?.mount59&&(sheet?.choices60?.length||sheet?.intent62)
       ?reviewPlan79(ev,sheet?.choices60||[],cart,sheet?.intent62):null,board:view||(!ev&&board?.border?board:null),
     lines:ev?.lines||(!ev&&board?.lines)||[],name:ev?.head||board?.name||publicTag||'未关联 PCB',
     boards:ev?bank.map((x,i)=>({...data.coverage?.boards?.find(b=>x.tag87&&b.tag===x.tag87),tag:x.tag87||'local-'+i,name:x.board66})):data.coverage?.boards||[],tag:ev?.tag87||(!ev?publicTag:'local-0'),kit:data.kit,files:files.map(x=>({...x,boot102:bootFile102(x.name)})),packs95:data.firmware?.packages||[],routes97:data.firmware?.routes97||[],clues95:data.firmware?.clues||[],
     flashResult102:cart.flashResult102,notes:notes[pos]||'',previousNotes101:cart.previousNotes101?.[pos-5]||'',revision101:revision80(cart),lock:document.querySelector('#wizard .wStatus')?.textContent||'',
     can:!!confirm&&!confirm.disabled,esp:!$('espEntry').hidden,group:data.groups[route[pos][5]]||[]}
 }
 let painted110=false
 function measure110(view){
   if(painted110||!api.first_frame110)return
   requestAnimationFrame(()=>requestAnimationFrame(()=>{
     if(painted110||screen!=='home'||child!==view||!view.document.querySelector('#cards'))return
     painted110=true
     Promise.resolve().then(()=>api.first_frame110(Math.round(performance.now()))).catch(()=>{})
   }))
 }
 async function refresh(){
   if(!child||active||reading||spaceLoading)return
   sync65()
   const token=++serial
   if(screen==='home'){
     const result=await api.workspace_list().catch(()=>({error:'无法读取工作区，请重试。'}))
     if(token===serial&&child&&screen==='home'){
       starred.clear()
       for(const x of result.items||[])if(x.star)starred.add(x.key)
       child.library(result.items||[],result.error||'',result.location||'',result.interrupted110===true)
       measure110(child)
       if(result.error)child.toast(result.error)
     }
   }else if(data.groups&&guided)child.paint(status())
 }
 let assets107=window.assets108
 async function mount107(w,token){
   if(!api.frontend107)return
   try{
     assets107??=api.frontend107()
     const bundle=await Promise.race([assets107,new Promise(resolve=>setTimeout(resolve,2200))])
     if(!bundle||token!==request101||child!==w)return
     const doc=w.document,script=doc.createElement('script'),style=doc.createElement('style')
     script.textContent=bundle.js
     doc.head.append(script)
     if(!w.views107)throw Error('Missing workspace views')
     style.textContent=bundle.css
     doc.head.append(style)
   }catch{
     assets107=null
     if(child===w&&token===request101&&!w.views107&&!w.customElements.get('wa-button')){
       const content=await classicControls110()
       if(child!==w||token!==request101)return
       const script=w.document.createElement('script')
       script.textContent=content
       w.document.head.append(script)
     }
   }
 }
 function loaded(w,kind){if(kind===screen){child=w;child.applyLook66?.(look);child.document.body.classList.toggle('integrated65',integrated);mount107(w,request101).then(()=>{if(w===child)refresh()})}}
 async function navigate(){
   if(active||switching||spaceLoading||espRunning||monActive){child?.toast('请等待当前操作完成并停止串口监视');return}
   if($('qa').open)$('qa').close()
   if(!await saveSpace()){tools($('spaceStatus'));return}
   show(data.groups?'guide':'home');mount105()
   if(data.groups&&!guided){dispatch110('guided',true);render()}
   refresh()
 }
 async function home(){
   focus69=null
   if(window.lessonBusy66||active||switching||spaceLoading||espRunning||monActive||chatBusy||boardBusy66){child?.toast('请等待当前操作完成');return}
   await $('spaceNew').onclick()
   if(data.groups){tools($('spaceStatus'));return}
   await navigate()
 }
 async function open(key){
   if(active||reading||spaceLoading||boardBusy66||window.lessonBusy66)return
   await openSpace(key)
   if(!data.groups||spaceKey!==key){child?.toast($('spaceStatus').textContent);return}
   await navigate()
 }
 async function analyze(url,plain=false){
   if(active||reading||$('go').disabled){child?.toast('项目正在准备，请稍后重试');return}
   reading=true;child?.pending?.(true)
   const pulse=plain?flow66.begin('整理项目','读取公开文字','本机'):flow66.read(url)
   // The progress panel already announces each real step.
   $('url').value=url
   try{
     if(plain)await start(false)
     else await readLink(false)
   }finally{
     reading=false;child?.pending?.(false)
     flow66.finishRead(pulse,!!(active||data.groups||$('peek').open||document.getElementById('resume38')?.open))
     if(!active&&!$('peek').open&&!data.groups&&!document.getElementById('resume38')?.open)child?.retry(url,$('msg').textContent)
     else if(!active&&data.groups)navigate()
   }
 }
 function note(text){
   const area=document.querySelector('#wizard .stepNote')
   if(area){area.value=text;area.dispatchEvent(new Event('input'))}
 }
 function flashResult102(value){
   if(pos!==5||verified!==5||!['pending','failed','written','notNeeded'].includes(value))return
   cart.flashResult102=value
   invalidate98(cart)
   note(document.querySelector('#wizard .stepNote')?.value||'')
   spaceChanged()
 }
 function confirmStep(){
   const b=[...document.querySelectorAll('#wizard .wActions button')].find(x=>/^确认并继续|^确认自查完成/.test(x.textContent))
   if(b&&!b.disabled&&pos===verified&&(pos<2||child.document.getElementById('check64')?.checked)&&!child.document.getElementById('advance')?.disabled)b.click()
   else child?.toast(document.querySelector('#wizard .wStatus')?.textContent||'先按提示核对本步，再继续')
 }
 function ask(s){if(!active&&!spaceLoading)window.coach44.open(s||'')}
 function star(key){return starred.has(key)}
 async function favorite(){
   if(!await saveSpace()||!spaceKey)return
   try{const key=spaceKey;if(await api.preference64('star:'+key,!star(key)))starred.add(key);else starred.delete(key);refresh()}catch{child?.toast('当前环境无法保存收藏')}
 }
 let caption='',integrated=false
 function sync65(){
   const step=data.groups?pos:-1
   const title=(data.title||'').split(' - 立创')[0]
   if(caption===title+'#'+step)return
   caption=title+'#'+step
   api.title65?.(title,step)?.then(ok=>{
     integrated=!!ok
     child?.document.body.classList.toggle('integrated65',integrated)
   })
 }
 async function command65(action){
   if(boardBusy66||window.lessonBusy66||document.querySelector('dialog[open]:not(#qa)')||!child||active||reading||spaceLoading||switching||chatBusy)return

   if(child.document.querySelector('dialog[open]'))return
   if(action==='brand'){if(screen==='guide')await home();else child.nav('home')}
   if(action==='project'){
     if(screen==='home')child.searchBox()
     else{
       const d=$('spaceDialog')
       const resume=()=>{if(data.groups)navigate()}
       d.addEventListener('close',resume,{once:true})
       await listSpaces(false)
     }
   }
   if(action==='more'){
     if(screen==='home')child.start()
     else if($('qa').open)$('qa').close()
     else ask()
   }
   if(action==='settings')tool('config')
   if(action==='stage'){
     if(screen==='home')child.nav('all')
     else {$('qa').close();child.toggleSteps65()}
   }
 }
 const look={large101:false,list101:false,homefold101:false,dark:false,motion:false,manual3d:false,staychat:false,sheet70:false,accent:'blue',present:false}
 let lookVersion=0,boardBusy66=false
 function applyLook(){
   document.body.dataset.accent108=look.accent
   document.body.classList.toggle('flowDark66',look.dark)
   document.body.classList.toggle('large101',look.large101)
   document.body.classList.toggle('flowStill66',look.motion)
   document.body.classList.toggle('present66',look.present)
   child?.applyLook66(look)
   api.appearance66?.(look.dark,look.accent)?.catch(()=>{})
 }
 async function readLook66(){
   const v=lookVersion
   try{
     const [dark,motion,jade,violet,manual3d,staychat,sheet70,large101,list101,homefold101]=await Promise.all(['dark','motion','jade','violet','manual3d','staychat','sheet70','large101','list101','homefold101'].map(k=>api.preference64('look66:'+k,null)))
     if(v!==lookVersion)return
     Object.assign(look,{dark,motion,manual3d,staychat,sheet70,large101,list101,homefold101,accent:jade?'jade':violet?'violet':'blue'});applyLook()
   }catch{}
 }
 let prefChange=Promise.resolve()
 function setLook66(k,v){
   if(['dark','motion','present','manual3d','staychat','sheet70','large101','list101','homefold101'].includes(k))look[k]=!!v
   else if(k==='accent'&&['blue','jade','violet'].includes(v))look[k]=v
   else return
   if(k!=='present')lookVersion++
   applyLook()
   if(k!=='present'){
     const changes=k==='accent'?[['jade',v==='jade'],['violet',v==='violet']]:[[k,!!v]]
     prefChange=prefChange.then(async()=>{for(const [key,val] of changes)await api.preference64('look66:'+key,val)}).catch(()=>child?.toast('外观暂时只在当前窗口生效'))
   }
 }
 const refs=el('div','','prompts')
 const boardName=e=>e?.board66||e?.head?.split(' · ').at(-1)||'当前 PCB'
 function replyPins(turn,live=false){
   globalThis.assistant110?.clear(refs)
   refs.replaceChildren()
   const pins=[]
   function publish(){
     if(globalThis.assistant110)return assistant110.pins(refs,pins)
     for(const item of pins){
       const node=el('button',item.label);node.disabled=!!item.disabled;node.onclick=item.run
       if(item.title)node.title=item.title
       refs.append(node)
     }
   }
   if(!turn||screen!=='guide'||!child||!$('qa').open||!data.groups)return
   const vm=status(),reply=turn.reply,desc=[reply.answer,reply.action,reply.follow].filter(x=>typeof x==='string').join(' ')
   if(reply.plan83){
     const plan=reply.plan83
     if(turn.rev!==revision80(cart)||plan.done!==verified||!vm.plan83)return
     child?.assist90?.()
     const focus=plan.focus100
     if(focus&&turn.step===pos&&child.display100){
       const screen100=child, stamp=cart.serial84
       const view={label:focus.label}
       const show=()=>{
         if(screen100!==child||vm.id!==liveId||pos!==turn.step||stamp!==cart.serial84||
           vm.plan83!==cart.plan83||turn.rev!==revision80(cart)||plan.done!==verified||
           !$('qa').open||chatBusy||switching||boardBusy66)return
         const label=child.display100(focus)?'再次查看 · '+focus.label:'页面已变化，请重新核对'
         if(refs.firstElementChild)refs.firstElementChild.textContent=label
       }
       view.run=show
       pins.push(view)
       if(live&&!look.staychat)requestAnimationFrame(show)
       if(plan.step===pos)return publish()
     }
     const jump={label:'查看第 '+(plan.step+1)+' 步 · '+plan.title}
     jump.run=()=>{
       if(vm.id!==liveId||turn.rev!==revision80(cart)||plan.done!==verified||chatBusy||vm.plan83!==cart.plan83)return
       $('qa').close();goStep(plan.step)
     }
     pins.push(jump)
     return publish()
   }
   if(!vm.board||!desc)return
   if(reply.agent82){
     const a=reply.agent82,ev=vm.ev
     if(turn.rev!==revision80(cart)||ev?.board66!==a.board||!child.lookup64(a.ref))return
     const valid=()=>child&&liveId===vm.id&&vm.pos===pos&&vm.tag===publicTag&&ev===cart.material46?.evidence&&
       turn.rev===revision80(cart)&&$('qa').open&&!chatBusy
     const locate=()=>{
       if(!valid())return
       flow66.close()
       if(child.agentPin82(a))$('qa').close()
       else child.toast('板图已变化，请重新核对位号')
     }
     const show={label:'定位 '+a.ref+' · 1 号焊盘',run:locate}
     const jump={label:a.action==='purchase'?'查看采购清单':'查看装配步骤'}
     jump.run=()=>{if(valid()){$('qa').close();goStep(a.action==='purchase'?3:4)}}
     pins.push(show,jump);publish()
     if(live&&!look.staychat&&a.action==='locate'&&/定位|高亮|带我看|放大/.test(turn.q)&&
          !/不|别|只回答/.test(turn.q))requestAnimationFrame(locate)
     return
   }
   const matches=(text,ref)=>new RegExp('(?:^|[^A-Z0-9_])'+ref.replace(/[.*+?^$()|[\]\\]/g,'\\$&')+'(?![A-Z0-9_])','i').test(text)
   // A rejected answer contributes no technical instructions. A unique user
   // reference can still open the board for local inspection.
   const inspect=reply.kind==='local'&&(/需要额外复核/.test(reply.answer)||(child.pathQuestion72?.(turn.q)&&/当前证据未核对/.test(reply.answer)))&&!turn.localOnly
   const note=inspect?'本地工程定位 · '+reply.answer+' 请先核对实物和封装图，下面仅供断电预习。':desc
   const candidates=vm.points.filter(p=>p.pads?.length&&(matches(desc,p.ref)||matches(turn.q,p.ref)))
   const requested=vm.points.filter(p=>matches(turn.q,p.ref))
   const meter=child.symptom73?.(turn.q)
   if(child.diagnosis74?.(turn.q)&&vm.ev&&!/不要定位|只回答/.test(turn.q)){
     for(const row of vm.board?.routes72?.rails74||[]){
       if(requested.length&&!requested.some(x=>x.ref===row.ic))continue
       const btn={label:row.ic+' · '+row.kind+(row.points.length?' · 模拟排查':' · 缺少成对焊盘')}
       btn.disabled=!row.points.length
       btn.run=()=>{
         if(!child||vm.id!==liveId||vm.pos!==pos||now!==cart.material46?.evidence)return
         const pt=child.lookup64(row.ic)
         if(pt){remember69(pt.ref);flow66.close();child.teach68(pt,note,turn.q)}
       }
       pins.push(btn)
     }
   }
   if(meter&&!requested.length&&vm.ev?.origin66==='live'&&!/显示板|子板|副板|不要定位|只回答/.test(turn.q)){
     for(const point of vm.points.filter(p=>child.plan73(vm.board?.routes72,p.ref)).slice(0,6)){
       const btn={label:'模拟排查 · '+point.ref}
       btn.run=()=>{
         if(!child||vm.id!==liveId||vm.pos!==pos||now!==cart.material46?.evidence)return
         remember69(point.ref);flow66.close();child.teach68(child.lookup64(point.ref),note,turn.q)
       }
       pins.push(btn)
     }
   }
   const chosen=candidates.filter(p=>matches(turn.q,p.ref))
   const now=vm.ev, name=boardName(now), targets=[...new Set([...chosen,...candidates])].slice(0,6)
   const conflict=vm.materials.slice(1).some(x=>[desc,turn.q].some(s=>s.toLowerCase().includes(x.name.toLowerCase())))
   const unique=p=>candidates.filter(x=>x.ref===p.ref).length===1
   for(const p of targets.filter(unique)){
     const btn={label:(conflict?'仅查看当前板 ':'定位 ')+p.ref+' · '+p.side+' ↗'}
     btn.title=name+' · '+p.ref
     btn.run=()=>{
       if(!child||vm.id!==liveId||vm.pos!==pos||vm.tag!==publicTag||now!==cart.material46?.evidence)return
       const current=child.lookup64(p.ref)
       if(current)child.teach68(current,note,turn.q)
     }
     pins.push(btn)
   }
   publish()
   // Only an explicit request to show one known part may replace the chat with the board.
   if(live&&!look.staychat&&!conflict&&!turn.localOnly&&(reply.kind!=='local'||inspect)&&chosen.length===1&&requested.length===1&&unique(chosen[0])&&
        !/不要定位|不用定位|别定位|不打开|只回答|只说/.test(turn.q)&&/屏幕不亮|黑屏|不显示|万用表|测点|定位|高亮|带我看|指出位置|在板上找|显示位置|在哪|哪里|哪边|怎么焊|如何焊|方向|朝向|装配|怎么装|极性|怎么判断|哪个面|哪一面|\d+\s*脚|引脚|焊盘|排线|线序|试放|焊接|放大|手册|跨板|两端|另一端|信号|供电|电源|电压|走线|路径|到哪|去哪|升压|反馈|MOSI|SCLK|VCC/i.test(turn.q)){
     if(/显示板|子板|副板/.test(turn.q)&&!/显示板|子板|副板|disp/i.test(name))return
     if(/主板/.test(turn.q)&&!/主板|main/i.test(name))return
     const mentioned=turn.q.match(/\bpcb_[\w.-]+/ig)||[]
     if(mentioned.some(x=>x.toLowerCase()!==name.toLowerCase()))return
     const p=chosen[0],others=(cart.bank66||[]).filter(x=>x.links57?.some(o=>o.ref===p.ref))
     if(others.length&&!turn.q.toLowerCase().includes(name.toLowerCase()))return
     requestAnimationFrame(()=>{
       if($('qa').open&&vm.id===liveId&&vm.pos===pos&&now===cart.material46?.evidence&&child?.lookup64(p.ref)){
         remember69(p.ref);flow66.close();child.teach68(child.lookup64(p.ref),note,turn.q)
       }
     })
   }
 }
 function progress101(step){
   if(verified>step){
     invalidateProgress110(step)
     wizard()
     child?.toast('记录已变化，请从这一步重新核对。')
   }else document.querySelector('#wizard .lessonCard')?.dispatchEvent(new Event('progress101'))
   spaceChanged()
 }
 function tick66(ref,checked,ev){
   if(pos!==4||boardBusy66||!setPart101(cart,data.url,ev,'tick',ref,checked))return false
   progress101(4)
   return true
 }
 function check88(name,value){
   const count=child?.acceptanceRows101?.().length
   if(pos!==6||!count||!Number.isInteger(name)||name<0||name>=count||!['未测试','正常','异常','不适用'].includes(value))return false
   cart.checks88??={}
   cart.checkCount101=count
   cart.checks88[name]=value
   invalidate98(cart)
   progress101(6)
   return true
 }
 async function activateBoard66(all){
   if(!all?.[0]||!data.groups||window.lessonBusy66||chatBusy||active||spaceLoading||switching)return false
   if(JSON.stringify(all).length>3300000){child.toast('板图总量较大，请分别导入单板。已保留当前资料。');return false}
   const id=liveId,owner=cart
   $('qa').close()
   const previous={...cart},done=verified,prevNotes=notes
   const stage=keepStage101(cart,notes,verified)
   const same=sameBoards101([cart.material46?.evidence].filter(Boolean),[all[0]])
   change80(cart,all,data.url)
   const restored=switched101(cart,stage,notes,verified,same)
   dispatch110('board',restored)
   if(!await saveSpace()){
     if(owner===cart&&liveId===id){
       for(const k of Object.keys(cart))delete cart[k]
       Object.assign(cart,previous);dispatch110('board',{verified:done,notes:prevNotes})
       child.toast('板图保存失败，保留原有进度。请检查工作区容量。')
     }
     return false
   }
   if(owner!==cart||id!==liveId)return false
   wizard();refresh()
   return true
 }
 async function pickBank66(i){
   if(boardBusy66||i<=0||!cart.bank66?.[i-1])return
   const all=[cart.material46.evidence,...cart.bank66], owner=cart,rev=cart.rev46
   if(all[i].tag87){await pickPCB(all[i].tag87);refresh();return}
   if(!await child.confirmSwitch66(all[i].board66)||owner!==cart||rev!==cart.rev46)return
   boardBusy66=true
   try{
     if(await activateBoard66([all[i],...all.filter((x,j)=>i!==j)]))child.toast(cart.lesson45?'已恢复本板教程，请对照版本。':'已切换板件，请预览当前板教程。')
   }finally{boardBusy66=false}
 }
 async function boards66(action,key='',name=''){
   if(boardBusy66||window.lessonBusy66||chatBusy||active||switching||spaceLoading||!child)return
   const owner=cart,id=liveId,stamp=cart.rev46,origin=child
   const keepPrevious=action==='read'&&origin.keep80()
   const valid=()=>owner===cart&&id===liveId&&child===origin&&stamp===cart.rev46&&!active&&!spaceLoading&&!switching
   if(action==='use'){
     if(!origin.cachePick66?.[key])return
     const items=origin.cachePick66,board=items[key]
     if(cart.material46?.evidence&&!await origin.confirmSwitch66(board.board66)||!valid())return
     boardBusy66=true
     try{
       const old=cart.material46?.evidence
       const others=items.filter(x=>x!==board).map(x=>old?.origin66==='live'&&x.board66===old.board66&&origin.keep66()?old:x)
       if(await activateBoard66([board,...others]))origin.finishBoards66()
     }finally{boardBusy66=false}
     return
   }
   if(['read','standard74'].includes(action)&&cart.material46?.evidence&&!await origin.confirmSwitch66(name)||!valid())return
   boardBusy66=true
   const pick=action==='snapshot',standard=action==='standard74'
   const label=pick?'选取本机板图':action==='list'?'查找可见工程':action==='identify'?'核对活动 PCB':'只读获取工程与物料'
   origin.boardWait66(label)
   const started=Date.now(),spinner=origin.document.querySelector('#choice66 .spin66')
   const interval=setInterval(()=>{
     if(spinner?.isConnected){
       const t=Math.floor((Date.now()-started)/1000)
       spinner.textContent=label+' · '+t+' 秒。'+(action==='read'?'等待专业版返回板件和焊盘。画布变灰时请保持打开，结束后若失败再重试。':'请等待检测结束，暂时不要切换工程。')
     }
   },1000)
   try{
     const v=standard?await api.standard74(id):pick?await api.load_snapshot66(id):await api.eda57(id,action,key)
     if(!valid()||!origin.document.getElementById('boardDlg66')?.open)return
     if(v.cancel){origin.finishBoards66(false);return}
     if(v.error){origin.boardError66(v.error);return}
     if(action==='read'||standard){
       if(!v.view59?.border||!v.fingerprint57||!v.links57?.length){origin.boardError66('未读到有效板图。先检查活动页和工程权限。');return}
       v.board66=name;v.origin66=standard?'standard':'live'
       // A new live project must not silently inherit the previous board list.
       const old=cart.material46?.evidence
       const keep=!standard&&old&&keepPrevious
       const others=keep?[old,...cart.bank66||[]].filter(x=>x.board66!==v.board66):[]
       if(await activateBoard66([v,...others]))origin.finishBoards66()
       else origin.boardError66('未能保存板图，请检查空间或重试。')
     }else origin.boardResult66(action,v)
   }catch{if(valid())origin.boardError66('未能获取这块板。检查专业版窗口或重新选择快照。')}
   finally{clearInterval(interval);boardBusy66=false}
 }
 function boot(){
   api.preference64('fold',null).then(v=>{window.studio64.folded=v;child?.setRail66?.(v)})
   readLook66()
   document.body.append(frame)
   mount105();show('home')
   new MutationObserver(()=>{
     if(active||reading||spaceLoading||!data.groups||!guided)return
     show('guide');refresh()
   }).observe($('wizard'),{childList:true})
   $('qa').addEventListener('close',()=>child?.chatState?.(false))
   new MutationObserver(()=>child?.chatState?.($('qa').open)).observe($('qa'),{attributes:true,attributeFilter:['open']})
   $('peek').addEventListener('close',()=>{if(!active&&!data.groups)child?.toast('已关闭资料预览')})
   refs.id='assistPins64'
   $('qaout').after(refs)
   $('qa').addEventListener('close',()=>{globalThis.assistant110?.clear(refs);refs.replaceChildren()})
   const oldBusy=busy
   let workId
   busy=function(v){
     oldBusy(v)
     if(v&&screen==='home')workId=flow66.begin('生成本机预习','建立资料索引','本机')
     else if(v)child?.toast('正在整理项目资料…')
     else setTimeout(()=>{if(active)return
       if(workId){flow66.end(workId,'','dismiss');workId=0}
       if(data.groups&&screen==='home')navigate()
       else if(data.groups)refresh()
       else child?.retry($('url').value,$('msg').textContent)
     },80)
   }
 }
 let focus69=null
 function remember69(ref){
   const e=cart.material46?.evidence
   focus69=ref&&e?.fingerprint57?{e,ref,id:liveId,pos,rev:cart.rev46}:null
 }
 function follow69(q){
   const p=focus69
   if(!p||screen!=='guide'||!child||p.e!==cart.material46?.evidence||p.id!==liveId||p.pos!==pos||p.rev!==cart.rev46||!child.lookup64(p.ref))return q
   const vm=status()
   if(!q||q.length>385||!/^[-\w\u4e00-\u9fff .()（）]{1,48}$/.test(boardName(vm.ev)))return q
   if(!/^(那|它|这个|电源|供电|信号|反馈|走线|手册|两端|另一端|然后|接着|怎么|如何|再|请|第|看|放大|排线|方向|焊|引脚|插|[0-9])/.test(q)||/[a-z]+[-_ ]*\d|主板|显示板|子板|换个|另一个/i.test(q))return q
   if(!/脚|焊|排线|线序|方向|极性|插口|试放|下一步|触点|装配|手册|跨板|两端|另一端|供电|信号|电源|走线|反馈|MOSI|SCLK|VCC/i.test(q))return q
   return boardName(vm.ev)+' 的 '+p.ref+'，'+q
 }
 function mapping69(q,partOnly=false){
   if(screen!=='guide'||!child?.evidence69||!cart.material46?.evidence)return null
   const names=q.match(/(?<![a-z0-9_])[a-z]{1,8}\d+(?![a-z0-9_])/gi)||[]
   const hits=[...new Set(names.map(x=>x.toUpperCase()))].map(x=>child.lookup64(x)).filter(Boolean)
   if(partOnly&&hits.length===1)return {fp:cart.material46.evidence.fingerprint57,ref:hits[0].ref}
   return hits.length===1?child.evidence69(hits[0]):null
 }

 let collecting84=false
 async function acquire84(op){
   if(collecting84||active||spaceLoading||switching||window.lessonBusy66||chatBusy||!child)return child?.toast('正在处理其他任务，请结束后再导入')
   const owner=cart,id=liveId,seq=cart.serial84,rev=revision80(cart)
   let args=[]
   if(op==='sheets'){
     const fromBoard=branches84(cart).flatMap(b=>b.models)
     const fromPack=(cart.files84?.boards||[]).flatMap(b=>b.rows.filter(x=>/^U\d+ /.test(x)).map(x=>x.split(' ')[1]))
     args=[...new Set([...fromBoard,...fromPack])].filter(s=>/^[a-zA-Z][a-zA-Z0-9.-]{2,36}$/.test(s)).slice(0,16)
     if(!args.length)return child.toast('请先补充工程或带芯片型号的 BOM')
     if(!confirm('在官方目录检索，最多读取 3 份 PDF。候选型号为 '+args.join('、')+'。不发工程文件。'))return
   }
   if(op==='public'&&cart.files84?.programs101?.length)return child.toast('已有本机程序，已保留。可手动导入新版本。')
   if(op==='public'&&!confirm('优先使用本轮已查到的公开线索。没有缓存时会重新检查原页和最多两个公开附件，不使用账号。成功后更新源码索引，不会执行程序。'))return
   collecting84=true
   const button=child.document.getElementById('find95-'+op)||child.document.getElementById('acquire84-'+op)
   const saved=button?.textContent
   if(button){button.disabled=true;button.textContent='读取中…'}
   try{
     const r=await api.library84(id,op,args)
     if(owner!==cart||liveId!==id||seq!==cart.serial84||rev!==revision80(cart)||r.cancel)return
     if(r.error)return child.toast(r.error)
     if(r.table105){
       cart.table105=r.table105;spaceChanged();refresh();child.files105('details')
       return true
     }
     if(!(r.boards?.length||r.attachments?.length||r.manuals?.length||r.programs101?.length))return child.toast(op==='public'?'没有可读取的公开源码，请从作者原页下载并导入 ZIP。':'没有新增可核对的资料，已有记录已保留')
     const files=cart.files84??={}
     if(r.boards){if(!r.boards.every(x=>Array.isArray(x.rows)))return child.toast('板件摘要缺失');files.boards=r.boards;delete files.manuals}
     if(op==='source'&&!r.programs101?.length&&!r.source?.length&&!r.attachments?.some(x=>/\.(?:ino|cpp|c|h|ini|py) · /i.test(x))){
       return child.toast('未识别可用程序。原有程序保留。若只含物料表，请用「导入 BOM 对照」。')
     }
     if(r.attachments){
       if(op==='public'&&(!r.source?.length||files.programs101?.length))return child.toast(files.programs101?.length?'已保留你导入的程序。按需再从作者原页选取新版本。':'公开搜索未读到源码，不代表作者未提供。请在原页下载资料包后点「补充固件或源码」。现有记录保留')
       if(r.digest101&&r.digest101===files.digest101)return child.toast('已核对，这份文件与当前版本相同。原有进度已保留。')
       files.report105=r.report105;files.digest101=r.digest101
       files.linkedPackage101=r.linkedPackage101
       files.programs101=r.programs101||[]
       dispatch110('board',{notes:changeProgram101(cart,data.url,notes),verified:Math.min(verified,5)})
       files.attachments=r.attachments;files.source=r.source||[];files.known95=!!r.known95
     }
     if(r.manuals)files.manuals=r.manuals
     invalidate98(cart)
     if(r.boards){
       carryAssembly101(cart)
       cart.extraRev44=(cart.extraRev44||0)+1
       resetChecks101(cart,true);invalidateProgress110(1)
     }
     wizard();spaceChanged()
     if(r.report105)child.toast('已读取 '+r.report105.name+' · '+r.programs101.length+' 个程序候选 · '+r.report105.rows+' 行物料，版本待核')
     else if(pos!==5||!r.programs101?.length)child.toast(pos===5?'程序资料已更新，请核对版本和文件名。':'已更新资料，请重新规划以核对新证据')
     return true
   }catch{child?.toast('读取失败，原数据已保留')}
   finally{collecting84=false;if(button){button.disabled=false;button.textContent=saved}}
 }
 function update84(key,item,value){
   if(!record84(cart,key,item,value))return
   spaceChanged();refresh()
 }
 async function gather84(){
   const owner=cart,id=liveId
   if(!cart.files84?.source?.length&&data.metrics66?.links>0)await acquire84('public')
   if(owner!==cart||id!==liveId)return
   if(!cart.files84?.manuals?.length&&(cart.files84?.boards?.length||cart.material46?.evidence))await acquire84('sheets')
   if(owner===cart&&id===liveId)ask('请查阅全部资料，按当前进度规划项目任务树')
 }
 function quantities101(ev,values){
   if(ev!==cart.material46?.evidence||pos!==3||boardBusy66||!Array.isArray(values))return false
   const keys=[ev,...cart.bank66||[]].map(key80)
   if(keys.length!==values.length||keys.includes(null)||new Set(keys).size!==keys.length||
      values.some(v=>!Number.isSafeInteger(v)||v<0||v>99)||!values.some(Boolean))return false
   cart.quantities101=Object.fromEntries(keys.map((key,i)=>[key,values[i]]))
   spaceChanged()
   return true
 }
 return {diagnostics107:clear=>clear?api.diagnostic_clear107():api.diagnostic_report107(),practice103:rev=>api.practice103(rev),archive103:key=>api.archive103(key),recover110:key=>api.recover110(key),quantities101,targets100:()=>Object.keys(child?.targets100?.()||{}),stock89:(ev,i,on)=>{
    if(pos!==3||boardBusy66||!setPart101(cart,data.url,ev,'stock',i,on))return false
    progress101(3)
    return true
   },allowPhotos103:(id,on)=>{
     if(id!==liveId||pos!==3||typeof on!=='boolean'||spaceLoading||switching)return
     cart.photos103=on;spaceChanged();refresh()
   },photo93:(code,label,id)=>id===liveId&&pos===3&&cart.photos103===true&&!spaceLoading&&!switching?api.photo93(code,label):{status:'offline'},link93:code=>api.product_link(code),build96:(id,label,op)=>api.build96(id,label,op),save95:(id,label)=>api.save_program(id,(data.firmware?.packages||[]).indexOf(label)),save88:(id,tag)=>api.save_fab88(id,tag),check88,gather84,acquire84,update84,meter74:(fp,data)=>api.meter74(liveId,fp,data),sheet70:(fp,ref)=>api.lookup70(liveId,fp,ref),mapping69,remember69,follow69,command65,replyPins,look,setLook66,boards66,pickBank66,tick66,step67:fp=>api.step67(liveId,fp),scene:()=>api.scene66(),pref:v=>api.preference64("fold",v),focus98:()=>({conflict:pos===3?conflict98(cart):"",plan:cart.plan83?.rev===revision80(cart)&&cart.plan83.done===verified?cart.plan83:null}),snapshot:status,boot,loaded,clean,home,open,analyze,tool,ask,star,favorite,confirmStep,note,flashResult102,refresh,
   closeChat:()=>$('qa').close(),next:n=>{if(!chatBusy){$('qa').close();goStep(n)}else child.toast('请等待当前回答完成')},advanced:()=>tool('files'),switchBoard:tag=>pickPCB(tag),source:()=>window.guide63.actions.open()}
})()
