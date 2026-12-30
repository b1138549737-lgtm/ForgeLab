import {installFrames110} from './frames110'
import {installLamp110} from './lamp110'
import {installPcb110} from './pcb110'
import {installStages110} from './stages110'
import {installAssistant110} from './assistant110'
import {installChecklist110} from './checklist110'
import {installCommands110} from './commands110'
import {installMaps110} from './maps110'
import {installSpace110} from './space110'
import {installSupply110} from './supply110'
import {installWalk110} from './walk110'
import {installShell108} from './shell108'
import {installHome108} from './home108'
import {installGuide108} from './guide108'
import {createRoot, type Root} from "react-dom/client"
import {flushSync} from "react-dom"
import {Plus, House, Folder, Star, ArchiveRestore, CircleHelp, Settings, LayoutGrid, List, PanelsTopLeft, PanelLeftOpen} from "lucide-react"
import {Button} from "./button"

type Project = {unreadable?:boolean, id:number, name:string, tag:string, time:string, c:string, bg:string,
  done:boolean[], step:number, star:boolean}
type Page = 'home'|'all'|'fav'|'detail'
type Home = {page:Page, id:number, projects:Project[], version:string, nav:(p:Page)=>void,
  start:()=>void, openP:(id:number)=>void, storage103:()=>void, guide:()=>void, settings:()=>void}
type Library = Home & {layout:number, filter:string, covers:string[], stage:string[],
  libraryError103:string, refresh:()=>void, setLayout:(list:boolean)=>void}
type Guide = {m:{pos:number, verified:number, cover:string, star:boolean}, mini:boolean,
  titles:string[], icons:string[], fold:()=>void, next:(i:number)=>void, favorite:()=>void}

const roots = new WeakMap<Element,Root>()
function render(id:string, view:React.ReactNode) {
  const el = document.getElementById(id)!
  let root = roots.get(el)
  if(!root){root=createRoot(el);roots.set(el,root)}
  flushSync(()=>root.render(view))
}
// The old view model escapes three HTML entities. React escapes text itself.
const plain=(s:string)=>s.replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&amp;','&')

