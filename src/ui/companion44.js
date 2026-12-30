// DeepSeek official conversation. Reuse the sidebar, keep Go and local history isolated.
;window.coach44 = (() => {
  const dialog=$('qa'), input=$('question'), messages=$('qaout')
  const prompts=dialog.querySelector('.prompts'), disclaimer=input.nextElementSibling
  const oldHint=disclaimer.textContent, oldPrompts=[...prompts.children]
  const oldSend=$('sendq').onclick, oldClear=$('clearChat').onclick
  const names44=['主控版本','工程入口','制板文件','物料和数量','装配方向','固件版本','运行效果']
  const asks=[
    '我第一次复刻，选版本前先看什么？','我只看见原理图，怎样判断有没有打开 PCB？',
    '我不知道哪块板缺制板文件，先查什么？','怎样区分工程 BOM 和辅料表？',
    '我看不清器件方向，需要对照哪里的标记？','我找到几个程序，如何核对版本？',
    '运行结果和作者演示不一样，应该先记录什么？'
  ]
  const matrix=()=>/\/just_do_it_123\/music_spectrum_board_first_generation\/?(?:[?#].*)?$/.test(data.url||'')
  const version=()=>matrix()&&['M412','F421'].includes(cart.variant40)?cart.variant40:''
  const key=()=>version()||'general'
  const entry=()=>cart.talk44?.[key()]
  const revision=()=>revision80(cart)
  const label=()=>version()?'AT32'+version():matrix()?'待选主板':'当前项目'
  const here=()=>guided?pos:[3,2,4,5,6][stage]
  const ready=()=>!active&&!!liveId&&data.id===liveId&&!!data.groups&&here()!==undefined
  const scope=()=>JSON.stringify([liveId,key(),here(),revision(),guided,cart.serial84||0])
  const active44=()=>dialog.dataset.channel==='official'
  let shown='',pending=null,notice='',opening=null
  const control=globalThis.commands110?((label,run,cls)=>commands110.action(label,run,cls,'button')):((title,fn,cls='')=>{
    const b=el('button',title,cls);b.type='button';b.onclick=fn;return b
  })
  const assistant=globalThis.assistant110
  const inline=()=>{const host=el('span','');host.style.display='contents';return host}
  const pageTitle=(step)=>'第 '+(step+1)+' 步 · '+route[step][0]
  const history=()=>entry()?.turns||[]
  const openIssues=()=>names44.map((_,n)=>n).filter(issue)
  function issue(step) {
    return !!entry()?.open?.[step]||!!cart.coach43?.[key()]?.[step]
  }
  const currentTurns=()=>history().filter(t=>t.rev===revision()&&!t.closed&&!t.localOnly)
  const caseTurn=()=>currentTurns().findLast(t=>t.reply.trace&&entry()?.open?.[6])
  const tracing=()=>!!caseTurn()&&(here()===6||entry()?.tracePage===here())
  function recent(){
    const linkedCase=tracing()
    const rows=currentTurns().filter(t=>linkedCase||!t.reply.trace)
    let selected=rows.slice(matrix()?-3:-24)
    if(linkedCase){
      const linked=rows.filter(t=>t.reply.trace||t.step===6)
      if(linked.length){
        // Reserve one observation and the newest feedback, all still visible in the preview.
        const pin=linked.findLast(t=>/更正|刚才说错|重新描述|这次是实测|现在是实物/.test(t.q))||
          linked.findLast(t=>t.step===6&&/位置(?:固定|没变|不变|随|跟着|改变|发生)|固定在|跟着画面|随图案/.test(t.q))||linked[0]
        selected=[...new Set([pin,...linked.filter(t=>t!==pin).slice(-2)])].sort((a,b)=>rows.indexOf(a)-rows.indexOf(b))
      }
    }
    return selected.map(t=>({version:version(),step:t.step,q:t.q,a:t.reply.kind==='local'?'保留用户反馈。本机提示已切换检查角度。':[t.reply.answer,t.reply.action,t.reply.follow].join(' ')}))
  }
  function followStep(step){
    if(pending||!Number.isInteger(step)||![1,4,6].includes(step))return
    const log=changed()
    log.tracePage=step
    choose(step);spaceChanged()
  }
  function detach(){
    if(pending||!entry())return
    delete entry().tracePage
    notice='已返回本步普通对话，原排查记录保留。'
    sync();spaceChanged()
  }
  // The grid is a transcription of the reported front view, never a PCB pin map.
  function rangePanel(trace){
    const span=String(trace.snapshot?.span||'').match(/^第([1-8])至([1-8])([行列])/)
    if(!span)return null
    const detail=el('details','','range44')
    detail.append(el('summary','查看或更正 8×8 范围'))
    detail.ontoggle=()=>{
      if(!detail.open||detail.querySelector('.map44'))return
      const map=el('div','','map44')
      map.setAttribute('role','img')
      const pick=(caption,options,current)=>{
        const sel=el('select','')
        sel.setAttribute('aria-label',caption)
        options.forEach(name=>sel.add(new Option(name,name)))
        sel.value=current
        sel.disabled=!!pending
        return sel
      }
      const fields=el('div','','bounds44'), hint=el('small')
      const numbers=Array.from({length:8},(_,i)=>String(i+1))
      if(assistant)assistant.bounds(fields,span,!!pending)
      else fields.append(pick('按行或列',['行','列'],span[3]),pick('从第几行或列',numbers,span[1]),el('span','至'),pick('到第几行或列',numbers,span[2]))
      const [axis,first,last]=fields.querySelectorAll('select')
      const write=control('更正并填入提问框',()=>{
        const draft=(trace.simulated?'模拟预习。':'')+'更正：第'+first.value+'至第'+last.value+axis.value+'异常。请按这个范围继续核对。'
        if(input.value.trim()&&!confirm('用更正问题替换尚未发送的草稿？'))return
        question(draft)
      })
      liveButton110(write).disabled=!!pending
      const info=el('div','','mapcopy44')
      info.append(el('b','正面视角 · 左上为起点'),hint,fields,write)
      const area=el('div','','rangebody44')
      area.append(map,info)
      detail.append(area,el('small','橙色表示你描述的范围，灰色未作判断。改动只生成草稿，确认发送后才重新分析。'))
      function draw(){
        map.replaceChildren()
        const lo=Number(first.value),hi=Number(last.value),unit=axis.value
        hint.textContent='第 '+lo+' 至 '+hi+' '+unit+' · 共 '+(hi-lo+1)+' '+unit
        map.setAttribute('aria-label','8×8 异常范围草稿，'+hint.textContent)
        for(let r=0;r<=8;r++)for(let c=0;c<=8;c++){
          const n=unit==='行'?r:c,marked=n>=lo&&n<=hi
          const item=el('span',r&&c?'':String(r||c||''),r&&c?'pixel44':'tick44')
          item.setAttribute('aria-hidden','true')
          if(marked)item.classList.add('mark44')
          map.append(item)
        }
      }
      first.onchange=()=>{if(+first.value>+last.value)last.value=first.value;draw()}
      last.onchange=()=>{if(+last.value<+first.value)first.value=last.value;draw()}
      axis.onchange=draw
      draw()
    }
    return detail
  }
  function tracePanel(t){
    const trace=t.reply.trace
    const box=el('section','','trace44')
    box.append(el('b',(trace.simulated?'模拟反馈':'用户描述')+' · 尚未验证'),el('p',trace.observed),el('small','下一项资料 · '+trace.need))
    box.append(el('small','下方选项只填入草稿。按实际情况修改，确认后再发送。'))
    if(trace.boundary)box.append(el('small','只按照片位置对照，不能由行列推断电路接法。'))
    if(trace.target!==here()&&[1,4,6].includes(trace.target)){
      const target=control(['','去第 2 步找灯板图','','','去第 5 步核对方向','','回第 7 步记录现象'][trace.target],()=>followStep(trace.target))
      liveButton110(target).disabled=!!pending;box.append(target)
    }
    if(here()!==6){
      const back=control('回第 7 步排查',()=>followStep(6))
      if(trace.target!==6)box.append(back)
      box.append(control('单独问本步',detach))
    }
    const range=rangePanel(trace)
    if(range)box.append(range)
    if(current40()?.tags?.[1]&&data.hasBoard){
      const locate=control('在灯板图中对照',()=>window.lamp44.show(trace))
      liveButton110(locate).disabled=!!pending
      box.append(locate)
    }
    if(trace.mode==='drawing'||/问.{0,4}作者|发给作者|怎么问|帮我写/.test(t.q)){
      const card=authorCard(t.step,trace)
      card.open=true;box.append(card)
    }
    return box
  }
  function choose(step){
    if(!guided)dispatch110('guided',true)
    goStep(step)
    if(!dialog.open)open()
    input.focus()
  }
  function changed(){
    const item=cart.talk44??={}
    return item[key()]??={turns:[],open:{}}
  }
  function resolve(step){
    if(pending||window.deepBusy||!ready()||step!==here())return
    const log=changed()
    delete log.open[step]
    if(cart.coach43?.[key()])delete cart.coach43[key()][step]
    if(step===6)delete log.tracePage
    for(const t of log.turns)if(t.step===step||step===6&&t.reply.trace)t.closed=true
    if(dialog.open)dialog.close()
    goStep(step);spaceChanged()
    $('msg').textContent='已返回'+pageTitle(step)+'。排查已结束，实物验收仍需你确认。'
  }
  function stopWaiting(){
    if(!pending)return
    clearInterval(pending.clock87)
    pending=null
    notice='已停止等待，稍后返回的结果不会写入。已发出的请求仍可能计费。'
    sync()
  }
  function question(text){
    input.value=text;input.focus();input.setSelectionRange(text.length,text.length)
  }
  function draft44(text){
    if(pending)return
    if(input.value.trim()&&input.value.trim()!==text&&!confirm('用这条可修改的问题替换未发送的草稿？'))return
    question(text)
  }
  function examples44(step){
    const standard=[['帮我看这步',asks[step]],['仍未解决','我已经试过上一条建议，仍未解决。我看到的是：'],['缺什么资料','请指出目前还缺的最关键一项资料，以及应该向作者怎么问。']]
    if(!matrix()){
      if(step===5&&files45())standard[0]=['核对附件','本机已读到附件条目。我该向作者核对哪些硬件版本和程序信息？']
      const task=plan45()?.steps[step]
      if(step===6&&currentTurns().length>=2)standard.push(['分步回顾','请分开回顾之前不同步骤的疑问，区分已知资料、模拟和实测。'])
      if(task&&!(step===5&&files45()))standard[0]=['帮我看这步','我在预习，教程提示「'+task.action+'」。怎样确认这一步，有什么依据？']
      if(step===5)standard.push(['需要程序吗','我在预习，项目中哪些功能需要自行烧录？哪些证据还没有？'])
      if(step===6)standard.push(['模拟排查','模拟预习，未操作实物。假设主要功能没有响应，先对照作者哪一项预期？'])
      return standard
    }
    if(!version()||!tracing())return standard
    const trace=caseTurn().reply.trace
    const choices={
      compare:[['位置固定','我对比了两种画面，异常位置固定。接下来先核对什么？'],['跟着画面变','异常的位置跟着图案移动。该怎么和作者演示对照？']],
      drawing:[['有位号图了','我已经拿到了共用灯板的 PCB 位号图，但不确定朝向。先看哪个标记？'],['只有正面照','还没有灯板图，只有正面照片。请帮我写一句向作者索图的问题。']],
      orientation:[['看不清朝向','我看不清板面和方向标记。怎样找两张图中都看得见的参照？'],['已对齐方向','我已确认了方向，照片和板图的两个标记已经对齐。应该先对照哪两处？']],
      designators:[['怎么查网络','我分不清位号和网络名，如何在原理图里核对这两个位置？'],['位号看不清','我已经确认了方向，但交界处的字太小。除了方向标记，还需要补哪一处局部图？']],
      content:[['只在一种模式','只在一种模式下异常。我该描述哪些差别来复核？'],['如何对比','我不确定是内容差异还是屏幕位置差异，应该如何记录？']],
      whole:[['如何描述整屏','整个画面都有异常，没有边界。应该记录什么？'],['补充资料','我需要找作者提供什么画面或说明？']]
    }[trace.mode]
    if(!choices)return standard
    return choices.map(([name,text])=>[name,(trace.simulated?'继续模拟预习。':'')+text])
  }
  function questionForAuthor(step){
    if(!matrix()&&step===5)return '作者您好，想确认这版需要用户自行写程序吗？如需要，能说明对应板版、文件名及工具吗？谢谢！'
    const item=[
      '哪个版本更适合初次复刻？如何从工程或丝印区分主板版本？',
      '项目树中主板对应哪个 PCB？能否提供工程名、版号和板上主控完整型号的对照？',
      '这个版本要制作哪些板？能否确认每块板的数量、板厚和对应的制板文件？',
      '能否提供本版本各块板的 BOM，注明哪些位号不用装，以及哪些辅料需要另备？',
      '能否给一张标有器件方向和位号的局部装配图？我想先核对一脚和极性。',
      '请问本版本的主控完整型号、PCB 版号分别对应哪个程序文件？能否提供准确的文件名和发布说明？',
      '正常运行时应该看到什么现象？如有局部异常，需要记录哪些模式、位置和日志方便您判断？'
    ][step]
    return '作者您好，我正在复刻您的项目'+(version()?'，选择了 AT32'+version()+' 主板':'')+'。'+item+'谢谢！'
  }
  function authorCard(step,trace=null,custom=''){
    const wrap=el('details','','author44')
    wrap.append(el('summary','准备一条给作者的问题'))
    const name=version()?'AT32'+version()+' 版本':'此项目'
    const text=el('p',custom||(trace?'作者您好，我正在'+(trace.simulated?'预习':'核对')+name+'的复刻。'+(trace.simulated?'假设出现':'我记录到')+'「'+trace.observed+'」，尚不能确定原因。能否提供'+trace.need+'，并说明如何对照成品正面？谢谢！':questionForAuthor(step)))
    const copy=control('复制问题',async()=>{
      try{await navigator.clipboard.writeText(text.textContent);liveButton110(copy).textContent='已复制，尚未发送'}
      catch{const r=document.createRange();r.selectNodeContents(text);getSelection().removeAllRanges();getSelection().addRange(r);liveButton110(copy).textContent='已选中，请按 Ctrl+C'}
    })
    wrap.append(text,copy)
    return wrap
  }
  function renderTurn(t) {
    const status=t.closed?' · 已结束':t.rev!==revision()?' · 资料更新前':''
    messages.append(el('small',pageTitle(t.step)+status,'step44'),el('div',t.q,'mine'))
    const a=t.reply, bubble=el('div','','reply answer44')
    const kind={local:'本机提示',reference:'AI 建议 · 可核对来源',question:'AI 追问 · 缺少直接依据'}
    if(window.shell108)shell108.answer(bubble,a.plan83?.composed99?'AI 建议 · 当前进度':kind[a.kind]||'待核对',a)
    else bubble.append(el('b',a.plan83?.composed99?'AI 建议 · 当前进度':kind[a.kind]||'待核对'),el('p',a.answer),el('p','先做一件事 · '+a.action),el('p',a.follow,'follow44'))
    if(a.review105?.length){
      const checks=el('section','')
      checks.append(el('b','打样前逐项核对 · 工作区补充'))
      a.review105.forEach(([heading,fact,gap,next],i)=>{
        checks.append(el('p',(i+1)+'　'+heading),el('div','依据　'+fact),el('div','未知　'+gap),el('div','下一步　'+next))
      })
      bubble.prepend(checks)
    }
    if(t.stats103){
      const s=t.stats103
      const info=[s.elapsed==null?'本机处理':s.elapsed+' 秒',s.calls==null?'请求数未返回':s.calls+' 次模型请求',
        s.elapsed==null?'':('携带 '+s.history+' 条历史'),s.errors?s.errors+' 条纠错记录':'',t.tokens?t.tokens+' tokens':'']
      bubble.append(el('small',info.filter(Boolean).join(' · ')))
    }
    if(a.recovery101){
      const r=a.recovery101
      const panel=el('details','','recovery101')
      panel.append(el('summary','为什么这次需要你核对？'),el('p',r.reason||'部分资料尚未核实。'))
      if(r.calls?.length)panel.append(el('p','已查阅 '+[...new Set(r.calls)].join('、')))
      if(r.public100?.['状态'])panel.append(el('p','公开附件 · '+r.public100['状态']))
      if(r.errors?.length)panel.append(el('small',r.errors.slice(0,2).join(' · ')))
      bubble.append(panel)
    }
    if(a.plan83){
      const info=a.plan83
      const more=el('details','')
      more.append(el('summary','查看核对依据'))
      if(info.calls?.length)more.append(el('p','这次查了：'+[...new Set(info.calls)].join('、')))
      if(info.public100)bubble.append(el('p','公开补查 · '+info.public100['状态']))
      if(info.fact)more.append(el('p',info.fact))
      if(info.gaps?.length)more.append(el('p',info.gaps.join(' / ')))
      if(info.fact||info.calls?.length||info.gaps?.length)bubble.append(more)
    }
    const found=a.plan83?.public100||a.recovery101?.public100
    if(found?.['源码线索数']>0&&history().at(-1)===t&&t.rev===revision()&&t.step===here()&&!t.closed&&!cart.files84?.source?.length&&!cart.files84?.programs101?.length&&window.studio64?.acquire84){
      const stamp=scope()
      const adopt=control('采用公开源码线索',async()=>{
        if(stamp!==scope()){liveButton110(adopt).disabled=true;liveButton110(adopt).textContent='资料已更新，请重新核对';return}
        liveButton110(adopt).disabled=true;liveButton110(adopt).textContent='正在核对公开附件…'
        let ok=false
        try{ok=await window.studio64.acquire84('public')}
        finally{liveButton110(adopt).disabled=!!ok;liveButton110(adopt).textContent=ok?'已补充到程序资料':'采用公开源码线索'}
      },'usePublic101')
      bubble.append(adopt)
    }
    if(a.citation){
      const d=el('details','')
      d.append(el('summary','查看引用资料'),el('p',a.citation));bubble.append(d)
    }
    if(!t.reply.trace&&!t.closed&&!a.recovery101&&t.rev===revision()&&(t.reply.kind==='local'||/问.{0,4}作者|找作者|发给作者|怎么问|帮我写|咨询作者/.test(t.q+t.reply.action))){
      const card=authorCard(t.step,null,a.action?.startsWith('作者您好')?a.action:'')
      card.open=/问.{0,4}作者|发给作者|怎么问|帮我写/.test(t.q)
      bubble.append(card)
    }
    messages.append(bubble)
  }
  // These facts stay out of the cloud request and the saved transcript.
  // Recompute from the current selection, never from a model reply or a previous tab.
  function localFacts(step){
    if(!matrix())return (step===5&&files45())||plan45()?.steps[step]?.check||''
    const plan=current40(),v=version()
    if(!v)return '先在第 1 步选一个主板版本，另一个版本不一起计算。'
    const have=!!plan?.selected&&plan.selected===v
    const tags=have?plan.tags:[]
    const pair=tags.join(' + ')
    const extras=cart.extra40?.length||0
    if(step===0)return have?pair+' · 一块主板和一块共用灯板。':'正在预习该版本，尚未从工程核实具体板件。'
    if(step===1)return have?pair+' · 现在显示 '+(publicTag||'待选')+'，确认工程树中的板名。':'原理图只有电路符号。双击 PCB 标签页后应看见铜线和焊盘。'
    if(step===2){
      if(!have)return '还没有所选两板的制板包，先到第 2 步补充工程。'
      const packs=tags.filter(t=>data.coverage?.boards?.some(b=>b.tag===t&&b.files?.includes('gerber')))
      return pair+' · 已取得 '+packs.length+'/'+tags.length+' 份 Gerber，仍需核对板框和钻孔。'
    }
    if(step===3){
      const count=have?plan.items.length+' 组、'+plan.items.reduce((n,x)=>n+x.qty,0)+' 件，不含待核和辅料。':'缺两板工程 BOM，暂不确定总数。'
      return count+(extras?'辅料表另列 '+extras+' 条，不逐行累加。':'尚未补充辅料表。')
    }
    if(step===4)return have?pair+' · 已标记实物复核 '+tags.filter(t=>cart.reviewed30?.[t]).length+'/'+tags.length+' 块。未标记的板请逐板核对。':'缺板图，先记录看不清的位号与方向。'
    if(step===5){
      const lookup=program44(v)
      const candidate=have?plan.firmware:lookup.candidate
      if(lookup.ambiguous)return (have?pair+' · ':'')+'标记有歧义，请先核对程序的适用版本。'
      return (have?pair+' · ':'')+(candidate?'仅作候选 · '+candidate+'，仍需核对发布说明。':'没有标明本版的程序。先问作者文件与 PCB 版号的对应关系。')
    }
    return '先描述预期、实际结果和异常区域。没有实测时请注明模拟或预习。'
  }
  function recap45(){
    if(matrix())return
    const turns=currentTurns()
    if(turns.length<2)return
    const panel=el('details','','author44')
    panel.id='recap45'
    panel.append(el('summary','按步骤回看我的描述 · 仅本机'))
    const groups=new Map()
    for(const t of turns){
      if(!groups.has(t.step))groups.set(t.step,[])
      groups.get(t.step).push(t.q)
    }
    for(const [step,questions] of groups){
      panel.append(el('b',pageTitle(step)))
      for(const q of questions)panel.append(el('p',q))
      const jump=control('回第 '+(step+1)+' 步',()=>{
        if(input.value.trim()&&!confirm('跳转会清除尚未发送的草稿，继续吗？'))return
        choose(step)
      })
      liveButton110(jump).disabled=!!pending||step===here()
      panel.append(jump)
    }
    panel.append(el('small','这里只列出本批资料下未结束的用户描述。模拟和提问均不算实物验收。'))
    panel.open=/回顾|总结|上次.{0,6}(困难|卡在)/.test(turns.at(-1).q)
    messages.append(panel)
  }
  function sync(){
    if(!active44()||!dialog.open)return
    if(!ready()||cart!==opening){pending=null;dialog.close();return}
    const step=here()
    if(shown!==scope()){
      if(pending&&pending.scope!==scope())pending=null
      shown=scope();notice='';input.value=''
    }
    const mine=pending&&pending.scope===shown&&pending.owner===cart
    $('qatitle').textContent='复刻助手 · '+label()
    const status=$('qaEvidence')
    status.hidden=false;status.replaceChildren()
    status.append(el('b',pageTitle(step)),el('div',(step>verified?'仅预习':'已确认 '+verified+'/7')+' · '+((cart.material46?.evidence?.tag87?cart.material46.evidence.board66+' · '+cart.material46.evidence.groups61.length+' 组 BOM':cart.material46?.evidence?.head)|| (data.hasBoard?'已有工程资料':'网页资料，缺工程核对'))))
    const local=localFacts(step)
    if(local)status.append(el('div','仅本机 · '+local,'local44'))
    const other=openIssues().find(n=>n!==step&&!(tracing()&&n===6))
    if(other!==undefined)status.append(control('回到第 '+(other+1)+' 步排查',()=>choose(other)))
    if(issue(step)){
      const b=control('问题已解决 · 返回本步',()=>resolve(step))
      liveButton110(b).disabled=!!pending;status.append(b)
    }
    messages.replaceChildren()
    if(history().length){
      history().forEach(renderTurn)
    }
    recap45()
    if(tracing())messages.append(tracePanel(caseTurn()))
    const last=history().at(-1)
    window.studio64?.replyPins(!mine&&!notice&&last?.step===step&&last.rev===revision()&&!last.closed?last:null)
    const saved=memory82(cart)
    if(saved&&!matrix()&&vendor46==='deepseek'){
      status.append(el('small','已记住 · '+saved.board+' / '+saved.ref+' · 可追问“它在板上哪里？”'))
      status.append(control('忘记器件焦点',()=>{if(!pending&&!loading45){delete cart.agent82;window.studio64?.remember69(null);spaceChanged();sync()}}))
    }
    if(!tracing()&&(!last||last.step!==step||last.closed||last.rev!==revision())){
      const need=!data.hasBoard&&!cart.material46?.evidence&&step>0?'现在只有网页资料，不能确认板件配套。':''
      const variant=matrix()&&step===5?(version()==='M412'?'未标版本的旧 HEX 暂不能认定适用。':version()==='F421'?'带 F421 标记的程序仅是候选。':'请先说明主控丝印。'):''
      messages.append(el('div',need+variant+'你可以描述「'+route[step][0]+'」遇到的现象和已经试过的办法。','reply'))
    }
    if(pending){
      if(mine)messages.append(el('div',pending.q,'mine'))
      const row=el('div',mine?'正在核对作者资料…':'另一页的请求尚未结束。','reply')
      const job=pending
      clearInterval(job.clock87)
      if(mine){
        const tick=()=>{row.firstChild.nodeValue=job.sent87?'正在生成回答 · '+Math.floor((Date.now()-job.sent87)/1000)+' 秒':'正在核对项目资料…'}
        row.classList.add('busy87');tick()
        job.clock87=setInterval(()=>{if(job!==pending||!row.isConnected)clearInterval(job.clock87);else tick()},1000)
      }
      row.append(control('停止等待',stopWaiting));messages.append(row)
    }
    if(notice){
      const error=el('div',notice,'reply notice44')
      error.setAttribute('role','status')
      if(!pending&&input.value.trim()&&!/步骤或版本已改变/.test(notice)){
        error.append(control('重新预览',()=>send()))
        if(/凭据|密钥|余额|配置/.test(notice))error.append(control('查看模型设置',()=>$('config').click()))
      }
      messages.append(error)
    }
    messages.scrollTop=messages.scrollHeight
    const recap=$('recap45')
    if(recap?.open&&!pending&&!notice)messages.scrollTop=Math.max(0,messages.scrollHeight-recap.offsetHeight-100)
    if(tracing()&&!pending&&!notice){
      const trace=messages.querySelector('.trace44')
      if(trace&&trace.offsetHeight>messages.clientHeight)messages.scrollTop=Math.max(0,messages.scrollHeight-trace.offsetHeight-10)
    }
    input.placeholder='你看到什么？已经试了什么？'
    input.disabled=!!pending
    $('sendq').disabled=$('clearChat').disabled=!!pending
    $('sendq').textContent='预览发送'
    $('clearChat').textContent='清空本步'
    const samples=examples44(step)
    if(assistant)return assistant.prompts(prompts,samples,!!pending,draft44)
    prompts.replaceChildren()
    for(const [name,text] of samples){
      const b=control(name,()=>draft44(text));liveButton110(b).title='只填入草稿，请核对后再预览';liveButton110(b).disabled=!!pending;prompts.append(b)
    }
  }
  function reset(){
    if(!active44())return
    delete dialog.dataset.channel
    shown='';opening=null;notice=''
    disclaimer.textContent=oldHint
    input.maxLength=240;input.value='';input.disabled=false
    $('sendq').textContent='发送 ↗';$('sendq').disabled=false
    $('clearChat').disabled=false
    assistant?.clear(prompts);prompts.replaceChildren(...oldPrompts)
    $('qaEvidence').replaceChildren();messages.replaceChildren()
  }
  dialog.addEventListener('close',()=>{if(!dialog.open)reset()})
  function open(prefill=''){
    if(!ready())return
    if(dialog.open&&!active44()&&chatBusy)return
    dialog.dataset.channel='official';opening=cart
    input.maxLength=480
    disclaimer.textContent=aiName()+' · 确认后按量计费。只写现象，勿填隐私。对话随本机工作区保存。'
    if(!dialog.open)dialog.show()
    document.body.classList.add('chatOpen')
    sync();if(prefill)question(prefill);else input.focus()
  }
  function coverage45(prompt){
    try{
      const meta=JSON.parse(prompt.slice(prompt.indexOf('\n')+1))['范围说明']
      return meta?meta['范围']+' · '+meta['入选字符']+' 字 · 含 '+meta['附件目录或物料行']+' 条公开附件线索。'+meta['采集提示']+'。':''
    }catch{return ''}
  }
  function preview(prompt, count){
    const d=el('dialog','','confirm44');d.id='confirm44'
    const area=window.shell108?null:el('textarea','');if(area){area.readOnly=true;area.value=prompt}
    if(prompt.startsWith('你是复刻规划器'))d.append(el('p','初始提示约 '+prompt.length.toLocaleString()+' 字符。最多 8 次请求，每次最多输出 400 tokens，合计输出上限 3,200 tokens。输入随工具结果增加，金额以服务商账单为准。'))
    const previewLabel='将发送至 '+aiName()+' 的完整文字';area?.setAttribute('aria-label',previewLabel)
    if(prompt.startsWith('你是复刻规划器'))d.append(el('p','查询预览内的资料摘要和用户勾选进度，不发送本地备注，最多 8 次模型请求。可定位本页内容。若预览含公开补查，可读当前公开页与最多两个源码附件，新增内容只反馈状态和计数。不会勾选进度、下单或写入设备。'))
    if(prompt.startsWith('你是只读复刻助手'))d.append(el('p','工程助手仅查询当前位号。最多 7 次模型请求，包含纠错。明确请求定位时会打开板图，不写入 EDA。'))
    const description108='发往 '+aiName()+' · 按量计费。包含本次问题、当前进度、'+count+' 轮同版本历史和公开摘录。排查时还会带上已描述的现象与资料缺口。包含已保存的补充和识图文字，不附原文件或照片。'+coverage45(prompt)
    if(window.shell108){
      const notices=[...d.childNodes]
      shell108.preview(d,description108,prompt,previewLabel)
      d.querySelector('h2').after(...notices)
    }else d.append(el('h2','确认本轮对话'),el('p',description108),area,
      control('返回修改',()=>d.close('cancel')),control('确认发送',()=>d.close('send'),'primary'))
    document.body.append(d)
    return new Promise(resolve=>{
      d.onclose=()=>{const yes=d.returnValue==='send';d.remove();resolve(yes)}
      d.showModal()
    })
  }
  async function send(){
    const typed=input.value.trim()
    if(!typed){input.setCustomValidity('请先输入你的问题，再预览发送。');input.focus();input.reportValidity();input.addEventListener('input',()=>input.setCustomValidity(''),{once:true});return}
    input.setCustomValidity('')
    const q=window.studio64?.follow69?.(typed)||typed
    if(!q||pending||loading45||!ready()||!active44())return
    const owner=cart,id=liveId,step=here(),v=version(),stamp=scope()
    const trouble=issue(step)||/卡住|看不懂|没找到|不确定|不能确定|不明|不清楚|缺少|不正常|怎么问|试过|还是不|仍|失败|无效|依然|没用|不行|找不到|报错|不亮|无法|异常|卡在/.test(q)
    const phase=cart.coach43?.[key()]?.[step]===2||/试过|仍未|依然|还是不|没用|不奏效/.test(q)?2:trouble?1:0
    const request={vendor:vendor46,material46:cart.material46,q,step,version:v,done:verified,phase,history:recent(),followDisplay:tracing()}
    if(!matrix()&&vendor46==='deepseek'){
      request.agent82=true
      request.plan83=true
      request.tree84=true
      request.progress98=progress98(cart,q,request.history)
      request.workspace100=window.studio64?.targets100?.()
      request.branches84=branches84(cart).map(({board,done})=>({board,done}))
      request.library84=materials84(cart)
      request.followPlan83=cart.plan83?.rev===revision()&&cart.plan83.done===verified
      request.memory82=memory82(cart)
    }
    request.part70=window.studio64?.mapping69?.(q,true)||null
    request.geometry69=window.studio64?.mapping69?.(q)||null
    // Keep only the bounded state derived from user observations on this version/revision.
    if(request.followDisplay&&caseTurn()?.reply.trace.snapshot){
      request.displayObservation=caseTurn().reply.trace.snapshot
      request.observationVersion=v
    }
    const job={owner,scope:stamp,q}
    pending=job;notice='';sync()
    const current=()=>pending===job&&ready()&&id===liveId&&cart===owner&&scope()===stamp&&request.done===verified
    try{
      if(request.part70&&window.studio64?.look.sheet70&&/手册|引脚|规格书/.test(q)){
        try{await window.studio64.sheet70(request.part70.fp,request.part70.ref)}catch{}
        if(!current()||!dialog.open)return
      }
      let result=await api.companion44(id,request,'')
      if(!current())return
      if(result.error){notice=result.error;return}
      if(!result.local){
        if(!active44()||!dialog.open||!result.preview)return
        if(!await preview(result.preview,request.history.length)||!current())return
        job.sent87=Date.now();sync()
        result=await api.companion44(id,request,result.preview)
        if(!current())return
      }
      const reply=result.reply||result.local
      if(reply&&/(?:三|3)\s*(?:个|项|点|条)|逐项|分别/.test(q)){
        const view=window.studio64?.snapshot?.()
        const topic=q+' '+request.history.slice(-1).map(h=>h.q).join(' ')
        if(view&&/打样|制板|Gerber|钻孔/i.test(topic)){
          const named=view.ev?.board66, count=Object.keys(view.fab88||{}).length
          reply.review105=[
            ['板名和版本',named?'工程选中 '+named:'尚未关联板图','与作者附件是否同版','对照 PCB 丝印、作者版本说明和包名'],
            ['板框和钻孔',count?'工程有 '+count+' 份制板预览记录':view.board?.border?'已读取板图，尚未核实生产文件':'没有可核实的制板预览','孔位、槽和外形是否与实物匹配','打开 EDA 打样预览，对照接口、固定孔、开槽和外形尺寸'],
            ['打样参数',view.reports105?.length?'已导入本地资料，文件名不证明适配':'尚无本地附件核对记录','层数、板厚、拼板及数量是否适用','在作者说明查参数并与工程叠层设置对照，不确定时暂停提交']
          ]
        }
      }
      if(!reply){notice=result.error||'没有取得建议，请稍后重试。';return}
      const log=changed()
      if(reply.plan83)cart.plan83={...reply.plan83,rev:revision(),action:reply.action,citation:reply.citation,from:step}
      else if(!result.local||reply.recovery101)delete cart.plan83
      const ev=cart.material46?.evidence,meta=reply.agent82
      if(meta&&meta.board===ev?.board66&&key80(ev)){
        cart.agent82={ref:meta.ref,board:meta.board,fp:ev.fingerprint57,step,
          project:cart.revision?.n||0,extra:cart.extraRev44||0,action:meta.action}
      }else if(/[A-Z]+\d+/i.test(q))delete cart.agent82
      const usage=reply.plan83||reply.agent82||reply.recovery101
      const stats103={elapsed:job.sent87?Math.round((Date.now()-job.sent87)/100)/10:null,
        calls:usage?.requests??(job.sent87?null:0),history:request.history.length,errors:usage?.errors?.length||0}
      log.turns=[...log.turns.slice(-23),{q,reply,step,rev:revision(),stats103,localOnly:!!result.local,tokens:result.tokens||0}]
      job.answer=log.turns.at(-1)
      if(reply.trace){
        log.open[6]=true
        log.tracePage=step
      }else if(trouble||reply.kind==='local'||phase===2)log.open[step]=true
      if(active44()&&input.value.trim()===typed)input.value=''
      wizard();spaceChanged()
    }catch{
      if(current())notice='请求中断，请检查网络。原有对话和进度未改变。'
    }finally{
      clearInterval(job.clock87)
      if(pending===job){
        if(!current()&&owner===cart)notice='步骤或版本已改变，迟到的答复已丢弃。'
        pending=null;sync()
        if(active44()&&dialog.open){
          input.focus()
          if(job.answer&&scope()===stamp)window.studio64?.replyPins(job.answer,true)
        }
      }
    }
  }
  $('sendq').onclick=()=>active44()?send():oldSend()
  $('clearChat').onclick=()=>{
    if(!active44())return oldClear()
    if(pending||!confirm('移除当前版本这一步的本机对话？实物进度不会改变。'))return
    if(cart.plan83?.from===here())delete cart.plan83
    if(cart.agent82?.step===here())delete cart.agent82
    const log=changed();log.turns=log.turns.filter(t=>t.step!==here());delete log.open[here()]
    if(here()===6){
      delete log.tracePage
      for(const t of log.turns)if(t.reply.trace)t.closed=true
    }
    notice='';input.value='';sync();wizard();spaceChanged()
  }
  // Inspect notes on this device only. Prefill fixed question text, never the note.
  function noteHelp(note,step){
    const box=el('section','','noteHelp44')
    box.id='noteHelp44';box.setAttribute('role','status')
    note.after(box)
    let blocked=''
    function update(){
      const raw=note.value.trim()
      const text=raw.replace(/(?:没有|未出现|未见|无|未发生|未发现|并无|未发生过)(?:任何)?(?:故障|报错|错误|异常|问题|冒烟|焦味|短路|火花|过热|发热|异常发热|烧焦)/g,'')
      const alarm=/冒烟|火花|烧焦|焦味|烫手|严重发热|异常发热|电池鼓包|电池漏液/.test(text)
      const practice=/(?:模拟|假设|仅预习|只是预习|尚未实测|未上板|未接实物|还没实测|尚未烧录|没有实物|没接设备|没接实物|仅演练|还未实测|未接设备)/.test(text.replace(/模拟电路|模拟信号/g,''))
      const stuck=/卡住|没找到|不确定|不清楚|不认识|看不懂|分不清|找不到|不知道|失败|不能识别|无法|没法|没有图|缺少|缺图|不亮|缺行|缺列|黑屏|全灭|报错|没反应|错误|方向反|无法确认|没识别|异常|超时|断开了|连不上|闪退|不匹配|没有板图|只有原理图|只有网页|不显示|没亮/.test(text)||
          step===6&&/(?:只有|仅有|唯有|只剩|就剩).{0,9}(?:行|列|角|半|颗|个|片|一排).{0,3}(?:亮|有光|有显示)|只亮(?:了|着)?|偏色|亮度不均|花屏|闪烁|坏点|位置错位|显示错位|部分熄灭|全黑/.test(text)
      const resolved=/(?:已排除|已恢复正常|已经解决|问题已解决|已处理完|已解决|现已正常)[。！.\s]*$/.test(text)
      box.replaceChildren();box.hidden=true;blocked=''
      if(!raw||resolved&&!alarm)return
      if(alarm){
        blocked='实物出现异常时请先暂停操作，交由有经验的人现场检查。'
        box.className='noteHelp44 alarm44';box.hidden=false
        box.append(el('b','本机提醒 · 先暂停'),el('p',blocked+' 本条记录不会触发模型请求。'))
        return
      }
      if(practice&&step>=4)blocked='这里记录的是模拟或预习，请保留为待验证。'
      if(!stuck&&!blocked)return
      const tip=[
        '先找到主板上的完整主控型号，再核对作者更新记录。',
        '先分清原理图和 PCB。只有电路符号时，请在工程树中双击 PCB 页。',
        '逐板记下缺失的板框、钻孔或铜层预览。BOM 不能替代制板包。',
        '分开核对板级用料与辅料。抄下有疑问的位号、规格及作者原话。',
        '把疑问定位到板面、位号和方向标记。不能确认时先暂停焊接。',
        '保留首条报错，核对主控丝印、PCB 版号和程序来源。先不要重写。',
        '记录异常范围和变化规律。屏幕坐标不能直接对应到故障元件。'
      ][step]
      box.className='noteHelp44';box.hidden=false
      box.append(el('b',stuck?'本机排查建议':'本机提示 · 预习中'),el('p',stuck?tip:blocked))
      if(stuck){
        const prompt=step===6?'我遇到了显示异常。请根据我接下来描述的现象，告诉我先核对哪一项。':asks[step]
        box.append(control('准备追问',()=>open((practice?'模拟预习。':'')+prompt+' 我看到的是：')))
        box.append(el('small','只填入通用问题，不带本机笔记。你可以先补充现象，再预览。'))
      }
    }
    update()
    note.addEventListener('input',update,{capture:true})
    return ()=>blocked
  }
  let loading45=false
  function files45(){
    const files=(data.firmware?.entries||[]).filter(x=>x.name&&/\.(hex|bin|uf2|ino|c|cpp|py)$/i.test(x.name))
    if(!files.length)return ''
    const names=files.slice(0,5).map(f=>f.name.split(/[\\/]/).pop()+'（'+f.status+'）')
    return '已有附件索引 · '+names.join('、')+(files.length>5?' 等 '+files.length+' 项':'')+'。先核对板版和目标芯片。文件校验不证明兼容。'
  }
  function plan45(){
    const p=cart.lesson45
    if(!matrix()&&p?.url===data.url&&p.rev===revision()&&p.steps?.length===7)return p
  }
  const aiName=()=>matrix()?'DeepSeek 官方 Flash':({openai:'OpenAI',gemini:'Google Gemini',silicon:'硅基流动',minimax:'MiniMax',qianfan:'百度千帆',tencent:'腾讯云 TokenHub',spark:'讯飞星火',glm:'智谱 GLM-4.7-Flash',qwen:'百炼 Qwen Plus'})[vendor46]||'DeepSeek 官方 Flash'
  let vendor46='deepseek'
  if(window.fl46)window.addEventListener('DOMContentLoaded',()=>{
    const d=$('settings')
    const {s,input,hint,model}=window.shell108?.settings(d)||
      {s:el('select',''),input:el('input',''),hint:el('p',''),model:el('input','')}
    model.id='model47';model.placeholder='控制台模型 ID'
    s.id='vendor46';input.type='password';input.autocomplete='off';input.placeholder='此厂商的 API Key，仅本次会话使用'
    for(const [id,name] of [['deepseek','DeepSeek 官方 Flash'],['qianfan','百度千帆'],['tencent','腾讯云 TokenHub'],['spark','讯飞星火'],['minimax','MiniMax 中国'],['silicon','硅基流动'],['openai','OpenAI'],['gemini','Google Gemini'], ['qwen','阿里云百炼 · Qwen Plus（北京）'],['glm','智谱 · GLM-4.7-Flash']])s.add(new Option(name,id))
    s.onchange=()=>{model.hidden=!['qianfan','tencent','spark','openai','gemini','silicon','minimax'].includes(s.value);model.value=({minimax:'MiniMax-M4',qianfan:'deepseek-v4.1-flash',spark:'generalv3.5'})[s.value]||'';input.value='';input.hidden=s.value==='deepseek';hint.textContent=input.hidden?'使用本机 Windows 凭据。':'独立账户计费。仅作接口适配，未验证你的账户。'}
    d.addEventListener('close',()=>{input.value='';s.value=vendor46;s.onchange()})
    const saveSettings=async()=>{
      if(pending||loading45){hint.textContent='请等本次生成结束。';return}
      const choice=s.value
      if(choice!=='deepseek'&&!await api.key46(choice,input.value.trim(),model.value.trim())){hint.textContent='请检查密钥格式及模型 ID，请填写已开通的模型名。';return}
      vendor46=choice;input.value='';$('config').textContent=s.selectedOptions[0].text.split(' · ')[0]+' · 设置'
      d.close();if(ready())wizard()
    }
    if(window.shell108)$('apply46').onclick=saveSettings
    else{
      const apply=control('应用到通用教程和问答',saveSettings,'primary')
      apply.id='apply46'
      d.replaceChildren(el('h2','选择文字助手'),el('p','通用七步教程和追问使用所选服务。配图识别和点阵专用指导始终使用 DeepSeek，发送前请核对接收方。更换后早先的对话和识图文字可能随预览发送。'),s,model,input,hint,control('取消',()=>d.close()),apply)
    }
    s.onchange()
  })
  if(window.fl48)window.addEventListener('DOMContentLoaded',()=>{
    const openVideoWindow=()=>{
      const noteSlot=inline()
      assistant?.videoNotes(noteSlot)
      const d=el('dialog','','watch48'),note=noteSlot.querySelector('textarea')||el('textarea','')
      d.id='watch48';note.placeholder='提取的字幕与画面说明仅留在这里。关闭前可复制到对应的复刻项目。'
      note.readOnly=true
      d.append(control('关闭',()=>d.close()),el('h2','独立视频学习'))
      document.body.append(d)
      lessonVideo48(d,note,-1,null)
      d.append(assistant?noteSlot:note);d.onclose=()=>d.remove();d.showModal()
    }
    if(assistant)$('videoEntry48').onclick=openVideoWindow
    else{const link=control('视频学习',openVideoWindow);link.id='videoEntry48';$('config').before(link)}
  })
  function lessonVideo48(d,note,id,owner){
    const block=el('section','','board47 media48'),title=el('b','视频教程  /  时间索引')
    const info=el('p','优先读取同选的 SRT、VTT 或内嵌字幕，没有字幕时用本机 Whisper。支持 60 分钟以内的单集。')
    const linkSlot=inline(),textSlot=inline(),hitsSlot=inline(),atSlot=inline()
    assistant?.videoIndex(linkSlot,textSlot,hitsSlot,atSlot)
    const url=linkSlot.querySelector('input')||el('input',''),text=textSlot.querySelector('input')||el('input','')
    const hits=hitsSlot.querySelector('select')||el('select',''),at=atSlot.querySelector('input')||el('input',''),pic=el('img',''),mark=el('p','')
    url.id='bv48';url.placeholder='粘贴 B 站完整链接或 BV 号，可指定 ?p=2'
    let clip,selected,busy=false
    const valid=()=>block.isConnected&&(id===-1||owner===cart&&id===liveId)
    async function invoke(op,arg){
      const r=await api.video48(id,op,arg)
      if(!valid()||r.cancel)return
      if(r.error)throw Error(r.error)
      return r
    }
    const stamp=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+(t%60).toFixed(2).padStart(5,'0')
    const button=(name,fn)=>{
      const b=control(name,async()=>{
        if(busy)return
        busy=true;block.setAttribute('aria-busy','true')
        try{await fn()}catch(e){info.textContent=e.message||'读取失败，请重试。'}
        finally{busy=false;block.removeAttribute('aria-busy')}
      })
      return b
    }
    const timeline=el('div','')
    timeline.hidden=true;text.placeholder='按字幕关键词筛选，或输入你想找的操作';hits.size=5;hits.id='hits48'
    at.type='number';at.min='0';at.step='0.01';at.placeholder='时间（秒）'
    pic.alt='本机视频帧';pic.hidden=true
    function find(query=''){
      hits.replaceChildren()
      const frag=document.createDocumentFragment()
      clip.rows.forEach((r,i)=>{if(!query||r.text.toLowerCase().replace(/烧路|燒錄|烧陆/g,'烧录').includes(query.toLowerCase()))frag.append(new Option(stamp(r.start)+' – '+stamp(r.end)+'  '+r.text,i))})
      hits.append(frag)
      if(hits.options.length)select(Number(hits.options[0].value))
      else{
        selected=null;pic.hidden=true;mark.textContent=''
        info.textContent='无文字匹配。可换关键词，或按时间取帧。'
      }
    }
    function select(i){
      const row=clip.rows[i]
      hits.value=String(i);at.value=((row.start+row.end)/2).toFixed(2)
      mark.textContent=stamp(row.start)+' – '+stamp(row.end)+'  '+row.text
      pic.hidden=true;selected=null
    }
    hits.onchange=()=>select(Number(hits.value));at.oninput=()=>{pic.hidden=true;selected=null}
    async function openVideo(op){
      info.textContent='正在读取并建立时间索引，长视频可能需要几分钟。当前可留在本页。'
      const r=await invoke(op,url.value.trim())
      if(!r){info.textContent='已取消。';return}
      clip={...r.timeline,tag:r.tag};timeline.hidden=false
      info.textContent=clip.source+' · '+stamp(clip.length)+' · '+clip.rows.length+' / '+clip.count+' 段。仅选择的文字或观察才会加入项目。'
      find()
    }
    async function frame(){
      if(!at.value)throw Error('请输入秒数。')
      const when=Number(at.value),r=await invoke('frame',{tag:clip.tag,at:when})
      if(!r||Number(at.value)!==when)return
      selected={...r,when}
      pic.src=r.image;pic.hidden=false
      info.textContent='定位 '+stamp(when)+' · 本机预览，未发送画面。'
    }
    function append(t){
      if(note.value.length+t.length+1>3000)throw Error('补充内容已满，请先精简。')
      note.value=(note.value+'\n'+t).trim();info.textContent=id===-1?'已放入下方摘录。关闭前请复制。':'已放入补充草稿。核对后点「保存并预览更新后的教程」。'
    }
    const picker=button('导入本地视频和字幕',()=>openVideo('open'));liveButton110(picker).id='local48'
    const download=button('下载并建立索引',()=>openVideo('bili'));liveButton110(download).id='download48'
    const ai=button('让 AI 定位画面',async()=>{
      const arg={tag:clip.tag,question:text.value,preview:''}
      const p=await invoke('choose',arg)
      if(!p)return
      const dialog=el('dialog','')
      if(assistant)assistant.confirmation(dialog,{title:'DeepSeek Flash · 只申请取帧位置',description:'将发送下方 '+p.count+' 个片段的文字，按量计费。画面留在本机。',text:p.preview,button:'发送文字',result:'yes'})
      else{
      const view=el('textarea','');view.readOnly=true;view.value=p.preview
      dialog.append(el('h3','DeepSeek Flash · 只申请取帧位置'),el('p','将发送下方 '+p.count+' 个片段的文字，按量计费。画面留在本机。'),view,control('取消',()=>dialog.close()),control('发送文字',()=>dialog.close('yes')))
      }
      document.body.append(dialog);dialog.showModal()
      const yes=await new Promise(resolve=>dialog.onclose=()=>resolve(dialog.returnValue==='yes'))
      dialog.remove();if(!yes||!valid())return
      const r=await invoke('choose',{...arg,preview:p.preview})
      if(r){find();select(r.index);await frame()}
    })
    const check=button('发当前帧给 DeepSeek 解读（计费）',async()=>{
      if(!selected)throw Error('请先预览一帧。')
      const prior=selected,r=await invoke('review',{tag:clip.tag,ticket:prior.ticket})
      if(r&&prior===selected)append('视频 '+stamp(prior.when)+' 画面推测：'+r.observation)
    })
    timeline.append(assistant?textSlot:text,button('筛选',()=>find(text.value.trim())),button('显示全部',()=>find()),ai,assistant?hitsSlot:hits,mark,assistant?atSlot:at,button('按秒预览',frame),pic,button('加入选中字幕',()=>{
      if(!hits.value||clip.source.includes('仅画面'))throw Error('没有可加入的字幕。')
      append('视频字幕 '+mark.textContent)
    }),check)
    if(id!==-1)d.addEventListener('toggle',async()=>{
      if(!d.open||url.value)return
      const r=await invoke('links',null)
      if(r?.links?.length){
        url.value=r.links[0]
        if(assistant)return assistant.videoLinks(linkSlot.querySelector('[data-video-links]'),r.links,v=>url.value=v)
        const links=el('select','')
        r.links.forEach(s=>links.add(new Option(s,s)))
        links.onchange=()=>url.value=links.value
        url.before(links)
      }
    },{once:true})
    if(window.fl49&&id!==-1&&!matrix()){
      const titleSlot=inline()
      assistant?.videoTitle(titleSlot)
      const title49=titleSlot.querySelector('input')||el('input','')
      title49.placeholder='视频标题（缓存缺失时请补充，方便识别改版）'
      title49.maxLength=100
      timeline.append(assistant?titleSlot:title49,button('关联到七步向导 · DeepSeek 官方',async()=>{
        const rev=revision(),url=data.url,tag=clip.tag,title=title49.value.trim()||clip.title||'本地教程'
        const ok=()=>valid()&&tag===clip.tag&&rev===revision()&&url===data.url
        const run=preview=>api.story49(id,tag,'build',{title,preview})
        const a=await run('')
        if(!ok())return
        if(!a.preview)throw Error(a.error)
        const dlg=el('dialog','')
        dlg.style.width='min(700px,85vw)'
        if(assistant)assistant.confirmation(dlg,{title:'发送以下正文和转写到 DeepSeek 官方？',description:'生成和字幕复核共两次请求，按量计费。不会上传视频或截图。确认后替换当前视频章节。',text:a.preview,button:'确认生成',result:'yes',height:'42vh'})
        else{
        const text=el('textarea','')
        text.readOnly=true;text.value=a.preview;text.style.cssText='width:100%;height:42vh'
        dlg.style.width='min(700px,85vw)'
        dlg.append(el('h3','发送以下正文和转写到 DeepSeek 官方？'),el('p','生成和字幕复核共两次请求，按量计费。不会上传视频或截图。确认后替换当前视频章节。'),text,control('取消',()=>dlg.close()),control('确认生成',()=>dlg.close('yes'),'primary'))
        }
        document.body.append(dlg)
        const yes=await new Promise(done=>{dlg.onclose=()=>done(dlg.returnValue==='yes');dlg.showModal()})
        dlg.remove()
        if(!yes||!ok())return
        info.textContent='正在核对项目与视频章节…'
        const r=await run(a.preview)
        if(!ok())return
        if(!r.cards)throw Error(r.error)
        cart.story49={...r,title,rev,url}
        d.open=false;spaceChanged();wizard()
      }))
    }
    if(id!==-1)timeline.append(button('加入相关片段（最多 8 段）',()=>{
      if(clip.source.includes('仅画面'))throw Error('没有可用字幕，请按秒查看画面。')
      if(!text.value.trim())throw Error('先输入要核对的关键词。')
      const parts=clip.rows.filter(r=>r.text.replace(/烧路|燒錄|烧陆/g,'烧录').includes(text.value.trim())).slice(0,8)
      if(!parts.length)throw Error('没有直接匹配，请用筛选或 AI 定位。')
      append(parts.map(r=>'视频字幕 '+stamp(r.start)+' – '+stamp(r.end)+' '+r.text).join('\n'))
    }))
    block.append(title,info,picker,assistant?linkSlot:url,download,el('small','仅下载有权获取的公开教程，不读取登录凭据。保存至 Studio-48 / tutorials。视频与工程请核对后关联。'),timeline)
    d.append(block)
  }
  function materials46(card,id,owner){
    const d=el('details','','kit46'),old=cart.material46||{},items=Object.entries(pictures)
    d.append(el('summary',(window.fl48?'工程、BOM、视频与识图  ·  ':window.fl47?'工程、BOM 与识图  ·  ':'补充资料与识图  ·  ')+items.length+' 张可用配图'+(old.vision?'  ·  已有观察':'')+(old.note?'  ·  已补充':'')))
    const noteSlot=inline(),visionSlot=inline(),gallery=el('div','','photos')
    assistant?.materialFields(noteSlot,visionSlot,gallery,items.map(([id])=>id))
    const note=noteSlot.querySelector('textarea')||el('textarea',''),vision=visionSlot.querySelector('textarea')||el('textarea',''),hint=el('p','补充说明只用于当前板。修改会清除本板旧教程、选配与焊接标记。可写“请核对 FPC1”指定本板位号。')
    note.id='note46';note.placeholder='粘贴作者补充说明、BOM 行或你的试装反馈，勿填个人信息';note.maxLength=3000;note.value=old.note||''
    vision.id='vision46';vision.readOnly=true;vision.value=old.vision||'';vision.placeholder='识图是待核对线索，不能代替原理图或 BOM。'
    const file=noteSlot.querySelector('input')||el('input','');file.type='file';file.accept='.txt,.md,.csv,.tsv'
    file.onchange=async()=>{
      const f=file.files[0];if(!f)return
      if(f.size>64000){hint.textContent='请仅粘贴需要的行，文件过长。';return}
      const s=await f.text()
      if(/[\u0000\ufffd]/.test(s)||note.value.length+s.length+1>3000){hint.textContent='请改用 UTF-8 短文本，或直接粘贴需要的行。';return}
      note.value=(note.value+'\n'+s).trim()
    }
    const boxes=[...gallery.querySelectorAll('input')]
    d.addEventListener('toggle',()=>{if(d.open)for(const im of gallery.querySelectorAll('img[data-id]'))if(!im.hasAttribute('src'))im.src=pictures[im.dataset.id]})
    if(!assistant)for(const [k,src] of items){
      const l=el('label',''),cb=el('input',''),im=el('img','')
      cb.type='checkbox';cb.value=k;im.loading='lazy';im.alt=k;im.dataset.id=k;l.append(cb,k,im);gallery.append(l);boxes.push(cb)
    }
    const read=control('确认将勾选图发给 DeepSeek Flash 识别（计费）',async()=>{
      const ids=boxes.filter(b=>b.checked).map(b=>b.value)
      if(!ids.length){hint.textContent='先勾选允许发送的作者图片。';return}
      liveButton110(read).disabled=true;liveButton110(save).disabled=true;hint.textContent='正在识图，请稍候…'
      try{
        const r=await api.see46(id,ids)
        if(owner!==cart||id!==liveId)return
        if(!r.rows){hint.textContent=r.error;return}
        vision.value=r.rows.join('\n');hint.textContent='返回 '+r.rows.length+' / '+ids.length+' 张观察，核对后保存。本次结果替换旧识图。'
      }catch{hint.textContent='识图失败，保留原记录。'}finally{liveButton110(read).disabled=false;liveButton110(save).disabled=false}
    })
    liveButton110(read).id='read46'
    let evidence=old.evidence||null
    if(window.fl47){
      const area=el('section','','board47'),output=el('div','')
      const display=()=>{
        output.replaceChildren()
        if(!evidence){output.append(el('p','从 PCB 页导出 BOM。标准版按住 Ctrl 同选 PCB JSON 和 BOM CSV。专业版同选一份 .epro2 或 .epcb2 和同版 XLSX / CSV，也可选单板工程 ZIP。重新选择会替换整组。'));return}
        output.append(el('b',evidence.head),el('small','位号交集仅作索引。电气、焊盘尺寸、板版和实物尚未核实。'))
        for(const issue of evidence.issues)output.append(el('p',issue,'gap46'))
        for(const item of evidence.checks)output.append(el('p',item))
        const table=el('details','')
        table.append(el('summary','查看全部表列项与板面'))
        for(const item of evidence.lines)table.append(el('p',item))
        output.append(table)
      }
      const pick=control('选择 PCB 和 BOM',async()=>{
        liveButton110(pick).disabled=liveButton110(save).disabled=true
        try{
          const r=await api.board47(id)
          if(id!==liveId||owner!==cart||r.cancel)return
          if(r.error){hint.textContent=r.error;return}
          evidence=r;display();hint.textContent='已在本机核对。保存后将在预览中加入位号和器件摘要，确认前不会发送。'
        }catch{hint.textContent='文件读取未完成，原记录保留。'}
        finally{liveButton110(pick).disabled=liveButton110(save).disabled=false}
      })
      const live=el('div',''),choices=el('div','')
      const current=()=>owner===cart&&id===liveId&&area.isConnected
      async function connect(op,key='',board=null){
        if(!current()||live.dataset.busy||loading45||pending)return
        live.dataset.busy='1';liveButton110(pick).disabled=liveButton110(save).disabled=true
        choices.replaceChildren(el('p',op==='read'?'正在本机核对原理图、PCB 与 BOM…':'正在检查专业版窗口…'))
        try{
          if(op==='read')choices.replaceChildren(el('p','正在读取工程、物料、真实焊盘与丝印，请保持 PCB 页打开…'))
          const r=await api.eda57(id,op,key,board)
          if(!current())return
          choices.replaceChildren()
          if(r.error){choices.append(el('p',r.error));return}
          if(op==='list'){
            if(!r.items.length)choices.append(el('p','请在桌面专业版打开工程，双击 PCB 看到铜线后重新检测。'))
            for(const s of r.items)choices.append(control(s.title,()=>connect('identify',s.key)))
          }else if(op==='identify'){
            if(r.boards){
              choices.append(el('b',r.title),el('p','未选中 PCB 页。选一张板先核对设计，不含正式 BOM 或铜层。需要完整清单请打开 PCB 后重新检测。'))
              for(const name of r.boards)choices.append(control('读取设计 · '+name,()=>connect('design',r.key,name)))
              return
            }
            choices.append(el('p','当前网页 · '+data.title),el('b',r.title+' / '+r.board),
              el('p','请核对是否为同一版本。只读取当前板，保存后替换旧摘要。'),
              control('确认这块板，读取并预览教程',()=>connect('read',r.key),'primary'))
          }else{
            if(pending||loading45){choices.append(el('p','有其他任务进行中，请稍后重新检测。'));return}
            evidence=r;display()
            hint.textContent='已更新本机摘要。确认预览后才发给模型。'
            liveButton110(save).disabled=false;liveButton110(save).click()
          }
        }catch{choices.replaceChildren(el('p','未能读取，原摘要保留。请重新检测或手动选文件。'))}
        finally{delete live.dataset.busy;liveButton110(pick).disabled=liveButton110(save).disabled=false}
      }
      const scan=control('从已打开的嘉立创 EDA 读取',()=>connect('list'),'primary');liveButton110(scan).id='scan63'
      live.append(scan,control('我不知道如何在本地打开',()=>window.showLocal85()),
        el('small','打开专业版 PCB 页 → 选择窗口 → 核对板名。原工程仅在内存中解析。'),choices)
      area.append(live)
      liveButton110(pick).id='pick47'
      area.append(el('b','工程与物料'),output,pick,control('移除本次工程摘要',()=>{evidence=null;display()}))
      display();d.append(area)
    }
    if(window.fl48)lessonVideo48(d,note,id,owner)
    const save=control('保存并预览更新后的教程',()=>{
      if(owner!==cart||id!==liveId||pending||loading45)return
      const updated={note:note.value.trim(),vision:vision.value.trim(),evidence}
      if(JSON.stringify(updated)!==JSON.stringify(old)){
        if(old.evidence!==evidence&&cart.bank66?.length&&!window.confirm('替换工程会解除其他板件及其单独记录。只补充文字时请保留原工程。继续替换？'))return
        supplement80(cart,updated)
        if(old.evidence!==evidence){
          dispatch110('board',{notes:[notes[0]||''],verified:Math.min(verified,1)})
        }
        spaceChanged();wizard()
      }
      $('make45')?.click()
    },'primary')
    liveButton110(save).id='save46'
    if(cart.lesson45?.scope?.正文图片数)d.append(el('small','正文 '+cart.lesson45.scope.正文图片数+' 个图片位置 · 已获取 '+items.length+' 张去重配图，重复或未加载的图不再计数。'))
    d.append(hint,el('b','补充文字 · 最多 3000 字，支持 UTF-8 文本或表格'),...(assistant?[noteSlot]:[file,note]))
    if(items.length)d.append(gallery,read)
    d.append(assistant?visionSlot:vision,control('清除识图草稿',()=>vision.value=''),save)
    card.append(d)
  }
  function tutorial45(host){
    if(matrix())return
    const p=plan45(),row=p?.steps[pos],id=liveId,owner=cart,rev=revision(),url=data.url
    const card=el('section','','evidenceCard');card.id='lesson45';card.dataset.current56=p?'yes':'no'
    const n=p?.steps.filter(s=>s.ref&&!s.local).length, local=p?.steps.filter(s=>s.local).length
    card.append(el('b',p?'项目预习 · '+n+' 步 AI 引用 · '+local+' 步本机线索 · '+(7-n-local)+' 步待补依据':'为这个项目生成七步预习'))
    if(p?.provider)card.append(el('small',' · '+p.provider))
    if(p?.scope)card.append(el('small',' · '+p.scope['范围']+' '+p.scope['入选字符']+' 字，含 '+p.scope['附件目录或物料行']+' 条附件线索'))
    if(window.fl46&&p){
      const guide=el('nav','','map46')
      guide.setAttribute('aria-label','七步资料完整度')
      p.steps.forEach((s,i)=>{
        const kind=s.local?'线索':!s.ref?'待补':/^[VUC]/.test(s.ref)?'待核':'引用'
        const jump=control((i+1)+' '+['目标','图纸','制板','物料','装配','程序','验收'][i],()=>goStep(i))
        liveButton110(jump).append(el('small',kind));liveButton110(jump).dataset.kind=kind
        if(i===pos)liveButton110(jump).setAttribute('aria-current','step')
        guide.append(jump)
      })
      card.append(guide)
      if(!row.ref&&!row.local)card.append(el('p','请补充'+['作者的功能介绍','对应的 PCB 工程或图纸','板厂参数或同版制板说明','同版 BOM 与额外配件清单','器件方向标注或作者装配说明','是否需要烧录的说明和板号','作者演示中的预期效果'][pos]+'。可先预习下一步，保留当前未确认状态。','gap46'))
    }
    if(window.fl47&&pos>=4&&data.url?.replace(/\/$/,'')==='https://oshwhub.com/littlejerry/ch32v003-simple-3-way-independen'){
      card.append(el('p','作者提醒 · 调试时观察到倒灌迹象。不要同时连接 DC 电源与调试器，先核对供电隔离。','gap46'))
      card.append(el('p',[
        '先断电试装。2510 底座可能被 R7、R8、R9 顶起。改用 XH2.54 时核对外壳固定间隙，留出调试孔。',
        '机壳没有为调试插针预留开口。先比对 WCH_LINK、程序目标和 PCB 版本，完成核对后再考虑合壳。',
        '建立 1、2、3 三行记录，逐个记探头位置、程序通道、风扇位置和观察结果。作者说固件已修正顺序，丝印未更新。'
      ][pos-4]))
    }
    if(window.fl48&&cart.material46?.note&&/视频/.test(cart.material46.note)){
      const video=el('details','')
      video.append(el('summary','已关联的视频摘录 · 仅作参考'),el('p',cart.material46.note))
      card.append(video)
    }
    if(window.fl47&&cart.material46?.evidence){
      const ev=cart.material46.evidence
      card.append(el('p',ev.head))
      if(ev.links57?.length&&[1,3,4].includes(pos)){
        const findSlot=inline()
        assistant?.lookup(findSlot)
        const box=el('details','','board47'),list=el('div',''),find=findSlot.querySelector('input')||el('input','')
        box.open=pos>=3
        find.dataset.locate='yes';find.placeholder='搜索位号、型号或封装'
        box.append(el('summary','从物料追到焊点 · '+ev.links57.length+' 个位置'),assistant?findSlot:find,list)
        const draw=()=>{
          list.replaceChildren()
          const term=find.value.trim().toUpperCase()
          const direct=ev.links57.find(r=>r.ref===term)
          const hits=direct?[direct]:ev.links57.filter(r=>r.label.toUpperCase().includes(term))
          list.append(el('small',hits.length+' 个位置 · 同组数量只计一次。坐标为工程原值，非毫米。'))
          const points=ev.links57.map(r=>r.xy)
          const xs=points.map(p=>p[0]),ys=points.map(p=>p[1])
          const [x0,x1,y0,y1]=[Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)]
          const scale=Math.min(420/(x1-x0||1),240/(y1-y0||1))
          for(const r of hits){
            const line=el('details','')
            line.append(el('summary',r.label),el('p','PCB 原点坐标 '+r.xy.join(' / ')+' · 同名同脚网络 '+r.matched+' 条，未检查全部导通。'),
              el('p',r.issue||'在对应板面查找 '+r.ref+'，对照原理图和封装图核对一脚、极性及安装方向。',r.issue?'gap46':''))
            line.ontoggle=()=>{
              if(line.open&&card.locate59){card.locate59(r.ref);return}
              if(!line.open||line.querySelector('canvas'))return
              const c=el('canvas','');c.width=480;c.height=300;c.style.cssText='max-width:100%;background:#102a37;border-radius:12px'
              const g=c.getContext('2d')
              const back=r.side==='底面'
              for(const part of [...ev.links57,r]){
                const x=240+(back?-1:1)*(part.xy[0]-(x0+x1)/2)*scale,y=150-(part.xy[1]-(y0+y1)/2)*scale
                g.fillStyle=part===r?'#ffc85b':part.side===r.side?'#7eddd3':'#365665'
                g.beginPath();g.arc(x,y,part===r?7:3,0,2*Math.PI);g.fill()
                if(part===r){g.font='bold 15px sans-serif';g.textAlign=x>240?'right':'left';g.fillText(r.ref,x+(x>240?-10:10),y-9)}
              }
              line.append(c,el('small','器件原点示意 · '+r.side+(back?'水平翻转':'')+' · 黄点为选中器件，非焊盘或一脚位置。'))
            }
            list.append(line)
          }
        }
        find.oninput=draw;draw();card.append(box)
        if(ev.view59?.circuit&&!row?.mount59&&[3,4].includes(pos)){
          card.append(el('p','检测到两组共用电源网络的 0 Ω 跳线。不可全部装上，可能短接电源。请核对作者的板位说明并重新生成教程。','gap46'))
        }
        if(pos===3){
          const byGroup=el('details','')
          byGroup.append(el('summary','查看原始单板 BOM · 未扣除选装和留空项，不能直接下单'))
          for(const line of ev.lines)byGroup.append(el('p',line))
          card.append(byGroup)
        }
      }

      if(ev.issues.length){
        const issues=el('details','')
        issues.append(el('summary','核对异常 · '+ev.issues.length+' 项，暂缓相关采购与装配'))
        for(const warning of ev.issues)issues.append(el('p',warning,'gap46'))
        issues.open=pos===3
        card.append(issues)
        if(!issues.open)card.append(el('p',ev.issues[0],'gap46'))
      }
      if(pos>=3)for(const item of ev.checks)card.append(el('p',item,item.includes('倒灌')?'gap46':''))
    }
    if(window.fl46&&pos===6&&row){
      const clue=row.source
      if(/自动回连|蓝牙音频/.test(clue))card.append(el('p','分开记录是否回连、能否播放、按键能否暂停。回连成功但没有声音时，先说明播放设备显示的音频输出目标。'))
      else if(/转速|PWM/.test(clue))card.append(el('p','对照作者曲线，记录同一路的温度、预期档位和实际现象。遇到差异先核对通道编号与丝印更正，别只看一只风扇。'))
      else if(/松开按键/.test(clue))card.append(el('p','把按下、松开、停止分成三个观察点。如果一直不停，先记录灯的变化和等待时间，与作者演示对照。'))
    }
    if(pos===3&&p)card.append(el('p','这里只列器件线索。引脚、信号名和通道号不计入采购数量，逐项数量以同版 BOM 为准。'))
    if(pos===1&&!data.hasBoard&&!cart.material46?.evidence)card.append(el('p','看到「设计图」链接仍缺工程。手动打开 PCB 页，看到铜线和焊盘后，核对板名、版号。'))
    if(pos===5&&files45())card.append(el('p','仅本机 · '+files45()))
    const status=el('p',p?'展开本步依据，核对建议是否适用于所选版本。未引用的步骤由本机提示。':'读取可用的公开正文、附件摘录和物料行。先预览，确认后按量调用 '+aiName()+'。')
    if(row){
      const refs=el('details','')
      refs.append(el('summary',row.local?'本机找到的原文线索':row.ref?'查看本步依据':'这一步缺什么？'),el('p',row.source))
      if(row.local)refs.open=true
      card.append(refs)
    }
    if(row?.constraints?.length){
      const notice=el('section','','notice44')
      notice.append(el('b',[3,4].includes(pos)?'作者有条件装配说明 · 先核对板位，不要把所有位置都算作必装':pos===2?'作者的制板备注':'作者的固件配置要求'))
      for(const note of row.constraints){
        notice.append(el('p',note.ref+' · '+note.quote))
        if(note.uncertain)notice.append(el('small','部分位号有疑点，先查原图。'))
        for(const ref of note.refs||[]){
          notice.append(control('定位 '+ref,()=>{
            if(card.locate59){const panel=card.querySelector('.plan63');if(panel)panel.open=true;card.locate59(ref);card.querySelector('.mount59 svg').scrollIntoView({block:'center'});return}
            const find=card.querySelector('input[data-locate]')
            if(!find)return
            find.closest('details').open=true;find.value=ref;find.oninput()
            const detail=find.nextElementSibling.querySelector('details')
            if(detail){detail.open=true;detail.scrollIntoView({block:'center'})}
          }))
        }
      }
      card.prepend(notice)
    }
    for(const flag of p?.alerts||[])card.append(el('p','原文提醒 · '+flag.ref+' · '+flag.note,'notice44'))
    card.append(status)
    if(window.fl46){
      for(const r of p?.scope?.['压缩包']||[])card.append(el('p',r.status+' · '+r.files+' 项，'+r.read+' 个文件有静态摘录'))
      materials46(card,id,owner)
    }
    const make=control(loading45?'生成中…':p?'重新生成教程':'预览七步教程',async()=>{
      if(loading45||pending)return
      const valid=()=>ready()&&owner===cart&&id===liveId&&rev===revision()&&url===data.url
      loading45=true;liveButton110(make).disabled=true
      let msg='',made=false
      const flow=window.flow66, pulse=flow?.begin('准备七步教程','整理公开摘录和已选资料','本机')
      window.lessonBusy66=true
      try{
        const material={...cart.material46,vendor:vendor46}
        if(vendor46==='deepseek'){
          material.memory82=memory82(cart)
          material.repair82=true
        }
        const a=await api.deep42(id,'general','',material)
        if(!valid())return
        if(!a.preview){msg=a.error;return}
        flow?.mark(pulse,'请检查发送范围','等待确认')
        const d=el('dialog','');d.id='deepPreview';d.style.width='min(680px,85vw)'
        if(assistant)assistant.confirmation(d,{title:'七步预习 · '+aiName(),description:'按量计费。仅发送下方可见的公开摘录、已保存的补充和识图文字及任务说明。'+coverage45(a.preview),text:a.preview,button:'确认发送',result:'send',height:'38vh',
          notice:material.repair82?'沿用本板已核对的器件焦点。若采购或装配建议未通过，最多追加一次纠错请求，仅使用预览内资料和校验反馈。':''})
        else{
        const text=el('textarea','');text.readOnly=true;text.value=a.preview;text.style.height='38vh';text.style.width='100%'
        if(material.repair82)d.append(el('p','沿用本板已核对的器件焦点。若采购或装配建议未通过，最多追加一次纠错请求，仅使用预览内资料和校验反馈。'))
        d.append(el('h3','七步预习 · '+aiName()),el('p','按量计费。仅发送下方可见的公开摘录、已保存的补充和识图文字及任务说明。'+coverage45(a.preview)),text,control('取消',()=>d.close()),control('确认发送',()=>d.close('send'),'primary'))
        }
        document.body.append(d)
        const yes=await new Promise(done=>{d.onclose=()=>done(d.returnValue==='send');d.showModal()})
        d.remove()
        if(!yes||!valid())return
        liveButton110(make).textContent='正在对照原文…'
        flow?.mark(pulse,'请求 '+aiName(),'等待返回')
        const r=await api.deep42(id,'general',a.preview,material)
        if(!valid())return
        if(r.steps?.length!==7){msg=r.error||'无法生成，请重试。';return}
        let retained=0
        const before=cart.lesson45
        if(r.source67&&before?.source67===r.source67&&before.rev===rev&&before.provider===aiName()){
          r.steps.forEach((step,i)=>{
            const prior=before.steps?.[i]
            if(!step.focus80&&step.local&&!step.ref&&prior?.ref&&!prior.local&&
               (step.fallback67||[0,5,6].includes(i)&&step.localRef||step.source==='本机核对 · 缺少直接引文')){
              r.steps[i]={...step,fallback67:false,localRef:undefined,action:prior.action,check:prior.check,ref:prior.ref,source:prior.source,local:false,retained67:true}
              retained++
            }
          })
        }
        made=true
        flow?.mark(pulse,'核对步骤和来源',r.steps.filter(s=>!s.local&&!s.retained67).length+' 步新建议'+(retained?' · 沿用 '+retained+' 步':''))
        cart.lesson45={url,rev,source67:r.source67,retained67:retained,provider:aiName(),steps:r.steps,scope:r.scope,alerts:r.alerts,tokens:r.tokens}
        spaceChanged()
      }catch{msg='生成失败，原有进度已保留。'}
      finally{
        loading45=false;window.lessonBusy66=false
        flow?.end(pulse,made?'本机自查进度保持不变。':msg,!valid()||(!made&&!msg)?'dismiss':made?'ok':'error')
        if(ready()){wizard();window.studio64?.refresh();if(msg&&valid()&&$('lesson45'))$('lesson45').append(el('p',msg))}
      }
    },p?'':'primary')
    liveButton110(make).id='make45';liveButton110(make).disabled=loading45;card.append(make)
    host.append(card)
    if([3,4].includes(pos)&&cart.material46?.evidence?.view59&&(!window.guide63||row?.mount59)){
      const ev=cart.material46.evidence,plan=row?.mount59
      function display59(){
        card.querySelector('.mount59')?.remove()
        const host59=card.querySelector('.plan63')||card
          const locate=mount59(host59,ev,plan,cart.choice59,side=>{
          if(cart!==owner||id!==liveId)return
          cart.choice59={side,digest:ev.fingerprint57}
          spaceChanged();display59()
        },pos)
        card.locate59=locate
      }
      display59()
    }
    if([3,4].includes(pos)&&!row?.mount59)configure60(card,row?.choices60||[],cart.material46?.evidence,cart,()=>{
      invalidate98(cart)
      invalidateProgress110(3)
      resetChecks101(cart)
      spaceChanged()
    },row?.extras61,row?.intent62)
  }
  function apply45(steps){
    const p=plan45()
    if(!p)return
    p.steps.forEach((s,i)=>{
      const old=steps[i]
      if(!old||data.hasBoard&&[1,2,3,4,5].includes(i)||/本机文件|本机导出|标准版设计入口/.test(old.source))return
      if(i===5&&files45()){
        old.action='附件目录已有程序线索。先对照目标芯片、板版与作者的发布说明。'
        old.source=files45();old.check='能说明每个文件是源码还是成品，以及适用的硬件版本。'
        old.missing='未核实版本前不要写入。';return
      }
      if(!s.ref&&!s.local&&i!==5&&!(i===2&&cart.material46?.evidence)&&!/通用|保守/.test(old.source))return
      if(i===5&&/未公开|不开源/.test(old.missing))return
      Object.assign(old,{action:s.action,check:s.check,source:(s.local?'本机原文线索 · ':s.ref?'AI 建议 · ':'')+s.source})
      if(s.ref&&/未取得可核对的项目原句|未找到明确的验收描述/.test(old.missing))old.missing='引文只覆盖本步的一部分，仍需核对同版资料。'
      if(i===5&&!s.ref&&!s.local)old.missing='先确认是否需要自行烧录，尚未核对程序与板版。'
    })
  }
  function mount(host){
    if(pending&&(pending.owner!==cart||pending.scope!==scope()))pending=null
    if(!ready()||!guided)return
    const box=el('section','','bar44');box.id='bar44'
    const copy=el('div','','grow')
    const prev=openIssues().find(n=>n!==pos)
    const hint=!matrix()&&pos===5&&files45()?'已找到附件条目，先看下方本机记录，再核对版本。':!matrix()&&plan45()?plan45().steps[pos].action:tracing()?'显示排查 · '+caseTurn().reply.trace.need:issue(pos)?'这里还有问题需要核对。':(!data.hasBoard&&pos>0?'还没导入板图，先核对作者资料。':asks[pos])
    copy.append(el('b',label()+' · '+names44[pos]),el('small',hint))
    box.append(copy)
    if(prev!==undefined)box.append(control('继续第 '+(prev+1)+' 步排查',()=>choose(prev)))
    if(version()&&[0,6].includes(pos)&&!issue(6)&&!pending){
      const simulate=control('模拟一次排查',()=>{
        if(pending||active||switching)return
        if(dialog.open&&input.value.trim()&&!confirm('将打开第 7 步的模拟草稿，替换当前未发送的内容。继续？'))return
        if(pos!==6)goStep(6)
        open('模拟预习，未接实物。屏幕前两行正常，第 3 至 8 行整行不亮。我能先对照哪一项？')
      })
      liveButton110(simulate).id='simulate44'
      liveButton110(simulate).title='跳到第 7 步并填入一个可修改的问题。不会自动发送或勾选实物进度。'
      box.append(simulate)
    }
    const enter=control(history().length?'继续对话':'问复刻助手',()=>open(),'primary')
    liveButton110(enter).id='open44';box.append(enter)
    tutorial45(host);host.prepend(box)
    if(window.fl49&&!matrix())window.showStory49(host,revision(),el,control,open)
    if(window.mount52&&!matrix())window.mount52(host)
    if(active44())sync()
  }
  return {apply45,mount,open,sync,active:active44,resolve,issue,noteHelp}
})()
