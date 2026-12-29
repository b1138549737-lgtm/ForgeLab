window.map52=function(root,project,ctx={}){
 const node=(tag,s='',cls='')=>{const n=(globalThis.control108?.(tag)||document.createElement(tag));n.textContent=s;n.className=cls;return n}
 const btn=(s,f)=>{const n=node('button',s);n.type='button';n.onclick=f;return n}
 const select=(values,fn)=>{const n=node('select');for(const [v,t] of values)n.add(new Option(t,v));n.onchange=()=>fn(n.value);return n}
 const boards=project.boards
 let board,topic,ref,back=false
 const head=node('div','','head52'),tabs=node('div','','tabs52'),main=node('div','','main52'),side=node('div','','side52')
 const canvas=node('canvas'),panel=node('div'),info=node('div'),foot=node('div')
 root.replaceChildren(head,tabs,main,foot);root.classList.add('map52')
 const sw=select(boards.map((b,i)=>[i,b.pcb+'  /  '+b.board]),i=>{ctx.board=+i;ctx.screen='';setBoard();ctx.save?.()})
 const flip=btn('翻到背面',()=>{back=!back;draw()})
 head.append(node('strong','板上定位'),sw,flip)
 panel.append(canvas,node('small','按工程坐标绘制 · 圆点为器件原点 · 彩线为所选网络的直线段，不代表全部铜层或导通检查。'))
 main.append(panel,side)
 let locations=[]
 function draw(){
   const b=board,all=Object.entries(b.parts),pts=all.map(x=>x[1].xy).concat(b.edges.flat())
   if(!pts.length)return
   const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),x0=Math.min(...xs),y0=Math.min(...ys),x1=Math.max(...xs),y1=Math.max(...ys)
   const W=660,H=940,scale=Math.min((W-120)/(x1-x0||1),(H-112)/(y1-y0||1))
   const point=(x,y)=>[W/2+(back?-1:1)*(x-(x0+x1)/2)*scale,H/2-(y-(y0+y1)/2)*scale]
   canvas.width=W;canvas.height=H
   const g=canvas.getContext('2d')
   g.fillStyle='#0b2130';g.fillRect(0,0,W,H)
   g.strokeStyle='#8fbfb7';g.lineWidth=2
   for(const path of b.edges){g.beginPath();path.forEach(([x,y],i)=>g[i?'lineTo':'moveTo'](...point(x,y)));g.stroke()}
   const nets=topic?.nets||[]
   for(const active of [false,true])for(const [x,y,u,v,l,n] of b.tracks){
     if(nets.includes(n)!==active)continue
     g.strokeStyle=active?(n===nets[0]?'#ffd369':'#55ffdb'):(l===1?'#427583':'#404d77')
     g.globalAlpha=active?1:(l===(back?2:1)?.65:.25)
     g.lineWidth=active?3.5:1.3
     g.beginPath();g.moveTo(...point(x,y));g.lineTo(...point(u,v));g.stroke()
   }
   g.globalAlpha=1;locations=[]
   const labels=[]
   for(const [r,d] of all){
     const [x,y]=point(...d.xy),on=r===ref||topic?.refs.includes(r)
     locations.push({x,y,r})
     g.fillStyle=on?'#ffbd56':(d.layer===(back?2:1)?'#a5d5dc':'#557784')
     g.beginPath();g.arc(x,y,on?7:3,0,2*Math.PI);g.fill()
     if(on)labels.push([x,y,r])
   }
   for(const [x,y,r] of labels){
     g.lineWidth=4;g.strokeStyle=r===ref?'#fff':'#fbc278'
     g.beginPath();g.arc(x,y,r===ref?19:13,0,2*Math.PI);g.stroke()
     g.font='bold 23px sans-serif';g.textAlign=x>W/2?'right':'left'
     g.strokeStyle='#0b2130';g.lineWidth=7;g.fillStyle='#fff'
     const dx=x+(x>W/2?-23:23)
     g.strokeText(r,dx,y+8);g.fillText(r,dx,y+8)
   }
   g.fillStyle='#bbd6e3';g.font='20px sans-serif';g.textAlign='left'
   g.fillText((back?'背面 · 水平翻转':'顶面 · 原视角')+'    '+board.pcb,20,30)
   flip.textContent=back?'回到顶面':'翻到背面'
 }
 canvas.onclick=e=>{
   const rect=canvas.getBoundingClientRect(),x=(e.clientX-rect.left)*canvas.width/rect.width,y=(e.clientY-rect.top)*canvas.height/rect.height
   const found=locations.map(p=>[Math.hypot(x-p.x,y-p.y),p.r]).sort((a,b)=>a[0]-b[0])[0]
   if(found&&found[0]<20)choose(found[1])
 }
 function choose(r){
   const t=board.topics.find(t=>t.refs[0]===r)||board.topics.find(t=>t.refs.includes(r))
   display(t,r)
 }
 function display(t,r){
   topic=t;ref=r;draw()
   for(const [i,n] of [...tabs.children].entries())n.classList.toggle('on',board.topics[i]===t)
   const d=board.parts[r],s=d.sch
   const pick=select(Object.keys(board.parts).sort().map(k=>[k,k]),choose);pick.value=r
   side.replaceChildren(pick,node('b',r+' · '+(d.layer===1?'顶面':d.layer===2?'底面':'面待核')))
   if(t)side.append(node('p',t.proof),node('aside',t.limit))
   side.append(node('small',s?'原理图 / '+s.page+' · '+s.model:'未唯一关联原理图，仅定位 PCB'))
   const rows=node('details');rows.open=true
   rows.append(node('summary','引脚与网络 · 仅比对直接标注'))
   const table=node('table'),tr=node('tr')
   for(const a of ['脚','原理图','PCB'])tr.append(node('th',a))
   table.append(tr)
   const pins=Object.entries(d.pins).sort((a,b)=>Number(t?.nets.includes(b[1]))-Number(t?.nets.includes(a[1])))
   for(const [pin,net] of pins){
     const row=node('tr')
     for(const a of [pin,s?.nets[pin]||'待核',net||'—'])row.append(node('td',a))
     if(d.conflicts.includes(pin))row.className='diff52'
     table.append(row)
   }
   rows.append(table);side.append(rows)
   if(d.conflicts.length)side.append(node('small','橙色表示局部网名与 PCB 不同。需查跨页端口或网表，不能直接判错。'))
   if(board.passBoard&&board.ai){
     const key={SW6:'fel',USB1:'usb',SW1:'power'}[r]
     if(key&&board.ai[key])side.append(node('p','DeepSeek 联合复核 · '+board.ai[key],'ai52'))
   }
 }
 function setBoard(){
   back=false;canvas.title='点击器件原点查看位号与网络';sw.value=String(ctx.board??0);board=boards[+sw.value];back=false
   tabs.replaceChildren();foot.replaceChildren()
   for(const t of board.topics)tabs.append(btn(t.title,()=>display(t,t.refs[0])))
   const t=board.topics.find(x=>x.refs[0]===ctx.prefer)||board.topics[0]
   if(Object.keys(board.parts).length)display(t,t?.refs[0]||Object.keys(board.parts)[0])
   if(!board.passBoard)return
   foot.append(node('h3','0.6 系列 · 先确认屏幕，再核对固件'))
   const tip=node('p')
   const screen=select([['','尚未确认屏幕'],['boe','京东方 BOE'],['hsd','瀚彩 HSD'],['laowu','老五屏']],s=>{ctx.screen=s;refresh();ctx.save?.()})
   screen.value=ctx.screen||''
   function refresh(){
     tip.textContent=screen.value?'旧工具的配置候选为 0.6 / '+screen.value+'。必须核对实物屏型号及改版发布说明，尚未确认可刷文件。':'屏幕控制器 ST7701S 和两个 FPC 位置不能单独决定屏厂。请查屏背型号、排线标记或订单。'
   }
   refresh()
   foot.append(screen,tip,node('aside','原作者旧工具把板版和屏型分别写入配置。清单的 a9.9.x 是通知，a2.7.0 是历史发布，均不能作为本板唯一推荐。'))
   if(board.ai?.firmware)foot.append(node('p',board.ai.firmware))
   foot.append(node('p','查看 USB 设备树中的 Allwinner FEL → 观察后续 DFU 阶段和完整终端日志 → 确认能稳定进入界面。视频在写入过程中切镜，没有完整校验回执。'))
   if(board.ai?.verify)foot.append(node('p','验收 · '+board.ai.verify))
   foot.append(node('small','依据本机导入的板图和原作者公开资料快照。未校验实物、烧录或运行结果。'))
 }
 setBoard()
}

