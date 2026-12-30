import {Fragment,type ReactNode} from 'react'
import {Button} from './button'
import {Input,Textarea,NativeSelect} from './controls108'

// Snapshot supplied by the controller. Optional fields differ between
// independently versioned EDA, author and firmware providers.
type Row=Record<string,any>
type Point=Row & {ref:string}
type Group=Row & {refs:string[],label:string}
type Report=Row & {items:string[][],bom?:string[][]}
export type Snapshot=Row & {
  points:Point[], materials:Row[], boards:Row[],files:Row[],lines:Row[], reports105?:Report[],
  branches84?:Row[],labels84:string[], boards80?:Row[], group:{text:string}[],
  ev?:Row & {groups61?:Group[],links57?:Row[]}, lesson?:Row & {steps:Row[]},
  author101?:{intro?:string;[key:string]:string|string[]|undefined} & {
    checks?:string[],versions?:string[],version?:string[],features?:string[],tools?:string[],purchase?:string[]},
  plan83?:Row & {tasks?:Row[]},clues95?:string[]
}
type Action=(...args:any[])=>any
export type StepProps={
 m:Snapshot,b:boolean,k:number,titles:string[],host:Record<string,Action>,
 actions:Record<string,Action>,tips:[string,string],hint:string
}
type FileSet={images:Row[],configs:Row[],entries:Row[],rows:Row[],cfg?:Row,dir:string,paired?:Row,extraFiles:string[]}
type Plan={totals:Record<string,number>,groups:(Group & {items:Row[]})[]}
const More=(title:ReactNode,body:ReactNode)=><details className="fold88"><summary>{title}</summary>{body}</details>
const Box=(title:string,body:ReactNode)=><section className="box"><h3>{title}</h3>{body}</section>
const row88=(label:ReactNode,info:ReactNode,action:ReactNode)=><div className="row88"><div><strong>{label}</strong><small>{info}</small></div>{action}</div>
const list=(rows:(string|Row)[])=><div className="scroll">{rows.map((x,i)=><div className="item" key={i}>
 {typeof x==='string'?x:x.name||x.title||x.label||x.text||x.value||x.ref||[x.model,x.spec,x.pkg,x.qty?'× '+x.qty:'',x.refs?.join('、')].filter(Boolean).join(' · ')}
</div>)}</div>
const btn=(label:string,run:Action,cls='')=><Button variant={cls==='blue'?'default':'ghost'} className={cls} onClick={()=>run()}>{label}</Button>

