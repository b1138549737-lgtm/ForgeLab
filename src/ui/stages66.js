function showPick66(i){
 const p=m.points[i]
 if(p)pick(p)
}
function pinChip66(p){
 const i=m.points.indexOf(p)
 return '<button class="pin66" data-part66="'+esc(p.ref)+'" onclick="showPick66('+i+')" '+(!p.pads?.length?'disabled':'')+'>'+esc(p.ref)+'</button>'
}
function evidence66(){
 const t=m.metrics||{},lesson=m.lesson,rows=lesson?.steps||[],n=rows.filter(s=>!s.local).length
 const groups=m.ev?.groups61?.length||0
 const cards=[
   ['作者原文',t.chars?Number(t.chars).toLocaleString()+' 字符':'查看来源',t.links!=null?t.links+' 个附件入口':hasSource101()?'打开原页核对':'查看项目资料',0],
   ['工程与物料',m.points.length?m.points.length+' 个位号':'待关联',groups?groups+' 组 BOM':'读取 PCB 与 BOM',1],
   ['复刻教程',lesson?n+' 步 AI 建议':'本机预习',lesson?(7-n)+' 步本机补充':'预览后发送',2]
 ]
 const sources=[['文件报告',t.reports],['物料表',t.boms],['程序线索',t.programs],['候选图',t.images],['图片位置',t.pictures],['资料缺口',t.gaps]].filter(([,v])=>Number.isFinite(v))
 return '<div class="journey66">'+cards.map(([t,x,y,i])=>'<button onclick="'+[hasSource101()?'host.source()':"host.tool('details')",'host.next(1)',"host.tool('lesson')"][i]+'"><small><i>0'+(i+1)+'</i>'+esc(t)+'</small><b>'+esc(x)+'</b><span>'+esc(y)+' ↗</span></button>').join('')+'</div>'+
 '<div class="facts66"><p>'+(sources.length?sources.map(([s,v])=>s+' '+v).join(' · '):'此工作区没有完整的采集统计，请核对原文和项目资料。')+'</p>'+
 '<p>发现入口不代表已解析文件。图片仅在识图确认后送审，板图留在本机。教程只使用预览确认的文字。'+esc(lesson?(lesson.provider||'已关联教程')+' · '+(lesson.tokens?lesson.tokens+' tokens':'用量未返回'):'尚未生成当前版本的 AI 教程。')+'</p>'+
 rows.map((r,i)=>'<button class="refrow66" onclick="host.next('+i+')"><b>0'+(i+1)+' '+titles[i]+'</b><span>'+esc(r.retained67?'沿用前次建议':r.corrected82&&!r.local?'纠错后采用 · '+r.corrected82:r.local?r.review81||'本机补充':r.source||r.ref||'AI 建议')+'</span></button>').join('')+'</div>'
}
function boardTag66(){
 const x=m.materials[0]
 if(!x)return m.proof.name||m.name
 return (x.origin==='live'?'EDA 已读取':x.origin==='snapshot'?'板图快照':'补充资料')+'  ·  '+x.name
}
function boardPanel66(){
 const e=m.ev,x=m.materials[0]
 const linked=e?.links57?.filter(p=>p.linked).length||0
 return '<section class="panel66"><div class="row66"><b>嘉立创 EDA 专业版</b><small>'+esc(x?boardTag66():'等待关联')+'</small></div><p>在桌面专业版打开作者工程，双击 PCB 页看到铜线。选中对应窗口后，再核对板名和版本。</p>'+
 '<div class="row66">'+tool('读取已打开的 PCB','scan','blue')+tool('如何在本地打开？','local85')+source101('回原页找设计图 ↗')+'</div>'+
 '<details class="alternatives101"><summary>使用标准版、板图快照或现有文件</summary><div class="row66">'+btn('标准版 PCB JSON',"host.boards66('standard74','','标准版 PCB')")+btn('导入板图快照',"host.boards66('snapshot')")+tool('补充工程与 BOM','supply')+'</div></details>'+
 (e?'<small>'+(linked?linked+' 个位号有原理图关联':'原理图关联待核')+'</small>':'')+'</section>'
}
function locations66(){
 return '<div class="scroll locs66">'+m.points.map((p,i)=>'<button class="item" data-part66="'+esc(p.ref)+'" onclick="showPick66('+i+')" '+(!b||!p.pads?.length?'disabled':'')+'><b>'+esc(p.ref)+'</b><span class="grow">'+esc(p.label||p.bom||'规格待核')+'</span><small>'+esc(p.side||'待核')+(b&&p.pads?.length?' ↗':' · 无定位')+'</small></button>').join('')+'</div>'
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
     (t?'计入 '+t['计入']+'　留空 '+t['留空']+'　待核 '+t['待核']:'本板可核对 '+row.total+' 件')+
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
function canStock101(i){
 return m.parts101?m.parts101.groups[i]?.canStock===true:!!m.ev?.groups61?.[i]?.valid
}
function countedRefs101(g){
 return m.parts101?g.refs.filter(ref=>m.parts101.byRef[ref]?.status==='计入'):g.refs
}
function canTick101(ref){
 return m.parts101?m.parts101.byRef[ref]?.canTick===true:!!m.ev&&m.points.some(p=>p.ref===ref&&p.pads?.length)
}
function sourceBom87(groups){
 const index=new Map(m.points.map((p,i)=>[p.ref,i]))
 const rows=groups.map((g,j)=>{
  const review=m.parts101?.groups[j],eligible=canStock101(j)
  const reason=review?.reason||(!eligible?'请核对这组的规格、数量和装配标记。':'')
  const pins=g.refs.map(ref=>{
   const i=index.get(ref)
   const status=m.parts101?.byRef[ref]?.status
   const label=esc(ref)+(status&&status!=='计入'?' · '+esc(status):'')
   if(i==null||!m.points[i].pads?.length||!b)return '<span>'+label+' · 无定位</span>'
   return '<button class="pin66" data-part66="'+esc(ref)+'" onclick="showPick66('+i+')">'+label+'</button>'
  }).join(' ')
  const qty=review?review.count:g.qty
  return '<section class="order66" data-row89="'+j+'">'+preview93(g,j)+'<div class="row66"><label class="have89"><input type="checkbox" aria-label="第 '+(j+1)+' 组已备齐" onchange="mark89(this)" '+(!eligible?'disabled':m.stock[j]?'checked':'')+'>备齐</label><strong class="grow">'+part92(g)+esc(g.label||'型号未注明')+'</strong><b>'+esc(qty!=null?'× '+qty:'用量待核')+'</b></div><div>'+pins+'</div>'+
    (reason?'<small class="reason101">'+esc(reason)+'</small>':'')+'</section>'
 }).join('')
 return '<div class="raw87"><div class="bar89"><b id="count89" aria-live="polite"></b><progress id="stock89" aria-labelledby="count89"></progress>'+(m.boards80?.length>1?btn('多板合购','combineDialog101()'):'')+'<label><input type="checkbox" id="left89" onchange="filterBom87(this)">只看未备齐</label></div><p>点位号定位焊盘。<label><input type="checkbox" id="photos103" '+(m.photos103?'checked':'')+' onchange="host.allowPhotos103(m.id,this.checked)"> 本项目联网加载商品图</label> · 仅向立创商城查询料号，与 AI 授权无关。</p>'+
  '<input type="search" aria-label="搜索本板位号、类别或型号" placeholder="搜位号、类别或型号" oninput="filterBom87(this)">'+
  '<small role="status"></small><div class="orders66">'+rows+'</div></div>'
}
function filterBom87(input){
 let count=0
 const root=input.closest('.raw87')
 const q=root.querySelector('input[type=search]').value.trim().toLowerCase()
 const rows=root.querySelectorAll('[data-row89]')
 let done=0,total=0
 for(const row of rows){
   const input=row.querySelector('.have89 input')
   const ready=!input.disabled&&input.checked
   if(!input.disabled)total++
   if(ready)done++
   row.hidden=((ready||input.disabled)&&$('left89').checked)||!row.textContent.toLowerCase().includes(q)
   if(!row.hidden)count++
 }
 total=m.parts101?.stockTotal??total
 $('count89').textContent='已备齐 '+done+' / '+total+' 组'+(total<rows.length?' · '+(rows.length-total)+' 组不计入':'')
 $('stock89').max=total||1
 $('stock89').value=done
 root.querySelector('small[role=status]').textContent=count?(q||$('left89').checked?'显示 '+count+' 组':''):($('left89').checked&&done===total?'已没有可勾选的未备齐组。取消筛选可查看全部物料。':'没有匹配项，请检查板名或筛选条件')
}
function mark89(input){
 const i=Number(input.closest('section').dataset.row89)
 if(input.disabled||!canStock101(i)||!host.stock89(m.ev,i,input.checked)){input.checked=canStock101(i)&&!!m.stock[i];toast('这组物料暂不可标记，请重新核对');return}
 m.stock[i]=input.checked
 filterBom87(input)
 if(input.closest('section').hidden){
   const visible=[...input.closest('.raw87').querySelectorAll('[data-row89]:not([hidden])')]
   ;((visible.find(n=>+n.dataset.row89>i)||visible.at(-1))?.querySelector('.have89 input')||$('left89')).focus()
 }
 assist90();guard()
}
function purchase66(){
 const groups=m.ev?.groups61||[]
 const tools=tool('核对选配依据','details')+tool('补充物料','supply')
 if(groups.length&&(m.ev?.tag87||m.ev?.fingerprint57))return box(m.ev.board66+' · '+groups.length+' 组物料',sourceBom87(groups)+
  (m.purchase79?'<details><summary>按装配条件估算采购量</summary>'+orders79(m.purchase79)+'</details>':'')+tools)
 if(m.purchase79)return box(m.ev.board66+' · '+groups.length+' 组物料',orders79(m.purchase79)+tools)
 const lines=m.lines.length?m.lines:m.kit?.lines||[]
 const hint=groups.length?'当前板使用单独的装配方案，请到采购与选配核对用量。':lines.length?'以下是用料线索，请对照同版清单确认封装、数量和选装条件。':'缺少同版物料表（BOM）。请补充作者清单，别按焊盘数量购买。'
 return box('核对作者用料','<p>'+hint+'</p>'+(groups.length||lines.length?tool('采购与选配','details','blue')+tool('补充物料','supply'):tool('补充工程与 BOM','supply','blue')+source101('找作者清单 ↗'))+list(lines))
}
function solderLine101(ref,i){
 const p=m.points[i], review=m.parts101?.byRef[ref]
 const eligible=canTick101(ref)
 const reason=review?.reason||(!p?.pads?.length?'位置未核对':!eligible&&m.ev?'装配条件待核':'')
 const label=esc(ref)+' · '+esc(p?.side||'板面待核')+(p?.pads?.length?' · '+p.pads.length+' 焊盘':'')
 const checkbox=m.ev?'<input type="checkbox" aria-label="已核对 '+esc(ref)+'" '+(!eligible||i==null?'disabled':(m.tick[ref]?'checked ':'')+'onchange="ticked66('+i+',this.checked,this)"')+'>':''
 const locate=b&&p?.pads?.length?'<button data-part66="'+esc(ref)+'" onclick="showPick66('+i+')">'+label+' ↗</button>':'<span>'+label+'</span>'
 return '<div class="solderLine66">'+checkbox+locate+(reason?'<small class="reason101">'+esc(reason)+'</small>':'')+'</div>'
}
function solder66(){
 const rows=m.points.filter(p=>p.pads?.length)
 if(!b||!rows.length)return box('先准备可定位的板图','<p>需要与手中电路板同版的 PCB 和焊盘位置。只有原理图或清单时，先别按图装配。</p>'+btn('去工程核对','host.next(1)','blue')+tool('如何打开 PCB？','local85'))
 return box('焊盘定位 · '+rows.length+' 个位号',(!m.ev?tool('打开实物复核清单','note','blue'):'')+btn('全板视图','dock(true)')+btn('3D 装配示意','open3D66()')+tool('照片复核','coach')+
    '<p id="checked66" aria-live="polite"></p><div class="solder66">'+rows.map(p=>solderLine101(p.ref,m.points.indexOf(p))).join('')+'</div>')
}
function ticked66(i,checked,input){
 if(i!=null){
   const ref=m.points[i]?.ref
   if(!ref||!canTick101(ref)||host.tick66(ref,checked,m.ev)===false){
     if(input)input.checked=!!ref&&canTick101(ref)&&!!m.tick[ref]
     toast('该位号或板件信息已变化，请重新核对')
     return
   }
   if(checked)m.tick[ref]=true;else delete m.tick[ref]
   suggestJoint101();assist90();guard()
 }
 const status=$('checked66')
 if(!status)return
 const eligible=m.points.filter(x=>canTick101(x.ref)),total=m.parts101?.tickTotal??eligible.length
 const done=eligible.filter(x=>m.tick[x.ref]).length
 const extra=m.points.length-total
 status.textContent=m.ev?'已核对 '+done+' / '+total+' 个位置。仅记录位置，不代表已焊好。'+(extra>0?'另有 '+extra+' 处待核对装配条件。':''):'本页可练习定位。实物检查请打开复核清单，逐个记录。'
}
function configure66(){
 const sel=$('boardSel')
 if(m.materials.length){
   sel.hidden=false
   sel.replaceChildren(...m.materials.map((x,i)=>new Option(x.name+' · '+x.refs+' 个',String(i))))
   sel.onchange=()=>{const i=+sel.value;sel.value='0';host.pickBank66(i)}
   if(m.materials.length===1)sel.hidden=true
 }else sel.onchange=()=>switchB(+sel.value)
 if(m.pos===4)ticked66()
 const step=m.step||{},material=m.materials[0],msg=[step.action,step.check].filter(Boolean).join(' ')
 if(m.ai&&material&&b&&msg&&!step.focus80){
   const refs=new Set(msg.toUpperCase().match(/[A-Z][A-Z0-9_]*\d+/g)||[])
   const chips=m.points.filter(p=>p.pads?.length&&refs.has(p.ref.toUpperCase())).slice(0,5)
   const source=document.querySelector('.source')
   if(chips.length&&source){
     const links=document.createElement('div')
     links.className='stepRefs66'
     if(window.stages110)stages110.pins(links,material.name,chips.map(p=>({ref:p.ref,click:()=>pick(p)})))
     else links.innerHTML='在 '+esc(material.name)+' 上查看　'+chips.map(pinChip66).join(' ')
     source.append(links)
   }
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
 if(window.stages110)stages110.confirm(d,name)
 else d.innerHTML='<b>切换到 '+esc(name)+'？</b><p>将使用新板图重新核对工程。同组内切板按各板单独保留教程、补充和标记。替换板组或变更工程会移除旧板记录。项目笔记保留。</p><div class="row66"><button onclick="this.closest(\'dialog\').close()">取消</button><button class="strong66" onclick="this.closest(\'dialog\').close(\'yes\')">切换并重核</button></div>'
 document.body.append(d)
 return new Promise(resolve=>{d.onclose=()=>{resolve(d.returnValue==='yes');d.remove()};d.showModal()})
}
function boardWait66(label){
 let d=$('boardDlg66')
 if(!d){
   d=document.createElement('dialog');d.className='modal66';d.id='boardDlg66';d.onclose=()=>{window.cachePick66=null;d.remove()}
   document.body.append(d)
 }
 if(window.stages110)stages110.board(d,m.title,{kind:'wait',label})
 else d.innerHTML='<div class="row66"><b>关联 PCB</b><button class="x66" aria-label="关闭" onclick="this.closest(\'dialog\').close()">×</button></div><p>'+esc(m.title)+'</p><div id="choice66"><p class="spin66">'+esc(label)+'…</p></div>'
 if(!d.open)d.showModal()
}
function boardError66(reason){
 if(!$('choice66'))return
 if(window.stages110)stages110.board($('boardDlg66'),m.title,{kind:'error',reason,
   retry:()=>host.boards66('list'),manual:()=>{finishBoards66(false);host.tool('supply')}})
 else $('choice66').innerHTML='<p>'+esc(reason)+'</p>'+btn('重新检测',"host.boards66('list')")+btn('手动补件',"finishBoards66(false);host.tool('supply')")
}
function keep80(){return !!$('keep80')?.checked}
function keep66(){return !!$('keep66')?.checked}
function boardResult66(action,r){
 const area=$('choice66')
 if(!area)return
 if(action==='list'&&!r.items?.length){boardError66('没有可见工程，请打开专业版并双击 PCB 页。');return}
 if(action==='identify'&&!r.board){boardError66('当前页没有板图，请双击 PCB 直至看到焊盘。');return}
 const active=m.materials[0],keepLive=!!m.materials.length&&m.materials.every(x=>x.origin==='live')
 const keepSnapshot=action==='snapshot'&&active?.origin==='live'&&r.items.some(x=>x.board66===active.name)
 if(action==='snapshot')window.cachePick66=r.items
 if(window.stages110){
   const show=choice=>stages110.board($('boardDlg66'),m.title,choice)
   if(action==='list')show({kind:'list',projects:r.items,identify:key=>host.boards66('identify',key)})
   if(action==='identify')show({kind:'identify',title:r.title,board:r.board,keep:keepLive,read:()=>host.boards66('read',r.key,r.board)})
   if(action==='snapshot')show({kind:'snapshot',boards:r.items,keep:keepSnapshot?active.name:undefined,choose:i=>host.boards66('use',i)})
   return
 }
 area.replaceChildren()
 const choose=(text,fn)=>{
   const next=document.createElement('button');next.className='refrow66';next.textContent=text+'  →';next.onclick=fn;area.append(next)
 }
 if(action==='list'){
    area.innerHTML='<p>仅选择与当前项目相同的工程。下一步核对活动板名。</p>'
    for(const x of r.items)choose(x.title,()=>host.boards66('identify',x.key))
 }else if(action==='identify'){
    area.innerHTML='<b>'+esc(r.title)+'</b><p>当前 PCB　'+esc(r.board)+'</p><p>请核对项目和版本。原工程只读，替换当前板图与快照列表，上传摘要前另行确认。</p>'
    if(keepLive)
      area.innerHTML+='<label><input type="checkbox" id="keep80">我已核实同一项目与版本，保留已读的其他板（同名板替换）</label>'
    choose('只读导入 '+r.board,()=>host.boards66('read',r.key,r.board))
 }else if(action==='snapshot'){
    area.innerHTML='<p>这是先前导出的板图，请核对是否属于同一项目。选择起始板，其他板可从顶栏切换。</p>'
    if(keepSnapshot){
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

// This tally is a what-if calculation. It never changes single-board stock
// or solder marks. Only merge a complete model + label + catalog ID match.
function tally101(boards,counts){
 const chosen=[],items=new Map(),held=[]
 let units=0,parts=0,groups=0
 if(counts.length!==boards.length||counts.some(n=>!Number.isSafeInteger(n)||n<0||n>99))return null
 for(const [i,n] of counts.entries()){
   if(!n)continue
   const b=boards[i]
   units+=n
   chosen.push(b.name+' × '+n)
   for(const [j,g] of b.items.entries()){
     const label=String(g.label).trim().replace(/\s+/g,' ')
     const origin=b.name+' × '+n+' · '+(g.refs.join('、')||'位号待核')
     if(g.reason||!Number.isSafeInteger(g.count)||g.count<1||g.count!==g.refs.length){
       held.push({label,origin,reason:g.reason||'数量待核'});continue
     }
     const code=label.match(/ (C[1-9]\d{0,9})$/)?.[1]
     const key=code&&g.model&&label.startsWith(g.model+' ')?JSON.stringify([code,g.model,label]):i+'-'+j
     if(!items.has(key))items.set(key,{label,count:0,from:[]})
     const entry=items.get(key)
     entry.count+=n*g.count;entry.from.push(origin)
     parts+=n*g.count;groups++
   }
 }
 if(!units)return null
 const order=[...items.values()].sort((a,b)=>b.from.length-a.from.length)
 const merged=groups-items.size
 const title=units+' 块板 · '+order.length+' 项 · '+parts+' 件'+(merged?' · 合并 '+merged+' 组':'')
 const warning='按所选板数计算单次装配用量，不扣除库存。未核项目、板外辅料和备件另计。'
 const text=['板件 · '+chosen.join('，'),title,warning,...order.map(x=>'× '+x.count+'  '+x.label+'  ['+x.from.join(' / ')+']'),
   ...held.map(x=>'不计入 · '+x.origin+' · '+x.label+' · '+x.reason)].join('\n')
 return {title,order,units,parts,merged,held,text,warning}
}
function combineDialog101(){
 const entries=m.boards80,ev=m.ev
 if(entries?.length<2||!ev||document.querySelector('.combine101'))return
 const dialog=document.createElement('dialog')
 dialog.className='combine101'
 dialog.setAttribute('aria-labelledby','combineHeading101')
 const save=counts=>{
   if(!host.quantities101(ev,counts))return false
   entries.forEach((entry,i)=>entry.quantity=counts[i])
   dialog.close();toast('已记住板数，单板勾选保持不变')
   return true
 }
 dialog.onclose=()=>dialog.remove()
 if(window.stages110){
   stages110.combine(dialog,{
     boards:entries.map(r=>({name:r.name,quantity:r.quantity,role:role92(r)})),
     tally:counts=>tally101(entries,counts),current:()=>dialog.open&&ev===m.ev,
     save,close:()=>dialog.close()
   })
   document.body.append(dialog);dialog.showModal();return
 }
 dialog.innerHTML='<header><h3 id="combineHeading101">一起核对物料</h3><button data-close>关闭</button></header>'+
   '<p>只选一起装的板。互斥版本填 0，板数按实际要组装的数量填。</p>'+
   '<div class="boards101">'+entries.map((r,i)=>'<label><span>'+esc(role92(r))+'</span><input type="number" min="0" max="99" step="1" value="'+r.quantity+'" aria-label="'+esc(r.name)+' 组装块数"></label>').join('')+'</div>'+
   '<strong role="status"></strong><div class="review101"></div><div class="copy101" hidden></div><footer><button data-copy>复制合购单</button><button class="blue" data-save>记住板数</button></footer>'
 const $d=q=>dialog.querySelector(q)
 let counts,summary
 function recalc(){
   counts=[...dialog.querySelectorAll('input')].map(x=>x.valueAsNumber)
   summary=tally101(entries,counts)
   $d('[role=status]').textContent=summary?.title||'请至少选择一块板，每项填写 0 到 99 的整数。'
   $d('[data-copy]').disabled=!summary||!summary.parts
   $d('[data-save]').disabled=!summary
   $d('[data-copy]').textContent='复制合购单'
   $d('.copy101').hidden=true
   $d('.review101').innerHTML=summary?
     '<small>'+esc(summary.warning)+'</small>'+
     summary.held.map(x=>'<div class="hold101"><b>暂不计入 · '+esc(x.label)+'</b><small>'+esc(x.origin)+' · '+esc(x.reason)+'</small></div>').join('')+
     summary.order.map(x=>'<div><b>× '+x.count+'　'+esc(x.label)+'</b><small>'+esc(x.from.join(' / '))+'</small></div>').join(''):''
   $d('.review101').scrollTop=0
 }
 $d('[data-copy]').onclick=async()=>{
   const text=summary?.text
   if(!text||ev!==m.ev)return
   try{
     await navigator.clipboard.writeText(text)
     if(summary?.text===text)$d('[data-copy]').textContent='已复制'
   }catch{
     if(summary?.text!==text||!dialog.open)return
     const field=document.createElement('textarea')
     field.readOnly=true;field.value=text
     const box=$d('.copy101');box.replaceChildren('按 Ctrl+C 复制',field);box.hidden=false
     field.select()
   }
 }
 $d('[data-save]').onclick=()=>{
   if(!summary||!save(counts))$d('[role=status]').textContent='板件已经更新，请重新核对。'
 }
 $d('[data-close]').onclick=()=>dialog.close()
 dialog.oninput=recalc
 document.body.append(dialog)
 recalc();dialog.showModal()
}
