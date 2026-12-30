// Shared library, evidence and tutorial navigation. Uses existing project storage.
let view56=0,term56='',filter56='all'
async function library56(){
 const id=++view56,host=$('recent46')
 if(!host||active||data.groups)return
 const res=await api.workspace_list()
 if(id!==view56||active||data.groups)return
 globalThis.checklist110?.clear(host);host.replaceChildren()
 if(res.error){host.append(el('p',res.error));return}
 const items=res.items||[]
 if(globalThis.checklist110)return checklist110.library(host,{items,route,initial:term56,filter:filter56,
   onQuery:(term,mode)=>{term56=term;filter56=mode},onOpen:async key=>{await openSpace(key);if(data.groups)window.scrollTo(0,0)}})
 const head=el('div','','toolbar56'),search=el('input',''),select=el('select',''),grid=el('div','','recentGrid46')
 const title=el('strong','','grow')
 search.type='search';search.placeholder='搜索项目、作者或链接';search.value=term56;search.setAttribute('aria-label','搜索本机项目')
 for(const [v,l] of [['all','全部项目'],['todo','尚未完成'],['done','已完成自查']])select.add(new Option(l,v))
 select.setAttribute('aria-label','按进度筛选');select.value=filter56
 head.append(title,search,select);host.append(head,grid)
 let limit=6
 function draw(){
   term56=search.value;filter56=select.value
   const found=items.filter(x=>(x.title+' '+(x.url||'')).toLowerCase().includes(term56.trim().toLowerCase())&&(filter56==='all'||(filter56==='done')===(x.verified===7)))
   title.textContent='我的复刻项目  ·  '+found.length+' / '+items.length
   grid.replaceChildren()
   if(!found.length)grid.append(el('p',items.length?'没有匹配记录，请调整筛选。':'粘贴项目链接开始。资料会保存在本机。'))
   for(const x of found.slice(0,limit)){
     const card=el('button','', 'recentItem46'),line=el('div','','row'),bar=el('progress')
     const clean=x.title.replace(/\s*-\s*立创开源硬件平台/,'')
     bar.max=7;bar.value=x.verified;bar.setAttribute('aria-label','手动确认进度')
     line.append(el('small',x.date+'   ·   '+(x.hasBoard?'关联板图':x.hasEvidence?'工程补件':'网页资料'),'grow'),el('b','↗'))
     card.append(line,el('strong',clean),el('small','上次查看  /  '+route[x.pos][0]),bar,el('small','手动确认 '+x.verified+'/7  ·  '+(x.verified<7?'下一步 '+route[x.verified][0]:'自查完成')))
     card.onclick=async()=>{card.disabled=true;try{await openSpace(x.key);if(data.groups)window.scrollTo(0,0)}finally{card.disabled=false}}
     grid.append(card)
   }
   if(found.length>limit){const more=el('button','再显示 6 个项目');more.onclick=()=>{limit+=6;draw()};grid.append(more)}
 }
 search.oninput=select.onchange=()=>{limit=6;draw()};draw()
}
function panel56(body,btn){
 const card=body.querySelector('.proof55')
 if(!card)return
 const lesson=$('lesson45')?.dataset.current56==='yes'?cart.lesson45:null
 const row=lesson?.steps?.[pos]
 const h=el('div','','actions56'),s=el('small','','grow')
 const count=lesson?.steps?.filter(x=>x.ref&&!x.local).length||0
 const local=lesson?.steps?.filter(x=>x.local).length||0
 s.textContent=lesson?'七步预习 · '+count+' 步有引用，'+local+' 步有线索，'+(7-count-local)+' 步待补':'本机预习 · 确认摘要后才会发送给模型'
 h.append(s)
 const focus=node=>{if(!node)return;for(let d=node;d;d=d.parentElement)if(d.tagName==='DETAILS')d.open=true;node.scrollIntoView({block:'center'})}
 if($('make45'))h.append(btn(lesson?'查看教程依据':'生成 AI 教程',()=>lesson?focus($('lesson45')):$('make45')?.click(),'primary'))
 h.append(btn('补充工程与 BOM',()=>{const d=document.querySelector('#lesson45 .kit46');if(d)focus(d);else $('plus').click()}))
 if(pos!==verified&&verified<7)h.append(btn('回到待完成步骤',()=>goStep(verified)))
 card.append(h)
 clues56(card)
 if(!lesson)return
 const needs=['功能介绍与板版','同版原理图与 PCB','制板说明与 Gerber','带位号的 BOM 和板外配件','装配顺序和方向图','固件对应板版及烧录说明','预期现象与测试条件']
 if(cart.material46?.evidence?.links57?.length){
   needs[1]='当前板与作者发布版本的对应关系'
   needs[3]='单板 BOM 之外的配件与选装项'
   needs[4]='器件方向与实际装配顺序'
 }
 if(row?.ref||row?.local){
   const d=el('details','','source56')
   d.append(el('summary',(row.local?'本机线索':row.ref+' · 查看原文')+'　'+row.action),el('p',row.source),el('p','复核方法 · '+row.check))
   card.append(d)
 }
 const missing=needs.filter((x,i)=>!lesson.steps[i]?.ref||lesson.steps[i].local)
 if(missing.length){
   const d=el('details',''),question=el('pre','你好，我在复刻《'+data.title.split(' - 立创')[0]+'》。当前教程尚未核实以下内容，能否告知对应版本的资料位置？\n'+missing.map(x=>'· '+x).join('\n'))
   const copy=btn('复制问题',async()=>{try{await navigator.clipboard.writeText(question.textContent);liveButton110(copy).textContent='已复制，未发送'}catch{liveButton110(copy).textContent='请选中文字复制'}})
   d.append(el('summary','整理补件问题 · '+missing.length+' 步缺少直接引用'),question,copy);card.append(d)
 }
}
const cache56=new WeakMap()
async function clues56(card){
 const obj=data,id=liveId,step=pos
 if(!id||!obj.title||![0,1,2,3,5].includes(step))return
 if(!cache56.has(obj))cache56.set(obj,api.labels56(id).catch(()=>[]))
 const list=await cache56.get(obj)
 if(data!==obj||id!==liveId||pos!==step||!card.isConnected||!Array.isArray(list)||list.length<2)return
 const title=list[0].version
 const other=list.filter(x=>x.kind==='设计入口'&&x.version&&title&&x.version!==title)
 const box=el('details','','source56')
 box.append(el('summary','原页线索 · '+(list.length-1)+' 条去重名称，未核实配套'))
 for(const r of list)box.append(el('p',r.kind+'　'+r.text))
 if(list.some(r=>r.kind==='工具'))box.append(el('p','工具包的版本只描述工具，不能用来选择板版或固件。'))
 if(other.length){
    const names=other.map(x=>x.text).join('、')
    const note=el('p','标题 '+title+' 与设计入口「'+names+'」标记不同，可能独立编号。制板前请向作者确认对应关系。','gap46')
    card.append(note)
    const ask=el('pre','请问标题 '+title+' 对应的 PCB 是「'+names+'」吗？能否提供这版的 BOM、制板包和配套程序说明？')
    box.append(ask)
 }
 card.append(box)
}
function setup56(){
 const header=document.querySelector('header'),dock=el('details','','dock56')
 dock.append(el('summary','更多工具'),...[$('videoEntry48')].filter(Boolean),$('edaEntry'),$('espEntry'),$('classic'),$('save'),$('restore'))
 header.insertBefore(dock,$('config'))
 
 const home=$('libraryHome110')||el('button','项目首页', 'home56')
 home.onclick=()=>{term56='';filter56='all';if(active||spaceLoading||switching)return;if(data.groups)$('spaceNew').click();else library56();window.scrollTo(0,0)}
 if(!home.isConnected)header.insertBefore(home,header.querySelector('.grow').nextSibling)
 document.addEventListener('click',e=>{if(!dock.contains(e.target)||e.target.tagName==='BUTTON')dock.open=false})
 $('url').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing&&!active&&!$('go').disabled){e.preventDefault();$('go').click()}})
 $('spaceNew').textContent='＋ 新建复刻'
 $('spaceListBtn').textContent='切换项目'
 $('usepage').addEventListener('click',()=>{if(!secret)$('msg').textContent='先生成本机预习，随后可选择生成 AI 教程。'})
}