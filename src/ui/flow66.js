// Visible milestones come from the active operation. No simulated model thoughts or timers as progress.
;window.flow66=(()=>{
 let operation=0,started=0,rows=[],cycle,hide,mini=false,current='',totals={}
 const panel=document.createElement('section')
 panel.id='pulse66';panel.hidden=true;panel.setAttribute('aria-label','实际处理进度')
 if(globalThis.commands110)commands110.progress(panel)
 else{
   const head=el('div','','pulse-head'),stream=el('div','','pulse-stream')
   stream.setAttribute('role','status')
   head.append(el('i',''),el('strong',''),el('time',''),el('button','收起'));panel.append(head,stream,el('p',''))
 }
 const [head,stream,result]=panel.children,[dot,label,elapsed,fold]=head.children
 document.body.append(panel)
 fold.onclick=()=>{if(panel.dataset.state!=='running'){panel.hidden=true;return}
   mini=!mini;panel.classList.toggle('mini',mini);fold.textContent=mini?'展开':'收起'}
 const age=()=>Math.max(0,Math.round((performance.now()-started)/100)/10)
 function render(){
   stream.replaceChildren()
   for(const [i,item] of rows.entries()){
     const line=el('div',''),icon=el('i',i<rows.length-1||panel.dataset.state==='ok'?'✓':String(i+1).padStart(2,'0'))
     line.append(icon,el('b',item.text),el('span',item.detail))
     stream.append(line)
   }
   elapsed.textContent=Math.floor(age())+' 秒'
 }
 function mark(id,text,detail=''){
   if(id!==operation||panel.dataset.state!=='running')return
   const last=rows.at(-1)
   if(last?.text===text){if(last.detail===detail)return;last.detail=detail}
   else rows.push({text,detail})
   render()
 }
 function begin(name,initial,detail=''){
   stop();operation++;started=performance.now();current=name;rows=[];mini=false
   panel.hidden=false;panel.classList.remove('mini');panel.dataset.state='running'
   label.textContent=name;result.hidden=true;fold.textContent='收起'
   mark(operation,initial,detail)
   cycle=setInterval(()=>elapsed.textContent=Math.floor(age())+' 秒',1000)
   return operation
 }
 function stop(){clearInterval(cycle);clearTimeout(hide)}
 function end(id,msg,kind='ok'){
   if(id!==operation||panel.dataset.state!=='running')return
   stop();panel.dataset.state=kind;fold.textContent='关闭';render()
   result.hidden=!msg;result.textContent=msg||''
   if(kind==='dismiss'){panel.hidden=true;return}
   hide=setTimeout(()=>panel.hidden=true,kind==='ok'?4300:10000)
 }
 function read(url){
   totals={}
   const id=begin('整理作者资料','打开立创原页','等待正文')
   let rank=0
   async function poll(){
     if(id!==operation||panel.dataset.state!=='running')return
     try{
       const s=await api.read_progress66(url)
       const n=['','page','files','images','review'].indexOf(s?.stage)
       if(id!==operation||panel.dataset.state!=='running')return
       if(n>=rank&&n>0){
         totals=s
         if(n===1||rank===0)mark(id,'读取项目正文',s.chars+' 字符')
         if(n===2||rank<2&&n>2)mark(id,'盘点附件入口',s.links+' 个')
         if(n===3||rank<3&&n>3)mark(id,'核对物料和配图',s.boms+' 份表 · '+s.pictures+' 个图位')
         if(n===4)mark(id,'生成本机预览',s.images+' 张候选图')
         rank=n
       }
     }catch{}
     if(id===operation&&panel.dataset.state==='running')setTimeout(poll,460)
   }
   setTimeout(poll,300)
   return id
 }
 return {begin,mark,end,read,finishRead(id,ok){end(id,ok?'':'未得到完整预览，请检查原页或切换为纯文字。',ok?'dismiss':'error')},
  state:()=>({current,rows:[...rows],totals,state:panel.dataset.state}),close(){stop();operation++;panel.hidden=true}}
})()
