window.visual50=function(wrap,book,id,el,button,stamp){
  const step=pos,usable=()=>liveId===id&&cart.story49===book&&wrap.isConnected&&pos===step
  const request=async(op,arg)=>{
    if(!usable())throw Error('项目已切换')
    const r=await api.vision50(id,book.tag,op,arg)
    if(r.error)throw Error(r.error)
    if(!usable())throw Error('请返回原项目重试')
    return r
  }
  function save(r){
    cart.story49={...book,tag:r.tag,cards:r.cards,steps50:r.steps,visionCount:r.count,visionTokens:r.tokens}
    spaceChanged();wizard()
  }
  const g=book.steps50?.[pos]
  if(window.frames110)return {request,save,task:g}
  const note=el('small',book.visionCount?'已分析 '+book.visionCount+' 个关键画面 · 识图结果需对照原视频':'让 AI 从整段转写挑选画面，核对工具、器件和操作。')
  const start=button(book.visionCount?'重新分析画面':'分析关键画面',async()=>{
    if(window.busy50)return
    window.busy50=true;liveButton110(start).disabled=true
    try{
      const a=await request('preview',{title:book.title})
      const dialog=async(title,content,label)=>{
        const d=el('dialog','','vision50')
        d.append(el('h3',title),content,button('取消',()=>d.close()),button(label,()=>d.close('send'),'primary'))
        document.body.append(d)
        const ok=await new Promise(done=>{d.onclose=()=>done(d.returnValue==='send');d.showModal()})
        d.remove();return ok
      }
      const txt=el('textarea','');txt.readOnly=true;txt.value=a.preview
      if(!await dialog('DeepSeek 官方 · 先用以下文本选帧，按量计费',txt,'发送文字'))return
      note.textContent='正在挑选关键画面…'
      const {frames,ticket}=await request('plan',{title:book.title,preview:a.preview})
      const grid=el('div','','grid50'),checks=[]
      for(const f of frames){
        const label=el('label',''),check=el('input',''),img=el('img','')
        check.type='checkbox';check.checked=true;checks.push(check)
        img.src=f.image;label.append(img,check,stamp(f.at)+' · '+f.focus);grid.append(label)
      }
      const yes=await dialog('仅发勾选的画面 · 最多 3 张另做局部复读，最后对照字幕',grid,'发送到 DeepSeek 官方')
      const ids=checks.flatMap((c,i)=>c.checked?[i]:[])
      if(!yes||!ids.length){await request('cancel',{ticket});note.textContent='没有发送画面。';return}
      note.textContent='正在读图并对照字幕，请保留本页…'
      const r=await request('read',{ticket,ids})
      save(r)
    }catch(e){note.textContent=e.message||'分析未完成，原教程已保留'}
    finally{window.busy50=false;liveButton110(start).disabled=false}
  })
  if(g){
    const a=el('div','','evidence50 task50')
    a.append(el('b','本步任务 · '+g.action),el('p','完成条件 · '+g.done),el('small','先停下 · '+g.gap))
    wrap.prepend(a)
  }
  wrap.append(start,note)
}
