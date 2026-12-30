// Recalculate from the immutable source every time. One physical reference, one state.
function vacant103(value){
 return /^(N\/?C|DNI|DNP|DNF|NO FIT|不装|不焊|不贴|空焊|未装|未焊|无需购买)$/i.test(String(value??'').trim())
}
function ledger61(ev,rows,decisions,confirmed,hold=false,review=new Set()){
  const parts=new Map(ev.links57.map(p=>[p.ref,p])), states=new Map(), owners=new Set()
  const set=(ref,status)=>{
    if(!parts.has(ref))return
    states.set(ref,owners.has(ref)?'待核':status)
    owners.add(ref)
  }
  for(const row of rows){
    if(!['pair','optional'].includes(row.kind))continue
    const pair=row.kind==='pair', opts=pair?row.terms:['保留','省略']
    const key=JSON.stringify([row.quote,opts]), i=opts.indexOf(decisions?.[key])
    const chosen=row.refs[i]
    const valid=i>=0&&(row.countable||row.defaults61?.includes(chosen))&&(!row.confirm61||confirmed?.[key])
    for(const ref of row.refs){
      set(ref,!valid?'待核':(pair?ref===chosen:i===0)?'计入':'留空')
      for(const port of parts.get(ref)?.ports60||[]){
        const name=port.split(' ')[0]
        if(!valid||chosen!==ref)set(name,'待核')
      }
    }
  }
  const listed=new Set(),repeated=new Set()
  for(const group of ev.groups61||[])for(const ref of group.refs){
    if(listed.has(ref))repeated.add(ref)
    listed.add(ref)
  }
  const seen=new Set(),groups=[], totals={'计入':0,'留空':0,'待核':0}
  function append(group){
    const items=[]
    for(const ref of group.refs){
      if(seen.has(ref))continue
      seen.add(ref)
      const p=parts.get(ref)
      let status=states.get(ref)||'计入'
      if(!p||!group.valid||!p.linked||p.issue||!p.label||group.label==='规格待补'||group.reason101||group.hold101)status='待核'
      if(p?.linked&&vacant103(p.value60)&&states.get(ref)!=='待核')status='留空'
      if(hold||review.has(ref)||repeated.has(ref))status='待核'
      totals[status]++
      items.push({ref,status,side:p?.side||'板面未知',reason:repeated.has(ref)?'BOM 位号重复，请查同版原表':hold?'作者提醒原表存疑':review.has(ref)?'正文与表内规格需对照':p?.issue||(!group.valid?'核对原表':status==='待核'?'核实选择与配套关系':'')})
    }
    groups.push({...group,items,count:items.filter(v=>v.status==='计入').length})
  }
  for(const group of ev.groups61||[])append(group)
  const missing=[...parts.keys()].filter(r=>!seen.has(r))
  if(missing.length)append({label:'表内未找到 · 先查同版 BOM',refs:missing,valid:false})
  return {groups,totals}
}

function plan61(groups,totals,head,extras){
  const lines=[head||'单板选配', '仅供核对 · 未核实具体型号、库存或起购量。待核项未计入。']
  for(const g of groups){
    const n=g.items.filter(v=>v.status==='待核').length
    lines.push('#'+(g.group||'补查')+' '+g.label+' · 原表 '+(g.qty??'?')+' · 计入 '+g.count+' · 待核 '+n+' · '+(g.status||'核对原表'))
    if(!g.items.length)lines.push('位号缺失或重复，回查原表')
  }
  const items=groups.flatMap(g=>g.items), stages=[]
  for(const status of ['待核','留空','计入']){
    const subset=items.filter(v=>v.status===status)
    for(const side of new Set(subset.map(v=>v.side))){
      const list=subset.filter(v=>v.side===side)
      stages.push(side+' · '+status+' '+list.length+' 位 · '+list.map(v=>v.ref+(v.reason?'（'+v.reason+'）':'')).join('、'))
    }
  }
  const sum=Object.entries(totals).map(([k,n])=>k+' '+n+' 位').join('　')
  const text=[...lines,sum,'装配核对 · 先排除留空和待核位，再对照丝印逐一确认封装、极性和空间。',...stages]
  if(extras?.length)text.push('表外线索 · 不自动加购',...extras.map(v=>v.name+' · '+v.key))
  return {sum,stages,text:text.join('\n')}
}

