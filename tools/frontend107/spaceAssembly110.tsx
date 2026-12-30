import { useEffect, useRef, useState } from 'react'
import { Button } from './button'
import { Input, NativeSelect } from './controls108'
import { mount110, unmount110 } from './mount110'

type Host = HTMLElement
type Part = {name: string; color: string}
type Step = {title?: string; text?: string}
type Jump = (index: number) => void

// Geometry, measurement limits and evidence checks remain in project_space.
// These views take a model and event callbacks, and leave the canvas intact.
function modelPicker(host: Host, models: Part[]) {
  mount110(host, <NativeSelect aria-label="结构零件">
    {models.map((m,i) => <option key={i} value={i}>{m.name}</option>)}
  </NativeSelect>)
  return host.querySelector('select')!
}

function inspectParts(actions: Host, chips: Host, models: Part[], current: number, seen: Set<number>, go: Jump) {
  mount110(actions, <>
    <Button variant="ghost" disabled={current <= 0} onClick={() => go(current - 1)}>上一件</Button>
    <Button variant="ghost" disabled={current >= models.length - 1} onClick={() => go(current + 1)}>下一件</Button>
  </>)
  mount110(chips, models.map((p,i) => {
    const active = current === i
    return <Button key={i} variant={active ? 'default' : 'ghost'} className={active ? 'primary' : undefined}
      aria-current={active ? 'step' : undefined}
      style={active ? {border:'2px solid #d99a2b',boxShadow:'0 0 0 2px #d99a2b33',fontWeight:700} :
        !seen.has(i) ? {opacity:.75} : undefined}
      onClick={() => go(i)}>{seen.has(i) ? '✓ ' : '○ '}{p.name}{active && ' · 当前'}</Button>
  }))
}

type CalcSection = {step: string; title: string; hint: string; fields: string[]}
type ChoiceField = {
  label: string; placeholder: string; title?: string
  options: (string | {label: string; value: string})[]
}
type NumberField = {
  label: string; unit?: string; placeholder?: string; integer?: boolean; positive?: boolean; min?: number
}

function calculator(host: Host, ns: string, sections: CalcSection[], options: Record<string,ChoiceField>,
                    numbers: Record<string,NumberField>, fields: Record<string,HTMLInputElement|HTMLSelectElement>) {
  mount110(host, <>
    {sections.map(sec => <section key={sec.step} className="c34-section">
      <div className="c34-sec-head">
        <span className="c34-step">{sec.step}</span>
        <div><h2 className="c34-sec-title">{sec.title}</h2><p className="c34-sec-hint">{sec.hint}</p></div>
      </div>
      <div className="c34-grid">
        {sec.fields.map(name => {
          const id = ns + '-' + name, choice = options[name], num = numbers[name]
          const bind = (box: HTMLSelectElement | HTMLInputElement | null) => {if (box) fields[name] = box}
          return <div className="c34-field" key={name}>
            <label className="c34-label" htmlFor={id}>
              {choice?.label ?? num.label}{num?.unit && <span className="c34-unit">{num.unit}</span>}
            </label>
            {choice ?
              <NativeSelect className="c34-control c34-select" id={id} name={name} ref={bind} title={choice.title}>
                <option value="">{choice.placeholder}</option>
                {choice.options.map(o => {
                  const value = typeof o === 'string' ? o : o.value
                  return <option key={value} value={value}>{typeof o === 'string' ? o : o.label}</option>
                })}
              </NativeSelect> :
              <Input className="c34-control" type="number" id={id} name={name} ref={bind}
                inputMode="decimal" autoComplete="off" placeholder={num.placeholder ?? ''}
                step={num.integer ? '1' : 'any'} min={num.positive ? 0 : num.min}/>}
          </div>
        })}
      </div>
    </section>)}
    <div className="c34-results-head">
      <span className="c34-results-title">实时试算结果</span>
      <Button type="button" variant="ghost" className="c34-reset">清空重填</Button>
    </div>
  </>)
  return host.querySelector('.c34-reset')!
}

function assembly(partsHost: Host, controls: Host, parts: Part[], current: number, exploded: boolean,
                  go: Jump, toggle: () => void) {
  mount110(partsHost, parts.map((part,i) => {
    const active = i === current, done = i < current
    return <Button key={i} type="button" variant="ghost" aria-current={active ? 'step' : undefined}
      className={'fl35-part' + (active ? ' is-active' : done ? ' is-done' : '')} onClick={() => go(i)}>
      <span className="fl35-dot" style={{background:part.color,color:part.color}}/>
      <span className="fl35-partName">{String(i + 1).padStart(2, '0')} · {part.name}</span>
      <span className="fl35-partState">{active ? '当前' : done ? '已完成' : '待开始'}</span>
    </Button>
  }))
  mount110(controls, <>
    <Button type="button" className="fl35-btn" variant="ghost" disabled={current === 0}
      onClick={() => go(current - 1)}>‹ 上一件</Button>
    <Button type="button" className="fl35-btn is-primary" disabled={current === parts.length - 1}
      onClick={() => go(current + 1)}>下一件 ›</Button>
    <Button type="button" className="fl35-btn" variant="ghost" onClick={() => go(0)}>↻ 重播</Button>
    <Button type="button" className={'fl35-btn' + (exploded ? ' is-on' : '')}
      variant="ghost" aria-pressed={exploded} onClick={toggle}>{exploded ? '退出爆炸图' : '爆炸图'}</Button>
  </>)
}

