let spaceKey='',spaceSeq=0,spaceTimer=0,spaceQueue=Promise.resolve(),spaceLoading=false
const spaceUI=globalThis.space110
let cart={values:{},sources:{}}
let boardWork={},incidentLog=[],lastUI='',spaceEpoch110=0,spaceTurn110=false,listRequest110=0,spaceRepair110=false
function spaceReset(){
 spaceEpoch110++;listRequest110++;spaceRepair110=false
 clearTimeout(spaceTimer)
 saveNotice101('')
 spaceKey='';spaceSeq=0;cart={values:{},sources:{}};boardWork={};incidentLog=[];lastUI=''
 $('spaceStatus').textContent='尚未保存'
}
// Local-only purchase decisions. Keep identifiers independent of row order.
function fitPanel(body,btn,k){
 const panel=el('section','','evidenceCard fitReview')
 panel.append(el('h2','焊盘与电路核对'),el('p','按位号对照原理图与铜箔。尺寸单位为毫米，中心距差异不等于无法焊接。未验证实物、机械公差和外壳。'))
 const cards=[]
 for(const board of data.coverage?.boards||[]){
  const local=cart.geometry?.[board.standard]
  const fits=board.standard?local?.rows:board.fit
  if(board.standard&&!board.name.includes('定位板')){
   panel.append(btn((local?'更换':'补充')+' PCB 源文件 · '+board.name,async()=>{
    const current=data,r=await api.fit_file()
    if(current!==data||!r)return
    if(r.error){alert(r.error);return}
    if(!confirm('请确认 '+r.name+' 对应当前版本 '+board.name+'，仅本机分析。'))return
    cart.geometry??={};cart.geometry[board.standard]=r;wizard();spaceChanged()
   }))
   if(local)panel.append(btn('补充 Protel 原理图网表',async()=>{
    const original=data,res=await api.fit_net(local.inventory?Object.keys(local.inventory):local.rows.map(f=>f.ref))
    if(!res||original!==data||local!==cart.geometry?.[board.standard])return
    if(res.error){alert(res.error);return}
    if(!confirm('确认 '+res.name+' 与 '+local.name+' 是同一硬件版本？'))return
    local.network=res;wizard();spaceChanged()
   }))
   if(local)panel.append(btn('解除板图关联',()=>{delete cart.geometry[board.standard];wizard();spaceChanged()}))
  }
  for(const f of fits||[]){
   const row=el('details','')
   const title=board.tag+' · '+f.ref+' · '+(f.code||'无料号')
   row.append(el('summary',title+'　需核对'),el('p',f.geometry))
   if(f.pads.length)row.append(el('small','矩形焊盘宽 × 高（mm） '+f.pads.join('、')))
   const sch=local?.network?.nets?.[f.ref]||f.sch
   if(local?.network){
    const equal=Object.keys(sch).length&&Object.keys(sch).length===Object.keys(f.pcb).length&&Object.entries(sch).every(([n,v])=>f.pcb[n]===v)
    row.append(el('b',equal?'本机网表与 PCB 端点同名':'本机网表缺项或网络名称不同，需手工核实'))
   }
   for(const [name,table] of [['原理图',sch],['PCB',f.pcb]]){
    row.append(el('p',name+' · '+(Object.entries(table).map(([n,v])=>n+'→'+v).join('　')||'无独立记录')))
   }
   for(const note of f.checks)row.append(el('p',local?.network?note.replace('仅有 PCB，未取得原理图。','').replace('缺少同位号的双侧网络记录','以本机补充网表为准'):note,'pending'))
   if(f.tip)row.append(el('p','AI 提醒 · '+f.tip))
   if(f.code==='C165948')row.append(el('p','3D 模型候选 · TYPE-C-31-M-12，需对照实物，未计入待购。'))
   if(f.code)row.append(btn('核对商城与手册 ↗',()=>api.product_link(f.code)))
   row.open=cards.length===0;cards.push(row);panel.append(row)
  }
 }
 if(!cards.length)panel.append(el('small','没有可核实的重点位号。旧项目可重新读取公开工程。'))
 body.append(panel)
}
function inferKeyboard(q,geo,known){
 if(!q?.matrix||!geo?.network?.nets)return null
 const inv=geo.inventory,sch=geo.network.nets,chip=Object.values(sch.U1||{})
 const same=ref=>{
  const a=inv[ref]?.nets,b=sch[ref]
  return a&&b&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>a[k]===b[k])
 }
 const sw=Object.keys(inv).filter(s=>/^SW\d+$/.test(s))
 if(!same('U1')||!sw.length||sw.length!==Object.keys(q.matrix).length||!q.plate)return null
 const matrix=new Set()
 for(const s of sw){
  const d='D'+s.slice(2)
  if(!same(s)||!same(d)||!known.has(d)||!inv[s].pkg.includes('轴座'))return null
  const a=sch[s],b=sch[d]
  if(!a[4]||a[4]!==b[2]||!/^ROW\d+$/.test(a[3])||!/^COL\d+$/.test(b[1])||!chip.includes(a[3])||!chip.includes(b[1]))return null
  matrix.add(a[3].slice(3)+','+b[1].slice(3))
 }
 if(matrix.size!==sw.length||![...matrix].every(x=>q.matrix[x]))return null
 const dims=Object.values(q.matrix).map(v=>v.join('x'))
 if(dims.some(v=>!['1x1','2x1','1x2'].includes(v)))return null
 const rgb=Object.keys(inv).filter(s=>/^RGB\d+$/.test(s))
 let chain=q.reverse&&rgb.length===q.led&&q.led===sw.length&&chip.includes('RGB')
 for(let i=1;i<=rgb.length&&chain;i++){
  const ref='RGB'+i,a=sch[ref]
  chain=same(ref)&&inv[ref].pkg.includes('3332')&&a[1]==='VCC'&&a[3]==='GND'&&a[4]&&a[4]===(i===1?'RGB':sch['RGB'+(i-1)][2])
 }
 return {sw,rgb,chain,one:dims.filter(x=>x==='1x1').length,h:dims.filter(x=>x==='2x1').length,v:dims.filter(x=>x==='1x2').length}
}
async function importBoardList(board){
 const id=board.standard
   const original=data, res=await api.standard_file()
   if(original!==data||!res)return
   if(res.error){alert(res.error);return}
   if(!confirm('将 '+res.name+' 的 '+res.lines.length+' 行关联至 '+board.name+'？请确认来自同一版 PCB。不会上传或替代制板文件。'))return
   cart.sources[id]=res;revised('已导入本地物料表');wizard();spaceChanged()
}
function drawShopping(body,btn,k){
 let keyboard=false
 fitPanel(body,btn,k)
 const panel=el('section','','evidenceCard shopping'),summary=el('strong',''),rows=el('div','')
 panel.append(el('h2','整机物料清单'),el('p','一台用量按上方板数计算。先核对版次、选装和外购物料，库存填实际可用数量。仅在本机保存。'),summary)
 panel.append(el('p','以作者资料为主 · 建议是可选思路，待核表示缺证据，警告表示已发现具体冲突。功能分组由 AI 推断。'))
 const all=[], seen=new Set()
 const guide=el('p','功能判断仅供参考。待核项不计入待购，已有数量从用量中扣减。外购数量请对照引文和单位复核。')
 panel.append(guide)
 const goals=el('div','','goalPicker')
 goals.style.cssText='display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:14px 0;padding:14px;border:1px solid #8299ac66;border-radius:12px'
 goals.append(el('strong','想实现哪些功能？'))
 const modes=new Map()
 cart.features??={}
 const goalNames=new Set([...(k.materials||[]),...(k.lines||[]),...(k.preview||[])].flatMap(r=>r.usage?.need==='功能'?r.usage.features:[]))
 const changed=()=>{refresh();body.dispatchEvent(new Event('scopechange'));spaceChanged()}
 if(spaceUI)spaceUI.goals(goals,goalNames,cart.features,modes,changed)
 else {
 for(const name of goalNames){
  const label=el('label',''), box=el('input','')
  box.type='checkbox';box.checked=cart.features['f:'+name]!==false
  box.style.cssText='width:auto;height:auto;margin-right:6px'
  label.append(box,document.createTextNode(name))
  modes.set(name,box);goals.append(label)
  box.onchange=()=>{cart.features['f:'+name]=box.checked;changed()}
 }
 if(modes.size){
  for(const [label,on] of [['仅基础',false],['全部功能',true]])goals.append(btn(label,()=>{
   for(const [name,box] of modes){box.checked=on;cart.features['f:'+name]=on}
   changed()
  }))
 }else goals.append(el('span','未识别到可单独取舍的功能'))
 }
 panel.append(goals,el('p','基础与选配为 AI 推断。取消功能只暂停对应采购，不代表能省焊板上器件。点开合并依据可核对原文。'))
 const filters=['全部物料','待确认','需购买','选配','自备','不装','已有库存','功能已关闭','基础需要','用途待核']
 const filterHost=el('span',''), filter=spaceUI?spaceUI.filter(filterHost,filters,refresh):el('select','')
 if(!spaceUI){
  filter.setAttribute('aria-label','筛选物料')
  for(const label of filters)filter.add(new Option(label,label))
  filter.onchange=refresh
 }
 panel.append(spaceUI?filterHost:filter)
 const statuses=['需购买','待确认','选配','自备','不装']
 function add(key,name,detail,qty,initial,reason,part=null,usage=null,selection=null){
  if(seen.has(key))return
  seen.add(key)
  const fitHold=part&&(data.coverage?.boards||[]).some(b=>(b.fit||cart.geometry?.[b.standard]?.rows||[]).some(f=>f.code&&f.code===part[2]))
  if(selection?.hold&&initial==='需购买')initial='待确认'
  if(usage?.conflict)initial='待确认'
  if(fitHold&&initial==='需购买')initial='待确认'
  const saved=cart.values[key]||{},line=el('div','','buyLine')
  const want=qty??saved.need??'',stock=saved.have??0
  const {info,choice,have,need,out}=spaceUI?spaceUI.buyLine(line,name,statuses,want,stock,qty!=null):
   {info:el('div',''),choice:el('select',''),have:el('input',''),need:el('input',''),out:el('b','')}
  info.append(el('b',name),el('small',detail),el('small',reason))
  if(!spaceUI){
  for(const state of statuses)choice.add(new Option(state,state))
  choice.setAttribute('aria-label',name+' 采购状态')
   for(const [input,label,v] of [[need,'用量',want],[have,'已有',stock]]){
   input.type='number';input.min=0;input.max=999999;input.step=1;input.value=v;input.placeholder='待核'
   input.setAttribute('aria-label',name+label)
  }
  need.readOnly=qty!=null
  }
  choice.value=statuses.includes(saved.state)?saved.state:initial
  if(fitHold&&choice.value==='需购买'&&saved.fitCode!==part[2])choice.value='待确认'
  const slot=el('div','','productSlot')
  if(part)info.append(slot)
  const badge=el('small','','goalBadge')
  badge.style.cssText='display:block;font-weight:600;color:inherit;margin:4px 0'
  info.prepend(badge)
  if(usage){
   const evidence=el('details','','groupEvidence')
   evidence.append(el('summary','查看依据 · '+usage.sources.length+' 条线索'),el('p',usage.reason))
   for(const quote of usage.sources)evidence.append(el('small',quote))
   info.append(evidence)
  }
  if(selection){
   const grade=el('small',selection.level||'建议')
   grade.style.cssText='font-weight:700;color:'+({'警告':'#cb4434','待核':'#aa640a','建议':'#11756b'}[selection.level]||'inherit')
   info.prepend(grade)
   if(selection.author)badge.after(el('small','作者资料 · '+selection.author))
   if(selection.alternative)info.append(btn('另选思路 · '+selection.alternative+'（非原件）',()=>api.module_link(selection.alternative)))
   if(selection.model){
    info.append(el('small','选型建议 · '+selection.model+(selection.code?' · '+selection.code:'')))
    info.append(btn('查看候选商品 ↗',()=>selection.module?api.module_link(selection.module):api.product_link(selection.code)))
   }
   for(const note of selection.notes)info.append(el('small',note,'pending'))
   if(selection.estimate&&!need.value&&saved.need==null)need.value=selection.estimate
   if(selection.hold&&choice.value==='需购买')choice.value='待确认'
   if(selection.blocked||selection.model){
    if(choice.value==='需购买')choice.value='待确认'
    if(selection.blocked||selection.code)part=null
   }
  }
  const entry={key,name,detail,choice,need,have,out,reason,part,slot,usage,badge,selection}
  all.push(entry)
  function update(){
   cart.values[key]={fitCode:fitHold&&choice.value==='需购买'?part[2]:null,approved:choice.value==='需购买'&&entry.product?.code||false,state:choice.value,have:have.value,need:qty==null?need.value:undefined}
   refresh();spaceChanged()
  }
  choice.onchange=()=>{
   if(choice.value==='需购买'&&selection?.hold){
    entry.reviewed=confirm('此项存在未解决的冲突。仅将你自行核实的物料加入本次采购草稿？原警告将保留，不代表可以接线或上电。')
    if(!entry.reviewed)choice.value='待确认'
   }
   if(choice.value==='需购买'&&entry.product&&(fitHold||entry.product.warning)&&!confirm('已对照规格、封装及原图，确认将 '+entry.product.code+' 列入待购？'))choice.value='待确认'
   update()
  }
  need.oninput=have.oninput=update
  if(!spaceUI){
  line.append(info,choice)
  for(const [label,input] of [['用量',need],['已有',have]]){const l=el('label',label);l.append(input);line.append(l)}
   line.append(out)
  }
  rows.append(line)
 }
 function refresh(){
  let sum=0,types=0,held=0,off=0
  for(const r of all){
   const state=r.choice.value
   const u=r.usage,feature=u?.need==='功能'&&u.features.length>0
   const paused=feature&&!u.features.some(n=>modes.get(n)?.checked)
   const scope=feature?u.features.join(' / '):u?.need==='基础'?'基础需要':'用途待核'
   r.badge.textContent=(paused?'暂停 · ':'')+scope+(u?.conflict?' · 数量冲突':'')
   const hide=filter.value==='功能已关闭'?!paused:['基础需要','用途待核'].includes(filter.value)?scope!==filter.value:filter.value==='已有库存'?!(Number(r.have.value)>0):filter.selectedIndex>0&&filter.value!==state
   r.choice.closest('.buyLine').style.display=hide?'none':''
   r.paused=paused;r.scope=scope;r.choice.disabled=!!paused
   if(paused){r.count=0;r.out.textContent='已暂停';r.out.className='pending';off++;continue}
   const valid=(!r.selection?.hold||r.reviewed)&&!r.usage?.conflict&&r.need.value!==''&&r.have.value!==''&&r.need.checkValidity()&&r.have.checkValidity()&&Number(r.need.value)>0
   const pending=['待确认','选配'].includes(state)||(state==='需购买'&&!valid)
   const n=state==='需购买'&&valid?Math.max(0,r.need.value-r.have.value):0
   r.out.textContent=r.selection?.hold&&!r.reviewed&&pending?'先核冲突':pending?'未计入':state!=='需购买'?state:n?'购 '+n:'已备齐'
   r.out.className=pending?'pending':''
   r.count=n
   if(pending)held++
   if(n)types++
   sum+=n
  }
  summary.textContent='警告 '+all.filter(r=>!r.paused&&r.selection?.level==='警告').length+' 项 · 待购 '+types+' 行 · '+sum+' 件　/　待核与选配 '+held+' 行 · 功能暂停 '+off+' 行 · 归并 '+(k.mergedClaims||0)+' 条线索 · 合并 '+(k.skuGroups||0)+' 行同料号'
 }
 const standard=data.coverage?.boards?.filter(b=>b.standard&&!b.name.includes('定位板')&&(!autoSelection()||autoSelection().chosen.some(x=>x.tag===b.tag)))||[]
 for(const board of standard){
  const id=board.standard,local=cart.sources[id],mult=k.boards.find(x=>x.tag===board.tag)?.qty||0
  panel.append(btn((local?'更换':'导入')+' '+board.name+' 的标准版文件',async()=>{
   await importBoardList(board)
  }))
  if(!local){panel.append(el('p','缺少电路板物料表。支持本地 PCB JSON、CSV、TSV 或 XLSX。下方外购提示不能替代完整 BOM。'));continue}
  panel.append(el('p','本机补充 · '+local.name+' · '+local.note),btn('解除文件关联',()=>{delete cart.sources[id];revised('已解除物料表');wizard();spaceChanged()}))
  panel.append(el('p','已读 '+local.lines.length+' 行 · 单板 '+local.lines.reduce((s,r)=>s+r.qty,0)+' 个装位。仅核对表内内容，仍需确认结构件及其他表外件。'))
  const targets=data.firmware?.entries?.filter(e=>e.chip&&local.lines.some(r=>r.name.toUpperCase()===e.chip.toUpperCase()))||[]
  for(const t of targets)panel.append(el('p',t.name+' · 文件目标与所选 BOM 的 '+t.chip+' 相符，仍未核对板版和引脚。'))
  const geo=cart.geometry?.[id]
  if(geo?.inventory){
   const known=new Set(local.lines.flatMap(x=>x.refs.split(','))),gap=new Map()
   let total=0,hits=0
   for(const [ref,item] of Object.entries(geo.inventory)){
    const net=geo.network?.nets?.[ref]
    for(const [pin,v] of Object.entries(item.nets)){
     total++;if(net?.[pin]===v)hits++
    }
    if(!known.has(ref)){
     const pkg=item.pkg||'封装未知'
     if(!gap.has(pkg))gap.set(pkg,[])
     gap.get(pkg).push(ref)
    }
   }
   if(geo.network)panel.append(el('p','按位号、脚号、网名核对 · PCB 已连接端点 '+hits+' / '+total+' 对应。仅统计 PCB 侧有网名的焊盘。'))
   if(gap.size)panel.append(el('strong','PCB 比 BOM 多出 '+[...gap.values()].flat().length+' 个位置。核对选装、套件及已有配件，避免漏买或重复购买。'))
   const plan=inferKeyboard(k.keyboard,geo,known)
   const handled=new Set()
   if(mult&&plan){
    keyboard=true
    const {sw,rgb,chain,one,h,v}=plan
    panel.append(el('h2','数字键盘 · '+sw.length+' 键'),el('p','矩阵、二极管与 QMK / VIA 键位对应。按原热插拔方案补齐轴座。键帽和轴体按单件计，套装按覆盖数量填库存。'))
    const lit=chain&&!!cart.backlight
    if(sw.length===17&&one===14&&h===1&&v===2)panel.append(el('p','核对 17 键小键盘套装：0 为横向 2U，＋ 和 Enter 为纵向 2U。轴座、轴体和键帽是三类不同物料。'))
    if(chain){
     panel.append(btn(lit?'已选全灯 · 改为无灯':'已选无灯 · 改为全灯',()=>{cart.backlight=!lit;wizard();spaceChanged()},'primary'),el('p','RGB 独立串联，基础输入可省整串。全灯需核引脚方向与供电，勿跳装中间灯珠。'))
    }
    function part(key,title,desc,count,state='需购买',why='全键输入 · 核对轴座、定位板及轴体兼容性'){
     add(JSON.stringify([id,'keypad',key]),title,desc,count==null?null:count*mult,state,why)
    }
    const missing=refs=>refs.filter(r=>!known.has(r))
    const sockets=missing(sw)
    sw.forEach(r=>handled.add(r))
    if(sockets.length)part('socket','无灯凯华轴座',sockets.join('、'),sockets.length)
    if(chain){
     rgb.forEach(r=>handled.add(r))
     const leds=missing(rgb)
     if(leds.length){
      part('led'+lit,'WS2812 反贴 3332',leds.join('、')+' · '+leds.length+' 个灯位',lit?leds.length:0,lit?'需购买':'不装','灯效选装 · 核实反贴方向及脚序')
      const last=all[all.length-1]
      if(!lit){last.choice.value='不装';last.choice.disabled=true}
     }
    }
    part('switch','机械轴体','匹配凯华轴座、定位板和键帽十字柱，逐键一颗',sw.length)
    for(const [size,n] of [['1U',one],['横向 2U',h],['纵向 2U',v]])if(n)part(size,size+' 键帽','按键盘配列核对字符、行高和卫星轴孔距',n)
    if(h+v)part('stab','2U 定位板卫星轴','每个大键一套，避免 PCB 安装式与轴座冲突',h+v)
    part('pcb','主电路板',board.name+' · 使用一块，打样起订量另核',1,'待确认','先核对 Gerber、板厚和定位板配合')
    part('case','外壳','按外壳 STL 打印，核 USB 开口',1,'待确认','结构件 · 已有外壳可自备')
    part('plate','定位板','打印和另行制板二选一，勿重复购买',1,'待确认','结构件 · 与上方定位板为同一件')
    const measured=data.url==='https://oshwhub.com/lan_23333/rp2040-pad'&&k.keyboard.inserts&&sw.length===17
    if(k.keyboard.inserts){
     part('insert','M2×3.5×3 热熔螺母','按外壳柱位复核',measured?3:null,'待确认',measured?'按本次作者 STL 的 3 处螺母柱估算，改版需重测':'数量按外壳核对')
     part('screw','M2 螺丝','按板厚、柱高和有效牙深选长度',measured?3:null,'待确认','装配推测 · 长度未确认')
    }
    part('foot','防滑脚垫','作者要求自备，按底面布局定数量',null,'自备','外壳配件')
    part('cable','USB-C 数据线','支持传数据，已有可复用',1,'自备','调试和使用')
   }
   if(mult)for(const [pkg,refs] of gap){
    const rest=refs.filter(r=>!handled.has(r))
    if(rest.length)add(JSON.stringify([id,pkg,rest]),pkg,rest.join(', '),rest.length*mult,'待确认','PCB 有位号，BOM 未列 · 装位数不等于必购数')
   }
  }
  if(!mult)panel.append(el('p','先设置该板数量，再重算。'))
  else for(const r of local.lines)add(JSON.stringify([id,local.digest,r.refs]),r.name,r.detail+' · '+r.refs,r.qty*mult,r.complete?'需购买':'待确认',((geo?.rows||[]).some(f=>f.ref===r.refs&&f.code==='C165948')?'候选 C165948，定位孔与手册不同，勿直接下单。':'')+'本地文件 · 按 '+mult+' 块试算，复核型号及选装',[r.name,r.detail.split(' · ')[0],r.code||''])
 }
 const previews=k.preview||[]
 if(previews.length){
  for(const tag of new Set(previews.map(x=>x.tag))){
   const selected=previews.filter(x=>x.tag===tag)
   panel.append(btn('按 '+tag+' 单份用量填空（仍待核）',()=>{
    if(!confirm('仅给该来源的空白用量填入一份数量。请先核实版本、装位和板数。不会自动标为需购买。'))return
    for(const x of selected){
     const r=all.find(t=>t.key===JSON.stringify(['preview',x.tag,x.detail,x.name]))
     if(r&&!r.need.value&&!r.paused){r.need.value=x.qty;r.need.oninput()}
    }
   }))
  }
 }
 for(const x of previews){
  add(JSON.stringify(['preview',x.tag,x.detail,x.name]),x.name,x.tag+(x.attachment?' · 附件列出 ':' · 单板 ')+x.qty+' 件 · '+x.detail,null,'待确认',x.attachment?'作者附件 · 版本与板数待核，导入工程时勿重复购买':'板数未定，调整上方板数后按整机重算',x.product?.[2]?.match(/^C[1-9]\d+$/)?x.product:null,x.usage)
 }
 for(const r of k.lines){
  const refs=r.parts.map(p=>p.split(' ×')[0]).join('、')
  const omit=r.parts.every(p=>{const ref=p.split(' ×')[0].split(' ')[1];return /^[A-Z]+\d+$/.test(ref)&&k.boards.length===1&&k.holds.some(h=>h.trim().startsWith(ref+' |')&&/不焊接/.test(h))})
  const name=/\\n/.test(r.model)?'连接器':r.model||r.spec||'未知器件'
  const detail=[r.code,r.pkg,r.spec!==name&&!/\\n/.test(r.spec)?r.spec:'',refs,...(r.variants||[])].filter(Boolean).join(' · ')
  const hold=k.circuit?.connectors?.find(x=>x.status==='hold'&&r.parts.some(p=>p.startsWith(x.tag+' ')&&x.refs.split(',').some(v=>p.split(' ×')[0].slice(x.tag.length+1).split(/[,，、 ]+/).includes(v))))
  add(JSON.stringify([refs,r.code,r.model,r.pkg,r.spec])+(hold?'verify32':''),name,detail,r.qty,hold?'待确认':omit?'不装':r.optional?'选配':r.check?'待确认':'需购买',hold?'接口待核 · '+hold.reason:omit?'作者标注不焊接 · 另核实外接件':r.optional?'按作者选装条件确认':r.variants?'同料号不同写法，已按位号合计，先核对封装':r.check?'核对型号和封装':'工程 BOM',[r.model||r.spec,r.pkg,r.code||''],r.usage,r.selection)
 }
 if(k.holds.some(h=>/屏幕排针座.*不焊接/.test(h)))add('screen-check','显示屏本体','不焊排针座不代表无需屏幕。核对屏幕尺寸、排线与作者实物。',null,'待确认','与下方显示屏线索合并核对，勿重复买')
 for(const x of (k.materials||k.extras).filter(x=>['外购','防重','工具'].includes(x.kind))){
  if(keyboard&&x.kind!=='工具'&&/螺母|脚垫|卫星轴|轴体|轴座|键帽|3332|RP2040|SOD-123/i.test(x.text))continue
  const key=JSON.stringify([x.kind,x.quote,x.item||x.text])
  const label=x.kind==='防重'?'需对照，暂不加购':x.kind==='工具'?'工具':x.necessity==='必需'?'AI 判断基础功能需要':x.necessity==='选配'?'作者选配线索':'待核用途'
  const description=[label,x.role,x.item!==x.text?x.text:'',x.unit?'单位 '+x.unit:''].filter(Boolean).join(' · ')
  add(key,x.item||x.text.split('，')[0],description,null,x.kind==='工具'?'自备':x.kind==='外购'&&x.necessity==='选配'?'选配':'待确认',(x.audit?'独立补查 · ':'')+x.ref+' · '+x.quote,null,x.usage,x.selection)
  if((x.kind!=='防重'||x.usage?.sources?.length>1)&&x.amount_hint&&all.at(-1)?.key===key&&cart.values[key]?.need==null)all.at(-1).need.value=x.amount_hint
 }
 refresh()
 let loadingProducts=true
 const cards=async(online=false)=>{
  const targets=all.filter(x=>x.part)
  if(!targets.length){loadingProducts=false;return}
  try{
   const list=await api.product_cards(targets.map(r=>r.part),online)
   if(!panel.isConnected)return
   let count=0,pics=0,candidates=0
   list.forEach((p,i)=>{
    const r=targets[i],slot=r.slot
    slot.replaceChildren()
    if(p.warning)slot.append(el('small',p.warning,'pending'))
    if(!p.code){
     if(p.missing&&r.choice.value==='需购买')r.choice.value='待确认'
     return
    }
    r.product=p;count++
    if(p.suggested)candidates++
    if(p.photo){
     const image=el('img','');image.src=p.photo;image.alt=p.model+' 商城参考图';image.width=image.height=76
     image.loading=targets.length<50?'eager':'lazy';image.onerror=()=>image.replaceWith(el('small','图片未载入，请看商城原页'));slot.prepend(image);pics++
    }
    const label=(p.suggested?'候选 · ':'原料号 · ')+p.code+' · '+p.model
    slot.append(el('b',label),el('small',p.brand+' · '+p.package+' · '+p.spec))
    const hint=cart.tips?.[p.code]||p.tip
    if(hint)slot.append(el('small','AI 核对提示 · '+hint))
    slot.append(btn('LCSC 商品页 ↗',()=>api.product_link(p.code)))
    if(p.warning&&r.choice.value==='需购买'&&cart.values[r.key]?.approved!==p.code){
     r.choice.value='待确认'
    }
   })
   summaryInfo.textContent='商品资料 '+count+' 行 · 参考图 '+pics+' 行 · 推测料号 '+candidates+' 行。按外观不能判断电气规格。'
   refresh()
  }catch{summaryInfo.textContent='商品资料暂不可用，保留原始清单。'}finally{loadingProducts=false}
 }
 const summaryInfo=el('small','正在核对本机商品资料…')
 panel.append(summaryInfo,btn('补查商城',async()=>{
  if(!confirm('向 LCSC 查询缺少缓存的商品编号，仅发送编号。继续吗？'))return
  await cards(true)
 }),btn('AI 核对商品',async()=>{
  const codes=[...new Set(all.map(r=>r.product?.code).filter(Boolean))]
  if(!codes.length||!confirm('发送 '+codes.length+' 款公开商城商品的编号、型号、封装和属性给 OpenCode Go，不含本机文件。继续吗？'))return
  const original=cart
  summaryInfo.textContent='正在复核商品规格…'
  try{
   const result=await api.product_review(codes)
   if(cart!==original)return
   if(!result?.notes)throw Error()
   cart.tips={...cart.tips,...result.notes};spaceChanged();await cards()
  }catch{summaryInfo.textContent='AI 复核未完成，原表不变。'}
 }))
 cards()
 const copy=btn('复制待购条目',async()=>{
  if(loadingProducts)return
  const lines=all.filter(r=>r.count).map(r=>r.name+' · '+r.detail+' × '+r.count+(r.product?' · '+r.product.model+' '+r.product.url:''))
  if(!lines.length){liveButton110(copy).textContent='暂无可复制条目';return}
  try{await navigator.clipboard.writeText(['采购草稿 · '+data.title,summary.textContent,...lines].join('\n'));liveButton110(copy).textContent='已复制待购条目'}
  catch{
   if(spaceUI)return spaceUI.copyFallback(panel,lines.join('\n'))
   const t=el('textarea','');t.value=lines.join('\n');panel.append(t);t.select()
  }
 })
 const exportPlan=btn('导出当前方案 CSV',()=>{
  const quote=v=>{const t=String(v??'');return '"'+(/^[\s]*[=+@-]/.test(t)?"'":"")+t.replaceAll('"','""')+'"'}
  const fields=[['用途（推断）','物料','用量','已有','待购数量','采购状态','规格或单板明细','依据','商品参考','合并来源','候选型号','用量与选型说明']]
  for(const r of all.filter(r=>!r.paused)){
   fields.push([r.scope,r.name,r.need.value,r.have.value,r.count||'',r.selection?.hold&&!r.reviewed&&r.out.textContent==='先核冲突'?'先核冲突':r.out.textContent==='未计入'?'待核 · '+r.choice.value:r.choice.value,r.detail,r.reason,r.selection?.url||r.product?.url||'',r.usage?.sources.join(' / '),r.selection?.model||r.product?.model||'',r.selection?.notes.join(' / ')])
  }
  const counts=new Map()
  for(const line of fields.slice(1)){
   if(line[8]&&line[2])counts.set(line[8],(counts.get(line[8])||0)+Number(line[2]))
  }
  const shown=new Set()
  fields[0].push('同链接用量合计（首行显示，非下单量）','提示级别','作者依据','另选思路（非原件）')
  let activeIndex=0;const included=all.filter(r=>!r.paused)
  for(const line of fields.slice(1)){
   const url=line[8]
   line.push(url&&!shown.has(url)?counts.get(url)||'':url?'已计入同链接首行':'')
   const info=included[activeIndex++].selection
   line.push(info?.level||'待核',info?.author||'',info?.alternative||'')
   shown.add(url)
  }
  const uri=URL.createObjectURL(new Blob(['\uFEFF'+fields.map(line=>line.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
  const anchor=el('a','');anchor.href=uri;anchor.download='ForgeLab-用料核对.csv';anchor.click();setTimeout(()=>URL.revokeObjectURL(uri),30000)
 })
 panel.append(copy,exportPlan,rows)
 body.append(panel)
}

function rememberBoard(){
 if(publicTag&&linkedBoard)boardWork[publicTag]={checks:window.pcbChecks?.()||[],purchase,selectionOK}
}
function spaceSnapshot(){
 rememberBoard()
 return {cart,pos,stage,verified,notes,done:[...checked],guided,additions:localDocs(),boardWork,publicTag:cart.material46?.evidence?.tag87??(cart.material46?.evidence?'':publicTag),incidentLog}
}
function spaceChanged(){
 if(!liveId||active||switching||spaceLoading||!data.groups)return
 changeCount101++
 if(closeGate101&&window.flushResult101==='saved')window.flushResult101='changed'
 clearTimeout(spaceTimer)
 spaceTimer=setTimeout(()=>saveSpace(),360)
}
function saveNotice101(message,code=''){
 let panel=$('saveNotice101')
 if(!message){if(panel)spaceUI?.unmount110(panel);panel?.remove();return}
 if(!panel){
  panel=el('section','');panel.id='saveNotice101';panel.setAttribute('role','alert')
  document.body.append(panel)
 }
 if(spaceUI)return spaceUI.saveNotice(panel,message,code==='concurrent',saveSpace)
 panel.replaceChildren(el('strong','进度尚未保存'),el('span',message))
 const retry=el('button',code==='concurrent'?'另存一份':'重试保存')
 retry.onclick=async()=>{
  retry.disabled=true
  try{await saveSpace(code==='concurrent')}finally{retry.disabled=false}
 }
 panel.append(retry)
}
window.saveNotice101=saveNotice101
let changeCount101=0,closeGate101=null,saveRequest101=0
window.releaseClose101=()=>{
 saveRequest101++
 if(closeGate101){
   closeGate101.close()
   closeGate101.remove()
   closeGate101=null
 }
}
window.flushSpace101=(closing=false)=>{
 if(closing&&!closeGate101){
   // A native modal also makes the nested guide frame inert. No click or
   // keystroke can race the native window's save acknowledgement.
   closeGate101=el('dialog','正在保存进度…')
   closeGate101.id='closing101'
   closeGate101.oncancel=e=>e.preventDefault()
   document.body.append(closeGate101);closeGate101.showModal()
 }
 const request=++saveRequest101
 window.flushResult101='pending'
 ;(async()=>{
  for(let i=0;i<4;i++){
   const before=changeCount101
   const ok=!spaceTurn110&&!switching&&await saveSpace()
   if(request!==saveRequest101)return
   if(!ok)break
   if(before===changeCount101){window.flushResult101='saved';return}
  }
  if(!$('saveNotice101'))saveNotice101('关闭前仍有改动，已保留窗口。请稍后重试。')
  window.flushResult101='failed'
  window.releaseClose101()
 })().catch(()=>{
   if(request!==saveRequest101)return
   window.releaseClose101()
   saveNotice101('关闭前保存失败，窗口已保留。');window.flushResult101='failed'
 })
}
function saveSpace(makeCopy=false){
 clearTimeout(spaceTimer)
 const model=data,id=liveId,epoch=spaceEpoch110
 const current=()=>model===data&&id===liveId&&epoch===spaceEpoch110
 const run=async()=>{
  // Bind each request to its origin, even if another write is ahead of it.
  if(!current()||spaceLoading)return false
  if(!id||active||!model.groups)return true
  try{
   const signature=JSON.stringify(spaceSnapshot())
   if(!makeCopy&&lastUI===signature&&spaceKey){
    if(spaceRepair110)return true
    saveNotice101('')
    if($('spaceStatus').textContent==='仍有改动待保存')$('spaceStatus').textContent='已保存到本机'
    return true
   }
   if(spaceRepair110&&!makeCopy){
    $('spaceStatus').textContent='原存档的摘要异常，请另存一份。'
    saveNotice101($('spaceStatus').textContent,'concurrent')
    return false
   }
   $('spaceStatus').textContent='正在保存…'
   const r=await api.workspace_save(id,makeCopy?'':spaceKey,{...JSON.parse(signature),seq:++spaceSeq})
   if(!current())return false
   if(!r.key){
    $('spaceStatus').textContent=r.error||'未能保存'
    saveNotice101($('spaceStatus').textContent,r.code)
    return false
   }
   saveNotice101('')
   spaceKey=r.key;lastUI=signature;spaceRepair110=false
   const dirty=JSON.stringify(spaceSnapshot())!==signature
   $('spaceStatus').textContent=dirty?'仍有改动待保存':'已保存到本机'
   if(dirty)spaceChanged()
   return true
  }catch(e){
   if(current()){$('spaceStatus').textContent='保存中断，请重试';saveNotice101('请保持窗口打开，再试一次。')}
   return false
  }
 }
 spaceQueue=spaceQueue.then(run,run);return spaceQueue
}
async function changeSpace110(action){
 if(active||switching||spaceLoading||spaceTurn110||closeGate101||espRunning||monActive||window.pending40||window.lessonBusy66)return false
 // Reserve the switch before the first await. Freeze both the document and its frames.
 spaceTurn110=true
 const gate=el('dialog','正在切换项目…')
 gate.oncancel=e=>e.preventDefault()
 try{
  document.body.append(gate);gate.showModal()
  for(let i=0;i<4;i++){
   if(!await saveSpace()||active||switching||closeGate101)return false
   if(liveId&&data.groups&&lastUI!==JSON.stringify(spaceSnapshot()))continue
   clearTimeout(spaceTimer)
   spaceLoading=true
   return await action()
  }
  saveNotice101('仍有进度正在更新，已保留当前项目，请稍后再试。')
  return false
 }finally{
  spaceLoading=false;spaceTurn110=false
  gate.close();gate.remove()
 }
}
function drawSpaceStep(box,btn){
 const row=data.coverage?.boards?.find(x=>x.tag===publicTag)
 const panel=el('div','','fc')
 panel.append(el('strong',(publicTag?publicTag+' '+(row?.name||'')+' · ':'')+route[pos][0]+' · 已确认 '+verified+'/7'))
 if(pos!==verified&&verified<7)panel.append(btn('回到待完成步骤 · '+route[verified][0],()=>goStep(verified)))
 if(liveId&&secret)panel.append(btn('结合本项目追问这一步',()=>{dispatch110('section',route[pos][5]);$('ask').click()}))
 const missing=[]
 if(!row&&!linkedBoard)missing.push('尚未关联真实 PCB，请在第 2 步核对设计图。')
 if(row&&!row.files.includes('gerber'))missing.push('缺少 Gerber。请回到第 2 步补齐制板包，暂缓下单。')
 if(!data.firmware?.packages?.length)missing.push('尚未核实程序包。第 6 步可补充源码或作者说明。')
 if(missing.length)panel.append(el('small',missing.join(' ')))
 if(pos===5||pos===6){
  if(!mcuRoute()&&!modulePlan()&&!autoSelection())panel.append(btn('打开烧录台与串口排查',openESP))
  if(incidentLog.length)panel.append(el('small','最近记录 · '+incidentLog.at(-1)))
 }
 const rows=data.partialMaterials?.[publicTag]
 if(rows?.length&&[0,2,3,4].includes(pos)){
  const d=el('details',''),qty=rows.reduce((n,r)=>n+Number(r[5]),0)
  d.open=pos===3
  d.append(el('summary','单板原始 BOM · '+rows.length+' 组 / '+qty+' 件 · 非整机订单'))
  d.append(el('p','仅列已导出记录，未排除选配及不贴元件。确认板数后在下方重算。'))
  for(const row of rows)d.append(el('div',row[6]+' · '+[row[1]||row[0],row[2],row[3],row[4]].filter(Boolean).join(' / ')+' × '+row[5]))
  panel.append(d)
 }
 box.prepend(panel)
}
function drawHistory(){
 const root=$('spaceHistory');root.replaceChildren();root.hidden=!incidentLog.length
 if(incidentLog.length){
  root.append(el('summary','本项目排障记录 · '+incidentLog.length))
  for(const row of incidentLog.slice().reverse())root.append(el('p',row))
 }
}
function logIncident(label){
 if(!liveId||!data.groups||active)return
 const item=new Date().toLocaleString()+' · '+(publicTag||'项目')+' · '+label
 incidentLog.push(item);incidentLog=incidentLog.slice(-30);drawHistory();spaceChanged()
}
async function openSpace(key){
 return changeSpace110(async()=>{
  $('spaceStatus').textContent='正在恢复…'
  try{
   const out=await api.workspace_open(key)
   if(out.error){$('spaceStatus').textContent=out.error;return false}
   const u=out.ui
   normalized110(u)
   if(!Number.isSafeInteger(u.seq)||u.seq<0||!Array.isArray(out.data?.groups)||
      !Number.isSafeInteger(out.data.id)||typeof out.data.title!=='string')throw Error()
   clearBoard();restartWizard();spaceReset()
   spaceKey=key;spaceSeq=u.seq;previous='';liveId=out.data.id;data=out.data;data.additions=u.additions||[]
   pictures=out.pictures||{};pendingPics={};ticket='';pendingDocs=null
   cart=u.cart||{values:{},sources:{}};boardWork=u.boardWork||{};incidentLog=u.incidentLog||[]
   $('url').value=data.url
   const board=cart.material46?.evidence,tag=board?.tag87||u.publicTag||null
   let missing=false
   if(data.hasBoard&&(!board||board.tag87)){
    try{await pickPCB(tag,true)}catch{missing=true}
    missing||=!linkedBoard||!!tag&&publicTag!==tag
   }
   dispatch110('load',u)
   if(missing)invalidateProgress110(1)
   render();drawHistory()
   lastUI=JSON.stringify(spaceSnapshot())
   $('msg').textContent=missing?'板图未能恢复，已保留笔记。请重新核对设计图。':'存档来自本机 · 未连接硬件，商品图按本项目设置加载。重新读取链接会另存一次分析。'
   $('spaceStatus').textContent='已恢复 · '+data.title.slice(0,36)
   if(out.repair110){
    spaceRepair110=true
    $('spaceStatus').textContent='原存档摘要异常，已按可读内容打开。原件保持不变。'
    saveNotice101('请核对标题与进度，另存一份后继续。','concurrent')
   }
   $('spaceDialog').close()
   return true
  }catch(e){$('spaceStatus').textContent='无法恢复，请检查本机账户或重新读取链接。';return false}
 })
}
function snapshotLabel44(row){
 const type=row.hasBoard===true?'含工程导出':row.hasEvidence?'已补充板图':row.hasBoard===false?'网页资料':'已有记录'
 return type+(['F421','M412'].includes(row.variant)?' · '+row.variant:'')
}
async function listSpaces(resume=false){
 if(active||switching||spaceLoading||spaceTurn110)return
 const request=++listRequest110
 if(!await saveSpace())return
 const r=await api.workspace_list()
 if(request!==listRequest110||spaceLoading||spaceTurn110||active||switching)return
 const root=$('spaceList');spaceUI?.unmount110(root);root.replaceChildren()
 if(r.error){$('spaceStatus').textContent=r.error;return}
 if(resume&&r.items.length&&!r.items[0].unreadable){await openSpace(r.items[0].key);return}
 if(spaceUI)spaceUI.history(root,r.items,snapshotLabel44,route,openSpace)
 else {
 if(!r.items.length)root.append(el('p','粘贴项目链接并完成分析，工作台会在本机保存第一份快照。'))
 for(const item of r.items){
  const b=el('button','','spaceRow')
  b.append(el('strong',item.title),el('small',snapshotLabel44(item)+' · '+item.date+' · 已确认 '+item.verified+'/7 · 上次停在 '+route[item.pos][0]),el('small',item.url||''))
  b.onclick=()=>openSpace(item.key);root.append(b)
 }
 }
 if(!resume)$('spaceDialog').showModal()
}
$('spaceNew').onclick=()=>changeSpace110(()=>{
 clearBoard();restartWizard();spaceReset();drawHistory()
 data={};pictures={};pendingPics={};previous='';liveId=null;ticket='';pendingDocs=null
 $('url').value='';$('msg').textContent='粘贴新的公开项目链接，已有项目保留在本机。'
 render();$('url').focus();if(window.fl46)home46()
 return true
})
$('spaceListBtn').onclick=()=>listSpaces()
$('spaceSave').onclick=()=>saveSpace()
$('spaceDismiss').onclick=()=>$('spaceDialog').close()
document.addEventListener('input',spaceChanged)
document.addEventListener('change',spaceChanged)
document.addEventListener('click',()=>setTimeout(spaceChanged,0))
window.addEventListener('pcb-progress',spaceChanged)
window.workspaceLast=()=>liveId&&data.groups&&!active&&!spaceLoading?
 JSON.stringify([liveId,spaceKey,{...spaceSnapshot(),seq:++spaceSeq}]):''

// Local evidence changes invalidate advice, never mutate source BOM or authorize writing.
function planFacts(){
 const k=data.kit||{}, docs=localDocs().filter(Boolean)
 const imported=Object.values(cart.sources||{}).filter(x=>x?.lines)
 const choices=(k.boards||[]).map(b=>b.name+' × '+b.qty)
 const files=[...new Set((data.firmware?.entries||[]).map(x=>x.name.split('/').pop()).filter(n=>/\.(uf2|hex|bin|elf)$/i.test(n)))]
 const rows=imported.flatMap(x=>x.lines)
 const chips=rows.filter(x=>/^(CH32|STM32|ESP32|RP20|RP23)/i.test(x.name))
 const external=[...new Set((k.materials||[]).filter(x=>x.kind==='外购'&&x.item&&!rows.some(y=>y.name===x.item)).map(x=>x.item))]
 const focus=(k.boards||[]).find(b=>b.tag===publicTag)
 const variants=(data.firmware?.entries||[]).filter(x=>/\.(uf2|hex|bin)$/i.test(x.name))
 const targets=[...new Set(variants.map(x=>x.chip).filter(Boolean))]
 const parts=rows.length?rows:(k.lines||[])
 const total=parts.reduce((a,x)=>a+Number(x.qty||0),0)
 const evidence=docs.join('\n')
 const mentioned=files.filter(x=>evidence.toLowerCase().includes(x.toLowerCase()))
 const hints=docs.flatMap(t=>t.split('\n')).filter(t=>/板|物料|固件|版本|芯片|采购|BOM|uf2|hex|bin/i.test(t))
 const board=choices.length?'当前试算 '+choices.join('、'):'未选板，先确认主板和可选模块'
 const buy=parts.length?(rows.length?'导入表单份合计':'工程试算')+' '+parts.length+' 组 / '+total+' 件。'+parts.slice(0,4).map(x=>(x.model||x.name||x.spec)+' × '+x.qty).join('、')+'。另核对选装与表外件，勿重复加购。':'缺少可计数的板上物料表，暂缓购买。'
 const fw=files.length?'候选 '+files.slice(0,6).join('、')+(mentioned.length?'。补充资料提及 '+mentioned.join('、'):'')+'。未确认目标芯片和板版，暂不写入。':'没有可确认的成品程序，先查作者发布说明。'
 const auto=autoSelection()
 if(auto)return {board:auto.chosen.map(b=>b.name+' × '+(cart.count30?.[b.tag]||1)).join('、')||'尚未选择',buy:cart.applied30?buy:'待应用',fw,hints}
 const plan=modulePlan()
 if(plan)return {board:plan.board,buy:'仅按选中组合汇总，实际采购请核对上方待核项。',fw:plan.firmware,hints}
 const local=focus?'。当前查看 '+focus.name+'，其余板件须单独确认。':''
 const chip=chips.length?'本机表内主控候选 '+chips.map(x=>x.name+' × '+x.qty).join('、')+'。':''
 const other=external.length?' 另核对 '+external.slice(0,3).join('、')+'，不自动加购。':''
 const target=targets.length?' 文件目标线索 '+targets.join('、')+'。':''
 const same=variants.length>1&&targets.length===1&&variants.every(x=>x.chip===targets[0])
 return {board:board+local,buy:chip+buy+other,fw:fw+target+(same?' 多个文件指向同一芯片，需核对软件分支和键位配置。':''),hints}
}
function revised(reason){
 const prev=cart.revision
 cart.revision={reason,n:(prev?.n||0)+1,answers:[]}
 invalidateProgress110(1)
 spaceChanged()
}
function checkedAdvice(answer){
 const [claim,quote]=answer.split('\n出处 ')
 if(!quote)return answer
 for(const key of ['封装','尺寸','型号','版本','数量']){
  if(new RegExp('(?:未说明|未写明|没有说明|未提供|未标注)[^。；]{0,18}'+key).test(claim)&&quote.includes(key))
   return '建议与引文可能冲突，请先核对原文。\n出处 '+quote
 }
 return answer
}
function revisionPanel(host,btn){
 const r=cart.revision
 if(!r)return
 const f=planFacts(),card=el('section','','navigator20')
 card.append(el('strong','方案 '+r.n+' · '+r.reason),el('small','本机已重算，旧建议已停用。作者资料优先，补充内容待核。'))
 const labels=['选板','采购','固件']
 ;[f.board,f.buy,f.fw].forEach((s,i)=>{
  const p=el('p',labels[i]+' · '+s)
  card.append(p)
  if(r.answers[i])card.append(el('p',checkedAdvice(r.answers[i]).replace('出处 Pnew','出处 补充行 ')))
  if(i===2){
   for(const e of (data.firmware?.entries||[]).filter(e=>/\.(uf2|bin|hex)$/i.test(e.name)).slice(0,8))
    card.append(el('p','附件路径 · '+e.name+' ｜ '+(e.status||'未核验')))
  }
  if(i===1){
   for(const src of Object.values(cart.sources||{})){
    if(!src?.lines)continue
    const detail=el('details','');detail.append(el('summary','查看导入表 · '+src.lines.length+' 组，单板用量'))
    for(const x of src.lines)detail.append(el('p',x.refs+' · '+x.name+' × '+x.qty+' · '+x.detail))
    card.append(detail)
   }
  }
 })
 for(const h of f.hints.slice(0,4))card.append(el('small','补充线索 · '+h.slice(0,150)))
 if(runningPlan===r)card.append(el('p','正在核对三个问题…'))
 else card.append(btn('预览并请 AI 复核',()=>reviewPlan()))
 card.append(btn('查看用料',()=>goStep(3)),btn('核对程序',()=>goStep(5)))
 host.append(card)
}
let runningPlan=null
async function reviewPlan(){
 const owner=cart,r=cart.revision,id=liveId
 if(!r||runningPlan===r)return
 if(!secret||!id){alert('请先启用 Go，已保留本机方案。');return}
 const raw=localDocs().filter(Boolean).join('\n')
 const plan=modulePlan()
 const summary=plan?plan.board+'。功能：'+plan.boards.map(x=>x.title).join('、')+'。改键软件 '+(plan.branch||'待选')+'。仅这些板，按作者用途核对。':''
 const payload=(summary||planFacts().board)+'\n'+raw
 if(payload.length>1600){alert('复核摘要超过 1600 字。请精简补充资料或使用完整调查。');return}
 if(!confirm('向 Go 发送以下补充内容和原调查的公开摘录，本次打开期间追问也会引用这些内容。分别核对选板、采购、固件。请确认无隐私。不会发送本地文件或导入表内容。\n\n'+payload))return
 runningPlan=r;wizard()
 try{
  const answers=await api.revise(id,secret,payload,r.n)
  if(cart!==owner||liveId!==id||cart.revision!==r)return
  r.approved=answers.length===3; r.answers=answers.length===3?answers:['没有取得完整建议，请检查摘要或重试。']
 }catch{r.answers=['复核中断，保留本机结果。']}
 finally{
  if(runningPlan===r)runningPlan=null
  if(cart===owner&&liveId===id&&cart.revision===r){wizard();spaceChanged()}
 }
}

// A validated profile belongs to one project snapshot; never infer compatibility from a title.
function modulePlan(){
 const profile=data.moduleProfile
 if(!profile||profile.url!==data.url)return null
 const cfg=cart.moduleChoice||{}, picked=new Set((cfg.ids||[]).filter(id=>profile.options.some(o=>o.id===id)))
 for(const o of profile.options)if(picked.has(o.id)&&o.needs)picked.add(o.needs)
 const ids=[profile.base,...profile.options.filter(o=>picked.has(o.id)).map(o=>o.id)]
 const parts=new Map(),issues=[],boards=ids.map(id=>profile.boards[id])
 for(const board of boards){
  if(!board.rows?.length&&!board.mechanical)issues.push(board.id+' 未取得用料表')
  for(const [name,model,value,pkg,code,num,refs] of board.rows||[]){
   const qty=Number(num), label=model||name
   const check=board.verify?.some(r=>refs.split(/[,， ]+/).includes(r))||!label
   const merge=code&&/^C\d+$/.test(code)&&model&&!check
   const key=JSON.stringify([name,model,value,pkg,code,merge?'':board.id+refs])
   const item=parts.get(key)||{name:label,code,pkg,qty:0,check,locations:[]}
   item.qty+=qty;item.locations.push(board.id+' '+refs+' × '+num);parts.set(key,item)
  }
 }
 const branch=['via','vial'].includes(cfg.branch)?cfg.branch:''
 const files=(data.firmware?.entries||[]).filter(e=>e.chip===profile.target&&/UF2/.test(e.status)&&e.name.toLowerCase().endsWith(branch+'.uf2')&&e.name.toLowerCase().includes('用'+branch+'软件'))
 const firmware=!branch?'先选择你准备使用的改键软件。':files.length===1?'候选 '+files[0].name+'。仅匹配作者目录和芯片系列，仍需核对板版和键位。':'没有找到唯一匹配的成品，请查作者发布说明。'
 const board=ids.map(id=>id+' × 1').join('、')
 const buy=[...parts.values()]
 const qty=buy.reduce((sum,x)=>sum+x.qty,0)
 const flags=boards.flatMap(b=>b.notes||[])
 return {ids,boards,buy,qty,issues,flags,branch,firmware,board,matched:!!branch&&files.length===1}
}
function modulesUI(host,btn){
 const plan=modulePlan()
 if(!plan)return
 const profile=data.moduleProfile
 const panel=el('section','','module29 evidenceCard')
 panel.id='module29'
 panel.append(el('small','功能配置器 ・ '+profile.base+' 单台试算'),el('h2',pos===0?'你想让键盘做什么？':route[pos][0]+' · 当前组合'))
 function update(ids,branch){
  cart.moduleChoice={ids,branch}
  cart.moduleChecks={}
  cart.moduleSeen={}
  
  revised('功能配置已变化')
  invalidateProgress110(0)
  wizard();spaceChanged()
 }
 if(pos===0){
  panel.append(el('p',profile.scope))
  const grid=el('div','','options29')
  const change=(o,checked)=>{
    let ids=new Set(plan.ids.slice(1))
    if(checked){
     if(o.group)for(const other of profile.options)if(other.group===o.group)ids.delete(other.id)
     ids.add(o.id)
    }else{
     ids.delete(o.id)
     for(const other of profile.options)if(other.needs===o.id)ids.delete(other.id)
    }
    update([...ids],plan.branch)
  }
  if(spaceUI)spaceUI.modules(grid,profile.options,plan.ids,change)
  else for(const o of profile.options){
   const label=el('label',''),box=el('input','')
   box.type='checkbox';box.dataset.module=o.id;box.checked=plan.ids.includes(o.id)
   box.onchange=()=>change(o,box.checked)
   label.append(box,el('span',o.name),el('small',o.id+(o.needs?' · 自动加选'+o.needs:'')));grid.append(label)
  }
  panel.append(grid)
 }
 if([0,5].includes(pos)){
  if(spaceUI){
   const host=el('span','');panel.append(host)
   spaceUI.branch(host,plan.branch,value=>update(plan.ids.slice(1),value))
  }else{
  const sw=el('select','');sw.id='branch29';sw.setAttribute('aria-label','改键软件')
  for(const [v,l] of [['','选择改键软件'],['via','VIA'],['vial','Vial']])sw.append(new Option(l,v))
  sw.value=plan.branch;sw.onchange=()=>update(plan.ids.slice(1),sw.value)
  panel.append(sw)
  }
 }
 panel.append(el('strong',plan.board),el('p',plan.boards.length+' 种板 · 已读 '+plan.buy.length+' 组 / '+plan.qty+' 个装位，含待核项。板数为装配用量。'))
 if(plan.ids.length>2)panel.append(el('p','多块功能板按替换件备料，逐块替换测试，不代表可以同时插用。'))
 for(const issue of plan.issues)panel.append(el('strong',issue))
 if([0,3,4,5].includes(pos))panel.append(el('p',plan.firmware))
 if([0,3,4,6].includes(pos))for(const text of plan.flags)panel.append(el('p',text))
 if([1,2,4,6].includes(pos))for(const b of plan.boards){
  const card=el('article','');card.append(el('strong',b.title))
  if(pos===2){
   if(b.pack)card.append(btn('保存 '+b.id+' Gerber',async()=>alert(await api.export_board(liveId,b.pack))))
   else card.append(el('p','缺制板文件，需从相同版本单独导出。'))
  }
  if(pos===4){
   reviewAssembly110(card,' 已断电核对本板位号、方向和装配结果',!!cart.moduleChecks?.[b.id],on=>{
    cart.moduleChecks??={};cart.moduleChecks[b.id]=on
    if(!on)invalidateProgress110(4)
    wizard();spaceChanged()
   })
   card.append(el('p',b.id===profile.base?'先对照下方主板交互图，再核对模块连接方向。':'按本板位号单独复核，不沿用主板坐标。'))
   for(const r of b.rows||[])card.append(el('p',r[6]+' · '+(r[1]||r[0])+' × '+r[5]))
  }
  if(pos===6)card.append(el('p',b.trial||'对照作者装配照片复核。'))
  panel.append(card)
 }
 if(pos===3){
  panel.append(btn('复制当前备料表',async()=>{
   const rows=plan.buy.map(x=>[x.check?'待核':'装板',x.name,x.code,x.pkg,x.qty,x.locations.join(' / ')].join(' · '))
   const text=[plan.board,'装位数含待核项，非下单数',...rows,...plan.flags].join('\n')
   try{await navigator.clipboard.writeText(text);alert('已复制到本机。')}catch{
    if(spaceUI)return spaceUI.copyFallback(panel,text,true)
    const area=el('textarea','');area.value=text;panel.prepend(area);area.select()
   }
  }))
  panel.append(el('p','按型号、规格、封装和料号合并。无明确料号时按板分列。待核项不计入建议购买数。'))
  for(const item of plan.buy){
   const card=el('article','')
   const slot=JSON.stringify(item.locations)
   reviewAssembly110(card,' 已核对',!!cart.moduleSeen?.[slot],on=>{
    cart.moduleSeen??={};cart.moduleSeen[slot]=on;spaceChanged()
   })
   card.append(el('strong',item.name+' ｜ '+(item.check?'待核 · '+item.qty+' 个位置':'装板用量 × '+item.qty)),el('small',[item.code,item.pkg].filter(Boolean).join(' · ')),el('p',item.locations.join(' / ')))
   panel.append(card)
  }
 }
 if(pos!==0)panel.append(btn('修改功能组合',()=>goStep(0)))
 else panel.append(btn('看制板文件',()=>goStep(2)),btn('看物料与位号',()=>goStep(3)),btn('看焊接顺序',()=>goStep(4)),btn('看固件候选',()=>goStep(5)))
 host.append(panel)
}

function reviewAssembly110(host,text,value,change,disabled=false){
 const label=el('label','');host.append(label)
 if(spaceUI)return spaceUI.review(label,text,value,change,disabled)
 const mark=el('input','')
 mark.type='checkbox';mark.style.width='auto';mark.checked=value;mark.disabled=disabled
 mark.onchange=()=>change(mark.checked)
 label.append(mark,document.createTextNode(text))
}
function autoSelection(){
 const v=current40()
 if(v?.selected){
  const chosen=v.tags.map(tag=>data.autoModules?.items?.find(b=>b.tag===tag)||data.kit40.boards.find(b=>b.tag===tag))
  return {chosen,wanted:new Set(v.tags),conflict:''}
 }
 const g=data.autoModules
 if(!g?.items?.length||data.moduleProfile)return null
 const wanted=new Set(cart.want30||[]),on=new Set(wanted)
 let conflict=''
 for(const tag of on){
  const item=g.items.find(b=>b.tag===tag)
  if(!item){conflict='板件已变化，请重新选择。';continue}
  for(const dep of item.needs)on.add(dep)
 }
 const chosen=g.items.filter(b=>on.has(b.tag)),groups=new Set()
 for(const b of chosen)if(b.group){
  if(groups.has(b.group))conflict='依赖中有互斥版本，请分开核对。'
  groups.add(b.group)
 }
 return {chosen,wanted,conflict}
}
function autoUI(body,btn){
 if(current40())return
 const g=data.autoModules
 if(!g||data.moduleProfile)return
 const a=autoSelection(),panel=el('section','','module29 evidenceCard')
 panel.id='auto30'
 panel.append(el('small','AI 识别 · 以作者原文和工程为准'),el('h2',pos===0?'选择目标功能':'当前功能组合'))
 for(const warning of g.warnings||[])panel.append(el('strong','作者取舍 · '+warning+'（作者序号不等于列表顺序，请核对设计名称。）'))
 if(g.message)panel.append(el('p',g.message))
 for(const m of g.missing||[])panel.append(el('p','待补板图 · '+m.name+' ｜ '+m.ref+' '+m.quote))
 if(!a){
  panel.append(el('p','没有可关联的 PCB，暂不计算板数。请从原页设计图补齐工程。'))
  body.append(panel);return
 }
 const {chosen,wanted,conflict}=a
 const grid=el('div','','options29')
 const change=(item,on)=>{
   if(on){
    if(item.group)for(const other of g.items)if(other.group===item.group)wanted.delete(other.tag)
    wanted.add(item.tag)
   }else wanted.delete(item.tag)
   cart.want30=[...wanted];cart.applied30=null
   revised('功能选择已变，请应用组合');invalidateProgress110(0);wizard();spaceChanged()
 }
 if(!pos&&spaceUI)spaceUI.suggestions(grid,g.items,chosen,wanted,change)
 else if(!pos)for(const item of g.items){
  const box=el('input',''),label=el('label','')
  box.type='checkbox';box.dataset.tag=item.tag
  box.checked=chosen.includes(item);box.disabled=box.checked&&!wanted.has(item.tag)
  box.onchange=()=>change(item,box.checked)
  label.append(box,el('span',item.label),el('small',item.tag+' '+item.name+' · '+(box.disabled?'依赖加入':({option:'可选建议',base:'主板候选',variant:'版本候选',unknown:'用途待核'}[item.kind]))))
  grid.append(label)
 }
 panel.append(grid)
 const absent=current40()?[]:g.items.filter(x=>x.kind==='base'&&!chosen.includes(x))
 if(chosen.length&&absent.length)panel.append(el('p','可能还需配套（不自动计数） · '+absent.map(x=>x.name+' '+x.label).join('、')))
 for(const group of new Set(g.items.map(x=>x.group).filter(Boolean))){
  const variants=g.items.filter(x=>x.group===group)
  if(variants.length>1)panel.append(el('small','推测互为替代，选择时自动切换 · '+variants.map(x=>x.label).join(' / ')))
 }
 const applied=cart.applied30&&chosen.map(x=>x.tag).join(',')===cart.applied30
 if(conflict)panel.append(el('strong',conflict))
 panel.append(el('strong',chosen.length?'试算 '+chosen.map(x=>x.name).join('、'):'尚未选择。先勾选主板和所需功能，核对版本。'))
 if(!pos&&chosen.length&&!conflict){
  if(absent.length&&!g.warnings?.length)panel.append(btn('加入建议基础板',()=>{cart.want30=[...new Set([...wanted,...absent.map(x=>x.tag)])];cart.applied30=null;invalidateProgress110(0);revised('加入基础板建议');wizard();spaceChanged()}))
  const counts={}
  for(const b of g.items)counts[b.tag]=0
  for(const b of chosen){
   const line=el('label',''),value=cart.count30?.[b.tag]||1
   const changed=()=>{cart.applied30=null;invalidateProgress110(0);spaceChanged()}
   if(spaceUI)counts[b.tag]=spaceUI.boardCount(line,b.name,value,changed)
   else{
    const box=el('input','')
    box.type='number';box.min=1;box.max=50;box.value=value;box.style.width='68px'
    box.oninput=changed
   counts[b.tag]=box
   line.append(document.createTextNode(b.name+'　装配块数 '),box)
   }
   panel.append(line,el('small',b.quote?b.ref+' · '+b.quote:'仅根据板名列出，缺少作者依据。'))
   if(b.proof)panel.append(el('p','配套线索 · '+b.proof))
   const suggest=(b.suggest||[]).filter(t=>!chosen.some(x=>x.tag===t))
   if(suggest.length)panel.append(btn('建议另配 · 点击加入 '+suggest.map(t=>g.items.find(x=>x.tag===t)?.name).join('、'),()=>{
    cart.want30=[...new Set([...wanted,...suggest])]
    cart.applied30=null;revised('加入建议配套');invalidateProgress110(0);wizard();spaceChanged()
   }))
  }
  panel.append(el('small','初始每种一块为试算值。先核实数量、配套和替代关系。'))
  const apply=btn('应用组合并重算',async()=>{
   const owner=cart,snap=JSON.stringify(cart.want30),id=liveId
   for(const [tag,v] of Object.entries(counts)){
    if(!v)continue
    if(!v.value||!v.checkValidity()){alert('块数必须是 1 到 50 的整数');wizard();return}
    counts[tag]=Number(v.value);v.disabled=true
   }
   liveButton110(apply).disabled=true
   const kit=await api.recalculate(id,counts).catch(()=>null)
   if(owner!==cart||id!==liveId||snap!==JSON.stringify(cart.want30))return
   liveButton110(apply).disabled=false
   if(!kit?.boards){alert('不能取得物料表，请重新读取。');wizard();return}
   cart.reviewed30={};data.kit=kit;cart.count30=counts;cart.applied30=chosen.map(x=>x.tag).join(',')
   revised('已按所选板件重算');invalidateProgress110(0);wizard();spaceChanged()
  },'primary')
  panel.append(apply)
 }
 if(!applied){
  panel.append(el('p','未应用组合。原始资料仅供对照，不能作为本轮采购清单。'))
 }else{
  assembly33(panel,btn,chosen);showCircuit(panel,btn)
  const boards=data.coverage?.boards||[]
  for(const b of chosen){
   const src=boards.find(x=>x.tag===b.tag),row=el('article','')
   const lines=data.kit.lines.filter(x=>x.parts.some(p=>p.startsWith(b.tag+' ')))
   row.append(el('strong',b.name+' × '+cart.count30[b.tag]+' ｜ '+(src?.files?.includes('gerber')?'已取得 Gerber':'缺 Gerber')+' ｜ '+(lines.length?lines.length+' 组物料':'缺板上 BOM')))
   const imported=cart.sources?.[src?.standard]
   if(src?.standard){
    if(imported)row.append(el('p','本地补充表 · '+imported.lines.length+' 组，单板 '+imported.lines.reduce((n,x)=>n+x.qty,0)+' 件，请按选中数量核对。'))
    row.append(btn('导入本板 BOM 或源文件',()=>importBoardList(src)))
   }
   if([1,2,4].includes(pos)&&src?.files?.length)row.append(btn(publicTag===b.tag?'查看本板文件':'切换到 '+b.name,()=>publicTag===b.tag?window.resumeEDA():pickPCB(b.tag)))
   if(pos===4){
    if(imported)for(const x of imported.lines)row.append(el('p',x.refs+' · '+x.name+' × '+x.qty+' / 板'))
    for(const l of lines)row.append(el('p',(l.model||l.spec)+' · '+l.parts.filter(p=>p.startsWith(b.tag+' ')).join('、')))
    if(!lines.length&&!imported)row.append(el('p','缺位号，不足以定位焊点。'))
    reviewAssembly110(row,' 本人已复核本板实际装配',!!cart.reviewed30?.[b.tag],on=>{
     cart.reviewed30??={};cart.reviewed30[b.tag]=on;invalidateProgress110(4);wizard();spaceChanged()
    })
   }
   if(pos===6)row.append(el('p','观察目标（待核） · '+(b.test||'对照作者演示')))
   panel.append(row)
  }
  panel.append(el('p',data.kit.total?'已取得的工程装位 '+data.kit.total+'，含选装和待核。补充表单列。':'尚无工程用量，不能推断无需采购。请逐板补充 BOM。'))
  if(pos===5||!pos){
   const fw=data.firmware?.entries||[]
   const controller=data.kit.lines.filter(x=>/^(?:STM32|ESP32|CH32|RP20|ATMEGA|GD32|STC)/i.test(x.model))
   panel.append(el('p',controller.length?'当前组合芯片线索 · '+controller.map(x=>x.model+' '+x.parts.join('、')).join('；')+'。先确认哪些板实际需要程序。':'未从当前 BOM 确认主控，勿按文件名写入。'))
   const names=fw.filter(x=>/\.(bin|hex|uf2|elf)$/i.test(x.name))
   const types=[...new Set(controller.map(x=>x.model.match(/^(STM32[A-Za-z0-9]{5}|CH32[A-Za-z0-9]{4}|ESP32-?[CS][0-9])/i)?.[0]?.toLowerCase()).filter(Boolean))]
   const conflicts=names.filter(f=>{const m=f.name.match(/stm32[a-z0-9]{5}/i);return m&&types.some(t=>t.startsWith('stm32'))&&!types.includes(m[0].toLowerCase())})
   if(conflicts.length)panel.append(el('strong','文件名中的芯片标识与当前 BOM 存在差异，先核实工程目标，暂不写入。'))
   panel.append(el('p',names.length?'原附件候选 · '+names.slice(0,5).map(x=>x.name).join('、')+'。尚未确认与所选板版匹配。':'尚未找到明确成品。查主控板与作者发布包，先判断是否需要程序。'))
  }
  if(data.kit.holds?.length){
   const warnings=el('details','');warnings.append(el('summary','下单前再核对 · '+data.kit.holds.length))
   for(const text of data.kit.holds)warnings.append(el('p',text))
   panel.append(warnings)
  }
  if(data.coverage?.hazard)panel.append(el('strong','仅预习 · 涉及高压，暂停实际操作。'))
  if(!pos)panel.append(btn('核对用料',()=>goStep(3)),btn('按板看焊接',()=>goStep(4)),btn('核对程序',()=>goStep(5)))
 }
 if(pos)panel.append(btn('返回选择功能',()=>goStep(0)))
 body.append(panel)
}

function showCircuit(panel,btn){
 const r=data.kit?.circuit
 if(!r){panel.append(el('p','未取得电路核对记录，请重新应用组合。'));return}
 const box=el('section','','evidenceCard');box.id='circuit31'
 box.append(el('small','工程证据 · 单套板件关系'),el('h2',r.alerts.length?'配置仍需核对':'暂未定位缺项，功能未验证'))
 for(const a of r.alerts)box.append(el('p',a))
 const harness=el('section','','module29')
 harness.id='harness32'
 harness.append(el('strong','接口备料 · 已包含在板上 BOM，勿另加一次'))
 for(const x of r.connectors||[]){
  const item=el('article','')
  item.append(el('strong',x.tag+' · '+x.refs+' ｜ '+x.model+' '+(x.code||'')),el('p',x.spec+' · '+(x.status==='slot'?'全装用量 × '+x.qty:'待核 '+x.qty+' 个位置，暂不计购')),el('small',x.reason))
  if(x.url)item.append(btn('复制规格来源',async()=>{try{await navigator.clipboard.writeText(x.url);alert('链接已复制')}catch{item.append(el('small',x.url))}}))
  harness.append(item)
 }
 if(!r.connectors?.length)harness.append(el('p','缺少可核对的连接器规格。请补两端 PCB、连接器型号和装配照片。'))
 for(const x of r.harness||[])harness.append(el('p',x))
 harness.append(el('strong','固件功能线索 · 未验证编译与实机'))
 for(const x of r.capabilities||[])harness.append(el('small',x))
 if(!r.capabilities?.length)harness.append(el('p','未从当前源码摘录确认功能支持。'))
 box.append(harness)
 const missing=(data.autoModules?.items||[]).filter(x=>r.missingBoards?.includes(x.tag))
 if(missing.length){
  const names=missing.map(x=>x.name).join('、')
  box.append(btn('预览补齐 · '+names,()=>{
   if(!confirm('将 '+names+' 加入待选组合，保留已有板数。请核对后点击“应用组合并重算”。没有下单或写入操作。'))return
   cart.want30=[...new Set([...(cart.want30||[]),...missing.map(x=>x.tag)])]
   cart.applied30=null;invalidateProgress110(0);revised('配套板已加入，等待核对')
   goStep(0);spaceChanged()
  }))
 }
 const leads=r.materials.filter(x=>/排针|排线|连接器|连接线|杜邦|数据线/.test(x))
 box.append(el('strong','连接件与外购提示'))
 for(const x of leads)box.append(el('p','作者原文 · '+x))
 if(!leads.length)box.append(el('p','没有明确线束清单。先核实直插还是排线连接，勿按引脚数盲购。'))
 if(r.links.length){
  const list=el('details','');list.open=pos===1
  list.append(el('summary','候选接口 '+r.links.length+' 组 · 不是必买数量'))
  for(const l of r.links){
   const line=el('article','')
   line.append(el('strong',l.a+' / '+l.x+' ↔ '+l.b+' / '+l.y),
    el('p',l.parts.join(' · ')+' ｜ '+l.pins+' 个已记录端点'),
    el('small','PCB 同脚同名信号 '+l.count+'，两端原理图均吻合 '+l.both+'。示例 '+l.examples.join('、')))
   list.append(line)
  }
  list.append(el('p','总线可能共用；编号相同不能证明插接方向、电压、机械尺寸或插槽分配。'))
  box.append(list)
 }
 if(r.source.length){
  const list=el('details','');list.open=pos===5
  list.append(el('summary','固件工程与源码摘录 · '+r.source.length+' 条'))
  for(const [where,what] of r.source)list.append(el('p',where+' · '+what))
  box.append(list)
 }
 const answer=cart.circuitMemo?.key===JSON.stringify(r)?cart.circuitMemo.result:null
 if(answer?.rows?.length){
  box.append(el('strong','AI 建议 · '+answer.model))
  for(const item of answer.rows)box.append(el('p',item.advice),el('small','依据 · '+item.quote))
 }
 if(secret){
  const button=btn('请 AI 核对本组合',async()=>{
   const owner=data.kit,id=liveId
   if(!confirm('只向 Go 发送以下工程摘要，不含原始文件。确认无私密内容后继续。\n'+JSON.stringify(r,null,2)))return
   liveButton110(button).disabled=true;liveButton110(button).textContent='正在复核…'
   const result=await api.review_circuit(id,secret).catch(()=>null)
   if(owner!==data.kit||id!==liveId)return
   liveButton110(button).disabled=false;liveButton110(button).textContent='请 AI 核对本组合'
   if(!result?.rows?.length){alert('未取得有引用的建议，保留本机检查结果。');return}
   cart.circuitMemo={key:JSON.stringify(r),result};wizard();spaceChanged()
  })
  box.append(button)
 }
 panel.append(box)
}

// Local mesh viewer. The viewport is fitted independently for each part.
function mesh33(host,models,walk,btn){
 if(!models?.length){host.append(el('p','尚无可预览的结构模型。请核对作者结构附件。'));return}
 const picker=el('span',''),canvas=el('canvas',''),caption=el('small','')
 const select=spaceUI?spaceUI.modelPicker(picker,models):el('select','')
 if(!spaceUI){
  select.setAttribute('aria-label','结构零件')
  models.forEach((m,i)=>select.append(new Option(m.name,i)))
 }
 canvas.width=940;canvas.height=510;canvas.style.cssText='width:100%;max-width:720px;border-radius:14px;touch-action:none;cursor:grab;border:2px solid #d99a2b;box-shadow:0 0 0 3px #d99a2b33'
 canvas.setAttribute('aria-label','拖动旋转结构件')
 const ctx=canvas.getContext('2d')
 const saved=walk?.get?.(),same=!!saved&&saved.key===walk.key
 let yaw=.52,pitch=-.64,drag,frame=0,current=0
 const seen=new Set(same&&Array.isArray(saved.seen)?saved.seen.filter(i=>Number.isInteger(i)&&i>=0&&i<models.length):[])
 if(same&&Number.isInteger(saved.i)&&saved.i>=0&&saved.i<models.length)current=saved.i
 function draw(){
  frame=0
  const idx=+select.value,m=models[idx],scale=390/Math.hypot(...m.size),faces=[]
  const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),d=Math.sin(pitch)
  function project(x,y,z){const u=x*b+y*a;return [470+scale*(x*a-y*b),255-scale*(u*c-z*d),u*d+z*c]}
  ctx.fillStyle='#102535';ctx.fillRect(0,0,940,510)
  ctx.strokeStyle='#203b49'
  for(let i=0;i<940;i+=40){ctx.beginPath();ctx.moveTo(i,0);ctx.lineTo(i,510);ctx.stroke();ctx.beginPath();ctx.moveTo(0,i);ctx.lineTo(940,i);ctx.stroke()}
  for(const f of m.mesh){
   const p=project(...f.slice(0,3)),q=project(...f.slice(3,6)),r=project(...f.slice(6))
   faces.push([p[2]+q[2]+r[2],p,q,r])
  }
  faces.sort((a,b)=>a[0]-b[0])
  for(const [,p,q,r] of faces){
   const x=(q[1]-p[1])*(r[2]-p[2])-(q[2]-p[2])*(r[1]-p[1])
   const y=(q[2]-p[2])*(r[0]-p[0])-(q[0]-p[0])*(r[2]-p[2])
   const z=((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))/scale
   const light=Math.abs((x*.4-y*.5+z*.75)/(Math.hypot(x,y,z)||1))
   ctx.fillStyle=idx===current?'hsl(38 78% '+(36+38*light)+'%)':'hsl(171 43% '+(30+45*light)+'%)'
   ctx.strokeStyle=ctx.fillStyle;ctx.lineWidth=idx===current?1.1:.65
   ctx.beginPath();ctx.moveTo(p[0],p[1]);ctx.lineTo(q[0],q[1]);ctx.lineTo(r[0],r[1]);ctx.closePath();ctx.fill();ctx.stroke()
  }
  caption.style.whiteSpace='pre-line';caption.textContent=(m.patterns?.length?m.patterns.join('\n')+'\n':'')+'单件外包尺寸 '+m.size.join(' × ')+' '+m.unit+' · 拖动旋转。'+(m.faces>m.mesh.length?'抽样预览可能缺面。':'')+'不可直接推算孔径、铜柱高度或装配间隙。'
 }
 const walkBox=el('section',''),partTitle=el('strong',''),progress=el('small',''),hint=el('p',''),chips=el('div',''),actions=el('div','','wActions')
 walkBox.style.cssText='display:flex;flex-direction:column;gap:8px;margin:12px 0;padding:10px 12px;border:1px solid #8299ac66;border-left:4px solid #d99a2b;border-radius:12px;background:#d99a2b10'
 partTitle.style.cssText='font-weight:700'
 progress.setAttribute('aria-live','polite')
 chips.style.cssText='display:flex;flex-wrap:wrap;gap:6px'
 let prev,next
 if(!spaceUI){
  prev=btn('上一件',()=>go(current-1));next=btn('下一件',()=>go(current+1))
  actions.append(prev,next)
 }
 const note=el('small','模型顺序仅按附件排列，不是实际安装顺序；上一件/下一件只用于逐件查看，不代表拆装先后。')
 walkBox.append(partTitle,progress,actions,chips,hint,note)
 function tip(m){
  const out=[]
  if(m.inspect34)out.push(m.inspect34)
  if(m.patterns?.length)out.push('对照实物核对安装朝向与 '+m.patterns.join('、')+' 的对应关系')
  else out.push('对照实物核对开口朝向、固定孔与防呆标记')
  if(/壳|盖/.test(m.name))out.push('查看接口开口、卡扣与固定柱是否被遮挡')
  else if(/支架|固定|柱/.test(m.name))out.push('先量支撑高度、孔位与紧固件规格，勿靠拧紧校正')
  else if(/板|PCB/i.test(m.name))out.push('对照焊盘、连接器方向与外壳避让')
  out.push('模型只作外形辨认，不可据此确定孔径、铜柱高度或装配间隙')
  return out.join('；')+'。'
 }
 function paint(){
  const m=models[current]
  partTitle.textContent='当前件 · '+(current+1)+' / '+models.length+' · '+m.name
  progress.textContent='已看 '+seen.size+' / '+models.length+' 件（'+(seen.size?[...seen].sort((a,b)=>a-b).map(i=>i+1).join('、')+' 号已看':'尚未查看')+'，未看 '+models.filter((_,i)=>!seen.has(i)).length+' 件）'
  hint.textContent='检查提示 · '+tip(m)
  if(spaceUI)spaceUI.inspectParts(actions,chips,models,current,seen,go)
  else{
   chips.replaceChildren(...models.map((x,i)=>{
    const active=i===current
    const chip=btn((seen.has(i)?'✓ ':'○ ')+x.name+(active?' · 当前':''),()=>go(i),active?'primary':'')
    if(active)chip.style.cssText='border:2px solid #d99a2b;box-shadow:0 0 0 2px #d99a2b33;font-weight:700'
    else if(!seen.has(i))chip.style.opacity='.75'
    return chip
   }))
   prev.disabled=current<=0;next.disabled=current>=models.length-1
  }
  canvas.setAttribute('aria-label','当前件 '+(current+1)+' '+m.name+'，拖动旋转结构件')
 }
 function commit(){walk?.set?.({key:walk.key,i:current,seen:[...seen].sort((a,b)=>a-b)})}
 function go(i){
  i=Math.max(0,Math.min(models.length-1,i))
  if(i===current&&seen.has(i)){select.value=String(i);draw();return}
  current=i;seen.add(current);select.value=String(current);paint();draw();commit()
 }
 canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)}
 canvas.onlostpointercapture=()=>drag=null
 canvas.onpointermove=e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.012;pitch+=(e.clientY-drag[1])*.012;drag=[e.clientX,e.clientY];if(!frame)frame=requestAnimationFrame(draw)}
 select.onchange=()=>{current=Math.max(0,Math.min(models.length-1,+select.value||0));seen.add(current);paint();draw();commit()}
 select.value=String(current);seen.add(current);paint();draw()
 if(walk?.set&&(!same||saved.i!==current||!saved.seen?.includes(current)))commit()
 host.append(spaceUI?picker:select,walkBox,canvas,caption)
}

