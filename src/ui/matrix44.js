// Local lamp-board viewer. In display coordinates row 0 is the top edge.
// Calibration maps that edge to two adjacent CAD corners. It is never inferred
// from a symptom or a network. Inputs come only from the current local export.
;window.lamp44=(()=>{
  const corners=[0,7,63,56]
  function pose(left,right){
    if(!corners.includes(left)||!corners.includes(right)||left===right)return null
    const x=left%8,y=left>>3,a=(right%8-x)/7,b=((right>>3)-y)/7
    if(Math.abs(a)+Math.abs(b)!==1)return null
    const c=b?(x===0?1:-1):0,d=a?(y===0?1:-1):0
    return {a,b,c,d,at:(r,k)=>(y+b*k+d*r)*8+x+a*k+c*r}
  }
  function span(value){
    const m=String(value||'').match(/^第([1-8])至([1-8])([行列])（共([1-8])[行列]）$/)
    return m&&+m[2]-m[1]+1===+m[4]?{lo:+m[1],hi:+m[2],unit:m[3]}:null
  }
  function links(first,second){
    const matches=[]
    for(const p of first.pads)for(const q of second.pads)
      if(p[6]&&q[6]===p[6]&&p[7]===2&&q[7]===2)matches.push([p[0],q[0],p[6]])
    return matches
  }
  let loading=false
  async function show(trace){
    const plan=current40(),tag=plan?.tags?.[1],owner=cart,v=plan?.selected,id=liveId
    if(!v||!tag||loading||switching||active||$('lamp44'))return
    const current=()=>id===liveId&&owner===cart&&cart.variant40===v&&tag===current40()?.tags?.[1]&&!active
    const panel=el('dialog','','lamp44');panel.id='lamp44'
    panel.setAttribute('aria-labelledby','lampTitle44')
    const head=el('header'),ui=globalThis.lamp110
    if(ui)ui.head(head,tag,panel)
    else{
      const close=el('button','返回向导','lampClose')
      close.onclick=()=>panel.close()
      const title=el('h2',tag+' · 灯板位置对照')
      title.id='lampTitle44'
      head.append(title,close)
    }
    const status=el('div','正在读取本机已有的灯珠焊盘…','lampStatus')
    status.setAttribute('role','status')
    panel.append(head,status)
    document.body.append(panel)
    panel.addEventListener('close',()=>panel.remove(),{once:true})
    panel.showModal()
    let board
    loading=true
    try{board=await api.matrix_board44(id,tag)}
    catch{status.textContent='未取得灯板。先回第 2 步检查工程记录。';return}
    finally{loading=false}
    if(!panel.open)return
    if(!current()){panel.close();return}
    if(!board||board.error||board.tag!==tag||board.leds?.length!==64){
      status.textContent=board?.error||'没有可核对的 64 个位置。请先补同版灯板。';return
    }
    const lamps=board.leds
    const root=el('div','','lampGrid')
    const view=el('div','','lampView'),side=el('div','','lampSide')
    const step1=el('section','','lampControl'),step2=el('section','','lampControl'),memory=el('section','','lampControl')
    if(ui)ui.controls(step1,step2,corners.map(i=>[i,lamps[i].ref]))
    else{
      const txt=el('p','以下只看已有灯板导出。选择两个角对准实物正面，或先按图纸预习。')
      function option(label,items){
        const line=el('label',label)
        const sel=el('select','')
        sel.setAttribute('aria-label',label)
        for(const [value,name] of items)sel.add(new Option(name,String(value)))
        line.append(sel)
        return [line,sel]
      }
      const values=corners.map(i=>[i,lamps[i].ref])
      const [l,first]=option('照片左上角',[['','待核对'],...values])
      const [r,second]=option('照片右上角',[['','待核对'],...values])
      const fields=el('div','','lampFields')
      const start=el('button','按图纸预习', 'primary'),align=el('button','按两角对齐')
      start.dataset.lampAction='practice';align.dataset.lampAction='align'
      fields.append(l,r)
      const note=el('p','','lampNote')
      const contact=el('div','','lampButtons');contact.append(start,align)
      step1.append(el('b','1　先确认朝向'),txt,fields,contact,note)
      const nums=Array.from({length:8},(_,i)=>[i+1,i+1])
      const [u,unit]=option('方向',[['行','按行'],['列','按列']])
      const [z,lo]=option('从',nums),[end,hi]=option('到',nums)
      const ranges=el('div','','lampFields')
      ranges.append(u,z,end)
      const helper=el('p','','lampNote')
      const focus=el('div','','lampButtons')
      const onSingle=el('button','查单颗'),onPair=el('button','对照交界')
      onSingle.dataset.lampAction='single';onPair.dataset.lampAction='pair'
      focus.append(onSingle,onPair)
      const clear=el('button','清除范围'), unlock=el('button','重新对齐')
      clear.dataset.lampAction='clear';unlock.dataset.lampAction='reset'
      const actions=el('div','','lampButtons');actions.append(clear,unlock)
      step2.append(el('b','2　标出要核对的范围'),ranges,focus,helper,actions)
    }
    const [first,second]=step1.querySelectorAll('select'),[unit,lo,hi]=step2.querySelectorAll('select')
    const [start,align]=step1.querySelectorAll('button'),[onSingle,onPair,clear,unlock]=step2.querySelectorAll('button')
    const note=step1.querySelector('.lampNote'),helper=step2.querySelector('.lampNote')
    const info=el('section','','lampInfo')
    info.setAttribute('aria-live','polite')
    const caption=el('div','','lampLegend')
    caption.append(el('span','● 选定范围','amber'),el('span','● 正在对照','aqua'),el('span','焊盘图 · 省略走线'))
    const drawing=el('div','','lampDrawing')
    view.append(drawing,caption,info)
    side.append(step1,step2,memory,el('small','不确定哪面朝上时先问作者要方向参照。导出的网络只用来查图，不能证明焊点导通。此处不会自动切板、操作 EDA 或勾选完成。'))
    root.append(view,side);panel.append(root)
    let transform=pose(0,7),mode='',chosen=-1,other=-1,mapped=false,paired=false
    const reported=span(trace?.snapshot?.span)
    const store=cart.lampView44?.[v]
    const saved=store?.layout===board.layout?store:null
    function resetRange(range){
      unit.value=range?.unit||'行'
      lo.value=String(range?.lo||1)
      hi.value=String(range?.hi||1)
      mapped=!!range
    }
    // The saved two-corner confirmation is scoped to a layout and board variant.
    // At each open it is only a suggestion. A different photo may be rotated.
    if(saved&&pose(saved.left,saved.right)){
      first.value=String(saved.left);second.value=String(saved.right)
      note.textContent='已填上次选择。换了照片请重新核对。'
    }else note.textContent='图纸上方从 '+lamps[0].ref+' 到 '+lamps[7].ref+'。实物可能旋转。'
    resetRange(reported)
    const localEntry=()=>cart.lampNote44?.[v]?.layout===board.layout?cart.lampNote44[v]:null
    function savedView(){
      const rec=localEntry()
      if(!ui)memory.replaceChildren()
      let summary='',recall=null
      memory.hidden=!rec&&!mode
      if(memory.hidden)return
      if(rec){
        const list=[rec.chosen,rec.other].filter(i=>Number.isInteger(i)&&i>=0&&i<64)
        const base=pose(rec.left,rec.right)
        if(base&&list.length){
          const prefix=rec.simulated?'模拟记录':rec.practice?'图纸预习':'按用户选择的方向'
          summary=prefix+' · '+list.map(i=>lamps[base.at(i>>3,i%8)].ref).join(' ↔ ')
          recall=()=>{
            transform=base
            first.value=String(rec.left);second.value=String(rec.right)
            mode='review'
            mapped=rec.mapped
            unit.value=rec.unit;lo.value=String(rec.lo);hi.value=String(rec.hi)
            chosen=rec.chosen;other=rec.other;paired=other>=0
            note.textContent='正在回看上次位置，未对照当前实物。换照片时请重新对齐。'
            render()
          }
          if(!ui){
            memory.append(el('b','上次对照 · '+v+' · 仅本机'),el('p',summary),el('small','已记录查图位置，没有确认焊接或电路状态。'))
            const resume=el('button','回看上次位置')
            resume.dataset.lampAction='recall'
            resume.onclick=recall
            if(mode!=='review')memory.append(resume)
          }
        }
      }
      if(ui)ui.memory(memory,v,summary,mode==='review'?null:recall,mode&&mode!=='review'?save:null)
      else if(mode&&mode!=='review'){
        const keep=el('button','在本机记下对照位置')
        keep.dataset.lampAction='keep'
        keep.onclick=save
        memory.append(keep)
      }
    }
    function save(){
      if(!current()||!mode||mode==='review'||chosen<0)return
      const records=cart.lampNote44??={}
      if(localEntry()&&!confirm('用当前对照位置替换本版本上次的查图记录？焊接进度不变。'))return
      records[v]={layout:board.layout,left:transform.at(0,0),right:transform.at(0,7),
                  practice:mode==='practice',simulated:!!trace?.simulated,chosen,other,mapped,
                  unit:unit.value,lo:+lo.value,hi:+hi.value}
      spaceChanged();savedView()
    }
    function component(i){return lamps[transform.at(i>>3,i%8)]}
    function number(i){return 1+(unit.value==='行'?i>>3:i%8)}
    function included(i){return mapped&&number(i)>=+lo.value&&number(i)<=+hi.value}
    function boundary(){
      if(!mapped)return 0
      return +lo.value>1?+lo.value-1:+hi.value<8?+hi.value:0
    }
    function pickLine(i=0){
      const edge=boundary()
      if(!edge||!paired){chosen=i;other=-1;return}
      if(unit.value==='行'){chosen=(edge-1)*8+i%8;other=chosen+8}
      else{chosen=(i>>3)*8+edge-1;other=chosen+1}
    }
    function rowOf(i){return '第 '+((i>>3)+1)+' 行 · 第 '+(i%8+1)+' 列'}
    function selection(){
      info.replaceChildren()
      if(!mode){
        info.append(el('b','图纸顶视图 · 还没有对应到照片'),el('p','先看四角灯珠的位号。能在同版照片辨认出左上和右上时再对齐。只想熟悉板图，可选「按图纸预习」。'))
        return
      }
      if(chosen<0)return
      const a=component(chosen),b=other>=0?component(other):null
      const headline=el('b',a.ref+(b?'　↔　'+b.ref:'')+'　·　'+(b?'相邻位置对照':'单颗查图'))
      info.append(headline,el('p',rowOf(chosen)+(b?'　/　'+rowOf(other):'')))
      if(!b){
        const parts=a.pads.map(p=>p[0]+' 脚 '+(p[6]||'未读到'))
        info.append(el('p',parts.join('　·　')))
      }else{
        const matching=links(a,b)
        if([...a.pads,...b.pads].some(p=>!p[6])){
          info.append(el('small','有焊盘未读到一致的网络名，缺失项待查。'))
        }
        if(matching.length){
          for(const [one,two,name] of matching)
            info.append(el('p',a.ref+' 的 '+one+' 脚与 '+b.ref+' 的 '+two+' 脚在图纸上同名 · '+name,'lampNet'))
        }else{
          info.append(el('p','未找到只关联这两颗灯珠的同名网络。相邻不保证在电路上直接相连。','lampNet'))
        }
        info.append(el('small','不计多个灯珠共用的网络。位号标识器件，网络名标识连接，两者不能互换。'))
        const how=el('details','','lampHow')
        how.append(el('summary','我在原理图里怎么查？'))
        const list=el('ol')
        list.append(el('li','手动打开同版灯板的原理图。用查找输入位号 '+a.ref+'，先看器件符号旁的小脚号。'))
        if(matching.length){
          const [x,y]=matching[0]
          list.append(el('li','沿 '+a.ref+' 的 '+x+' 脚看导线或网络标记，再核对 '+b.ref+' 的 '+y+' 脚。先看线连到哪里，不猜信号方向。'))
        }else{
          list.append(el('li','切到「查单颗」分别查 '+a.ref+' 与 '+b.ref+' 的引脚。只有同名电源网络时，仍不能认定两颗灯传递同一信号。'))
        }
        list.append(el('li','自动生成的网络名未必印在图上。找不到时，先记下两端位号和脚号，保留待查。'))
        how.append(list);info.append(how)
      }
    }
    function render(){
      const enabled=!!mode
      const review=mode==='review'
      const showPair=boundary()>0
      if(!showPair)paired=false
      for(const b of [unit,lo,hi,clear,onSingle])b.disabled=review
      onPair.disabled=review||!showPair
      onPair.setAttribute('aria-pressed',String(paired))
      onSingle.setAttribute('aria-pressed',String(!paired))
      savedView()
      step2.hidden=!enabled
      for(const ctrl of [first,second,start,align])ctrl.disabled=enabled
      status.textContent=review?'上次对照 · 仅本机回看，不代表实物确认':!enabled?'当前为 CAD 顶视图 · 还没有对齐实物':
        (mode==='picture'?'按你选择的两角对齐':'图纸预习 · 未确认实物朝向')+
        (trace?.simulated?'　/　模拟反馈':'')+'　/　仅本机查看'
      if(enabled)helper.textContent=mapped?'已选 '+(hi.value-lo.value+1)+' '+unit.value+'，共 '+((hi.value-lo.value+1)*8)+' 个位置。'+(review?'更换范围前请重新对齐。':paired?'点一格，对照同一'+(unit.value==='行'?'列':'行')+'内的交界两侧。':showPair?'点任一颗查看它的网络。':'已选全部位置。点任一颗查看它的网络。'):'点灯珠看焊盘网络，改动范围后对照交界。'
      drawing.replaceChildren()
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
      const draw=(name,attrs,parent=svg)=>{
        const part=document.createElementNS(svg.namespaceURI,name)
        for(const [k,v] of Object.entries(attrs))part.setAttribute(k,String(v))
        parent.append(part);return part
      }
      svg.setAttribute('viewBox','0 0 438 438')
      svg.setAttribute('aria-label','顶面 64 个灯珠位号和实际焊盘，左上角为显示坐标原点')
      svg.setAttribute('role','group')
      const label=(x,y,name,node=svg,cls='')=>{
        const text=draw('text',{x,y,'text-anchor':'middle',class:cls},node);text.textContent=name
      }
      for(let i=0;i<8;i++){
        label(49+i*50,17,i+1)
        label(12,53+i*50,i+1)
      }
      for(let i=0;i<64;i++){
        const row=i>>3,col=i%8,p=component(i)
        const active=enabled&&(i===chosen||i===other)
        const state=active?'lit':enabled&&included(i)?'recorded':'neutral'
        const g=draw('g',{class:'cell44 '+state,transform:'translate('+(49+50*col)+' '+(49+50*row)+')','data-ref':p.ref,
                       role:enabled&&!review?'button':'img',tabindex:enabled&&!review&&i===(chosen<0?0:chosen)?0:-1,'aria-label':p.ref+' · '+rowOf(i)+(active?' 正在对照':state==='recorded'?' 选定范围':'')})
        draw('rect',{x:-23,y:-23,width:46,height:46,rx:8,class:'tile44'},g)
        const {a,b,c,d}=transform
        const scale=46/Math.max(board.dx,board.dy)
        for(const [pin,x,y,w,h,deg] of p.pads){
          const dx=(x-p.x)*scale,dy=-(y-p.y)*scale
          draw('rect',{x:-w*scale/2,y:-h*scale/2,width:w*scale,height:h*scale,rx:1,
            transform:'matrix('+[a,c,b,d,a*dx+b*dy,c*dx+d*dy].join(' ')+') rotate('+(-deg)+')',class:pin==='1'?'pinOne':'pad44'},g)
        }
        draw('rect',{x:-20,y:-7,width:40,height:14,rx:4,class:'shield44'},g)
        label(0,4,p.ref,g,'ref44')
        if(enabled&&!review){
          const choose=()=>{
            if(boundary())pickLine(i)
            else{chosen=i;other=-1}
            render()
            drawing.querySelector('[tabindex="0"]')?.focus({preventScroll:true})
          }
          g.onclick=choose
          g.onkeydown=e=>{
            if(['Enter',' '].includes(e.key)){e.preventDefault();choose();return}
            const next={ArrowLeft:col>0?i-1:i,ArrowRight:col<7?i+1:i,ArrowUp:row>0?i-8:i,ArrowDown:row<7?i+8:i}[e.key]
            if(next!==undefined){e.preventDefault();svg.querySelectorAll('.cell44')[next].focus()}
          }
        }
      }
      drawing.append(svg);selection()
    }
    function setMode(m,t){
      mode=m;transform=t;resetRange(reported)
      if(mode==='practice'){first.value='';second.value=''}
      if(mode){
        paired=!!boundary();pickLine()
        note.textContent=mode==='picture'?'顶部从 '+component(0).ref+' 到 '+component(7).ref+'。根据你提供的方向对照。':'沿用 PCB 顶视方向。尚未核实照片。'
      }else{
        chosen=other=-1
        note.textContent='两角应为图纸中相邻的两个角，不能选同一个或对角。'
      }
      render()
    }
    start.onclick=()=>setMode('practice',pose(0,7))
    align.onclick=()=>{
      const t=first.value&&second.value&&pose(+first.value,+second.value)
      if(!t){note.textContent='请选两个相邻且不同的角。无法辨认时只按图纸预习。';return}
      if(!current()){panel.close();return}
      cart.lampView44??={}
      cart.lampView44[v]={layout:board.layout,left:+first.value,right:+second.value}
      spaceChanged()
      setMode('picture',t)
    }
    clear.onclick=()=>{mapped=false;paired=false;chosen=0;other=-1;render()}
    onSingle.onclick=()=>{paired=false;other=-1;render()}
    onPair.onclick=()=>{paired=!!boundary();pickLine(Math.max(0,chosen));render()}
    unlock.onclick=()=>setMode('',pose(0,7))
    for(const control of [unit,lo,hi])control.onchange=()=>{
      if(+lo.value>+hi.value){if(control===hi)lo.value=hi.value;else hi.value=lo.value}
      mapped=true;paired=!!boundary();pickLine();render()
    }
    render()
  }
  return {show}
})()
