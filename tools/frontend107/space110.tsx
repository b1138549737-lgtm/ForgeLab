import { useState } from 'react'
import { Button } from './button'
import { Input, NativeSelect, Textarea } from './controls108'
import { mount110, unmount110 } from './mount110'
import { assemblyViews } from './spaceAssembly110'

// One live tree per interactive region. Uncontrolled form fields remain in the
// document, so existing price checks and CSV export can read native validity.
type Host = HTMLElement
type Check = (on: boolean) => void
type Action = () => void

function goals(host: Host, names: Set<string>, choices: Record<string, boolean>,
               modes: Map<string, HTMLInputElement>, change: Action) {
  function all(enabled: boolean) {
    modes.forEach((box, name) => {
      choices['f:' + name] = box.checked = enabled
    })
    change()
  }
  mount110(host, <>
    <strong>想实现哪些功能？</strong>
    {[...names].map(name => <label key={name}>
      <Input type="checkbox" style={{width: 'auto', height: 'auto', marginRight: 6}}
        defaultChecked={choices['f:' + name] !== false}
        ref={box => {if (box) modes.set(name, box); else modes.delete(name)}}
        onChange={e => {choices['f:' + name] = e.currentTarget.checked; change()}}/>
      {name}
    </label>)}
    {names.size ? <>
      <Button variant="ghost" onClick={() => all(false)}>仅基础</Button>
      <Button variant="ghost" onClick={() => all(true)}>全部功能</Button>
    </> : <span>未识别到可单独取舍的功能</span>}
  </>)
}

function filter(host: Host, filters: string[], refresh: Action) {
  mount110(host, <NativeSelect aria-label="筛选物料" onChange={refresh}>
    {filters.map(state => <option key={state}>{state}</option>)}
  </NativeSelect>)
  return host.querySelector('select')!
}

type PurchaseRefs = {
  choice: HTMLSelectElement
  need: HTMLInputElement
  have: HTMLInputElement
  info: HTMLDivElement
  out: HTMLElement
}

function buyLine(host: Host, name: string, statuses: string[], need: string | number,
                 have: string | number, fixed: boolean) {
  const fields = {} as PurchaseRefs
  const quantity = (key: 'need' | 'have', label: string, value: string | number) =>
    <label>{label}
      <Input ref={box => {if (box) fields[key] = box}} aria-label={name + label}
        type="number" min={0} max={999999} step={1} placeholder="待核"
        readOnly={key === 'need' && fixed} defaultValue={value}/>
    </label>
  mount110(host, <>
    <div ref={node => {if (node) fields.info = node}}/>
    <NativeSelect aria-label={name + ' 采购状态'} ref={box => {if (box) fields.choice = box}}>
      {statuses.map(status => <option key={status}>{status}</option>)}
    </NativeSelect>
    {quantity('need', '用量', need)}
    {quantity('have', '已有', have)}
    <b ref={node => {if (node) fields.out = node}}/>
  </>)
  return fields
}

function copyFallback(panel: Host, value: string, first = false) {
  const host = document.createElement('div')
  if (first) panel.prepend(host)
  else panel.append(host)
  mount110(host, <Textarea aria-label="手动复制备料清单" defaultValue={value}/>)
  host.querySelector('textarea')!.select()
}

function saveNotice(panel: Host, message: string, concurrent: boolean, save: (asCopy: boolean) => Promise<boolean>) {
  mount110(panel, <>
    <strong>进度尚未保存</strong><span>{message}</span>
    <Button variant="ghost" onClick={async e => {
      const target = e.currentTarget
      target.disabled = true
      try { await save(concurrent) } finally { target.disabled = false }
    }}>{concurrent ? '另存一份' : '重试保存'}</Button>
  </>)
}

type RecordRow = {key: string; title: string; url?: string; date: string; pos: number; verified: number}

function history(host: Host, items: RecordRow[], label: (row: RecordRow) => string,
                 route: string[][], open: (key: string) => void) {
  mount110(host, items.length ? items.map(row =>
    <Button variant="ghost" key={row.key} className="spaceRow" onClick={() => open(row.key)}>
      <strong>{row.title}</strong>
      <small>{label(row)} · {row.date} · 已确认 {row.verified}/7 · 上次停在 {route[row.pos][0]}</small>
      <small>{row.url || ''}</small>
    </Button>) : <p>粘贴项目链接并完成分析，工作台会在本机保存第一份快照。</p>)
}