function assembly33(panel,btn,chosen){
 const a=data.assembly33||{}
 if(!a||![0,3,4,6].includes(pos))return
 const wrap=el('section','','module29 evidenceCard');wrap.id='assembly33'
 panel.append(wrap)
 wrap.append(el('small','装配向导 · '+chosen.map(x=>x.name).join(' + ')))
 const rows=cart.assemblyPhotos?.key===JSON.stringify(cart.count30)?cart.assemblyPhotos.rows:a.photos||[]
 for(const line of a.check34||[])wrap.append(el('p','板件核对 · '+line))
 const refs=rows.filter(x=>x.kind==='实物'&&/四角/.test(x.visible)&&/铜柱|螺丝/.test(x.visible))
 if(refs.length)wrap.append(el('p','照片 '+refs.map(x=>x.id).join('、')+' · 四角疑似固定件，按 4 处复核，不按照片数累加。长度和螺纹待测。'))
 for(const clue of a.notes||[])if(/支架|固定孔|长排针|B2B/.test(clue))wrap.append(el('p','作者 · '+clue))
 const patterns=new Map()
 for(const m of a.models||[])for(const p of m.patterns||[]){
  if(!patterns.has(p))patterns.set(p,[])
  patterns.get(p).push(m.name)
 }
 const paired=[...patterns].filter(([p,n])=>n.length===2)
 if(pos===3||pos===4){
  for(const [pattern,names] of paired)wrap.append(el('small',names.join(' ↔ ')+' ｜ '+pattern+'。同布局候选，非螺纹规格。'))
  const clues=[['排线','排线|软排|FPC'],['铜柱','铜柱'],['螺丝','螺丝'],['排针','排针']]
  const table=el('details','');table.open=pos===3
  table.append(el('summary','装配辅料 · 只列缺口，不重复计购'))
  for(const [name,pattern] of clues){
   const visible=rows.filter(x=>x.kind==='实物'&&new RegExp(pattern).test(x.visible))
   const author=(a.notes||[]).find(x=>new RegExp(pattern).test(x))
   table.append(el('p',name+' ｜ '+(author|| (visible.length?'照片 '+visible.map(x=>x.id).join('、')+' 疑似可见，核实数量及规格':'无明确证据，不自动加购'))))
  }
  wrap.append(table)
  if(!data.coverage?.hazard)window.calc34(wrap,'{}')
 }
 if(pos!==4){wrap.append(btn('看照片、模型与装配顺序',()=>goStep(4)));return}
 if(!data.coverage?.hazard)show38(wrap,a)
 const r=data.kit.circuit||{},risk=data.coverage?.hazard
 if(risk)wrap.append(el('strong','高压项目 · 仅作资料对照，请勿据此自行装配或上电。'))
 const key=JSON.stringify(cart.count30),nav=el('div','','wActions'),body=el('section','')
 const steps=['辨认实物','对照结构','备齐连接件','核对板件','检查与记录']
 const current=cart.assemblyStep?.key===key?cart.assemblyStep.i:0
 function show(i){
  nav.replaceChildren();body.replaceChildren()
  steps.forEach((t,j)=>nav.append(btn((j+1)+' '+t,()=>{cart.assemblyStep={key,i:j};show(j);spaceChanged()},i===j?'primary':'')))
  body.append(el('h3',steps[i]))
  if(i===0){
   body.append(el('p','作者配图 · 点击放大。下方为 AI 观察，图片可能属于其他版本，不作为规格或数量依据。'))
   const list=cart.assemblyPhotos?.key===key?cart.assemblyPhotos.rows:a.photos||[]
   for(const id of Object.keys(pictures)){
    const x=list.find(y=>y.id===id),card=el('article','')
    const img=photo(pictures[id]);img.style.cssText='width:160px;height:112px;object-fit:contain;cursor:zoom-in'
    card.append(img,el('strong',id+' · '+(x?.kind||'未识别')),el('p',x?.visible||'请对照作者说明'),el('small',x?.check||''));body.append(card)
   }
   if(secret&&Object.keys(pictures).length)body.append(btn('重新分析公开配图',async e=>{
    if(!confirm('向 Go 发送以上项目公开配图和结构件外形摘要，不发送本机照片或工程。继续？'))return
    const owner=cart,id=liveId;e.target.disabled=true
    const rows=await api.photos33(id,secret).catch(()=>[])
    if(owner!==cart||liveId!==id||JSON.stringify(cart.count30)!==key)return
    e.target.disabled=false
    if(!rows?.length){alert('没有有效识图结果，请检查模型或网络。');return}
    cart.assemblyPhotos={key,rows};show(0);spaceChanged()
   }))
  }else if(i===1){
   body.append(el('p','先核对壳体开口、支架和接口朝向。板和外壳分别预览，尚未自动对齐。PCB 可能缺件，不能用外包高度代替板间净距。'))
   if(a.panel37){
    const zone=el('div',''),bar=el('div','','wActions'),inside=el('div',''),simple=el('div','')
    body.append(zone);zone.append(bar,simple,inside)
    window.panel37(inside,{...a.panel37,rows:[]})
    window.panel37(simple,{facts:['按作者裸板照片对照 · 不验证外壳'],steps:a.panel37.steps.slice(0,3),rows:[]})
    simple.hidden=true
    for(const label of ['裸板对照','带壳原始说明'])bar.append(btn(label,()=>{simple.hidden=label!=='裸板对照';inside.hidden=!simple.hidden}))
   }
   if(a.fit35)mount35(body,a.fit35,a.guide36)
   mesh33(body,a.models,{key,get:()=>cart.assemblyDemo,set:v=>{cart.assemblyDemo=v;spaceChanged()}},btn)
   if(paired.length)body.append(el('p','先对照上下壳四点布局，再检查插槽开口与支架。不同组件的固定点不能直接相加。'))
   if(boardData?.border&&chosen.some(b=>b.tag===publicTag)){
    const view=document.createElementNS('http://www.w3.org/2000/svg','svg')
    view.style.cssText='display:block;width:100%;height:240px;background:#102535;border-radius:12px;margin-top:12px'
    const shape=(tag,attrs)=>{const e=document.createElementNS(view.namespaceURI,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);view.append(e);return e}
    const edge=shape('path',{d:boardData.border,fill:boardData.outlineWarning?'none':'#105145',stroke:'#98d7bd','stroke-width':1})
    const keys=new Set((r.connectors||[]).filter(x=>x.tag===publicTag).flatMap(x=>x.refs.split(',')))
    for(const p of boardData.points){
     const hot=keys.has(p.ref)
     for(const pad of p.pads)shape('circle',{cx:pad[2],cy:pad[3],r:hot?1.55:.75,fill:hot?'#ffc566':'#a9bfc5'})
    }
    body.append(el('p',publicTag+' · PCB 正视参考，金色为候选连接器焊盘。两图独立缩放，未做空间配准。'),view)
    requestAnimationFrame(()=>{if(view.isConnected){const b=edge.getBBox();view.setAttribute('viewBox',[b.x-6,b.y-6,b.width+12,b.height+12].join(' '))}})
   }
  }else if(i===2){
   for(const [pat,names] of paired)body.append(el('p','干配核对 · '+names.join(' 与 ')+'，先对齐 '+pat+'，再核对开口。'))
   for(const t of a.notes||[])body.append(el('p','作者 · '+t))
   for(const x of r.connectors||[])body.append(el('p',x.tag+' '+x.refs+' · '+x.model+' · '+x.spec+' · '+(x.status==='slot'?'全装 × '+x.qty:'待核 '+x.qty+' 个位置')+'。'+x.reason))
   for(const x of r.harness||[])body.append(el('p',x))
   body.append(el('p','螺丝与铜柱 · 先核对壳体是否卡扣固定。若用紧固件，需补螺纹、孔径、板间距、有效拧入深度和实际固定点数。排线另核两端插座、同反向和走线路径。'))
  }else if(i===3){
   if(!risk){
    const guide=(a.notes||[]).join(' ')
    if(/支架/.test(guide))body.append(el('p','① 对照支架与核心板缺孔位置。② 核实插槽防呆和支撑高度。③ 比对扩展板开口与顶盖，再确认底盖孔位。不要靠拧紧螺钉校正错位。'))
    if(/B2B/.test(guide))body.append(el('p','① 分清显示板与主控板。② 对照两侧板对板连接器的方向与合高，缺图时停下。③ 核对屏幕窗口、按键及电池线避让空间，再考虑合壳。'))
   }
   for(const b of chosen){
    body.append(el('strong',b.tag+' · '+b.name))
    const row=data.coverage.boards.find(x=>x.tag===b.tag)
    if(row?.geometry)body.append(btn(publicTag===b.tag?'打开真实 PCB 图':'切换查看本板',()=>publicTag===b.tag?window.resumeEDA():pickPCB(b.tag)))
    else body.append(el('p','缺焊盘图，需补本板源文件。'))
   }
   for(const l of (r.links||[]).filter(x=>x.both>0))body.append(el('small',l.a+' '+l.x+' ↔ '+l.b+' '+l.y+' ｜ '+l.both+' 个同名信号获双侧印证，仅作定位候选'))
   body.append(el('p','先比对固定孔、外壳开口和防呆标记，再确认连接器两端。方向、间距或版本不清时停下，不要强插。'))
  }else{
   body.append(el('p','检查外壳是否压线、接口是否被挡、板件是否弯曲、是否有松动金属件。未核对的项目写在下方本步笔记。'))
   for(const t of r.alerts||[])body.append(el('p',t))
  }
  if(i<4)body.append(btn('下一项 · '+steps[i+1],()=>{cart.assemblyStep={key,i:i+1};show(i+1);spaceChanged()},'primary'))
 }
 wrap.append(nav,body);show(current)
}

