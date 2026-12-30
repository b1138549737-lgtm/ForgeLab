import { useLayoutEffect, useRef, useState, type MouseEvent } from 'react'
import { createPortal } from 'react-dom'
import { Button } from './button'
import { Input, NativeSelect, Textarea } from './controls108'
import { mount110, unmount110 } from './mount110'

type Point = { ref: string; side: string; bom: string }
type Pick = (p: Point) => void
type Action = () => void

function placements(host: Element, ids: number[], points: Point[], active: number,
  checked: (i: number) => boolean, select: (i: number) => void) {
  mount110(host, ids.map(i => <Button key={i} variant="ghost" className={i === active ? 'on' : ''}
    aria-pressed={i === active} onClick={() => select(i)}>{checked(i) ? '✓ ' : ''}{points[i].ref}</Button>))
}

function index(host: Element, points: Point[], active: Point, checked: (p: Point) => boolean, select: Pick) {
  mount110(host, points.map((p, i) => <Button key={p.ref + '-' + i} variant="ghost"
    aria-pressed={p === active} className={p === active ? 'sel' : ''} title={p.bom}
    onClick={() => select(p)}>{checked(p) ? '✓ ' : ''}{p.ref}</Button>))
}

function group(host: Element, name: string, points: Point[], note: string, select: Pick, clear: Action, back: Action) {
  mount110(host, <>
    <strong>AI 推测 · {name}　点击位号切换板面　</strong>
    {points.map((p, i) => <Button key={i} variant="ghost" onClick={() => select(p)}>
      {p.ref} · {p.side === 'T' ? '正' : '背'}
    </Button>)}
    <Button variant="ghost" onClick={clear}>清除分组</Button>
    <Button variant="ghost" onClick={back}>返回功能讲解</Button>
    <p>{note}</p>
  </>)
}

type Line = { refs: string[]; spec?: string; model?: string; code?: string; pkg?: string; qty: number }
type BillBoard = { name: string; lines: Line[]; points: Point[] }
type Jump = (i: number, ref: string) => void
type CounterProps = { label: string; min: number; value: number; commit: (n: number) => void }
function Counter({label, min, value, commit}: CounterProps) {
  // Like the original number field, commit only on a native change (blur/Enter).
  // This allows clearing the field while typing a two-digit replacement.
  return <><span>{label}</span><Input type="number" aria-label={label} min={min} max={99}
    style={{width: 78}} defaultValue={value} ref={node => {
      if (!node) return
      const update = () => {
        const n = Math.max(min, Math.min(99, Math.floor(+node.value || 0)))
        node.value = String(n)
        commit(n)
      }
      node.addEventListener('change', update)
      return () => node.removeEventListener('change', update)
    }}/></>
}

type BillProps = {
  rows: Element; total: Element; boards: BillBoard[]; initial: number[]; skips: Set<string>
  board: number; part: string; jump: Jump
}
function Bill({rows, total, boards, initial, skips, board, part, jump}: BillProps) {
  const [machines, setMachines] = useState(1)
  const [qty, setQty] = useState(initial)
  const [, refresh] = useState(0)
  let included = 0, held = 0
  const lines = boards.map((b, i) => {
    const placed = new Set(b.points.map(p => p.ref))
    return b.lines.map((line, j) => {
      const id = i + '-' + j
      const pending = skips.has(id)
      const batch = line.qty * qty[i] * machines
      if (pending) held += batch
      else included += batch
      return <tr key={id} data-id={i} className={board === i && line.refs.includes(part) ? 'active' : ''}>
        <td><small>{b.name} </small>{line.refs.map((ref, k) =>
          <Button key={k} variant="ghost" disabled={!placed.has(ref)} onClick={() => jump(i, ref)}>{ref}</Button>)}</td>
        <td>{[line.spec, line.model, line.code].filter(Boolean).join(' · ')}</td>
        <td>{line.pkg || '—'}</td><td>{line.qty}</td><td>{batch}</td>
        <td><Input type="checkbox" style={{width: 'auto'}} checked={pending}
          aria-label={b.name + ' ' + line.refs.join('、') + ' 待定或选装'} onChange={e => {
            if (e.currentTarget.checked) skips.add(id)
            else skips.delete(id)
            refresh(n => n + 1)
          }}/></td>
      </tr>
    })
  })
  return <>
    <Counter label="整机台数" min={1} value={machines} commit={setMachines}/>
    {boards.map((b,i) => <Counter key={i} label={b.name} min={0} value={qty[i]}
      commit={n => setQty(current => current.map((v,j) => i === j ? n : v))}/>)}
    {createPortal(lines, rows)}
    {createPortal(<>按物料行计算 {included} 个 · 另有 {held} 个待确认。未含损耗、外壳、线材和表外配件。各板独立列出，不能据此直接下单。</>, total)}
  </>
}

