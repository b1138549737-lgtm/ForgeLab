function showPick66(i){
 const p=m.points[i]
 if(p)pick(p)
}
function pinChip66(p){
 const i=m.points.indexOf(p)
 return '<button class="pin66" data-part66="'+esc(p.ref)+'" onclick="showPick66('+i+')" '+(!p.pads?.length?'disabled':'')+'>'+esc(p.ref)+'</button>'
}
function evidence66(){
 const t=m.metrics,lesson=m.lesson,rows=lesson?.steps||[],n=rows.filter(s=>!s.local).length
 const groups=m.ev?.groups61?.length||0
 const cards=[
   ['作者原文',t.chars?Number(t.chars).toLocaleString()+' 字符':'查看来源',t.links!=null?t.links+' 个附件入口':'打开原页核对',0],
   ['工程与物料',m.points.length?m.points.length+' 个位号':'待关联',groups?groups+' 组 BOM':'读取 PCB 与 BOM',1],
   ['复刻教程',lesson?n+' 步 AI 建议':'本机预习',lesson?(7-n)+' 步本机补充':'预览后发送',2]
 ]
 return '<div class="journey66">'+cards.map(([t,x,y,i])=>'<button onclick="'+['host.source()','host.next(1)',"host.tool('lesson')"][i]+'"><small><i>0'+(i+1)+'</i>'+esc(t)+'</small><b>'+esc(x)+'</b><span>'+esc(y)+' ↗</span></button>').join('')+'</div>'+
 '<details class="facts66"><summary>查看分析依据'+(t.partial?' · 资料可能不完整':'')+'</summary>'+
 '<p>'+(t.chars?'正文 '+t.chars+' 字符，发现 '+t.links+' 个附件入口，文件报告 '+t.reports+' 条，网页表格或文件 BOM '+t.boms+' 份，程序线索 '+t.programs+' 条。'+t.pictures+' 个图位中取得 '+t.images+' 张候选图。资料缺口记录 '+t.gaps+' 条。':'此工作区没有保存采集统计，可查看原文和相关资料。')+'</p>'+
 '<p>发现入口不代表已解析文件。图片仅在识图确认后送审，板图留在本机。教程只使用预览确认的文字。'+esc(lesson?lesson.provider+' · '+(lesson.tokens?lesson.tokens+' tokens':'用量未返回'):'尚未生成当前版本的 AI 教程。')+'</p>'+
 rows.map((r,i)=>'<button class="refrow66" onclick="host.next('+i+')"><b>0'+(i+1)+' '+titles[i]+'</b><span>'+esc(r.retained67?'沿用前次建议':r.corrected82&&!r.local?'纠错后采用 · '+r.corrected82:r.local?r.review81||'本机补充':r.source||r.ref||'AI 建议')+'</span></button>').join('')+'</details>'
}
function boardTag66(){
 const x=m.materials[0]
 if(!x)return m.proof.name||m.name
 return (x.origin==='live'?'EDA 已读取':x.origin==='snapshot'?'板图快照':'补充资料')+'  ·  '+x.name
}
function boardPanel66(){
 const e=m.ev,x=m.materials[0]
 if(e?.links57?.length){
   const refs=new Set((e.groups61||[]).flatMap(g=>g.refs))
   const count=e.links57.filter(l=>refs.has(l.ref)).length
   return box(esc(e.board66)+' · 已关联', '<p>'+count+' / '+e.links57.length+' 个位号已与 BOM 对应 · '+(e.groups61?.length||0)+' 组物料</p>'+
    btn('打开 PCB','dock(true)','blue')+btn('查看物料清单','host.next(3)')+
    '<details><summary>更换工程或补充资料</summary>'+tool('重新读取','scan')+tool('补充工程与 BOM','supply')+tool('我不知道如何在本地打开 PCB？','local85')+btn('导入板图快照',"host.boards66('snapshot')")+btn('标准版 PCB JSON',"host.boards66('standard74','','标准版 PCB')")+'</details>')
 }
 const linked=e?.links57?.filter(p=>p.linked).length||0
 return '<section class="panel66"><div class="row66"><b>嘉立创 EDA 专业版</b><small>'+esc(x?boardTag66():'等待关联')+'</small></div><p>在桌面专业版打开作者工程，双击 PCB 页看到铜线。选中对应窗口后，再核对板名和版本。</p>'+
 '<div class="row66">'+tool('读取已打开的 PCB','scan','blue')+tool('我不知道如何在本地打开','local85')+tool('补充工程与 BOM','supply')+btn('标准版 PCB JSON',"host.boards66('standard74','','标准版 PCB')")+btn('导入板图快照',"host.boards66('snapshot')")+'</div>'+
 (e?'<p>'+esc(e.head)+' · '+(linked?linked+' 个位号有原理图关联':'原理图关联待核')+'</p>':'')+'</section>'
}
function locations66(){
 return '<div class="scroll locs66">'+m.points.map((p,i)=>'<button class="item" data-part66="'+esc(p.ref)+'" onclick="showPick66('+i+')"><b>'+esc(p.ref)+'</b><span class="grow">'+esc(p.label||p.bom||'规格待核')+'</span><small>'+esc(p.side||'待核')+(p.pads?.length?' ↗':'')+'</small></button>').join('')+'</div>'
}
function filterOrders79(root){
 const query=root.querySelector('input[type=search]').value.trim().toLowerCase()
 const state=root.querySelector('select').value
 let shown=0
 for(const row of root.querySelectorAll('.order66')){
   const match=(!state||row.dataset.states.includes(state))&&(!query||row.textContent.toLowerCase().includes(query))
   row.hidden=!match
   if(match)shown++
 }
 root.querySelector('[role=status]').textContent=shown?'显示 '+shown+' 行 · 筛选不改变用量':'没有匹配项，请换个关键词或切回全部。'
}
function orders79(plan){
 const byRef=new Map(m.points.map((p,i)=>[p.ref,i]))
 const counts=plan.totals
 const states=['待核','计入','留空']
 const isolated=Object.entries(m.ev.duplicates62||{})
 const rows=plan.groups.map(g=>{
   const flags=new Set(g.items.map(v=>v.status))
   const incomplete=!g.items.length||g.items.length!==g.refs.length
   if(incomplete)flags.add('待核')
   const title=g.group?'#'+g.group+' · '+g.label:g.label
   const tags=g.items.map(v=>{
     const i=byRef.get(v.ref),here=i!=null&&m.points[i]?.pads?.length
     const label=esc(v.ref)+' · '+esc(v.status)
     const detail=i==null?'当前板图无此位号':v.reason||(!here?'无定位数据':'')
     const chip=here?'<button class="pin66" data-part66="'+esc(v.ref)+'" onclick="showPick66('+i+')">'+label+'</button>':'<span>'+label+'</span>'
     return '<div class="ref79">'+chip+(detail?'<small>'+esc(detail)+'</small>':'')+'</div>'
   }).join('')
   return '<div class="order66" data-states="'+[...flags].join(' ')+'"><div class="row66"><strong>'+esc(title)+'</strong><b>计入 '+g.count+'</b></div>'+
     '<small>原表 '+esc(g.qty??'待核')+' · '+esc(g.status||'核对装配条件')+'</small>'+
     (incomplete?'<p>位号缺失或重复，请核对同版原表。'+esc(g.refs.join('、'))+'</p>':'')+tags+'</div>'
 }).join('')
 return '<section class="review79"><div class="totals79">'+states.map(s=>'<div>'+s+' <b>'+counts[s]+'</b></div>').join('')+'</div>'+
   '<p>按当前板的位号试算。待核不等于不装，先看原因，再核对同版资料。辅料和其他板件另计。</p>'+
   (isolated.length?'<p>重号已隔离，不参与计数和定位。'+isolated.map(([r,n])=>esc(r)+' × '+esc(n)).join('、')+'</p>':'')+
   '<div class="filter79"><input type="search" placeholder="搜位号、型号或规格" aria-label="搜索当前板物料" oninput="filterOrders79(this.closest(\'.review79\'))">'+
   '<select aria-label="按装配状态筛选物料组" onchange="filterOrders79(this.closest(\'.review79\'))"><option value="">全部物料组</option>'+states.map(s=>'<option value="'+s+'">含'+s+'项</option>').join('')+'</select></div>'+
   '<small role="status">点击位号定位焊盘 · 同组保留其他位号供对照</small><div class="orders66">'+rows+'</div></section>'
}
function overview80(){
 const rows=m.boards80||[]
 if(rows.length<2)return ''
 const body=rows.map((row,i)=>{
   const t=row.totals
   const name=esc(row.name||'板名待核')
   const action=i?btn('切换核对','host.pickBank66('+i+')'):'<small>当前板</small>'
   return '<div class="order66"><div class="row66"><strong>'+name+'</strong>'+action+'</div>'+
     '<small>'+row.points+' 个位号 · '+row.groups+' 组 BOM · 表列 '+(row.count??'数量待核')+(row.count==null?'':' 件')+'</small>'+
     (t?'计入 '+t['计入']+'　留空 '+t['留空']+'　待核 '+t['待核']:'请单独核对装配方案')+
     '<small>'+(row.lesson?'已关联教程':'未关联教程，选配待核')+'</small></div>'
 }).join('')
 return box('分板核对 · '+rows.length+' 块板图','<p>以下按每种板各一块预览。版本可能互斥，不自动相加。切板后下方明细同步切换。</p><div class="orders66">'+body+'</div>')
}
function agentPin82(meta){
 const p=lookup64(meta.ref)
 if(!p||m.ev?.board66!==meta.board||p.side!==meta.side||!side66(p)||
    p.pads.filter(x=>String(x[0])==='1').length!==1||
    !m.ev.groups61?.some(g=>g.valid&&g.group===meta.group&&g.refs.includes(meta.ref)))return false
 pick(p)
 if(part!==p)return false
 markPad81(p,'1')
 return true
}
function locate81(i){
 const p=m.points[i],target=m.step?.focus80
 if(!target?.pin81||!p||target.board!==m.ev?.board66||p.ref!==target.ref||p.side!==target.side||
    p.pads?.filter(x=>String(x[0])==='1').length!==1||!side66(p))return toast('无法唯一核对 1 号焊盘，请回原图确认')
 pick(p)
 if(part===p)markPad81(p,'1')
}
function focusPanel80(){
 const focus=m.step?.focus80
 if(!m.ai&&m.ev?.board66)return ''
 if(!focus||focus.board!==m.ev?.board66)return ''
 const p=m.points.find(p=>p.ref===focus.ref)
 const g=m.ev.groups61?.find(g=>g.group===focus.group&&g.refs.includes(focus.ref))
 if(!p||!g||p.side!==focus.side)return ''
 return box('本步核对 · '+focus.board+' / '+focus.ref,
   '<p>第 '+esc(g.group)+' 组 · '+esc(g.label)+' · '+esc(p.side)+'</p>'+pinChip66(p)+
   (focus.pin81&&m.pos===4?btn('定位 1 号焊盘','locate81('+m.points.indexOf(p)+')','blue')+'<p>青色标记显示板上 1 号焊盘。请对照封装图的视图方向和实物标记。仅凭板面不能确定排线接触面，缺图时请补接口近照或封装图。</p>':'')+btn(m.pos===3?'对照焊接位置':'返回物料组','host.next('+(m.pos===3?4:3)+')'))
}
function sourceBom87(groups){
 const index=new Map(m.points.map((p,i)=>[p.ref,i]))
 const rows=groups.map((g,j)=>{
  const pins=g.refs.map(ref=>{
   const i=index.get(ref)
   if(i==null||!m.points[i].pads?.length)return '<span>'+esc(ref)+' · 无焊盘</span>'
   return '<button class="pin66" data-part66="'+esc(ref)+'" onclick="showPick66('+i+')">'+esc(ref)+'</button>'
  }).join(' ')
  return '<section class="order66" data-row89="'+j+'">'+preview93(g,j)+'<div class="row66"><label class="have89"><input type="checkbox" onchange="mark89(this)" '+(m.stock[j]?'checked':'')+'>备齐</label><strong class="grow">'+part92(g)+esc(g.label||'型号未注明')+'</strong><b>× '+esc(g.qty??'待核')+'</b></div><div>'+pins+'</div>'+
    (!g.valid?'<small>请核对这组的规格、数量和装配标记。</small>':'')+'</section>'
 }).join('')
 return '<div class="raw87"><div class="bar89"><b id="count89"></b><progress id="stock89"></progress><label><input type="checkbox" id="left89" onchange="filterBom87(this)">只看未备齐</label></div><p>商品图按料号从立创商城加载。点图放大，点位号定位。用量含选装件。</p>'+
  '<input style="width:100%;padding:10px;border:1px solid var(--line);border-radius:10px" type="search" placeholder="搜索电容、LED2 或型号" oninput="filterBom87(this)">'+
  '<small role="status"></small><div class="orders66">'+rows+'</div></div>'
}
function filterBom87(input){
 let count=0
 const root=input.closest('.raw87')
 const q=root.querySelector('input[type=search]').value.trim().toLowerCase()
 const rows=root.querySelectorAll('[data-row89]')
 let done=0
 for(const row of rows){
   const ready=row.querySelector('input').checked
   if(ready)done++
   row.hidden=(ready&&$('left89').checked)||!row.textContent.toLowerCase().includes(q)
   if(!row.hidden)count++
 }
 $('count89').textContent='已备齐 '+done+' / '+rows.length+' 组'
 $('stock89').max=rows.length||1
 $('stock89').value=done
 root.querySelector('small[role=status]').textContent=count?(q?'匹配 '+count+' 组':''):($('left89').checked&&done===rows.length?'本板全部标记为备齐':'没有匹配项，请检查板名或筛选条件')
}
function mark89(input){
 const i=Number(input.closest('section').dataset.row89)
 if(!host.stock89(m.ev,i,input.checked)){input.checked=!input.checked;toast('板件已变更，请重新核对');return}
 m.stock[i]=input.checked
 assist90()
 filterBom87(input)
}
function purchase66(){
 const groups=m.ev?.groups61||[]
 const tools=tool('采购与选配','details','blue')+tool('补充物料','supply')
 if(groups.length&&(m.ev?.tag87||m.ev?.fingerprint57))return box(esc(m.ev.board66)+' · '+groups.length+' 组 BOM',sourceBom87(groups)+
  (m.purchase79?'<details><summary>按装配条件估算采购量</summary>'+orders79(m.purchase79)+'</details>':'')+tools)
 if(m.purchase79)return box(esc(m.ev.board66)+' · '+groups.length+' 组 BOM',orders79(m.purchase79)+tools)
 const hint=groups.length?'当前板使用单独的装配方案，请到采购与选配核对用量。':'当前没有关联的分组 BOM，先核对作者用料，不能只按焊盘数量购买。'
 return box('核对作者用料','<p>'+hint+'</p>'+tools+list(m.lines.length?m.lines:m.kit?.lines||[]))
}
function solder66(){
 const rows=m.points.filter(p=>p.pads?.length)
 const line=p=>{
   const i=m.points.indexOf(p)
   return '<div class="solderLine66">'+(m.ev?'<input type="checkbox" aria-label="已核对 '+esc(p.ref)+'" '+(m.tick[p.ref]?'checked':'')+' onchange="ticked66('+i+',this.checked)">':'')+
   '<button data-part66="'+esc(p.ref)+'" onclick="showPick66('+i+')"><b>'+esc(p.ref)+'</b> <small>'+esc(p.side||'待核')+' · '+p.pads.length+' 焊盘</small> ↗</button></div>'
 }
 return box('焊盘定位 · '+rows.length+' 个位号',btn('全板视图','dock(true)')+(b?btn('3D 装配示意','open3D66()','blue'):'')+tool('照片复核','coach')+
    '<p id="checked66"></p><div class="solder66">'+rows.map(line).join('')+'</div>'+(rows.length?'':boardPanel66()))
}
function ticked66(i,checked){
 if(i!=null){
   const ref=m.points[i].ref
   if(checked)m.tick[ref]=true;else delete m.tick[ref]
   host.tick66(ref,checked)
 assist90()
 }
 if($('checked66'))$('checked66').textContent=(m.ev?'已核对 '+m.points.filter(x=>m.tick[x.ref]).length+' / '+m.points.length+' 个位置。':'')+'勾选只记录位置核对，不代表已焊好。'
}
function configure66(){
 const sel=$('boardSel')
 if(m.materials.length){
   sel.hidden=false
   sel.innerHTML=m.materials.map((x,i)=>'<option value="'+i+'">'+esc(x.name)+' · '+x.refs+' 个</option>').join('')
   sel.onchange=()=>{const i=+sel.value;sel.value='0';host.pickBank66(i)}
   if(m.materials.length===1)sel.hidden=true
 }else sel.onchange=()=>switchB(+sel.value)
 if(m.pos===4)ticked66()
 const step=m.step||{},material=m.materials[0],msg=[step.action,step.check].filter(Boolean).join(' ')
 if(m.ai&&material&&b&&msg&&!step.focus80){
   const refs=new Set(msg.toUpperCase().match(/[A-Z][A-Z0-9_]*\d+/g)||[])
   const chips=m.points.filter(p=>p.pads?.length&&refs.has(p.ref.toUpperCase())).slice(0,5)
   if(chips.length)document.querySelector('.source')?.insertAdjacentHTML('beforeend','<div class="stepRefs66">在 '+esc(material.name)+' 上查看　'+chips.map(pinChip66).join(' ')+'</div>')
 }
}
function planPanel83(){
 const p=m.plan83
 const ask=btn(p?'反馈并调整':'规划下一步','host.ask(&quot;'+(p?'请重新规划，我现在卡在':'请根据当前进度规划下一步，还缺什么资料？')+'&quot;)','jump')
 if(/music_spectrum_board_first_generation/.test(m.url))return ''
 if(!p)return '<div class="plan83"><b>下一步去哪？</b><span>检查当前资料和进度</span>'+ask+'</div>'
 const here=p.step===m.pos
 const goto=here?'':btn('去第 '+(p.step+1)+' 步','host.next('+p.step+')','blue')
 return '<section class="plan83 active83"><div><b>当前重点 · '+esc(p.title)+'</b><p>'+esc(p.action)+'</p>'+
   (p.fact?'<p>资料核对 · '+esc(p.fact)+'</p>':'')+
   (p.gaps?.length?'<p>待核对 · '+esc(p.gaps.join(' / '))+'</p>':'')+
   (p.citation?'<details><summary>作者依据</summary><p>'+esc(p.citation)+'</p></details>':'')+
   '<small>核对后 → '+esc(p.next)+'　·　未改变自查进度</small></div>'+goto+ask+'</section>'
}
function specific(k){
 const p=m.proof,add=tool('补充工程与 BOM','supply'),pcb=btn('查看板图','dock(true)'),files=tool('全部资料','details')
 switch(k){
 case 0:return evidence66()+box('复刻准备',tool(m.ai?'更新 AI 教程':'生成 AI 教程','lesson','blue')+(m.ev?btn('查看已关联的 PCB','dock(true)'):btn('关联 EDA','host.next(1)'))+files+add)
 case 1:return boardPanel66()+metrics()+tool('多板与版本配置','boards')+tool(m.ai?'更新 AI 教程':'带上工程生成教程','lesson','blue')+box('按位号定位 PCB',m.points.length?locations66():'先选中 PCB 或补充工程。')
 case 2:return box('PCB 打样','<p>板图只能帮助核对版本。下单前请在原工程核对层数、板厚、外形和钻孔。</p>'+(m.boards.length?list(m.boards.map(x=>[x.name||x.tag,...(x.files||[]).map(k=>({positions:'贴片坐标',bom:'物料清单',gerber:'Gerber 制板包'})[k]||k)].join(' · '))):'<p>没有可核实的制板包，请回原页确认设计和发布版本。</p>')+pcb+files+add)
 case 3:return purchase66()+overview80()+focusPanel80()+(!m.purchase79&&!m.ev?.tag87&&m.points.length?box('按位号查找',locations66()):'')
 case 4:return focusPanel80()+solder66()
 case 5:return box('程序与下载工具','<p>先核对主控、硬件版本和作者说明。文件名相似不能证明固件配套。</p>'+(m.files.length?list(m.files):'<p>尚未确认独立固件。先检查原页的发布说明和附件。</p>')+(m.esp?tool('ESP 烧录助手','espEntry','blue'):'')+files+add+btn('查看作者说明','host.source()'))
 case 6:return box('验收记录 · '+m.verified+' / 7','<p>按作者预期效果逐项核验，未实际操作的步骤请留空。</p>'+titles.map((s,i)=>btn((i<m.verified?'✓ ':'○ ')+s,'host.next('+i+')','item')).join('')+btn('描述异常，开始排查','host.ask()','blue'))
 }
}
function confirmSwitch66(name){
 const d=document.createElement('dialog');d.className='modal66';d.id='switch66'
 d.innerHTML='<b>切换到 '+esc(name)+'？</b><p>将使用新板图重新核对工程。同组内切板按各板单独保留教程、补充和标记。替换板组或变更工程会移除旧板记录。项目笔记保留。</p><div class="row66"><button onclick="this.closest(\'dialog\').close()">取消</button><button class="strong66" onclick="this.closest(\'dialog\').close(\'yes\')">切换并重核</button></div>'
 document.body.append(d)
 return new Promise(resolve=>{d.onclose=()=>{resolve(d.returnValue==='yes');d.remove()};d.showModal()})
}
function boardWait66(label){
 let d=$('boardDlg66')
 if(!d){
   d=document.createElement('dialog');d.className='modal66';d.id='boardDlg66';d.onclose=()=>{window.cachePick66=null;d.remove()}
   document.body.append(d)
 }
 d.innerHTML='<div class="row66"><b>关联 PCB</b><button class="x66" aria-label="关闭" onclick="this.closest(\'dialog\').close()">×</button></div><p>'+esc(m.title)+'</p><div id="choice66"><p class="spin66">'+esc(label)+'…</p></div>'
 if(!d.open)d.showModal()
}
function boardError66(reason){
 if($('choice66'))$('choice66').innerHTML='<p>'+esc(reason)+'</p>'+btn('重新检测',"host.boards66('list')")+btn('手动补件',"finishBoards66(false);host.tool('supply')")
}
function keep80(){return !!$('keep80')?.checked}
function keep66(){return !!$('keep66')?.checked}
function boardResult66(action,r){
 const area=$('choice66')
 if(!area)return
 area.replaceChildren()
 const choose=(text,fn)=>{
   const next=document.createElement('button');next.className='refrow66';next.textContent=text+'  →';next.onclick=fn;area.append(next)
 }
 if(action==='list'){
    if(!r.items?.length){boardError66('没有可见工程，请打开专业版并双击 PCB 页。');return}
    area.innerHTML='<p>仅选择与当前项目相同的工程。下一步核对活动板名。</p>'
    for(const x of r.items)choose(x.title,()=>host.boards66('identify',x.key))
 }else if(action==='identify'){
    if(!r.board){boardError66('当前页没有板图，请双击 PCB 直至看到焊盘。');return}
    area.innerHTML='<b>'+esc(r.title)+'</b><p>当前 PCB　'+esc(r.board)+'</p><p>请核对项目和版本。原工程只读，替换当前板图与快照列表，上传摘要前另行确认。</p>'
    if(m.materials.length&&m.materials.every(x=>x.origin==='live'))
      area.innerHTML+='<label><input type="checkbox" id="keep80">我已核实同一项目与版本，保留已读的其他板（同名板替换）</label>'
    choose('只读导入 '+r.board,()=>host.boards66('read',r.key,r.board))
 }else if(action==='snapshot'){
    window.cachePick66=r.items
    area.innerHTML='<p>这是先前导出的板图，请核对是否属于同一项目。选择起始板，其他板可从顶栏切换。</p>'
    const active=m.materials[0]
    if(active?.origin==='live'&&r.items.some(x=>x.board66===active.name)){
      area.innerHTML+='<label><input type="checkbox" id="keep66"> 选择其他板时，保留此前读取的同版 '+esc(active.name)+'，替代同名快照</label>'
    }
    r.items.forEach((x,i)=>choose(x.board66+'　'+x.links57.length+' 个位号 · '+x.groups61.length+' 组 BOM',()=>host.boards66('use',i)))
 }
}
function finishBoards66(done=true){
 $('boardDlg66')?.close()
 if(done)toast('已保存这块板，可以在本机定位或重新生成教程。')
}