;(function (global) {
  'use strict';

  var STYLE_ID = 'calc34-style';
  var EPS = 1e-9;
  var instanceSeq = 0;
  var instances = typeof WeakMap !== 'undefined' ? new WeakMap() : null;

  var THREADS = [
    { value: 'M1.6', lengths: [2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20] },
    { value: 'M2', lengths: [3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 30] },
    { value: 'M2.5', lengths: [4, 5, 6, 8, 10, 12, 16, 20, 25, 30] },
    { value: 'M3', lengths: [4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50] },
    { value: 'M4', lengths: [6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60] },
    { value: 'M5', lengths: [8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80] },
    { value: 'M6', lengths: [10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100] },
    { value: 'M8', lengths: [12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100] }
  ];
  var THREAD_VALUES = THREADS.map(function (t) { return t.value; });
  var THREAD_LENGTHS = {};
  THREADS.forEach(function (t) { THREAD_LENGTHS[t.value] = t.lengths; });

  var STANDOFF_COMMON_LENGTHS = [3, 4, 5, 6, 8, 10, 12, 15, 16, 18, 20, 25, 30, 35, 40, 45, 50, 55, 60, 70, 80];
  var DIRECTION_VALUES = ['同向', '反向'];
  var DIRECTION_OPTIONS = [
    { value: '同向', label: '已核对：同向' },
    { value: '反向', label: '已核对：反向' }
  ];

  var NUMBER_FIELDS = {
    points: { label: '已核实固定点数', unit: '点', integer: true, min: 0, placeholder: '如 4' },
    screwsPerPoint: { label: '每点螺丝数', unit: '颗/点', integer: true, min: 0, placeholder: '如 2' },
    standoffsPerPoint: { label: '每点铜柱数', unit: '颗/点', integer: true, min: 0, placeholder: '如 1' },
    stackThickness: { label: '夹层总厚', unit: 'mm', positive: true, placeholder: '如 8' },
    engagement: { label: '有效旋入', unit: 'mm', positive: true, placeholder: '如 3' },
    maxDepth: { label: '容许最大深度', unit: 'mm', positive: true, placeholder: '如 4.5' },
    gap: { label: '板间净距', unit: 'mm', positive: true, placeholder: '如 10' },
    cableCount: { label: '排线条数', unit: '条', integer: true, min: 0, placeholder: '如 2' },
    cores: { label: '芯数', unit: '芯', integer: true, min: 1, placeholder: '如 20' },
    pitch: { label: '间距', unit: 'mm', positive: true, placeholder: '如 1.27' },
    runLength: { label: '实走长度', unit: 'mm', positive: true, placeholder: '如 150' },
    margin: { label: '余量', unit: 'mm', min: 0, placeholder: '如 15' }
  };

  var SELECT_FIELDS = {
    thread: {
      label: '螺纹型号',
      placeholder: '请选择（不从孔径推断）',
      options: THREAD_VALUES,
      title: '必须手动选择螺纹型号；本工具不根据孔径猜测螺纹。'
    },
    direction: {
      label: '排线方向',
      placeholder: '未核对（请选择）',
      options: DIRECTION_OPTIONS,
      title: '排线方向须人工核对；同向/反向定义以连接器与排线图纸为准。'
    }
  };

  var SECTIONS = [
    {
      step: '01',
      title: '共用参数',
      hint: '固定点数须为已核实值；螺纹型号手动选择，不根据孔径猜测。',
      fields: ['points', 'thread']
    },
    {
      step: '02',
      title: '螺钉组',
      hint: '仅普通非沉头螺钉；公称长度按“夹层总厚 + 旋入量”落在有效旋入～容许最大深度之间筛选。',
      fields: ['screwsPerPoint', 'stackThickness', 'engagement', 'maxDepth']
    },
    {
      step: '03',
      title: '铜柱组',
      hint: '仅双内牙铜柱，长度取板间净距；旋入与最大深度同时用于两端防相碰校核。',
      fields: ['standoffsPerPoint', 'gap']
    },
    {
      step: '04',
      title: '排线组',
      hint: '每根成品长度 = 实走长度 + 余量；排线方向与线序须人工核对。',
      fields: ['cableCount', 'cores', 'pitch', 'runLength', 'margin', 'direction']
    }
  ];

  var CSS = [
    '.c34-root{--c34-ink:#14283b;--c34-muted:#667b8e;--c34-line:#dfe7ef;width:100%;max-width:1060px;margin:0 auto;color:var(--c34-ink);font-family:"Segoe UI","Microsoft YaHei","PingFang SC","Hiragino Sans GB",system-ui,-apple-system,sans-serif;font-size:14px;line-height:1.5;-webkit-text-size-adjust:100%;text-align:left}',
    '.c34-root *,.c34-root *::before,.c34-root *::after{box-sizing:border-box}',
    '.c34-root [hidden]{display:none!important}',
    '.c34-panel{background:#f4f7fa;border:1px solid #d7e1eb;border-radius:16px;overflow:hidden;box-shadow:0 12px 30px rgba(17,42,68,.10)}',
    '.c34-panel>summary{list-style:none;cursor:pointer;display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:13px 16px;background:linear-gradient(135deg,#123b3a 0%,#12515d 55%,#17496d 100%);color:#fff;user-select:none}',
    '.c34-panel>summary::-webkit-details-marker{display:none}',
    '.c34-panel>summary:focus-visible{outline:3px solid #7dd3c7;outline-offset:-3px}',
    '.c34-panel[open]>summary{border-bottom:1px solid rgba(255,255,255,.10)}',
    '.c34-headmain{flex:1 1 220px;min-width:0;display:flex;flex-direction:column;gap:2px}',
    '.c34-title{font-size:17px;font-weight:800;letter-spacing:.03em;line-height:1.25;color:#fff}',
    '.c34-sub{font-size:11.5px;line-height:1.35;color:rgba(235,248,250,.78)}',
    '.c34-headside{display:flex;align-items:center;gap:9px;margin-left:auto;min-width:0;max-width:100%}',
    '.c34-live{display:inline-block;max-width:360px;padding:4px 9px;border-radius:999px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);color:#effbfa;font-size:11px;line-height:1.4;font-variant-numeric:tabular-nums;text-align:right;overflow-wrap:anywhere}',
    '.c34-chevron{flex:0 0 auto;display:inline-flex;width:20px;height:20px;align-items:center;justify-content:center;border-radius:6px;background:rgba(255,255,255,.12);color:#fff;font-size:12px;line-height:1;transition:transform .18s ease}',
    '.c34-panel[open] .c34-chevron{transform:rotate(180deg)}',
    '.c34-body{padding:13px;display:grid;gap:11px;background:#f4f7fa}',
    '.c34-banner{display:flex;align-items:flex-start;gap:7px;padding:7px 10px;background:#fff9ea;border:1px solid #f0daa2;border-radius:10px;color:#6b4b05;font-size:11.5px;line-height:1.45}',
    '.c34-banner-dot{flex:0 0 auto;width:7px;height:7px;margin-top:5px;border-radius:50%;background:#d99104;box-shadow:0 0 0 3px rgba(217,145,4,.15)}',
    '.c34-section{background:#fff;border:1px solid var(--c34-line);border-radius:13px;padding:11px 12px;box-shadow:0 1px 2px rgba(16,42,67,.03)}',
    '.c34-sec-head{display:flex;align-items:flex-start;gap:8px;margin-bottom:9px}',
    '.c34-step{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;min-width:24px;height:22px;border-radius:7px;background:#eaf4f4;color:#0e5b57;font-size:11px;font-weight:700;letter-spacing:.03em;margin-top:1px}',
    '.c34-sec-title{margin:0;font-size:13px;line-height:1.3;color:#193247;font-weight:700}',
    '.c34-sec-hint{margin:2px 0 0;font-size:11px;line-height:1.45;color:#728497}',
    '.c34-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(142px,1fr));gap:9px 10px}',
    '.c34-field{display:flex;flex-direction:column;min-width:0}',
    '.c34-label{display:flex;align-items:baseline;gap:4px;flex-wrap:wrap;font-size:12px;line-height:1.3;font-weight:600;color:#31485e;margin-bottom:4px}',
    '.c34-unit{font-size:10.5px;font-weight:500;color:#7c8ea0}',
    '.c34-control{width:100%;min-width:0;height:35px;border:1px solid #cbd8e4;border-radius:9px;padding:0 9px;background:#fff;color:#13263a;font:inherit;font-size:13px;line-height:1.2;box-shadow:inset 0 1px 1px rgba(15,35,55,.03);transition:border-color .15s ease,box-shadow .15s ease,background-color .15s ease}',
    '.c34-control:hover{border-color:#9fb6c9}',
    '.c34-control:focus{outline:none;border-color:#0f766e;box-shadow:0 0 0 3px rgba(15,118,110,.14)}',
    '.c34-control[aria-invalid="true"]{border-color:#d64545;background:#fffafa}',
    '.c34-control[aria-invalid="true"]:focus{box-shadow:0 0 0 3px rgba(214,69,69,.14)}',
    '.c34-control::placeholder{color:#9aa9b8;opacity:1}',
    '.c34-select{padding-right:6px}',
    '.c34-results-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:1px}',
    '.c34-results-title{font-size:12px;font-weight:700;color:#40576d;letter-spacing:.04em}',
    '.c34-reset{border:1px solid #ccd8e4;background:#fff;color:#35516a;border-radius:8px;padding:4px 10px;font:inherit;font-size:11.5px;font-weight:600;cursor:pointer;transition:border-color .15s ease,color .15s ease,background-color .15s ease}',
    '.c34-reset:hover{border-color:#0f766e;color:#0f5f59;background:#f4fbfa}',
    '.c34-reset:focus-visible{outline:2px solid #0f766e;outline-offset:2px}',
    '.c34-results{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}',
    '.c34-card{--c34-accent:#0f766e;--c34-soft:#e9f6f4;background:#fff;border:1px solid var(--c34-line);border-top:3px solid var(--c34-accent);border-radius:12px;padding:11px 12px 10px;display:flex;flex-direction:column;gap:8px;min-width:0;box-shadow:0 2px 8px rgba(18,45,72,.04)}',
    '.c34-card[data-group="screws"]{--c34-accent:#0f766e;--c34-soft:#e9f6f4}',
    '.c34-card[data-group="standoffs"]{--c34-accent:#b45309;--c34-soft:#fdf3e4}',
    '.c34-card[data-group="ribbon"]{--c34-accent:#5b4bc4;--c34-soft:#efedfb}',
    '.c34-card-head{display:flex;align-items:center;justify-content:space-between;gap:8px}',
    '.c34-card-title{margin:0;font-size:14px;font-weight:700;color:#1a3147}',
    '.c34-pill{display:inline-flex;align-items:center;border:1px solid #d9e2eb;background:#eef2f6;color:#5a6b7d;border-radius:999px;padding:2px 8px;font-size:11px;font-weight:700;line-height:1.4;white-space:nowrap}',
    '.c34-pill[data-state="ok"]{background:#e5f6ef;border-color:#b8e3cf;color:#0b6b46}',
    '.c34-pill[data-state="warn"]{background:#fff4dc;border-color:#f0d28f;color:#8a5200}',
    '.c34-pill[data-state="err"]{background:#fdecec;border-color:#f3c0c0;color:#a42626}',
    '.c34-qty-row{display:flex;flex-wrap:wrap;align-items:baseline;column-gap:7px;row-gap:2px;padding:7px 9px;border-radius:9px;background:var(--c34-soft);border:1px solid rgba(15,60,80,.05)}',
    '.c34-qty-label{font-size:11px;font-weight:600;color:#5d7083}',
    '.c34-qty-value{font-size:19px;line-height:1.15;font-weight:800;color:#142c42;letter-spacing:-.01em;font-variant-numeric:tabular-nums}',
    '.c34-qty-sub{flex:1 1 100%;font-size:11px;line-height:1.35;color:#64788b;overflow-wrap:anywhere}',
    '.c34-block-title{font-size:10.5px;font-weight:700;color:#728497;letter-spacing:.06em;margin-bottom:4px}',
    '.c34-specs{display:flex;flex-direction:column;gap:5px}',
    '.c34-chip{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 7px;width:100%;border:1px solid #dbe6ee;background:#fbfdff;border-radius:9px;padding:6px 8px}',
    '.c34-chip[data-tone="warn"]{border-color:#f0d28f;background:#fffbf2}',
    '.c34-chip[data-tone="err"]{border-color:#f3c0c0;background:#fff8f8}',
    '.c34-chip-main{font-size:12.5px;font-weight:700;color:#16324a;line-height:1.35;overflow-wrap:anywhere}',
    '.c34-chip-sub{font-size:11px;line-height:1.35;color:#667b8e;overflow-wrap:anywhere}',
    '.c34-spec-empty{border:1px dashed #cfdbe6;border-radius:9px;padding:8px 9px;font-size:12px;line-height:1.45;color:#6d8092;background:#fbfdff;overflow-wrap:anywhere}',
    '.c34-spec-empty[data-tone="err"]{border-color:#efc1c1;color:#9c2b2b;background:#fff9f9}',
    '.c34-spec-empty[data-tone="warn"]{border-color:#efd595;color:#80500a;background:#fffbf2}',
    '.c34-notes{display:flex;flex-direction:column;gap:4px;margin-top:auto;padding-top:2px}',
    '.c34-note{display:flex;align-items:flex-start;gap:5px;font-size:11px;line-height:1.45;color:#63778a}',
    '.c34-note-mark{flex:0 0 auto;width:13px;text-align:center;font-weight:800;line-height:1.45;color:#8aa0b4}',
    '.c34-note[data-tone="warn"] .c34-note-mark{color:#c27803}',
    '.c34-note[data-tone="warn"] .c34-note-text{color:#7a4d07}',
    '.c34-note[data-tone="err"] .c34-note-mark{color:#c33b3b}',
    '.c34-note[data-tone="err"] .c34-note-text{color:#982b2b}',
    '.c34-note[data-tone="ok"] .c34-note-mark{color:#0f8a5f}',
    '.c34-note-text{min-width:0;overflow-wrap:anywhere}',
    '.c34-foot{display:flex;flex-direction:column;gap:3px;padding:1px 2px 0;font-size:10.5px;line-height:1.5;color:#788a9c}',
    '@media (max-width:640px){.c34-panel>summary{padding:11px 12px}.c34-title{font-size:16px}.c34-headside{width:100%;justify-content:space-between;margin-left:0}.c34-live{text-align:left;max-width:100%}.c34-body{padding:10px;gap:9px}.c34-grid{grid-template-columns:repeat(auto-fit,minmax(132px,1fr));gap:8px}.c34-results{grid-template-columns:1fr}}',
    '@media (max-width:370px){.c34-grid{grid-template-columns:1fr}}'
  ].join('');

  function fmt(n) {
    if (typeof n !== 'number' || !isFinite(n)) return '—';
    var r = Math.round(n * 1000) / 1000;
    if (Math.abs(r) < EPS) r = 0;
    if (Math.abs(r - Math.round(r)) < EPS) return String(Math.round(r));
    return r.toFixed(3).replace(/0+$/, '').replace(/\.$/, '');
  }

  function parseConfig(key) {
    var text = key == null ? '' : String(key);
    var config = null;
    var trimmed = text.trim();
    if (trimmed.charAt(0) === '{' && trimmed.charAt(trimmed.length - 1) === '}') {
      try {
        var parsed = JSON.parse(trimmed);
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) config = parsed;
      } catch (e) {
        config = null;
      }
    }
    return { keyText: text, config: config };
  }

  function ensureStyle(doc) {
    var style = doc.getElementById(STYLE_ID);
    if (!style) {
      style = doc.createElement('style');
      style.id = STYLE_ID;
      (doc.head || doc.documentElement).appendChild(style);
    }
    style.textContent = CSS;
  }

  function clearNode(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function computeScrewGroup(R, threadR) {
    var qtyMissing = [];
    var qtyErrors = [];
    ['points', 'screwsPerPoint'].forEach(function (k) {
      if (R[k].state === 'missing') qtyMissing.push(NUMBER_FIELDS[k].label);
      else if (R[k].state === 'invalid') qtyErrors.push(R[k].message);
    });
    var qtyText;
    var qtySub;
    var qtyOk = false;
    var qtyVal = null;
    if (qtyErrors.length) {
      qtyText = '检查输入';
      qtySub = qtyErrors[0];
    } else if (qtyMissing.length) {
      qtyText = '待补全';
      qtySub = '缺少：' + qtyMissing.join('、');
    } else {
      qtyVal = R.points.value * R.screwsPerPoint.value;
      qtyOk = true;
      qtyText = fmt(qtyVal) + ' 颗';
      qtySub = fmt(R.points.value) + ' 点 × ' + fmt(R.screwsPerPoint.value) + ' 颗/点';
    }

    var specMissing = [];
    var specErrors = [];
    if (threadR.state === 'missing') specMissing.push('螺纹型号');
    else if (threadR.state === 'invalid') specErrors.push('螺纹型号无效，请重新选择');
    ['stackThickness', 'engagement', 'maxDepth'].forEach(function (k) {
      if (R[k].state === 'missing') specMissing.push(NUMBER_FIELDS[k].label);
      else if (R[k].state === 'invalid') specErrors.push(R[k].message);
    });

    var gapState = R.gap.state;
    var gapMissing = gapState === 'missing';
    var gapInvalid = gapState === 'invalid';
    var gapKnown = gapState === 'ok';
    var gap = gapKnown ? R.gap.value : null;
    var specs = [];
    var specsEmpty = '';
    var specsTone = '';
    var notes = [];
    var safe = [];
    var conflict = false;
    var collisionFail = false;
    var noSafe = false;

    if (specErrors.length) {
      specsEmpty = '请修正输入后再试算。';
      specsTone = 'err';
      specErrors.forEach(function (msg) { notes.push({ tone: 'err', text: msg }); });
      if (gapInvalid) notes.push({ tone: 'err', text: R.gap.message + '；板间净距无效，尚未完成防相碰校核。' });
    } else if (specMissing.length) {
      specsEmpty = '待补全：缺少 ' + specMissing.join('、') + '。';
      specsTone = 'idle';
      if (threadR.state === 'missing') notes.push({ tone: 'info', text: '螺纹型号必须手动选择，不根据孔径推断。' });
      if (gapInvalid) notes.push({ tone: 'err', text: R.gap.message + '；板间净距无效。' });
    } else {
      var T = R.stackThickness.value;
      var E = R.engagement.value;
      var D = R.maxDepth.value;
      var thread = threadR.value;
      var targetMin = T + E;
      var targetMax = T + D;
      notes.push({
        tone: 'info',
        text: '长度区间 = 夹层总厚 ' + fmt(T) + ' + 旋入量：' + fmt(targetMin) + ' ～ ' + fmt(targetMax) + ' mm（旋入 ' + fmt(E) + ' ～ ' + fmt(D) + ' mm）。'
      });

      if (E > D + EPS) {
        conflict = true;
        specsEmpty = '深度冲突：有效旋入 ' + fmt(E) + ' mm 大于容许最大深度 ' + fmt(D) + ' mm，不存在安全旋入窗口。';
        specsTone = 'err';
        notes.push({ tone: 'err', text: '有效旋入不得大于容许最大深度；请重新核实两项深度。' });
        if (gapInvalid) notes.push({ tone: 'err', text: R.gap.message + '；板间净距无效。' });
      } else {
        var ladder = THREAD_LENGTHS[thread] || [];
        var raw = ladder.filter(function (L) { return L + EPS >= targetMin && L <= targetMax + EPS; });
        var excluded = [];
        raw.forEach(function (L) {
          var eng = L - T;
          if (gapKnown && 2 * eng >= gap - EPS) excluded.push({ length: L, eng: eng });
          else safe.push({ length: L, eng: eng });
        });

        if (safe.length) {
          specs = safe.map(function (c) {
            return {
              main: thread + ' × ' + fmt(c.length) + ' mm',
              sub: '普通非沉头 · 实际旋入 ' + fmt(c.eng) + ' mm',
              tone: ''
            };
          });
          if (gapMissing) notes.push({ tone: 'warn', text: '板间净距未填：尚未校核双内牙铜柱两端相碰，以上仅为长度候选，不能定型。' });
          if (gapInvalid) notes.push({ tone: 'err', text: R.gap.message + '；未完成双内牙防相碰校核，以上仅为长度草案。' });
          if (excluded.length) {
            notes.push({
              tone: 'warn',
              text: '已排除会使两端相碰的长度：' + excluded.map(function (c) {
                return thread + '×' + fmt(c.length) + '（旋入 ' + fmt(c.eng) + '）';
              }).join('、') + '。'
            });
          }
          if (gapKnown) {
            if (2 * D >= gap - EPS) {
              notes.push({
                tone: 'warn',
                text: '按容许最大深度两端同时旋入会相碰（2×' + fmt(D) + ' ≥ 净距 ' + fmt(gap) + ' mm）；只能按候选的实际旋入量装配，并核对铜柱内隔墙。'
              });
            } else {
              notes.push({ tone: 'ok', text: '双内牙防相碰校核通过：2×实际旋入 < 板间净距 ' + fmt(gap) + ' mm。' });
            }
          }
          notes.push({ tone: 'info', text: '仅限普通非沉头螺钉；头部外形、安装孔和螺纹配合须另行核对。' });
        } else {
          noSafe = true;
          specsTone = 'err';
          if (gapKnown && 2 * E >= gap - EPS) {
            collisionFail = true;
            specsEmpty = '无安全候选：2×有效旋入（' + fmt(2 * E) + ' mm）≥ 板间净距（' + fmt(gap) + ' mm），双内牙铜柱两端旋入会相碰。';
            notes.push({ tone: 'err', text: '即使按最小有效旋入，两端螺纹也会相碰；不得生成螺钉规格，需调整深度、净距或结构。' });
          } else if (raw.length && excluded.length) {
            specsEmpty = '无安全候选：区间 ' + fmt(targetMin) + '～' + fmt(targetMax) + ' mm 内的 ' + excluded.length + ' 个常见长度均会使两端旋入合计 ≥ 板间净距（' + fmt(gap) + ' mm）。';
            notes.push({
              tone: 'warn',
              text: '被排除的长度：' + excluded.map(function (c) {
                return thread + '×' + fmt(c.length) + '（两端 ' + fmt(2 * c.eng) + ' mm）';
              }).join('、') + '。不得向上选到超深或相碰规格。'
            });
          } else {
            specsEmpty = '无安全候选：目标区间 ' + fmt(targetMin) + '～' + fmt(targetMax) + ' mm 内没有内置常见 ' + thread + ' 长度。';
            notes.push({ tone: 'warn', text: '不得为凑标准长度而选到超深或过短规格；如采用其他标准/非标长度，须重新校核旋入量与防相碰。' });
          }
          if (gapMissing) notes.push({ tone: 'warn', text: '板间净距未填；也未校核双内牙铜柱两端相碰。' });
          else if (gapInvalid) notes.push({ tone: 'err', text: R.gap.message + '；板间净距无效。' });
          notes.push({ tone: 'info', text: '仅限普通非沉头螺钉；头部外形、安装孔和螺纹配合须另行核对。' });
        }
      }
    }

    var hasInvalid = qtyErrors.length > 0 || specErrors.length > 0 || gapInvalid || conflict;
    var missingAny = qtyMissing.length > 0 || specMissing.length > 0;
    var pillState;
    var pillText;
    if (hasInvalid) {
      pillState = 'err';
      pillText = conflict ? '深度冲突' : '需修正';
    } else if (missingAny) {
      pillState = 'idle';
      pillText = '待补全';
    } else if (gapMissing) {
      if (safe.length) {
        pillState = 'warn';
        pillText = '净距待核';
      } else {
        pillState = 'err';
        pillText = collisionFail ? '防相碰失败' : '无安全候选';
      }
    } else if (safe.length) {
      pillState = 'ok';
      pillText = '可试算';
    } else {
      pillState = 'err';
      pillText = collisionFail ? '防相碰失败' : '无安全候选';
    }

    return {
      qtyOk: qtyOk,
      qtyVal: qtyVal,
      qtyText: qtyText,
      qtySub: qtySub,
      specs: specs,
      specsEmpty: specsEmpty,
      specsTone: specsTone,
      notes: notes,
      pillState: pillState,
      pillText: pillText,
      noSafe: noSafe
    };
  }

  function computeStandoffGroup(R, threadR, screwRes) {
    var qtyMissing = [];
    var qtyErrors = [];
    ['points', 'standoffsPerPoint'].forEach(function (k) {
      if (R[k].state === 'missing') qtyMissing.push(NUMBER_FIELDS[k].label);
      else if (R[k].state === 'invalid') qtyErrors.push(R[k].message);
    });
    var qtyText;
    var qtySub;
    var qtyOk = false;
    var qtyVal = null;
    if (qtyErrors.length) {
      qtyText = '检查输入';
      qtySub = qtyErrors[0];
    } else if (qtyMissing.length) {
      qtyText = '待补全';
      qtySub = '缺少：' + qtyMissing.join('、');
    } else {
      qtyVal = R.points.value * R.standoffsPerPoint.value;
      qtyOk = true;
      qtyText = fmt(qtyVal) + ' 颗';
      qtySub = fmt(R.points.value) + ' 点 × ' + fmt(R.standoffsPerPoint.value) + ' 颗/点';
    }

    var baseMissing = [];
    var baseErrors = [];
    if (threadR.state === 'missing') baseMissing.push('螺纹型号');
    else if (threadR.state === 'invalid') baseErrors.push('螺纹型号无效，请重新选择');
    if (R.gap.state === 'missing') baseMissing.push('板间净距');
    else if (R.gap.state === 'invalid') baseErrors.push(R.gap.message);

    var depthMissing = [];
    var depthErrors = [];
    ['engagement', 'maxDepth'].forEach(function (k) {
      if (R[k].state === 'missing') depthMissing.push(NUMBER_FIELDS[k].label);
      else if (R[k].state === 'invalid') depthErrors.push(R[k].message);
    });

    var specs = [];
    var specsEmpty = '';
    var specsTone = '';
    var notes = [];
    var conflict = false;
    var collisionFail = false;
    var nonStd = false;
    var warnDepthCap = false;
    var crossWarn = false;

    if (baseErrors.length || depthErrors.length) {
      specsEmpty = '请修正输入后再试算。';
      specsTone = 'err';
      baseErrors.concat(depthErrors).forEach(function (msg) { notes.push({ tone: 'err', text: msg }); });
    } else if (baseMissing.length) {
      specsEmpty = '待补全：缺少 ' + baseMissing.join('、') + '。';
      specsTone = 'idle';
      if (threadR.state === 'missing') notes.push({ tone: 'info', text: '螺纹型号必须手动选择，不根据孔径推断。' });
    } else {
      var G = R.gap.value;
      var thread = threadR.value;
      var Eknown = R.engagement.state === 'ok';
      var Dknown = R.maxDepth.state === 'ok';
      var E = Eknown ? R.engagement.value : null;
      var D = Dknown ? R.maxDepth.value : null;

      if (Eknown && Dknown && E > D + EPS) {
        conflict = true;
        specsEmpty = '深度冲突：有效旋入 ' + fmt(E) + ' mm 大于容许最大深度 ' + fmt(D) + ' mm，无法完成双内牙校核。';
        specsTone = 'err';
        notes.push({ tone: 'err', text: '有效旋入不得大于容许最大深度；请重新核实两项深度。' });
      } else if (Eknown && 2 * E >= G - EPS) {
        collisionFail = true;
        specsEmpty = '无安全候选：2×有效旋入（' + fmt(2 * E) + ' mm）≥ 板间净距（' + fmt(G) + ' mm），双内牙铜柱两端旋入会相碰。';
        specsTone = 'err';
        notes.push({ tone: 'err', text: '即使按最小有效旋入，两端螺纹孔也会相碰；不得生成铜柱规格，需调整深度或净距。' });
      } else {
        var depthComplete = Eknown && Dknown;
        specs = [{
          main: thread + ' · 双内牙铜柱 · 长 ' + fmt(G) + ' mm',
          sub: depthComplete ? '仅双内牙 · 长度取板间净距' : '仅双内牙 · 深度待核草案',
          tone: depthComplete ? '' : 'warn'
        }];
        notes.push({ tone: 'info', text: '仅限双内牙（两端内螺纹）铜柱；公称长度按板间净距 ' + fmt(G) + ' mm 取值，空值不推断，也不按板厚反推。' });

        if (depthComplete) {
          if (2 * D >= G - EPS) {
            warnDepthCap = true;
            notes.push({
              tone: 'warn',
              text: '两端容许最大深度之和 2×' + fmt(D) + ' ≥ 净距 ' + fmt(G) + ' mm；每端实际旋入必须 < ' + fmt(G / 2) + ' mm，按螺钉候选的实际旋入控制，并核对铜柱内部隔墙。'
            });
          } else {
            notes.push({ tone: 'ok', text: '防相碰余量：2×有效旋入 = ' + fmt(2 * E) + ' mm < 板间净距 ' + fmt(G) + ' mm。' });
          }
          notes.push({ tone: 'info', text: '须核对铜柱两端内螺纹有效深度 ≥ ' + fmt(E) + ' mm，且中间隔墙完整。' });
        } else {
          var missDepth = [];
          if (!Eknown) missDepth.push('有效旋入');
          if (!Dknown) missDepth.push('容许最大深度');
          notes.push({
            tone: 'warn',
            text: '缺少 ' + missDepth.join('、') + '，尚未完成双内牙两端防相碰校核；当前仅为长度草案，不得据此定型。'
          });
          if (Eknown) notes.push({ tone: 'info', text: '已知 2×有效旋入 = ' + fmt(2 * E) + ' mm < 板间净距 ' + fmt(G) + ' mm。' });
        }

        if (STANDOFF_COMMON_LENGTHS.indexOf(G) === -1) {
          nonStd = true;
          notes.push({
            tone: 'warn',
            text: '板间净距 ' + fmt(G) + ' mm 不在内置常见铜柱长度参考表内，需人工确认可供/可加工规格；不得用相邻长度替代板间净距。'
          });
        }
        if (screwRes && screwRes.noSafe) {
          crossWarn = true;
          notes.push({ tone: 'warn', text: '螺钉组当前无安全候选，整套装配尚不成立。' });
        }
      }
    }

    var hasInvalid = qtyErrors.length > 0 || baseErrors.length > 0 || depthErrors.length > 0 || conflict;
    var requiredMissing = qtyMissing.length > 0 || baseMissing.length > 0;
    var pillState;
    var pillText;
    if (hasInvalid) {
      pillState = 'err';
      pillText = conflict ? '深度冲突' : '需修正';
    } else if (collisionFail) {
      pillState = 'err';
      pillText = '防相碰失败';
    } else if (requiredMissing) {
      pillState = 'idle';
      pillText = '待补全';
    } else if (depthMissing.length > 0) {
      pillState = 'warn';
      pillText = '深度待核';
    } else if (warnDepthCap || nonStd || crossWarn) {
      pillState = 'warn';
      pillText = '需复核';
    } else {
      pillState = 'ok';
      pillText = '可试算';
    }

    return {
      qtyOk: qtyOk,
      qtyVal: qtyVal,
      qtyText: qtyText,
      qtySub: qtySub,
      specs: specs,
      specsEmpty: specsEmpty,
      specsTone: specsTone,
      notes: notes,
      pillState: pillState,
      pillText: pillText
    };
  }

  function computeRibbonGroup(R, dirR) {
    var qtyMissing = [];
    var qtyErrors = [];
    if (R.cableCount.state === 'missing') qtyMissing.push(NUMBER_FIELDS.cableCount.label);
    else if (R.cableCount.state === 'invalid') qtyErrors.push(R.cableCount.message);
    var qtyText;
    var qtySub = '';
    var qtyOk = false;
    var qtyVal = null;
    if (qtyErrors.length) {
      qtyText = '检查输入';
      qtySub = qtyErrors[0];
    } else if (qtyMissing.length) {
      qtyText = '待补全';
      qtySub = '缺少：' + qtyMissing.join('、');
    } else {
      qtyVal = R.cableCount.value;
      qtyOk = true;
      qtyText = fmt(qtyVal) + ' 条';
      if (R.cores.state === 'ok') qtySub = '共 ' + fmt(qtyVal * R.cores.value) + ' 芯（' + fmt(qtyVal) + ' 条 × ' + fmt(R.cores.value) + ' 芯/条）';
    }

    var missing = [];
    var errors = [];
    ['cores', 'pitch', 'runLength', 'margin'].forEach(function (k) {
      if (R[k].state === 'missing') missing.push(NUMBER_FIELDS[k].label);
      else if (R[k].state === 'invalid') errors.push(R[k].message);
    });

    var specs = [];
    var specsEmpty = '';
    var specsTone = '';
    var notes = [];
    var dirMissing = dirR.state !== 'ok';

    if (errors.length) {
      specsEmpty = '请修正输入后再试算。';
      specsTone = 'err';
      errors.forEach(function (msg) { notes.push({ tone: 'err', text: msg }); });
    } else if (missing.length) {
      specsEmpty = '待补全：缺少 ' + missing.join('、') + '。';
      specsTone = 'idle';
    } else {
      var cores = R.cores.value;
      var pitch = R.pitch.value;
      var run = R.runLength.value;
      var margin = R.margin.value;
      var finished = Math.round((run + margin) * 1000) / 1000;
      specs = [{
        main: fmt(cores) + ' 芯 · ' + fmt(pitch) + ' mm 间距 · 每根 ' + fmt(finished) + ' mm',
        sub: dirMissing ? '方向：待核' : '方向：' + dirR.value,
        tone: dirMissing ? 'warn' : ''
      }];
      notes.push({
        tone: 'info',
        text: '长度口径：实走长度 ' + fmt(run) + ' mm + 余量 ' + fmt(margin) + ' mm = 每根 ' + fmt(finished) + ' mm。'
      });
      notes.push({ tone: 'info', text: '芯数与间距须与连接器匹配；本工具不凭间距推荐连接器。' });
    }

    if (dirR.state === 'missing') {
      notes.push({ tone: 'warn', text: '排线方向未核对：必须对照连接器与排线图纸确认同向/反向及线序；当前不得据此定型。' });
    } else if (dirR.state === 'ok') {
      notes.push({ tone: 'info', text: '排线方向需核：已标记为「' + dirR.value + '」，同向/反向定义仍须以连接器与排线图纸为准。' });
    }

    var hasInvalid = qtyErrors.length > 0 || errors.length > 0;
    var requiredMissing = qtyMissing.length > 0 || missing.length > 0;
    var pillState;
    var pillText;
    if (hasInvalid) {
      pillState = 'err';
      pillText = '需修正';
    } else if (requiredMissing) {
      pillState = 'idle';
      pillText = '待补全';
    } else if (dirMissing) {
      pillState = 'warn';
      pillText = '方向待核';
    } else {
      pillState = 'ok';
      pillText = '可试算';
    }

    return {
      qtyOk: qtyOk,
      qtyVal: qtyVal,
      qtyText: qtyText,
      qtySub: qtySub,
      specs: specs,
      specsEmpty: specsEmpty,
      specsTone: specsTone,
      notes: notes,
      pillState: pillState,
      pillText: pillText
    };
  }

  function calc34(host, key) {
    if (!host || typeof host.appendChild !== 'function' || !host.ownerDocument) {
      throw new TypeError('calc34: host 必须是原生 DOM 节点');
    }
    var doc = host.ownerDocument || document;
    var keyInfo = parseConfig(key);
    var config = keyInfo.config || {};

    if (instances && instances.has(host)) {
      var old = instances.get(host);
      if (old && old.parentNode === host) host.removeChild(old);
      instances.delete(host);
    }

    ensureStyle(doc);
    instanceSeq += 1;
    var ns = 'c34-' + instanceSeq;

    var titleText = typeof config.title === 'string' && config.title.trim() ? config.title.trim() : '装配辅料试算';
    var subtitleText = typeof config.subtitle === 'string' && config.subtitle.trim()
      ? config.subtitle.trim()
      : '螺钉 · 双内牙铜柱 · 排线｜实时试算草稿';
    var startOpen = config.open !== false;

    var h = function (tag, cls, text) {
      var node = doc.createElement(tag);
      if (cls) node.className = cls;
      if (text != null) node.textContent = text;
      return node;
    };

    var root = h('div', 'c34-root');
    root.setAttribute('lang', 'zh-CN');
    root.setAttribute('data-calc34-key', keyInfo.keyText);

    var panel = h('details', 'c34-panel');
    panel.open = startOpen;

    var summary = h('summary', 'c34-head');
    var headMain = h('div', 'c34-headmain');
    headMain.appendChild(h('span', 'c34-title', titleText));
    headMain.appendChild(h('span', 'c34-sub', subtitleText));
    summary.appendChild(headMain);

    var headSide = h('div', 'c34-headside');
    var live = h('span', 'c34-live', '填写后实时试算');
    live.setAttribute('role', 'status');
    live.setAttribute('aria-live', 'polite');
    headSide.appendChild(live);
    var chevron = h('span', 'c34-chevron', '▾');
    chevron.setAttribute('aria-hidden', 'true');
    headSide.appendChild(chevron);
    summary.appendChild(headSide);
    panel.appendChild(summary);

    var body = h('div', 'c34-body');
    var banner = h('div', 'c34-banner');
    var bannerDot = h('span', 'c34-banner-dot');
    bannerDot.setAttribute('aria-hidden', 'true');
    banner.appendChild(bannerDot);
    banner.appendChild(h('span', '', '仅作装配辅料试算草稿 · 空值不推断 · 螺纹不按孔径猜测 · 排线方向须核 · 禁止自动计购'));
    body.appendChild(banner);

    var inputs = {};

    if (spaceUI) {
      const form = h('div');
      form.style.display = 'contents';
      body.appendChild(form);
      var resetBtn = spaceUI.calculator(form, ns, SECTIONS, SELECT_FIELDS, NUMBER_FIELDS, inputs);
    } else {
    SECTIONS.forEach(function (sec) {
      var section = h('section', 'c34-section');
      var secHead = h('div', 'c34-sec-head');
      secHead.appendChild(h('span', 'c34-step', sec.step));
      var secText = h('div', '');
      secText.appendChild(h('h2', 'c34-sec-title', sec.title));
      secText.appendChild(h('p', 'c34-sec-hint', sec.hint));
      secHead.appendChild(secText);
      section.appendChild(secHead);

      var grid = h('div', 'c34-grid');
      sec.fields.forEach(function (name) {
        var field = h('div', 'c34-field');
        var label = h('label', 'c34-label');
        var control;
        var fullId = ns + '-' + name;

        if (SELECT_FIELDS[name]) {
          var sdef = SELECT_FIELDS[name];
          label.htmlFor = fullId;
          label.appendChild(doc.createTextNode(sdef.label));
          control = h('select', 'c34-control c34-select');
          control.id = fullId;
          control.name = name;
          if (sdef.title) control.title = sdef.title;
          var blankOpt = h('option', '', sdef.placeholder);
          blankOpt.value = '';
          control.appendChild(blankOpt);
          sdef.options.forEach(function (opt) {
            var optValue = typeof opt === 'string' ? opt : opt.value;
            var optLabel = typeof opt === 'string' ? opt : opt.label;
            var option = h('option', '', optLabel);
            option.value = optValue;
            control.appendChild(option);
          });
        } else {
          var ndef = NUMBER_FIELDS[name];
          label.htmlFor = fullId;
          label.appendChild(doc.createTextNode(ndef.label));
          if (ndef.unit) label.appendChild(h('span', 'c34-unit', ndef.unit));
          control = h('input', 'c34-control');
          control.type = 'number';
          control.id = fullId;
          control.name = name;
          control.setAttribute('inputmode', 'decimal');
          control.setAttribute('autocomplete', 'off');
          control.placeholder = ndef.placeholder || '';
          if (ndef.integer) control.step = '1';
          else control.step = 'any';
          if (ndef.positive) control.min = '0';
          else if (ndef.min != null) control.min = String(ndef.min);
        }

        inputs[name] = control;
        field.appendChild(label);
        field.appendChild(control);
        grid.appendChild(field);
      });
      section.appendChild(grid);
      body.appendChild(section);
    });

    var resultsHead = h('div', 'c34-results-head');
    resultsHead.appendChild(h('span', 'c34-results-title', '实时试算结果'));
    var resetBtn = h('button', 'c34-reset', '清空重填');
    resetBtn.type = 'button';
    resultsHead.appendChild(resetBtn);
    body.appendChild(resultsHead);
    }

    function buildCard(group, title) {
      var card = h('article', 'c34-card');
      card.setAttribute('data-group', group);
      var head = h('div', 'c34-card-head');
      head.appendChild(h('h3', 'c34-card-title', title));
      var pill = h('span', 'c34-pill', '待补全');
      pill.setAttribute('data-state', 'idle');
      head.appendChild(pill);
      card.appendChild(head);

      var qtyRow = h('div', 'c34-qty-row');
      qtyRow.appendChild(h('span', 'c34-qty-label', '数量'));
      var qty = h('strong', 'c34-qty-value', '待补全');
      qtyRow.appendChild(qty);
      var qtySub = h('span', 'c34-qty-sub', '');
      qtySub.hidden = true;
      qtyRow.appendChild(qtySub);
      card.appendChild(qtyRow);

      var block = h('div', 'c34-block');
      block.appendChild(h('div', 'c34-block-title', '候选规格'));
      var specs = h('div', 'c34-specs');
      block.appendChild(specs);
      card.appendChild(block);

      var notes = h('div', 'c34-notes');
      notes.hidden = true;
      card.appendChild(notes);
      return { card: card, pill: pill, qty: qty, qtySub: qtySub, specs: specs, notes: notes };
    }

    var results = h('div', 'c34-results');
    var refs = {
      screws: buildCard('screws', '螺钉组'),
      standoffs: buildCard('standoffs', '铜柱组'),
      ribbon: buildCard('ribbon', '排线组')
    };
    results.appendChild(refs.screws.card);
    results.appendChild(refs.standoffs.card);
    results.appendChild(refs.ribbon.card);
    body.appendChild(results);

    var foot = h('div', 'c34-foot');
    foot.appendChild(h('span', '', '口径：螺钉公称长度 = 夹层总厚 + 旋入量，候选仅普通非沉头；铜柱仅双内牙，长度取板间净距；排线每根长度 = 实走长度 + 余量。'));
    foot.appendChild(h('span', '', '数量为装配净数，不含备损；内置规格仅作候选参考，不构成库存或采购承诺，不自动计购。'));
    body.appendChild(foot);

    panel.appendChild(body);
    root.appendChild(panel);

    function parseNumberField(name) {
      var def = NUMBER_FIELDS[name];
      var el = inputs[name];
      var raw = el ? String(el.value).trim() : '';
      if (raw === '') return { state: 'missing', label: def.label };
      var n = Number(raw);
      if (!isFinite(n)) return { state: 'invalid', message: def.label + ' 需为有效数字' };
      if (def.integer && Math.abs(n - Math.round(n)) > EPS) return { state: 'invalid', message: def.label + ' 需为整数' };
      if (def.positive && !(n > 0)) return { state: 'invalid', message: def.label + ' 须大于 0' + (def.unit === 'mm' ? ' mm' : '') };
      if (def.min != null && n < def.min - EPS) return { state: 'invalid', message: def.label + ' 不得小于 ' + def.min };
      return { state: 'ok', value: n };
    }

    function parseSelectField(name) {
      var def = SELECT_FIELDS[name];
      var el = inputs[name];
      var val = el ? String(el.value) : '';
      if (val === '') return { state: 'missing' };
      var allowed = def.options.map(function (opt) { return typeof opt === 'string' ? opt : opt.value; });
      if (allowed.indexOf(val) === -1) return { state: 'invalid', message: def.label + ' 无效，请重新选择' };
      return { state: 'ok', value: val };
    }

    function renderGroup(cardRefs, res) {
      cardRefs.pill.setAttribute('data-state', res.pillState);
      cardRefs.pill.textContent = res.pillText;
      cardRefs.qty.textContent = res.qtyText;
      cardRefs.qtySub.textContent = res.qtySub || '';
      cardRefs.qtySub.hidden = !res.qtySub;

      clearNode(cardRefs.specs);
      if (res.specs && res.specs.length) {
        res.specs.forEach(function (item) {
          var chip = h('div', 'c34-chip');
          if (item.tone) chip.setAttribute('data-tone', item.tone);
          chip.appendChild(h('span', 'c34-chip-main', item.main));
          if (item.sub) chip.appendChild(h('span', 'c34-chip-sub', item.sub));
          cardRefs.specs.appendChild(chip);
        });
      } else {
        var empty = h('div', 'c34-spec-empty', res.specsEmpty || '—');
        if (res.specsTone) empty.setAttribute('data-tone', res.specsTone);
        cardRefs.specs.appendChild(empty);
      }

      clearNode(cardRefs.notes);
      var notes = res.notes || [];
      cardRefs.notes.hidden = notes.length === 0;
      notes.forEach(function (note) {
        var tone = note.tone || 'info';
        var item = h('div', 'c34-note');
        item.setAttribute('data-tone', tone);
        var markText = tone === 'err' ? '×' : tone === 'warn' ? '!' : tone === 'ok' ? '✓' : '•';
        var mark = h('span', 'c34-note-mark', markText);
        mark.setAttribute('aria-hidden', 'true');
        item.appendChild(mark);
        item.appendChild(h('span', 'c34-note-text', note.text));
        cardRefs.notes.appendChild(item);
      });
    }

    function update() {
      var R = {};
      Object.keys(NUMBER_FIELDS).forEach(function (name) {
        var res = parseNumberField(name);
        R[name] = res;
        var el = inputs[name];
        if (el) {
          if (res.state === 'invalid') el.setAttribute('aria-invalid', 'true');
          else el.removeAttribute('aria-invalid');
        }
      });

      var threadR = parseSelectField('thread');
      var dirR = parseSelectField('direction');

      var screwRes = computeScrewGroup(R, threadR);
      var standoffRes = computeStandoffGroup(R, threadR, screwRes);
      var ribbonRes = computeRibbonGroup(R, dirR);

      renderGroup(refs.screws, screwRes);
      renderGroup(refs.standoffs, standoffRes);
      renderGroup(refs.ribbon, ribbonRes);

      var anyFilled = Object.keys(inputs).some(function (name) {
        return String(inputs[name].value).trim() !== '';
      });
      if (!anyFilled) {
        live.textContent = '填写后实时试算';
      } else {
        live.textContent = '螺钉 ' + (screwRes.qtyOk ? fmt(screwRes.qtyVal) + ' 颗' : '—') +
          ' · 铜柱 ' + (standoffRes.qtyOk ? fmt(standoffRes.qtyVal) + ' 颗' : '—') +
          ' · 排线 ' + (ribbonRes.qtyOk ? fmt(ribbonRes.qtyVal) + ' 条' : '—');
      }
    }

    root.addEventListener('input', update);
    root.addEventListener('change', update);
    resetBtn.addEventListener('click', function () {
      SECTIONS.forEach(function (sec) {
        sec.fields.forEach(function (name) {
          inputs[name].value = '';
          inputs[name].removeAttribute('aria-invalid');
        });
      });
      update();
    });

    function applyDefaults() {
      var src = null;
      if (config.defaults && typeof config.defaults === 'object') src = config.defaults;
      else if (config.values && typeof config.values === 'object') src = config.values;
      else if (config && typeof config === 'object') src = config;
      if (!src) return;
      Object.keys(inputs).forEach(function (name) {
        if (!Object.prototype.hasOwnProperty.call(src, name)) return;
        var val = src[name];
        if (val == null || typeof val === 'object') return;
        var el = inputs[name];
        if (el.tagName === 'SELECT') {
          var str = String(val);
          var exists = false;
          for (var i = 0; i < el.options.length; i += 1) {
            if (el.options[i].value === str) { exists = true; break; }
          }
          if (exists) el.value = str;
        } else {
          el.value = String(val);
        }
      });
    }

    applyDefaults();
    host.appendChild(root);
    if (instances) instances.set(host, root);
    update();
    return root;
  }

  global.calc34 = calc34;
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this));

