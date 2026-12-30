let espTicket='',espBlocked=false,espRunning=false
function resetPlan(board=true){
 espTicket='';$('espConsent').checked=false;$('espConsent').disabled=true;$('espWrite').disabled=true
 $('espPlan').textContent=''
 if(board){for(const n of ['espBackup','espUpdate','espRestore'])$(n).disabled=true;$('espObserve').disabled=true;$('espBoard').textContent='';$('espMismatch').hidden=true;espBlocked=false;$('espFile').disabled=true}
}
let monTimer=null,monActive=false,monSeq=0
async function monCall(action){
 const stamp=++monSeq
 try{
 const out=await api.esp_monitor(action,$('espPort').value,Number($('monSpeed').value))
 if(stamp!==monSeq)return
 if(out.error){$('monState').textContent=out.error;return}
 monActive=out.running
 $('monState').textContent=out.status+' · 只读，最近 300 行。操作前先停止监视。'
 $('monLog').textContent=out.lines.join('\n')
 $('monLog').scrollTop=$('monLog').scrollHeight
 $('monStop').disabled=!monActive
 $('monStart').disabled=monActive||espRunning
 $('monSpeed').disabled=monActive
 if(!espRunning){
  $('espPort').disabled=$('espRefresh').disabled=monActive
  $('espProbe').disabled=monActive||!$('espPort').value
 }
 if(action==='start'||action==='clear')$('monAdvice').textContent=''
 clearTimeout(monTimer)
 if(monActive)monTimer=setTimeout(()=>monCall('poll'),550)
 }catch{$('monState').textContent='读取中断，请停止并检查端口。'}
}
$('monStart').onclick=()=>{if(!espRunning&&$('espPort').value)monCall('start');else $('monState').textContent='请先选端口并结束当前操作。'}
$('monStop').onclick=()=>monCall('stop')
$('monClear').onclick=()=>monCall('clear')
$('espDesk').onclose=async()=>{clearTimeout(monTimer);await monCall('stop');await monCall('clear');$('monLog').textContent='';$('monAdvice').textContent=''}
async function adviseMonitor(go){
 const line=$('monLog').textContent.slice(-10000)
 if(!line){$('monAdvice').textContent='暂无日志，先连接并等待输出。';return}
 const simulation=line.includes('SIMULATED:')
 const r=await api.flash_local(line)
 $('monAdvice').textContent=(simulation?'模拟报错演练 · 不代表设备实际故障。':'')+r.title+' · '+r.step
 logIncident((simulation?'模拟 · ':'串口 · ')+r.title)
 if(!go||r.kind==='unknown')return
 if(!secret){$('monAdvice').textContent+=' 请先启用 Go。';return}
 if(!confirm('仅发送错误类别 '+r.kind+'、当前阶段、芯片系列、候选和截图数量到 Go，不发送串口原文、端口或设备标识。继续？'))return
 const reply=await api.esp_advice(secret,r.kind)
 if($('espDesk').open)$('monAdvice').textContent+=' '+reply
}
$('monLocal').onclick=()=>adviseMonitor(false)
$('monGo').onclick=()=>adviseMonitor(true)
$('espBackup').onclick=()=>espAction('backup')
$('espRestore').onclick=()=>espAction('restore')
$('espUpdate').onclick=()=>espAction('update')
async function espAction(action){
 if(monActive){$('espStatus').textContent='请先停止监视，释放串口。';return}
 if(espRunning)return
 if(action==='write'&&(!espTicket||espBlocked||!$('espConsent').checked))return
 const port=$('espPort').value,ticket=espTicket
 espRunning=true
 if(action!=='write')resetPlan(['probe','ports'].includes(action))
 const names=['espBackup','espUpdate','espRestore','monStart','espObserve','espClose','espPort','espRefresh','espProbe','espFile','espWrite','espConsent']
 names.forEach(n=>$(n).disabled=true)
 const status=$('espStatus')
 $('deviceProgress').value=0
 $('deviceStage').textContent=''
 const stageTimer=setInterval(async()=>{
  const phase=await api.esp_progress()
  if(espRunning&&phase[1]){$('deviceProgress').value=phase[0];$('deviceStage').textContent=phase[1]}
 },450)
 status.textContent={backup:'备份期间请勿断开设备…',restore:'预检备份，尚未写入…',update:'核对应用与设备布局…',observe:'等候两条 USB 示例消息…',ports:'正在查找设备…',probe:'正在读取，板子可能短暂重启…',inspect:'正在核对文件…',write:'等待系统确认。若已同意写入，请勿退出或断开设备。'}[action]
 try{
  const r=await api.esp_station(action,port,ticket)
  if(action==='write')resetPlan()
  if(r.error){status.textContent=r.error;return}
  $('deviceProgress').value=['restore','update'].includes(action)?3:4
  if(r.ports){
   const p=$('espPort');p.replaceChildren()
   for(const v of ['',...r.ports]){const option=el('option',v||'选择目标串口');option.value=v;p.append(option)}
   if(r.ports.length===1)p.value=r.ports[0]
   status.textContent=r.ports.length?'核对端口后再点读取。':'未发现非蓝牙串口。请检查 USB 数据线、接口和驱动。'
  }else if(r.device){
   const d=r.device
   $('espBoard').textContent=d.chip+'  v'+d.revision+'  ·  Flash '+d.mb+' MB  ·  内置 PSRAM '+d.psram+'\n'+d.port+'  /  esptool '+d.version
   const chips=[...new Set((data?.firmware?.entries||[]).map(x=>x.chip).filter(Boolean))]
   espBlocked=!!chips.length&&!chips.includes(d.chip)
   $('espMismatch').hidden=!espBlocked
   $('espMismatch').textContent='当前项目目标 '+chips.join(' / ')+' 与实物不同。禁止写入；若要独立核对其他项目，请重新打开工作台。'
   status.textContent='读取完成，未写入。'
  }else{
   $('espPlan').textContent=(r.details||[]).join('\n')
   espTicket=espBlocked?'':(r.ticket||'')
   status.textContent=r.message
   if(action==='backup'&&r.details?.length)logIncident('已备份 · '+r.message.split(' · ').at(-1)+' · '+r.details[0])
   if(action==='write'&&r.done)logIncident('写入已完成，启动结果待验证')
  }
 }catch{resetPlan();status.textContent='工具连接中断，请先核对设备状态。'}
 finally{
  clearInterval(stageTimer)
  espRunning=false
  $('monStart').disabled=false
  if(['backup','write','update','restore'].includes(action))$('deviceStage').textContent='本次操作已结束，详见下方结果。'
  for(const n of ['espBackup','espUpdate','espRestore'])$(n).disabled=!$('espBoard').textContent
  for(const n of ['espClose','espPort','espRefresh'])$(n).disabled=false
  $('espProbe').disabled=!$('espPort').value
  $('espFile').disabled=!$('espBoard').textContent
  $('espObserve').disabled=!$('espBoard').textContent.startsWith('ESP32-S3')
  $('espConsent').disabled=!espTicket
  $('espWrite').disabled=true
 }
}
function openESP(){$('espDesk').showModal();espAction('ports')}
$('espEntry').onclick=openESP
$('espDesk').oncancel=e=>{if(espRunning)e.preventDefault()}
$('espClose').onclick=()=>$('espDesk').close()
$('espRefresh').onclick=()=>espAction('ports')
$('espPort').onchange=()=>{resetPlan();$('espProbe').disabled=!$('espPort').value;$('espStatus').textContent='请重新读取板卡。'}
$('espObserve').onclick=()=>espAction('observe')
$('espProbe').onclick=()=>espAction('probe')
$('espFile').onclick=()=>espAction('inspect')
$('espConsent').onchange=()=>{$('espWrite').disabled=!espTicket||!$('espConsent').checked||espBlocked}
$('espWrite').onclick=()=>espAction('write')