function Sidebar(h:Home){
  const links = [['home','工作台',House],['all','我的项目',Folder],['fav','已收藏',Star]] as const
  const tools = [['备份与恢复',ArchiveRestore,h.storage103],['使用指南',CircleHelp,h.guide],['偏好设置',Settings,h.settings]] as const
  return <>
    <div className="brand"><PanelsTopLeft/><span>ForgeLab</span></div>
    <Button title="新建复刻" aria-label="新建复刻" className="create" onClick={()=>h.start()}><Plus/><span>新建复刻</span></Button>
    {links.map(([page,label,Icon])=><Button key={page} variant="ghost" title={label} aria-label={label}
      aria-current={h.page===page?'page':undefined} className={h.page===page?'sel':''}
      onClick={()=>h.nav(page)}><Icon/><span>{label}</span></Button>)}
    <hr/><div className="cap">最近打开</div>
    {h.projects.slice(0,5).map(p=><Button variant="ghost" key={p.id} title={plain(p.name)}
      className={'pin '+(h.page==='detail'&&p.id===h.id?'sel':'')} onClick={()=>h.openP(p.id)}>
      <i className="dot" style={{background:p.c}}/><span>{plain(p.name)}</span></Button>)}
    <div className="grow"/>
    {tools.map(([label,Icon,run])=><Button variant="ghost" key={label} title={label} aria-label={label}
      onClick={()=>run()}><Icon/><span>{label}</span></Button>)}
    <div className="profile row"><div className="avatar">FL</div><div><b>本地工作区</b><br/><small>{h.version}</small></div></div>
  </>
}
function Cards(h:Library){
  if(h.libraryError103)return <div className="empty101" role="alert">项目列表读取失败，原存档未删除。<Button onClick={()=>h.refresh()}>重试</Button></div>
  const query=h.filter.trim().toLowerCase(), fav=h.page==='fav'
  const items=h.projects.filter(p=>(!fav||p.star)&&(plain(p.name)+p.tag).toLowerCase().includes(query))
  if(!items.length)return <div className="empty101" role="status"><Folder/><div>
    <b>{query?'没有匹配的项目':fav?'还没有收藏的项目':'还没有复刻记录'}</b>
    <span>{query?'试试其他关键词，或清空搜索查看原列表。':fav?'在向导里点「收藏项目」，以后从这里快速打开。':'第一次进入向导后，进度就会自动保存在这台电脑上。'}</span></div>
    <Button onClick={()=>query?h.nav(h.page):fav?h.nav('all'):h.page==='home'?document.getElementById('url')?.focus():h.start()}>
      {query?'清空搜索':fav?'我的项目':'粘贴链接'}</Button></div>
  return items.map(p=>{
    const n=p.done.filter(Boolean).length,name=plain(p.name)
    return <Button variant="ghost" key={p.id} className="card" onClick={()=>h.openP(p.id)}>
       {p.unreadable?<div className="meta"><h3>{name}</h3><small>尝试打开原存档</small></div>:<>
      <div className="cover" style={{background:'linear-gradient(135deg,'+p.bg+')'}}>
        {h.covers[p.id]?<img loading="lazy" src={h.covers[p.id]} alt="作者项目封面"/>:<strong>{name.slice(0,12)}</strong>}
        <b className="tag">{p.tag}</b></div>
      <div className="meta"><h3>{name}</h3><small>{plain(p.time)}　·　{n===7?'已完成自查':'当前步骤 · '+h.stage[p.step]}</small>
        <div className="row"><b>步骤自查</b><span>{n} / 7</span></div>
        <div className="track"><i style={{background:p.c,width:n/7*100+'%'}}/></div></div></>}
    </Button>
  })
}
function Steps({m,mini,titles,icons,fold,next,favorite}:Guide){
  const n=m.verified, prompt=mini?'展开步骤':'收起步骤',star=m.star?'取消收藏':'收藏项目'
  return <>
    {!mini&&m.cover&&<img alt="" src={m.cover}/>}
    <Button variant="ghost" id="fold101" onClick={()=>fold()} aria-expanded={!mini} aria-label={prompt} title={prompt}>
      {mini?<PanelLeftOpen/>:<>复刻进度<i className="grow"/>‹</>}</Button>
    {!mini&&<div className="progress" id="prog">已确认　{n} / 7<div className="bar" aria-hidden>
      {titles.map((s,j)=><i key={s} className={j<n?'past':j===m.pos?'now':''}/>)}</div></div>}
    {titles.map((s,i)=>{
      const label='第 '+(i+1)+' 步 '+s+(i<n?' · 已确认':i>n?' · 可预习':' · 待确认')
      return <Button variant="ghost" key={s} id={'step101-'+i} title={label} aria-label={label}
        aria-current={i===m.pos?'step':undefined} onClick={()=>next(i)}
        className={'line '+(i===m.pos?'on ':'')+(i<n?'checked ':'')+(i===6?'last':'')}>
        {mini?<svg aria-hidden viewBox="0 0 24 24" stroke="currentColor" fill="none" strokeWidth="1.7"><path d={icons[i]}/></svg>:
          <><span>{i<n?'✓':'0'+(i+1)}</span>{s}</>}
      </Button>
    })}
    <Button variant="ghost" id="star101" onClick={()=>favorite()} title={star} aria-label={star} aria-pressed={!!m.star}>
      <Star fill={m.star?'currentColor':'none'}/>{mini?'':m.star?' 已收藏':' 收藏项目'}</Button>
  </>
}
installFrames110()
installLamp110()
installPcb110()
installStages110()
installAssistant110()
installChecklist110()
installCommands110()
installMaps110()
installSpace110()
installSupply110()
installWalk110()
installShell108()
installHome108()
installGuide108()
Object.assign(window,{views107:{
  home:(h:Home)=>render('rail',<Sidebar {...h}/>),
  cards:(h:Library)=>{
    render('layout',<>{[LayoutGrid,List].map((Icon,i)=>{
      const label=i?'列表视图':'卡片视图'
      return <Button key={i} variant="ghost" size="icon-sm" aria-label={label} title={label}
        className={i===h.layout?'sel':''} aria-pressed={i===h.layout} onClick={()=>h.setLayout(!!i)}><Icon/></Button>
    })}</>)
    render('cards',<Cards {...h}/>)
  },
  guide:(g:Guide)=>render('rail',<Steps {...g}/>)
}})
