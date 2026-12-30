import {Fragment, useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Button} from './button'
import {Input,NativeSelect} from './controls108'
import type {Snapshot,StepProps} from './steps110'

function mount(el:Element,content:React.ReactNode){
 const root=createRoot(el)
 flushSync(()=>root.render(content))
 return root
}
function show(dialog:HTMLDialogElement,content:React.ReactNode){
 const root=mount(dialog,content)
 dialog.onclose=()=>{root.unmount();dialog.remove()}
 document.body.append(dialog)
 dialog.showModal()
}
function Photo({refName}:{refName:string}){
 const [file,setFile]=useState<File>()
 const [url,setUrl]=useState('')
 const [error,setError]=useState(false)
 useEffect(()=>{
   if(!file)return
   const reader=new FileReader()
   reader.onload=()=>setUrl(String(reader.result))
   reader.onerror=()=>setError(true)
   reader.readAsDataURL(file)
   return ()=>reader.abort()
 },[file])
 return <>
  <p>{refName} · 与右侧板图对照丝印、极性及焊点。照片仅用于目视复核，不上传、不自动判定。</p>
  <Input type="file" accept="image/png,image/jpeg,image/webp" onChange={e=>{
    const next=e.currentTarget.files?.[0]
    if(!next||next===file)return
    const invalid=!['image/png','image/jpeg','image/webp'].includes(next.type)||next.size>12*1024*1024
    setUrl('');setError(invalid);setFile(invalid?undefined:next)
  }}/>
  <img alt="实物照片" src={url||undefined} hidden={!url}/>
  {error&&<p role="alert">请选择 12 MiB 内的 PNG、JPEG 或 WebP</p>}
 </>
}
function files(d:HTMLDialogElement,m:Snapshot,kind:string,host:StepProps['host'],ref:string,hasSource:boolean){
 const action=(label:string,fn:()=>void)=><Button variant="ghost" onClick={()=>{d.close();fn()}}>{label}</Button>
 const chips=(m.ev?.groups61||[]).filter(g=>g.refs.some(r=>/^U\d+$/i.test(r)))
 show(d,<><h2>{kind==='coach'?'照片复核 · 仅本机':m.pos===3&&kind==='details'?'采购与选配':'项目资料'}</h2>
  <Button className="back105" variant="ghost" onClick={()=>d.close()}>返回本步</Button>
  {kind==='coach'?<Photo refName={ref||'当前板'}/>:<>
    <p>作者原页 · {m.title}　{(m.author101?.versions||[]).join(' / ')}</p>
    {hasSource&&action('打开作者说明 ↗',()=>host.source())}
    <p>当前工程 · {m.ev?.board66||m.name}　{m.points.length} 个位号</p>
    {chips.slice(0,4).map((g,i)=><small key={i}>{g.refs.join(' / ')} · {g.label}</small>)}
    {action('核对工程',()=>host.next(1))}{action('读取 EDA',()=>host.boards66('list'))}
    {action('导入 BOM 对照',()=>host.acquire84('table105'))}{action('导入工程摘要',()=>host.acquire84('circuit'))}
    {m.pos===3&&<><h3>选配依据</h3><p>{(m.author101?.purchase||[]).join('；')||'没有明确选装说明。请对照作者 BOM 和装配说明，先核对未装、选装和替代料。'}</p>
     {m.parts101?.groups?.map((g:{reason?:string},i:number)=>g.reason&&<small key={i}>{g.reason}</small>)}</>}
    <h3>程序与附件</h3>{action('导入 ZIP 或程序',()=>host.acquire84('source'))}{action('去核对程序',()=>host.next(5))}
    <p>本地 ZIP 最大 32 MiB，展开最多 64 MiB。超过时请拆分，单个程序不超过 8 MiB。导入新程序将重新核对烧录和验收。</p>
    {m.reports105?.map((r,i)=><Fragment key={i}>
      <strong>{r.name} · {(r.size/1048576).toFixed(2)} MiB · 版本待核</strong>
      <p>已解析物料 {r.rows} 行 · 程序候选 {r.programs.length} · 源码标记 {r.symbols.length}。目录不代表已解析，未执行工具。</p>
      {!!r.bom?.length&&<details><summary>对照附件 BOM · 前 {r.bom.length} 行（不自动合并采购）</summary>
       {r.bom.map((row,j)=><small key={j}>{row.join(' · ')}</small>)}</details>}
      {r.items.map(([category,file,status],j)=><small key={j}>{category} · {file} · {status}</small>)}
      {r.total>r.items.length&&<small>仅列前 {r.items.length} 项</small>}
    </Fragment>)}
    {m.files.map((row,i)=><small key={i}>已识别 · {row.name} · {row.status||'未核版'}</small>)}
    {m.clues95?.map((clue,i)=><small key={i}>原页线索 · {clue}</small>)}
    {!m.files.length&&!m.reports105?.length&&<small>尚未读取本地程序。附件可能需要登录后从原页下载。</small>}
  </>}
 </>)
}
function zoom(d:HTMLDialogElement,img:HTMLImageElement,label:string,pins:HTMLButtonElement[],link:()=>void){
 show(d,<><Button variant="ghost" className="close93" autoFocus onClick={()=>d.close()}>关闭</Button><b>立创商城 · LCSC</b>
  <div className="hero93"><img alt={img.alt} src={img.src}/></div><strong>{label}</strong>
  <p>商品图用于认外形。请按包装标签核对型号和规格。</p><div className="row66">
   {pins.map((pin,i)=><Button variant="ghost" key={i} onClick={()=>{d.close();if(pin.isConnected)pin.click()}}>定位 {pin.dataset.part66}</Button>)}
   <Button variant="ghost" onClick={link}>商品页 ↗</Button></div></>)
}
function tabs(bar:HTMLElement,panels:HTMLDetailsElement[],ai:boolean){
 const items=panels.map((d,i)=>{
  d.id||='sub101-'+i
  d.setAttribute('aria-labelledby','open101-'+i)
  d.classList.add('sub90')
  bar.parentNode!.insertBefore(d,document.querySelector('#content > .end'))
  return ai&&d.querySelector('#notes')?'查看本步 AI 建议与笔记':d.querySelector('summary')!.textContent
 })
 mount(bar,<>{items.map((label,i)=><Button variant="ghost" key={i} id={'open101-'+i}
  aria-controls={panels[i].id} aria-expanded={false} onClick={e=>{
   const target=panels[i],open=!target.open
   panels.forEach(p=>p.open=false)
   for(const button of bar.children)button.setAttribute('aria-expanded','false')
   e.currentTarget.setAttribute('aria-expanded',String(open))
   target.open=open
   if(open)target.scrollIntoView({block:'nearest',behavior:'instant'})
  }}>{label}</Button>)}</>)
}
export function installWalk110(){
 Object.assign(window,{walk110:{files,zoom,tabs,
  boards:(bar:HTMLElement,items:{name:string,title:string}[],choose:(i:number)=>void)=>
   mount(bar,<>{items.map((item,i)=><Button key={i} variant="ghost" title={item.title} aria-pressed={i===0}
    onClick={()=>{if(i)choose(i)}}>{item.name}</Button>)}</>),
  pager:(page:HTMLElement)=>mount(page,<><Button variant="ghost" aria-label="上一组">← 上一组</Button>
   <NativeSelect aria-label="按物料组跳转"/><Button variant="ghost" aria-label="下一组">下一组 →</Button></>)
 }})
}