type Pose = {t: {angle: number}; point?: number[]; under?: number[]}
function poses(host: Host, entries: Pose[], change: (pose: Pose) => void) {
  mount110(host, entries.map(p =>
    <Button variant="ghost" key={p.t.angle} onClick={() => change(p)}>
      {p.t.angle}° · {p.point || p.under ? '穿插' : '待核'}
    </Button>))
}

function directions(host: Host, degrees: number[], choose: Jump) {
  mount110(host, <>
    <b>核对方向</b>
    {degrees.map(angle => <Button type="button" variant="ghost" className="g36-dir" data-angle={angle}
       key={angle} onClick={() => choose(angle)}>{angle}°</Button>)}
  </>)
  return [...host.querySelectorAll('button')]
}

function stepNav(host: Host) {
  mount110(host, <>
    <Button type="button" variant="ghost" className="g36-btn">← 上一步</Button>
    <Button type="button" className="g36-btn next">下一步 →</Button>
  </>)
  return host.querySelectorAll('button')
}

type Hit = {ref?: string; point?: number[]}
function conflictList(host: Host, hits: Hit[], label: (ref: string) => string,
                      select: (hit: Hit, button: HTMLButtonElement) => void) {
  mount110(host, hits.length ? hits.map((hit,i) => {
    const ref = String(hit?.ref ?? '—')
    return <Button className="g36-hit" variant="ghost" type="button" key={i}
      onClick={e => select(hit,e.currentTarget)}>
      <span className="g36-hit-ref">{ref}</span>
      <span className="g36-hit-label">{label(ref) || '未匹配到元件'}</span>
      <span className="g36-hit-ico">◎</span>
    </Button>
  }) : <div className="g36-empty">当前方向未发现穿插冲突</div>)
  if (hits.length) select(hits[0],host.querySelector('button')!)
}

function height(host: Host, name: string) {
  mount110(host, <>
    <span className="lab">实测高度 / mm</span>
    <Input type="number" step="any" min={0} inputMode="decimal" placeholder="填入实测 mm"
      aria-label={name + ' 实测高度 mm'}/>
  </>)
  return host.querySelector('input')!
}

function Checklist({steps,text}: {steps: Step[]; text: (value: unknown,fallback: string) => string}) {
  const [done, setDone] = useState(new Set<number>())
  return <>
    <div className="head"><h3>分步说明</h3>
      <span className="tag">已勾选 {done.size} / {steps.length} · 仅本次预览</span>
    </div>
    <ol className="steps">
      {steps.length ? steps.map((step,i) =>
        <li key={i} className={'step' + (done.has(i) ? ' done' : '')}>
          <label>
            <Input type="checkbox" checked={done.has(i)} onChange={e => {
              const next = new Set(done)
              if (e.currentTarget.checked) next.add(i)
              else next.delete(i)
              setDone(next)
            }}/>
            <span className="num">{String(i+1).padStart(2,'0')}</span>
            <div><div className="stitle">{text(step?.title,'步骤 ' + (i+1))}</div>
              <div className="stext">{text(step?.text,'')}</div></div>
          </label>
        </li>) : <li className="empty">暂无分步说明。</li>}
    </ol>
  </>
}

function checklist(host: Host, steps: Step[], text: (value: unknown,fallback: string) => string) {
  mount110(host, <Checklist steps={steps} text={text}/>)
}

type Fit = 'unknown' | 'blocked' | 'clear'
type Kind = 'part' | 'trial'
type Observation = {
  observation?: string
  signal?: 'blocked'|'clear'|'unclear'|''
}
type FeedbackState = {
  measurements: Record<'H2'|'H3', number | null>
  generic?: boolean
  fit: Fit
  photos: (Observation & {kind: Kind; ref: string})[]
}
type FeedbackProps = {
  state: FeedbackState
  save?: (next: FeedbackState) => void
  ask: (kind: Kind, ref: string) => Promise<Observation|undefined>
  grade: (next: FeedbackState) => {level?: string; reasons?: string[]; steps?: string[]}
}