function bill(host: Element, rows: Element, total: Element, boards: BillBoard[],
  initial: number[], skips: Set<string>, board: number, part: string, jump: Jump, revision: number) {
  mount110(host, <Bill key={revision} {...{rows, total, boards, initial, skips, board, part, jump}}/>)
}

type Workspace = {
  label: string; note: string; reading: boolean; reviewing: boolean; read: Action; ask?: Action
}
function workspace(host: Element, {label, note, reading, reviewing, read, ask}: Workspace) {
  mount110(host, <>
    <Button variant="ghost" disabled={reading} onClick={read}>{label}</Button>
    <small role="status">{note}</small>
    <div className="board52"/>
    {ask && <Button variant="ghost" className="again52" disabled={reviewing} onClick={ask}>
      预览本版联合复核 · DeepSeek 官方
    </Button>}
  </>)
}

function preview(dialog: HTMLDialogElement, text: string) {
  mount110(dialog, <>
    按量计费，仅发送以下工程摘要、视频观察和原作说明。
    <Textarea readOnly value={text} aria-label="联合复核摘要" style={{width: '100%', height: '46vh'}}/>
    <Button variant="ghost" onClick={() => dialog.close()}>取消</Button>
    <Button onClick={() => dialog.close('yes')}>确认发送</Button>
  </>)
}

type Topic = { title: string; refs: string[]; nets: string[]; proof: string; limit: string }
type Values = Record<string, string>
type Part = {
  layer: number; pins: Values; conflicts: string[]
  sch?: { page: string; model: string; nets: Values }
}
type Board = {
  board: string; pcb: string; passBoard: boolean; ai?: Values; parts: Record<string, Part>; topics: Topic[]
}
type MapContext = { board?: number; screen?: string; prefer?: string; save?: Action }
type Spot = { x: number; y: number; r: string }
type Paint = (canvas: HTMLCanvasElement, board: Board, back: boolean, topic: Topic | undefined, part: string) => Spot[]

function PartDetails({board, part, topic, choose}: {
  board: Board; part: string; topic?: Topic; choose: (r: string) => void
}) {
  const d = board.parts[part], s = d?.sch
  if (!d) return null
  const pins = Object.entries(d.pins).sort((a,b) =>
    Number(topic?.nets.includes(b[1])) - Number(topic?.nets.includes(a[1])))
  const key = ({SW6: 'fel', USB1: 'usb', SW1: 'power'} as Values)[part]
  return <>
    <NativeSelect value={part} aria-label="位号" onChange={e => choose(e.currentTarget.value)}>
      {Object.keys(board.parts).sort().map(r => <option key={r} value={r}>{r}</option>)}
    </NativeSelect>
    <b>{part} · {d.layer === 1 ? '顶面' : d.layer === 2 ? '底面' : '面待核'}</b>
    {topic && <><p>{topic.proof}</p><aside>{topic.limit}</aside></>}
    <small>{s ? '原理图 / ' + s.page + ' · ' + s.model : '未唯一关联原理图，仅定位 PCB'}</small>
    <details key={part} open>
      <summary>引脚与网络 · 仅比对直接标注</summary>
      <table><thead><tr><th>脚</th><th>原理图</th><th>PCB</th></tr></thead>
        <tbody>{pins.map(([pin, net]) => <tr key={pin} className={d.conflicts.includes(pin) ? 'diff52' : ''}>
          <td>{pin}</td><td>{s?.nets[pin] || '待核'}</td><td>{net || '—'}</td>
        </tr>)}</tbody>
      </table>
    </details>
    {d.conflicts.length > 0 && <small>橙色表示局部网名与 PCB 不同。需查跨页端口或网表，不能直接判错。</small>}
    {board.passBoard && key && board.ai?.[key] && <p className="ai52">DeepSeek 联合复核 · {board.ai[key]}</p>}
  </>
}