function reviewPlan79(ev,rows,cart,intent){
  return ledger61(ev,rows,cart.decisions60,cart.confirm61,!!intent?.warnings?.length,new Set(intent?.notes?.flatMap(n=>n.refs||[])))
}

function sheet61(host,ev,rows,cart,extras,card,intent){
  if(ev?.links57?.length){
    const {groups,totals}=reviewPlan79(ev,rows,cart,intent)
    const sheet=el('section','','sheet61')
    const plan=plan61(groups,totals,ev.head,extras)
    if(intent){
      const add=[...intent.warnings,...intent.notes].map(n=>n.key+' · '+(n.label||'暂停计数')+' · '+n.text)
      if(intent.rows.length)add.push('作者表 · 不叠加',...intent.rows.map(r=>r.key+' · '+r.name+' × '+r.qty+' · '+r.notes.join(' / ')+' · 候选编号 '+r.codes.join('、')))
      plan.text+=[ '',...add].join('\n')
    }
    const warnings=Object.entries(ev.duplicates62||{}).map(([r,n])=>r+' 重号 · '+n+' 个位置未计入合计，需逐个找作者确认。')
    for(const warn of warnings)plan.text+='\n'+warn
    if(globalThis.supply110){
      host.append(sheet)
      supply110.sheet(sheet,{groups,plan,warnings,card})
    }else{
      const assembly=el('details',''),copy=el('button','复制整表和装配核对单')
      assembly.append(el('summary','按板面核对焊接位置 · 含留空与待核'))
      for(const line of plan.stages)assembly.append(el('p',line))
      assembly.append(el('small','计入仅表示预估用量。先核对型号、极性和引脚，再检查连接器及外壳空间。'))
      copy.type='button'
      copy.onclick=async()=>{
        try{await navigator.clipboard.writeText(plan.text);copy.textContent='已复制本次配置'}
        catch{
          if(sheet.querySelector('textarea'))return
          const txt=el('textarea','');txt.value=plan.text;txt.readOnly=true
          sheet.append(txt);txt.select();copy.textContent='请在下方按 Ctrl+C'
        }
      }
      sheet.append(el('strong','单板用量 · 按原表分组'),el('p',plan.sum,'count60'),
        el('small','计入表示按 BOM 试算，未核实型号、库存或起购量。未入表和冲突项单列，表外件另查。'))
      const list=el('div','','list61')
      function draw(filter){
        list.replaceChildren()
        for(const g of groups){
          if(filter&&!g.items.some(v=>v.status===filter)&&!(filter==='待核'&&!g.items.length))continue
          const d=el('details',''),n=g.items.filter(v=>v.status==='待核').length
          d.append(el('summary',(g.group?'#'+g.group+' · ':'')+g.label+'　'+(g.qty??'?')+' → '+g.count+' 件'+(n?'　待核 '+n:'')+(!g.items.length?' · 位号缺失或重复':'')))
          d.append(el('small',g.status||'核对原始表格'))
          for(const v of g.items){
            const s=v.ref+' · '+v.side+' · '+v.status+(v.reason?' · '+v.reason:'')
            const a=el(card.locate59?'button':'p',s)
            if(card.locate59){a.type='button';a.onclick=()=>{card.locate59(v.ref);card.querySelector('.mount59 svg')?.scrollIntoView({block:'center'})}}
            d.append(a)
          }
          list.append(d)
        }
        if(!list.childElementCount)list.append(el('p','这类位置暂无记录。'))
      }
      const filters=el('div','','actions59')
      for(const label of ['全部','计入','留空','待核']){
        const btn=el('button',label);btn.type='button'
        btn.onclick=()=>{for(const b of filters.children)b.setAttribute('aria-pressed',String(b===btn));draw(label==='全部'?'':label)}
        filters.append(btn)
      }
      for(const warn of warnings)sheet.append(el('p',warn,'gap46'))
      sheet.append(copy,assembly,filters,list);host.append(sheet);filters.firstChild.click()
    }
  }
  if(extras?.length){
    const area=el('section','')
    if(globalThis.supply110){
      host.append(area)
      supply110.extras(area,extras)
      return
    }
    area.append(el('strong','作者提到的实物 · 单独核对'),el('small','可能已经随板或套件提供。展开原句，确认是否另购和所需数量，不重复计入。'))
    for(const x of extras){
      const d=el('details','')
      d.append(el('summary',x.name+' · '+x.key),el('p',x.quote));area.append(d)
    }
    host.append(area)
  }
}