function Feedback({state,save,ask,grade}: FeedbackProps) {
  const [busy,setBusy] = useState(false)
  const [value,setValue] = useState(state)
  const [resetId,setResetId] = useState(0)
  const source = useRef<HTMLSelectElement>(null), name = useRef<HTMLInputElement>(null)
  const serial = useRef(0)
  useEffect(() => () => {serial.current++},[])
  function commit() {
    save?.(state)
    setValue({...state})
  }
  function reset() {
    serial.current++
    setBusy(false)
    setResetId(n => n + 1)
    state.measurements.H2 = state.measurements.H3 = null
    state.fit = 'unknown'
    state.photos.length = 0
    commit()
  }
  async function add() {
    if (busy) return
    const kind = source.current!.value === 'trial' ? 'trial' : 'part'
    const ref = name.current!.value.trim()
    const token = ++serial.current
    setBusy(true)
    const rec = await Promise.resolve().then(() => ask(kind,ref)).catch(() => undefined)
    if (token !== serial.current || !name.current?.isConnected) return
    setBusy(false)
    if (!rec) return
    state.photos.push({kind,ref,observation:rec.observation ?? '',signal:rec.signal ?? ''})
    commit()
  }
  const advice = grade(value)
  const fitChoices = [['unknown','未知'],['blocked','受阻'],['clear','局部对齐']] as const
  const signals = {blocked:'疑似受阻',clear:'局部对齐',unclear:'待补拍'}
  return <div className="fb38-root">
    <div className="fb38-row">
      <span className="fb38-title">快速反馈</span>
      <Button variant="ghost" type="button" className="fb38-reset" title="清空并恢复默认" onClick={reset}>清空</Button>
    </div>
    <div key={'measure'+resetId} className="fb38-row" hidden={!!value.generic}
      style={value.generic ? {display:'none'} : undefined}>
      <span className="fb38-title">测量</span>
      {(['H2','H3'] as const).map(key => <label className="fb38-row" key={key}>
        {key}<Input aria-label={key+'（mm）'} type="number" step="any" placeholder="mm" className="fb38-num"
          defaultValue={value.measurements[key] ?? ''} onInput={e => {
            const n=e.currentTarget.valueAsNumber
            state.measurements[key] = Number.isFinite(n) ? n : null
            commit()
          }}/><span className="fb38-muted">mm</span>
      </label>)}
    </div>
    <div className="fb38-row">
      <span className="fb38-title">试装</span>
      {fitChoices.map(([code,label]) => <Button key={code} variant="ghost" type="button"
        data-fit={code} className={code === value.fit ? 'fb38-on' : ''} aria-pressed={code === value.fit}
        onClick={() => {if (code !== state.fit) {state.fit = code; commit()}}}>{label}</Button>)}
    </div>
    <div key={'photo'+resetId} className="fb38-row">
      <span className="fb38-title">照片</span>
      <NativeSelect aria-label="照片类型" ref={source}>
        <option value="part">零件</option><option value="trial">试装</option>
      </NativeSelect>
      <Input className="fb38-ref" ref={name} aria-label="位号" placeholder="位号"/>
      <Button type="button" variant="ghost" disabled={busy} onClick={add}>分析照片</Button>
    </div>
    <ul className="fb38-list">
      {value.photos.map((p,i) => <li key={i} className="fb38-item">
        <span>{p.kind === 'trial' ? '试装' : '零件'} {p.ref == null || p.ref === '' ? '—' : String(p.ref)}
          {p.signal && ' [' + signals[p.signal] + ']'}：{String(p.observation ?? '')}</span>
        <Button type="button" variant="ghost" data-index={i}
          onClick={() => {state.photos.splice(i,1); commit()}}>移除</Button>
      </li>)}
    </ul>
    <div hidden={value.photos.length > 0} className="fb38-muted">暂无观察记录</div>
    <div className="fb38-panel">
      <div className="fb38-row">
        <span className="fb38-cap">分级</span><span className="fb38-badge">{advice.level ?? '—'}</span>
      </div>
      <div className="fb38-cap">理由</div>
      <ul className="fb38-reasons">{advice.reasons?.map((reason,i) => <li key={i}>{reason}</li>)}</ul>
      <div className="fb38-cap">修订后下一步</div>
      <ol className="fb38-steps">{advice.steps?.map((step,i) => <li key={i}>{step}</li>)}</ol>
    </div>
  </div>
}

function feedback(host: Host, state: FeedbackState, save: FeedbackProps['save'],
                  ask: FeedbackProps['ask'], grade: FeedbackProps['grade']) {
  unmount110(host)
  mount110(host, <Feedback state={state} save={save} ask={ask} grade={grade}/>)
}

export const assemblyViews = {
  modelPicker, inspectParts, calculator, assembly, poses, directions, stepNav, conflictList,
  height, checklist, feedback
}
