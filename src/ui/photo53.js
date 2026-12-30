window.photo53=function(root,examples,ctx={}){
 root.classList.add('photo53')
 const names={SW6:'FEL',SW1:'PWR',USB1:'USB-C',U4:'主控',U6:'存储',FPC1:'屏座 1',FPC2:'屏座 2'}
 const notes={SW6:'找侧边五颗相邻按键中靠近 USB 端的那颗。先在同版 PCB 对照 SW6 与 FEL 丝印，不凭照片按键。',SW1:'看靠近 USB 端、与其他键间隔较大的轻触开关。它对应 PWR，不是旧教程里的拨杆。',USB1:'在底边中间找 Type-C 数据口。先检查数据线是否支持传输，别把其他开孔当接口。',U4:'F1C200S 位于屏幕后方。此处只显示 PCB 投影位置，不能用来判断芯片是否已焊好。',U6:'W25N01 存储芯片在内部，需裸板照片才能核对焊接和方向。',FPC1:'装配层提示老五屏下接。核对排线触点和屏背型号后再选。',FPC2:'装配层提示通用屏上接。不能只看外形判定屏厂。'}
 if(window.maps110)return maps110.photo(root,examples,ctx,names,notes,key=>api.sample53(key))
 const node=(tag,s='',cls='')=>{const x=document.createElement(tag);x.textContent=s;x.className=cls;return x}
 const btn=(s,f)=>{const b=node('button',s);b.type='button';b.onclick=f;return b}
 const bar=node('div','','bar53'),chips=node('div','','bar53'),panel=node('div','','panel53'),info=node('div','','info53'),view=node('div','','view53'),msg=node('p','','msg53'),photo=node('img'),box=node('div','','picture53'),source=node('select'),stamp=node('small')
 const tools=node('div','','bar53'),status=node('small'),feedback=node('div','','bar53')
 let depth=1
 if(ctx.new54){
   function jump(key,name,target){
     if(!examples[key])return
     tools.append(btn(name,()=>{source.value=key;source.onchange().then(()=>{if(source.value===key&&current&&target){ref=target;draw()}})}))
   }
   jump('sI1','找按键 · 作者照','SW6')
   jump('sI3','斜视对照 · 作者照','SW1')
   jump('s250','找接口 · 旧参考帧','USB1')
   const candidates=Object.keys(examples).filter(k=>examples[k].detail)
   const panel=candidates.find(k=>examples[k].detail.panel&&examples[k].result?.anchors)||candidates.find(k=>examples[k].detail.panel)
   if(panel)jump(panel,'看屏幕 · 整片筛选','FPC1')
   if(candidates.length)tools.append(node('small','本机示例 · 整片采样 917 帧 · 只圈有画面依据的位置，未确认的键号请回到作者照。'))
 }
 if(ctx.best){
    const scan=btn('为当前视频选帧',async()=>{
      if(!confirm('整片在本机筛选，最多发送 12 张缩略图拼图、7 张候选帧及各自少量局部裁切给官方 DeepSeek，按量计费。只对允许发送的视频继续。'))return
      scan.disabled=true;status.textContent='正在本机扫描并复核候选画面，可能需几分钟…'
      try{
        const data=await ctx.best()
        if(!root.isConnected)return
        const list=[]
        for(const x of data.found){
          const k='live'+x.at+'-'+list.length+'-'+source.length
          examples[k]={...x,label:'本次筛选 · '+x.at+' 秒',live:true}
          if(!Array.from(source.options).some(o=>o.value===k))source.add(new Option(examples[k].label,k))
          if(x.result.anchors)list.push(k)
        }
        status.textContent='采样 '+data.frames+' 帧 · '+data.found.length+' 张复核 · '+list.length+' 张可定位。请在列表选择本次筛选帧。'
      }catch(e){status.textContent=e.message}finally{scan.disabled=false}
    })
    tools.append(scan,status)
 }
 function guide(){
   if(!ctx.new54)return
   feedback.replaceChildren()
   if(!current?.result?.anchors&&!current?.detail)return
   const tip=node('small')
   const suggest=ref==='USB1'?'检查数据线和电脑枚举，未识别时先换线，不要写入。':ref.startsWith('SW')?'先对照同版丝印和作者操作顺序。按键定义不一致时暂停。':ref.startsWith('FPC')?'核对屏背型号与触点朝向，断电后再检查锁扣。':'回到裸板核对位号与方向，盖板遮挡时不判断焊接。'
   if(current.detail&&!current.result?.anchors){feedback.append(node('small','该图只作动作参考，换正面全图核对。'));return}
   feedback.append(btn('与我的实物一致',()=>{tip.textContent=suggest}),btn('位置对不上',()=>{tip.textContent='先停下操作。挂绳朝上拍一张正面全图，再补一张侧面特写核对开孔。确认板版与四角后重试。'}),tip)
 }

 let current,ref=ctx.prefer||'SW6',manual=false,points=[],ticket='',serial=0
 photo.alt='通行证实物定位'
 for(const [k,o] of Object.entries(examples))source.add(new Option(o.label,k))
 const marks=[]
 function circle(p,label,cls='',host=box){
   if(host===box)marks.push([p,label,cls])
   const mark=node('span',label,cls+' pin53');mark.style.left=p[0]*100+'%';mark.style.top=p[1]*100+'%';host.append(mark)
 }
 function draw(){
   marks.length=0;box.replaceChildren(photo);guide()
   for(const b of chips.children)b.classList.toggle('on',b.dataset.ref===ref)
   const result=current?.result
   info.replaceChildren(node('small',ctx.stage||'定位练习 · 先确认挂绳端和 USB 端'),node('h3',ref+'　'+names[ref]),node('p',notes[ref]))
   if(manual){points.forEach((p,i)=>circle(p,String(i+1),'corner53'));msg.textContent='按设备自身方向点螺丝中心 · '+(['左上','右上','左下','右下'][points.length]||'计算中');return}
   if(ctx.new54&&current?.detail){
     const detail=current.detail
     const pts=ref.startsWith('SW')?detail.keys:ref==='USB1'?detail.usb:ref.startsWith('FPC')?detail.panel:null
     if(pts?.length){
       if(ref.startsWith('FPC'))info.replaceChildren(node('small',ctx.stage||'实物对照'),node('h3','液晶屏 · 可见区域'),node('p','只对照显示内容。不能由正面判断屏座型号或排线方向。'))
       for(const p of pts)circle(p,'','target53')
       msg.textContent=ref.startsWith('SW')?'可见按键组 · 不能认定具体键号。':ref==='USB1'?'两次识图位置接近 · 请核对是否为本体接口。':'可见屏幕中心 · 无法看到排线插座。'
       info.append(node('small','局部画面仅供辨认，不能确定 PCB 版本。'))
       return
     }
   }
   if(!result?.anchors){msg.textContent=result?.error||'可先标四角，或确认后发图给官方 DeepSeek。';return}
   result.anchors.forEach(p=>circle(p,'','anchor53'))
   const side=result.side[ref],inner=!side
   const pose=ctx.new54&&result.pose
   const path=pose&&pose.paths[ref]
   const focus=path?path[depth]:side||result.positions[ref]
   if(ctx.new54&&path){
     info.append(node('small','估计倾角 '+pose.tilt+'° · 四角拟合偏差 '+pose.errorPx+' px · 深度与焦距变化约 '+pose.spread[ref]+' px'))
     const slider=node('div','','bar53')
     for(const [j,z] of [2,4,6].entries())slider.append(btn((depth===j?'✓ ':'')+z+' mm',()=>{depth=j;draw()}))
     info.append(node('p','切换假设深度，对照实物开孔'),slider)
   }
   const blocked=ref.startsWith('SW')&&!result.sideHint
   if(ctx.new54&&ref==='USB1'&&current.detail&&!current.detail.usb){
      msg.textContent='未看清插口，请换底部特写。'
      return
   }
   if(focus&&!blocked&&focus.every(x=>x>=0&&x<=1))circle(focus,'',inner?'inside53':'target53')
   msg.textContent=blocked?'侧键被遮挡或缺少可见依据，本图不圈。换一张侧键清晰的正面照。':!focus?'目标不在画面内。':inner?'蓝色虚线 · 内部投影，外壳遮住了器件。':'橙色圆圈 · 外壳位置估计，先和实际开口比对。'
   info.append(node('small',result.method+' · 绿色为定位螺丝'),node('p','点图片放大。'+(ctx.new54?(path?'三维位置为估算，':'深度未知，仅作位置参考，'):'投影使用约 4 mm 深度假设，')+'外壳厚度、视角或改版差异会产生偏移。'))
   if(ctx.choose)info.append(btn('在 PCB 上查看 '+ref,()=>ctx.choose(ref)))
   if(ctx.track&&Number.isFinite(current.at))info.append(btn('本地追踪下一秒',async()=>{const v=++serial;try{msg.textContent='追踪中…';const r=await ctx.track(current);if(serial===v){source.selectedIndex=-1;show({...r,at:current.at+1,label:'追踪至 '+(current.at+1)+' 秒'})}}catch(e){if(v===serial)msg.textContent=e.message}}))
 }
 for(const [k,n] of Object.entries(names)){
   const b=btn(n,()=>{ref=k;if(current)draw()});b.dataset.ref=k;chips.append(b)
 }
 function show(o){
   current=o;ticket=o.ticket||'';manual=false;points=[];photo.src=o.image;stamp.textContent=o.label
   depth=1
   if(o.detail?.keys?.length)ref='SW6'
   else if(o.detail?.usb?.length)ref='USB1'
   else if(o.detail?.panel?.length)ref='FPC1'
   else if(o.at!==undefined&&o.result?.anchors)ref='USB1'
   else if(!o.at)ref=ctx.prefer||'SW6'
   draw()
 }
 source.onchange=async()=>{
   const v=++serial,key=source.value,o=examples[key]
   if(!o)return
   if(o.image){show(o);return}
   current=null;ticket='';manual=false;feedback.replaceChildren();info.replaceChildren();stamp.textContent='';photo.removeAttribute('src');marks.length=0;box.replaceChildren();msg.textContent='正在读取本机示例…'
   try{
     const image=o.live?(await ctx.call('video',{tag:ctx.tag,at:o.at})).image:await api.sample53(key)
     if(v!==serial||!root.isConnected)return
     if(!image)throw Error('没有找到本机示例图。')
     show({...o,image})
   }catch(e){if(v===serial)msg.textContent=e.message}
 }
 bar.append(source,stamp)
 box.onclick=async ev=>{
   if(!manual){
     const d=node('dialog','','zoom53'),copy=node('div','','picture53'),image=node('img')
     if(photo.hasAttribute('src'))image.src=photo.src
     image.alt=photo.alt;copy.append(image)
     for(const m of marks)circle(...m,copy)
     d.append(copy,btn('关闭',()=>d.close()));d.onclose=()=>d.remove();document.body.append(d);d.showModal();return
   }
   if(points.length>=4)return
   const r=photo.getBoundingClientRect()
   points.push([(ev.clientX-r.left)/r.width,(ev.clientY-r.top)/r.height]);draw()
   if(points.length===4)await process('manual')
 }
 async function process(op){
   const v=++serial
   try{
     msg.textContent='正在核对四角…'
     const result=await ctx.call(op,{ticket,points:points.map(p=>p.map(n=>n*1000))})
     if(v!==serial)return
     current={...current,result};manual=false;draw()
   }catch(e){if(v!==serial)return;manual=false;draw();msg.textContent=e.message}
 }
 const actions=node('div','','bar53')
 if(ctx.call){
   async function open(op,arg,label){
     const v=++serial
     try{const r=await ctx.call(op,arg);if(v!==serial||r.cancel)return;source.selectedIndex=-1;show({...r,label,at:arg.at})}catch(e){if(v===serial)msg.textContent=e.message}
   }
   actions.append(btn('导入本机正面照',()=>open('local',{},'仅本次显示')))
   if(ctx.tag){
     const s=node('input');s.type='number';s.value=250;s.min=0;s.title='视频秒数'
     actions.append(s,btn('取视频帧',()=>open('video',{tag:ctx.tag,at:+s.value},'视频 '+s.value+' 秒')))
   }
   actions.append(btn('本机手动标四角',()=>{if(!ticket){msg.textContent='请先导入照片或取视频帧。';return}serial++;points=[];manual=!manual;draw()}),btn('AI 自动对齐',()=>{
     if(!ticket){msg.textContent='示例已有实测结果。请先导入新照片或取视频帧。';return}
     if(confirm('只将预览中的这一张照片或视频帧（含必要的侧边裁切）发给 DeepSeek 官方进行定位，按量计费。确认发送？'))process('analyze')
   }))
 }
 view.append(box,msg);panel.append(view,info)
 root.replaceChildren(node('strong','实物对照 · 白银通行证'),bar,tools,chips,panel,feedback,actions)
 if(source.value)source.onchange()
 else{stamp.textContent='导入挂绳朝上、四角可见的照片';draw()}
}