function ScreenGuide({screen, select, ai}: { screen: string; select: (value: string) => void; ai?: Values }) {
  return <>
    <h3>0.6 系列 · 先确认屏幕，再核对固件</h3>
    <NativeSelect value={screen} aria-label="屏幕型号" onChange={e => select(e.currentTarget.value)}>
      <option value="">尚未确认屏幕</option><option value="boe">京东方 BOE</option>
      <option value="hsd">瀚彩 HSD</option><option value="laowu">老五屏</option>
    </NativeSelect>
    <p>{screen ? '旧工具的配置候选为 0.6 / ' + screen + '。必须核对实物屏型号及改版发布说明，尚未确认可刷文件。'
      : '屏幕控制器 ST7701S 和两个 FPC 位置不能单独决定屏厂。请查屏背型号、排线标记或订单。'}</p>
    <aside>原作者旧工具把板版和屏型分别写入配置。清单的 a9.9.x 是通知，a2.7.0 是历史发布，均不能作为本板唯一推荐。</aside>
    {ai?.firmware && <p>{ai.firmware}</p>}
    <p>查看 USB 设备树中的 Allwinner FEL → 观察后续 DFU 阶段和完整终端日志 → 确认能稳定进入界面。视频在写入过程中切镜，没有完整校验回执。</p>
    {ai?.verify && <p>验收 · {ai.verify}</p>}
    <small>依据本机导入的板图和原作者公开资料快照。未校验实物、烧录或运行结果。</small>
  </>
}

function BoardMap({boards, ctx, paint}: { boards: Board[]; ctx: MapContext; paint: Paint }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const locations = useRef<Spot[]>([])
  const [i, setBoard] = useState(boards[ctx.board ?? 0] ? ctx.board ?? 0 : 0)
  const board = boards[i]
  function initial(b: Board) {
    const topic = b.topics.find(t => t.refs[0] === ctx.prefer) ?? b.topics[0]
    return {topic, part: topic?.refs[0] || Object.keys(b.parts)[0]}
  }
  const [{topic, part}, display] = useState<{ topic?: Topic; part: string }>(() => initial(board))
  const [back, flip] = useState(false)
  const [screen, setScreen] = useState(ctx.screen || '')
  useLayoutEffect(() => {
    locations.current = paint(canvas.current!, board, back, topic, part)
  }, [board, back, topic, part, paint])
  function choose(r: string) {
    const t = board.topics.find(t => t.refs[0] === r) ?? board.topics.find(t => t.refs.includes(r))
    display({topic: t, part: r})
  }
  function pick(e: MouseEvent<HTMLCanvasElement>) {
    const node = e.currentTarget, rect = node.getBoundingClientRect()
    const x = (e.clientX - rect.left) * node.width / rect.width
    const y = (e.clientY - rect.top) * node.height / rect.height
    let match: Spot | undefined, distance = 20
    for (const p of locations.current) {
      const d = Math.hypot(x - p.x, y - p.y)
      if (d < distance) { match = p; distance = d }
    }
    if (match) choose(match.r)
  }
  return <>
    <div className="head52"><strong>板上定位</strong>
      <NativeSelect value={i} aria-label="当前板" onChange={e => {
        const n = +e.currentTarget.value
        setBoard(n); setScreen(''); flip(false); display(initial(boards[n]))
        ctx.board = n; ctx.screen = ''; ctx.save?.()
      }}>
        {boards.map((b,j) => <option value={j} key={j}>{b.pcb}  /  {b.board}</option>)}
      </NativeSelect>
      <Button type="button" variant="ghost" aria-pressed={back} onClick={() => flip(!back)}>
        {back ? '回到顶面' : '翻到背面'}
      </Button>
    </div>
    <div className="tabs52">{board.topics.map((t,j) => <Button type="button" variant="ghost" key={j}
      aria-pressed={t === topic} className={t === topic ? 'on' : ''}
      onClick={() => display({topic: t, part: t.refs[0]})}>{t.title}</Button>)}</div>
    <div className="main52">
      <div><canvas ref={canvas} title="点击器件原点查看位号与网络" onClick={pick}/>
        <small>按工程坐标绘制 · 圆点为器件原点 · 彩线为所选网络的直线段，不代表全部铜层或导通检查。</small>
      </div>
      <div className="side52"><PartDetails {...{board, part, topic, choose}}/></div>
    </div>
    <div>{board.passBoard && <ScreenGuide screen={screen} ai={board.ai} select={s => {
      setScreen(s); ctx.screen = s; ctx.save?.()
    }}/>}</div>
  </>
}

