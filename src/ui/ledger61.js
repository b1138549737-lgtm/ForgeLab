// Recalculate from the immutable source every time. One physical reference, one state.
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
      if(!p||!group.valid||!p.linked||p.issue||!p.label||group.label==='规格待补')status='待核'
      if(p?.linked&&/^(NC|DNI|DNP)$/i.test(p.value60)&&states.get(ref)!=='待核')status='留空'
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
    for(const [r,n] of Object.entries(ev.duplicates62||{})){
      const warn=r+' 重号 · '+n+' 个位置未计入合计，需逐个找作者确认。'
      sheet.append(el('p',warn,'gap46'))
      plan.text+='\n'+warn
    }
    sheet.append(copy,assembly,filters,list);host.append(sheet);filters.firstChild.click()
  }
  if(extras?.length){
    const area=el('section','')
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
function supplement80(cart,updated){
 const old=cart.material46||{}
 for(const k of ['choice59','decisions60','confirm61','stock89','tick66','lesson45','agent82'])delete cart[k]
 if(old.evidence!==updated.evidence){
   delete cart.bank66
   delete cart.boardStates80
 }
 cart.material46=updated
 cart.rev46=(cart.rev46||0)+1
}
function change80(cart,boards,url){
 const old=cart.material46||{},active=old.evidence,from=key80(active),to=key80(boards[0])
 const before=family80(cart,[active,...cart.bank66||[]]),after=family80(cart,boards)
 const cache={...cart.boardStates80}
 const fields=['choice59','decisions60','confirm61','stock89','tick66','agent82']
 if(from){
   const lesson=cart.lesson45
   cache[from]={note:old.note,vision:old.vision,stamp:before,
     lesson:lesson?.url===url&&lesson.rev===revision80(cart)?lesson:null}
   for(const k of fields)cache[from][k]=cart[k]
 }
 const state=to&&cache[to]
 cart.boardStates80=Object.fromEntries(boards.slice(1).map(key80).filter(k=>k&&cache[k]).map(k=>[k,cache[k]]))
 cart.material46={note:state?.note||(!active&&old.note)||'',vision:state?.vision||(!active&&old.vision)||'',evidence:boards[0]}
 cart.bank66=boards.slice(1)
 cart.rev46=(cart.rev46||0)+1
 delete cart.lesson45
 for(const k of fields)delete cart[k]
 if(state?.stamp===after){
   for(const k of fields)if(state[k])cart[k]=state[k]
   if(state.lesson?.url===url&&state.lesson.steps?.length===7)
     cart.lesson45={...state.lesson,rev:revision80(cart)}
 }
}
function boardList80(cart,boards,url,current){
 if(boards.length<2)return []
 const stamp=family80(cart,boards)
 return boards.map((ev,i)=>{
   const saved=cart.boardStates80?.[key80(ev)]
   const previous=saved?.stamp===stamp?saved:null
   const lesson=i?(previous?.lesson?.url===url?previous.lesson:null):current
   const sheet=lesson?.steps?.[3]
   const plan=ev.groups61?.length&&ev.links57?.length&&!sheet?.mount59
     ?reviewPlan79(ev,sheet?.choices60||[],i?previous||{}:cart,sheet?.intent62):null
   const groups=ev.groups61||[]
   return {name:ev.board66,groups:groups.length,totals:plan?.totals,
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
 const refs=(ev.groups61||[]).filter(g=>g.valid&&!cart.stock89?.[stockKey89(ev,g)]).flatMap(g=>g.refs)
  .filter(ref=>seen.has(ref)&&/^[A-Z]{1,8}\d{1,5}$/.test(ref))
 refs.sort((a,b)=>Number(/^(FPC|J|CN|USB)/.test(b))-Number(/^(FPC|J|CN|USB)/.test(a)))
 const rows=progress98(cart,refs.slice(0,12).join(' ')).parts
 return refs.slice(0,12).find(ref=>new Set(rows.filter(r=>r.ref===ref).map(r=>r.model)).size>1)||''
}
function progress98(cart,q,history=[]){
 const ev=cart.material46?.evidence,groups=ev?.groups61||[]
 const stock=groups.filter(g=>cart.stock89?.[stockKey89(ev,g)]).length
 const joints=(ev?.links57||[]).filter(x=>cart.tick66?.[x.ref]).length
 const failed=Object.values(cart.checks88||{}).filter(x=>x==='异常').length
 const parts=[],boards=[]
 const requested=new Set([q,...history.slice(-1).map(x=>x.q)].flatMap(s=>String(s).toUpperCase().match(/(?<![A-Z0-9])[A-Z]{1,8}\d{1,5}(?![A-Z0-9])/g)||[]))
 for(const e of [ev,...cart.bank66||[]].slice(0,8)){
  if(!key80(e)||e.issues?.length)continue
  if(e.groups61?.length&&e.groups61.every(g=>g.valid))boards.push({board:e.board66,groups:e.groups61.length})
  for(const g of e.groups61||[]){
   if(!g.valid)continue
   for(const ref of g.refs||[]){
    if(!requested.has(ref)||!e.view59?.pads?.[ref]?.length)continue
    const links=e.links57.filter(x=>x.ref===ref)
    if(links.length===1)parts.push({board:e.board66,ref,model:g.label.split(' ')[0],side:links[0].side})
   }
  }
 }
 return {stock,joints,failed,parts,boards}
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
