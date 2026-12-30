window.showStory49=function(host,rev,el,button,ask){
  const book=cart.story49,id=liveId,step=pos+1
  if(!book||book.url!==data.url)return
  const wrap=el('section','','story49')
  host.prepend(wrap)
  const stamp=t=>[Math.floor(t/60),Math.floor(t%60)].map(n=>String(n).padStart(2,'0')).join(':')
  const missing=['','请补成品介绍或项目说明。','请补同版工程入口。','请补同版制板文件、板框与钻孔预览。','请补同版 BOM、选配说明和外设清单。','请补装配层和器件方向近照。','请补板号和固件发布说明。','请补作者的验收条件。'][step]+' 暂无可靠视频对应。'
  const read=async(op,i)=>{try{return await api.story49(id,book.tag,op,i)}catch{return {error:'无法读取视频'}}}
  const wire=s=>/接口|端|线缆/.test(s)&&!/(TYPE|USB|引脚|正极|负极)/i.test(s)?s:'本帧无法独立确认线序与两端。'
  if(window.frames110){
    if(book.rev!==rev)return frames110.changed(wrap)
    const args=[wrap,book,id,el,button,stamp]
    return frames110.story(wrap,{book,step,stamp,ask,read,missing,wire,
      sequence:window.sequence51?.(...args),vision:window.visual50?.(...args)})
  }
  if(book.rev!==rev){wrap.append(el('p','资料已变更，请在补充资料里重新关联视频。'));return}
  if(book.notes?.[step-1])wrap.append(el('p',book.notes[step-1]))
  const nav=el('div','','s49nav'),body=el('div','','s49body')
  wrap.append(el('b','视频对照   /   '+book.title),nav,body)
  const list=book.cards.filter(c=>c.step===step)
  let active
  function draw(c){
    active=c
    const idx=book.cards.indexOf(c)
    const valid=()=>wrap.isConnected&&active===c&&liveId===id&&cart.story49===book
    const call=op=>read(op,idx)
    const img=el('img',''),media=el('div','','s49media'),details=el('div',''),state=el('small','正在提取本地画面…')
    img.alt='教程画面 '+stamp((c.start+c.end)/2)
    media.append(img,state)
    const play=button('▶ 从 '+stamp(c.start)+' 试看 18 秒',async()=>{
      liveButton110(play).disabled=true;state.textContent='正在本地处理…'
      const r=await call('play')
      if(!valid())return
      liveButton110(play).disabled=false
      if(r.error){state.textContent=r.error;return}
      const video=el('video','');video.controls=true;video.src=r.movie
      media.replaceChildren(video,el('small','片段起点 '+stamp(c.start)+' · 播放条为片内时间'))
      video.play().catch(()=>{});liveButton110(play).hidden=true
    },'primary')
    const more=el('details','')
    more.append(el('summary','对照字幕与项目原文'),el('p','转写待校对 · '+c.caption),el('p',c.ref?c.ref+' · '+c.quote:'本段缺少项目正文对照。'))
    details.append(el('strong',c.title),el('p',c.action),el('p','核对 · '+c.check),play)
    if(c.obs){
      media.append(el('div','AI 读图 · '+c.status+(c.labels?.length?'　'+c.labels.join(' / '):''),'evidence50'))
      media.append(el('small','接线 · '+wire(c.obs.wire)))
      if(c.detail?.seen&&c.detail.seen!=='未见')media.append(el('small','局部复读 · '+c.detail.seen))
    }
    if(book.online)details.append(button('B 站看完整段 ↗',async()=>{const r=await call('jump');if(!r.opened)state.textContent=r.error||'浏览器未打开'}))
    details.append(button('问这一步',()=>ask('视频 '+stamp(c.start)+'「'+c.title+'」与当前工程有哪些版本差异？我还需核对什么？')),more)
    body.replaceChildren(media,details)
    for(const [i,b] of [...nav.children].entries())b.classList.toggle('selected',list[i]===c)
    call('frame').then(r=>{if(!valid())return;if(r.image)img.src=r.image;state.textContent=r.error||('画面 '+stamp(r.at)+' · 转写定位，版本待核')})
  }
  for(const c of list)nav.append(button(stamp(c.start)+(c.obs?' · 图 ':'  ')+c.title,()=>draw(c)))
  if(list.length)draw(list[0])
  else wrap.append(el('p',missing))
  if(window.sequence51)window.sequence51(wrap,book,id,el,button,stamp)
  if(window.visual50)window.visual50(wrap,book,id,el,button,stamp)
  wrap.append(el('small','DeepSeek 官方 · 视频仅辅助理解，不能证明同版。播放不会标记为已完成。'))
}
