window.sequence51=function(wrap,book,id,el,button,stamp){
 const step=pos+1
 const choices=book.cards.map((c,i)=>({...c,i})).filter(c=>c.step===step)
 if(!choices.length)return
 const valid=()=>wrap.isConnected&&cart.story49===book&&id===liveId&&pos+1===step
 const call=async(op,arg)=>{
   if(!valid())throw Error('章节已切换')
   const r=await api.sequence51(id,book.tag,op,arg)
   if(!valid()||r.error)throw Error(r.error||'章节已切换')
   return r
 }
 const scenes=book.series51?.tag===book.tag?book.series51.cards:[]
 const current=scenes.filter(s=>book.cards[s.index]?.step===step)
 function save(card){
   const cards=scenes.filter(s=>s.index!==card.index||String(s.times)!==String(card.times))
   cards.push(card)
   book.series51={tag:book.tag,cards:cards.sort((x,y)=>x.times[0]-y.times[0])}
   spaceChanged();wizard()
   const target=cards.filter(s=>book.cards[s.index]?.step===step).indexOf(card)
   document.querySelectorAll('.flow51 > .rail51 > button')[target]?.click()
 }
 if(window.frames110)return {choices,current,call,save}
 const section=el('section','','flow51'),box=el('div',''),rail=el('div','','rail51'),msg=el('small','')
 section.append(el('b','连续画面  /  第 '+step+' 步'),rail,box)
 wrap.prepend(section)
 const clock=x=>stamp(Math.floor(x))+'.'+Math.floor((x+.00001)%1*10)
 function gallery(images,times){
   const grid=el('div','','strip51')
   images.forEach((src,i)=>{
     const img=el('img',''),b=el('button','')
     img.src=src;img.alt=clock(times[i]);b.append(img,el('span',img.alt))
     b.onclick=()=>{
       const d=el('dialog','','zoom51'),large=el('img','');large.src=src
       d.append(large,button('关闭 · '+img.alt,()=>d.close()))
       d.onclose=()=>d.remove();document.body.append(d);d.showModal()
     }
     grid.append(b)
   })
   return grid
 }
 let selected
 async function show(s){
   selected=s
   for(const [i,b] of [...rail.children].entries())b.classList.toggle('on',current[i]===s)
   const frame=el('div','提取本机画面中…')
   box.replaceChildren(frame,el('small',s.checked?'已人工对照原帧 · 仅针对视频示范':'AI 对照 · 未经人工核实'),el('p',s.author),el('b','你来核对 · '+s.check),el('p','先停下 · '+s.stop))
   try{
     const r=await call('frames',{index:s.index,start:s.times[0],end:s.times[3]})
     if(s===selected)frame.replaceChildren(gallery(r.images,s.times))
   }catch(e){frame.textContent=e.message}
 }
 for(const s of current)rail.append(button(stamp(s.times[0])+' '+s.title,()=>show(s)))
 if(current.length)show(current[0])
 const form=el('details',''),list=el('select',''),a=el('input',''),e=el('input','')
 for(const c of choices){const o=el('option',stamp(c.start)+' '+c.title);o.value=c.i;list.append(o)}
 a.type=e.type='number';a.step=e.step='0.1';a.min=e.min=0
 list.onchange=()=>{const c=book.cards[+list.value];a.value=Math.max(c.start-3,0).toFixed(1);e.value=Math.min(c.end+5,c.start+25).toFixed(1)}
 list.onchange()
 form.append(el('summary','选一段视频，对比前后变化'),list,' 起始秒 ',a,' 结束秒 ',e)
 const preview=button('本机预览 4 帧',async()=>{
   liveButton110(preview).disabled=true
   try{
     msg.textContent='正在取帧…'
     const r=await call('preview',{index:+list.value,start:+a.value,end:+e.value})
     const d=el('dialog','','preview51')
     d.append(el('b','发送下方四帧和邻近字幕给 DeepSeek 官方？'),gallery(r.images,r.times),el('p',r.captions.map(c=>c.text).join(' / ')),el('small','按量计费，最多 3 次请求，含一张局部复读。相同区间的旧对照将被更新。'),button('取消',()=>d.close()),button('开始对照',()=>d.close('yes'),'primary'))
     document.body.append(d)
     const yes=await new Promise(done=>{d.onclose=()=>done(d.returnValue==='yes');d.showModal()})
     d.remove();msg.textContent=yes?'对比中，请停留在本页…':'已取消，未发送。'
     const res=await call(yes?'read':'cancel',{ticket:r.ticket})
     if(yes)save(res.card)
   }catch(e){msg.textContent=e.message}
   finally{liveButton110(preview).disabled=false}
 })
 const suggest=button('按字幕推荐片段',async()=>{
   liveButton110(suggest).disabled=true
   try{
     const r=await call('suggest',{step})
     options.replaceChildren()
     msg.textContent=r.items.length?'点击一个片段预览，预览阶段不外发。':'未找到明确动作，可手动调整区间。'
     for(const x of r.items)options.append(button(stamp(Math.floor(x.start))+' '+x.label,()=>{
       list.value=String(x.index);a.value=x.start;e.value=x.end;liveButton110(preview).click()
     }))
   }catch(e){msg.textContent=e.message}
   finally{liveButton110(suggest).disabled=false}
 })
 const options=el('div','','rail51 suggestions51')
 form.append(suggest,preview,msg,options);section.append(form)
}
