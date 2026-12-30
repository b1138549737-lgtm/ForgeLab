import { BoardArt } from "./boardArt110"
import { useState, type ReactNode } from "react"
import { createRoot, type Root } from "react-dom/client"
import { flushSync } from "react-dom"
import { Button } from "./button"
import { Input, Card } from "./controls108"

type Page = "home" | "all" | "fav"
type Project = { key:string, name:string, tag:string, previous110?:boolean }
type Exercise = {
  status:string, file:string,
  lines:{signal:string, diagram_gpio:number, firmware_gpio:number, status:string}[]
}
type Dashboard = {
  page:Page, projects:Project[], location103:string, interrupted110:boolean, paths:Record<string,string>,
  filter:string, still66:()=>boolean,
  nav:(to:Page)=>void, toggleRail:()=>void, theme:()=>void, searchBox:()=>void,
  start:()=>void, guide:()=>void, example:(rev?:"A"|"B")=>void, eda:()=>void,
  analyze:(id:string)=>void, filterBy:(query:string)=>void, closeD:()=>void,
  storage103:()=>void, diagnostics107:(clear?:boolean)=>void, toast:(msg:string)=>void,
  host:{
    analyze:(url:string,plain?:boolean)=>void, open:(key:string)=>void,
    archive103:(key:string|null)=>Promise<string>, recover110:(key:string)=>Promise<string>, refresh:()=>void,
    practice103:(rev:string)=>Promise<Exercise>, diagnostics107:(clear:boolean)=>Promise<string>
  }
}
const roots = new Map<string,Root>()
function paint(id:string, view:ReactNode) {
  let root=roots.get(id)
  if(!root) {
    root=createRoot(document.getElementById(id)!)
    roots.set(id,root)
  }
  flushSync(()=>root.render(view))
}
const nameOf=(project:Project)=>project.name.replaceAll("&lt;","<").replaceAll("&gt;",">").replaceAll("&amp;","&")
function Icon({h,icon}:{h:Dashboard,icon:string}) {
  return <svg aria-hidden className="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeLinejoin="round" strokeLinecap="round">
    <path d={h.paths[icon]}/>
  </svg>
}
function Toolbar({h}:{h:Dashboard}) {
  return <>
    <Button variant="ghost" className="tool" id="collapse" aria-label="切换侧栏" onClick={h.toggleRail}><Icon h={h} icon="bars"/></Button>
    <div className="crumb"><span>个人空间</span><Icon h={h} icon="arrow"/>{{home:"工作台",all:"我的项目",fav:"已收藏"}[h.page]}</div>
    <Button variant="ghost" className="search tool push" onClick={h.searchBox}><Icon h={h} icon="search"/><span>搜索项目</span><kbd>Ctrl K</kbd></Button>
    {h.interrupted110?<Button variant="ghost" className="recovery110" onClick={h.storage103}>
      <Icon h={h} icon="folder"/>上次未正常关闭 · 检查进度</Button>:<div className="status"><i className="dot"/>本地工作区</div>}
    <Button variant="ghost" className="tool" title="切换明暗主题" aria-label="切换明暗主题" onClick={()=>{
      h.theme()
      paint("top",<Toolbar h={h}/>)
    }}><Icon h={h} icon={document.body.classList.contains("dark")?"sun":"moon"}/></Button>
  </>
}
function LinkField({h,id}:{h:Dashboard,id:"url"|"newurl"}) {
  return <form className="field" onSubmit={event=>{event.preventDefault();h.analyze(id)}}>
    <Icon h={h} icon="link"/>
    <Input aria-label="立创开源硬件项目链接" autoComplete="off" id={id} placeholder="粘贴立创开源硬件项目链接…" required/>
    <Button className="primary" type="submit" aria-label="开始复刻" style={{background:"var(--wa-color-brand-fill-loud)"}}>
      开始复刻 <Icon h={h} icon="right"/>
    </Button>
  </form>
}
function Hero({h}:{h:Dashboard}) {
  const [open,setOpen]=useState(false)
  return <Card className={open?"hero open66":"hero"} onPointerMove={event=>{
    const rect=event.currentTarget.getBoundingClientRect()
    event.currentTarget.style.setProperty('--light-x',((event.clientX-rect.left)/rect.width*100)+'%')
    event.currentTarget.style.setProperty('--light-y',((event.clientY-rect.top)/rect.height*100)+'%')
    const art=event.currentTarget.querySelector<SVGElement>(".art")
    if(art&&!h.still66()) art.style.transform="translate("+((event.clientX/innerWidth-.55)*14)+"px,"+((event.clientY/innerHeight-.25)*12)+"px)"
  }}>
    <BoardArt/>
    <div className="heroText">
      <div className="row tick" style={{color:"#c7fcf2",marginBottom:10}}><Icon h={h} icon="spark"/> AI 复刻向导</div>
      <h2>从一个链接，开始复刻</h2><p>把项目资料、图纸和物料表，整理成一步步的操作指南。</p>
      <LinkField h={h} id="url"/>
      <div className="heroFoot row">
        <Button variant="ghost" title="试一次错包核对" onClick={()=>h.example()}><Icon h={h} icon="play"/>试一次错包核对</Button>
        <span/>
        <Button variant="ghost" title="嘉立创 EDA" onClick={h.eda}><Icon h={h} icon="layers"/>嘉立创 EDA</Button>
      </div>
    </div>
    <div className="legend66"><span>丝印与器件</span><span>铜层与基板</span><span>装配参考</span></div>
    <Button className="heroControl66" variant="ghost" aria-pressed={open} onClick={()=>setOpen(!open)}>
      {open?"收拢图层  ↙":"分层示意  ↗"}
    </Button>
  </Card>
}
function Main({h}:{h:Dashboard}) {
  const home=h.page==="home"
  return <div className="enter">
    <div className="row titleBar">
      <h1>{{home:"复刻工作台",all:"我的项目",fav:"已收藏"}[h.page]}</h1><div className="push"/>
      {home?<span className="muted miniHide">{h.projects.length} 个项目　·　进度自动保存</span>:
        <Button className="primary" onClick={h.start}><Icon h={h} icon="plus"/>新建复刻</Button>}
    </div>
    {home?<Hero h={h}/>:<div style={{marginTop:23}} className="field">
      <Icon h={h} icon="search"/>
      <Input aria-label="按名称或分类筛选" placeholder="按名称或分类筛选" defaultValue={h.filter} onInput={e=>h.filterBy(e.currentTarget.value)}/>
    </div>}
    <div className="section row">
      <h2>{home?"继续复刻":"项目列表"}</h2><div className="push"/>
      {home&&<Button variant="ghost" className="tool mini" onClick={()=>h.nav("all")}>全部项目 <Icon h={h} icon="arrow"/></Button>}
      <div className="control" id="layout"/>
    </div>
    <div id="cards"/>
    {home&&<Card className="row tips"><div className="sicon"><Icon h={h} icon="book"/></div>
      <div><b>第一次做硬件？</b><p>先试着从采购清单里找到一颗元件，再去 PCB 上看看它的位置。</p></div>
      <Button variant="ghost" className="push" onClick={h.guide}>查看步骤 <Icon h={h} icon="right"/></Button>
    </Card>}
  </div>
}

