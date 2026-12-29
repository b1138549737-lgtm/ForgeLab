import { createRoot } from 'react-dom/client'
import { flushSync } from 'react-dom'
import { Button } from './button'
import { Input, NativeSelect } from './controls108'
import { fragment108 } from './fragment108'

type Action = () => void
type GuideHost = {
  home: Action
  advanced: Action
  ask: Action
  tool: (id: string) => void
  next: (index: number) => void
  confirmStep: Action
}
type Toolbar = {
  host: GuideHost
  logo: string
  dock: (open: boolean) => void
  mag: (factor: number) => void
  fitBoard: Action
  center: Action
  open3D66: Action
}
type Page = {
  k: number
  verified: number
  headline: string
  titles: string[]
  condition: string
  lock: string
  hint: string
  step: string
  host: GuideHost
  guard: Action
}
type Layers = {
  layer: number
  refs: string[]
  silk: boolean
  copper: boolean
  face: (n: number) => void
  search: Action
  setSilk: (value: boolean) => void
  setCopper: (value: boolean) => void
}

function Header({host, logo, dock}: Toolbar) {
  return <>
    <img src={logo} alt=""/>
    <Button variant="ghost" onClick={() => host.home()}>← 首页</Button>
    <b id="name"/>
    <NativeSelect id="boardSel" aria-label="切换当前板"/>
    <div className="grow"/>
    <div className="mode">
      <Button className="on" id="rep">复刻向导</Button>
      <Button variant="ghost" id="des" disabled title="后续开放">AI 设计 · 预留</Button>
    </div>
    <div className="grow"/>
    <small className="mut"/>
    <Button variant="ghost" onClick={() => host.advanced()}>项目资料</Button>
    <Button id="assistant108" className="blue" onClick={() => host.ask()}>✦ 助手</Button>
    <Button variant="ghost" id="helpBoard101" title="如何在本地打开 PCB"
      onClick={() => host.tool('local85')}>PCB 帮助</Button>
    <Button variant="ghost" id="pin" aria-controls="dock" aria-expanded={false}
      title="查看或收起工程板图" onClick={() => dock(document.getElementById('dock')!.hidden)}>查看 PCB</Button>
  </>
}

function BoardTitle({dock}: Toolbar) {
  return <>
    <strong>PCB</strong><small id="bname"/><span className="grow"/>
    <Button variant="ghost" aria-label="展开或还原板图" title="展开或还原"
      onClick={() => document.getElementById('dock')!.classList.toggle('expand')}>⛶</Button>
    <Button variant="ghost" aria-label="收起板图" onClick={() => dock(false)}>✕</Button>
  </>
}

function BoardTools({mag, fitBoard, center, open3D66}: Toolbar) {
  const tools = [
    ['缩小','M5 12h14',() => mag(1.3)],
    ['放大','M5 12h14M12 5v14',() => mag(.76)],
    ['显示全板','M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5',fitBoard],
    ['定位所选器件','M12 2v5m0 10v5M2 12h5m10 0h5M19 12a7 7 0 1 0-14 0 7 7 0 0 0 14 0M11 12h2',center]
  ] as const
  return <>
    {tools.map(([title,path,run]) =>
      <Button variant="ghost" key={title} title={title} aria-label={title} onClick={() => run()}>
        <svg aria-hidden viewBox="0 0 24 24"><path d={path}/></svg>
      </Button>)}
    <Button id="angle" variant="ghost" onClick={() => open3D66()}>
      <svg aria-hidden viewBox="0 0 24 24"><path d="M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5M12 12v10"/></svg>
      3D 装配
    </Button>
  </>
}

function LayerTools({layer, refs, silk, copper, face, search, setSilk, setCopper}: Layers) {
  return <>
    {['正面','背面'].map((label,i) =>
      <Button variant="ghost" key={label} aria-pressed={layer===i+1} className={layer===i+1?'on':''}
        onClick={() => face(i+1)}>{label}</Button>)}
    <Input id="ref66" list="refs66" placeholder="输入位号" maxLength={40} aria-label="搜索当前板位号"
      onKeyDown={e => {if (e.key==='Enter' && !e.nativeEvent.isComposing) search()}}/>
    <datalist id="refs66">{refs.map((ref,i) => <option value={ref} key={i}/>)}</datalist>
    <Button variant="ghost" onClick={() => search()}>查找</Button>
    <label><Input type="checkbox" role="switch" defaultChecked={silk} onChange={e => setSilk(e.currentTarget.checked)}/>丝印</label>
    <label><Input type="checkbox" role="switch" defaultChecked={copper} onChange={e => setCopper(e.currentTarget.checked)}/>铜层</label>
  </>
}