type Module = {name: string; id: string; needs?: string}
type ModuleSuggestion = {tag: string; name: string; label: string; kind: 'option'|'base'|'variant'|'unknown'}

function modules(host: Host, options: Module[], ids: string[], change: (item: Module, on: boolean) => void) {
  mount110(host, options.map(o => <label key={o.id}>
    <Input type="checkbox" data-module={o.id} defaultChecked={ids.includes(o.id)}
      onChange={e => change(o, e.currentTarget.checked)}/>
    <span>{o.name}</span><small>{o.id}{o.needs && ' · 自动加选' + o.needs}</small>
  </label>))
}

function branch(host: Host, current: string, change: (value: string) => void) {
  mount110(host, <NativeSelect id="branch29" aria-label="改键软件" defaultValue={current}
      onChange={e => change(e.currentTarget.value)}>
    <option value="">选择改键软件</option><option value="via">VIA</option><option value="vial">Vial</option>
  </NativeSelect>)
}

function review(label: Host, text: string, checked: boolean, change: Check, disabled = false) {
  mount110(label, <><Input type="checkbox" style={{width:'auto'}} defaultChecked={checked} disabled={disabled}
    onChange={e => change(e.currentTarget.checked)}/>{text}</>)
}

function suggestions(host: Host, items: ModuleSuggestion[], chosen: ModuleSuggestion[], wanted: Set<string>,
                     change: (item: ModuleSuggestion, on: boolean) => void) {
  const titles = {option: '可选建议', base: '主板候选', variant: '版本候选', unknown: '用途待核'}
  mount110(host, items.map(item => {
    const checked = chosen.includes(item)
    const dependency = checked && !wanted.has(item.tag)
    return <label key={item.tag}>
      <Input type="checkbox" data-tag={item.tag} defaultChecked={checked} disabled={dependency}
        onChange={e => change(item, e.currentTarget.checked)}/>
      <span>{item.label}</span>
      <small>{item.tag} {item.name} · {dependency ? '依赖加入' : titles[item.kind]}</small>
    </label>
  }))
}

function boardCount(label: Host, name: string, count: number, change: Action) {
  mount110(label, <>{name}　装配块数 <Input type="number" min={1} max={50} defaultValue={count}
    style={{width:68}} onInput={change}/></>)
  return label.querySelector('input')!
}

function resume(dialog: HTMLDialogElement, row: RecordRow, label: string, count: number) {
  const options = [['resume', label], ['fit','查看装配反馈'], ['fresh','重新读取图文与附件'], ['cancel','取消']]
  mount110(dialog, <>
    <h3>{row.title}</h3>
    <p>已保存 · {row.date}。继续会保留工程、笔记和进度。重新读取会另建项目。</p>
    {options.map(([value, text]) => <Button key={value} variant={value === 'resume' ? 'default' : 'ghost'}
      onClick={() => dialog.close(value)} style={value === 'resume' ?
        {display:'block', width:'100%', background:'#3656e9', color:'white', borderRadius:10, padding:13, margin:'18px 0 10px'} :
        {fontSize:13, padding:9, background:'transparent'}}>{text}</Button>)}
    {count > 1 && <Button variant="ghost" onClick={() => dialog.close('list')}>选择其他记录（共 {count} 份）</Button>}
  </>)
}

function preview(dialog: HTMLDialogElement, prompt: string) {
  mount110(dialog, <>
    <h3>发送到 DeepSeek 官方 Flash · 按量计费</h3>
    <p>下方是完整提示。不会发送个人备注、辅料文件或图片。</p>
    <Textarea aria-label="待发送的完整提示" readOnly defaultValue={prompt} style={{height:'38vh'}}/>
    <Button variant="ghost" onClick={() => dialog.close()}>取消</Button>
    <Button variant="ghost" onClick={() => dialog.close('send')}>确认发送</Button>
  </>)
}

function previewPhoto(dialog: HTMLDialogElement, source: string) {
  mount110(dialog, <>
    <h3>只发送这张照片、类型和位号给 OpenCode Go</h3>
    <img alt="待发送的照片" src={source} style={{maxWidth:'70vw', maxHeight:'50vh', display:'block'}}/>
    <p>请先遮住人脸、订单、地址和序列号。</p>
    <Button variant="ghost" onClick={() => dialog.close('cancel')}>取消</Button>
    <Button variant="ghost" onClick={() => dialog.close('yes')}>确认发送给 OpenCode Go（DeepSeek）</Button>
  </>)
}