const flashSessions=new WeakMap()
function flashCoach(host,fw,btn){
 const project=data
 if(!liveId){host.append(el('p','重新读取原页后，可使用实时端口检测与报错复核。'));return}
 if(!flashSessions.has(project))flashSessions.set(project,{i:0,check:{},values:{},scan:null})
 const s=flashSessions.get(project), node=el('section','','fc'),tabs=el('div','','fcTabs'),pane=el('div','','fcPane')
 node.id='flashCoach'
 const targetRoute=mcuRoute()
 if(!targetRoute)node.append(btn('打开 ESP 烧录台 · 实测芯片与容量',openESP))
 else node.append(el('strong','STM32 主控 · 先核对作者程序'),el('p','板上无线模块不等于主控。请先向作者确认下载工具、接口和对应固件版本。'+(targetRoute.mdk?'发现 Keil 工程，编译前核对目标芯片和依赖。':'')))
 host.append(node)
 node.append(el('h3','烧录助手'),el('small','仅指导 · 不会打开串口、擦除或写入设备。端口变化不能证明板型。'),tabs,pane)
 const rows=(fw.shots||[]).flatMap(t=>t.files)
 const fields=(fw.shots||[]).flatMap(t=>t.settings)
 const bins=fw.entries.filter(x=>/\.bin$/i.test(x.name))
 const chips=(fw.boards||[]).filter(b=>b.chips.length===1&&b.candidates.length)
 const issue=bins.length&&(!chips.length||!fields.length||rows.length!==bins.length||new Set(rows.map(r=>r.split(' → ')[0])).size!==bins.length||rows.some(r=>r.includes('暂停')||!r.includes(' → '))||fw.boards.some(b=>b.status.includes('冲突')))
 const log110=el('div','');log110.style.display='contents'
 globalThis.commands110?.flashLog(log110)
 const problems=el('details',''),diag=el('div','','fcPane'),log=log110.querySelector('textarea')||el('textarea',''),result=el('div','','fcResult'),ai=el('div','','fcResult'),img=el('div','')
 result.setAttribute('role','status')
 problems.append(el('summary','遇到报错？粘贴日志或选取截图'),diag);node.append(problems)
 let pic='',kind='',seq=0
 log.placeholder='粘贴首条错误，例如 No serial data received。原日志只在本机分类。';log.maxLength=12000
 log.oninput=()=>{seq++;kind='';decision.replaceChildren();result.textContent=ai.textContent=''}
 const decision=el('div','','fcBar')
 const inspect=btn('本地分析',async()=>{
  const turn=++seq
  const r=await api.flash_local(log.value)
  if(turn!==seq)return
  logIncident('烧录 · '+r.title);kind=r.kind;result.textContent=r.title+' · '+r.step
  decision.replaceChildren()
  if(r.question){
   const [q,yes,no]=r.question,next=el('p','')
   decision.append(el('strong',q),btn('是',()=>{next.textContent=yes}),btn('否',()=>{next.textContent=no}),next)
  }
 })
 const clearPic=()=>{seq++;pic='';img.replaceChildren();api.forget_photo()}
 const pick=btn('预览报错截图',async()=>{
  const v=await api.photo_preview();seq++;img.replaceChildren();pic=v||''
  if(pic)img.append(photo(pic),btn('移除截图',clearPic))
  else img.textContent='没有可用截图。请选择清晰、已遮挡私人信息的 PNG 或 JPG。'
 })
 const send=btn('请 Go 复核',async()=>{
  if(!secret){ai.textContent='请先启用 Go。';return}
  if(!pic&&!kind){ai.textContent='请先点本地分析，或选择报错截图。';return}
  if(!confirm('发送给 Go 的内容包括当前阶段、芯片系列、候选与截图数量、错误分类 '+(kind||'未知')+'。不发送日志原文和本机端口。'+(pic?'同时发送预览中的整张截图，请确认已遮挡私人信息。':'')+'继续吗？'))return
  const turn=++seq
  liveButton110(send).disabled=true;ai.textContent='正在复核…'
  try{
   const reply=await api.flash_review(project.id,secret,kind||'unknown',s.i,pic||null)
   if(turn===seq){ai.textContent=reply;pic='';img.replaceChildren()}
  }catch{ai.textContent='请求未完成，保留本地结果。'}finally{liveButton110(send).disabled=false}
 })
 const bar=el('div','','fcBar');bar.append(inspect,pick,send)
 diag.append(el('small','先在本地检查。Go 复核需单独确认。关闭本页后不会把日志或照片写入进度文件。'),globalThis.commands110?log110:log,img,bar,result,decision,ai)
 const text=(v,alert=false)=>pane.append(el('p',v,alert?'fcAlert':''))
 const check=(k,v)=>{
   const a=el('label','','fcLine'),change=value=>{s.check[k]=value;refresh()}
   if(globalThis.commands110)commands110.flashCheck(a,v,!!s.check[k],change)
   else{const c=el('input','');c.type='checkbox';c.checked=!!s.check[k];c.onchange=()=>change(c.checked);a.append(c,document.createTextNode(v))}
   pane.append(a)
 }
 const scan=async reset=>{
  const r=await api.flash_ports(project.id,reset)
  if(project!==data||!node.isConnected)return
  s.scan=r;s.check.port=false;draw()
 }
 const summary=el('div','','fcResult')
 function refresh(){
  const ready=(!fw.entries.some(x=>x.chip)||s.target)&&s.check.board&&s.check.port&&s.check.config&&s.check.backup
  const correct=rows.every((r,i)=>{const addr=r.match(/→ (0x[\da-f]+)/i)?.[1];return addr&&/^0x[0-9a-f]+$/i.test(s.values[i]||'')&&Number(s.values[i])===Number(addr)})
  const mismatch=s.target&&fw.entries.some(x=>x.chip)&&!fw.entries.some(x=>x.chip===s.target)
  s.block=mismatch?'实物与固件芯片不一致，请重新选择。':!correct&&Object.values(s.values).some(Boolean)?'请修正与原图不符的地址。':''
  node.dispatchEvent(new Event('flashcheck',{bubbles:true}))
  summary.textContent=mismatch?'实物芯片与程序目标不一致，只进行连接练习，不要写入。':issue?'资料不完整或存在冲突，暂停写入。核对实物版号、固件及截图。':!correct?'先逐项核对下载工具中的地址。':!ready?'尚有未核对项，可随时预习下一步。':'已记录人工核对。仍需在厂商工具中自行操作，本软件无法确认真实设备。'
 }
 function draw(){
  pane.replaceChildren()
  if(globalThis.commands110)commands110.flashTabs(tabs,s.i,i=>{s.i=i;draw()})
  else{
    tabs.replaceChildren()
    ;['文件','连接','参数','结果'].forEach((v,i)=>tabs.append(btn((i+1)+' '+v,()=>{s.i=i;draw()},s.i===i?'current':'')))
  }
  if(s.i===0){
   text('先看实物丝印和 PCB 版号，再对照可用的固件。')
   ;[...(fw.components||[]),...(fw.warnings||[])].forEach(v=>text(v))
   for(const b of fw.boards||[])text(b.board+' · '+b.status+' '+b.candidates.join('、'))
   for(const name of fw.packages){
    const line=el('div','','fcLine'),msg=el('small','')
    line.append(btn('保存 '+name,async()=>{msg.textContent=await api.save_program(project.id,fw.packages.indexOf(name))}),msg);pane.append(line)
   }
   fw.tools.forEach(t=>text(t.tool+' · '+t.env+' · '+t.url))
   if(fw.entries.some(x=>x.chip)){
    const label=el('label','实物丝印 · ','fcLine'),change=target=>{s.target=target;s.check={};draw()}
    if(globalThis.commands110)commands110.flashChip(label,s.target||'',change)
    else{
    const select=el('select','')
    for(const name of ['','ESP32-C3','ESP32-S3','ESP32','RP2040','其他']){
     const option=el('option',name||'尚未确认');option.value=name;select.append(option)
    }
    select.value=s.target||'';select.onchange=()=>change(select.value)
    label.append(select)
    }
    pane.append(label)
   }
   check('board','已核对实物、PCB 版本与整套程序，工具已准备好')
  }else if(s.i===1){
   text('未连接时记录基线，再用 USB 数据线接入一块板并复查。已在运行的设备先确认可以安全断开。')
   const bar=el('div','','fcBar');bar.append(btn('记录连接前端口',()=>scan(true)),btn('插入后复查',()=>scan(false)));pane.append(bar)
   const r=s.scan
   if(r?.error)text(r.error,true)
   else if(r){
    if(r.beforeIssues>0&&r.issues===0&&r.hint)text('USB 异常已消失，同时出现新端口。请核对目标设备后再继续。')
    if(r.issues>0)text('Windows 报告 USB 异常 '+r.issues+' 个'+(r.beforeIssues!=null?'（基线 '+r.beforeIssues+' 个）':'')+'。不能直接认定是本板。请在设备管理器对照拔插变化，检查线材与接口，暂不烧录。',true)
    text('当前 '+(r.current.join('、')||'无候选')+' · 忽略蓝牙 '+r.bluetooth+' 个 · 移除 '+(r.removed.join('、')||'无'))
    text(r.hint?'新增 '+r.hint+'，请与设备管理器对照。选择本机端口，不照抄作者的 COM。':r.added.length?'同时出现 '+r.added.join('、')+'，请逐台核实。':'未发现新增端口。确认基线、数据线与驱动，UF2 设备也可能只显示盘符。',!r.hint)
   }
   check('port','已在系统与工具中确认目标端口或下载盘')
  }else if(s.i===2){
   text('先按原图填写工具，再把工具里各行地址抄回这里比对。此处不会操作下载工具。')
   if(!fw.shots?.length)text('没有可用的烧录截图。请核对作者说明；UF2 拖放无需地址。',true)
   let n=0
   for(const t of fw.shots||[]){
    text('作者截图 '+t.id+' · 点击放大')
    if(pictures[t.id])pane.append(photo(pictures[t.id]))
    t.settings.forEach(v=>text(v))
    for(const r of t.files){
     const i=n++,addr=r.match(/→ (0x[\da-f]+)/i)?.[1]
     if(!addr||r.includes('暂停')){text(r,true);continue}
     const line=el('label','','fcLine')
     globalThis.commands110?.flashAddress(line,r,s.values[i]||'')
     const input=line.querySelector('input')||el('input',''),msg=line.querySelector('strong')||el('strong','')
     input.type='text';input.maxLength=10;input.placeholder='输入 0x 地址';input.value=s.values[i]||''
     input.oninput=()=>{const v=s.values[i]=input.value.trim();msg.textContent=!v?'待核对':/^0x[0-9a-f]+$/i.test(v)&&Number(v)===Number(addr)?'与图一致':'不一致，暂停';refresh()}
     input.oninput();if(!globalThis.commands110)line.append(el('span',r),input,msg);pane.append(line)
    }
   }
   check('config','已放大原图逐项复核文件、接口、速率和所有参数')
   check('backup','确认目标板允许写入，已有重要数据已备份')
  }else{
   text('核对通过后由本人在厂商工具操作。记录实际完成提示，按作者说明重启并核对预期功能。工具显示完成不代表功能已验证。')
   text('若报错，保留第一条错误并在下方排查，先不要重复写入或擦除。')
   pane.append(btn('打开报错排查',()=>{problems.open=true;log.focus()}))
  }
  refresh();pane.append(summary)
  if(s.i<3)pane.append(btn('预习下一步 →',()=>{s.i++;draw()}))
 }
 draw()
}