export function StepBody({m,b,k,titles,host,actions:a,tips,hint}:StepProps){
 const {network105,hasSource101,role92,name88,canStock101,canTick101,route97,companions101,firmware95}=a
 const source=(label:string,cls='')=>hasSource101()?btn(label,()=>host.source(),cls):tool('查看项目资料','details',cls)
 const tool=(label:string,id:string,cls='')=>btn(label,()=>host.tool(id),cls)
 const groups=m.ev?.groups61||[]
 const index=new Map(m.points.map((p,i)=>[p.ref,i]))
 const pin=(ref:string,label:string)=><Button variant="ghost" className="pin66" data-part66={ref} onClick={()=>a.showPick66(index.get(ref))}>{label}</Button>
 function quote(kind:'program'|'assembly'|'purchase'){
   const lines=((m.author101?.[kind]||[]) as string[]).filter(x=>typeof x==='string'&&x.trim()).slice(0,2)
   return lines.length?<div className="authorNote101"><b>作者原文 · {{program:'程序',assembly:'装配',purchase:'选料'}[kind]}</b><span>{lines[0]}</span>
    {lines.length>1&&<details><summary>再看一条</summary>{lines[1]}</details>}</div>:null
 }
 function evidence(){
 const t=m.metrics||{},lesson=m.lesson,rows=lesson?.steps||[],n=rows.filter(s=>!s.local).length
 const groups=m.ev?.groups61?.length||0
 const cards=[
   ['作者原文',t.chars?Number(t.chars).toLocaleString()+' 字符':'查看来源',t.links!=null?t.links+' 个附件入口':hasSource101()?'打开原页核对':'查看项目资料',0],
   ['工程与物料',m.points.length?m.points.length+' 个位号':'待关联',groups?groups+' 组 BOM':'读取 PCB 与 BOM',1],
   ['复刻教程',lesson?n+' 步 AI 建议':'本机预习',lesson?(7-n)+' 步本机补充':'预览后发送',2]
 ]
 const sources=[['文件报告',t.reports],['物料表',t.boms],['程序线索',t.programs],['候选图',t.images],['图片位置',t.pictures],['资料缺口',t.gaps]].filter(([,v])=>Number.isFinite(v))
  return <><div className="journey66">{cards.map(([title,x,y],i)=><Button variant="ghost" key={i}
    onClick={()=>i===0?(hasSource101()?host.source():host.tool('details')):i===1?host.next(1):host.tool('lesson')}>
    <small><i>0{i+1}</i>{title}</small><b>{x}</b><span>{y} ↗</span></Button>)}</div>
    <div className="facts66"><p>{sources.length?sources.map(([s,v])=>s+' '+v).join(' · '):'此工作区没有完整的采集统计，请核对原文和项目资料。'}</p>
    <p>发现入口不代表已解析文件。图片仅在识图确认后送审，板图留在本机。教程只使用预览确认的文字。{lesson?(lesson.provider||'已关联教程')+' · '+(lesson.tokens?lesson.tokens+' tokens':'用量未返回'):'尚未生成当前版本的 AI 教程。'}</p>
    {rows.map((r,i)=><Button variant="ghost" className="refrow66" key={i} onClick={()=>host.next(i)}><b>0{i+1} {titles[i]}</b><span>
    {r.retained67?'沿用前次建议':r.corrected82&&!r.local?'纠错后采用 · '+r.corrected82:r.local?r.review81||'本机补充':r.source||r.ref||'AI 建议'}</span></Button>)}</div></>
 }
 function version(){
 const t=m.metrics||{},intro=m.author101?.intro?.trim()
 const versions=m.author101?.versions||[]
 const authorVersions=(m.author101?.version||[]).slice(0,2)
 const version=authorVersions.length?'作者写道「'+authorVersions.join('」「')+'」。请按手里的工程选择板件和附件。':versions.length>1?'正文提到 '+versions.join('、')+'。不同版本可能指向不同工程，请对照主板丝印和更新说明。':versions.length?'正文提到 '+versions[0]+'，请对照工程、附件和主板丝印，确认是同一版本。':'请对照板名、主控型号和作者说明，确认工程与附件属于同一版本。'
 const summary=[t.chars?Number(t.chars).toLocaleString()+' 字符':'',t.links!=null?t.links+' 个附件入口':'',t.partial?'资料可能不完整':''].filter(Boolean).join(' · ')
  const pieces=[...(m.author101?.features||[]).slice(0,3),...(m.author101?.tools||[]).slice(0,2)]
  return <><section className="hero88">{m.cover&&<img alt="" src={m.cover}/>}<div>
    <small>{intro?'作者原文摘录':hasSource101()?'项目来源':'本机项目'}</small><h2>{m.title}</h2>
    {network105()?<p>把 Wi-Fi 和网线两边的设备连起来。具体转换方向取决于作者设置的模式。</p>:
      intro?<p className="quote101">{intro.slice(0,165)}{intro.length>165?'…':''}</p>:null}
    {!!pieces.length&&<div className="labels101" aria-label="正文提到">{pieces.map((t,i)=><span key={i}>{t}</span>)}</div>}
    {source('查看作者原页 ↗','blue')}</div></section>
    {row88('核对要做的版本',version,tool(m.ai?'更新 AI 教程':'生成 AI 教程','lesson'))}
    {!!m.materials.length&&<div className="chips88">{m.materials.map((x,i)=><span key={i}>{role92(x)} · {x.refs} 个位号</span>)}</div>}
    {More('查看分析依据'+(summary?' · '+summary:''),evidence())}</>
 }
 function panel(){
  const linked=m.ev?.links57?.filter(p=>p.linked).length||0
  return <section className="panel66"><div className="row66"><b>嘉立创 EDA 专业版</b><small>{m.materials[0]?a.boardTag66():'等待关联'}</small></div>
   <p>在桌面专业版打开作者工程，双击 PCB 页看到铜线。选中对应窗口后，再核对板名和版本。</p>
   <div className="row66">{tool('读取已打开的 PCB','scan','blue')}{tool('如何在本地打开？','local85')}{source('回原页找设计图 ↗')}</div>
   <details className="alternatives101"><summary>使用标准版、板图快照或现有文件</summary><div className="row66">
    {btn('标准版 PCB JSON',()=>host.boards66('standard74','','标准版 PCB'))}{btn('导入板图快照',()=>host.boards66('snapshot'))}{tool('补充工程与 BOM','supply')}</div></details>
   {m.ev&&<small>{linked?linked+' 个位号有原理图关联':'原理图关联待核'}</small>}</section>
 }
 function boards(){
  if(!b&&!m.ev)return panel()
  const pads=b&&m.points.some(p=>p.pads?.length)
  const rows:Row[]=m.materials.length?m.materials:[{name:name88(),refs:m.points.length,groups:m.lines.length}]
  return <>{rows.map((x,i)=>{
    const origin=({live:'EDA 读取',snapshot:'板图快照',file:'补充资料'} as Record<string,string>)[x.origin]
    const info=[origin,x.refs+' 个位号',x.groups?x.groups+' 组物料':'物料表待补',!i&&!pads?(b?'焊盘待补':'缺少板图'):''].filter(Boolean).join(' · ')
    return <Fragment key={i}>{row88(role92(x)+(i?'':' · 当前板'),info,i?btn('切到此板',()=>host.pickBank66(i)):b?btn('打开 PCB',()=>a.dock(true),pads?'blue':''):null)}</Fragment>
  })}
  {!pads&&panel()}{!!m.points.length&&More('按位号核对 · '+m.points.length,<div className="scroll locs66">
    {m.points.map((p,i)=><Button variant="ghost" key={i} className="item" data-part66={p.ref} onClick={()=>a.showPick66(i)} disabled={!b||!p.pads?.length}>
     <b>{p.ref}</b><span className="grow">{p.label||p.bom||'规格待核'}</span><small>{p.side||'待核'}{b&&p.pads?.length?' ↗':' · 无定位'}</small></Button>)}</div>)}
  {More('更换板图与工程',<>{pads&&panel()}{tool('多板与版本配置','boards')}</>)}</>
 }
 function fabricate(){
  const first=m.boards.findIndex(x=>m.fab88?.[x.tag]),fallback=!b&&first===-1
  const path=<div className="path92"><span>文件</span> → <span>导出</span> → <b>PCB/FPC 一键打样</b></div>
  return <>{row88(b?'当前板 · '+name88():first!==-1?'核对制板包':'先准备同版 PCB',fallback?'还没有可预览的板图或制板包。先选工程，核对板名和版本。':'板图只用于认板。逐块核对板框、钻孔和开槽，再看制板预览。',fallback?btn('去工程核对',()=>host.next(1),'blue'):b?btn('查看当前板图',()=>a.dock(true),'blue'):null)}
    {fallback?<div className="path92">工程核对 → 板厂预览 → 核对工艺</div>:<><small>嘉立创 EDA 专业版 · 打开目标 PCB 后</small>{path}</>}
    {!!m.boards.length&&<div className="fab88">{m.boards.map((x,i)=><section key={i}><h3>{role92(x)}</h3>
      <div className="photo92" data-index={i}>暂无工程板图，请对照 EDA 中的 PCB</div>
      {m.fab88?.[x.tag]?<Button variant="ghost" className={!b&&first===i?'blue':''} onClick={e=>a.zip88(e.currentTarget,i)}>保存 Gerber ZIP</Button>:<small>未取得制板包</small>}</section>)}</div>}
    <small>在板厂预览中对照作者要求检查层数、板厚、工艺和数量。参数不清楚时先别下单。</small>
    {fallback&&More('已有工程，如何预览打样？',<><p>在嘉立创 EDA 专业版打开目标 PCB 后，按以下菜单操作。</p>{path}</>)}</>
 }
 function orders(plan:Plan){
  const states=['待核','计入','留空']
  const duplicates=Object.entries(m.ev?.duplicates62||{})
  const filter=(el:Element)=>a.filterOrders79(el.closest('.review79'))
  return <section className="review79"><div className="totals79">{states.map(s=><div key={s}>{s} <b>{plan.totals[s]}</b></div>)}</div>
   <p>按当前板的位号试算。待核不等于不装，先看原因，再核对同版资料。辅料和其他板件另计。</p>
   {!!duplicates.length&&<p>重号已隔离，不参与计数和定位。{duplicates.map(([r,n])=>r+' × '+n).join('、')}</p>}
   <div className="filter79"><Input type="search" placeholder="搜位号、型号或规格" aria-label="搜索当前板物料" onInput={e=>filter(e.currentTarget)}/>
   <NativeSelect aria-label="按装配状态筛选物料组" onChange={e=>filter(e.currentTarget)}><option value="">全部物料组</option>{states.map(s=><option value={s} key={s}>含{s}项</option>)}</NativeSelect></div>
   <small role="status">点击位号定位焊盘 · 同组保留其他位号供对照</small>
   <div className="orders66">{plan.groups.map((g,j)=>{
     const flags=new Set(g.items.map(v=>v.status))
     const incomplete=!g.items.length||g.items.length!==g.refs.length
     if(incomplete)flags.add('待核')
     return <div key={j} className="order66" data-states={[...flags].join(' ')}>
      <div className="row66"><strong>{g.group?'#'+g.group+' · '+g.label:g.label}</strong><b>计入 {g.count}</b></div>
      <small>原表 {g.qty??'待核'} · {g.status||'核对装配条件'}</small>
      {incomplete&&<p>位号缺失或重复，请核对同版原表。{g.refs.join('、')}</p>}
      {g.items.map((item,i)=>{
        const id=index.get(item.ref),here=id!=null&&m.points[id]?.pads?.length
        const label=item.ref+' · '+item.status,detail=id==null?'当前板图无此位号':item.reason||(!here?'无定位数据':'')
        return <div className="ref79" key={i}>{here?pin(item.ref,label):<span>{label}</span>}{detail&&<small>{detail}</small>}</div>
      })}</div>
   })}</div></section>
 }
 function part(g:Group){
 const refs=g.refs||[],prefix=refs[0]?.match(/^[a-z]+/i)?.[0]?.toUpperCase()
 const names:Record<string,string>=({C:'电容',R:'电阻',L:'电感',D:'二极管',LED:'发光二极管',U:'芯片 / 模块',J:'接口',FPC:'排线连接器',SW:'开关',Q:'晶体管',Y:'晶振'})
 const name=names[prefix||'']
   return name&&refs.every(r=>r.toUpperCase().match(/^[A-Z]+/)?.[0]===prefix)?<span className="kind92" title="按位号推测类别，以实际型号为准">{name}</span>:null
 }
 function media(g:Group,j:number){
   const code=g.label?.trim().match(/ (C[1-9][0-9]{0,9})$/)?.[1]
   const ref=g.refs.find(r=>m.points.some(p=>p.ref===r&&p.pads?.length))
   return <div className="media93">{code&&m.photos103===true?
     <Button variant="ghost" type="button" className="pic93" data-code={code} onClick={e=>a.expand93(e.currentTarget)} aria-label={'查看 '+code+' 商品图'}>商品图</Button>
    :<span className="pic93">{code||'无料号'}</span>}
    {ref&&m.ev?.origin66==='live'&&btn('◇ 3D',()=>a.view93(j),'cad93')}</div>
 }
 function bom(){
   return <div className="raw87"><div className="bar89"><b id="count89" aria-live="polite"/><progress id="stock89" aria-labelledby="count89"/>
    {(m.boards80?.length||0)>1&&btn('多板合购',a.combineDialog101)}
    <label><Input type="checkbox" id="left89" onChange={e=>a.filterBom87(e.currentTarget)}/>只看未备齐</label></div>
    <p>点位号定位焊盘。<label><Input type="checkbox" id="photos103" defaultChecked={!!m.photos103} onChange={e=>host.allowPhotos103(m.id,e.currentTarget.checked)}/> 本项目联网加载商品图</label> · 仅向立创商城查询料号，与 AI 授权无关。</p>
    <Input type="search" aria-label="搜索本板位号、类别或型号" placeholder="搜位号、类别或型号" onInput={e=>a.filterBom87(e.currentTarget)}/>
    <small role="status"/><div className="orders66">{groups.map((g,j)=>{
       const review=m.parts101?.groups[j],eligible=canStock101(j)
       const reason=review?.reason||(!eligible?'请核对这组的规格、数量和装配标记。':'')
       const qty=review?review.count:g.qty
       return <section key={j} className="order66" data-row89={j}>{media(g,j)}
        <div className="row66"><label className="have89"><Input type="checkbox" aria-label={'第 '+(j+1)+' 组已备齐'}
          disabled={!eligible} defaultChecked={!!(eligible&&m.stock[j])} onChange={e=>a.mark89(e.currentTarget)}/>备齐</label>
        <strong className="grow">{part(g)}{g.label||'型号未注明'}</strong><b>{qty!=null?'× '+qty:'用量待核'}</b></div>
        <div>{g.refs.map((ref,n)=>{
          const i=index.get(ref),status=m.parts101?.byRef[ref]?.status
          const label=ref+(status&&status!=='计入'?' · '+status:'')
          return <Fragment key={n}>{n>0?' ':null}{i==null||!m.points[i].pads?.length||!b?<span>{label} · 无定位</span>:pin(ref,label)}</Fragment>
        })}</div>{reason&&<small className="reason101">{reason}</small>}</section>
    })}</div></div>
 }
 function compare(){
   const rows=m.boards80||[]
   const overview=rows.length>1?Box('分板核对 · '+rows.length+' 块板图',<>
    <p>以下按每种板各一块预览。版本可能互斥，不自动相加。切板后下方明细同步切换。</p><div className="orders66">
    {rows.map((r,i)=><div key={i} className="order66"><div className="row66"><strong>{r.name||'板名待核'}</strong>{i?btn('切换核对',()=>host.pickBank66(i)):<small>当前板</small>}</div>
      <small>{r.points} 个位号 · {r.groups} 组 BOM · 表列 {r.count??'数量待核'}{r.count==null?'':' 件'}</small>
      {r.totals?'计入 '+r.totals['计入']+'　留空 '+r.totals['留空']+'　待核 '+r.totals['待核']:'本板可核对 '+r.total+' 件'}
      <small>{r.lesson?'已关联教程':'未关联教程，选配待核'}</small></div>)}</div></>):null
   const f=m.step?.focus80,p=m.points.find(p=>p.ref===f?.ref),g=groups.find(g=>g.group===f?.group&&g.refs.includes(f?.ref))
   const focus=(!m.ai&&m.ev?.board66)||!f||f.board!==m.ev?.board66||!p||!g||p.side!==f.side?null:
     Box('本步核对 · '+f.board+' / '+f.ref,<><p>第 {g.group} 组 · {g.label} · {p.side}</p>
       <Button variant="ghost" className="pin66" data-part66={p.ref} onClick={()=>a.showPick66(m.points.indexOf(p))} disabled={!p.pads?.length}>{p.ref}</Button>
       {btn('对照焊接位置',()=>host.next(4))}</>)
   return overview||focus?More('对照其他板件与选配',<>{overview}{focus}</>):null
 }
 function purchase(){
   const tools=<>{tool('核对选配依据','details')}{tool('补充物料','supply')}</>
   const lines=m.lines.length?m.lines:m.kit?.lines||[]
   const hint=groups.length?'当前板使用单独的装配方案，请到采购与选配核对用量。':lines.length?'以下是用料线索，请对照同版清单确认封装、数量和选装条件。':'缺少同版物料表（BOM）。请补充作者清单，别按焊盘数量购买。'
   const raw=groups.length>0&&(m.ev?.tag87||m.ev?.fingerprint57)
   return <>{quote('purchase')}{raw||m.purchase79?
    Box(m.ev?.board66+' · '+groups.length+' 组物料',<>{raw&&bom()}{m.purchase79&&(raw?<details><summary>按装配条件估算采购量</summary>{orders(m.purchase79)}</details>:orders(m.purchase79))}{tools}</>):
    Box('核对作者用料',<><p>{hint}</p>{groups.length||lines.length?<>{tool('采购与选配','details','blue')}{tool('补充物料','supply')}</>:<>{tool('补充工程与 BOM','supply','blue')}{source('找作者清单 ↗')}</>}{list(lines)}</>)}
   {compare()}</>
 }
 function solder(ref:string,n:number){
   const i=index.get(ref),p=i!=null?m.points[i]:null,review=m.parts101?.byRef[ref]
   const eligible=canTick101(ref)
   const reason=review?.reason||(!p?.pads?.length?'位置未核对':!eligible&&m.ev?'装配条件待核':'')
   const label=ref+' · '+(p?.side||'板面待核')+(p?.pads?.length?' · '+p.pads.length+' 焊盘':'')
   return <div key={n} className="solderLine66">{m.ev&&<Input type="checkbox" aria-label={'已核对 '+ref} disabled={!eligible||i==null}
    defaultChecked={!!(eligible&&i!=null&&m.tick[ref])} onChange={e=>a.ticked66(i,e.currentTarget.checked,e.currentTarget)}/>}
    {b&&p?.pads?.length?<Button variant="ghost" data-part66={ref} onClick={()=>a.showPick66(i)}>{label} ↗</Button>:<span>{label}</span>}
    {reason&&<small className="reason101">{reason}</small>}</div>
 }
 function assembly(){
  const pads=m.points.filter(p=>p.pads?.length)
  if(!b||!pads.length)return Box('先准备可定位的板图',<><p>需要与手中电路板同版的 PCB 和焊盘位置。只有原理图或清单时，先别按图装配。</p>{btn('去工程核对',()=>host.next(1),'blue')}{tool('如何打开 PCB？','local85')}</>)
  if(!groups.length)return Box('焊盘定位 · '+pads.length+' 个位号',<>{!m.ev&&tool('打开实物复核清单','note','blue')}{btn('全板视图',()=>a.dock(true))}{btn('3D 装配示意',()=>a.open3D66())}{tool('照片复核','coach')}
   <p id="checked66" aria-live="polite"/><div className="solder66">{pads.map((p,i)=>solder(p.ref,i))}</div></>)
  const remain=groups.findIndex(g=>g.refs.some(ref=>canTick101(ref)&&!m.tick[ref]))
  const unlisted=m.points.filter(p=>!groups.some(g=>g.refs.includes(p.ref)))
  const pending=groups.filter((g,i)=>canStock101(i)&&!m.stock[i]).length
  return <>{quote('assembly')}{pending>0&&<div className="stockHint101"><span>还有 {pending} 组未标记备齐。可先对照板图，装配前请核对实物。</span>{btn('查看缺件',()=>host.next(3))}</div>}
   <div className="row66"><Button id="nextJoint101" className="blue" onClick={()=>a.goJoint101()} hidden/>
    {btn('查看板面',()=>a.dock(true))}{btn('3D 装配',()=>a.open3D66())}{tool('照片对照','coach')}</div>
   <p id="checked66" aria-live="polite"/><div className="joint88">
   {groups.map((g,j)=><details key={j} className="fold88 joints88" open={j===Math.max(0,remain)}>
     <summary tabIndex={-1}>{part(g)}{g.label||'型号待核'} · {g.refs.length} 个位置</summary>
     {!!g.refs.length&&btn('全部高亮',()=>a.group104(j),'all104')}{g.refs.map(solder)}
     {!g.refs.length&&<p>这组缺少明确位号，请核对物料表。</p>}</details>)}
   {!!unlisted.length&&More('表外位号 · 先核对是否装配',unlisted.map((p,i)=>solder(p.ref,i)))}</div></>
 }
 function program(){
  const q:FileSet=firmware95(m.files,m.known95||m.files84?.programs101?.length?[]:m.files84?.attachments)
  const {images,configs,cfg,dir,paired,entries,extraFiles}=q
  const route=route97(q,m)
  const missing=!route&&!images.length&&!configs.length&&!entries.length
  const action=(op:string,label:string,primary=missing&&op===(hasSource101()?'public':'source'))=>
    <Button variant="ghost" className={primary?'blue':''} id={'find95-'+op} onClick={()=>host.acquire84(op)}>{label}</Button>
  const link=source('打开作者原页 ↗',missing?'':'blue')
  const search=hasSource101()?action('public','查找公开源码'):null
  const add=action('source',missing?'补充固件或源码':'更换程序文件')
  const fit=m.fit101,extra=companions101(q.rows)
  const names=q.rows.map(x=>[x.zip,x.name].filter(Boolean).join(' / '))
  if(fit?.level==='conflict'){
   const message=fit.message||'程序和硬件的目标不一致，请核对版本。'
   return <><section className="program95 conflict101" data-tip={message}><strong>程序核对未通过，暂停写入</strong><div className="row66">
    {action('source','补充固件或源码',true)}{btn('去核对板件',()=>host.next(1))}{source('核对作者说明 ↗')}</div></section>
    {More('查看程序候选与资料',<>{tool('查看项目文件','details')}{list(names)}</>)}</>
  }
  const entry=cfg||entries[0],zip=entry?.zip
  const save=zip&&/\.zip$/i.test(zip)&&m.packs95?.includes(zip)?
    <Button className="blue" data-pack={zip} onClick={e=>a.save95(e.currentTarget)}>保存源码包</Button>:null
  let title:string,tip:string,rows:ReactNode
 if(route){
  title=route[0]
  tip=route[1]
  const candidate=images.length?images.slice(0,2).map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、')+(images.length>2?' 等 '+images.length+' 件':''):'查看当前版本的下载说明'
  rows=row88(images.length?'程序候选':'作者说明',candidate,link)
 }else if(images.length){
  title='找到 '+images.length+' 个主程序候选'+(extra.length?'，另有 '+extra.length+' 个配套文件':'，先核对版本')
  tip='先看作者指定的芯片、文件用途和烧录地址，文件名相似也可能不配套。'
  rows=<>{row88('主程序候选',images.map(x=>x.name).join('、'),link)}
    {extra.length?row88('配套文件 · 按文件名识别',extra.slice(0,4).join('　')+(extra.length>4?' 等':'')+'。不能当作主程序单独写入。',''):
      row88('确认写入方式','核对是否还需要引导程序和分区表。参数不全时先不要写入。','')}</>
 }else if(configs.length>1){
  title='有多份源码，先核对板件版本'
  tip='请从作者说明找到对应的工程目录，先别选最新的文件。'
  rows=row88('核对这些工程',configs.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、'),link)
 }else if(cfg){
  const env=cfg.env||[]
  const chips=[...new Set<string>((m.ev?.groups61||[]).flatMap(g=>g.label?.match(/\b(?:ESP32(?:[-_][A-Z0-9]+)*|STM32[A-Z0-9]+|CH32[A-Z0-9]+|RP2040)\b/ig)||[]))]
  const check=env.length?'工程环境有 '+env.join('、')+'。'+(chips.length?'当前板物料含 '+chips.join('、')+'。':'')+(chips.some(x=>/^ESP32-C3/i.test(x))&&env.includes('esp32s3')?'C3 主板不要选 esp32s3。':'')+'先按作者说明核对主控与板号，无法确认就先别上传。':'按作者说明确认开发板环境。'
  title='找到 PlatformIO 工程，先核对环境'
  tip='编译就是把源码变成板子能运行的程序。不要把 ZIP 或 .cpp 直接写进板子。'
  rows=<>{row88('1　'+(zip?(save?'保存并解压 ':'下载并解压 ')+zip:'找到作者的工程目录'),'先对照作者说明确认主板版本。'+(paired?'程序入口是 '+paired.name+'。':''),save||link)}
    {row88('2　用 VS Code 打开工程文件夹','安装 PlatformIO IDE 扩展。选择「文件 → 打开文件夹」，打开'+(dir?' '+dir+' ':'')+'包含 platformio.ini 的那一层。','')}
    {row88('3　核对板件，选择编译环境',check,'')}{row88('4　编译并核对输出','点底栏 ✓ 编译。SUCCESS 仅表示编译成功。写入前仍需核对版本、下载模式、接口和备份。','')}</>
  if(save){
   title='在本机检查编译条件'
   tip='先在电脑上生成程序，无需接线。编译成功后再检查能否写入。'
   rows=<><div id="build96" data-pack={zip} aria-live="polite">正在检查环境…</div><details id="manual96"><summary>查看源码包与手动步骤</summary>{rows}</details></>
  }
 }else if(entry||extraFiles.length||m.files84?.source?.length){
  title='有源码线索，还要确认怎么编译'
  tip='先确认作者使用的开发工具和主板版本，再找对应的上传步骤。'
  rows=row88('找作者的编译说明',entries.map(x=>[x.zip,x.name].filter(Boolean).join(' / ')).join('、')||'已读到源码片段，尚未找到工程入口。',link)
 }else{
  title='先找这块板要用的程序'
  tip=hasSource101()?'还没找到能确认的主程序。先查公开附件，或补充已有文件。':'请补充对应版本的固件、源码或 ZIP，并核对作者的下载说明。'
  rows=row88('从项目附件开始找',(m.clues95?.length?'附件线索 · '+m.clues95.slice(0,3).join('、')+'。':'')+(hasSource101()?'只检查公开文件。若下载需要登录，请在原页下载后手动补充。':'请核对程序适用的目标板与版本。'),link)
 }
 const tools=(m.author101?.tools||[]).slice(0,4)
 const chips=m.fit101?.hardware||[]
 const environment=[chips.length?'当前板主控线索 · '+chips.join('、'):'',tools.length?'作者提及 · '+tools.join('、'):''].filter(Boolean)
  if(missing&&tools.length===1&&tools[0]==='PlatformIO')tip='作者提到 PlatformIO。优先在附件找包含 platformio.ini 的完整工程，确认版本后再编译。'
  const detail=[...new Set([...names,...(m.files84?.attachments||[])])]
  return <><section className="program95" data-tip={tip}><strong>{title}</strong>
   {fit?.message&&<small>{fit.message}</small>}
   {!!environment.length&&<div className="labels101">{environment.map(x=><span key={x}>{x}</span>)}</div>}
   {rows}
   {!missing&&<div className="programAction101"><small role="status">{m.known95?'已读取本机文件，请核对来源和版本。':'也可按当前板件另选文件。'}</small>{add}</div>}
   {quote('program')}{!!extraFiles.length&&<small>补充资料 · {extraFiles.join('、')}</small>}
   {missing&&<div className="row66">{search}{add}</div>}</section>
   {More('文件与其他工具',<><div className="row66">{save&&!route&&!images.length?link:null}{missing||m.known95?null:search}
    {tool('查看项目文件','details')}{m.esp&&route?.[2]==='esp'?tool('ESP 烧录助手','espEntry'):null}</div>{list(detail)}</>)}</>
 }
 function accept(){
  const rows:string[]=a.acceptanceRows101()
  const quotes=(m.author101?.checks||[]).filter(x=>typeof x==='string'&&x.trim()).slice(0,3)
  const features=m.author101?.features||[]
  return <>{!!features.length&&<p className="focus101">按作者描述逐项对照 · {features.join('、')}</p>}
   <div className="row66 acceptance101"><b id="testCount101" role="status"/>{source('对照作者演示 ↗')}</div>
   {quotes.length?<details className="alternatives101"><summary>对照作者原文 · {quotes.length} 条线索</summary>
    {quotes.map((q,i)=><p key={i}>{q.slice(0,120)}</p>)}<small>请先核对版本和适用条件。</small></details>:<small>尚未取得明确验收说明。请先核对本版预期效果。</small>}
   {rows.map((x,i)=><Fragment key={i}>{row88(x.split(' · ')[0],x.split(' · ')[1]+(a.isPlus88()?'':a.checks105()[i]),
    <fieldset className="result90" aria-label={x}>{['未测试','正常','异常','不适用'].map(v=><label key={v}>
    <Input type="radio" name={'test90-'+i} value={v} defaultChecked={(m.checks88?.[i]||'未测试')===v}
      onChange={()=>a.checkChanged101(i,v)}/><span>{v}</span></label>)}</fieldset>)}</Fragment>)}</>
 }
 function plan(){
  const p=m.plan83
  if(/music_spectrum_board_first_generation/.test(m.url))return null
  const ask=btn(p?'反馈并调整':'规划下一步',()=>host.ask(p?'请重新规划，我现在卡在':'请根据当前进度规划下一步，还缺什么资料？'),'jump')
  if(!p)return <div className="plan83"><b>下一步去哪？</b><span>检查当前资料和进度</span>{ask}</div>
  return <section className="plan83 active83"><div><b>当前重点 · {p.title}</b><p>{p.action}</p>
   {p.fact&&<p>资料核对 · {p.fact}</p>}
   {!!p.gaps?.length&&<p>待核对 · {p.gaps.join(' / ')}</p>}
   {p.citation&&<details><summary>作者依据</summary><p>{p.citation}</p></details>}
   <small>核对后 → {p.next}　·　未改变自查进度</small></div>
   {p.step!==m.pos&&btn('去第 '+(p.step+1)+' 步',()=>host.next(p.step),'blue')}{ask}</section>
 }
 function tasks(){
  const branches=m.branches84||[],p=m.plan83,src=m.files84||{}
  if(!branches.length||/music_spectrum_board_first_generation/.test(m.url))return null
  const labels={attachments:'附件',manuals:'手册',schematic:'原理图',source:'源码'}
  const commands=[['circuit','补充原理图 .epro2'],['sheets','查官方手册'],['public','读取公开附件'],['source','补源码 / ZIP']]
  return <details id="tree84" className="box tree84" open={a.expanded()} onToggle={e=>{if(e.currentTarget.isConnected)a.setExpanded(e.currentTarget.open)}}>
   <summary>项目任务树 · {branches.length} 个分支　{branches.reduce((s,r)=>s+r.done.length,0)} 项自记</summary>
   <p>按实际情况勾选，仅记录本机进度。备注不发送，勾选状态随规划预览。并非每块板都需要烧录。</p>
   {branches.map((branch,i)=>{
    const focus=p?.branch===branch.board
    const checks:string[]=p?.tasks?.find(t=>t.board===branch.board)?.checks||[]
    return <section key={i} className={'branch84 '+(focus?'focus84':'')}><b>{branch.board}</b>　<small>{branch.done.length} 项记录{focus?' · 当前重点':''}</small>
     {!!checks.length&&<ul>{checks.map((x,j)=><li key={j}>{x}</li>)}</ul>}
     <div className="checks84">{m.labels84.map(item=><label key={item}><Input type="checkbox" defaultChecked={branch.done.includes(item)}
      onChange={e=>host.update84(branch.key,item,e.currentTarget.checked)}/>{item}</label>)}</div>
     <Input className="memo84" aria-label="本地进度备注" placeholder="本地备注 · 已买什么、缺什么、哪一步卡住了" maxLength={300} defaultValue={branch.note||''}
       ref={el=>{if(el)el.onchange=()=>host.update84(branch.key,'note',el.value)}}/></section>
   })}
   <div className="checks84">{commands.map(([op,label])=><Button variant="ghost" key={op} id={'acquire84-'+op} onClick={()=>host.acquire84(op)}>{label}</Button>)}
    {btn('按进度生成任务树',()=>host.gather84(),'blue')}</div>
   <small>工程摘要及源码索引只在本机解析，确认预览后才发送。新文件替换同类资料。</small>
   {Object.entries(labels).map(([key,name])=>{
     const values=[...new Set<string>([...(src[key]||[]),...(p?.materials?.[key]||[])])]
     return <details key={key}><summary>{name} · {values.length?values.length+' 条线索':'待补'}</summary>{values.map(s=><p key={s}>{s}</p>)}</details>
   })}</details>
 }
 const u=m.points.find(p=>/^U\d+$/i.test(p.ref)&&p.pads?.length)
 const seen=m.reports105||[],s=m.step||{}
 const options=[['pending','还没写入'],['failed','写入失败'],['written','已写入'],['notNeeded','无需烧录']]
 const notes=<label className="note91">{k<5?'本步笔记':(k===5?'程序记录':'实测记录')+' · 确认前填写'}
  <Textarea id="notes" maxLength={800} placeholder={k<5?'记录结果或疑问':k===5?'记录固件版本、实际运行现象，或无需烧录的依据':'写下预期效果和实际表现，没测过就留空'} onInput={e=>a.note(e.currentTarget.value)}/></label>
 return <>
  <div id="tip90" data-base={hint}><b>本步提示</b><span aria-live="polite"/>{btn('询问这一步',a.ask89)}</div>
  <div className="main88">{[version,boards,fabricate,purchase,assembly,program,accept][k]()}
   <div className="help105"><strong>{tips[0]}</strong><p>{tips[1]}</p>
    {!!seen.length&&[0,3,5].includes(k)&&<p>{seen.map((r,i)=><Fragment key={i}>{i>0&&<br/>}{r.name} · {r.rows} 行物料 · {r.programs.length} 个程序候选 · {r.symbols.length} 条源码标记</Fragment>)} · 同版待核</p>}
    {k===1&&u&&btn('查看 '+u.ref,()=>a.pick(u))}
    {tool(k===0?'对照板名与资料':'查看项目资料','files')}</div>
   {k===5&&<fieldset className="result102"><legend>实际烧录结果</legend>{options.map(([key,label])=>
    <label key={key}><Input type="radio" name="flash102" value={key} defaultChecked={(m.flashResult102||'pending')===key} disabled={m.verified!==5}
      onChange={()=>{host.flashResult102(key);a.guard()}}/>{label}</label>)}</fieldset>}
   {k>=5&&notes}{k>=5&&m.previousNotes101&&More('查看更换程序前的记录',<p>{m.previousNotes101}</p>)}</div>
  {More(k>=5?'助手建议与资料':'助手建议、资料与笔记',<>
   {m.ai&&!s.local&&<div className="source"><b>助手建议</b><p>{s.action}</p>{s.check}</div>}
   {plan()}{tasks()}{tool('全部资料','details')}{tool('补充资料','supply')}{tool('详细检查','note')}
   {!!m.group.length&&More('资料摘录',m.group.map((x,i)=><p key={i}>{x.text}</p>))}
   {k<5&&notes}</>)}
 </>
}
