// A local view over the current workspace. No score, inferred completion or network.
function proof55(state,tag,linked,cart,step,verified,docs){
 const boards=state.coverage?.boards||[], board=boards.find(b=>b.tag===tag)
 const files=new Set(board?.files||[])
 const rows=tag?state.partialMaterials?.[tag]:null
 const imported=board?.standard?cart.sources?.[board.standard]?.lines:null
 const ev=cart.material46?.evidence, head=ev?.head||'',issues=ev?.issues?.length||0
 const localPCB=!!ev?.links57?.length||/PCB 识别 [1-9]\d* 个位号/.test(head)
 const localBOM=!!ev?.groups61?.length||/BOM [1-9]\d* 组/.test(head)
 const bom=files.has('bom')||rows?.length||imported?.length
 const gerber=files.has('gerber'), pcb=!!linked
 const programs=state.firmware?.packages?.length||0
 const entries=typeof programFiles101==='function'?programFiles101(state,cart):state.firmware?.entries||[]
 const images=entries.filter(e=>/\.(bin|hex|uf2)$/i.test(e.name||'')).length
 const name=ev?.board66||[tag,board?.name||linked?.name].filter(Boolean).join(' · ')||(localPCB?'本机补充工程 · 待确认版号':'尚未关联目标板')
 const items=[
  ['设计图',pcb?'已关联板图，核对版本':localPCB?'已读 PCB 位号，待核版':board?'有设计线索，待核对 PCB':'待补图纸',1],
  ['制板',gerber?'已有 Gerber，待预览':'待核实制板文件',2],
  ['采购',head.includes('缺独立 BOM')?'板图推算，缺独立 BOM':bom?(rows?.length?rows.length+' 组单板 BOM':'已有 BOM')+'，待核实选配':localBOM?'本机 BOM，待核版':'待核对 BOM',3],
  ['程序',images?images+' 个镜像候选，待配版':programs?programs+' 个资料包，待辨认':'先判断是否需要烧录',5]
 ]
 const actions=[
  boards.length>1?'先选择要复刻的板件，确认替代版本和配套板。':'先核对作者项目版本，再确定目标板件。',
  pcb||localPCB?'对照板名、丝印和版本。核对后再检查制板包。':'在专业版打开目标 PCB，再点「补充工程与 BOM」选择窗口。',
  gerber?'打开 Gerber 预览，核对外形、钻孔和版本。':localPCB?'在 EDA 选中目标 PCB，打开快捷打样预览，核对板框和钻孔。':'先找同版 Gerber，缺失时从目标 PCB 导出。暂缓下单。',
  bom||localBOM?'按实际板数核对数量，剔除不贴和选装，另查外壳、线材。':'先补这块板的 BOM，确认位号和规格后再列订单。',
  ev?.links57?.length?'展开物料定位，按位号核对原理图页、板面与封装方向。':pcb?'先在板图核对首个器件的位号、方向和封装。':'缺少可定位板图，先回到工程步骤关联同版 PCB。',
  images?'不要按文件名选固件。逐项核对板版、芯片、地址和作者说明。':'先核实是否需要程序。若需要，向作者索取同版固件或编译说明。',
  '对照作者演示，记录期望、实际现象和失败时的日志。'
 ]
 const next=state.coverage?.hazard?'存在高压线索，暂停实物操作，请专业人员复核。':issues&&[3,4].includes(step)?'有 '+issues+' 项补件疑点。先展开异常，核实后再采购或装配。':actions[step]
 const count=docs.filter(Boolean).length
 return {name,items,next,count,head,issues,localPCB,report:[state.title||'复刻项目',name,'当前查看 · '+route[step][0],'本人确认 '+verified+'/7 · '+(verified<7?'待完成 '+route[verified][0]:'自查结束'),...items.map(([k,v])=>k+' · '+v),...(head?[head,'补件疑点 '+issues+' 项，须确认补件属于当前板版。']:[]),'另有文字记录的步骤 '+count+' 项，内容未导出','下一步 · '+next,'仅反映当前资料，不代表实板验证。'].join('\n')}
}
function mount55(body,btn,open,tools){
 const p=proof55(data,publicTag,linkedBoard,cart,pos,verified,localDocs())
 const card=el('section','','proof55'),head=el('div','','row'),grid=el('div','','grid55')
 head.append(el('b',p.name,'grow'),el('small','手动确认 '+verified+'/7'))
 const report=el('details',''),summary=el('summary','查看与复制复刻记录'),pre=el('pre',p.report)
 const copy=btn('复制文字',async()=>{try{await navigator.clipboard.writeText(p.report);liveButton110(copy).textContent='已复制'}catch{liveButton110(copy).textContent='请选中文字复制'}})
 report.append(summary,pre,copy)
 if(globalThis.commands110)commands110.proof(grid,p.items,i=>{if(pos!==i)goStep(i);else{tools.open=true;(tools.isConnected?tools:body.querySelector('.evidenceCard')||body).scrollIntoView({block:'start'})}})
 else for(const [k,v,i] of p.items){
   const b=btn('',()=>{if(pos!==i)goStep(i);else{tools.open=true;(tools.isConnected?tools:body.querySelector('.evidenceCard')||body).scrollIntoView({block:'start'})}})
   b.append(el('b',k+'  ↗'),el('small',v));grid.append(b)
 }
 const row=el('div','','row')
 row.append(el('strong',p.next,'grow'))
 if(!data.coverage?.hazard){
   if(p.issues&&[3,4].includes(pos)){row.append(btn('查看异常',()=>{const d=card.querySelector('.issues55');d.open=true;d.scrollIntoView({block:'center'})}))}
   else if(pos===1&&!linkedBoard&&!p.localPCB)row.append(btn('打开设计入口',open))
   else if(pos===4&&!linkedBoard&&!p.localPCB)row.append(btn('返回工程',()=>goStep(1)))
   else row.append(btn('查看本步依据',()=>{tools.open=true;(tools.isConnected?tools:body.querySelector('.evidenceCard')||body).scrollIntoView({block:'start'})}))
 }
 card.append(head,grid,row)
 if(p.head)card.append(el('small','补充资料 · '+p.head+'。仅表示已读到，须核对板版。'))
 if(p.issues){
   const d=el('details','','issues55')
   d.append(el('summary','查看 '+p.issues+' 项补件疑点'))
   for(const issue of cart.material46.evidence.issues)d.append(el('p',issue))
   card.append(d)
 }
 card.append(report);body.prepend(card)
}