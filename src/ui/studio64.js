// One state owner: this shell projects the existing wizard, never advances it directly.
;window.studio64=(()=>{
 const starred=new Set()
 const frame=el('iframe',''),back=el('button','← 返回新版工作区')
 frame.id='studio64';frame.title='ForgeLab 工作区';back.id='return64'
 const clean=s=>typeof s==='string'&&s.length<1600000&&/^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(s)?s:''
 let screen='',child=null,serial=0,legacy=false,reading=false
 function toggle(v){
   legacy=v;document.body.classList.toggle('full64',!v)
   frame.hidden=v;back.hidden=!v
   if(v)window.scrollTo(0,0)
 }
 function tools(node){
   toggle(true)
   if(node){
     for(let d=node;d;d=d.parentElement)if(d.tagName==='DETAILS')d.open=true
     node.scrollIntoView({block:'center'})
   }
 }
 function tool(id){
   if(id==='details'||id==='coach'){
     tools()
     if(id==='details')window.guide63.actions.details()
     else window.guide63.actions.connect()
     return
   }
   if(id==='config'||id==='edaEntry'||id==='espEntry'){$(id).click();return}
   const target={supply:$('pick47')||document.querySelector('.kit46'),scan:$('scan63'),lesson:$('make45'),note:document.querySelector('#wizard .stepNote'),details:document.querySelector('.tools39'),boards:document.querySelector('.guide63'),more:document.querySelector('.dock56')}[id]
   tools(target)
   if(target&&['scan','lesson'].includes(id)&&!target.disabled)target.click()
   if(id==='supply'&&!target)$('plus').click()
 }
 function show(which){
   if(screen===which)return
   screen=which;child=null
   frame.srcdoc=which==='home'?HOME64:GUIDE64
 }
 function status(){
   const ev=cart.material46?.evidence,board=linkedBoard&&boardData
   const view=ev?.view59
   const points=view?(ev.links57||[]).map(x=>({...x,pads:view.pads?.[x.ref]||[]})):ev?.links57||board?.points||[]
   const sheet=$('lesson45')?.dataset.current56==='yes'?cart.lesson45?.steps?.[pos]:null
   const local=data.guide39?.[pos]||{}
   const proof=proof55(data,publicTag,linkedBoard,cart,pos,verified,localDocs())
   const confirm=[...document.querySelectorAll('#wizard .wActions button')].find(x=>/^确认并继续|^确认自查完成/.test(x.textContent))
   return {id:liveId,url:data.url,key:spaceKey,cover:clean(data.cover),pos,verified,star:star(spaceKey),
     title:(data.title||'本机项目').split(' - 立创')[0].slice(0,90),route:route[pos],proof,
     step:sheet||local,ai:!!sheet,ev,points,board:view||(!ev&&board?.border?board:null),
     lines:ev?.lines||(!ev&&board?.lines)||[],name:ev?.head||board?.name||publicTag||'未关联 PCB',
     boards:data.coverage?.boards||[],tag:publicTag,kit:data.kit,files:data.firmware?.entries||[],
     notes:notes[pos]||'',lock:document.querySelector('#wizard .wStatus')?.textContent||'',
     can:!!confirm&&!confirm.disabled,esp:!$('espEntry').hidden,group:data.groups[route[pos][5]]||[]}
 }
 async function refresh(){
   if(legacy||!child||active||reading||spaceLoading)return
   sync65()
   const token=++serial
   if(screen==='home'){
     const result=await api.workspace_list()
     if(token===serial&&child&&screen==='home'){
       starred.clear()
       for(const x of result.items||[])if(x.star)starred.add(x.key)
       child.library(result.items||[])
       if(result.error)child.toast(result.error)
     }
   }else if(data.groups&&guided)child.paint(status())
 }
 function loaded(w,kind){if(kind===screen){child=w;child.document.body.classList.toggle('integrated65',integrated);refresh()}}
 async function navigate(){
   if(active||switching||spaceLoading||espRunning||monActive){child?.toast('请等待当前操作完成并停止串口监视');return}
   if($('qa').open)$('qa').close()
   if(!await saveSpace()){tools($('spaceStatus'));return}
   show(data.groups?'guide':'home');toggle(false)
   if(data.groups&&!guided){guided=true;render()}
   refresh()
 }
 async function home(){
   if(active||switching||spaceLoading||espRunning||monActive||chatBusy){child?.toast('请等待当前操作完成');return}
   await $('spaceNew').onclick()
   if(data.groups){tools($('spaceStatus'));return}
   await navigate()
 }
 async function open(key){
   if(active||reading||spaceLoading)return
   await openSpace(key)
   if(!data.groups||spaceKey!==key){child?.toast($('spaceStatus').textContent);return}
   await navigate()
 }
 async function analyze(url,plain=false){
   if(active||reading||$('go').disabled){child?.toast('项目正在准备，请稍后重试');return}
   reading=true;child?.pending?.(true)
   child?.toast(plain?'正在读取公开文字…':'正在打开立创原页，请等待资料预览…')
   $('url').value=url
   try{
     if(plain)await start(false)
     else await readLink(false)
   }finally{
     reading=false;child?.pending?.(false)
     if(!active&&!$('peek').open&&!data.groups&&!document.getElementById('resume38')?.open)child?.retry(url,$('msg').textContent)
     else if(!active&&data.groups)navigate()
   }
 }
 function note(text){
   const area=document.querySelector('#wizard .stepNote')
   if(area){area.value=text;area.dispatchEvent(new Event('input'))}
 }
 function confirmStep(){
   const b=[...document.querySelectorAll('#wizard .wActions button')].find(x=>/^确认并继续|^确认自查完成/.test(x.textContent))
   if(b&&!b.disabled&&child.document.getElementById('check64')?.checked)b.click()
   else tool('note')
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
   if(document.querySelector('dialog[open]:not(#qa)')||!child||active||reading||spaceLoading||switching||chatBusy)return
   if(legacy){await navigate();return}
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
 function boot(){
   api.preference64('fold',null).then(v=>window.studio64.folded=v)
   document.body.append(frame,back)
   back.onclick=navigate
   toggle(false);show('home')
   new MutationObserver(()=>{
     if(legacy||active||reading||spaceLoading||!data.groups||!guided)return
     show('guide');refresh()
   }).observe($('wizard'),{childList:true})
   $('qa').addEventListener('close',()=>child?.chatState?.(false))
   new MutationObserver(()=>child?.chatState?.($('qa').open)).observe($('qa'),{attributes:true,attributeFilter:['open']})
   $('peek').addEventListener('close',()=>{if(!active&&!data.groups)child?.toast('已关闭资料预览')})
   const refs=el('div','','prompts')
   refs.id='assistPins64'
   $('qaout').after(refs)
   new MutationObserver(()=>{
     refs.replaceChildren()
     if(legacy||!$('qa').open||screen!=='guide'||!child||!data.groups)return
     const vm=status()
     if(!vm.board)return
     const words=new Set(($('qaout').innerText.toUpperCase().match(/[A-Z][A-Z0-9_]*\d+/g)||[]))
     for(const point of vm.points.filter(p=>p.pads?.length&&words.has(p.ref.toUpperCase())).slice(0,5)){
       const action=el('button','定位 '+point.ref)
       action.onclick=()=>{
         if(!child||vm.id!==liveId||vm.tag!==publicTag||vm.ev!==cart.material46?.evidence)return
         const current=child.lookup64(point.ref)
         if(current)child.pick(current)
       }
       refs.append(action)
     }
   }).observe($('qaout'),{childList:true,subtree:true})
   const oldBusy=busy
   busy=function(v){
     oldBusy(v)
     if(v)child?.toast('正在整理项目资料…')
     else setTimeout(()=>{if(legacy||active)return
       if(data.groups&&screen==='home')navigate()
       else if(data.groups)refresh()
       else child?.retry($('url').value,$('msg').textContent)
     },80)
   }
 }
 return {command65,pref:v=>api.preference64("fold",v),snapshot:status,boot,loaded,clean,home,open,analyze,tool,ask,star,favorite,confirmStep,note,refresh,
   closeChat:()=>$('qa').close(),next:n=>{if(!chatBusy){$('qa').close();goStep(n)}else child.toast('请等待当前回答完成')},advanced:()=>tools(),switchBoard:tag=>pickPCB(tag),source:()=>window.guide63.actions.open()}
})()