// Import and joint review rebuild the map for the new board snapshot.
// Switching a topic or panel keeps the same canvas and selection.
let revision = 0
function map(host: Element, project: {boards: Board[]}, ctx: MapContext, paint: Paint) {
  host.classList.add('map52')
  mount110(host, project.boards.length ?
    <BoardMap key={++revision} boards={project.boards} ctx={ctx} paint={paint}/> : null)
}

type XY = [number, number]
type Alignment = {
  error?: string; method?: string; anchors?: XY[]; sideHint?: boolean
  side?: Record<string, XY>; positions?: Record<string, XY>
  pose?: { paths: Record<string, XY[]>; tilt: number; errorPx: number; spread: Record<string, number> }
}
type Frame = {
  image?: string; ticket?: string; at?: number; result?: Alignment
  label?: string; live?: boolean; detail?: {keys?: XY[]; usb?: XY[]; panel?: XY[]}
}
type Photos = Record<string, Frame>
type PhotoContext = {
  new54?: boolean; prefer?: string; tag?: string; stage?: string
  call?: {
    (op: 'local' | 'video', data: {tag?: string; at?: number}): Promise<Frame & {cancel?: boolean}>
    (op: 'manual' | 'analyze', data: {ticket: string; points: number[][]}): Promise<Alignment>
  }
  choose?: (part: string) => void
  track?: (frame: Frame) => Promise<Frame>
  best?: () => Promise<{frames: number; found: Frame[]}>
}
type PhotoProps = {
  host: Element; examples: Photos; ctx: PhotoContext; names: Values; notes: Values
  sample: (key: string) => Promise<string>
}
type Marker = { point: XY; style: string; label?: string }
type Projection = {
  markers: Marker[]; message: string; panel?: boolean; detail?: boolean
  depth?: boolean; linked?: boolean
}

// Keep only observed marks and the explicitly selected depth hypothesis.
// The zoom dialog and preview render the same positions independently.
function projection(frame: Frame | undefined, part: string, extended: boolean, depth: number,
  manual: boolean, points: XY[]): Projection {
  const result = frame?.result, detail = extended ? frame?.detail : undefined
  const button = part.startsWith('SW'), panel = part.startsWith('FPC'), usb = part === 'USB1'
  if (manual) return {
    markers: points.map((point,i) => ({point, style:'corner53', label:String(i+1)})),
    message: '按设备自身方向点螺丝中心 · ' + (['左上','右上','左下','右下'][points.length] || '计算中')
  }
  const found = button ? detail?.keys : usb ? detail?.usb : panel ? detail?.panel : undefined
  if (found?.length) return {
    markers: found.map(point => ({point, style:'target53'})), detail:true, panel,
    message: button ? '可见按键组 · 不能认定具体键号。' :
      usb ? '两次识图位置接近 · 请核对是否为本体接口。' : '可见屏幕中心 · 无法看到排线插座。'
  }
  if (!result?.anchors) return {
    markers: [], message:result?.error || '可先标四角，或确认后发图给官方 DeepSeek。'
  }
  const markers: Marker[] = result.anchors.map(point => ({point, style:'anchor53'}))
  const side = result.side?.[part], path = extended ? result.pose?.paths[part] : undefined
  const focus = path ? path[depth] : side || result.positions?.[part]
  if (usb && detail && !detail.usb) return {
    markers, message:'未看清插口，请换底部特写。', depth:!!path
  }
  const blocked = button && !result.sideHint
  if (focus && !blocked && focus.every(n => n >= 0 && n <= 1)) {
    markers.push({point:focus, style:side ? 'target53' : 'inside53'})
  }
  return {
    markers, linked:true, depth:!!path,
    message: blocked ? '侧键被遮挡或缺少可见依据，本图不圈。换一张侧键清晰的正面照。' :
      !focus ? '目标不在画面内。' : !side ? '蓝色虚线 · 内部投影，外壳遮住了器件。' : '橙色圆圈 · 外壳位置估计，先和实际开口比对。'
  }
}

