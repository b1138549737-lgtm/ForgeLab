const partSources=/*PART_DATA*/ null;
function componentGuide(root,board,onLocate){
 const mount=el('div','正在加载本板物料图…')
 root.append(mount)
 function render(){mount.replaceChildren();renderParts(mount,board,onLocate)}
 if(!window.pywebview?.api?.part_pictures||Object.keys(partSources).length){render();return}
 window.pywebview.api.part_pictures(board.lines.map(l=>l.code))
  .then(data=>Object.assign(partSources,data)).catch(()=>{}).finally(render)
}
function partsData110(board,onLocate){
 const art=(l)=>{const a=Object.hasOwn(partSources,l.code)&&partSources[l.code];return a&&a.model===l.model&&a.pkg===l.pkg?a:null}
 const groups=['全部','芯片','连接与按键','阻容','灯与二极管']
 const target=l=>l.refs.find(ref=>board.points.some(p=>p.ref===ref&&p.pads.length))
 const all=board.lines,known=all.filter(l=>art(l)&&target(l))
 const shuffle=xs=>{let a=xs.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
 const type=l=>art(l)?.title||l.model||l.code
 const family=l=>{
  const ref=l.refs[0]
  if(/^LED/.test(ref))return '指示灯'
  if(/^SW/.test(ref))return '按键'
  if(/TYPE-?C|USB/i.test(l.model+' '+l.pkg))return 'USB接口'
  return {H:'排针',C:'电容',R:'电阻',U:'芯片',D:'二极管'}[ref[0]]||'不确定'
 }
 const checklist={
 '排针':['核对针数、间距与安装面，先试插','所有排针都能按相同方向安装','针脚数对了就不用检查板面'],
 'USB接口':['核对开口朝向与固定脚位置','外形相同就一定能互换','只固定外壳就算检查完成'],
 '芯片':['核对完整型号、一脚标记和底部焊盘','只要外壳尺寸相同就可以互换','只检查芯片顶面就能确认底部连接'],
 '电阻':['核对阻值、封装和选装要求','外观相同的电阻可任意互换','所有空焊盘都要补上'],
 '电容':['核对料袋上的容量、耐压和封装','按陶瓷体深浅判断容量','大小一样就当作一样的容量'],
 '指示灯':['按器件资料核对极性和板上标识','按模型颜色决定方向','两端器件都不分极性'],
 '二极管':['核对阴极标记和原理图符号','任意方向都能安装','只按渲染图颜色判断阴极'],
 '按键':['核对按压方向、脚位和高度','只要按得动就一定匹配','只核对外壳颜色']
 }
 function choices(line){
   const kind=family(line)
   const others=known.filter(x=>type(x)!==type(line)&&(!['电容','电阻'].includes(kind)||family(x)!==kind))
   const picked=[line,...shuffle(others).slice(0,2)]
   return shuffle(picked)
 }
 const route=known.slice().sort((x,y)=>{
  const order=['C5252714','C2937625','C2840012','C5299908','C60474','C17168']
  return (order.indexOf(x.code)+1||99)-(order.indexOf(y.code)+1||99)
 })
 const search=(category,value)=>board.lines.filter(l=>{
   const a=art(l)
   return (category==='全部'||a?.group===category)&&[l.code,l.spec,l.model,l.pkg,...l.refs,a?.title,a?.alias].join(' ').toLowerCase().includes(value.trim().toLowerCase())
  }).sort((a,b)=>(art(a)?.rank??100)-(art(b)?.rank??100))
 function match(s,types=[]){
   const labels=s.toUpperCase().split(/[^A-Z0-9_.+-]+/).filter(Boolean)
   const exact=all.filter(l=>[l.code,l.model].some(k=>k&&labels.includes(k.toUpperCase())))
   const options=exact.length?exact:all.filter(l=>family(l)!=='不确定'&&types.includes(family(l)))
   const message=exact.length?'编号或型号命中，请核对料袋和封装。':options.length?'仅为外形候选，不能确定型号。请对照原标签。':'无法唯一辨认。请拍清料袋完整编号，或手动输入。'
   return {message,options}
 }
 async function prepare(f,current){
    if(!['image/jpeg','image/png'].includes(f.type)||f.size>8388608)throw Error()
    const bitmap=await createImageBitmap(f)
    if(!current()){bitmap.close();return}
    if(bitmap.width*bitmap.height>24000000){bitmap.close();throw Error()}
    const canvas=document.createElement('canvas'),ratio=Math.min(1,1200/Math.max(bitmap.width,bitmap.height))
    canvas.width=bitmap.width*ratio;canvas.height=bitmap.height*ratio
    const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close()
    const source=canvas.toDataURL('image/jpeg',.84)
    if(Math.min(canvas.width,canvas.height)<64||source.length>1500000)throw Error()
    return source
 }
 const answers=l=>checklist[family(l)]||['核对原理图和器件手册','只看颜色','只看大小']
 return {board,onLocate,art,groups,known,shuffle,type,target,answers,choices,route,search,match,prepare}
}
function renderParts(root,board,onLocate){
 const model=partsData110(board,onLocate),{art,groups}=model
 if(globalThis.supply110)return supply110.parts(root,model)
 const host=el('div','','partsGuide'),grid=el('div','','partGrid'),filters=el('div','','partFilters')
 const input=el('input','');input.type='search';input.placeholder='输入位号、名称、型号或编号，如 U2、排针、100nF'
 const btn=(text,cb)=>{const b=el('button',text);b.type='button';b.onclick=cb;return b}
 const imageOf=(src,title)=>{const img=el('img','');img.src=src;img.alt=title;img.loading='lazy';return img}
 const help=el('div','先看形状，再对料袋编号。图按各自尺寸放大，不按比例，颜色和表面字符以实物为准。','partNote')
 host.append(help,input,filters,grid);root.append(host)
 let category='全部'
 function open(l,a){
  const dlg=el('dialog','','partDialog'),left=el('section',''),right=el('section','')
  const top=el('div','','partHead');top.append(el('strong',l.refs.join(' · ')+'　'+a.title),btn('关闭 ×',()=>dlg.close()))
  const body=el('div','','partSplit');body.append(left,right)
  const img=imageOf(a.pic,a.title)
  left.append(img,el('small','嘉立创 EDA 工程模型 · 外形示意'))
  if(a.back){let back=false;left.append(btn('正面 / 背面',()=>{back=!back;img.src=back?a.back:a.pic;img.alt=back?'主控底部焊盘':'主控正面'}))}
  for(const [h,d] of [['看哪里',a.look],['它的作用',a.use],['容易弄错',a.warn],['料袋核对',l.code+' · '+l.model+' · '+l.pkg+' · 单板 '+l.qty+' 件']]){
   right.append(el('strong',h),el('div',d))
  }
  const link=el('a','查看立创商品资料 ↗');link.href=a.url;link.target='_blank';link.rel='noreferrer noopener';right.append(link)
  const loc=el('div','','partFilters')
  for(const ref of l.refs)loc.append(btn('找 '+ref,()=>{
   if(onLocate){dlg.close();onLocate(ref)}
   else locate(ref)
  }))
  const map=el('div','','partMap')
  function locate(ref){
   map.replaceChildren()
   const pts=board.points||[],part=pts.find(p=>p.ref===ref)
   if(!part)return
   const allPads=pts.flatMap(p=>p.pads)
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
   const xs=allPads.map(p=>p[2]),ys=allPads.map(p=>p[3])
   const x=Math.min(...xs)-6,y=Math.max(...ys)+6
   svg.setAttribute('viewBox',[x,-y,Math.max(...xs)-x+6,y-Math.min(...ys)+6].join(' '))
   for(const p of [...pts.filter(o=>o!==part),part]){
    for(const [num,layer,u,v,type,w,h,angle] of p.pads){
     const pad=document.createElementNS(svg.namespaceURI,'rect')
     for(const [key,val] of Object.entries({x:-w/2,y:-h/2,width:w,height:h,transform:'translate('+u+' '+(-v)+') rotate('+(-angle)+')',fill:p===part?'#ffdc56':'#8fb9ad',stroke:p===part?'#fff5b9':'none','stroke-width':0.5}))pad.setAttribute(key,val)
     svg.append(pad)
    }
   }
   map.append(el('small',ref+' · 黄色为所选位置，按工程正面投影，含背面焊盘。仅定位，不据此判断方向。'),svg)
  }
  if(board.points.some(p=>l.refs.includes(p.ref)&&p.pads.length))loc.append(btn('练习这一组',()=>{dlg.close();train(l)}))
  right.append(loc);dlg.append(top,body,map)
  document.body.append(dlg);dlg.onclose=()=>dlg.remove();dlg.showModal()
  if(!onLocate)locate(l.refs[0])
 }
 function draw(){
  grid.replaceChildren();filters.replaceChildren()
  const lines=model.search(category,input.value)
  for(const g of groups){
   const b=btn(g,()=>{category=g;draw()});b.setAttribute('aria-pressed',String(g===category));filters.append(b)
  }
  for(const l of lines){
   const a=art(l)
   const card=btn('',()=>a?open(l,a):onLocate?.(l.refs[0]));card.className='materialCard'
   const tag=el('small',l.refs.join(' / ')+'　× '+l.qty)
   card.append(tag)
   if(a)card.append(imageOf(a.pic,a.title))
   else card.append(el('div','暂无核实图片 · 查看焊盘'))
   card.append(el('strong',a?.title||l.model),el('span',a?.hint||l.pkg),el('small',l.code+' · '+l.model))
   grid.append(card)
  }
  if(!lines.length)grid.append(el('p','没有匹配的物料。试试清空搜索，切换到全部。'))
 }
 const train=labGuide(host,model,open)
 input.oninput=draw;draw()
}
function labGuide(host,model,open){
 const e=el,{board,art,onLocate,known,shuffle,type,route}=model
 const b=(s,fn,cls='')=>{let x=e('button',s,cls);x.type='button';x.onclick=fn;return x}
 const menu=e('div','','partFilters')
 host.prepend(menu)
 const heading=e('strong','只练习 · 不勾选实板进度')
 function dialog(title){
  const dlg=e('dialog','','partDialog labPractice'),top=e('div','','partHead')
  top.append(e('strong',title),b('关闭 ×',()=>dlg.close()))
  const box=e('section','')
  dlg.append(top,box);document.body.append(dlg);dlg.onclose=()=>dlg.remove();dlg.showModal()
  return {dlg,box}
 }
 const img=(src,alt)=>{const im=e('img','');im.src=src;im.alt=alt;return im}
 function train(first){
  const {dlg,box}=dialog('元件练习室')
  const queue=first?[first,...route.filter(l=>l!==first)]:route
  let round=0,errors=0,hints=0,independent=0,helped=false
  const status=e('div','','labMsg');status.setAttribute('role','status')
  function frame(i,title){
   box.replaceChildren(e('small','第 '+(round+1)+' / '+queue.length+' 组　·　认元件 → 找位置 → 装前检查'),e('h2',title))
   status.textContent='';box.append(status);dlg.scrollTop=0
  }
  function miss(msg){errors++;helped=true;status.textContent=msg}
  function hint(msg){hints++;helped=true;status.textContent=msg}
  function start(){
   helped=false
   const line=queue[round],a=art(line),ref=model.target(line)
   const point=board.points.find(p=>p.ref===ref&&p.pads.length)
   frame(1,'① 这是什么元件？')
   const choices=e('div','','partFilters')
   box.append(img(a.pic,'待识别元件的工程模型'),e('div','练习料袋 · '+line.code+'　'+line.model),choices,b('提示',()=>hint(a.look+' '+a.hint)))
   for(const opt of model.choices(line)){
    choices.append(b(type(opt),()=>{
     if(opt!==line){miss('再看看。'+type(opt)+' 的特征是：'+art(opt).look+' 当前元件：'+a.look);return}
     find()
    }))
   }
   function find(){
    frame(2,'② 在板上找 '+ref+' · '+a.title)
    box.append(e('div',a.use),e('p','这是板子正面的焊盘投影，包含背面焊盘。点选一组焊盘，先练定位，不据此判断焊接面。'))
    const ns='http://www.w3.org/2000/svg'
    const make=(name,attrs,parent)=>{const n=document.createElementNS(ns,name);for(const k in attrs)n.setAttribute(k,attrs[k]);parent.append(n);return n}
    const ps=board.points.flatMap(p=>p.pads),xs=ps.map(p=>p[2]),ys=ps.map(p=>-p[3])
    const x=Math.min(...xs)-6,y=Math.min(...ys)-6,w=Math.max(...xs)-x+6,h=Math.max(...ys)-y+6
    const svg=make('svg',{viewBox:[x,y,w,h].join(' '),class:'trainingBoard'},box)
    const focus=e('div','','partFilters')
    let correct=false
    for(const p of board.points){
     const g=make('g',{tabindex:0,role:'button','aria-label':'位置 '+p.ref,'data-spot':p.ref},svg)
     for(const [pin,layer,u,v,t,width,height,angle] of p.pads){
      make('rect',{x:-width/2,y:-height/2,width,height,transform:'translate('+u+' '+(-v)+') rotate('+(-angle)+')'},g)
     }
     g.onkeydown=ev=>{if(['Enter',' '].includes(ev.key)){ev.preventDefault();g.onclick()}}
     g.onclick=()=>{
      if(correct)return
      if(p!==point){g.classList.add('tried');miss('这里是 '+p.ref+'。'+(p.missingBom?'该位号未列入本版 BOM，先留空。':line.refs.includes(p.ref)?'同一种料，但请找到指定位置。':'这组有 '+p.pads.length+' 个焊盘。')+'再找 '+ref+'。');return}
      correct=true;g.classList.add('right');status.textContent='找到了 '+ref+' · '+p.pads.length+' 个焊盘。'
      focus.replaceChildren(b('下一步 · 装前检查',install,'labMain'))
     }
     if(p===point)focus.append(b('给我方位提示',()=>{const u=p.pads[0][2],v=-p.pads[0][3];hint('从'+(u<x+w/3?'左':u>x+2*w/3?'右':'中')+(v<y+h/3?'上方':v>y+2*h/3?'下方':'部')+'找，共 '+p.pads.length+' 个焊盘。')}),
       b('高亮给我看',()=>{hint('黄色是目标，请再亲自点一下。');g.classList.add('right')}))
    }
    box.append(focus)
   }
   function install(){
    frame(3,'③ 装 '+ref+' 前要检查什么？')
    const answers=model.answers(line)
    const actions=e('div','','partFilters')
    box.append(img(a.back||a.pic,a.back?'元件背面':'元件外形'),actions)
    for(const s of shuffle(answers))actions.append(b(s,()=>{
     if(s!==answers[0]){miss('先停一下。'+a.warn);return}
     if(!helped)independent++
     status.textContent='本题已练习 · '+(helped?'有提示或重试':'首次独立答对')+'。'+a.warn
     actions.replaceChildren()
     box.append(e('p','先断电。实物安装前按料袋、板面和手册再核对。练习结果不代表焊接合格。'),heading)
     actions.append(b('下一组',()=>{if(++round<queue.length)start();else box.replaceChildren(e('h2','本轮结束'),e('p','共 '+round+' 组，首次独立答对 '+independent+' 组。提示 '+hints+' 次，答错或点错 '+errors+' 次。没有更改实物进度。'))},'labMain'))
     if(onLocate)actions.append(b('进入 '+ref+' 焊接教练',()=>{dlg.close();onLocate(ref)}))
     else actions.append(b('查看识别要点',()=>{dlg.close();open(line,a)}))
    }))
   }
  }
  start()
 }
 if(known.length>=3)menu.append(b('开始认件练习',()=>train(null),'labMain'))
 function photo(){
  const {dlg,box}=dialog('我手里的是什么？')
  const txt=e('input',''),result=e('section',''),file=e('input',''),preview=e('div','','labPreview')
  txt.placeholder='输入或粘贴料袋编号、完整型号，例如 C5299908'
  const msg=e('p','');msg.setAttribute('role','status')
  const actions=e('div','','partFilters')
  let revision=0,source=''
  function match(s,types=[]){
   result.replaceChildren()
   const {options,message}=model.match(s,types)
   msg.textContent=message
   for(const l of options){
    const card=b(type(l)+' · '+l.code+' · '+l.refs.join(' / '),()=>{dlg.close();if(art(l))open(l,art(l));else onLocate?.(l.refs[0])})
    if(art(l))card.prepend(img(art(l).pic,type(l)))
    result.append(card)
   }
  }
  box.append(e('p','先读料袋标签。散装阻容只凭外观无法确定容量或阻值。编号匹配不会自动勾选任何实物。'),txt,actions,preview,msg,result)
  actions.append(b('查本板 BOM',()=>{revision++;match(txt.value)},'labMain'))
  txt.onkeydown=ev=>{if(ev.key==='Enter'){revision++;match(txt.value)}}
  txt.oninput=()=>{revision++;msg.textContent='';result.replaceChildren()}
  if(!window.pywebview?.api?.part_photo){box.append(e('small','本页可用编号查找。要识别照片，请打开桌面版。'));return}
  file.type='file';file.accept='image/png,image/jpeg';file.hidden=true
  actions.append(b('选择料袋或元件近照',()=>file.click()),file)
  async function load(f){
   const id=++revision;preview.replaceChildren();result.replaceChildren();txt.value='';source=''
   try{
    source=await model.prepare(f,()=>id===revision&&dlg.open)
    if(!source||id!==revision||!dlg.open)return
    preview.append(img(source,'将要识别的压缩图'),e('p','仅本机读字。请先裁掉地址、电话和订单信息。云端识别只发送上方图片。'))
    async function read(cloud){
     if(cloud&&!confirm('确认只把预览图发送到 OpenCode Go 的 DeepSeek V4.1 Flash？会使用已保存的凭据并消耗额度。'))return
     const rev=++revision
     msg.textContent=cloud?'正在识别外形…':'正在本机读取标签…';result.replaceChildren()
     try{
      const r=cloud?await pywebview.api.part_photo(source):await pywebview.api.receipt_ocr(source)
      if(!dlg.open||rev!==revision)return
      if(r.error){msg.textContent=r.error;return}
      txt.value=cloud?r.labels.join(' '):r.text.replace(/\s+/g,' ')
      match(txt.value,r.families)
     }catch{if(rev===revision)msg.textContent='识别失败，请手动填写。'}
    }
    preview.append(b('本机读标签',()=>read(false)),b('确认后用 AI 识别',()=>read(true)))
    msg.textContent='选择识别方式，或输入编号。'
   }catch{if(id===revision)msg.textContent='请用清晰 JPG / PNG，短边至少 64 像素，不超过 8 MB、2400 万像素。'}
  }
  file.onchange=()=>{if(file.files[0])load(file.files[0]);file.value=''}
  dlg.onpaste=ev=>{const f=ev.clipboardData.files[0];if(f){ev.preventDefault();load(f)}}
 }
 menu.append(b('实物与料袋识别',photo))
 return train
}