let turn=0
function dialog(h:Dashboard,title:string,body:ReactNode) {
  const node=document.getElementById("dlg") as HTMLDialogElement
  node.setAttribute("aria-labelledby","dialogTitle108")
  paint("dlg",<div key={++turn}>
    <div className="row"><h2 id="dialogTitle108">{title}</h2><div className="push"/>
      <Button variant="ghost" className="tool" aria-label="关闭" title="关闭" onClick={h.closeD}><Icon h={h} icon="x"/></Button>
    </div>{body}
  </div>)
  if(!node.open)node.showModal()
  const version=turn
  return ()=>version===turn&&node.open&&node.isConnected
}
function Search({h}:{h:Dashboard}) {
  const [query,update]=useState("")
  const items=h.projects.filter(p=>(nameOf(p)+p.tag).toLowerCase().includes(query.trim().toLowerCase()))
  const select=(p:Project)=>{h.closeD();h.host.open(p.key)}
  return <>
    <br/><div className="field"><Icon h={h} icon="search"/>
      <Input id="query" aria-label="搜索名称、芯片或分类" autoComplete="off" placeholder="搜索名称、芯片或分类"
        value={query} onChange={e=>update(e.currentTarget.value)}
        onKeyDown={e=>{if(e.key==="Enter"&&!e.nativeEvent.isComposing&&items.length)select(items[0])}}/>
    </div>
    <div id="found">{items.length?items.map(p=>
      <Button variant="ghost" key={p.key} title={nameOf(p)} className="op" onClick={()=>select(p)}>
        <Icon h={h} icon="chip"/><span>{nameOf(p)}</span><Icon h={h} icon="arrow"/>
      </Button>):<p>没有匹配项目</p>}</div>
  </>
}
function Storage({h,current}:{h:Dashboard,current:()=>boolean}) {
  const [busy,setBusy]=useState(false)
  async function transfer(key:string|null,previous=false) {
    if(busy)return
    setBusy(true)
    try {
      const message=await (previous&&key?h.host.recover110(key):h.host.archive103(key))
      if(message) {
        if(current())h.closeD()
        h.host.refresh()
        h.toast(message)
      }
    } catch {h.toast("操作未完成，请核对文件和访问权限。")}
    finally {if(current())setBusy(false)}
  }
  return <>
    <p>当前存档位置</p><p style={{overflowWrap:"anywhere"}}>{h.location103||"暂不可用"}</p>
    <p>仅限同一台电脑、同一 Windows 用户。备份包含项目资料和进度，不含服务密钥、全局偏好或外部文件。请勿公开分享。</p>
    <Button className="primary" disabled={busy} onClick={()=>transfer(null)}><Icon h={h} icon="folder"/>恢复为新项目</Button>
    <Button variant="ghost" disabled={busy} onClick={()=>h.diagnostics107()}><Icon h={h} icon="help"/>本地诊断</Button>
    {h.projects.length>0&&<><h3>选择要备份的项目</h3>
      <p>点项目名导出。每个项目只保留上一次保存的加密进度。恢复会新建副本，依赖当前库内的原始资料。</p>
      <div style={{maxHeight:"30vh",overflow:"auto"}}>
        {h.projects.map(p=><div key={p.key} className="archiveRow110">
          <Button variant="ghost" title={nameOf(p)} className="op" disabled={busy}
            onClick={()=>transfer(p.key)}><Icon h={h} icon="folder"/><span>{nameOf(p)}</span></Button>
          {p.previous110&&<Button variant="ghost" disabled={busy} aria-label={'恢复上一版 · '+nameOf(p)}
            onClick={()=>transfer(p.key,true)}><Icon h={h} icon="folder"/>恢复上一版</Button>}
        </div>)}
      </div></>}
  </>
}
async function practice(h:Dashboard,rev:"A"|"B") {
  const current=dialog(h,"错包核对 · 离线练习",<p id="demo103" role="status">正在核对模拟板 B 和程序包 {rev}…</p>)
  try {
    const r=await h.host.practice103(rev)
    if(!current())return
    const pass=r.status==="SCOPED_MATCH"
    if(r.file!=="MATCH"||(!pass&&r.status!=="SIGNAL_CONFLICT"))throw Error()
    dialog(h,"板 B × 程序包 "+rev+" · 模拟练习",<>
      <p>文件与清单相符。{pass?"两条信号与板图一致。":"程序包完整，但接线不匹配。"}</p>
      {r.lines.map((line,i)=><p key={i}><b>{line.signal}</b>　板图 GPIO {Number(line.diagram_gpio)}　程序 GPIO {Number(line.firmware_gpio)}　{line.status==="MATCH"?"一致":"不一致"}</p>)}
      <p>只核对 SDA 和 SCL，未连接设备，不代表整板已验证。</p>
      <Button className="primary" onClick={()=>h.example(pass?"A":"B")}><Icon h={h} icon="play"/>{pass?"再试错包":"换用程序包 B 复查"}</Button>
    </>)
  } catch {
    if(current())document.getElementById("demo103")!.textContent="未完成样例核对，请检查安装文件是否完整。"
  }
}
export function installHome108() {
  Object.assign(window,{home108:{
    draw(h:Dashboard) {
      paint("top",<Toolbar h={h}/>)
      paint("main",<Main key={h.page} h={h}/>)
      const filter=document.querySelector<HTMLInputElement>("#main input:not(#url)")
      if(filter&&filter.value!==h.filter)filter.value=h.filter
    },
    search(h:Dashboard) {
      dialog(h,"搜索项目",<Search h={h}/>)
      document.getElementById("query")?.focus()
    },
    create(h:Dashboard) {
      dialog(h,"新建复刻",<><p>粘贴立创开源硬件平台公开链接。资料先在本机预览。</p><LinkField h={h} id="newurl"/></>)
    },
    retry(h:Dashboard,url:string,msg:string) {
      const read=(plain:boolean)=>{h.closeD();h.host.analyze(url,plain)}
      dialog(h,"还没有读到完整原页",<>
        <p id="reason">{msg||"请检查链接，或重试。"}</p>
        <Button className="primary" id="plain" onClick={()=>read(true)}>改用公开文字</Button>
        <Button variant="ghost" id="again" onClick={()=>read(false)}>重新打开</Button>
      </>)
    },
    guide(h:Dashboard) {
      const sample="https://oshwhub.com/kakaka/3Plus"
      dialog(h,"第一次复刻",<>
        <p>粘贴作者链接，检查原页摘录后选择本机预习。切换工程时请核对主板版本。</p>
        <p>在「工程核对」导入 EDA 资料，进入采购或焊接后点击器件查看位置。预习不会代替你的验收。</p>
        <p>示例 <Button variant="ghost" className="tool" onClick={()=>{
          h.closeD();h.nav("home")
          const input=document.getElementById("url") as HTMLInputElement
          input.value=sample;input.setCustomValidity("");input.focus()
        }}>{sample}</Button></p>
        <Button className="primary" onClick={h.start}><Icon h={h} icon="plus"/>粘贴项目链接</Button>
      </>)
    },
    storage(h:Dashboard) {
      const current=dialog(h,"备份与恢复",<Storage h={h} current={()=>current()}/>)
    },
    async diagnostics(h:Dashboard,clear:boolean) {
      const current=dialog(h,"本地诊断",<>
        <pre id="diag107" style={{whiteSpace:"pre-wrap",font:"inherit"}} role="status">读取中…</pre>
        <Button variant="ghost" onClick={()=>h.diagnostics107(true)}><Icon h={h} icon="folder"/>清空统计</Button>
        <Button variant="ghost" onClick={h.storage103}><Icon h={h} icon="folder"/>返回备份与恢复</Button>
      </>)
      let text
      try {text=await h.host.diagnostics107(clear)}
      catch {text="暂时无法读取本地统计。"}
      if(current())document.getElementById("diag107")!.textContent=text
    },
    practice
  }})
}