function Picture({image, markers, click}: {
  image?: string; markers: Marker[]; click?: (event: MouseEvent<HTMLDivElement>) => void
}) {
  return <div className="picture53" onClick={click}>
    <img alt="通行证实物定位" src={image || undefined}/>
    {markers.map(({point, style, label},i) => <span key={i} className={style + ' pin53'}
      style={{left:point[0]*100+'%', top:point[1]*100+'%'}}>{label}</span>)}
  </div>
}
function Zoom({frame, markers, close}: { frame: Frame; markers: Marker[]; close: Action }) {
  const dialog = useRef<HTMLDialogElement>(null)
  useLayoutEffect(() => { dialog.current?.showModal() }, [])
  return <dialog ref={dialog} className="zoom53" aria-label="照片放大" onClose={close}>
    <Picture image={frame.image} markers={markers}/>
    <Button type="button" variant="ghost" onClick={() => dialog.current?.close()}>关闭</Button>
  </dialog>
}

function suggestion(part: string) {
  if (part === 'USB1') return '检查数据线和电脑枚举，未识别时先换线，不要写入。'
  if (part.startsWith('SW')) return '先对照同版丝印和作者操作顺序。按键定义不一致时暂停。'
  if (part.startsWith('FPC')) return '核对屏背型号与触点朝向，断电后再检查锁扣。'
  return '回到裸板核对位号与方向，盖板遮挡时不判断焊接。'
}
function messageOf(error: unknown) {
  return error instanceof Error ? error.message : '读取照片时发生错误。'
}