// Only restore scoped data for the same named PCB, evidence fingerprint and project revision.
function stockKey89(ev,g){
 return JSON.stringify([key80(ev),g.label,g.qty,[...g.refs].sort()])
}
function key80(ev){
 return ev?.board66&&ev.fingerprint57?JSON.stringify([ev.board66,ev.fingerprint57]):null
}
function memory82(cart){
 const ev=cart.material46?.evidence,mem=cart.agent82
 if(!mem||!key80(ev)||mem.board!==ev.board66||mem.fp!==ev.fingerprint57||
    mem.project!==(cart.revision?.n||0)||mem.extra!==(cart.extraRev44||0))return null
 return mem
}
function revision80(cart){
 const base=cart.extraRev44?(cart.revision?.n||0)+'/'+cart.extraRev44:cart.revision?.n||0
 return cart.rev46?base+'#'+cart.rev46:base
}
function family80(cart,boards){
 return JSON.stringify([cart.revision?.n||0,cart.extraRev44||0,boards.map(key80).sort()])
}
// Physical work belongs to the PCB, while AI advice belongs to a particular
// set of documents. Adding an attachment must not discard a second board's work.
function physicalStamp101(cart,board){
 return JSON.stringify([cart.revision?.n||0,key80(board)])
}
function savedBoard101(cart,board,state,stamp){
 return state&&(state.stamp===stamp||state.partsStamp===physicalStamp101(cart,board))?state:null
}
function lessonFor101(cart,url){
 const lesson=cart.lesson45
 return lesson&&lesson.url===url&&lesson.rev===revision80(cart)&&lesson.steps?.length===7?lesson:null
}
function carryAssembly101(cart){
 const lesson=cart.lesson45
 if(!lesson||lesson.rev!==revision80(cart))return
 const sheet=lesson.steps?.[3]
 if(sheet?.choices60?.length||sheet?.intent62||sheet?.mount59){
   const {choices60,intent62,mount59}=sheet
   cart.assembly101={url:lesson.url,key:key80(cart.material46?.evidence),choices60,intent62,mount59}
 }
}
function assemblyFor101(cart,url){
 const current=lessonFor101(cart,url)?.steps?.[3]
 if(current)return current
 const prior=cart.assembly101
 if(prior?.url===url&&prior?.key===key80(cart.material46?.evidence))return prior
 return null
}
function changeProgram101(cart,url,notes){
 // An attachment changes the program and acceptance evidence, not what
 // the user chose to populate. Keep notes accessible but never pre-confirm.
 const lesson=lessonFor101(cart,url)
 if(notes[5]||notes[6])cart.previousNotes101=notes.slice(5,7)
 cart.rev46=(cart.rev46||0)+1
 delete cart.agent82
 resetChecks101(cart)
 if(lesson)cart.lesson45={...lesson,rev:revision80(cart),source67:null,steps:lesson.steps.map((value,i)=>i<5?value:{
     local:true,source:'本机核对 · 程序资料更新',ref:'',
     action:i===5?'核对新文件的目标板与版本。':'按新程序说明重新核对预期效果。',
     check:'更新程序资料后，请重新记录本次结果。'})}
 invalidate98(cart)
 return notes.slice(0,5)
}
const sourceFields101=['report105','attachments','source','known95','programs101','digest101','linkedPackage101']
function sourceSlice101(files){
 return Object.fromEntries(sourceFields101.filter(k=>files?.[k]!==undefined).map(k=>[k,files[k]]))
}
function useSource101(cart,index){
 const files={...cart.files84}
 for(const k of sourceFields101)delete files[k]
 if(index)Object.assign(files,index)
 if(Object.keys(files).length)cart.files84=files
 else delete cart.files84
}
function resetChecks101(cart,all=false){
 delete cart.flashResult102
 cart.checks88={}
 delete cart.checkCount101
 const key=key80(cart.material46?.evidence)||'project'
 const records={...cart.memory84}
 for(const k of Object.keys(records))if(all||k===key){
   const item={...records[k]}
   delete item['已写入程序'];delete item['已验证']
   records[k]=item
 }
 if(cart.memory84)cart.memory84=records
 if(all&&cart.stages101){
   const states={...cart.stages101}
   for(const k of Object.keys(states))states[k]={...states[k],checks:{},checkCount:undefined,verified:Math.min(states[k].verified||0,1)}
   cart.stages101=states
 }
}
function supplement80(cart,updated){
 const old=cart.material46||{}
 invalidate98(cart)
 carryAssembly101(cart)
 delete cart.lesson45;delete cart.agent82
 if(old.evidence!==updated.evidence){
   for(const k of ['flashResult102','choice59','decisions60','confirm61','stock89','tick66','bank66','boardStates80','stages101','checks88','checkCount101','previousNotes101','quantities101','assembly101'])delete cart[k]
   if(old.evidence)useSource101(cart,null)
 }
 cart.material46=updated
 cart.rev46=(cart.rev46||0)+1
}
function change80(cart,boards,url){
 const old=cart.material46||{},active=old.evidence,from=key80(active),to=key80(boards[0])
 const before=family80(cart,[active,...cart.bank66||[]]),after=family80(cart,boards)
 const previous=[active,...cart.bank66||[]]
 const kept=new Set(boards.filter(b=>previous.some(old=>old&&key80(old)===key80(b)&&
    (old===b||materialKey101(old)===materialKey101(b)))).map(key80))
 const cache={...cart.boardStates80}
 const retained=map=>Object.fromEntries(Object.entries(map||{}).filter(([key])=>kept.has(key)))
 if(cart.stages101)cart.stages101=retained(cart.stages101)
 if(cart.quantities101)cart.quantities101=retained(cart.quantities101)
 for(const key in cache)if(!kept.has(key))delete cache[key]
 invalidate98(cart)
 const fields=['flashResult102','choice59','decisions60','confirm61','stock89','tick66','agent82','previousNotes101','assembly101']
 if(from&&kept.has(from)){
   const lesson=cart.lesson45
   carryAssembly101(cart)
   cache[from]={note:old.note,vision:old.vision,stamp:before,
     partsStamp:physicalStamp101(cart,active),extra:cart.extraRev44||0,source101:sourceSlice101(cart.files84),
     lesson:lesson?.url===url&&lesson.rev===revision80(cart)?lesson:null}
   for(const k of fields)cache[from][k]=cart[k]
 }
 const state=to&&savedBoard101(cart,boards[0],cache[to],after)
 cart.boardStates80=Object.fromEntries(boards.slice(1).map(key80).filter(k=>k&&cache[k]).map(k=>[k,cache[k]]))
 cart.material46={note:state?.note||(!active&&old.note)||'',vision:state?.vision||(!active&&old.vision)||'',evidence:boards[0]}
 cart.bank66=boards.slice(1)
 cart.rev46=(cart.rev46||0)+1
 delete cart.lesson45
 for(const k of fields)delete cart[k]
 if(active)useSource101(cart,state?.source101)
 if(state){
   for(const k of fields)if(state[k]&&k!=='agent82')cart[k]=state[k]
   if(state.stamp===after&&state.agent82)cart.agent82=state.agent82
 }
 if(state&&(state.stamp===after||state.extra===(cart.extraRev44||0))){
   if(state.lesson?.url===url&&state.lesson.steps?.length===7)
     cart.lesson45={...state.lesson,rev:revision80(cart)}
 }
}
function boardList80(cart,boards,url,current){
 if(boards.length<2)return []
 const stamp=family80(cart,boards)
 return boards.map((ev,i)=>{
   const saved=cart.boardStates80?.[key80(ev)]
   const previous=savedBoard101(cart,ev,saved,stamp)
   const lesson=i?(previous?.lesson?.url===url&&(previous.stamp===stamp||previous.extra===(cart.extraRev44||0))?previous.lesson:null):current
   const sheet=lesson?.steps?.[3]
   const plan=ev.groups61?.length&&ev.links57?.length&&!sheet?.mount59
     ?reviewPlan79(ev,sheet?.choices60||[],i?previous||{}:cart,sheet?.intent62):null
   const groups=ev.groups61||[]
   const source=i?{...(previous||{}),material46:{evidence:ev},lesson45:lesson&&{...lesson,rev:0}}:cart
   const checked=parts101(source,url)
   const items=groups.map((g,j)=>{
     const line=checked.groups[j]
     const refs=g.refs.filter(r=>!line.canStock||checked.byRef[r]?.status==='计入')
     return {label:g.label||'未标注型号',count:line.count,reason:line.reason,refs,model:g.model101||''}
   })
   const missing=Object.values(checked.byRef).filter(p=>p.group==null).map(p=>p.ref)
   if(missing.length)items.push({label:'BOM 表外位号',reason:'核对是否装配',refs:missing,count:null})
   if(!items.length)items.push({label:'缺少可核对的 BOM',reason:'请补同版清单',refs:[],count:null})
   const planned=sheet?.choices60?.length||sheet?.intent62
   const total=items.reduce((n,x)=>n+(x.count||0),0)
   const qty=cart.quantities101?.[key80(ev)]
   return {name:ev.board66,groups:groups.length,totals:planned?plan?.totals:null,total,
     items,quantity:Number.isInteger(qty)?qty:i===0?1:0,
     count:groups.length&&groups.every(g=>Number.isSafeInteger(g.qty)&&g.qty>0)?groups.reduce((n,g)=>n+g.qty,0):null,
     lesson:!!sheet,points:ev.links57?.length||0}
 })
}