function tasks84(){
 const rows=m.branches84||[],p=m.plan83,src=m.files84||{}
 if(!rows.length||/music_spectrum_board_first_generation/.test(m.url))return ''
 const labels={attachments:'附件',manuals:'手册',schematic:'原理图',source:'源码'}
 const info=Object.entries(labels).map(([k,name])=>{
   const values=[...new Set([...(src[k]||[]),...(p?.materials?.[k]||[])])]
   return '<details><summary>'+name+' · '+(values.length?values.length+' 条线索':'待补')+'</summary>'+
    values.map(s=>'<p>'+esc(s)+'</p>').join('')+'</details>'
 }).join('')
 const controls=[['circuit','补充原理图 .epro2'],['sheets','查官方手册'],['public','读取公开附件'],['source','补源码 / ZIP']].map(([op,label])=>
  '<button id="acquire84-'+op+'" onclick="host.acquire84(&quot;'+op+'&quot;)">'+label+'</button>').join('')
 const tree=rows.map((b,i)=>{
   const focus=p?.branch===b.board
   const checks=(p?.tasks?.find(t=>t.board===b.board)?.checks||[]).map(x=>'<li>'+esc(x)+'</li>').join('')
   const tasks=m.labels84.map((item,n)=>{
     const checked=b.done.includes(item)
     return '<label><input type="checkbox" '+(checked?'checked':'')+' onchange="host.update84(m.branches84['+i+'].key,m.labels84['+n+'],this.checked)">'+esc(item)+'</label>'
   }).join('')
   return '<section class="branch84 '+(focus?'focus84':'')+'"><b>'+esc(b.board)+'</b>　<small>'+b.done.length+' 项记录'+(focus?' · 当前重点':'')+'</small>'+
     (checks?'<ul>'+checks+'</ul>':'')+'<div class="checks84">'+tasks+'</div><input class="memo84" aria-label="本地进度备注" placeholder="本地备注 · 已买什么、缺什么、哪一步卡住了" maxlength="300" value="'+esc(b.note).replaceAll('"','&quot;')+'" onchange="host.update84(m.branches84['+i+'].key,&quot;note&quot;,this.value)"></section>'
 }).join('')
 return '<details id="tree84" class="box tree84" '+(window.expanded84?'open':'')+' ontoggle="if(this.isConnected)window.expanded84=this.open"><summary>项目任务树 · '+rows.length+' 个分支　'+rows.reduce((s,b)=>s+b.done.length,0)+' 项自记</summary>'+
 '<p>按实际情况勾选，仅记录本机进度。备注不发送，勾选状态随规划预览。并非每块板都需要烧录。</p>'+tree+
 '<div class="checks84">'+controls+btn('按进度生成任务树','host.gather84()','blue')+'</div>'+
 '<small>工程摘要及源码索引只在本机解析，确认预览后才发送。新文件替换同类资料。</small>'+info+'</details>'
}