function PhotoPane({host, examples, ctx, names, notes, sample}: PhotoProps) {
  const [frames, setFrames] = useState(examples)
  const [frame, setFrame] = useState<Frame>()
  const [part, setPart] = useState(ctx.prefer || 'SW6')
  const [depth, setDepth] = useState(1)
  const [points, setPoints] = useState<XY[]>([])
  const [manual, setManual] = useState(false)
  const [status, setStatus] = useState('')
  const [feedback, setFeedback] = useState('')
  const [scan, setScan] = useState('')
  const [scanning, setScanning] = useState(false)
  const [zoom, setZoom] = useState(false)
  const source = useRef<HTMLSelectElement>(null)
  const seconds = useRef<HTMLInputElement>(null)
  const sequence = useRef(0)
  const valid = (n: number) => n === sequence.current && host.isConnected
  const extended = !!ctx.new54
  const view = projection(frame, part, extended, depth, manual, points)
  const pose = frame?.result?.pose

  function target(r: string) {
    setPart(r); setFeedback(''); setStatus('')
  }
  function show(f: Frame, explicit?: string) {
    setFrame(f); setManual(false); setPoints([]); setDepth(1); setZoom(false)
    target(explicit || (f.detail?.keys?.length ? 'SW6' : f.detail?.usb?.length ? 'USB1' :
      f.detail?.panel?.length ? 'FPC1' : f.at !== undefined && f.result?.anchors ? 'USB1' :
      !f.at ? ctx.prefer || 'SW6' : part))
  }
  async function load(key: string, explicit?: string) {
    const n = ++sequence.current, f = frames[key]
    if (!f) return
    source.current!.value = key
    if (f.image) { show(f, explicit); return }
    setFrame(undefined); setManual(false); setFeedback(''); setZoom(false)
    setStatus('正在读取本机示例…')
    try {
      const image = f.live ? (await ctx.call!('video', {tag:ctx.tag, at:f.at})).image : await sample(key)
      if (!valid(n)) return
      if (!image) throw Error('没有找到本机示例图。')
      show({...f, image}, explicit)
    } catch (error) { if (valid(n)) setStatus(messageOf(error)) }
  }
  useLayoutEffect(() => {
    const first = source.current?.value
    if (first) void load(first)
    return () => { sequence.current++ }
  }, [])
  async function open(op: 'local' | 'video') {
    const n = ++sequence.current, at = op === 'video' ? Number(seconds.current?.value) : undefined
    try {
      const f = await ctx.call!(op, op === 'video' ? {tag:ctx.tag, at} : {})
      if (!valid(n) || f.cancel) return
      source.current!.selectedIndex = -1
      show({...f, at, label:op === 'video' ? '视频 ' + at + ' 秒' : '仅本次显示'})
    } catch (error) { if (valid(n)) setStatus(messageOf(error)) }
  }
  async function track() {
    if (!frame || frame.at === undefined || !ctx.track) return
    const n = ++sequence.current, at = frame.at + 1
    setStatus('追踪中…')
    try {
      const f = await ctx.track(frame)
      if (!valid(n)) return
      source.current!.selectedIndex = -1
      show({...f, at, label:'追踪至 ' + at + ' 秒'})
    } catch (error) { if (valid(n)) setStatus(messageOf(error)) }
  }
  async function align(op: 'manual' | 'analyze', corners: XY[]) {
    if (!frame?.ticket || !ctx.call) return
    const n = ++sequence.current
    setStatus('正在核对四角…')
    try {
      const result = await ctx.call(op, {ticket:frame.ticket, points:corners.map(p => p.map(v => v*1000))})
      if (!valid(n)) return
      setFrame({...frame, result}); setManual(false); setStatus(''); setFeedback('')
    } catch (error) {
      if (!valid(n)) return
      setManual(false); setStatus(messageOf(error))
    }
  }
  function pick(event: MouseEvent<HTMLDivElement>) {
    if (!frame?.image) return
    if (!manual) { setZoom(true); return }
    if (points.length >= 4) return
    const box = event.currentTarget.querySelector('img')!.getBoundingClientRect()
    if (!box.width || !box.height) return
    const pt: XY = [(event.clientX-box.left)/box.width, (event.clientY-box.top)/box.height]
    const next = [...points, pt]
    setPoints(next); setStatus('')
    if (next.length === 4) void align('manual', next)
  }
  async function scanVideo() {
    if (!ctx.best || !confirm('整片在本机筛选，最多发送 12 张缩略图拼图、7 张候选帧及各自少量局部裁切给官方 DeepSeek，按量计费。只对允许发送的视频继续。')) return
    setScanning(true); setScan('正在本机扫描并复核候选画面，可能需几分钟…')
    try {
      const data = await ctx.best()
      if (!host.isConnected) return
      const next = {...frames}
      let located = 0, count = Object.keys(frames).length
      for (const f of data.found) {
        next['live' + f.at + '-' + located + '-' + count++] = {...f, live:true, label:'本次筛选 · ' + f.at + ' 秒'}
        if (f.result?.anchors) located++
      }
      setFrames(next)
      setScan('采样 ' + data.frames + ' 帧 · ' + data.found.length + ' 张复核 · ' + located + ' 张可定位。请在列表选择本次筛选帧。')
    } catch (error) { setScan(messageOf(error)) }
    finally { setScanning(false) }
  }
  const candidates = Object.keys(frames).filter(k => frames[k].detail)
  const panel = candidates.find(k => frames[k].detail?.panel && frames[k].result?.anchors)
    || candidates.find(k => frames[k].detail?.panel)
  const jump = (key: string | undefined, label: string, r: string) => key && frames[key] &&
    <Button type="button" variant="ghost" onClick={() => load(key, r)}>{label}</Button>
  return <>
    <strong>实物对照 · 白银通行证</strong>
    <div className="bar53">
      <NativeSelect ref={source} aria-label="照片或视频帧" onChange={e => load(e.currentTarget.value)}>
        {Object.entries(frames).map(([key,f]) => <option key={key} value={key}>{f.label}</option>)}
      </NativeSelect>
      <small>{frame?.label ?? (Object.keys(frames).length ? '' : '导入挂绳朝上、四角可见的照片')}</small>
    </div>
    <div className="bar53">
      {extended && <>
        {jump('sI1', '找按键 · 作者照', 'SW6')}
        {jump('sI3', '斜视对照 · 作者照', 'SW1')}
        {jump('s250', '找接口 · 旧参考帧', 'USB1')}
        {jump(panel, '看屏幕 · 整片筛选', 'FPC1')}
        {candidates.length > 0 && <small>本机示例 · 整片采样 917 帧 · 只圈有画面依据的位置，未确认的键号请回到作者照。</small>}
      </>}
      {ctx.best && <>
        <Button type="button" variant="ghost" onClick={scanVideo} disabled={scanning}>为当前视频选帧</Button>
        <small role="status">{scan}</small>
      </>}
    </div>
    <div className="bar53">
      {Object.entries(names).map(([r, label]) => <Button type="button" key={r} variant="ghost"
        className={part===r?'on':''} aria-pressed={part===r} data-ref={r} onClick={() => target(r)}>{label}</Button>)}
    </div>
    <div className="panel53">
      <div className="view53">
        <Picture image={frame?.image} markers={view.markers} click={pick}/>
        <p className="msg53" role="status">{status || view.message}</p>
      </div>
      <div className="info53">{(frame || !Object.keys(frames).length) && <>
        <small>{ctx.stage || (view.panel ? '实物对照' : '定位练习 · 先确认挂绳端和 USB 端')}</small>
        <h3>{view.panel ? '液晶屏 · 可见区域' : part + '　' + names[part]}</h3>
        <p>{view.panel ? '只对照显示内容。不能由正面判断屏座型号或排线方向。' : notes[part]}</p>
        {view.detail && <small>局部画面仅供辨认，不能确定 PCB 版本。</small>}
        {view.depth && pose && <>
          <small>估计倾角 {pose.tilt}° · 四角拟合偏差 {pose.errorPx} px · 深度与焦距变化约 {pose.spread[part]} px</small>
          <p>切换假设深度，对照实物开孔</p>
          <div className="bar53">{[2,4,6].map((mm,i) => <Button key={mm} type="button" variant="ghost"
            aria-pressed={i === depth} onClick={() => { setDepth(i); setFeedback(''); setStatus('') }}>
            {i === depth ? '✓ ' : ''}{mm} mm
          </Button>)}</div>
        </>}
        {view.linked && <>
          <small>{frame?.result?.method} · 绿色为定位螺丝</small>
          <p>点图片放大。{extended ? (view.depth ? '三维位置为估算，' : '深度未知，仅作位置参考，') : '投影使用约 4 mm 深度假设，'}外壳厚度、视角或改版差异会产生偏移。</p>
          {ctx.choose && <Button type="button" variant="ghost" onClick={() => ctx.choose!(part)}>在 PCB 上查看 {part}</Button>}
          {ctx.track && Number.isFinite(frame?.at) && <Button type="button" variant="ghost" onClick={track}>本地追踪下一秒</Button>}
        </>}
      </>}</div>
    </div>
    <div className="bar53">
      {extended && (frame?.result?.anchors ? <>
        <Button type="button" variant="ghost" onClick={() => setFeedback(suggestion(part))}>与我的实物一致</Button>
        <Button type="button" variant="ghost" onClick={() => setFeedback('先停下操作。挂绳朝上拍一张正面全图，再补一张侧面特写核对开孔。确认板版与四角后重试。')}>位置对不上</Button>
        <small role="status">{feedback}</small>
      </> : frame?.detail && <small>该图只作动作参考，换正面全图核对。</small>)}
    </div>
    <div className="bar53">
      {ctx.call && <>
        <Button type="button" variant="ghost" onClick={() => open('local')}>导入本机正面照</Button>
        {ctx.tag && <>
          <Input ref={seconds} type="number" defaultValue={250} min={0} title="视频秒数" aria-label="视频秒数"/>
          <Button type="button" variant="ghost" onClick={() => open('video')}>取视频帧</Button>
        </>}
        <Button type="button" variant="ghost" aria-pressed={manual} onClick={() => {
          if (!frame?.ticket) { setStatus('请先导入照片或取视频帧。'); return }
          sequence.current++; setPoints([]); setManual(!manual); setStatus(''); setFeedback('')
        }}>本机手动标四角</Button>
        <Button type="button" variant="ghost" onClick={() => {
          if (!frame?.ticket) { setStatus('示例已有实测结果。请先导入新照片或取视频帧。'); return }
          if (confirm('只将预览中的这一张照片或视频帧（含必要的侧边裁切）发给 DeepSeek 官方进行定位，按量计费。确认发送？'))
            void align('analyze', points)
        }}>AI 自动对齐</Button>
      </>}
    </div>
    {zoom && frame && <Zoom frame={frame} markers={view.markers} close={() => setZoom(false)}/>}
  </>
}
function photo(host: Element, examples: Photos, ctx: PhotoContext, names: Values,
  notes: Values, sample: PhotoProps['sample']) {
  mount110(host, <PhotoPane key={++revision} {...{host, examples, ctx, names, notes, sample}}/>)
}

export function installMaps110() {
  Object.assign(window, {maps110: {
    placements, index, group, bill, workspace, preview, map, photo, clear:unmount110
  }})
}