const milestones84=['已核版','已收到 PCB','已备料','已焊接','已写入程序','已验证']
function branches84(cart){
 const pack=cart.files84||{}
 const all=[cart.material46?.evidence,...(cart.bank66||[])].filter(x=>key80(x))
 const branches=all.map(x=>({board:x.board66,key:key80(x),models:(x.groups61||[]).filter(g=>g.valid&&g.refs?.some(r=>/^U\d+$/.test(r))).map(g=>String(g.label).split(' ')[0])}))
 for(const x of pack.boards||[]){
   if(!branches.some(b=>b.board===x.board))branches.push({board:x.board,key:JSON.stringify([x.board,x.rows]),models:[]})
 }
 if(!branches.length)branches.push({board:'待关联工程',key:'project',models:[]})
 return branches.slice(0,8).map(b=>{
   const entry=cart.memory84?.[b.key]||{}
   return {...b,done:milestones84.filter(v=>entry[v]),note:entry.note||''}
 })
}
function materials84(cart){
 const {boards=[],attachments=[],source=[],manuals=[]}=cart.files84||{}
 return {attachments,source,manuals,schematic:boards.flatMap(b=>b.rows.map(row=>b.board+' · '+row))}
}
function conflict98(cart){
 const ev=cart.material46?.evidence
 if(!ev||!cart.bank66?.length)return ''
 const seen=new Set(cart.bank66.flatMap(e=>(e.groups61||[]).filter(g=>g.valid).flatMap(g=>g.refs)))
 const checked=parts101(cart,cart.lesson45?.url??cart.assembly101?.url)
 const refs=(ev.groups61||[]).filter((g,i)=>g.valid&&!checked.stock[i]).flatMap(g=>g.refs)
  .filter(ref=>seen.has(ref)&&/^[A-Z]{1,8}\d{1,5}$/.test(ref))
 refs.sort((a,b)=>Number(/^(FPC|J|CN|USB)/.test(b))-Number(/^(FPC|J|CN|USB)/.test(a)))
 const rows=progress98(cart,refs.slice(0,12).join(' ')).parts
 return refs.slice(0,12).find(ref=>new Set(rows.filter(r=>r.ref===ref).map(r=>r.model)).size>1)||''
}
function progress98(cart,q,history=[]){
 const ev=cart.material46?.evidence,groups=ev?.groups61||[]
 const checked=parts101(cart,cart.lesson45?.url??cart.assembly101?.url)
 const stock=checked.stock.filter(Boolean).length
 const joints=Object.keys(checked.tick).length
 const failed=Object.values(cart.checks88||{}).filter(x=>x==='异常').length
 const parts=[],boards=[]
 const i=checked.groups.findIndex((g,j)=>g.canStock&&!g.ready&&groups[j]?.refs?.some(r=>checked.byRef[r]?.canTick))
 const pending=groups[i]?.refs?.find(ref=>checked.byRef[ref]?.canTick)
 const inspectNext=pending&&/采购|备料|物料|未勾选|还缺哪些|零件/.test(q)&&!/选配|不需要|先不|选装|功能/.test(q)
 const requested=new Set([q,...history.slice(-1).map(x=>x.q)].flatMap(s=>String(s).toUpperCase().match(/(?<![A-Z0-9])[A-Z]{1,8}\d{1,5}(?![A-Z0-9])/g)||[]))
 if(inspectNext)requested.add(pending)
 for(const e of [ev,...cart.bank66||[]].slice(0,8)){
  if(!key80(e)||e.issues?.length)continue
  if(e.groups61?.length&&e.groups61.every(g=>g.valid))boards.push({board:e.board66,groups:e.groups61.length})
  for(const g of e.groups61||[]){
   if(!g.valid||g.reason101||g.hold101)continue
   for(const ref of g.refs||[]){
    if(!requested.has(ref)||!e.view59?.pads?.[ref]?.length)continue
    if(inspectNext&&ref===pending&&e!==ev&&!String(q).toUpperCase().includes(ref))continue
    const links=e.links57.filter(x=>x.ref===ref)
    if(links.length===1)parts.push({board:e.board66,ref,model:g.model101??g.label.split(' ')[0],side:links[0].side})
   }
  }
 }
 return {stock,joints,failed,parts,boards,stockTotal:checked.stockTotal,tickTotal:checked.tickTotal,
   ...(inspectNext?{pending101:{index:i,ref:pending}}:{})}
}
function invalidate98(cart){
 cart.serial84=(cart.serial84||0)+1
 delete cart.plan83
}
function record84(cart,key,item,value){
 if(!branches84(cart).some(b=>b.key===key)||!(milestones84.includes(item)||item==='note'))return false
 cart.memory84??={}
 const row=cart.memory84[key]??={}
 row[item]=item==='note'?String(value).trim().slice(0,300):!!value
 cart.serial84=(cart.serial84||0)+1
 delete cart.plan83
 return true
}