window.mount52=function(host){
 if(![1,3,4,5,6].includes(pos))return
 const id=liveId,owner=cart,section=document.createElement('section'),btn=(window.control108?.('button')||document.createElement('button')),note=document.createElement('small'),root=document.createElement('div')
 section.append(btn,note,root);host.prepend(section)
 const draw=()=>{
   const pack=owner.fusion52
   if(!pack||pack.url!==data.url){btn.textContent='导入专业版 .epro2 定位器件';return}
   btn.textContent='重新选择 .epro2'
   const ctx={board:pack.selected,screen:pack.screen,prefer:pos===4?'FPC1':pos===5?'SW6':'USB1'}
   ctx.save=()=>{pack.selected=ctx.board;pack.screen=ctx.screen;spaceChanged();if(window.attach53){root.querySelector('.photo53')?.remove();window.attach53(root,pack,ctx)}}
   section.querySelectorAll('.again52').forEach(x=>x.remove())
   window.map52(root,pack,ctx);window.attach53?.(root,pack,ctx)
   const story=cart.story49
   const series=story?.series51?.tag===story?.tag?story?.series51?.cards:[]
   if(!series?.length||!pack.boards.some(b=>b.passBoard))return
   const ask=(window.control108?.('button')||document.createElement('button'))
   ask.textContent='预览本版联合复核 · DeepSeek 官方'
   const valid=()=>owner===cart&&id===liveId&&section.isConnected&&owner.fusion52===pack
   ask.onclick=async()=>{
     const index=pack.selected||0,b=pack.boards[index]
     const run=preview=>api.review52(id,b,series,preview)
     ask.disabled=true
     try{
       const r=await run('')
       if(!valid()||index!==(pack.selected||0))return
       if(!r.preview){note.textContent=r.error;return}
       const d=document.createElement('dialog'),text=(window.control108?.('textarea')||document.createElement('textarea'))
       d.className='preview51';text.style.cssText='width:100%;height:46vh'
       text.readOnly=true;text.value=r.preview
       const cancel=(window.control108?.('button')||document.createElement('button')),ok=(window.control108?.('button')||document.createElement('button'))
       cancel.textContent='取消';ok.textContent='确认发送'
       cancel.onclick=()=>d.close();ok.onclick=()=>d.close('yes')
       d.append('按量计费，仅发送以下工程摘要、视频观察和原作说明。',text,cancel,ok)
       document.body.append(d)
       const yes=await new Promise(done=>{d.onclose=()=>done(d.returnValue==='yes');d.showModal()})
       d.remove()
       if(!yes||!valid()||index!==(pack.selected||0))return
       note.textContent='正在核对所选版本…'
       const result=await run(r.preview)
       if(!valid())return
       if(!result.review||!Object.keys(result.review).length){note.textContent=result.error||'无可靠结果。';return}
       b.ai=result.review;b.tokens=result.tokens;spaceChanged()
       note.textContent=b.pcb+' 已复核。';window.map52(root,pack,ctx);window.attach53?.(root,pack,ctx)
     }finally{ask.disabled=false}
   }
   ask.className='again52';section.append(ask)
 }
 btn.onclick=async()=>{
   btn.disabled=true;note.textContent='本地读取，工程不会自动外发…'
   try{
     const res=await api.import52(id)
     if(id!==liveId||cart!==owner||!section.isConnected||res.cancel)return
     if(res.error){note.textContent=res.error;return}
     cart.fusion52=res;spaceChanged();draw()
   }finally{btn.disabled=false;if(note.textContent.startsWith('本地'))note.textContent=''}
 }
 draw()
}