window.attach53=function(root,pack,ctx){
 const id=liveId,owner=cart,book=cart.story49,sel=pack.selected||0
 const board=pack.boards[sel]
 if(!board.passBoard)return
 const pane=document.createElement('div')
 root.prepend(pane)
 const tag=book?.tag,call=async(op,arg)=>{
   const valid=()=>root.isConnected&&id===liveId&&owner===cart&&pack===owner.fusion52&&sel===(pack.selected||0)
   if(!valid())throw Error('请重新选择板子')
   const r=op==='best'?await api.best54(id,{tag,board:{passBoard:board.passBoard,parts:board.parts}}):await api.photo53(id,op,{...arg,board:{passBoard:board.passBoard,parts:board.parts}})
   if(!valid()||r.error)throw Error(r.error||'板版已经更换')
   return r
 }
 const stage=['','获取工程 · 找到接口方向','','采购 · 对照屏座型号','装配 · 核对排线方向','烧录准备 · 先辨认 FEL 和 PWR','验收 · 核对接口和启动现象'][pos]
 const choose=ref=>{
   const s=root.querySelector('.side52 select')
   s.value=ref;s.dispatchEvent(new Event('change',{bubbles:true}))
   root.querySelector('.main52').scrollIntoView({block:'center'})
 }
 const examples=window.samples53?.digest===pack.digest?{...window.samples53.examples}:{}
 window.photo53(pane,examples,{new54:!!window.samples53?.audit,best:tag&&window.samples53?.audit?()=>call('best',{}):null,prefer:pos===3||pos===4?'FPC1':ctx.prefer,stage,call,tag,choose,track:tag?c=>call('track',{tag,start:c.at,stop:c.at+1,anchors:c.result.anchors}):null})
}