// Keep quantity, physical location and assembly choice separate. Only a
// unique BOM line tied to this exact board may be checked from the guide.
function materialKey101(ev){
 return JSON.stringify([(ev?.groups61||[]).map(g=>[g.group,g.label,g.qty,g.refs,g.status,g.model101,g.hold101,g.reason101,g.valid]),
  (ev?.links57||[]).map(p=>[p.ref,p.side,p.value60,!!ev?.view59?.pads?.[p.ref]?.length])])
}
function parts101(cart,url){
 const ev=cart.material46?.evidence
 const byRef=Object.create(null),tick=Object.create(null),groups=[],stock=[]
 const result={byRef,tick,groups,stock,stockTotal:0,tickTotal:0,scope:key80(ev)}
 if(!ev)return result
 const rows=ev.groups61||[],links=ev.links57||[]
 const occurrences=new Map(),positions=new Map(),dirs=new Map()
 for(const p of links){
   const ref=p.ref
   positions.set(ref,positions.has(ref)?null:p)
   byRef[ref]={ref,side:p.side,canTick:false,reason:'BOM 未唯一列出这个位号',status:'待核',peers:[]}
 }
 for(const g of rows)for(const ref of g.refs||[])occurrences.set(ref,(occurrences.get(ref)||0)+1)
 const sheet=assemblyFor101(cart,url)
 if(sheet?.choices60?.length||sheet?.intent62){
   const review=reviewPlan79(ev,sheet.choices60||[],cart,sheet.intent62)
   const affected=new Set([...(sheet.choices60||[]),...(sheet.intent62?.notes||[])].flatMap(r=>r.refs||[]))
   for(const g of review.groups)for(const item of g.items){
     if(affected.has(item.ref)||sheet.intent62?.warnings?.length)dirs.set(item.ref,item.status)
   }
 }
 const omit=/(?:^|[\s,;:/(])(?:DNP|DNI|DNF|NO FIT|NOT FITTED|DO NOT (?:POPULATE|FIT|INSTALL))(?:$|[\s,;:/)])|不装|不焊|不贴|空焊|未装|未焊|无需购买/i
 // A normally-closed contact in a switch name (NO/NC) is not a vacant slot.
 const vacant=s=>/^N\/?C$/i.test(String(s??'').trim())
 const modelOf=g=>String(g.model101??(g.label||'').trim().split(/\s+/)[0]).trim()
 for(const [i,g] of rows.entries()){
   const refs=g.refs||[],model=modelOf(g)
   let reason=g.reason101||((ev.inferred103||ev.head?.includes('缺独立 BOM'))?'板图推算，补充独立 BOM 后再确认':'')
   if(!Number.isSafeInteger(g.qty)||g.qty<1||refs.length!==g.qty)reason='数量和位号数不一致，请查原表'
   else if(refs.some(r=>occurrences.get(r)!==1))reason='位号重复，先查同版 BOM'
   else if(refs.some(r=>!positions.get(r)))reason='有位号未在当前 PCB 唯一找到'
   else if(!g.valid||g.hold101||[model,g.label,g.status].some(vacant)||omit.test(g.label+' '+(g.status||'')))reason=reason||'装配状态待核，先看作者装配说明'
   else if(!model||/^(?:规格待补|待核型号|未注明|未知|test[ _-]?point|[?.—-]+|TBD|UNKNOWN|(?:0[2468]|12)\d\d|[CR]0[2468]\d\d)$/i.test(model))reason=reason||'原表未注明型号，请核对同版 BOM'
   else if(!key80(ev))reason='缺少可识别的板件版本'
   const pending=[],included=[]
   for(const ref of refs){
     const p=positions.get(ref)
     const state=dirs.get(ref)||'计入'
     const excluded=state==='留空'||vacant103(p?.value60)||omit.test(p?.value60||'')
     const why=reason||(excluded?'按装配标记留空':state==='待核'?'装配条件待核':'')
     if(!why)included.push(ref)
     else if(!excluded)pending.push(ref)
     if(!p)continue
     const placed=ev.view59?.pads?.[ref]?.length&&['顶面','底面'].includes(p.side)
     const item=byRef[ref]
     Object.assign(item,{group:g.group,index:i,model,canTick:!!(placed&&!why),
       reason:why||(!placed?'焊盘或安装面待核':''),status:why?excluded?'留空':'待核':'计入'})
     if(item.canTick){
       result.tickTotal++
       if(cart.tick66?.[ref]===true)tick[ref]=true
     }
   }
   if(!reason&&pending.length)reason='装配条件待核，暂不合计'
   if(!reason&&!included.length)reason='本组留空，不计入采购'
   const canStock=!reason&&!!included.length
   const stockKey=canStock?stockKey89(ev,{...g,refs:included,qty:included.length}):null
   const ready=canStock&&cart.stock89?.[stockKey]===true
   groups.push({canStock,ready,reason,stockKey,count:canStock?included.length:null})
   stock.push(ready)
   if(canStock)result.stockTotal++
 }
 for(const other of cart.bank66||[]){
  if(!key80(other)||key80(other)===key80(ev))continue
  const map=new Map((other.links57||[]).map(p=>[p.ref,p.side]))
  for(const g of other.groups61||[]){
   if(!g.valid||g.reason101||g.hold101||!modelOf(g))continue
   for(const ref of g.refs||[])if(byRef[ref]&&map.has(ref)){
    byRef[ref].peers.push({board:other.board66,model:modelOf(g),side:map.get(ref),group:g.group})
   }
  }
 }
 return result
}
function setPart101(cart,url,ev,kind,id,on){
 if(!ev||ev!==cart.material46?.evidence||typeof on!=='boolean')return false
 const p=parts101(cart,url)
 let slot,key
 if(kind==='stock'&&Number.isInteger(id)&&p.groups[id]?.canStock){
   slot='stock89';key=p.groups[id].stockKey
 }else if(kind==='tick'&&typeof id==='string'&&p.byRef[id]?.canTick){
   slot='tick66';key=id
 }else return false
 cart[slot]??={}
 if(on)cart[slot][key]=true
 else delete cart[slot][key]
 invalidate98(cart)
 return true
}