function Footer({k, verified, titles, host, lock, condition, guard}: Page) {
  const active = k===verified, preview = k>verified
  const label = ['去核对工程 →','已核对板件，去看打样 →','确认并继续 →','清单已核对，去看装配 →',
    '确认并继续 →','确认并继续 →','确认自查完成'][k]
  const status = preview ? '正在预习，确认进度仍停在第 '+(verified+1)+' 步。' : active ? lock : '本步已确认'
  return <div className="end">
    {active && k>=2 && <label className="gate88">
      <Input type="checkbox" id="check64" onChange={() => guard()}/><span>{condition}</span>
    </label>}
    <div className="mut" id="lock" role="status">{status}</div>
    {active && <Button variant="ghost" id="unlock101" className="jump" hidden>查看详细检查</Button>}
    {k>0 && <Button variant="ghost" onClick={() => host.next(k-1)}>← 上一步</Button>}
    <span className="grow"/>
    {k<6 && <Button variant="ghost" className={k<verified?'blue':''}
      onClick={() => host.next(k+1)}>{k>=verified?'预习 · ':'下一步 · '}{titles[k+1]}</Button>}
    {(preview || (!active && k===6)) && (verified<7
      ? <Button className="blue" onClick={() => host.next(verified)}>回到第 {verified+1} 步 · {titles[verified]}</Button>
      : <Button className="blue" onClick={() => host.home()}>回到首页</Button>)}
    {/* guard owns the disabled property, including changes made while typing. */}
    {active && <Button className="blue" id="advance" aria-describedby="lock"
      ref={el => {if(el) el.disabled=true}}
      onClick={e => {if(!e.currentTarget.disabled) host.confirmStep()}}>{label}</Button>}
  </div>
}

function Step(page: Page) {
  return <>
    <div className="kicker">第 {page.k+1} / 7 步　 ·　{page.titles[page.k]}<span className="grow"/>
      <span className="progress101">已确认 {page.verified} / 7</span>
    </div>
    <h1 id="headline101" tabIndex={-1}>{page.headline}</h1>
    {fragment108(page.hint)}
    {fragment108(page.step)}
    <Footer {...page}/>
  </>
}

function mount(target: Element, content: React.ReactNode) {
  const root = createRoot(target)
  flushSync(() => root.render(content))
}

// The PCB engine and step controllers move nodes after layout and install
// native handlers. A fresh boundary prevents reconciliation with moved nodes.
function replace(id: string, content: React.ReactNode) {
  const old = document.getElementById(id)!
  const fresh = old.cloneNode(false) as HTMLElement
  mount(fresh,content)
  old.replaceWith(fresh)
  if(id==='content'){
    const step=document.body.dataset.step
    if(step!==old.dataset.page108&&!document.body.classList.contains('still66')&&
       !matchMedia('(prefers-reduced-motion: reduce)').matches){
      const direction=Number(step)<Number(old.dataset.page108)?-1:1
      fresh.querySelector('.kicker')?.animate(
        [{opacity:.25,translate:(direction*16)+'px 0'},{opacity:1,translate:'0 0'}],
        {duration:300,easing:'cubic-bezier(.2,.8,.2,1)'})
      fresh.querySelector('.end')?.animate(
        [{opacity:.35,translate:'0 9px'},{opacity:1,translate:'0 0'}],
        {duration:260,easing:'ease-out'})
    }
    fresh.dataset.page108=step
  }
}

export function installGuide108() {
  Object.assign(window,{guide108:{
    setup:(tools:Toolbar) => {
      mount(document.querySelector('header')!,<Header {...tools}/>)
      mount(document.querySelector('#dock > .row')!,<BoardTitle {...tools}/>)
      mount(document.querySelector('#dock > .lens67')!,<BoardTools {...tools}/>)
    },
    paint:(page:Page) => replace('content',<Step {...page}/>),
    faces:(options:Layers) => replace('faces',<LayerTools {...options}/>),
    // These templates keep their native, already-bound event attributes.
    renderHtml:(target:Element,html:string) => {
      const holder = document.createElement('div')
      mount(holder,fragment108(html))
      target.replaceChildren(...holder.childNodes)
    }
  }})
}