;
/* view35.js — 独立原生 Canvas 伪3D 积木装配分步演示；候选姿态，非真实安装顺序 */
(function () {
  'use strict';
  const CSS = `
.fl35{--line:rgba(157,181,224,.15);--mut:#92a4c4;position:relative;display:grid;grid-template-columns:minmax(0,1fr) minmax(250px,312px);gap:12px;box-sizing:border-box;width:100%;padding:14px;color:#eaf1ff;background:radial-gradient(900px 380px at 12% -10%,rgba(56,109,255,.2),transparent 60%),linear-gradient(145deg,#0d1422,#080c15 72%);border:1px solid var(--line);border-radius:20px;font:14px/1.55 "Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;box-shadow:0 24px 60px rgba(0,0,0,.35)}
.fl35 *{box-sizing:border-box} .fl35-head{grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:10px 16px;flex-wrap:wrap;padding:2px 4px}
.fl35-brand{display:flex;align-items:center;gap:12px;min-width:0} .fl35-logo{position:relative;flex:none;width:38px;height:38px;border-radius:12px;background:conic-gradient(from 210deg,#4aa8ff,#35d69b,#ffb454,#4aa8ff);box-shadow:0 0 24px rgba(74,168,255,.32)}
.fl35-logo::before{content:"";position:absolute;inset:5px;border-radius:8px;background:#0b101b} .fl35-logo::after{content:"";position:absolute;left:14px;top:14px;width:10px;height:10px;border-radius:2px;background:linear-gradient(135deg,#e6f4ff,#4aa8ff);transform:rotate(45deg)}
.fl35-title{margin:0;font-size:clamp(17px,2.2vw,24px);line-height:1.25;font-weight:700;overflow-wrap:anywhere} .fl35-sub{margin:2px 0 0;font-size:12px;color:var(--mut);letter-spacing:.04em}
.fl35-badge{display:inline-flex;align-items:center;gap:7px;padding:6px 11px;border:1px solid rgba(255,180,84,.38);border-radius:999px;color:#ffd9a3;background:rgba(255,160,64,.1);font-size:12px;font-weight:600;line-height:1.35;white-space:nowrap} .fl35-badge::before{content:"";width:6px;height:6px;border-radius:50%;background:#ffb454;box-shadow:0 0 10px #ffb454}
.fl35-stage{position:relative;min-width:0;height:clamp(360px,58vh,620px);border-radius:15px;overflow:hidden;border:1px solid rgba(150,180,235,.14);background:radial-gradient(ellipse at 50% 38%,rgba(60,111,220,.22),transparent 58%),radial-gradient(ellipse at 50% 108%,rgba(42,205,157,.11),transparent 52%),linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(180deg,#0e1729,#090e19);background-size:auto,auto,34px 34px,34px 34px,auto;box-shadow:inset 0 0 80px rgba(0,0,0,.35)}
.fl35-stage::after{content:"";position:absolute;left:10%;right:10%;bottom:5%;height:16%;border-radius:50%;background:radial-gradient(ellipse,rgba(0,0,0,.42),transparent 68%);filter:blur(4px);pointer-events:none} .fl35-canvas{position:absolute;inset:0;z-index:1;width:100%;height:100%;display:block;touch-action:none;cursor:grab;user-select:none;-webkit-user-select:none} .fl35-canvas.is-drag{cursor:grabbing}
.fl35-hud{position:absolute;z-index:2;left:12px;top:12px;display:flex;align-items:center;gap:8px;max-width:calc(100% - 24px);pointer-events:none} .fl35-hudNo{padding:6px 8px;border-radius:8px;font:600 11px/1 ui-monospace,Consolas,monospace;letter-spacing:.08em;color:#bfe0ff;background:rgba(9,15,28,.72);border:1px solid rgba(128,170,240,.22);backdrop-filter:blur(8px);white-space:nowrap}
.fl35-hudName{font-size:13px;font-weight:650;color:#f2f7ff;text-shadow:0 1px 8px rgba(0,0,0,.8);overflow:hidden;text-overflow:ellipsis;white-space:nowrap} .fl35-hint{position:absolute;z-index:2;right:12px;bottom:12px;padding:5px 9px;border-radius:999px;font-size:11px;color:#a9bbd9;background:rgba(9,15,28,.6);border:1px solid rgba(128,170,240,.16);backdrop-filter:blur(6px);pointer-events:none}
.fl35-side{display:flex;flex-direction:column;gap:10px;min-width:0;max-height:clamp(360px,58vh,620px);overflow:auto;padding-right:2px;scrollbar-width:thin;scrollbar-color:rgba(120,150,200,.3) transparent}
.fl35-card{padding:13px 14px;border-radius:14px;background:rgba(18,26,43,.82);border:1px solid var(--line);backdrop-filter:blur(10px)} .fl35-eyebrow{display:flex;justify-content:space-between;gap:8px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#7fd0ff} .fl35-eyebrow span:last-child{color:#7d90ae;font-weight:600}
.fl35-stepName{margin:5px 0 4px;font-size:19px;line-height:1.3;font-weight:700;overflow-wrap:anywhere} .fl35-tip{margin:0;color:#bdcbe3;font-size:13px;line-height:1.65;overflow-wrap:anywhere}
.fl35-parts{display:flex;flex-direction:column;gap:3px;margin-top:10px;padding-top:9px;border-top:1px solid rgba(157,181,224,.1);max-height:148px;overflow:auto} .fl35-part{display:grid;grid-template-columns:10px minmax(0,1fr) auto;align-items:center;gap:8px;width:100%;padding:6px 8px;border:1px solid transparent;border-radius:9px;background:transparent;color:#a9b9d4;font-family:inherit;font-size:12px;text-align:left;cursor:pointer;transition:background .18s,border-color .18s,color .18s}
.fl35-part:hover{background:rgba(120,160,230,.08);color:#e7f0ff} .fl35-part.is-active{background:rgba(75,145,255,.13);border-color:rgba(100,170,255,.28);color:#f2f8ff} .fl35-part.is-done{color:#cbd8ee}
.fl35-dot{width:9px;height:9px;border-radius:3px;box-shadow:0 0 8px currentColor} .fl35-partName{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600} .fl35-partState{font-size:10px;color:#7f93b4} .fl35-part.is-active .fl35-partState{color:#8fd0ff}
.fl35-controls{display:grid;grid-template-columns:1fr 1fr;gap:8px} .fl35-btn{appearance:none;min-height:40px;padding:9px 10px;border-radius:11px;border:1px solid rgba(150,180,230,.18);background:linear-gradient(180deg,rgba(38,52,80,.92),rgba(23,34,55,.92));color:#e7f0ff;font-family:inherit;font-size:13px;font-weight:600;line-height:1.2;cursor:pointer;transition:transform .15s,border-color .15s,background .15s}
.fl35-btn:hover:not(:disabled){border-color:rgba(120,180,255,.5);background:linear-gradient(180deg,rgba(48,68,106,.96),rgba(27,42,70,.96));transform:translateY(-1px)} .fl35-btn:active:not(:disabled){transform:translateY(0)} .fl35-btn:focus-visible,.fl35-part:focus-visible{outline:2px solid #70b7ff;outline-offset:2px} .fl35-btn:disabled{opacity:.38;cursor:not-allowed}
.fl35-btn.is-primary{border-color:rgba(100,175,255,.55);background:linear-gradient(180deg,#3b8dff,#2465d8);box-shadow:0 6px 18px rgba(38,112,230,.28)} .fl35-btn.is-primary:hover:not(:disabled){background:linear-gradient(180deg,#4c9aff,#2d70e6)} .fl35-btn.is-on{border-color:rgba(255,180,84,.52);background:linear-gradient(180deg,rgba(106,70,25,.94),rgba(67,45,20,.94));color:#ffe0b3}
.fl35-cardTitle{margin:0 0 5px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#dbe8ff} .fl35-note p{margin:0;color:#9fb1cf;font-size:12px;line-height:1.65;overflow-wrap:anywhere}
.fl35-warn{border-color:rgba(255,180,84,.22);background:linear-gradient(180deg,rgba(59,43,24,.62),rgba(26,25,28,.7))} .fl35-warn .fl35-cardTitle{color:#ffd39a} .fl35-warnList{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px} .fl35-warnList li{position:relative;padding-left:14px;color:#ecd2ae;font-size:12px;line-height:1.6;overflow-wrap:anywhere}
.fl35-warnList li::before{content:"";position:absolute;left:2px;top:.62em;width:5px;height:5px;border-radius:50%;background:#ffb454;box-shadow:0 0 8px rgba(255,180,84,.6)} .fl35-meta{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:0 4px;color:#7286a6;font-size:11px} .fl35-empty{display:block;padding:28px;text-align:center;color:#a9bcdc}
.fl35.is-narrow{grid-template-columns:minmax(0,1fr)} .fl35.is-narrow .fl35-stage{height:clamp(310px,52vh,430px)} .fl35.is-narrow .fl35-side{max-height:none;overflow:visible;padding-right:0}
@media (max-width:780px){.fl35{grid-template-columns:minmax(0,1fr)}.fl35-stage{height:clamp(310px,52vh,430px)}.fl35-side{max-height:none;overflow:visible;padding-right:0}}
@media (max-width:420px){.fl35{padding:10px;border-radius:16px;gap:10px}.fl35-stage{height:clamp(290px,48vh,380px)}.fl35-card{padding:11px 12px}.fl35-badge{font-size:11px;padding:5px 9px}.fl35-hint{display:none}}
@media (prefers-reduced-motion:reduce){.fl35 *{transition:none!important}}
`;
  const MAX_TRI = 18000, LEVELS = 48, COLORS = ['#4aa8ff', '#35d69b', '#ffb454', '#c08cff', '#ff7892', '#5fe0e6', '#f6d35b', '#ff9361'];
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
  const easeOut = t => 1 - Math.pow(1 - t, 3);
  const tag = (name, cls, text) => { const n = document.createElement(name); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  let cssDone = false;
  function injectCSS() {
    if (cssDone || document.querySelector('style[data-view35]')) { cssDone = true; return; }
    const st = tag('style'); st.setAttribute('data-view35', ''); st.textContent = CSS; (document.head || document.documentElement).appendChild(st); cssDone = true;
  }
  function makePalette(hex) {
    const n = parseInt(hex.slice(1), 16), R = n >> 16 & 255, G = n >> 8 & 255, B = n & 255, pal = [];
    for (let i = 0; i < LEVELS; i++) {
      const t = i / (LEVELS - 1), m = 0.28 + 0.72 * t, hi = t * t * 32;
      pal.push(`rgb(${Math.min(255, Math.round(R * m + hi))},${Math.min(255, Math.round(G * m + hi))},${Math.min(255, Math.round(B * m + hi))})`);
    }
    return pal;
  }
  function compile(kit) {
    const raw = [], src = Array.isArray(kit.parts) ? kit.parts : [];
    let left = MAX_TRI, requested = 0, truncated = false, minX = Infinity, minY = Infinity, minZ = Infinity, maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    for (let pi = 0; pi < src.length; pi++) {
      const p = src[pi] || {}, mesh = Array.isArray(p.mesh) ? p.mesh : [], tris = [];
      for (let i = 0; i < mesh.length; i++) { const t = mesh[i]; if (!t || t.length < 9) continue; requested++; if (left <= 0) { truncated = true; continue; } const a = []; let ok = true;
        for (let j = 0; j < 9; j++) { const v = +t[j]; if (!Number.isFinite(v)) { ok = false; break; } a.push(v); } if (!ok) continue;
        tris.push(a); left--; for (let j = 0; j < 9; j += 3) { const x = a[j], y = a[j + 1], z = a[j + 2]; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; if (z < minZ) minZ = z; if (z > maxZ) maxZ = z; }
      }
      raw.push({ name: typeof p.name === 'string' && p.name.trim() ? p.name.trim() : `零件 ${pi + 1}`, tip: typeof p.tip === 'string' ? p.tip.trim() : '', tris });
    }
    if (!raw.some(p => p.tris.length)) return null;
    const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2, cz = (minZ + maxZ) / 2, total = raw.reduce((s, p) => s + p.tris.length, 0);
    const POS = new Float32Array(total * 9), NRM = new Float32Array(total * 3), CEN = new Float32Array(total * 3), PART = new Uint16Array(total), parts = [], palCache = COLORS.map(makePalette);
    let cur = 0;
    raw.forEach((rp, pi) => {
      const start = cur, ci = pi % COLORS.length, color = COLORS[ci], pal = palCache[ci];
      let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
      for (const a of rp.tris) for (let j = 0; j < 9; j += 3) { const x = a[j], y = a[j + 1], z = a[j + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
      const pcx = (x0 + x1) / 2 - cx, pcy = (y0 + y1) / 2 - cy, pcz = (z0 + z1) / 2 - cz;
      for (const a of rp.tris) {
        const ax = a[0] - cx, ay = a[1] - cy, az = a[2] - cz, bx = a[3] - cx, by = a[4] - cy, bz = a[5] - cz, gx = a[6] - cx, gy = a[7] - cy, gz = a[8] - cz;
        const ux = bx - ax, uy = by - ay, uz = bz - az, vx = gx - ax, vy = gy - ay, vz = gz - az;
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const len = Math.hypot(nx, ny, nz); if (len < 1e-12) continue;
        nx /= len; ny /= len; nz /= len; const tx = (ax + bx + gx) / 3, ty = (ay + by + gy) / 3, tz = (az + bz + gz) / 3;
        if (nx * (tx - pcx) + ny * (ty - pcy) + nz * (tz - pcz) < 0) { nx = -nx; ny = -ny; nz = -nz; }
        const k = cur * 9, q = cur * 3; POS[k] = ax; POS[k + 1] = ay; POS[k + 2] = az; POS[k + 3] = bx; POS[k + 4] = by; POS[k + 5] = bz; POS[k + 6] = gx; POS[k + 7] = gy; POS[k + 8] = gz;
        CEN[q] = tx; CEN[q + 1] = ty; CEN[q + 2] = tz; NRM[q] = nx; NRM[q + 1] = ny; NRM[q + 2] = nz; PART[cur] = pi; cur++;
      }
      parts.push({ name: rp.name, tip: rp.tip, start, count: cur - start, color, pal });
    });
    return cur ? { parts, POS, NRM, CEN, PART, total: cur, dx: maxX - minX, dy: maxY - minY, dz: maxZ - minZ, requested, truncated } : null;
  }
  function view35(host, kit) {
    if (typeof host === 'string') host = document.querySelector(host);
    if (!host) return null;
    injectCSS(); const data = kit && typeof kit === 'object' ? compile(kit) : null;
    if (!data) { const empty = tag('div', 'fl35 fl35-empty', '没有可显示的零件网格数据。'); host.replaceChildren(empty); return { destroy() { empty.remove(); }, next() {}, prev() {}, replay() {}, toggleExplode() {}, go() {} }; }
    const title = typeof kit.title === 'string' && kit.title.trim() ? kit.title.trim() : '积木装配分步演示';
    const n = data.parts.length, gap = clamp(Math.max(data.dz * 0.5, Math.max(data.dx, data.dy) * 0.09), 10, 48), lift = clamp(Math.max(18, gap * 1.15), 18, 64);
    const warns = (Array.isArray(kit.warnings) ? kit.warnings : []).map(w => String(w == null ? '' : w).trim()).filter(Boolean);
    const wrap = tag('div', 'fl35'), head = tag('header', 'fl35-head'), brand = tag('div', 'fl35-brand'), tb = tag('div');
    tb.append(tag('h2', 'fl35-title', title), tag('p', 'fl35-sub', '分步落位 · 正交投影 · 同一毫米坐标系')); brand.append(tag('span', 'fl35-logo'), tb);
    head.append(brand, tag('span', 'fl35-badge', '候选姿态 · 非真实安装顺序'));
    const stage = tag('section', 'fl35-stage'), canvas = tag('canvas', 'fl35-canvas'); canvas.setAttribute('aria-label', '积木零件装配伪三维视图，可拖动旋转');
    const hud = tag('div', 'fl35-hud'), hudNo = tag('span', 'fl35-hudNo'), hudName = tag('span', 'fl35-hudName'); hud.append(hudNo, hudName);
    stage.append(canvas, hud, tag('span', 'fl35-hint', '拖动旋转视角'));
    const side = tag('aside', 'fl35-side'), stepCard = tag('div', 'fl35-card'), eyebrow = tag('div', 'fl35-eyebrow'), stepNo = tag('span'), stepName = tag('h3', 'fl35-stepName'), stepTip = tag('p', 'fl35-tip'), partsBox = tag('div', 'fl35-parts');
    eyebrow.append(stepNo, tag('span', '', '沿 Z 轴落位')); stepCard.append(eyebrow, stepName, stepTip, partsBox);
    const controls = tag('div', 'fl35-controls');
    let rows, bPrev, bNext, bReplay, bExpl;
    if (!spaceUI) {
      rows = data.parts.map((p, i) => {
        const b = tag('button', 'fl35-part'), dot = tag('span', 'fl35-dot'), st = tag('span', 'fl35-partState', '待开始');
        b.type = 'button'; dot.style.background = p.color; dot.style.color = p.color;
        b.append(dot, tag('span', 'fl35-partName', `${String(i + 1).padStart(2, '0')} · ${p.name}`), st);
        b.addEventListener('click', () => go(i)); partsBox.appendChild(b); return { b, st };
      });
      const mkBtn = (label, cls) => {
        const b = tag('button', 'fl35-btn' + (cls ? ' ' + cls : ''), label); b.type = 'button'; return b;
      };
      bPrev = mkBtn('‹ 上一件'); bNext = mkBtn('下一件 ›', 'is-primary'); bReplay = mkBtn('↻ 重播'); bExpl = mkBtn('爆炸图');
      bExpl.setAttribute('aria-pressed', 'false'); controls.append(bPrev, bNext, bReplay, bExpl);
      bPrev.addEventListener('click', () => { if (S.idx > 0) go(S.idx - 1); }); bNext.addEventListener('click', () => { if (S.idx < n - 1) go(S.idx + 1); }); bReplay.addEventListener('click', () => go(0)); bExpl.addEventListener('click', toggleExplode);
    }
    const note = tag('div', 'fl35-card fl35-note'); note.append(tag('h4', 'fl35-cardTitle', '候选姿态说明'), tag('p', '', '零件按输入顺序依次出现，仅用于理解候选空间姿态，不代表真实安装顺序、配合间隙或装配可行性；请以官方图纸与说明书为准。'));
    side.append(stepCard, controls, note);
    if (warns.length) { const wc = tag('div', 'fl35-card fl35-warn'), ul = tag('ul', 'fl35-warnList'); wc.append(tag('h4', 'fl35-cardTitle', '注意事项')); warns.forEach(w => ul.appendChild(tag('li', '', w))); wc.appendChild(ul); side.appendChild(wc); }
    const meta = tag('div', 'fl35-meta'); meta.append(tag('span', '', `${n} 个零件 · ${data.total.toLocaleString('en-US')} 个三角形`), tag('span', '', data.truncated ? '已按 18,000 三角形上限截取' : '实时绘制上限 18,000 三角形'));
    side.appendChild(meta); wrap.append(head, stage, side); host.replaceChildren(wrap);
    const ctx = canvas.getContext('2d'), S = { idx: 0, expl: 0, exploded: false, yaw: -0.62, elev: 0.86, anim: { part: 0, start: performance.now(), dur: 880 }, expAnim: null, raf: 0 };
    const { parts, POS, NRM, CEN, PART, total } = data, PROJ = new Float32Array(total * 6), DEPTH = new Float32Array(total), SHADE = new Uint8Array(total), order = [], byDepth = (a, b) => DEPTH[a] - DEPTH[b];
    let dead = false, DPR = 1;
    function syncUI() {
      const p = parts[S.idx]; stepNo.textContent = `步骤 ${S.idx + 1} / ${n}`; stepName.textContent = p.name; stepTip.textContent = p.tip || '按候选姿态沿 Z 轴缓动落位，具体方向与顺序请以图纸为准。';
      hudNo.textContent = `${String(S.idx + 1).padStart(2, '0')} / ${String(n).padStart(2, '0')}`; hudName.textContent = p.name;
      if (spaceUI) return spaceUI.assembly(partsBox, controls, parts, S.idx, S.exploded, go, toggleExplode);
      bPrev.disabled = S.idx === 0; bNext.disabled = S.idx === n - 1; bExpl.textContent = S.exploded ? '退出爆炸图' : '爆炸图'; bExpl.classList.toggle('is-on', S.exploded); bExpl.setAttribute('aria-pressed', String(S.exploded));
      rows.forEach((r, i) => { const active = i === S.idx, done = i < S.idx; r.b.classList.toggle('is-active', active); r.b.classList.toggle('is-done', done); if (active) r.b.setAttribute('aria-current', 'step'); else r.b.removeAttribute('aria-current'); r.st.textContent = active ? '当前' : done ? '已完成' : '待开始'; });
    }
    function render(now) {
      if (dead) return; const W = canvas.width, H = canvas.height; if (!W || !H) return; ctx.clearRect(0, 0, W, H);
      const cy = Math.cos(S.yaw), sy = Math.sin(S.yaw), ce = Math.cos(S.elev), se = Math.sin(S.elev);
      const rx = -sy, ry = cy, ux = -cy * se, uy = -sy * se, uz = ce, dx = cy * ce, dy = sy * ce, dz = se;
      const hx = data.dx / 2, hy = data.dy / 2, zLo = -data.dz / 2, zHi = data.dz / 2 + lift + (n - 1) * gap;
      let minU = Infinity, minV = Infinity, maxU = -Infinity, maxV = -Infinity;
      for (let zi = 0; zi < 2; zi++) for (let xi = 0; xi < 2; xi++) for (let yi = 0; yi < 2; yi++) { const x = xi ? hx : -hx, y = yi ? hy : -hy, z = zi ? zHi : zLo, u = x * rx + y * ry, v = -(x * ux + y * uy + z * uz); if (u < minU) minU = u; if (u > maxU) maxU = u; if (v < minV) minV = v; if (v > maxV) maxV = v; }
      const padX = 18 * DPR, aw = Math.max(1, W - padX * 2), ah = Math.max(1, H - 50 * DPR), scale = Math.min(aw / Math.max(1e-6, maxU - minU), ah / Math.max(1e-6, maxV - minV));
      const ox = padX + aw / 2 - (minU + maxU) / 2 * scale, oy = 32 * DPR + ah / 2 - (minV + maxV) / 2 * scale;
      let lx = -0.38 * rx + 0.62 * ux + 0.68 * dx, ly = -0.38 * ry + 0.62 * uy + 0.68 * dy, lz = 0.62 * uz + 0.68 * dz; const ll = Math.hypot(lx, ly, lz) || 1; lx /= ll; ly /= ll; lz /= ll;
      let count = 0;
      for (let pi = 0; pi <= S.idx && pi < n; pi++) {
        const p = parts[pi]; if (!p.count) continue; let prog = 1; if (pi === S.idx && S.anim && S.anim.part === pi) prog = easeOut(clamp((now - S.anim.start) / S.anim.dur, 0, 1));
        const offZ = pi * gap * S.expl + (1 - prog) * lift, yOff = -offZ * uz * scale, dOff = offZ * dz;
        for (let t = p.start, end = p.start + p.count; t < end; t++) {
          const q = t * 3, nd = NRM[q] * lx + NRM[q + 1] * ly + NRM[q + 2] * lz, diff = nd > 0 ? nd : 0, d2 = diff * diff, d4 = d2 * d2, d8 = d4 * d4;
          let lum = 0.16 + 0.8 * diff + (nd < 0 ? -nd * 0.1 : 0) + d8 * d8 * 0.22; if (lum > 1) lum = 1; SHADE[t] = (lum * (LEVELS - 1) + 0.5) | 0;
          const k = t * 9; let ax = ox + (POS[k] * rx + POS[k + 1] * ry) * scale, ay = oy - (POS[k] * ux + POS[k + 1] * uy + POS[k + 2] * uz) * scale + yOff;
          let bx = ox + (POS[k + 3] * rx + POS[k + 4] * ry) * scale, by = oy - (POS[k + 3] * ux + POS[k + 4] * uy + POS[k + 5] * uz) * scale + yOff;
          let gx = ox + (POS[k + 6] * rx + POS[k + 7] * ry) * scale, gy = oy - (POS[k + 6] * ux + POS[k + 7] * uy + POS[k + 8] * uz) * scale + yOff;
          const mx = (ax + bx + gx) / 3, my = (ay + by + gy) / 3, EX = 1.012;
          ax = mx + (ax - mx) * EX; bx = mx + (bx - mx) * EX; gx = mx + (gx - mx) * EX; ay = my + (ay - my) * EX; by = my + (by - my) * EX; gy = my + (gy - my) * EX;
          const area = (bx - ax) * (gy - ay) - (by - ay) * (gx - ax); if (area > -0.2 && area < 0.2) continue;
          const m = t * 6; PROJ[m] = ax; PROJ[m + 1] = ay; PROJ[m + 2] = bx; PROJ[m + 3] = by; PROJ[m + 4] = gx; PROJ[m + 5] = gy; DEPTH[t] = CEN[q] * dx + CEN[q + 1] * dy + CEN[q + 2] * dz + dOff; order[count++] = t;
        }
      }
      order.length = count; order.sort(byDepth); let last = '';
      for (let i = 0; i < count; i++) {
        const t = order[i], col = parts[PART[t]].pal[SHADE[t]]; if (col !== last) { ctx.fillStyle = col; last = col; }
        const m = t * 6; ctx.beginPath(); ctx.moveTo(PROJ[m], PROJ[m + 1]); ctx.lineTo(PROJ[m + 2], PROJ[m + 3]); ctx.lineTo(PROJ[m + 4], PROJ[m + 5]); ctx.closePath(); ctx.fill();
      }
    }
    function frame(now) {
      S.raf = 0; if (dead) return; let busy = false;
      if (S.anim && now - S.anim.start >= S.anim.dur) S.anim = null; if (S.anim) busy = true;
      if (S.expAnim) { const a = S.expAnim, t = clamp((now - a.start) / a.dur, 0, 1); S.expl = a.from + (a.to - a.from) * easeOut(t); if (t >= 1) { S.expl = a.to; S.expAnim = null; } else busy = true; }
      render(now); if (busy && !dead) S.raf = requestAnimationFrame(frame);
    }
    function kick() { if (dead) return; if (S.raf) cancelAnimationFrame(S.raf); S.raf = requestAnimationFrame(frame); }
    function go(i, animate = true) {
      if (dead) return; i = clamp(i | 0, 0, n - 1); S.idx = i; S.anim = animate ? { part: i, start: performance.now(), dur: 780 } : null; syncUI(); kick();
    }
    function toggleExplode() {
      if (dead) return; const now = performance.now(), a = S.expAnim, t = a ? clamp((now - a.start) / a.dur, 0, 1) : 1; if (a) S.expl = a.from + (a.to - a.from) * easeOut(t);
      S.exploded = !S.exploded; S.expAnim = { from: S.expl, to: S.exploded ? 1 : 0, start: now, dur: 620 }; syncUI(); kick();
    }
    let drag = null;
    canvas.addEventListener('pointerdown', e => { if (drag || (e.pointerType === 'mouse' && e.button !== 0)) return; drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; try { canvas.setPointerCapture(e.pointerId); } catch (_) {} canvas.classList.add('is-drag'); e.preventDefault(); });
    canvas.addEventListener('pointermove', e => { if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; S.yaw -= dx * 0.008; S.elev = clamp(S.elev + dy * 0.006, 0.23, 1.35); kick(); });
    const endDrag = e => { if (!drag || (e && e.pointerId !== drag.id)) return; drag = null; canvas.classList.remove('is-drag'); };
    canvas.addEventListener('pointerup', endDrag); canvas.addEventListener('pointercancel', endDrag); canvas.addEventListener('lostpointercapture', endDrag);
    function layout() {
      if (dead) return; wrap.classList.toggle('fl35-narrow', wrap.clientWidth < 740); const cw = Math.max(1, stage.clientWidth), ch = Math.max(1, stage.clientHeight), cap = total > 10000 ? 1.5 : total > 5000 ? 1.75 : 2; DPR = Math.min(window.devicePixelRatio || 1, cap);
      const w = Math.max(1, Math.round(cw * DPR)), h = Math.max(1, Math.round(ch * DPR)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } kick();
    }
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(layout) : { observe() {}, disconnect() {} }; ro.observe(wrap); ro.observe(stage);
    const onWinResize = () => layout(); window.addEventListener('resize', onWinResize);
    function destroy() {
      if (dead) return; dead = true; if (S.raf) { cancelAnimationFrame(S.raf); S.raf = 0; } S.anim = null; S.expAnim = null; ro.disconnect(); window.removeEventListener('resize', onWinResize); wrap.remove();
      spaceUI?.unmount110(partsBox); spaceUI?.unmount110(controls);
    }
    syncUI(); layout();
    return { destroy, next() { if (S.idx < n - 1) go(S.idx + 1); }, prev() { if (S.idx > 0) go(S.idx - 1); }, replay() { go(0); }, toggleExplode, go, get state() { return { step: S.idx, exploded: S.exploded, yaw: S.yaw, elev: S.elev, triangles: total }; } };
  }
  globalThis.view35 = view35;
})();

;
function mount35(body,k,g){
 const slot=el('div','')
 if(g){
  body.append(slot)
  const feed=document.getElementById('feed38')
  function adjust(report){
   const steps=report&&report.level!=='仅模型'?[{title:'反馈修订 · '+report.level,text:report.steps.join(' ')},...g.steps]:g.steps
   window.guide36(slot,{...g,steps})
   slot.querySelectorAll('.g36-dir').forEach(b=>b.onclick=()=>{const r=k.poses.find(p=>p.t.angle===Number(b.dataset.angle));if(r){draw(r);demo.go(2)}})
  }
  const rec=cart.review38
  
  if(feed){feed.applyReview38=report=>{if(slot.isConnected){slot.replaceChildren();adjust(report)}}}
  window.guide36(slot,rec&&rec.key===JSON.stringify(cart.count30||{})?{...g,steps:grade38(rec.state).level==='仅模型'?g.steps:[{title:'反馈修订 · '+grade38(rec.state).level,text:grade38(rec.state).steps.join(' ')},...g.steps]}:g)
 }
 const nav=el('div','','wActions'),stage=el('div',''),note=el('p','')
 body.append(el('strong','旋转主板 · 比较四种孔位重合方向'),nav,note,stage)
 let demo
 function draw(r){
  demo?.destroy()
  const p=r.point||r.under
  note.textContent=r.t.angle+'° · '+(p?'检测到与'+(r.point?'外壳':'底盖')+'的表面穿插，位置约 ('+p.map(v=>v.toFixed(1)).join(', ')+') mm。停下核对。':'该姿态未检出表面穿插，仍须核对实际接口。')
  note.style.color=p?'#bc4d27':'inherit'
  const b=k.base,a=(r.t.angle-b.angle)*Math.PI/180,c=Math.round(Math.cos(a)),s=Math.round(Math.sin(a))
  const parts=k.parts.map((m,i)=>i!==1?m:{...m,mesh:m.mesh.map(f=>{
   let q=[];for(let j=0;j<9;j+=3){let x=f[j]-b.dx,y=f[j+1]-b.dy;q.push(x*c-y*s+r.t.dx,x*s+y*c+r.t.dy,f[j+2])}return q
  })})
  demo=window.view35(stage,{...k,parts})
  stage.demo35=demo
 }
 const choose=r=>{
  const toggle=slot.querySelector('[data-angle="'+r.t.angle+'"]')
  if(toggle)toggle.click()
  else{draw(r);demo.go(2)}
 }
 for(const r of k.poses){
  const toggle=slot.querySelector('[data-angle="'+r.t.angle+'"]')
  if(toggle)toggle.addEventListener('click',()=>{draw(r);demo.go(2)})
  if(!spaceUI){
    const b=el('button',r.t.angle+'° · '+(r.point||r.under?'穿插':'待核'))
   b.onclick=()=>choose(r);nav.append(b)
  }
 }
 if(spaceUI)spaceUI.poses(nav,k.poses,choose)
 draw(k.poses.find(r=>r.t.angle===k.base.angle))
 const watch=new MutationObserver(()=>{if(!stage.isConnected){demo?.destroy();watch.disconnect()}})
 watch.observe(document.body,{childList:true,subtree:true})
}

;globalThis.guide36 = function guide36(host, d) {
  const root = typeof host === "string" ? (document.querySelector(host) || document.getElementById(host)) : host;
  if (!root) return;
  d = d || {};
  const parts = Array.isArray(d.parts) ? d.parts : [], poses = Array.isArray(d.poses) ? d.poses : [];
  const evidence = Array.isArray(d.evidence) ? d.evidence : [], steps = Array.isArray(d.steps) ? d.steps : [];
  const NS = "http://www.w3.org/2000/svg";
  const h = (tag, cls, text) => { const el = document.createElement(tag); if (cls) el.className = cls; if (text != null) el.textContent = text; return el; };
  const s = (tag, attrs, text) => { const el = document.createElementNS(NS, tag); for (const k in attrs || {}) el.setAttribute(k, attrs[k]); if (text != null) el.textContent = text; return el; };
  if (!document.getElementById("guide36-style")) {
    const st = document.createElement("style");
    st.id = "guide36-style";
    st.textContent = `.g36{--ink:#123b37;--mut:#5b7773;--teal:#0f766e;--aqua:#14b8a6;--line:#d6e8e4;font:14px/1.55 "Microsoft YaHei","PingFang SC","Noto Sans SC",system-ui,sans-serif;color:var(--ink);background:#f2f9f7;border:1px solid var(--line);border-radius:20px;padding:20px;max-width:1080px;margin:0 auto;box-sizing:border-box;box-shadow:0 18px 50px rgba(15,118,110,.10)}
.g36 *{box-sizing:border-box}
.g36-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;margin-bottom:16px;flex-wrap:wrap}
.g36-kicker{font-size:11px;letter-spacing:.16em;color:var(--teal);font-weight:800;margin:0 0 4px} .g36-title{font-size:25px;line-height:1.2;margin:0;letter-spacing:-.02em}
.g36-pill{display:inline-flex;align-items:center;gap:7px;background:#e0f4ef;color:#0c5f57;border:1px solid #c3e8df;padding:6px 11px;border-radius:999px;font-weight:700;font-size:12px}
.g36-pill i{width:7px;height:7px;border-radius:50%;background:var(--aqua);box-shadow:0 0 0 4px rgba(20,184,166,.15)}
.g36-layout{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:16px;align-items:start}
.g36-panel{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px;min-width:0}
.g36-dirs{display:flex;align-items:center;gap:6px;margin-bottom:12px;flex-wrap:wrap} .g36-dirs b{font-size:12px;color:var(--mut);margin-right:4px}
.g36-dir{flex:1;min-width:54px;border:1px solid var(--line);background:#f7fbfa;color:#355853;border-radius:9px;padding:7px 4px;font-family:inherit;font-size:12px;font-weight:700;line-height:1.2;cursor:pointer;transition:.18s}
.g36-dir:hover{border-color:#7ccfc4;color:var(--teal)} .g36-dir.on{background:var(--teal);border-color:var(--teal);color:#fff;box-shadow:0 5px 14px rgba(15,118,110,.25)}
.g36-board{display:block;width:100%;max-width:560px;aspect-ratio:1;margin:0 auto;background:#073f3a;border-radius:13px;border:1px solid #0e5f56;box-shadow:inset 0 0 0 4px #0b544c,inset 0 12px 30px rgba(0,0,0,.22)}
.g36-part rect{fill:#e6f7f2;stroke:#67c9ba;stroke-width:.55;transition:fill .15s,stroke .15s} .g36-part text{fill:#073d38;font-family:"Segoe UI",Arial,sans-serif;font-weight:700;pointer-events:none;user-select:none}
.g36-part.on rect{fill:#ffd59a;stroke:#ff8b61;stroke-width:1.15;filter:drop-shadow(0 0 2.5px rgba(255,170,110,.95))} .g36-part.on text{fill:#652411;font-weight:900}
.g36-meta{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;color:var(--mut);font-size:11px;margin:9px 2px 0} .g36-note{margin:10px 2px 0;padding:9px 11px;border-radius:10px;background:#eef8f6;border:1px solid #d9ede9;color:#526e69;font-size:11.5px;line-height:1.55}
.g36-side{display:grid;gap:12px;min-width:0} .g36-sec-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:9px;gap:8px}
.g36-sec-title{font-size:13px;font-weight:800;margin:0;display:flex;align-items:center;gap:7px} .g36-sec-title:before{content:"";width:4px;height:13px;border-radius:2px;background:var(--aqua)} .g36-count{font-size:11px;color:var(--teal);background:#e7f6f3;border-radius:999px;padding:2px 8px;font-weight:800;white-space:nowrap}
.g36-hits{display:grid;gap:6px;max-height:168px;overflow:auto}
.g36-hit{display:flex;align-items:center;gap:9px;width:100%;text-align:left;border:1px solid var(--line);background:#fbfefd;border-radius:10px;padding:8px 10px;cursor:pointer;color:var(--ink);font:inherit;transition:.15s}
.g36-hit:hover{border-color:#7ccfc4;background:#f3fbf9} .g36-hit.on{border-color:#ff9a74;background:#fff4e9;box-shadow:0 0 0 2px rgba(255,154,116,.18)}
.g36-hit-ref{font-weight:900;color:var(--teal);font-size:12px;background:#e7f6f3;border-radius:6px;padding:3px 6px;min-width:38px;text-align:center} .g36-hit.on .g36-hit-ref{background:#ffe0b8;color:#8c321c}
.g36-hit-label{flex:1;min-width:0;font-size:12px;color:#385852;overflow:hidden;text-overflow:ellipsis;white-space:nowrap} .g36-hit-ico{color:#9ab5b0;font-size:12px} .g36-empty{font-size:12px;color:var(--mut);background:#f7fbfa;border:1px dashed var(--line);border-radius:10px;padding:14px;text-align:center}
.g36-coord{margin-top:10px;border-radius:11px;background:#0f3f3a;color:#d9f7f1;padding:10px 12px;min-height:64px}
.g36-coord small{display:block;color:#8cc9c0;font-size:10.5px;letter-spacing:.08em;margin-bottom:3px} .g36-coord strong{display:block;font:800 16px/1.35 "Consolas","SFMono-Regular",monospace;color:#fff;word-break:break-word} .g36-coord span{display:block;font-size:11px;color:#a8d9d2;margin-top:3px}
.g36-evidence{display:flex;flex-wrap:wrap;gap:6px} .g36-ev{display:inline-flex;align-items:center;gap:6px;font-size:11px;color:#3c5d58;background:#f6fbfa;border:1px solid var(--line);border-radius:8px;padding:5px 8px;max-width:100%;word-break:break-word} .g36-ev:before{content:"▣";color:var(--aqua);font-size:11px}
.g36-step{background:#f3faf8;border:1px solid var(--line);border-radius:12px;padding:11px 12px} .g36-step-top{display:flex;justify-content:space-between;gap:8px;align-items:center;margin-bottom:5px} .g36-step-title{font-size:13px;font-weight:800;color:#123b37} .g36-step-no{font-size:10.5px;color:var(--teal);font-weight:800;background:#dff3ee;border-radius:999px;padding:2px 7px;white-space:nowrap}
.g36-step-text{font-size:12px;color:#516d68;margin:0;line-height:1.65;min-height:40px} .g36-step-nav{display:flex;justify-content:space-between;gap:8px;margin-top:10px}
.g36-btn{border:1px solid #bfe3dc;background:#fff;color:var(--teal);border-radius:8px;padding:6px 11px;font-family:inherit;font-size:12px;font-weight:700;line-height:1.2;cursor:pointer;transition:.15s} .g36-btn:hover:not(:disabled){background:#eaf8f5} .g36-btn:disabled{opacity:.38;cursor:default}
.g36-btn.next{background:var(--teal);border-color:var(--teal);color:#fff} .g36-btn.next:hover:not(:disabled){background:#0b625b} .g36 button:focus-visible{outline:2px solid #f59e0b;outline-offset:2px}
@media(max-width:760px){.g36{padding:14px;border-radius:16px}.g36-layout{grid-template-columns:1fr}.g36-title{font-size:22px}.g36-hits{max-height:none}}
@media(prefers-reduced-motion:reduce){.g36 *{transition:none!important;animation:none!important}}`;
    document.head.append(st);
  }
  root.classList.add("g36"); root.textContent = "";
  const dirs = [0, 90, 180, 270];
  const norm = a => { const n = parseFloat(a); return Number.isFinite(n) ? ((n % 360) + 360) % 360 : null; };
  let angle = [norm(d.angle), norm(poses[0] && poses[0].angle), 0].find(a => dirs.includes(a));
  const labelOf = ref => { const p = parts.find(q => String(q.ref) === String(ref)); return p && p.label != null ? String(p.label) : ""; };
  const poseAt = deg => poses.find(p => norm(p.angle) === deg);
  const head = h("div", "g36-head"), tw = h("div"), pill = h("div", "g36-pill"), pillTxt = h("span");
  tw.append(h("p", "g36-kicker", "装配核查 · 俯视定位"), h("h1", "g36-title", "实物装配核查面板")); pill.append(h("i"), pillTxt); head.append(tw, pill);
  const dirsBar = h("div", "g36-dirs");
  const choose = deg => { angle = deg; paintHits(); };
  let dirBtns;
  if (spaceUI) dirBtns = spaceUI.directions(dirsBar, dirs, choose);
  else {
    dirsBar.append(h("b", "", "核对方向"));
    dirBtns = dirs.map(deg => {
      const b = h("button", "g36-dir", deg + "°");
      b.type = "button"; b.dataset.angle = deg; b.addEventListener("click", () => choose(deg)); dirsBar.append(b); return b;
    });
  }
  const board = s("svg", { class: "g36-board", viewBox: "0 0 90 90", role: "img", "aria-label": "PCB 俯视图，板 90×90，原点位于左下角" });
  board.append(s("title", {}, "PCB 俯视图：板 90×90，原点位于左下角"), s("rect", { x: .6, y: .6, width: 88.8, height: 88.8, rx: 2, fill: "#0c554d", stroke: "#2a9d8f", "stroke-width": 1.2 }));
  for (let v = 10; v < 90; v += 10) { board.append(s("line", { x1: v, y1: 1, x2: v, y2: 89, stroke: "#9fe8dc", "stroke-opacity": .11, "stroke-width": .35 })); board.append(s("line", { x1: 1, y1: v, x2: 89, y2: v, stroke: "#9fe8dc", "stroke-opacity": .11, "stroke-width": .35 })); }
  [[5, 85], [85, 85], [5, 5], [85, 5]].forEach(([cx, cy]) => board.append(s("circle", { cx, cy, r: 1.6, fill: "#073f3a", stroke: "#42b6a6", "stroke-width": .55 })));
  parts.forEach(p => {
    const ref = p.ref == null ? "" : String(p.ref), w = Number(p.w) || 0, ht = Number(p.h) || 0, cx = Number(p.x) || 0, cy = 90 - (Number(p.y) || 0);
    const g = s("g", { class: "g36-part", "data-ref": ref }), rx = Math.min(1.2, w / 4, ht / 4), fs = Math.max(1.7, Math.min(3.6, ht * .42, w * .78 / Math.max(1, ref.length * .62)));
    g.append(s("title", {}, (ref + (p.label != null ? " · " + p.label : "")).trim()), s("rect", { x: cx - w / 2, y: cy - ht / 2, width: w, height: ht, rx: rx.toFixed(2) }), s("text", { x: cx, y: cy, "text-anchor": "middle", "dominant-baseline": "central", "font-size": fs.toFixed(2) }, ref)); board.append(g);
  });
  const meta = h("div", "g36-meta"); meta.append(h("span", "", "原点左下 · 板 90×90 · 俯视"), h("span", "", "单位：mm"));
  const note = h("p", "g36-note", "说明：同位号可能是最近候选，请结合穿插坐标与照片证据复核；四向切换只更新核对数据，板图始终保持原始坐标。"), left = h("section", "g36-panel"); left.append(dirsBar, board, meta, note);
  const hitsHead = h("div", "g36-sec-head"), hitsCount = h("span", "g36-count", ""), hitsBox = h("div", "g36-hits"), coord = h("div", "g36-coord");
  hitsHead.append(h("h2", "g36-sec-title", "冲突列表"), hitsCount); const listPanel = h("section", "g36-panel"); listPanel.append(hitsHead, hitsBox, coord);
  const evHead = h("div", "g36-sec-head"), evBox = h("div", "g36-evidence"), evPanel = h("section", "g36-panel");
  evHead.append(h("h2", "g36-sec-title", "照片证据"), h("span", "g36-count", evidence.length + " 张"));
  if (evidence.length) evidence.forEach(x => evBox.append(h("span", "g36-ev", String(x)))); else evBox.append(h("div", "g36-empty", "暂无照片证据")); evPanel.append(evHead, evBox);
  const stepHead = h("div", "g36-sec-head"), stepBody = h("div", "g36-step"), stepTop = h("div", "g36-step-top"), stepTitle = h("strong", "g36-step-title", ""), stepNo = h("span", "g36-step-no", ""), stepText = h("p", "g36-step-text", ""), stepNav = h("div", "g36-step-nav"), stepPanel = h("section", "g36-panel");
  const [prevBtn, nextBtn] = spaceUI ? spaceUI.stepNav(stepNav) : [h("button", "g36-btn", "← 上一步"), h("button", "g36-btn next", "下一步 →")];
  if (!spaceUI) { prevBtn.type = nextBtn.type = "button"; stepNav.append(prevBtn, nextBtn); }
  stepHead.append(h("h2", "g36-sec-title", "装配教程"), h("span", "g36-count", "上一步 / 下一步"));
  stepTop.append(stepTitle, stepNo); stepBody.append(stepTop, stepText, stepNav); stepPanel.append(stepHead, stepBody);
  const side = h("div", "g36-side"), layout = h("div", "g36-layout"); side.append(listPanel, evPanel, stepPanel); layout.append(left, side); root.append(head, layout);
  let step = 0;
  const paintStep = () => {
    if (!steps.length) { stepNo.textContent = "0 / 0"; stepTitle.textContent = "暂无教程"; stepText.textContent = "未提供装配步骤。"; prevBtn.disabled = nextBtn.disabled = true; return; }
    step = Math.max(0, Math.min(step, steps.length - 1)); const cur = steps[step] || {};
    stepNo.textContent = `第 ${step + 1} / ${steps.length} 步`; stepTitle.textContent = cur.title || `步骤 ${step + 1}`; stepText.textContent = cur.text || "";
    prevBtn.disabled = step === 0; nextBtn.disabled = step === steps.length - 1;
  };
  const pickHit = (hit, btn) => {
    hitsBox.querySelectorAll(".g36-hit.on").forEach(el => el.classList.remove("on")); board.querySelectorAll(".g36-part.on").forEach(el => el.classList.remove("on")); btn.classList.add("on");
    const ref = hit && hit.ref != null ? String(hit.ref) : "—", pt = hit && Array.isArray(hit.point) ? hit.point.slice(0, 3) : [];
    board.querySelectorAll(".g36-part").forEach(el => { if (el.getAttribute("data-ref") === ref) el.classList.add("on"); });
    const vals = pt.map(v => Number.isFinite(Number(v)) ? Number(v).toFixed(2) : "—");
    coord.textContent = ""; coord.append(h("small", "", "首个穿插坐标" + (ref !== "—" ? " · " + ref : "")), h("strong", "", vals.length ? "(" + vals.join(", ") + ")" : "未提供坐标"), h("span", "", ref + " · " + (labelOf(ref) || "未匹配到元件")));
  };
  const paintHits = () => {
    coord.textContent = ""; const pose = poseAt(angle), hits = pose && Array.isArray(pose.hits) ? pose.hits : [];
    hitsCount.textContent = hits.length + " 处"; pillTxt.textContent = `当前核对 ${angle}° · ${hits.length} 处冲突`; dirBtns.forEach(b => b.classList.toggle("on", +b.dataset.angle === angle));
    board.querySelectorAll(".g36-part.on").forEach(el => el.classList.remove("on"));
    coord.append(h("small", "", "首个穿插坐标"), h("strong", "", hits.length ? "点击冲突列表定位" : "当前方向无穿插"), h("span", "", "板图保持原始俯视坐标"));
    if (spaceUI) return spaceUI.conflictList(hitsBox, hits, labelOf, pickHit);
    hitsBox.textContent = "";
    if (!hits.length) { hitsBox.append(h("div", "g36-empty", "当前方向未发现穿插冲突")); return; }
    hits.forEach(hit => {
      const ref = hit && hit.ref != null ? String(hit.ref) : "—", btn = h("button", "g36-hit"); btn.type = "button";
      btn.append(h("span", "g36-hit-ref", ref), h("span", "g36-hit-label", labelOf(ref) || "未匹配到元件"), h("span", "g36-hit-ico", "◎"));
      btn.addEventListener("click", () => pickHit(hit, btn)); hitsBox.append(btn);
    });
    pickHit(hits[0], hitsBox.firstElementChild);
  };
  prevBtn.addEventListener("click", () => { if (step > 0) { step--; paintStep(); } });
  nextBtn.addEventListener("click", () => { if (step < steps.length - 1) { step++; paintStep(); } });
  paintHits(); paintStep();
};

;globalThis.panel37 = (host, d = {}) => {
  const target = typeof host === 'string' ? document.querySelector(host) : host;
  const doc = (target && target.ownerDocument) || document;
  const mount = target && (target.shadowRoot || target);
  if (!mount || typeof mount.replaceChildren !== 'function') return;
  d = d && typeof d === 'object' ? d : {};
  const facts = Array.isArray(d.facts) ? d.facts : [], rows = Array.isArray(d.rows) ? d.rows : [], steps = Array.isArray(d.steps) ? d.steps : [];
  const E = (tag, cls, text) => { const n = doc.createElement(tag); if (cls) n.className = cls; if (text !== undefined && text !== null) n.textContent = text; return n; };
  const txt = (v, fallback) => { const s = v === undefined || v === null ? '' : String(v).trim(); return s || fallback; };
  const num = v => { if (v === null || v === undefined || (typeof v === 'string' && v.trim() === '')) return null; const n = typeof v === 'number' ? v : Number(v); return Number.isFinite(n) ? n : null; };
  const fmt = n => { const r = Math.round(n * 10000) / 10000; return String(Object.is(r, -0) ? 0 : r); };
  const css = E('style');
  css.textContent = `
.p37{--ink:#182230;--line:#dce3ec;font:14px/1.5 system-ui,-apple-system,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;color:var(--ink);background:#f3f5f8;border:1px solid var(--line);border-radius:18px;overflow:hidden;max-width:1080px;margin:0 auto;box-shadow:0 12px 32px rgba(16,24,40,.08)}
.p37 *{box-sizing:border-box}
.p37 .hero{background:radial-gradient(900px 240px at 88% -50%,#5b8def55,transparent 62%),linear-gradient(135deg,#101b2d,#1c2d47 60%,#253b59);color:#fff;padding:20px 22px 18px}
.p37 .eyebrow{font-size:11px;font-weight:700;letter-spacing:.14em;color:#9fc0ff}.p37 h2{margin:4px 0;font-size:22px;line-height:1.25;letter-spacing:.01em}
.p37 .sub{margin:0;color:#cbd5e1;font-size:12.5px}
.p37 .facts{display:flex;flex-wrap:wrap;gap:6px;list-style:none;padding:0;margin:12px 0 0}
.p37 .facts li{font-size:12px;line-height:1.4;color:#e2e8f0;background:#ffffff14;border:1px solid #ffffff24;border-radius:999px;padding:4px 9px}
.p37 .body{padding:16px 18px 18px;display:grid;gap:14px}
.p37 .rule{background:#fff8eb;border:1px solid #f5d9a8;border-left:4px solid #d97706;border-radius:10px;padding:10px 12px;color:#7c4a03;font-size:12.5px;line-height:1.6}
.p37 .head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px}.p37 h3{margin:0;font-size:14px}.p37 .tag{font-size:11px;color:#475467;background:#e9eef5;border-radius:999px;padding:2px 8px;white-space:nowrap}
.p37 .list{display:grid;gap:8px}.p37 .row{display:grid;grid-template-columns:minmax(190px,1.25fr) minmax(130px,.8fr) minmax(110px,.65fr) minmax(190px,1.15fr);gap:12px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:12px;padding:11px 12px;transition:border-color .15s,background .15s,box-shadow .15s}
.p37 .row[data-state="danger"]{border-color:#f04438;background:#fff8f7;box-shadow:0 0 0 3px #f0443820}
.p37 .ref{font-weight:800;font-size:14px;color:#101828}.p37 .meta,.p37 .src{font-size:11.5px;color:#667085;margin-top:2px;overflow-wrap:anywhere}.p37 .meta{font-size:12px;color:#475467}
.p37 .flag{display:inline-block;font-size:11px;font-weight:700;color:#b42318;background:#fee4e2;border-radius:5px;padding:1px 5px;margin-left:4px}.p37 .lab{display:block;font-size:11px;font-weight:700;color:#667085;letter-spacing:.04em;margin-bottom:4px}
.p37 input[type=number]{width:100%;min-width:0;height:36px;border:1px solid #cbd5e1;border-radius:8px;padding:0 10px;font-family:inherit;font-size:14px;font-weight:700;font-variant-numeric:tabular-nums;color:#101828;background:#fff;outline:none}
.p37 input[type=number]:focus{border-color:#3b6fd8;box-shadow:0 0 0 3px #3b6fd826}.p37 input[type=number]::placeholder{color:#98a2b3;font-weight:500}
.p37 .diff{min-height:36px;display:flex;align-items:center;font-size:15px;font-weight:800;font-variant-numeric:tabular-nums;color:#475467}.p37 .diff[data-tone="plus"]{color:#b54708}.p37 .diff[data-tone="minus"]{color:#175cd3}
.p37 .status{min-height:36px;display:flex;align-items:center;font-size:12px;font-weight:600;line-height:1.45;border-radius:8px;padding:6px 8px;background:#f2f4f7;color:#475467}.p37 .row[data-state="danger"] .status{background:#fee4e2;color:#912018}.p37 .row[data-state="warn"] .status{background:#fff4e5;color:#8a4b08}
.p37 .steps{display:grid;gap:8px;list-style:none;margin:0;padding:0}.p37 .step label{display:flex;gap:10px;align-items:flex-start;background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 12px;cursor:pointer;transition:background .15s,border-color .15s}
.p37 .step input{width:16px;height:16px;margin:2px 0 0;accent-color:#2f5fb3;flex:0 0 auto;cursor:pointer}.p37 .num{font-size:11px;font-weight:800;color:#2f5fb3;background:#eaf1ff;border-radius:6px;padding:1px 6px;flex:0 0 auto;margin-top:1px;font-variant-numeric:tabular-nums}
.p37 .stitle{font-weight:700;font-size:13px;color:#1d2939}.p37 .stext{font-size:12px;color:#667085;margin-top:1px}.p37 .step.done{background:#f8fafc;border-color:#d5dde8}.p37 .step.done .stitle,.p37 .step.done .stext{color:#98a2b3;text-decoration:line-through}
.p37 .foot{margin:0;font-size:11.5px;color:#667085;line-height:1.55}.p37 .empty{font-size:12px;color:#667085;border:1px dashed #cbd5e1;border-radius:10px;padding:10px 12px;background:#fafbfc}
@media(max-width:760px){.p37 .hero{padding:16px}.p37 .body{padding:13px;gap:12px}.p37 .row{grid-template-columns:1fr 1fr;gap:9px 10px}.p37 .info,.p37 .verdict{grid-column:1/-1}}
@media(prefers-reduced-motion:reduce){.p37 *{transition:none!important}}
`;
  const root = E('section', 'p37'), hero = E('header', 'hero');
  hero.append(E('div', 'eyebrow', 'PANEL 37 · 装配前量测核对'), E('h2', '', '先量，再对照；超过可用高度先暂停'), E('p', 'sub', '模型值以 STEP 板面以上高度计，单位 mm；实测请逐项填写。'));
  if (facts.length) { const ul = E('ul', 'facts'); facts.forEach(f => ul.append(E('li', '', String(f ?? '')))); hero.append(ul); }
  root.append(css, hero);
  const body = E('div', 'body'), rule = E('div', 'rule');
  rule.append(E('strong', '', '判定边界：'), '实测大于可用高度 → 提示暂停；未超限、低于模型或可用高度均不能判兼容；空值不推断。');
  body.append(rule);
  const rowsSec = E('section'), rowsHead = E('div', 'head'), rowList = E('div', 'list');
  rowsHead.append(E('h3', '', '量测项'), E('span', 'tag', '空值不推断')); rowsSec.append(rowsHead);
  if (rows.length) rows.forEach(r => {
    r = r && typeof r === 'object' ? r : {};
    const model = num(r.model), limit = num(r.limit), ref = txt(r.ref, '未命名项'), row = E('div', 'row');
    row.dataset.state = 'idle';
    const info = E('div', 'cell info'), meta = E('div', 'meta');
    info.append(E('div', 'ref', ref)); meta.append(`模型 ${model === null ? '—' : fmt(model) + ' mm'} · 可用 ${limit === null ? '未提供' : fmt(limit) + ' mm'}`);
    if (model !== null && limit !== null && model > limit) meta.append(E('span', 'flag', '模型已高于可用高度'));
    info.append(meta, E('div', 'src', `资料：${txt(r.source, '未提供说明')}`));
    const field = E('label', 'cell'), input = spaceUI ? spaceUI.height(field, ref) : E('input');
    if (!spaceUI) {
      input.type = 'number'; input.step = 'any'; input.min = '0'; input.inputMode = 'decimal'; input.placeholder = '填入实测 mm'; input.setAttribute('aria-label', `${ref} 实测高度 mm`);
      field.append(E('span', 'lab', '实测高度 / mm'), input);
    }
    const diffCell = E('div', 'cell'), diffOut = E('output', 'diff', '—'); diffOut.dataset.tone = 'none';
    diffCell.append(E('span', 'lab', '实测 − 模型'), diffOut);
    const verdict = E('div', 'cell verdict'), status = E('div', 'status', '待填实测 · 空值不推断');
    verdict.append(E('span', 'lab', '对照结论'), status);
    row.append(info, field, diffCell, verdict); rowList.append(row);
    const show = (text, state) => { status.textContent = text; row.dataset.state = state; };
    input.addEventListener('input', () => {
      const raw = input.value.trim(), actual = raw === '' ? null : Number(raw);
      if (actual === null) { diffOut.textContent = '—'; diffOut.dataset.tone = 'none'; show('待填实测 · 空值不推断', 'idle'); return; }
      if (!Number.isFinite(actual) || actual < 0) { diffOut.textContent = '—'; diffOut.dataset.tone = 'none'; show(actual < 0 ? '高度不能为负 · 请重填' : '请输入有效数值 · 不做推断', 'idle'); return; }
      if (model === null) { diffOut.textContent = '—'; diffOut.dataset.tone = 'none'; }
      else { const delta = Math.round((actual - model) * 10000) / 10000; diffOut.textContent = `${delta > 0 ? '+' : ''}${fmt(delta)} mm`; diffOut.dataset.tone = delta > 0 ? 'plus' : delta < 0 ? 'minus' : 'zero'; }
      if (limit !== null && actual > limit) show(`超过可用高度 ${fmt(actual - limit)} mm · 建议暂停装配`, 'danger');
      else if (limit !== null) show('未超可用高度 · 不能据此判兼容', 'warn');
      else show('未提供可用高度 · 仅记录实测，不判兼容', 'warn');
    });
  }); else rowList.append(E('div', 'empty', '暂无量测项。'));
  rowsSec.append(rowList); body.append(rowsSec);
  const stepsSec = E('section'), stepsHead = E('div', 'head'), progress = E('span', 'tag', `已勾选 0 / ${steps.length} · 仅本次预览`), stepList = E('ol', 'steps');
  if (spaceUI) spaceUI.checklist(stepsSec, steps, txt);
  else {
    stepsHead.append(E('h3', '', '分步说明'), progress); stepsSec.append(stepsHead);
    if (steps.length) steps.forEach((s, i) => {
      s = s && typeof s === 'object' ? s : {};
      const li = E('li', 'step'), label = E('label'), box = E('input'), text = E('div');
      box.type = 'checkbox'; text.append(E('div', 'stitle', txt(s.title, `步骤 ${i + 1}`)), E('div', 'stext', txt(s.text, '')));
      box.addEventListener('change', () => { li.classList.toggle('done', box.checked); progress.textContent = `已勾选 ${stepList.querySelectorAll('input:checked').length} / ${steps.length} · 仅本次预览`; });
      label.append(box, E('span', 'num', String(i + 1).padStart(2, '0')), text); li.append(label); stepList.append(li);
    }); else stepList.append(E('li', 'empty', '暂无分步说明。'));
    stepsSec.append(stepList);
  }
  body.append(stepsSec);
  body.append(E('p', 'foot', '仅本次预览：不保存输入、不写入资料、不外发；勾选仅表示本次阅读进度。量测与结论请结合实物、公差和整机装配复验。'));
  root.append(body); mount.replaceChildren(root);
};

;globalThis.grade38 = (d = {}) => {
  d = d || {};
  const m = d.measurements || {}, fit = ['unknown', 'blocked', 'clear'].includes(d.fit) ? d.fit : 'unknown';
  const photos = Array.isArray(d.photos) ? d.photos : [], reasons = [], steps = [], add = (r, s) => { reasons.push(r); steps.push(s); };
  const lim = { H2: 7.30, H3: 8.30 }, val = {}, bad = {}, blank = {};
  for (const k of ['H2', 'H3']) {
    const v = m[k], empty = v == null || (typeof v === 'string' && !v.trim());
    blank[k] = empty; bad[k] = !empty && !(typeof v === 'number' && Number.isFinite(v) && v > 0);
    val[k] = empty || bad[k] ? null : v;
  }
  const over = ['H2', 'H3'].filter(k => val[k] != null && val[k] > lim[k]), active = new Map();
  photos.forEach(p => {
    if (!p || typeof p !== 'object') return;
    const kind = ['part', 'trial'].includes(p.kind) ? p.kind : '?';
    const sig = ['blocked', 'unclear', 'clear'].includes(p.signal) ? p.signal : 'unclear';
    active.set(active.size, { kind, ref: String(p.ref ?? '未命名'), sig, obs: String(p.observation ?? '') });
  });
  const ps = [...active.values()], sigs = new Set(ps.map(p => p.sig)), trial = ps.filter(p => p.kind === 'trial');
  const cb = ps.find(p => p.sig === 'blocked'), cc = ps.find(p => p.sig === 'clear'), un = ps.find(p => p.sig === 'unclear');
  const ct = trial.find(p => (fit === 'clear' && p.sig === 'blocked') || (fit === 'blocked' && p.sig === 'clear'));
  const mixed = sigs.has('blocked') && sigs.has('clear'), conflict = mixed || !!ct;
  if(conflict)add('反馈中同时出现局部对齐和受阻。','先暂停，按位号对比照片。确认旧记录已失效后再移除。')
  if(un)add('照片仍有遮挡或信息不足。','补拍 '+(un.ref||'受阻位置')+' 侧面，带上刻度和参照面。')
  if(d.generic){
   if(cb||fit==='blocked')add('发现受阻线索。','暂停合壳，核对受阻点与安装方向。')
   else add('没有该版本的尺寸基准。','对照作者版本，补充安装孔、侧面间隙及接口近照。')
   return {level:cb||fit==='blocked'?'暂停':'待复核',steps,reasons}
  }
  if (fit === 'blocked') add('实物试装受阻，优先暂停。', '立即暂停试装与放行，排查壳体、板件、卡座和 USB 的干涉，处理后重新试装并留证。');
  for (const k of over) add(k + '=' + val[k] + ' mm 超过' + (k === 'H2' ? '局部上限 7.30' : '上限 8.30') + ' mm（原模型 0° 板底 7.1 mm 假设），优先暂停。', '暂停按原模型放行，复测 ' + k + ' 确认超限，调整结构或方案后再试装。');
  if (cb) add('照片 ' + (cb.ref||'局部') + ' 疑似受阻' + (cb.obs ? '（' + cb.obs + '）' : '') + '，按受阻优先暂停。', '暂停放行，核对受阻位置并处理后再试装与拍照。');
  const feedback = fit !== 'unknown' || ps.length > 0 || !blank.H2 || !blank.H3;
  const retest = ['H2', 'H3'].filter(k => bad[k] || (blank[k] && feedback));
  if (retest.length) {
    const detail = retest.map(k => bad[k] ? k + '=' + String(m[k]) + ' 无效' : k + ' 为空').join('，');
    add('测量值无效或缺失：' + detail + '，需重测。', '重新测量 ' + retest.join('、') + '（mm）；只接受有限正数字，复测前不要据现有数值判断。');
  }
  const noFeedback = !feedback;
  if (noFeedback) add('无实测数值、试装反馈或有效照片，仅按原模型 0° 板底 7.1 mm 假设：H2 局部上限 7.30 mm、H3 上限 8.30 mm。', '补充 H2、H3 实测值和试装/照片反馈后再分级；当前只是模型假设，不能当作整机通过。');
  const measuredOk = ['H2', 'H3'].every(k => val[k] != null) && !over.length;
  if (measuredOk && !cb && fit!=='blocked') add('H2=' + val.H2 + ' mm≤7.30 mm、H3=' + val.H3 + ' mm≤8.30 mm，实测未超限，但不等于整机通过。', '保留卡座与 USB 实物核对（对位、间隙、插拔/接触）' + (fit === 'unknown' ? '，并补做试装确认' : '') + '；不得据此推断整机通过。');
  let level = noFeedback ? '仅模型' : measuredOk ? '待核对' : '需重测';
  if (conflict || un) level = '待复核';
  if (fit === 'blocked' || over.length || (cb)) level = '暂停';
  if(level==='暂停')steps.unshift('暂停合壳，不强压。先检查受阻位置、板底高度和外壳版本。')
  if(level!=='暂停'&&measuredOk&&(!fit||fit==='unknown'))steps.push('从侧面检查卡座肩部与 USB 侧窗。')
  if(ps.length&&fit==='unknown')steps.push('照片仅是线索。已有试装结果时，请在上方记录。')
  return { level, reasons, steps };
};

;globalThis.feedback38 = (host, state, save, ask) => {
  const D = document, P = 'fb38-';
  if (typeof host === 'string') host = D.querySelector(host);
  if (!host) return;
  if (!D.getElementById('fb38-style')) {
    const s = D.createElement('style');
    s.id = 'fb38-style';
    s.textContent = '.fb38{font:13px/1.4 system-ui,sans-serif;color:#1f2933}.fb38 *{box-sizing:border-box}.fb38-root{display:grid;gap:7px;max-width:560px;padding:10px;border:1px solid #d7dde3;border-radius:8px;background:#fff}.fb38-row{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.fb38-title{font-weight:600;color:#52606d}.fb38-muted{color:#7b8794;font-size:12px}.fb38 input,.fb38 select,.fb38 button{font:inherit;padding:3px 6px;border:1px solid #cbd2d9;border-radius:5px;background:#fff;color:inherit}.fb38 button{cursor:pointer}.fb38 button:disabled{opacity:.5;cursor:default}.fb38 button.fb38-on{background:#1f6feb;color:#fff;border-color:#1f6feb}.fb38-num{width:68px}.fb38-ref{width:94px}.fb38-badge{background:#eef2f7;border-radius:9px;padding:1px 7px;font-size:12px;font-weight:600}.fb38-list{display:grid;gap:4px;margin:0;padding:0;list-style:none}.fb38-item{display:flex;gap:6px;align-items:center;padding:4px 6px;background:#f7f9fb;border-radius:5px}.fb38-item span{flex:1}.fb38-panel{display:grid;gap:4px;padding:7px 8px;background:#f7f9fb;border-radius:6px}.fb38-panel ul,.fb38-panel ol{margin:2px 0 0;padding-left:18px}.fb38-cap{font-size:12px;color:#52606d;font-weight:600}.fb38-reset{margin-left:auto}.fb38-reasons:empty::before,.fb38-steps:empty::before{content:"暂无";color:#9aa5b1}';
    (D.head || D.documentElement).appendChild(s);
  }
  const mk = (tag, cls, text) => {
    const el = D.createElement(tag);
    if (cls) el.className = P + cls;
    if (text != null) el.textContent = text;
    return el;
  };
  if (!state.measurements) state.measurements = { H2: null, H3: null };
  if (!Array.isArray(state.photos)) state.photos = [];
  if (!['unknown', 'blocked', 'clear'].includes(state.fit)) state.fit = 'unknown';
  host.classList.add('fb38');
  if (spaceUI) return spaceUI.feedback(host, state, save, ask, globalThis.grade38);
  host.replaceChildren();
  const root = mk('div', 'root'), head = mk('div', 'row');
  head.append(mk('span', 'title', '快速反馈'));
  const resetBtn = mk('button', 'reset', '清空'); resetBtn.type = 'button'; resetBtn.title = '清空并恢复默认';
  head.append(resetBtn);
  const meas = mk('div', 'row'); meas.append(mk('span', 'title', '测量'));
  const inputs = {};
  for (const key of ['H2', 'H3']) {
    const lab = mk('label', 'row', key), inp = mk('input', 'num');
    inp.type = 'number'; inp.step = 'any'; inp.placeholder = 'mm'; inp.setAttribute('aria-label', key + '（mm）');
    inp.value = state.measurements[key] == null ? '' : String(state.measurements[key]);
    inp.addEventListener('input', () => {
      const raw = inp.value.trim(), n = raw === '' ? null : Number(raw);
      state.measurements[key] = raw !== '' && Number.isFinite(n) ? n : null;
      commit();
    });
    inputs[key] = inp; lab.append(inp, mk('span', 'muted', 'mm')); meas.append(lab);
  }
  const fitRow = mk('div', 'row'); fitRow.append(mk('span', 'title', '试装'));
  const fitBtns = {};
  for (const [val, text] of [['unknown', '未知'], ['blocked', '受阻'], ['clear', '局部对齐']]) {
    const b = mk('button', '', text); b.type = 'button'; b.dataset.fit = val;
    b.addEventListener('click', () => { if (state.fit !== val) { state.fit = val; commit(); } });
    fitBtns[val] = b; fitRow.append(b);
  }
  const photoRow = mk('div', 'row'); photoRow.append(mk('span', 'title', '照片'));
  const kindSel = mk('select'); kindSel.setAttribute('aria-label', '照片类型');
  for (const [val, text] of [['part', '零件'], ['trial', '试装']]) {
    const o = mk('option', '', text); o.value = val; kindSel.append(o);
  }
  const refInp = mk('input', 'ref'); refInp.placeholder = '位号'; refInp.setAttribute('aria-label', '位号');
  const addBtn = mk('button', '', '分析照片'); addBtn.type = 'button';
  photoRow.append(kindSel, refInp, addBtn);
  const list = mk('ul', 'list'), empty = mk('div', 'muted', '暂无观察记录'), panel = mk('div', 'panel');
  const levelRow = mk('div', 'row'); levelRow.append(mk('span', 'cap', '分级'), mk('span', 'badge', '—'));
  const levelEl = levelRow.lastChild;
  panel.append(levelRow, mk('div', 'cap', '理由'), mk('ul', 'reasons'), mk('div', 'cap', '修订后下一步'), mk('ol', 'steps'));
  const reasonsEl = panel.querySelector('.fb38-reasons'), stepsEl = panel.querySelector('.fb38-steps');
  let busy = false, seq = 0;
  const fill = (el, arr) => { el.replaceChildren(); arr.forEach(x => el.append(mk('li', '', String(x)))); };
  const paint = () => {
    for (const val of Object.keys(fitBtns)) {
      const on = state.fit === val;
      fitBtns[val].classList.toggle('fb38-on', on); fitBtns[val].setAttribute('aria-pressed', String(on));
    }
    list.replaceChildren(); empty.hidden = state.photos.length > 0;
    state.photos.forEach((p, i) => {
      const li = mk('li', 'item'), ref = p.ref == null || p.ref === '' ? '—' : String(p.ref), sig = p.signal ? ` [${({blocked:'疑似受阻',clear:'局部对齐',unclear:'待补拍'})[p.signal]}]` : '';
      li.append(mk('span', '', `${p.kind === 'trial' ? '试装' : '零件'} ${ref}${sig}：${String(p.observation ?? '')}`));
      const rm = mk('button', '', '移除'); rm.type = 'button'; rm.dataset.index = String(i);
      rm.addEventListener('click', () => { state.photos.splice(i, 1); commit(); });
      li.append(rm); list.append(li);
    });
    const g = typeof globalThis.grade38 === 'function' ? globalThis.grade38(state) || {} : {};
    levelEl.textContent = g.level == null ? '—' : String(g.level);
    fill(reasonsEl, Array.isArray(g.reasons) ? g.reasons : []); fill(stepsEl, Array.isArray(g.steps) ? g.steps : []);
  };
  const commit = () => { if (typeof save === 'function') save(state); paint(); };
  addBtn.addEventListener('click', async () => {
    if (busy) return;
    const kind = kindSel.value === 'trial' ? 'trial' : 'part', ref = refInp.value.trim(), my = ++seq;
    busy = true; addBtn.disabled = true;
    let rec = null;
    try { rec = await ask(kind, ref); } catch (_) { rec = null; }
    if (my !== seq) return;
    busy = false; addBtn.disabled = false;
    if (!rec) return;
    state.photos.push({ kind, ref, observation: rec.observation ?? '', signal: rec.signal ?? '' }); commit();
  });
  resetBtn.addEventListener('click', () => {
    seq++; busy = false; addBtn.disabled = false;
    state.measurements.H2 = null; state.measurements.H3 = null; state.fit = 'unknown';
    if (Array.isArray(state.photos)) state.photos.length = 0; else state.photos = [];
    inputs.H2.value = ''; inputs.H3.value = ''; kindSel.value = 'part'; refInp.value = ''; commit();
  });
  meas.hidden=!!state.generic;if(state.generic)meas.style.display='none';root.append(head, meas, fitRow, photoRow, list, empty, panel); host.append(root); paint();
};

;async function resume38(){
 let u
 try{u=new URL($('url').value.trim())}catch{return false}
 if(u.origin!=='https://oshwhub.com')return false
 const items=(await api.workspace_list()).items||[]
 const matches=items.filter(x=>x.url===u.origin+u.pathname.replace(/\/$/,''))
 const row=matches[0]
 if(!row)return false
 const d=document.createElement('dialog')
 d.id='resume38';d.style.cssText='max-width:min(440px,90vw);padding:24px;border:0;border-radius:18px'
 const current=Number.isInteger(row.verified)&&row.verified>=0&&row.verified<7?row.verified:null
 const label=current==null?'打开已保存的项目':'继续第 '+(current+1)+' 步 · '+['了解项目','工程核对','PCB 打样','元件采购','焊接装配','固件烧录','通电验收'][current]
 d.style.width='410px'
 if(spaceUI)spaceUI.resume(d,row,label,matches.length)
 else{
  d.append(el('h3',row.title),el('p','已保存 · '+row.date+'。继续会保留工程、笔记和进度。重新读取会另建项目。'))
  for(const [v,s] of [['resume',label],['fit','查看装配反馈'],['fresh','重新读取图文与附件'],['cancel','取消']]){
   const b=el('button',s)
   b.style.cssText=v==='resume'?'display:block;width:100%;background:#3656e9;color:white;border-radius:10px;padding:13px;margin:18px 0 10px':'font-size:13px;padding:9px;background:transparent'
   b.onclick=()=>d.close(v);d.append(b)
  }
  if(matches.length>1){
   const other=el('button','选择其他记录（共 '+matches.length+' 份）')
   other.onclick=()=>d.close('list');d.append(other)
  }
 }
 document.body.append(d)
 const v=await new Promise(done=>{d.onclose=()=>done(d.returnValue);d.showModal()})
 spaceUI?.unmount110(d);d.remove()
 if(v==='list'){await listSpaces();return true}
 if(v==='fresh')return false
 if(v==='resume'||v==='fit'){
  await openSpace(row.key)
  if(spaceKey===row.key&&v==='resume'&&verified<7&&pos!==verified)goStep(verified)
  if(spaceKey===row.key&&v==='fit'){goStep(4);document.getElementById('feed38')?.scrollIntoView({block:'center'})}
 }
 return true
}
function show38(wrap,a){
 const root=el('section',''),info=el('p',''),changed=el('p',''),form=el('div','')
 root.id='feed38';root.style.cssText='background:#f5faf9;padding:14px;border-radius:14px;margin:10px 0'
 const owner=cart,id=liveId,key=JSON.stringify(cart.count30||{}),calibrated=!!a?.panel37
 const state=owner.review38?.key===key?structuredClone(owner.review38.state):{}
 state.generic=!calibrated
 root.append(el('strong','实物反馈 · 修订本次核对步骤'),el('p',calibrated?'0°、板底净距 7.1 mm 的假设下，从板上表面量到最高针尖。H2 七针，H3 五针。':'本次分析没有经核对的安装尺寸，仅记录照片和试装，不套用其他版本的高度。'),el('small','数据随当前配置保存在本机。照片需预览确认后才发送，仅保存识别摘要。改变配置需重新核对。'),info,form,changed)
 wrap.append(root)
 const valid=()=>owner===cart&&liveId===id&&key===JSON.stringify(cart.count30||{})&&root.isConnected
 let level=grade38(state).level
 function update(s){
  if(!valid())return
  const g=grade38(s)
  changed.textContent='本次修订 · '+level+' → '+g.level+' ｜ '+g.steps[0]
  root.applyReview38?.(g);level=g.level;owner.review38={key,state:structuredClone(s)};spaceChanged()
 }
 feedback38(form,state,update,async(kind,ref)=>{
  if(!secret){info.textContent='请先在 AI 设置启用 Go。手动反馈仍可用。';return}
  if(!/^[a-zA-Z0-9_.-]{0,20}$/.test(ref)){info.textContent='位号请填 H2 等，或留空。';return}
  const pic=await api.photo_preview()
  if(!pic||!valid()){info.textContent='没有选中可读取的照片。';return}
  const d=document.createElement('dialog')
  if(spaceUI)spaceUI.previewPhoto(d,pic)
  else{
   const img=document.createElement('img')
   img.src=pic;img.style.cssText='max-width:70vw;max-height:50vh;display:block'
   d.append(el('h3','只发送这张照片、类型和位号给 OpenCode Go'),img,el('p','请先遮住人脸、订单、地址和序列号。'))
   for(const [v,t] of [['cancel','取消'],['yes','确认发送给 OpenCode Go（DeepSeek）']]){const b=el('button',t);b.onclick=()=>d.close(v);d.append(b)}
  }
  document.body.append(d)
  const ok=await new Promise(done=>{d.onclose=()=>done(d.returnValue==='yes');d.showModal()})
  spaceUI?.unmount110(d);d.remove()
  if(!ok||!valid()){await api.forget_photo();info.textContent='已取消，未发送。';return}
  info.textContent='正在辨认照片…'
  try{const r=await api.review38(id,secret,pic,kind,ref)
   if(!valid())return
   if(!r?.observation)throw Error()
   info.textContent='照片观察仅供复核。移除记录可撤销影响。';return r
  }catch{info.textContent='识别失败。保留原记录，可重试或手动填写。'}
 })
}

;
const F39_CSS = `.f39{--a:#2563eb;--ok:#16a34a;--bd:#e2e8f0;--tx:#0f172a;--mu:#64748b;box-sizing:border-box;font:14px/1.6 system-ui,-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;color:var(--tx);background:#fff;border:1px solid var(--bd);border-radius:16px;padding:clamp(14px,3vw,24px);max-width:760px;margin:0 auto;box-shadow:0 6px 24px rgba(15,23,42,.06)}
.f39 *{box-sizing:border-box}
.f39-hd{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;margin-bottom:16px}
.f39-title{margin:0;font-size:clamp(17px,2.6vw,21px);font-weight:700}
.f39-chip{font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;background:#eff6ff;color:var(--a);white-space:nowrap}
.f39-chip.f39-done{background:#ecfdf5;color:var(--ok)}
.f39-bar{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin-bottom:14px}
.f39-seg{height:8px;border-radius:999px;background:#e2e8f0;transition:background .2s}
.f39-seg.f39-ok{background:var(--ok)}
.f39-seg.f39-cur{background:var(--a);box-shadow:0 0 0 3px rgba(37,99,235,.18)}
.f39-steps{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 16px;padding:0;list-style:none}
.f39-step{font-size:12px;color:var(--mu);padding:2px 8px;border-radius:6px;background:#f8fafc;border:1px solid var(--bd)}
.f39-step.f39-ok{color:var(--ok);border-color:#bbf7d0;background:#f0fdf4}
.f39-step.f39-cur{color:var(--a);border-color:#bfdbfe;background:#eff6ff;font-weight:600}
.f39-task{margin:0 0 12px;font-size:clamp(15px,2.2vw,18px);font-weight:700}
.f39-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:10px}
.f39-box{padding:10px 12px;border-radius:10px;background:#f8fafc;border:1px solid var(--bd);min-width:0}
.f39-box.f39-miss{background:#fffbeb;border-color:#fde68a}
.f39-lb{font-size:12px;font-weight:600;color:var(--mu);margin-bottom:3px}
.f39-val{font-size:13.5px;overflow-wrap:anywhere;white-space:pre-wrap}
.f39-ft{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:16px}
.f39-btn{font:inherit;font-weight:600;border-radius:10px;padding:9px 16px;cursor:pointer;border:1px solid var(--bd);background:#fff;color:#334155}
.f39-btn:disabled{opacity:.55;cursor:not-allowed}
.f39-pri{background:var(--a);border-color:var(--a);color:#fff;box-shadow:0 4px 12px rgba(37,99,235,.25)}
.f39-pri:hover:not(:disabled){background:#1d4ed8}
.f39-sec:hover:not(:disabled){background:#f1f5f9}
.f39-busy{font-size:12px;color:var(--mu)}
@media(max-width:420px){.f39-ft .f39-btn{flex:1 1 auto}}`;
globalThis.focus39 = (host, d, act) => {
  if (!host) return;
  d = d || {};
  const emit = typeof act === 'function' ? act : () => {};
  if (!document.getElementById('f39-style')) {
    const st = document.createElement('style');
    st.id = 'f39-style'; st.textContent = F39_CSS;
    (document.head || document.documentElement).appendChild(st);
  }
  const steps = Array.isArray(d.steps) ? d.steps : [], len = steps.length;
  const index = Math.min(Math.max(0, Math.trunc(Number(d.index)) || 0), Math.max(0, len - 1));
  const verified = Math.min(Math.max(0, Math.trunc(Number(d.verified)) || 0), len), cur = steps[index], busy = !!d.busy;
  const txt = v => (Array.isArray(v) ? v.join('；') : v == null ? '' : String(v)) || '—';
  if (spaceUI) return spaceUI.focus(host, d.title, steps, index, verified, busy, txt, emit);
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const card = el('section', 'f39'); card.setAttribute('lang', 'zh-CN');
  const hd = el('header', 'f39-hd');
  hd.appendChild(el('h2', 'f39-title', d.title || '未命名项目'));
  hd.appendChild(el('span', 'f39-chip' + (len && verified >= len ? ' f39-done' : ''), `已完成 ${verified}/${len}`));
  card.appendChild(hd);
  const bar = el('div', 'f39-bar');
  bar.setAttribute('role', 'progressbar'); bar.setAttribute('aria-label', '七步进度');
  bar.setAttribute('aria-valuemin', '0'); bar.setAttribute('aria-valuemax', String(len)); bar.setAttribute('aria-valuenow', String(verified));
  if (len !== 7) bar.style.gridTemplateColumns = `repeat(${Math.max(len, 1)},1fr)`;
  steps.forEach((s, i) => { const seg = el('div', 'f39-seg' + (i === index ? ' f39-cur' : i < verified ? ' f39-ok' : '')); seg.title = `${i + 1}. ${(s && s.title) || ''}`; bar.appendChild(seg); });
  card.appendChild(bar);
  if (len) {
    const list = el('ol', 'f39-steps');
    steps.forEach((s, i) => list.appendChild(el('li', 'f39-step' + (i === index ? ' f39-cur' : i < verified ? ' f39-ok' : ''), `${i + 1}. ${(s && s.title) || '未命名'}`)));
    card.appendChild(list);
  }
  if (cur) {
    card.appendChild(el('h3', 'f39-task', `当前任务 · ${cur.title || '未命名步骤'}`));
    const grid = el('div', 'f39-grid');
    [['怎么做', cur.action], ['验收标准', cur.check], ['缺口', cur.missing, ' f39-miss'], ['依据', cur.source]].forEach(([lb, val, x]) => {
      const box = el('div', 'f39-box' + (x || ''));
      box.appendChild(el('div', 'f39-lb', lb)); box.appendChild(el('div', 'f39-val', txt(val))); grid.appendChild(box);
    });
    card.appendChild(grid);
  } else card.appendChild(el('h3', 'f39-task', '暂无引导步骤'));
  const ft = el('footer', 'f39-ft');
  const pri = el('button', 'f39-btn f39-pri', busy ? '正在展开…' : '展开详细操作');
  pri.type = 'button'; pri.disabled = busy; pri.addEventListener('click', () => { if (!busy) emit('detail'); });
  ft.appendChild(pri);
  if (index < len-1) {
    const preview = el('button', 'f39-btn f39-sec', index<verified?'下一步':'预习下一步');
    preview.type='button';preview.disabled=busy;preview.addEventListener('click',()=>emit('next'));
    ft.appendChild(preview);
  }
  if (index !== verified) {
    const sec = el('button', 'f39-btn f39-sec', '回到待办');
    sec.type = 'button'; sec.disabled = busy; sec.addEventListener('click', () => { if (!busy) emit('resume'); });
    ft.appendChild(sec);
  }
  if (busy) { const tip = el('span', 'f39-busy', '处理中，请稍候…'); tip.setAttribute('aria-live', 'polite'); ft.appendChild(tip); }
  card.appendChild(ft); host.replaceChildren(card);
};

function steps39(){
 const rows=(data.coverage?.boards||[]),main=rows.find(b=>b.tag===publicTag)||rows[0]
 const steps=data.guide39.map(s=>({...s}))
 const local=main?.standard&&cart.sources?.[main.standard]
 const files=main?.files||[],name=main?.name||'当前板'
 const source=local?'本机文件 '+local.name+' · '+local.lines.length+' 组 / '+local.lines.reduce((n,x)=>n+Number(x.qty),0)+' 个装位':''
 for(const [i,s] of steps.entries()){
  if(/切开|切割|掰断|裁切|剪断|短接|拉低|飞线|擦除|直接烧写|接通电源|上电|通电测试/.test(s.action+s.check+s.source)){
   s.action=i===6?'先写下作者演示中的预期现象，逐项记录实际观察。':'先核对作者标注的版本和前置条件，列出还不确定的操作。'
   s.check='操作前能确认对应版本、工具和风险；不确定就停在本步。'
   s.missing='作者资料涉及需要单独复核的操作，本卡不提供执行指令。'
   s.source=s.source.split('；')[0]+' · 请在原文核对上下文'
  }
  if(s.missing.includes('受限内容')){
   s.missing='这段资料只作线索。请展开详情，核对原文和实际文件。'
   if(s.check.includes('已登记文件'))s.check=route[i][3]
   if(s.action.includes('可查资料ID'))s.action=route[i][2]
  }
  if(s.source.startsWith('保守替代')){
   s.action=route[i][2];s.check=route[i][3];s.missing='该步未取得可核对的项目原句，请补充作者说明。';s.source='通用引导 · '+data.title
  }
  if(s.source.includes('原文短引'))s.source=s.source.replace('原文短引','原文片段')
 }
 if(main){
  const have=files.includes('gerber')
  if(main.standard){
   Object.assign(steps[1],{action:local?'核对 '+name+' 的文件版本与设计图。':'在设计图打开 '+name+'，导出 PCB 源文件 JSON 或 BOM。',check:'文件名、板名和版号能对应。',source:source||'标准版设计入口 · '+name,missing:local?'已有本地用料依据，仍需制板包。':'仅有设计入口，尚未关联 PCB 文件。'})
   if(local)Object.assign(steps[3],{action:'按位号核对 '+name+' 的装位，标记选装、不装和另购物料。',source,missing:'装位数不等于采购数，另核对作者的 BOM 备注。',check:'相同位号只计一次，版本与选配状态已记录。'})
  }else if(files.length){
   steps[1].source='本机导出 · '+name+' · '+files.join(' / ')
   steps[1].action='对照原页确认 '+name+' 的版号和用途。'+(rows.length>1?'共 '+rows.length+' 个板件，确认所选组合。':'')
   steps[1].check='当前板与要制作的版本一致。';steps[1].missing='实际收到的文件见下方依据。'
  }
  if(!have){steps[2].action='从 '+name+' 的 PCB 编辑器导出 Gerber ZIP，核对板框、层和钻孔。';steps[2].missing='当前未关联制板包。BOM 或 PCB JSON 不能代替。';steps[2].source='本机文件状态 · '+name}
  else steps[2].missing='已取得 '+name+' 的 Gerber。仍需预览核对方向、板框和版本。'
 }
 const bins=(data.firmware?.packages||[]).filter(v=>typeof v==='string'&&/\.(hex|bin|uf2)$/i.test(v))
 if(bins.length>1){
  steps[5].action='核对主控丝印、板卡版本与每个程序的说明，不按文件日期选择。'
  steps[5].source='程序候选 · '+bins.slice(0,5).join(' / ')
  steps[5].missing='有多个程序。确认目标型号和板版之前先不写入。'
  steps[5].check='能够指出对应文件及其匹配依据，不能确定就向作者确认。'
 }
 if(!data.firmware?.packages?.length)steps[5].missing='尚未核实程序包，先确认项目是否需要固件，再向作者索取对应版本。'
 const closed=steps.find(s=>/(代码|源码|程序|固件).{0,35}(不开源|未开源|不公开|未公开|不提供)/.test(s.source))
 if(closed){
  steps[0].missing='先确认能否获得配套程序。作者说明部分代码未公开，购买前请确认是否接受自行开发。'
  steps[5].missing='作者提及源码未公开，需另核实同版本成品固件，不承诺能复现完整功能。'
  steps[5].action='向作者索取对应版本的成品程序和使用条件，记录是否依赖外部服务。'
 }
 if(local)steps[0].missing=source+'。仍需确认制板包和配套程序。'
 if(main?.standard&&!local)steps[0].missing='标准版只读取到设计入口，下一步从设计图导出 PCB JSON 或 BOM。'
 if(rows.length>1)steps[0].missing='设计中有 '+rows.length+' 块板，先选要实现的功能，再决定哪些板要做。 '+(steps[0].missing||'')
 if(!steps[0].missing)steps[0].missing='请核实附件是否覆盖目标版本。'
 if(steps[6].source.includes('原文片段')&&!/测试|演示|效果|验证|现象|观察|指示|显示|成功|亮起/.test(steps[6].source)){
  steps[6].action='对照作者演示列出目标功能，逐项记录预期与实际现象。'
  steps[6].source='通用自查 · 未找到明确的验收描述'
  steps[6].missing='需要作者演示或本机测试记录。'
 }

 guide40(steps)
 previewGuide44(steps)
 window.coach44?.apply45(steps)
 if(pos>verified&&steps[pos])steps[pos].missing='仅预习 · 请先完成「'+route[verified][0]+'」。'+(steps[pos].missing||'')
 return steps
}


;'use strict';
(function (g) {
  const s = v => String(v == null ? '' : v).trim();
  const rowsOf = b => (b && Array.isArray(b.rows) ? b.rows.filter(Array.isArray) : []);
  const txt = r => r.map(s).join(' ');
  const qtyOf = (r, matrix) => {
    let n = parseFloat(s(r[5]).replace(/[^\d.]/g, ''));
    if (!/^\d+$/.test(s(r[5]))) return 0;
    return matrix && /8\s*[x×*]\s*8/i.test(txt(r)) ? n * 64 : n;
  };
  const hasFamily = (b, f) => rowsOf(b).some(r => txt(r).toUpperCase().includes(f));
  const chipOf = (b, f) => {
    for (const r of rowsOf(b)) {
      const m = txt(r).match(new RegExp('AT32\\s*[-_]?\\s*' + f + '[A-Z0-9-]*', 'i'));
      if (m) return m[0].replace(/\s+/g, '').toUpperCase();
    }
    return 'AT32' + f;
  };
  const ledCount = b => rowsOf(b).reduce((n, r) => {
    const t = txt(r);
    return /(LED|发光二极管|灯珠|点阵)/i.test(t) && !/(驱动|电阻|电容|连接器|插座|芯片|排阻|\bIC\b)/i.test(t)
      ? n + qtyOf(r, true) : n;
  }, 0);
  const findBoards = d => {
    if (!d || !Array.isArray(d.boards)) return null;
    const m = d.boards.filter(b => hasFamily(b, 'M412'));
    const f = d.boards.filter(b => hasFamily(b, 'F421'));
    if (m.length !== 1 || f.length !== 1 || m[0] === f[0] || !s(m[0].tag) || !s(f[0].tag) || s(m[0].tag) === s(f[0].tag)) return null;
    const dis = d.boards.filter(b => b !== m[0] && b !== f[0] && ledCount(b) === 64);
    if (dis.length !== 1 || !s(dis[0].tag) || s(dis[0].tag) === s(m[0].tag) || s(dis[0].tag) === s(f[0].tag)) return null;
    return { m: m[0], f: f[0], dis: dis[0] };
  };

  g.plan40 = function plan40(d, choice) {
    const bd = findBoards(d);
    if (!bd) return null;
    const options = [
      { id: 'M412', tag: s(bd.m.tag), name: s(bd.m.name) || s(bd.m.tag), chip: chipOf(bd.m, 'M412') },
      { id: 'F421', tag: s(bd.f.tag), name: s(bd.f.name) || s(bd.f.tag), chip: chipOf(bd.f, 'F421') }
    ];
    const pick = s(choice).toUpperCase();
    if (pick !== 'M412' && pick !== 'F421') return {
      options, selected: '', tags: [], firmware: '', caseFiles: [], items: [], review: [],
      why: pick ? '未知版本，请选择 M412 或 F421；两主板互斥，64 灯显示板共用。' : '请选择版本：AT32M412 与 AT32F421 主板互斥，64 灯显示板共用。',
      risks: ['未选择版本，尚未生成核对清单；不提供电池保护改法，不承诺可下单或可刷。']
    };

    const sel = pick === 'M412' ? bd.m : bd.f, disp = bd.dis;
    const tags = [s(sel.tag), s(disp.tag)];
    const files = Array.isArray(d.files) ? d.files.map(s).filter(Boolean) : [];
    const text = s(d.text);
    const caseFiles = files.filter(f => {
      const l = f.toLowerCase(); if(/栅格|前盖/.test(f))return false;
      if (!/\.(stl|3mf|step|stp|obj|iges|igs|scad)$/i.test(l) && !/(外壳|壳体|机壳|case|enclosure|shell|housing)/i.test(l)) return false;
      if(pick==='F421'&&!l.includes('f421'))return false;return !((l.includes('m412') && pick !== 'M412') || (l.includes('f421') && pick !== 'F421'));
    });
    const review = [], risks = [], hexes = files.filter(f => /\.hex$/i.test(f));
    const marked = hexes.filter(f => new RegExp(pick, 'i').test(f));
    const oldHex = hexes.filter(f => !/M412|F421/i.test(f));
    const firmware = marked.length===1 && !/M412.*F421|F421.*M412/i.test(marked[0]) && marked[0] || '';
    if (!firmware) {
      const reason=marked.length?'程序标记不唯一，不能只按文件名挑选。':'未找到明确标注 '+pick+' 的 HEX。'
      risks.push(reason+'请向作者核实 PCB 版号和对应程序。')
      if(marked.length)review.push(reason+'需核对 '+marked.join('、'))
    }
    if(oldHex.length)review.push('未标注主控的 HEX 只用于询问作者，不能确认属于 '+pick+'。'+oldHex.join('、'))
    if (!caseFiles.length) risks.push('未找到壳体/外壳文件，壳体配套待核。');

    const items = [], map = new Map();
    let hasDni = false, hasR = false, hasProt = /电池|锂电|充电|保护板|DW01|TP4056|4056/i.test(text);
    for (const b of [sel, disp]) {
      const tag = s(b.tag);
      for (const r of rowsOf(b)) {
        if (r.length < 6) continue;
        const joined = txt(r), refsRaw = s(r[6]);
        if (/电池|锂电|充电|保护板|DW01|TP4056|4056/i.test(joined)) hasProt = true;
        let refs = refsRaw.split(/[,，;；\s]+/).filter(Boolean);
        if (/TP[-_]|测试点|测试柱|测试焊盘|test\s*point/i.test(joined) || refs.some(x => /^TP\d*$/i.test(x))) continue;
        if (/\b(DNI|DNP|NC)\b|不贴|不焊|空贴|请勿贴/i.test(joined)) {
          hasDni = true;
          review.push(`DNI/不贴项待核：${s(r[0]) || s(r[4])}（${tag}:${refsRaw || '-'}），未计入清单`);
          continue;
        }
        const badR = refs.filter(x => /^R3[01]$/i.test(x)).map(x => x.toUpperCase());
        if (badR.length) {
          hasR = true;
          review.push(`${badR.join('/')} 待核：${tag}:${badR.join(',')}（${s(r[0]) || s(r[4])}），未计入清单`);
          refs=refs.filter(x=>!/^R3[01]$/i.test(x)); if(!refs.length)continue;
        }
        const label = s(r[0]) || s(r[1]) || s(r[4]);
        const code = s(r[4]), pack = s(r[3]), spec = [s(r[1]), s(r[2])].join('|');
        const qty = badR.length ? refs.length : qtyOf(r, false); if(!qty)review.push(tag+" 数量待核 "+refsRaw);
        if ((!label && !code) || !(qty > 0)) continue;
        const key = [code, pack, spec, code ? '' : label].join('\u0001');
        let it = map.get(key);
        if (!it) { it = { label, code, pack, qty: 0, refs: new Map() }; map.set(key, it); items.push(it); }
        it.qty = Math.round((it.qty + qty) * 1000) / 1000;
        if (!it.refs.has(tag)) it.refs.set(tag, []);
        const arr = it.refs.get(tag);
        for (const x of (refs.length ? refs : [refsRaw || '-'])) if (!arr.includes(x)) arr.push(x);
      }
    }
    if (hasDni && !(/DNI|不贴/i.test(text))) risks.push('DNI/不贴项待人工核对，未计入清单。');
    if (!hasDni && /DNI|不贴/i.test(text)) review.push('正文提及 DNI/不贴项，待人工核对');
    if (!hasR && /R30|R31/i.test(text)) review.push('正文提及 R30/R31 待人工核对');
    if (hasR || review.some(x => /R30|R31/.test(x))) risks.push('R30/R31 待人工核对，未计入清单。');
    if (hasProt) review.push('电池保护相关部分未提供改法，待人工核对原设计');

    const outItems = items.map(it => ({
      label: it.label, code: it.code, pack: it.pack, qty: it.qty,
      refs: Array.from(it.refs.entries()).map(([t, a]) => `${t}:${a.join(',')}`).join('; ')
    }));
    risks.push('仅作核对清单，不承诺可下单或可刷；不提供电池保护改法。');
    const why = `已选 ${pick}（${sel.tag}）；AT32M412 与 AT32F421 主板互斥，64 灯显示板（${disp.tag}）共用。`;
    return {
      options, selected: pick, tags, firmware, why, caseFiles, risks,
      items: outItems, review: Array.from(new Set(review))
    };
  };
})(globalThis);

;globalThis.table40 = (function () {
  const fields = ['label', 'code', 'pack', 'qty', 'refs'];
  const heads = ['名称', '编号', '封装', '数量', '位号'];
  const txt = v => v == null ? '' : Array.isArray(v) ? v.join(' ') : String(v);

  function style() {
    if (document.getElementById('table40-style')) return;
    const s = document.createElement('style');
    s.id = 'table40-style';
    s.textContent = `.t40{font:13px/1.4 system-ui,"Microsoft YaHei",sans-serif;color:#1f2937;max-width:100%}
.t40 *{box-sizing:border-box}.t40-in{width:100%;padding:6px 9px;border:1px solid #cbd5e1;border-radius:6px;font:inherit;outline:none}
.t40-in:focus{border-color:#2563eb;box-shadow:0 0 0 2px #2563eb22}
.t40-meta{display:flex;justify-content:space-between;gap:8px;margin:6px 1px;color:#64748b;font-size:12px}
.t40-wrap{overflow:auto;border:1px solid #e2e8f0;border-radius:6px}
.t40 table{width:100%;border-collapse:collapse;font-size:12.5px}
.t40 th,.t40 td{padding:5px 8px;text-align:left;border-bottom:1px solid #eef2f7;white-space:nowrap}
.t40 th{background:#f8fafc;color:#475569;font-weight:600;position:sticky;top:0}
.t40 tbody tr:last-child td{border-bottom:0}.t40 tbody tr:hover{background:#f8fbff}
.t40 .num{text-align:right;font-variant-numeric:tabular-nums}
.t40 .empty{color:#94a3b8;text-align:center;padding:12px}`;
    document.head.appendChild(s);
  }

  return function (host, items) {
    const rootHost = typeof host === 'string' ? document.querySelector(host) : host;
    if (!rootHost || !document.head) return;
    style();
    const data = Array.isArray(items) ? items : [];
    if (spaceUI) return spaceUI.table(rootHost, heads, data.map(row => fields.map(k => txt(row && row[k]))));
    const box = document.createElement('div');
    box.className = 't40';
    const input = document.createElement('input');
    input.className = 't40-in';
    input.type = 'search';
    input.placeholder = '搜索名称 / 编号 / 封装 / 位号';
    input.setAttribute('aria-label', '搜索采购清单');
    const meta = document.createElement('div');
    meta.className = 't40-meta';
    const wrap = document.createElement('div');
    wrap.className = 't40-wrap';
    const table = document.createElement('table');
    const thead = document.createElement('thead');
    const htr = document.createElement('tr');
    heads.forEach((h, i) => {
      const th = document.createElement('th');
      th.textContent = h;
      if (i === 3) th.className = 'num';
      htr.appendChild(th);
    });
    thead.appendChild(htr);
    const tbody = document.createElement('tbody');
    table.append(thead, tbody);
    wrap.appendChild(table);
    box.append(input, meta, wrap);
    rootHost.replaceChildren(box);

    function render() {
      const q = input.value.trim().toLowerCase();
      const hit = q ? data.filter(it => fields.some(k => txt(it && it[k]).toLowerCase().includes(q))) : data;
      const shown = hit;
      const frag = document.createDocumentFragment();
      if (!shown.length) {
        const tr = document.createElement('tr');
        const td = document.createElement('td');
        td.colSpan = 5;
        td.className = 'empty';
        td.textContent = q ? '没有匹配项' : '暂无采购项';
        tr.appendChild(td);
        frag.appendChild(tr);
      } else {
        shown.forEach(it => {
          const tr = document.createElement('tr');
          fields.forEach((k, i) => {
            const td = document.createElement('td');
            td.textContent = txt(it && it[k]);
            if (i === 3) td.className = 'num';
            tr.appendChild(td);
          });
          frag.appendChild(tr);
        });
      }
      tbody.replaceChildren(frag);
      meta.replaceChildren();
      const a = document.createElement('span');
      a.textContent = q ? `匹配 ${hit.length} / 共 ${data.length} 项` : `共 ${data.length} 项`;
      const b = document.createElement('span');
      b.textContent = false ? `仅显示前 40 项，请缩小搜索范围` : `显示 ${shown.length} 项`;
      meta.append(a, b);
    }

    input.addEventListener('input', render);
    render();
  };
})();

function current40(){return data.kit40?globalThis.plan40(data.kit40,cart.variant40):null}
function guide40(steps){
 const p=current40();if(!p)return
 const pair=p.tags.join(' + ')
 const actions=[
 '难度较高 · 先评估贴片焊接条件，再选主控。两款主板只做一款。',
 '按主控丝印核对 '+pair+' 的 BOM 和坐标。确认灯板有 64 个发光器件。',
 '分别预览 '+pair+' 的 Gerber，核对板框、孔位和排针方向。成品各需一块，打样起订量另看订单。',
 '核对 '+pair+' 的 '+p.items.length+' 组板上物料。'+(cart.extra40?.length?'已补充 '+cart.extra40.length+' 条辅料与工具，按作者备注确认数量，灯珠勿重复买。':'请导入作者的辅料 BOM，再核对外壳、电池、紧固件与光学件。'),
 '按 '+p.selected+' 方案，主板 '+p.tags[0]+' 与灯板 '+p.tags[1]+' 分开核对位号。先检查麦克风与加速度计方向，灯板逐行检查极性，再对照排针线序，暂不封壳。',
 '先核对芯片完整丝印与作者程序说明。'+(p.firmware?'候选 '+p.firmware:'无法确定唯一程序，先向作者确认。')+' 核对下载器驱动、探针方向与软件识别的目标。',
 '封壳前核对显示、频谱和说话动画，记录异常。确认前盖方向，再按所选版本试装。']
 const checks=['已选一款主板，具备小封装焊接条件。','主控与所选型号一致，另有一块灯板。','两份制板包均与所选板一致。','逐项核过位号、待核件和辅料。','已分别记录两板检查结果。','记录实际程序文件名、匹配依据和校验结果。','记录各模式实际表现和剩余问题。']
 steps.forEach((s,i)=>{s.action=i&&!p.selected?'先回到第 1 步选择版本。':actions[i];s.check=checks[i];s.source='作者项目说明与附件 · '+(pair||'主控版本差异')+' · 工程 BOM';s.missing=!p.selected?'尚未选版。':i===5?p.risks[0]||'核对程序版本。':i===3?'测试焊盘已排除。R30、R31 按作者 NTC 条件另核。':'按实际结果确认，未实测可先预习。'})
}
function program44(v){
 const names=(data.kit40?.files||data.publicHex44||[]).filter(x=>/\.hex$/i.test(x)&&x.toUpperCase().includes(v))
 const ambiguous=names.length>1||names.some(x=>/M412.*F421|F421.*M412/i.test(x))
 return {names,ambiguous,candidate:!ambiguous&&names[0]||''}
}
function usableGuide44(stored,v){
 return (stored?.steps||[]).map((s,i)=>{
  if(!s||/拖焊|拖一|烙铁|短接|写入芯片|剪断|切割|加热至|擦除/.test(s.action+s.check))return null
  if(i===5)return v==='F421'&&program44(v).candidate&&/F421/i.test(s.source)&&/程序|固件|\.hex\b/i.test(s.source)&&!/\.(stl|dxf|xlsx)\b/i.test(s.source)?{...s,action:'仅将标明 AT32F421 的程序列为候选。',check:'核对芯片丝印和作者发布说明。'}:null
  if(i===3&&/辅料/.test(s.action)&&/主控板用料/.test(s.action))return null
  if(i===3&&/附件.{0,25}(两份|两个|两张|两块板的).{0,5}BOM/i.test(s.action+s.check))return null
  if(i===4&&!/焊|极性|焊点|器件方向|加速度|麦克风|灯珠|短路|连锡|桥连/.test(s.action+s.check))return null
  if(i===4){
   const hit=String(s.source).match(/(?:焊接|焊完|装配|焊点).{0,22}?(?:短路|极性|方向(?!识别)|连锡|桥连)|(?:加速度|麦克风|LED|灯珠).{0,14}?(?:极性|短路|桥连)/i)
   if(!hit)return null
   const check=/无短路|没有短路|排除短路|没有虚焊|焊接正常/.test(s.check)?'只记录可见的连锡或错位，底部看不清的焊点保留待查。':s.check
   return {...s,check,source:s.source.slice(0,hit.index+hit[0].length)+'」'}
  }
  if(i===6&&!/内置.{0,6}种功能|像素画|代码雨|贪吃蛇|音乐频谱/.test(s.source))return null
  return s
 })
}

function previewGuide44(steps){
 if(current40()||!/8[x×]8点阵桌搭/i.test(data.title))return
 const v=cart.variant40
 if(!v){
  steps[0].action='先选想了解的主板版本。每套使用一款主板和一块共用灯板。'
  steps[0].missing='尚未选版。可先用下面的按钮预习，暂不确定购买数量。'
  return
 }
 const aids=usableGuide44(cart.deep42?.[v],v)
 const checks=[
  ['确认目标主控是 AT32'+v+'，写下一种想实现的效果。','能指出主控完整型号与想复刻的效果。','仅选了预习版本，未确认实物。'],
  ['请在作者设计图中辨认 AT32'+v+' 主板和共用灯板。','能指出两块板的名称、主控标记和版号。','缺工程文件。手动打开 PCB，再补充工程。'],
  ['核对主板、灯板各自的制板包和预览，先不提交订单。','两块板均有对应的板框、钻孔和层预览。','未读取板件，不能验证制板包。'],
  ['分别取得主板与灯板的工程 BOM，再对照辅料表。','能区分两块板的用料与单独的辅料，灯珠不重复计数。','正文提到两份表，不代表附件含有板级 BOM。当前不能确定总用量。'],
  ['先在图中找出器件方向标记，记录看不清的位号。','能从图纸指出对应板面、位号和方向。','还没有实板检查记录。'],
  [program44(v).ambiguous?'程序标记不唯一。请向作者核对本版文件名和板版。':!program44(v).candidate?'未找到唯一标明该主控的 HEX，先问作者。':'仅将 '+program44(v).candidate+' 列为候选。','发布说明、完整芯片型号、板版和文件名能相互对应。','尚未验证文件内容，没有写入许可。'],
  ['选择一个作者演示中的效果，分开记录预期与实际。','记录实物现象、差异和未测试项。','当前是预习，未验证实物。']
 ]
 steps.forEach((s,i)=>{
  const [action,check,missing]=checks[i],hint=aids[i]
  // A quoted hint can be partial. Keep the local acceptance criteria on every page.
  const primary=[2,3,6].includes(i)?action:hint?.action||action
  const original=data.localSources44?.[v]?.[i]
  const source=original?'本机定位的作者原句 · '+original.id+' · '+original.quote:'本机预习 · AT32'+v+' · 缺少工程验证'
  Object.assign(s,{action:primary,check,missing,source:hint?.source||source})
 })
}
function deep42(box,btn,p){
 const v=p.selected
 if(!v)return
 const owner=cart,id=liveId,stored=cart.deep42?.[v]
 const step=pos,done=verified
 const track=cart.coach43?.[v]||{}
 const issues=['不确定主板型号','找不到对应 PCB','缺制板包','缺物料依据','器件方向不明','程序版本不明','显示效果异常']
 const trouble=track[step]||(window.coach44?.issue(step)?1:0)
 const context=[step,done,trouble?step:-1,trouble]
 const usable=usableGuide44(stored,v)
 const line=usable[pos]
 const panel=el('section','','evidenceCard')
 panel.id='deep42'
 panel.append(el('strong','DeepSeek 官方 · '+v+' · '+(stored?usable.filter(Boolean).length+'/7 步有 AI 建议及对应引文':'可选')))
 if(line&&p.web){
  if([2,3].includes(step))panel.append(el('p','补充提示 · '+line.action))
  else panel.append(el('small','作者引文在上方「依据」中，具体做法仍须核对。'))
 }else if(line){
  panel.append(el('p','建议 · '+line.action),el('p','怎么确认 · '+line.check),el('small',line.source))
 }else panel.append(el('p',stored?(stored.gaps?.[pos]||'本步没有通过核对的作者引文')+'。本步采用本机引导。':'可根据作者正文生成建议。以下为本机引导。'))
 const background=data.localSources44?.[v]?.[step]
 if(!line&&!p.web&&background)panel.append(el('small','本机定位的作者原句 · '+background.id+' · '+background.quote))
 const [main,lamp]=p.tags
 const pair=p.web?'所选版本主板和灯板（待核实）':main+' 主板和 '+lamp+' 灯板'
 const help=[
 ['先选 '+v+'，写下想体验的一种效果，后面用它验收。','能指出主控完整型号和目标效果。','对照作者演示与主控丝印，不确定版本就拍下丝印。'],
 ['在设计图中分别找出 '+pair+'。','两块板各有对应的板图，另一版主板未选。','从设计图打开桌面版，双击 PCB 直到看到焊盘。'],
 ['分别预览 '+pair+' 的制板包，检查板框、铜层和钻孔。','两包都与所选板对应，板框与预览一致。','缺哪块就从对应 PCB 补导出 Gerber，不复用另一版本。'],
 [p.web?'请先补充对应主板与灯板的 BOM，网页不足以确认用量。':'先核对 '+p.items.length+' 组板上物料，再检查辅料和工具。','64 颗灯珠只计一次，选装项和工具已经分开。',cart.extra40?.length?'展开辅料备注，核对数量单位和重复项。':'在本步导入作者的辅料BOM.xlsx。'],
 ['按位号逐个对照实物与焊接图，先确认第一个灯珠方向。','两板方向和连接器对应，所有极性标记均能识别。','方向不明时放大作者实物图，对照封装图，暂不焊接。'],
 [p.firmware?'对照主控丝印核查候选 '+p.firmware:'请向作者确认 '+v+' 对应的程序文件。','作者明确对应版本，芯片、文件和工具三者能对应。','只凭 HEX 文件名无法确认内容，未核实时停在这里。'],
 ['对照作者演示，逐项记录显示、按键和目标效果。','每项标明通过、异常或未测，保留异常照片。','完全无显示先回查板型和方向，局部异常记录首个异常位置。']
 ][pos]
 if(help){
  if(pos===3&&cart.extra40?.length)help[2]='辅料表已导入。先对照两份工程 BOM，逐项找重复的灯珠和连接件。'
  if(!line&&!p.web)panel.append(el('p','现在做 · '+help[0]),el('p','完成标志 · '+help[1]))
  panel.append(el('p','卡住时 · '+help[2]))
  if(pos===3)panel.append(el('strong',p.web?'此处只有网页线索，主板和灯板的 BOM 需分别从工程获取。辅料表不能代替板上用料。':'已读取主板和灯板的工程 BOM。辅料表只补充材料与工具。'))
  if(pos===4&&data.hiddenPads44)panel.append(el('strong','底部焊点看不全 · 作者提到 BGA 或 LGA 封装。外观只能记录可见连锡或错位，不能排除底部短路或虚焊。看不清时先记位号，保留待查。'))
  if(pos===5)panel.append(el('strong',program44(v).ambiguous?'程序标记不唯一，需要同版本发布说明。':v==='M412'?'旧 HEX 没标芯片，先问作者，暂不写入。':'F421 标记只能筛选候选程序，需核对发布说明。'))
  if(trouble===2){
   const extra=['请作者提供对应版本的主控完整型号照片。','请作者指出项目树中主板与灯板的准确名称。','分别列出缺少板框、钻孔或铜层的文件包，向作者索取同版导出。','把缺失的位号和已有料号列给作者，注明要核对必装还是选装。','请作者在局部照片上标出一脚或极性方向。','向作者询问：我的主控是 AT32'+v+'，请提供对应 PCB 版号、HEX 完整文件名和发布说明。','记录是全屏无显示还是局部缺点，对照作者演示标出首个异常。']
   panel.append(el('p','换个方向 · '+extra[step]))
  }
 }
 const unresolved=issues.map((name,i)=>window.coach44?.issue(i)?('第'+(i+1)+'步 · '+name):'').filter(Boolean)
 if(unresolved.length)panel.append(el('p','待解决 · '+unresolved.join(' / ')))
 const mark=n=>{
  if(window.deepBusy)return
  cart.coach43??={};cart.coach43[v]={...track,[step]:n}
  wizard();spaceChanged()
 }
 if(trouble<2)panel.append(btn(trouble?'试过了，仍未解决':'我卡在这里 · '+issues[step],()=>mark(trouble+1)))
 if(trouble){
  panel.append(el('p',trouble===1?'先试上面的核对方法，也可以请求 AI 排查。':'请补充主板版本、当前步骤、预期和实际现象。没有明确依据时先向作者核实。'),btn('已解决此问题',()=>window.coach44.resolve(step)))
 }
 if(stored?.context&&stored.context[3]!==trouble&&stored.context[0]===step)panel.append(el('small','上方建议来自此前状态，可以更新。'))
 if(trouble)panel.append(btn('描述实际现象',()=>window.coach44.open(),'primary'))
 const label=stored?'更新七步建议':'预览并生成七步建议'
 const button=btn(label,async()=>{
  if(window.deepBusy)return
  window.deepBusy=true;liveButton110(button).disabled=true
  const stale=()=>owner!==cart||liveId!==id||cart.variant40!==v||pos!==step||verified!==done
  try{
   const a=await api.deep42(id,v,'',context)
   if(stale())return
   if(!a.preview)return alert(a.error)
   const dialog=document.createElement('dialog')
   dialog.id='deepPreview';dialog.style.width='min(680px,85vw)'
   if(spaceUI)spaceUI.preview(dialog,a.preview)
   else{
    const text=el('textarea','');text.readOnly=true;text.value=a.preview;text.style.height='38vh'
    dialog.append(el('h3','发送到 DeepSeek 官方 Flash · 按量计费'),el('p','下方是完整提示。不会发送个人备注、辅料文件或图片。'),text,btn('取消',()=>dialog.close()),btn('确认发送',()=>dialog.close('send')))
   }
   document.body.append(dialog)
   const ok=await new Promise(done=>{dialog.onclose=()=>done(dialog.returnValue==='send');dialog.showModal()})
   spaceUI?.unmount110(dialog);dialog.remove()
   if(!ok||stale())return
   liveButton110(button).textContent='生成中…'
   const r=await api.deep42(id,v,a.preview,context)
   if(stale())return
   if(!r.steps)return alert(r.error)
   r.context=context
   cart.deep42??={};cart.deep42[v]=r;wizard();spaceChanged()
  }finally{window.deepBusy=false;liveButton110(button).disabled=false;liveButton110(button).textContent=label}
 })
 panel.append(button);box.append(panel)
}
function extras44(box,btn,p){
 if([0,3,4,6].includes(pos)){
  if(pos===0||pos===3)box.append(btn(cart.extra40?'更换辅料表':'导入作者的辅料BOM.xlsx',async()=>{
   const owner=cart, rows=await api.extras40()
   if(owner!==cart||!rows)return
   if(!rows.length)return alert('请选择带辅料或工具工作表、名称和规格列的作者原表。')
   cart.extra40=rows;cart.extraRev44=(cart.extraRev44||0)+1;invalidateProgress110(3);wizard();spaceChanged()
  }))
  if(cart.extra40?.length){
   const details=el('details','');details.open=pos===3
   details.append(el('summary','本机导入 · 辅料与工具 '+cart.extra40.length+' 条 · 无数量列'))
   if(!p?.selected)details.append(el('p','还未核对工程。先对照板级 BOM 的位号，不能把辅料表的每一行再买一份。'))
   for(const [group,name,spec,info,note] of cart.extra40){
    const included=name==='RGB灯珠'&&p?.items?.some(x=>x.code==='C2843785'&&x.qty===64)
    const item=el('p',group+' · '+name+' ｜ '+spec+' ｜ '+(included?'已计入 64 颗，勿重复买':info))
    if(note){
     const hint=document.createElement('small')
     hint.textContent='作者备注 · '+note
     item.append(document.createElement('br'),hint)
    }
    details.append(item)
   }
   box.append(details)
  }
 }
}
// Keep only human context when the same article is read again. Never carry a
// checked PCB, a completed task, approvals or an old model answer into new evidence.
function keepContext44(){
 const v=cart.variant40||'general'
 const keep={}
 for(const k of ['talk44','coach43','notes40','extra40']){
  if(cart[k])keep[k]=JSON.parse(JSON.stringify(cart[k]))
 }
 keep.extraRev44=(cart.extraRev44||0)+1
 keep.notes40??={};keep.notes40[v]=notes.slice()
 return {v,keep}
}
function restoreContext44(context,r){
 if(!context||!r.groups)return
 const {v,keep}=context
 Object.assign(cart,keep)
 if(r.kit40&&['F421','M412'].includes(v)){
  // Let the user confirm a newly read board before recalculation.
  cart.suggested44=v;dispatch110('reset')
 }else if(!r.kit40&&['M412','F421'].includes(v)){
  cart.variant40=v
 }
}
function webHelp44(box,btn){
 if(pos===1){
  const guide=el('section','','walk44')
  guide.append(el('b','现在请你打开 PCB，约 3 分钟'))
  const list=el('ol','')
  for(const text of [
   '打开作者原页的「设计图」。如果需要登录或验证，请在原网页完成。',
   '另存工程到本地，用嘉立创 EDA 专业版打开。左侧展开主板，双击 PCB 页。',
   '看见铜线、焊盘和板框后，核对主板型号与灯板名称。只有电路符号时，你还在原理图。',
   '回这里点「我已看到焊盘」，重读本项目网页。在资料预览里点「已看到铜线，读取已打开的工程」。检查导出结果后再生成方案，原来的网页记录会保留。'
  ])list.append(el('li',text))
  guide.append(list,btn('回原页找设计图',()=>api.open_project(data.url)),btn('我已看到焊盘',()=>readLink(true)))
  box.append(guide)
 }
 if(pos===3){
  box.append(el('p','先按主板和灯板分开收集物料表。辅料表用于补充材料与工具。'))
  extras44(box,btn,null)
 }
 if(pos===5){
  const list=data.publicHex44||[]
  const matching=program44(cart.variant40||'')
  if(!list.length){box.append(el('p','当前没有读到公开 HEX 文件名，先回项目原页核对附件。'));return}
  const card=el('section','','walk44');card.id='hex44'
  card.append(el('b','在原页摘录中找到 '+list.length+' 个 HEX 文件名 · 尚未读文件内容'))
  for(const name of list){
   const code=name.toUpperCase()
   const v=cart.variant40,tag=/F421/.test(code)?'F421':/M412/.test(code)?'M412':''
   const status=!tag?'未标主控，先问作者':!v?'请先选主板':/F421.*M412|M412.*F421/.test(code)||tag===v&&matching.ambiguous?'标记不唯一，先核对版本':tag===v?'本版候选，仍需发布说明':'另一版本，不选'
   card.append(el('p',name+' · '+status))
  }
  box.append(card)
 }
}
function mount40(host,btn){
 const p=current40()
 if(!p){
  if(!/8[x×]8点阵桌搭/i.test(data.title))return
  const box=el('section','','evidenceCard');box.id='web43'
  box.append(el('strong','网页预习 · 尚未核对两块板的工程'),el('p','按作者说明选择想了解的主板。预习不确认物料数量，也不代表固件可以写入。'))
  for(const v of ['M412','F421']){
   const b=btn('预习 AT32'+v,()=>{
    if(window.deepBusy||cart.variant40===v)return
    if(verified&&!confirm('切换版本将重新核对进度，保留此前版本的笔记。继续？'))return
    cart.notes40??={};cart.notes40[cart.variant40||'general']=notes
    dispatch110('board',{notes:cart.notes40[v]||[],verified:0})
    cart.variant40=v;goStep(0);spaceChanged()
   },v===cart.variant40?'primary':'')
   liveButton110(b).dataset.preview43=v;box.append(b)
  }
  webHelp44(box,btn);deep42(box,btn,{selected:cart.variant40,web:true,tags:[]});host.append(box);return
 }
 const box=el('section','','evidenceCard');box.id='selector40'
 if(!pos)box.append(el('b','较难 · 64 颗灯珠，另有 BGA 麦克风与 LGA 加速度计'),el('p','准备钢网、锡膏、加热台、烙铁、放大工具。烧录需 AT-Link 或 J-Link、对应驱动、2.54 mm 探针及 Artery ICP Programmer。'))
 if(!p.selected&&cart.suggested44)box.append(el('p','此前预习的是 '+cart.suggested44+'。工程已更新，请重新选择主板。旧问题留在原版本，不会代替新证据。'))
 if(!pos||!p.selected)for(const o of p.options){
 const b=btn(o.name+' · '+o.chip+(o.id==='M412'?' · 两模式均有低电量提醒':' · 频谱与说话动画无低电量提醒'),async()=>{
 if(active||switching||window.pending40||p.selected===o.id)return
 if(verified&&!confirm('切换版本将重新核对进度，保留各板焊接记录。继续？'))return
 const next=plan40(data.kit40,o.id),owner=cart,id=liveId
 const counts=Object.fromEntries(data.kit40.boards.map(x=>[x.tag,Number(next.tags.includes(x.tag))]))
 liveButton110(b).disabled=true
 window.pending40=true
 try{
 const kit=await api.recalculate(id,counts).catch(()=>null)
 if(owner!==cart||id!==liveId||active||switching)return
 if(!kit?.boards){liveButton110(b).disabled=false;alert('重算失败，请重新读取工程。');return}
 cart.notes40??={}
 cart.notes40[p.selected]=notes
 dispatch110('board',{notes:cart.notes40[o.id]||[],verified:0})
 Object.assign(cart,{variant40:o.id,want30:next.tags,applied30:next.tags.join(','),reviewed30:{},count30:counts})
 data.kit=kit;selectionOK=false
 await pickPCB(o.tag,true)
 if(owner===cart){
  if(!next.tags.includes(publicTag)){clearBoard();publicTag=''}
  goStep(0);spaceChanged()
 }
 }finally{window.pending40=false;liveButton110(b).disabled=false}
 },p.selected===o.id?'primary':'');liveButton110(b).dataset.version=o.id;box.append(b)}
 box.append(el('p',p.why))
 extras44(box,btn,p)
 if(p.selected){
 if([4,6].includes(pos)&&p.tags[1]&&data.hasBoard){
  const b=btn('在 '+p.tags[1]+' 灯板上查位号',()=>window.lamp44.show())
  liveButton110(b).dataset.lampView='true'
  box.append(b)
 }
 if(pos===1||pos===2||pos===4)for(const t of p.tags)box.append(btn((publicTag===t?'正在查看 ':'查看 ')+t+' · '+data.kit40.boards.find(x=>x.tag===t).name,()=>pickPCB(t)))
 if([3,4,5].includes(pos)&&['C4943296','C41397115'].every(c=>p.items.some(x=>x.code===c&&x.qty===2)))box.append(el('p','两板对接 · 1.27 mm 双排 2×6，主板 C4943296 × 2，灯板 C41397115 × 2，已计入。作者所说的 2.54 mm 探针用于烧录。'))
 if(pos===4)for(const tag of p.tags){
  reviewAssembly110(box,' 已断电复核 '+tag+' 的实际焊接（预习不要勾选）',!!cart.reviewed30?.[tag],on=>{
   cart.reviewed30??={};cart.reviewed30[tag]=on;invalidateProgress110(4);wizard();spaceChanged()
  },publicTag!==tag||!linkedBoard)
 }
 if(pos===3){
 box.append(el('b',p.items.length+' 组 · '+p.items.reduce((a,x)=>a+x.qty,0)+' 件 · 每板一块，不含辅料及待核项'))
 const table=el('div','');box.append(table);table40(table,p.items)
 for(const line of p.review)box.append(el('p',line))
 if(!cart.extra40?.length)box.append(el('p','另核辅料BOM.xlsx · 电池、螺丝、双面胶、栅格板、柔光膜和前盖。开关与连接件先查表，避免重复买。'))}
 if([2,3,6].includes(pos))box.append(el('p','壳体候选 · '+(p.caseFiles.join(' / ')||'待补充')))
 if(pos===5)box.append(el('p',p.firmware?'文件名匹配，未校验内容 · '+p.firmware:'仅供询问作者 · '+(program44(p.selected).names.join(' / ')||data.kit40.files.filter(x=>/\.hex$/i.test(x)&&!/F421|M412/i.test(x)).join(' / ')||'未找到可核对的程序文件')))
 }
 deep42(box,btn,p)
 host.append(box)
}
