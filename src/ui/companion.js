function manualPanel(host,btn){
 const id=liveId,tag=publicTag,owner=data
 const box=el('details','','net22 manuals24'),results=el('div','')
 box.append(el('summary','先查关键器件 · 看懂工作过程'))
 const valid=()=>box.isConnected&&data===owner&&tag===publicTag&&liveId===id
 const badge=el('small','')
 async function info(clear=false){
  const s=await api.knowledge_stats(clear)
  badge.textContent='本机摘录 '+s.count+' 条 · 数据库 '+s.kb+' KiB。最多 512 条或 2 MiB 摘录，保留最近收录的内容。'
 }
 const remove=btn('清空本机摘录',async()=>{
  if(confirm('清空所有项目共享的手册摘录缓存？内置卡片、工程和进度保留。')){await info(true);results.replaceChildren()}
 })
 const local=btn('仅查本机',()=>search('offline'))
 const lookup=btn('补齐缺失手册',()=>search('search'))
 const refresh=btn('刷新本板',()=>search('refresh'))
 box.ontoggle=()=>{if(box.open){info();if(!results.childNodes.length&&!liveButton110(lookup).disabled)search('offline')}}
 async function search(mode){
  liveButton110(local).disabled=liveButton110(refresh).disabled=liveButton110(remove).disabled=true
  liveButton110(lookup).disabled=true
  try{
   const models=await api.manual_models(id,tag)
   if(!valid())return
   if(!models.length){results.textContent='请先关联同版板图或补含完整型号的 BOM。';return}
   if(mode!=='offline'&&!confirm('允许按以下候选型号及对应立创料号向厂商和立创商城查询？按 P0、P1 顺序最多查询 60 个候选，P2 只查本机，仅缓存命中摘录，不上传工程。\n'+models.join('、')))return
   results.textContent='正在读取厂商 PDF，每份最多前 24 页与末 10 页…'
   const report=await api.manual_search(id,tag,models,mode)
   if(!valid())return
   const docs=report.docs
   const count=docs.filter(x=>x.snippets).length
   results.replaceChildren(el('strong','完整型号命中 '+count+' / '+docs.length+' 个候选型号 · 未覆盖全部 BOM'))
   results.append(el('p','双图信号网 '+report.paths.length+' 条 · 项目级程序摘录 '+report.code.length+' 条 · 固件文件 '+report.binaries+' 个。程序和固件均未核实对应当前板。'))
   if(!report.paths.length)results.append(el('b','当前缺少双图网络。只能解释器件常见用途，无法核对实际连接。'))
   if(report.code.length){
    const drivers=report.code.filter(x=>/\.(begin|init|read[A-Za-z]*)\(/.test(x[1]))
    if(drivers.length)results.append(el('p','源码里找到的调用 · '+drivers.slice(0,6).map(x=>x[1]).join('、')+'。这些是项目线索，不能证明板上程序正在执行。'))
    const d=el('details','')
    d.append(el('summary','查看源码线索 · 未绑定当前板'))
    for(const [label,clue] of report.code)d.append(el('p',label+' · '+clue))
    results.append(d)
   }
   const ranks=['P0 · 优先核对芯片','P1 · 功能件与待分类','P2 · 通用件']
   const groups=ranks.map((label,i)=>{
    const rows=docs.filter(x=>x.priority===i)
    const group=el('details','','sheet23')
    group.open=i===0
    group.append(el('summary',label+'　手册 '+rows.filter(x=>x.snippets).length+' / '+rows.length))
    if(i===2){
     group.append(el('p','通用件优先按 BOM 查规格。以下阻容另列，不计入手册命中率。'))
     for(const r of report.basics||[])group.append(el('p',r.join(' · ')))
    }
    return group
   })
   const answer=el('section',''),ask=btn('请 AI 讲解工作过程',async()=>{
    if(!secret){answer.textContent='请先启用 Go。';return}
    if(!confirm('向 Go 发送以下器件、网络、程序与厂商摘录。仅确认可分享资料后继续。\n'+JSON.stringify(report)))return
    liveButton110(ask).disabled=true;answer.textContent='正在整理…'
    try{
     const items=await api.manual_explain(id,tag,secret,report)
     if(!valid()||!answer.isConnected)return
     answer.replaceChildren()
     if(!items.length)answer.textContent='未返回可核对的解释。'
     if(!items.length)return
     answer.append(el('p','按功能理解 · 顺序仅供阅读，不能当作执行时序或信号方向。'))
     const stages=['准备','采集','处理','反馈','待核']
     const missing=stages.slice(0,4).filter(stage=>!items.some(x=>x.stage===stage))
     if(report.paths.length&&missing.length)answer.append(el('small','本次未解释 · '+missing.join('、')+'。请查其他板件或补同版资料。'))
     for(const stage of stages){
      const selected=items.filter(i=>i.stage===stage)
      if(!selected.length)continue
      const part=el('div','','phase26')
      answer.append(part)
      part.append(el('strong',report.paths.length?stage:'器件的一般用途 · 实际信号路径未核实'))

      for(const item of selected){
      const t=el('div','','sheet23')
      t.append(el('strong',item.ref+' · '+report.parts[item.ref]),el('p',item.text),el('small',item.page?'AI 推测 · 资料第 '+item.page+' 页有相关摘录，不证明本板接法':'AI 推测 · 缺少手册引文'))
      const doc=docs.find(d=>d.refs.includes(item.ref))
      if(item.page&&doc?.snippets){
       const proof=el('details','')
       proof.append(el('summary','核对手册原文'))
       for(const [page,excerpt] of doc.snippets)if(page===item.page)proof.append(el('p',excerpt))
       t.append(proof)
      }
      const nets=report.paths.filter(n=>n.ends.some(e=>e[0]===item.ref))
      if(nets.length)t.append(el('p','同网线索 · '+nets.slice(0,4).map(n=>n.net+' ('+n.ends.map(p=>p.join('.')).join('、')+')').join(' / ')))
      if(item.code_index>=0){
       const clue=report.code[item.code_index]
       t.append(el('p','AI 关联的源码线索 · '+clue.join('　')+'（未确认参与构建）'))
      }
      part.append(t)
      }
     }
    }catch{answer.textContent='讲解请求失败，原始检索结果已保留。'}finally{liveButton110(ask).disabled=false}
   })
   results.append(ask,answer,el('p','分级只决定查资料的顺序，不代表必装或选装。'),...groups)
   for(const d of docs){
    const row=el('details','','sheet23')
    row.append(el('summary',d.model+' · '+d.refs.join('、')+' · '+(d.source||'')+(d.cached?' · 本机复用 ':'')+(d.stamp?' · '+new Date(d.stamp*1000).toLocaleDateString()+' ':'')+(d.stale?'刷新失败，使用旧摘录 ':'')+d.status))
    for(const [page,quote] of d.snippets||[])row.append(el('p','第 '+page+' 页 · '+quote))
    if(d.url)row.append(btn('复制 PDF 地址',async()=>{try{await navigator.clipboard.writeText(d.url)}catch{row.append(el('p',d.url))}}))
    row.append(el('small',d.reason));groups[d.priority].append(row)
   }
  }catch{results.textContent='检索未完成，请重新核对当前板和网络。'}finally{liveButton110(local).disabled=liveButton110(refresh).disabled=liveButton110(lookup).disabled=liveButton110(remove).disabled=false;info()}
 }
 box.append(el('p','首次可先看下方内置手册卡。联网只补缺项，已查资料可离线复用。'),badge,el('div',''),lookup,local,refresh,remove,results);host.append(box)
}

function sheetPanel(host,btn){
 const id=liveId,owner=data,tag=publicTag
 const root=el('details','','net22 sheets23')
 root.append(el('summary','查手册 · 为什么这样连接？'))
 host.append(root)
 let ready=false
 root.ontoggle=async()=>{
  if(!root.open||ready)return
  ready=true
  const valid=()=>root.isConnected&&liveId===id&&owner===data&&publicTag===tag
  let cards=[]
  try{cards=await api.sheet_cards(id,tag)}catch{}
  if(!valid())return
  if(!cards.length){root.append(el('p','未匹配已核对的完整型号，先补同版 BOM 和厂商订货号。'));return}
  root.append(el('p','匹配 '+cards.length+' 个位号 · 只覆盖已核对的型号。手册说明器件能力，实际功能还要核对固件。'))
  for(const [i,c] of cards.entries()){
   const box=el('section','','sheet23')
   const link=btn('复制来源链接',async()=>{try{await navigator.clipboard.writeText(c.url);liveButton110(link).textContent='已复制'}catch{liveButton110(link).textContent=c.url}})
   box.append(el('strong',c.ref+'　'+c.model),el('p',c.description),el('small',c.title),link)
   for(const f of c.facts)box.append(el('p',f))
   if(!c.facts.length)box.append(el('p','无可核对的引脚路径。请补原理图网表和 PCB。'))
   box.append(el('p','程序证据 · '+c.source))
   const result=el('p','')
   const ask=btn('用新手能懂的话解释',async()=>{
    if(!secret){result.textContent='请先启用 Go。';return}
    if(!confirm('向 Go 发送本板以下手册和公开证据摘要，不含文件或照片。\n'+JSON.stringify(cards.map(({url,...x})=>x))))return
    liveButton110(ask).disabled=true;result.textContent='正在核对…'
    let a='',timer
    try{a=await Promise.race([api.sheet_tutor(id,tag,secret,cards,i),new Promise(resolve=>{timer=setTimeout(()=>resolve(''),45000)})])}catch{}finally{clearTimeout(timer)}
    if(!valid())return
    liveButton110(ask).disabled=false
    result.textContent=a?'AI 解释 · '+a:'未获得能核对的解释，请保留上面的手册与图纸依据。'
   })
   liveButton110(ask).disabled=c.conflict
   box.append(ask,result)
   root.append(box)
  }
 }
}

const functionCache=new WeakMap()
function topologyPanel(host,btn){
 const id=liveId,tag=publicTag,owner=data
 const panel=el('details','','net22')
 panel.append(el('summary','电路导览 · 看信号走到哪里'))
 host.append(panel)
 let loaded=false
 panel.ontoggle=async()=>{
  if(loaded||!panel.open)return
  loaded=true
  const valid=()=>panel.isConnected&&owner===data&&tag===publicTag&&id===liveId
  let report
  try{report=await api.topology(id,tag)}catch{}
  if(!valid())return
  if(!report?.preview){panel.append(el('p','未取得唯一对应的板卡和型号清单，请先补同版资料。'));return}
  const {local,preview}=report
  const network110=el('span','');network110.style.display='contents'
  if(globalThis.commands110)commands110.network(network110,local)
  const select=network110.querySelector('select')||el('select',''),graph=el('div',''),feedback=el('div','','feedback22'),reply=el('p','')
  if(!globalThis.commands110){
  select.setAttribute('aria-label','选择网络')
  select.append(new Option('整板概览 · '+local.length+' 条可对照网络','-1'))
  local.forEach((r,i)=>select.append(new Option(r.net+' · '+(r.hints.join(' / ')||r.ends.length+' 个端点'),i)))
  }
  const explain=btn('请 AI 讲解',async()=>{
   if(!secret){reply.textContent='请先启用 Go。';return}
   if(!confirm('发送以下公开型号、网络端点摘要和选中反馈给 Go，不含坐标或工程文件。\n'+state+'\n'+JSON.stringify(preview)))return
   const turn=++seq
   liveButton110(explain).disabled=true;reply.textContent='正在对照证据…'
   let answer=''
   let timeout
   try{
    answer=await Promise.race([api.topology_help(id,tag,secret,preview,Number(select.value),state),new Promise(resolve=>{timeout=setTimeout(()=>resolve(null),45000)})])
   }catch{}finally{clearTimeout(timeout)}
   if(!valid()||turn!==seq)return
   liveButton110(explain).disabled=false
   reply.textContent=answer===null?'等待超过 45 秒，已停止等待。先按本地证据核对。':answer?'AI 推测 · '+answer:'本次讲解未通过核对或请求未完成，请先看本地端点。'
  })
  panel.append(globalThis.commands110?network110:select,graph,feedback,explain,reply)
  let seq=0,state='讲解本板'
  function clear(){seq++;liveButton110(explain).disabled=false;reply.textContent=''}
  function draw(){
   clear();state='讲解本板';graph.replaceChildren();feedback.replaceChildren()
   const row=local[Number(select.value)]
   if(!row){
    graph.append(el('p',local.length?'仅显示两份图纸都出现的信号端点。选一条网络查看关联焊盘。':'缺少可对照网络。请补同版原理图网表和可编辑 PCB。附件只能推测器件用途。'))
    if(!local.length){
     graph.append(el('p','下一步 · 在原页设计图另存可编辑工程，导出同一版原理图网表。仅有 Gerber 无法确认器件之间的信号关系。'))
     const refs=el('details','')
     refs.append(el('summary','查看附件中已识别的型号'))
     for(const [ref,model] of Object.entries(preview.parts))refs.append(el('p',ref+' · '+model))
     graph.append(refs)
    }
    const choices=el('div','','wActions')
    local.forEach((x,i)=>{if(x.hints.length&&choices.childElementCount<6)choices.append(btn(x.net,()=>{select.value=i;draw()}))})
    graph.append(choices);return
   }
   const path=el('div','','bus22')
   const trace=()=>{window.pathReview={owner:data,tag:publicTag,checks:JSON.stringify(window.pcbChecks?.())};window.focusFunction(row.net,[...new Set(row.ends.map(e=>e[0]))],'虚线只表示同网关系，不是实际铜线或信号方向。',row.ends)}
   for(const [ref,pad] of row.ends){
    const branch=row.branches.find(x=>x[0]===ref)
    path.append(el('span',ref+' · '+pad+(branch?'　另一端接'+branch[1]:'') ))
   }
   graph.append(el('strong',row.hints.join(' / ')||'同网连接'),path,el('p','端点并列显示，不能据此判断信号方向。'),btn('高亮本网络焊盘',trace))
   const choices=['现象与预期不符','型号与方向一致','发现型号或方向差异','无法辨认','外观一致但现象仍异常']
   const hints=['先对照作者演示确定异常表现，断电后核对这些位号的型号与方向。','接着对照板图检查各端点附近有无可见焊点差异。','暂停操作。记录不一致的位号与版本，向作者核对 BOM，勿上电。','先补清晰的位号照片或同版装配图，不要猜方向。','保留现有日志和固件版本，核对作者的软件配置。外观一致不能证明电路正常。']
   function stage(i){
    clear();state=i<0?'讲解本板':choices[i];feedback.replaceChildren(el('b',i<0?'遇到问题？':state))
    if(i>=0)feedback.append(el('p',hints[i]))
    for(const n of (i<0?[0]:i===0?[1,2,3]:i===1?[4,2,3]:[]))feedback.append(btn(choices[n],()=>stage(n)))
    if(i>=0)feedback.append(btn('重新排查',()=>stage(-1)))
    explain.hidden=i===2||i===3
   }
   stage(-1)
  }
  select.onchange=()=>{explain.hidden=false;draw()}
  draw()
 }
}

function functionPanel(host,btn,board){
 const id=data.id,owner=data,tag=publicTag
 if(!liveId||active)return
 const panel=el('section','','map21'),controls=el('div','','wActions'),body=el('div','')
 panel.append(el('strong','按功能看电路'),el('p','AI 推测核心器件 · 仅高亮本板可定位的焊盘。未列出的元件仍可能参与功能。'),controls,body)
 host.append(panel)
 const valid=()=>panel.isConnected&&owner===data&&id===liveId&&tag===publicTag
 const run=btn('分析本板功能',async()=>{
  liveButton110(run).disabled=true
  try{
   const input=await api.function_input(id,tag)
   if(!valid())return
   if(!input?.parts){body.textContent='缺少唯一对应的器件清单。请补同版工程 BOM 或带型号、位号的附件。';return}
   if(!secret){body.textContent='请先设置 Go 密钥。';return}
   if(!confirm('将以下位号、型号和简化信号关系发送到 Go。请确认均为可分享资料。\n'+JSON.stringify(input)))return
   body.textContent='正在按型号和信号关系分组…'
   const groups=await api.function_roles(id,tag,secret,input)
   if(!valid())return
   if(!groups?.length){body.textContent='暂未得到可核对的功能分组，请重试或按位号查看。';return}
   if(!functionCache.has(owner))functionCache.set(owner,new Map())
   const record={groups,input}
   functionCache.get(owner).set(tag,record);show(record)
  }catch{body.textContent='分析未完成，原清单已保留。'}finally{liveButton110(run).disabled=false}
 })
 controls.append(run);manualPanel(panel,btn);sheetPanel(panel,btn);topologyPanel(panel,btn)
 function show({groups,input}){
  liveButton110(run).textContent='重新分析'
  const tabs=el('div','','wActions'),view=el('div','')
  const locate=board&&input.source==='工程'
  body.replaceChildren(el('small',locate?'选择功能打开 PCB · 青色为同组，黄色为当前器件':'只有物料线索。请先从原页设计图另存可编辑 PCB，再在第 2 步关联。'),tabs,view)
  function select(g,open){
   const refs=locate?g.refs.filter(r=>board.points.filter(p=>p.ref===r&&p.pads?.length).length===1):[]
   const lines=input.edges.filter(([a,b])=>g.refs.includes(a)||g.refs.includes(b))
   view.replaceChildren(el('strong','AI 推测 · '+g.name),el('p',g.lesson))
   for(const ref of g.refs)view.append(el('div',ref+'　'+input.parts[ref]+(refs.includes(ref)?'':' · 未定位')))
   if(lines.length){
    const d=el('details','')
    d.append(el('summary','查看关联端点 · 同网不代表同功能'))
    for(const [a,b,k] of lines)d.append(el('p',a+' ↔ '+b+' · '+k))
    view.append(d)
   }
   if(refs.length)view.append(btn('在板图上查看',()=>window.focusFunction(g.name,refs,g.lesson)))
   const trace=el('div','','trace21')
   view.append(trace)
   const steps=['对照作者演示确认「'+g.name+'」的预期表现与当前版次。','断电后按位号核对器件型号、方向与周围可见焊点。'+g.lesson,lines.length?'对照原理图逐对核实 '+lines.slice(0,3).map(([a,b])=>a+' ↔ '+b).join('、')+'，不要根据同网推断故障。':'缺少已核实的关联路径。请向作者索取同版网表和 PCB。']
   function check(i){
    trace.replaceChildren(el('b','排查 '+(i+1)+' / 3'),el('p',steps[i]))
    trace.append(btn('发现差异或不确定',()=>{trace.replaceChildren(el('p','停在这里，不要上电或写入。记录 '+g.refs.join('、')+' 的实际型号与现象，对照同版设计图向作者确认。'),btn('返回核对',()=>check(i)),btn('补资料',()=>$('plus').click()))}))
    if(i<2&&(i===0||lines.length))trace.append(btn('已核对，继续',()=>check(i+1)))
    else trace.append(el('small',!lines.length?'缺少可核实的网络路径，请补原理图网表及 PCB。':'仍不明确时保留照片和日志，不据此判定故障或完成。'))
   }
   trace.append(btn('这个功能异常，开始排查',()=>check(0)))
   if(open&&refs.length&&valid())window.focusFunction(g.name,refs,g.lesson)
  }
  const cases={'屏幕无画面':['显示','接口','主控'],'读数异常':['传感','主控'],'按键没反应':['按键','开关','主控'],'没有声音':['声音','接口'],'灯光异常':['灯光','主控'],'无法启动':['电源','主控','时钟'],'无线异常':['无线','主控']}
  const symptoms110=el('span','');symptoms110.style.display='contents'
  if(globalThis.commands110)commands110.symptom(symptoms110,Object.keys(cases))
  const symptom=symptoms110.querySelector('select')||el('select','')
  if(!globalThis.commands110){
    symptom.setAttribute('aria-label','按现象查找功能')
    symptom.append(new Option('遇到问题？选择现象',''))
    for(const name in cases)symptom.append(new Option(name,name))
  }
  const tip=el('p','')
  body.insertBefore(globalThis.commands110?symptoms110:symptom,tabs);body.insertBefore(tip,tabs)
  symptom.onchange=()=>{
   const names=cases[symptom.value]||[],matched=names.map(n=>groups.find(g=>g.name===n)).filter(Boolean)
   tip.textContent=matched.length?'排查顺序建议 · '+matched.map(g=>g.name).join(' → ')+'。仅供定位，不能据此认定损坏。':'未找到对应功能，先补同版资料。'
   if(matched.length&&matched[0].name===names[0]||matched.length&&symptom.value==="按键没反应"&&matched[0].name==="开关"){
    select(matched[0],false);view.querySelector('.trace21 button').click()
    if(matched[0].name!==names[0])tip.textContent+=' 首选功能尚未识别，目前仅列相关候选。'
   }else{
    tip.textContent='未找到该现象的直接对应功能，请先补同版图纸或查看其他分组。'
    view.replaceChildren()
   }
  }
  for(const g of groups)tabs.append(btn(g.name+' · '+g.refs.length,()=>select(g,true)))
  select(groups[0],false)
 }
 const saved=functionCache.get(owner)?.get(tag)
 if(saved)show(saved)
}

function nextMove(step,board,missing){
 const fw=data.firmware?.entries||[]
 if(verified===7)return '已完成自查。把实际效果和预期对照，记录仍未解决的问题。'
 const partial=!board&&data.coverage?.boards?.find(b=>b.tag===publicTag&&b.positions&&b.files?.includes('bom'))
 if(partial&&step===1)return '核对已导出的板名、BOM 和坐标。焊接前仍需补读焊盘图。'
 if(partial&&step===2&&!missing)return '打开已取得的 Gerber，核实板框、钻孔与层数。暂不下单。'
 if(!board&&step===1&&data.coverage?.boards?.some(b=>b.standard))return '在标准版打开主 PCB，导出源文件 JSON 或 BOM 表，再用下方导入按钮复核。制板 ZIP 需单独导出。'
 if(!board&&step===2)return '先取得同版制板 ZIP 和板图。仅有物料表不能打样。'
 if(!board&&step===4)return '缺少板图。先对照作者装配照片确认正反面，暂不焊接。'
 if(step===1&&!board)return '先补板图。回原页「设计图」打开目标 PCB，另存本地并在专业版选中 PCB 页，再回第 2 步读取。附件 BOM 或 Gerber 不能代替板图。'
 if(step===2&&missing)return '先回第 3 步补同一版 Gerber。检查作者附件的板名和版本，或从选中的 PCB 重新导出。'
 return ['对照作者成品图，认准目标版本。'+(data.coverage?.boards?.length>1?'有多块板，先区分配套板和替代版本。':'找不到版本时先看作者更新记录。'),
 '核对板名与关键位号。选中下方器件，比较原理图和 PCB 的同名网络。',
 '打开板厂预览核对外形、孔位和层数，先不提交订单。',
 '按目标板数量核对用料。先查清待核和选装项，再扣除库存。',
 '先按板面与位号逐项核对方向，未核对的位置留空。',
 fw.length?'对照作者发布说明，核实每个文件的用途、主控和板版，暂不写入。':'缺配套固件。查原页附件及源码仓库 Releases，向作者索取对应板版的构建说明和文件清单。',
 '对照作者演示，记录一项实际表现与预期的差异。没有实测就保留未测试。'][step]
}
function attachNavigator(card,step,board,missing,btn){
 const box=el('section','','navigator20'),move=nextMove(step,board,missing)
 const current=Math.min(verified,6),target=step,id=data.id,tag=publicTag
 box.append(el('strong',verified===7?'已完成自查':(step>verified?'预习 · ':step<verified?'复查 · ':'现在做 · ')+(target+1)+' / 7　'+route[target][0]),el('p',move))
 const hint=cart.revision?null:data.kit?.guide?.[target+1]
 if(hint&&!(target===1&&/Gerber|制板包/i.test(hint.action))&&verified<7&&(board||!verified)&&!(verified>=2&&missing)){
  const proof=el('details','')
  proof.append(el('summary','AI 建议 · '+hint.action),el('p',hint.ref+' · '+hint.quote))
  box.append(proof)
 }
 if(current!==step)box.append(btn('回到当前进度',()=>goStep(current)))
 if(!board&&step>0)box.append(btn('打开项目原页',()=>$('portal').click()))
 card.prepend(box)
 if(secret&&liveId&&verified<7)box.append(btn('请 AI 解释这一步',()=>{

  dispatch110('section',route[target][5]);$('ask').click()
  $('question').value=(step>verified?'只预习，不执行操作。':'')+'已确认 '+verified+' 步。现在要'+route[target][0]+'。'+(board?'已有焊盘图，请核对版本，':data.coverage?.boards?.some(b=>b.tag===publicTag&&b.positions)?'已有工程导出坐标，缺焊盘图，':'尚未关联 PCB，')+(target===5&&!data.firmware?.entries?.length?'缺少明确固件，':'')+'根据作者资料，现在先核对哪一项？缺什么，去哪里找？'
 }))
 if(!board||!liveId||![0,1,3,4].includes(step))return
 const panel=el('details','','net20')
 panel.open=step===1
 panel.append(el('summary','看懂电路 · 对照原理图与 PCB'))
 box.append(panel)
 const load=async()=>{
  if(panel.dataset.loaded)return
  panel.dataset.loaded='1'
  let items=[]
  try{items=await api.circuit_map(id,tag)}catch{}
  if(!panel.isConnected||id!==data.id||publicTag!==tag)return
  if(!items?.length){panel.append(el('p','未找到同版器件。请补对应 BOM、原理图网表和 PCB。'));return}
  const parts110=el('span','');parts110.style.display='contents'
  if(globalThis.commands110)commands110.part(parts110,items)
  const select=parts110.querySelector('select')||el('select',''),view=el('div','')
  select.setAttribute('aria-label','选择器件位号')
  if(!globalThis.commands110)for(const x of items)select.append(new Option(x.tag+' · '+x.ref+'　'+x.model,x.ref))
  panel.append(globalThis.commands110?parts110:select,view)
  select.onchange=()=>{
   const x=items[select.selectedIndex]
   view.replaceChildren(el('p','本地判断 · '+x.role))
   if(x.conflicts.length)view.append(el('p','名称待核的脚号 · '+x.conflicts.join('、')))
   if(x.lines.length)view.append(el('small','两份图纸都出现的同网端点，非接线指令'))
   for(const line of x.lines)view.append(el('code',line))
   if(secret&&/^[a-zA-Z0-9._+-]{2,45}$/.test(x.model)&&!x.conflicts.length)view.append(btn('问 AI 这个型号的用途',()=>{
    dispatch110('section',route[step][5]);$('ask').click()
    $('question').value='我已确认 '+verified+' 步，正在看 '+x.model+'。'+(x.lines.length?'本机已核对同网端点。'+(x.role.includes('I²C')?'信号名提示可能为 I²C。':'')+'':'未核对连接。')+'它可能负责什么功能？作者提供了什么依据？下一步看哪里？'
   }))
  }
  select.onchange()
 }
 panel.ontoggle=()=>{if(panel.open)load()}
 if(panel.open)queueMicrotask(load)
}

let chatBusy=false,chatScope=''
function conversation(){
 return (cart.revision?'v'+cart.revision.n+'-':'')+(guided?'step'+pos:'group'+stage)
}
function syncChat(){
 if(window.coach44?.active())return window.coach44.sync()
 const dialog=$('qa')
 if(!dialog.open)return
 if(!data.groups||active){dialog.close();return}
 const scope=JSON.stringify([data.id,conversation()])
 if(chatScope!==scope){$('question').value='';chatScope=scope}
 const name=guided?route[pos][0]:names[stage]
 $('qatitle').textContent=name+' · AI 陪伴'
 const messages=$('qaout')
 messages.replaceChildren()
 const h=guided&&data.kit?.guide?.[pos+1]
 const evidence=$('qaEvidence')
 evidence.replaceChildren()
 if(stage===3)for(const f of (data.firmware?.entries||[]).slice(0,3))evidence.append(el('div',f.name+' · '+f.status))
 if(h)evidence.append(el('div',h.ref+' · '+h.quote))
 evidence.hidden=!evidence.childElementCount
 const turns=cart.chat?.[conversation()]||[]
 messages.append(el('div',h?.action||'可以问我下一步、缺少的资料，或刚遇到的问题。','reply'))
 for(const t of turns){
  messages.append(el('div',t.q,'mine'),el('div',t.a,'reply'))
 }
 if(chatBusy)messages.append(el('small','正在核对项目资料…'))
 messages.scrollTop=messages.scrollHeight
 $('sendq').disabled=chatBusy
 $('question').placeholder='关于「'+name+'」继续问…'
}
$('ask').onclick=()=>{
 if(!secret||window.coach44?.active())return window.coach44?.open()
 if(active||!secret||liveId!==data.id||stage>4){$('msg').textContent='请启用 Go，等项目分析完成再提问。';return}
 if(!$('qa').open)$('qa').show()
 document.body.classList.add('chatOpen')
 $('question').value=''
 syncChat()
 $('question').focus()
}
$('qa').onclose=()=>document.body.classList.remove('chatOpen')
$('question').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&!e.shiftKey){e.preventDefault();$('sendq').click()}}
$('sendq').onclick=async()=>{
 const id=data.id,owner=cart,key=conversation(),q=$('question').value.trim()
 if(/oc_sk_|https?:\/\/|[a-z]:\\/i.test(q)){alert('请去掉密钥、链接和本机路径。');return}
 if(!q||chatBusy||stage>4||active||id!==liveId)return
 const turns=cart.chat?.[key]||[]
 const prev=turns.filter(t=>t.a.includes('出处 ')).slice(-2)
 const history=prev.map(t=>[t.q,t.a])
 const phase=guided?pos+1:0
 const index=names[stage]
 chatBusy=true;$('question').value=''
 const turn={q,a:''}
 owner.chat??={}
 
 syncChat();$('qaout').append(el('div',q,'mine'))
 try{
  const a=await api.question(id,secret,index,q,history,phase,cart.revision?.approved?cart.revision.n:null)
  if(data.id!==id||cart!==owner)return
  if(a.startsWith('请只填写')){owner.chat[key]=turns;$('question').value='';$('msg').textContent=a;alert(a);return}
  turn.a=a;owner.chat[key]=[...turns.slice(-11),turn]
 }catch{if(cart===owner&&data.id===id){turn.a='请求未完成，原清单没有改变。请稍后再试。';owner.chat[key]=[...turns.slice(-11),turn]}}
 finally{chatBusy=false;syncChat();if(data.id===id&&owner===cart)spaceChanged()}
}

for(const button of document.querySelectorAll('#qa .prompts button'))button.onclick=()=>{$('question').value=button.textContent;$('question').focus()}
$('clearChat').onclick=()=>{if(!chatBusy&&cart.chat&&confirm('清空当前步骤的本机对话？')){delete cart.chat[conversation()];syncChat();spaceChanged()}}