type FocusStep = {title?: string;action?: unknown; check?: unknown; missing?: unknown; source?: unknown}

function focus(host: Host, title: string, steps: FocusStep[], index: number, verified: number, busy: boolean,
               text: (v: unknown) => string, emit: (action: 'detail'|'next'|'resume') => void) {
  const len = steps.length, cur = steps[index]
  const phase = (i: number) => i === index ? ' f39-cur' : i < verified ? ' f39-ok' : ''
  mount110(host, <section className="f39" lang="zh-CN">
    <header className="f39-hd">
      <h2 className="f39-title">{title || '未命名项目'}</h2>
      <span className={'f39-chip' + (len && verified >= len ? ' f39-done' : '')}>已完成 {verified}/{len}</span>
    </header>
    <div className="f39-bar" role="progressbar" aria-label="七步进度" aria-valuemin={0} aria-valuemax={len}
         aria-valuenow={verified} style={len === 7 ? undefined : {gridTemplateColumns:'repeat(' + Math.max(len, 1) + ',1fr)'}}>
      {steps.map((step,i) => <div key={i} className={'f39-seg'+phase(i)} title={(i+1)+'. '+(step?.title || '')}/>)}
    </div>
    {len > 0 && <ol className="f39-steps">{steps.map((step,i) =>
      <li key={i} className={'f39-step'+phase(i)}>{i+1}. {step?.title || '未命名'}</li>)}</ol>}
    {cur ? <>
      <h3 className="f39-task">当前任务 · {cur.title || '未命名步骤'}</h3>
      <div className="f39-grid">
        {([['怎么做',cur.action],['验收标准',cur.check],['缺口',cur.missing],['依据',cur.source]] as const)
          .map(([label,value]) => <div className={'f39-box'+(label === '缺口' ? ' f39-miss' : '')} key={label}>
            <div className="f39-lb">{label}</div><div className="f39-val">{text(value)}</div>
          </div>)}
      </div>
    </> : <h3 className="f39-task">暂无引导步骤</h3>}
    <footer className="f39-ft">
      <Button type="button" disabled={busy} className="f39-btn f39-pri"
        onClick={() => emit('detail')}>{busy ? '正在展开…' : '展开详细操作'}</Button>
      {index < len - 1 && <Button type="button" variant="ghost" disabled={busy}
        className="f39-btn f39-sec" onClick={() => emit('next')}>{index < verified ? '下一步' : '预习下一步'}</Button>}
      {index !== verified && <Button type="button" variant="ghost" disabled={busy}
        className="f39-btn f39-sec" onClick={() => emit('resume')}>回到待办</Button>}
      {busy && <span className="f39-busy" aria-live="polite">处理中，请稍候…</span>}
    </footer>
  </section>)
}

type TableProps = {heads: string[]; rows: string[][]}

function PurchaseTable({heads,rows}: TableProps) {
  const [query,setQuery] = useState('')
  const q = query.trim().toLowerCase()
  const matches = q ? rows.filter(row => row.some(field => field.toLowerCase().includes(q))) : rows
  return <div className="t40">
    <Input className="t40-in" type="search" placeholder="搜索名称 / 编号 / 封装 / 位号" aria-label="搜索采购清单"
      value={query} onChange={e => setQuery(e.currentTarget.value)}/>
    <div className="t40-meta">
      <span>{q && '匹配 ' + matches.length + ' / '}共 {rows.length} 项</span><span>显示 {matches.length} 项</span>
    </div>
    <div className="t40-wrap">
      <table>
        <thead><tr>{heads.map((h,i) => <th key={h} className={i===3?'num':undefined}>{h}</th>)}</tr></thead>
        <tbody>{matches.length ? matches.map((row,i) => <tr key={i}>
          {row.map((v,j) => <td key={j} className={j===3?'num':undefined}>{v}</td>)}
        </tr>) : <tr><td colSpan={5} className="empty">{q?'没有匹配项':'暂无采购项'}</td></tr>}</tbody>
      </table>
    </div>
  </div>
}

function table(host: Host, heads: string[], rows: string[][]) {
  unmount110(host)
  mount110(host, <PurchaseTable heads={heads} rows={rows}/>)
}

export function installSpace110() {
  Object.assign(window, {space110:{
    goals, filter, buyLine, copyFallback, saveNotice, history, modules, branch, review, suggestions, boardCount,
    resume, preview, previewPhoto, focus, table, unmount110, ...assemblyViews
  }})
}
