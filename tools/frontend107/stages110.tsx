import { Fragment, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { flushSync } from 'react-dom'
import { createRoot, type Root } from 'react-dom/client'
import { Button } from './button'
import { Input, Textarea } from './controls108'

type Action = () => void
type Pin = { ref:string; click:Action }
type Choice =
  | { kind:'wait'; label:string }
  | { kind:'error'; reason:string; retry:Action; manual:Action }
  | { kind:'list'; projects:{ title:string; key:string }[]; identify:(key:string)=>void }
  | { kind:'identify'; title:string; board:string; keep:boolean; read:Action }
  | { kind:'snapshot'; keep?:string; boards:{ board66:string; links57:unknown[]; groups61:unknown[] }[]; choose:(i:number)=>void }
type Tally = {
  title:string; warning:string; parts:number; text:string
  held:{label:string; origin:string; reason:string}[]
  order:{label:string; count:number; from:string[]}[]
}
type Combine = {
  boards:{name:string; role:string; quantity:number}[]
  tally:(counts:number[])=>Tally|null
  current:()=>boolean
  save:(counts:number[])=>boolean
  close:Action
}

function PinReferences({name,pins}:{name:string; pins:Pin[]}) {
  return <>在 {name} 上查看　{pins.map(({ref,click},i)=>
    <Fragment key={i}>{i>0?' ':''}
      <Button variant="ghost" className="pin66" data-part66={ref} onClick={click}>{ref}</Button>
    </Fragment>)}</>
}

function SwitchBoard({name,dialog}:{name:string;dialog:HTMLDialogElement}) {
  return <>
    <b>切换到 {name}？</b>
    <p>将使用新板图重新核对工程。同组内切板按各板单独保留教程、补充和标记。替换板组或变更工程会移除旧板记录。项目笔记保留。</p>
    <div className="row66">
      <Button variant="ghost" onClick={()=>dialog.close()}>取消</Button>
      <Button className="strong66" onClick={()=>dialog.close('yes')}>切换并重核</Button>
    </div>
  </>
}

function Options({choice:c}:{choice:Choice}) {
  switch(c.kind) {
    case 'wait': return <p className="spin66">{c.label}…</p>
    case 'error': return <>
      <p>{c.reason}</p>
      <Button variant="ghost" onClick={c.retry}>重新检测</Button>
      <Button variant="ghost" onClick={c.manual}>手动补件</Button>
    </>
    case 'list': return <>
      <p>仅选择与当前项目相同的工程。下一步核对活动板名。</p>
      {c.projects.map((p,i)=><Button key={i} variant="ghost" className="refrow66"
        onClick={()=>c.identify(p.key)}>{p.title}  →</Button>)}
    </>
    case 'identify': return <>
      <b>{c.title}</b><p>当前 PCB　{c.board}</p>
      <p>请核对项目和版本。原工程只读，替换当前板图与快照列表，上传摘要前另行确认。</p>
      {c.keep&&<label><Input type="checkbox" id="keep80"/>我已核实同一项目与版本，保留已读的其他板（同名板替换）</label>}
      <Button variant="ghost" className="refrow66" onClick={c.read}>只读导入 {c.board}  →</Button>
    </>
    case 'snapshot': return <>
      <p>这是先前导出的板图，请核对是否属于同一项目。选择起始板，其他板可从顶栏切换。</p>
      {c.keep!==undefined&&<label><Input type="checkbox" id="keep66"/> 选择其他板时，保留此前读取的同版 {c.keep}，替代同名快照</label>}
      {c.boards.map((b,i)=><Button key={i} variant="ghost" className="refrow66"
        onClick={()=>c.choose(i)}>{b.board66}　{b.links57.length} 个位号 · {b.groups61.length} 组 BOM  →</Button>)}
    </>
  }
}

function BoardSelector({title,choice,close}:{title:string;choice:Choice;close:Action}) {
  return <>
    <div className="row66"><b>关联 PCB</b>
      <Button className="x66" variant="ghost" aria-label="关闭" onClick={close}>×</Button>
    </div>
    <p>{title}</p>
    <div id="choice66"><Options choice={choice}/></div>
  </>
}

function Quantities({boards,tally,current,save,close}:Combine) {
  const [counts,setCounts]=useState(()=>boards.map(b=>b.quantity))
  const [stale,setStale]=useState(false)
  const [copy,setCopy]=useState<'idle'|'copied'|'manual'>('idle')
  const revision=useRef(0)
  const field=useRef<HTMLTextAreaElement>(null)
  const list=useRef<HTMLDivElement>(null)
  const summary=tally(counts)
  useLayoutEffect(()=>{if(list.current)list.current.scrollTop=0},[counts])
  useLayoutEffect(()=>{if(copy==='manual')field.current?.select()},[copy])
  useLayoutEffect(()=>()=>{revision.current++},[])
  function change(i:number,value:number){
    revision.current++
    setCopy('idle')
    setStale(false)
    setCounts(prev=>prev.map((n,j)=>j===i?value:n))
  }
  async function copyList(){
    if(!summary?.parts||!current())return
    const token=++revision.current
    let result:'copied'|'manual'
    try {await navigator.clipboard.writeText(summary.text);result='copied'}
    catch {result='manual'}
    if(token!==revision.current||!current())return
    if(result==='manual')field.current?.select()
    setCopy(result)
  }
  return <>
    <header><h3 id="combineHeading101">一起核对物料</h3>
      <Button variant="ghost" data-close="" onClick={close}>关闭</Button>
    </header>
    <p>只选一起装的板。互斥版本填 0，板数按实际要组装的数量填。</p>
    <div className="boards101">{boards.map((b,i)=><label key={i}>
      <span>{b.role}</span>
      <Input type="number" min={0} max={99} step={1} defaultValue={b.quantity}
        aria-label={b.name+' 组装块数'} onInput={e=>change(i,e.currentTarget.valueAsNumber)}/>
    </label>)}</div>
    <strong role="status">{stale?'板件已经更新，请重新核对。':summary?.title||'请至少选择一块板，每项填写 0 到 99 的整数。'}</strong>
    <div ref={list} className="review101">{summary&&<>
      <small>{summary.warning}</small>
      {summary.held.map((x,i)=><div key={i} className="hold101"><b>暂不计入 · {x.label}</b><small>{x.origin} · {x.reason}</small></div>)}
      {summary.order.map((x,i)=><div key={i}><b>× {x.count}　{x.label}</b><small>{x.from.join(' / ')}</small></div>)}
    </>}</div>
    <div className="copy101" hidden={copy!=='manual'}>
      {copy==='manual'&&<>按 Ctrl+C 复制<Textarea ref={field} readOnly value={summary?.text} aria-label="合购物料单"/></>}
    </div>
    <footer>
      <Button variant="ghost" data-copy="" disabled={!summary?.parts} onClick={copyList}>{copy==='copied'?'已复制':'复制合购单'}</Button>
      <Button className="blue" data-save="" disabled={!summary} onClick={()=>{if(!save(counts))setStale(true)}}>记住板数</Button>
    </footer>
  </>
}

// Render synchronously because the existing controller starts its progress timer
// immediately after opening the selector. A closed dialog owns no pending state.
const roots=new WeakMap<HTMLDialogElement,Root>()
function show(dialog:HTMLDialogElement,view:ReactNode){
  let root=roots.get(dialog)
  if(!root){
    const instance=createRoot(dialog)
    root=instance
    roots.set(dialog,instance)
    dialog.addEventListener('close',()=>{
      instance.unmount()
      roots.delete(dialog)
    },{once:true})
  }
  flushSync(()=>root.render(view))
}
export function installStages110(){
  Object.assign(window,{stages110:{
    pins:(target:HTMLElement,name:string,pins:Pin[])=>{
      const root=createRoot(target)
      flushSync(()=>root.render(<PinReferences name={name} pins={pins}/>))
    },
    confirm:(dialog:HTMLDialogElement,name:string)=>show(dialog,<SwitchBoard dialog={dialog} name={name}/>),
    board:(dialog:HTMLDialogElement,title:string,choice:Choice)=>
      show(dialog,<BoardSelector title={title} choice={choice} close={()=>dialog.close()}/>),
    combine:(dialog:HTMLDialogElement,props:Combine)=>show(dialog,<Quantities {...props}/>)
  }})
}
