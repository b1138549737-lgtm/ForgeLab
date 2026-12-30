// Preserve user decisions independently of model phrasing, scoped to the exact cited line.
function configure60(card,rows,ev,cart,changed,extras,intent){
  if(!rows.length&&!ev?.groups61&&!extras?.length&&!intent?.rows.length&&!intent?.notes.length&&!intent?.warnings.length)return
  const box=el('section','','config60'),body=el('div',''),title=el('b',rows.length?'按作者说明选配':'作者资料与装配核对')
  const command=globalThis.commands110?.action||((name,run)=>{const n=el('button',name);n.type='button';n.onclick=run;return n})
  const parts=new Map((ev?.links57||[]).map(p=>[p.ref,p]))
  box.append(title,el('small',intent?.warnings.length?'以下位置全部待核，零计入不等于不装。':parts.size?'仅调整明确关联的选装位号。未核对的物料仍按原表复查。':'先记录偏好。补充当前 PCB 后，再核对位号、数量和板面。'),body)
  box.insertBefore(el('div','','author62'),body)
  author62(box.querySelector('.author62'),intent)
  function render(){
    body.replaceChildren()
    for(const row of rows){
      const item=el('section',''),quote=el('details',''),tools=el('div','','actions59')
      quote.append(el('summary','作者原文 · '+row.key),el('p',row.quote))
      item.append(el('strong',row.title),quote,tools)
      const pair=row.kind==='pair',optional=row.kind==='optional'
      const opts=pair?row.terms:optional?['保留','省略']:row.kind==='alternative'?row.terms:['标记待核']
      const key=JSON.stringify([row.quote,opts])
      const picked=cart.decisions60?.[key]||''
      const choice=opts.indexOf(picked)
      const decide=v=>{if(cart.decisions60?.[key]===v)return;cart.decisions60??={};cart.decisions60[key]=v;changed();render()}
      if(globalThis.commands110)commands110.decisions(tools,opts,picked,decide)
      else for(const v of [...opts,'']){
        const btn=el('button',v||'未决定')
        btn.type='button';btn.dataset.pick60=v
        btn.setAttribute('aria-pressed',String(picked===v))
        btn.onclick=()=>decide(v)
        tools.append(btn)
      }
      if(row.proof)item.append(el('small',row.proof))
      for(const r of row.refs){
        const p=parts.get(r)
        if(p?.issue)item.append(el('p',r+' · '+p.issue,'gap46'))
        if(p?.signal60)item.append(el('small',r+' · '+p.signal60+(p.ports60?.length?' → '+p.ports60.join('、'):'')))
      }
      if(row.terms.includes('NTC 热敏电阻'))item.append(el('small','这里只统计位置。固定电阻与热敏电阻的温度响应不同，温度保护必须另行核实。'))
      if(row.confirm61){
        const coords=row.refs.map(ref=>parts.get(ref))
        if(coords.every(p=>p?.mark61&&p.xy)){
          const sorted=coords.slice().sort((a,b)=>b.xy[1]-a.xy[1])
          const panel=el('div','','rows61')
          panel.append(el('small','顶面行序示意 · 仅画出两条候选支路，不代表焊盘形状'))
          for(const p of sorted){
            const label='「'+p.row61+'」',part=p.ref+' · '+p.value60+' · '+p.signal60
            panel.append(el('p',label+'　│　'+part))
          }
          item.append(panel)
        }
        const confirm=command(cart.confirm61?.[key]?'已核对两行丝印 · 撤销':'我已对照 PCB 确认上述两行对应关系',
          ()=>{cart.confirm61??={};cart.confirm61[key]=!cart.confirm61[key];changed();render()})
        item.append(confirm)
      }
      const valid=(row.countable||row.defaults61?.includes(row.refs[choice]))&&choice>=0&&row.refs.every(r=>parts.has(r))&&(!row.confirm61||cart.confirm61?.[key])
      const use=valid?(pair?[row.refs[choice]]:choice===0?row.refs:[]):[]
      const omit=valid?row.refs.filter(r=>!use.includes(r)):[]
      if(valid){
        item.append(el('p','单板采购 · 仅本选项 '+use.length+' 件　'+(use.join('、')||'暂不计入'),'count60'),
          el('p','焊接 · '+(use.length?'核对 '+use.join('、'):'此项留空')+(omit.length?'　留空 '+omit.join('、'):'')+'。'),
          el('p',use.length?'装配 · 先核对 '+use[0]+' 所在'+parts.get(use[0]).side+'的封装与空间。'+(pair?'两项不可同时安装。':''):'装配 · 核实省略该项不影响其他功能。'))
      }else{
        item.append(el('p',pair?'二选一 · 不可同时装。'+(picked?'已选 '+picked+'，仍需核对实际电路。':'请先选定方案。'):row.quote))
        if(pair||optional)item.append(el('small','未核对的选项不计入试算。先核对同版原理图、BOM 和实际安装条件。'))
      }
      for(const ref of [...row.refs,...row.candidates]){
        const part=parts.get(ref)
        if(!part){item.append(el('small',ref+' · 缺少对应的 PCB 记录'));continue}
        const detail=el('details','')
        const flag=row.candidates.includes(ref)?'型号候选':use.includes(ref)?'本次核对':omit.includes(ref)?'留空':'待核'
        detail.append(el('summary',flag+' · '+ref+' / '+part.side),el('p',part.label))
        if(part.signal60)detail.append(el('p','PCB 网络 · '+part.signal60))
        if(part.ports60?.length)detail.append(el('p','另一端同网接口 · '+part.ports60.join('、')))
        if(part.issue&&!row.refs.includes(ref))detail.append(el('p',part.issue,'gap46'))
        if(part.peers60?.length)detail.append(el('p','同网器件线索 · '+part.peers60.join('、')+'，仅表示同网。'))
        if(card.locate59){
          const locate=command('查看 '+ref+' 在板上的位置',()=>{card.locate59(ref);card.querySelector('.mount59 svg')?.scrollIntoView({block:'center'})})
          detail.append(locate)
        }
        item.append(detail)
      }
      body.append(item)
    }
    sheet61(body,ev,rows,cart,extras,card,intent)
  }
  render();card.prepend(box)
}
function author62(host,intent){
  if(!intent)return
  for(const w of intent.warnings)host.append(el('p','暂停计数 · '+w.key+' · '+w.text,'gap46'))
  if(intent.rows.length){
    const list=el('details','','sheet61')
    list.append(el('summary','作者物料表 · '+intent.rows.length+' 行 · 展开查规格和套件'),
      el('small','作者数量与 EDA 清单分开核对，不能相加。料号命中只表示同编号，不保证替换兼容。'))
    for(const r of intent.rows){
      const d=el('details','')
      d.append(el('summary',r.name+' × '+r.qty+'　'+r.key+(r.groups.length?' · 对照 BOM #'+r.groups.join('、#'):'')))
      for(const note of r.notes)d.append(el('p',note))
      if(r.codes.length)d.append(el('small','作者列出的料号（非累加） · '+r.codes.join('、')))
      list.append(d)
    }
    host.append(list)
  }
  if(intent.notes.length){
    const block=el('section','')
    block.append(el('strong','装配线索 · 依原文顺序核对'),el('small','原文包含作者试错记录。扩展示例不自动加购，接口需逐项核实。'))
    for(const n of intent.notes){
      const d=el('details','')
      d.open=['作者提醒','作者装配','需对照'].includes(n.label)
      d.append(el('summary',n.label+' · '+n.key+(n.ai?' · AI 与规则一致':' · 原文筛选')),el('p',n.text))
      block.append(d)
    }
    host.append(block)
  }
  if(intent.clipped)host.append(el('p','仅展示部分记录，请回原文核对余项。'))
}
