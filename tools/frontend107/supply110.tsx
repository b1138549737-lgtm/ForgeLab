import { Fragment, useLayoutEffect, useMemo, useReducer, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Button } from './button'
import { Input, NativeSelect, Textarea } from './controls108'
import { mount110 } from './mount110'

type Line = {
  refs: string[]
  code: string
  model: string
  pkg: string
  qty: number
  spec?: string
}
type BudgetRow = {
  line: Line
  stock: number
  extra: number
  min: number
  pack: number
  unit: number | ''
  source: string
}
type BudgetState = {
  rows: BudgetRow[]
  build: number
  pcb: number
  ship: number
  tools: number
  consumables: number
  valid: boolean
  repaint?: () => void
}
type BudgetProps = {
  state: BudgetState
  core: boolean
  quote: (state: BudgetState) => { summary: string; estimates: (number | string)[][] }
  save: (state: BudgetState, summary: string) => void
}
const costs = [
  ['build', '实际装几片'], ['pcb', '券后板费'], ['ship', '合计运费'],
  ['tools', '工具和下载器'], ['consumables', '耗材及其他'],
] as const
const columns = ['stock', 'extra', 'min', 'pack', 'unit'] as const
const headers = ['位号 / 型号 / 编号', '需用', '已有', '备损', '起购', '倍数', '单价', '应买', '余料', '小计', '依据']

// A number field keeps its unfinished edit (including a decimal point) in the
// native control. Only valid edits reach the workspace's saved-in-memory quote.
function Budget({ state, core, quote, save }: BudgetProps) {
  const fields = useRef<HTMLDivElement>(null)
  const [result, setResult] = useState(() => quote(state))
  function recalculate() {
    state.valid = !fields.current?.querySelector('input:invalid')
    setResult(quote(state))
    state.repaint?.()
  }
  useLayoutEffect(recalculate, [state])
  function numberField(name: string, label: string, value: number | '', change: (n: number) => void, row?: BudgetRow) {
    const decimal = ['unit', 'ship', 'pcb', 'tools', 'consumables'].includes(name)
    return <Input type="number" aria-label={label} defaultValue={value} required={name !== 'unit'}
      min={['min', 'pack', 'build'].includes(name) ? 1 : 0} max={name === 'build' ? 5 : 100000}
      step={decimal ? 'any' : 1} onInput={({ currentTarget: field }) => {
        if (field.validity.valid && field.value !== '') change(field.valueAsNumber)
        else if (name === 'unit' && row) row.unit = ''
        if (row && ['min', 'unit', 'pack'].includes(name)) row.source = '手填'
        recalculate()
      }} />
  }
  return <>
    <div ref={fields}>
      <p>默认自己买料并焊接。金额均为人民币。运费暂填 9 元，工具、耗材和板费暂按已有或已抵扣。请改为实际金额。</p>
      <div className="costGrid">{costs.map(([key, label]) =>
        <label key={key}>{label}{numberField(key, label, state[key], n => state[key] = n)}</label>
      )}</div>
      <div className="costSummary" role="status">{result.summary}</div>
      <p>{core ? '演算示例 · 标有商家的行采用公开价格梯度，其余为假设。不同商家不能合并结算，未计实际分包运费。起购栏为试算起点，非统一最低起订量。' :
        '单价留空代表待询价。请填写小批量单价、最少购买量和包装倍数。'}</p>
      <div className="bomwrap budgetWrap">
        <table><thead><tr>{headers.map(title => <th key={title}>{title}</th>)}</tr></thead>
          <tbody>{state.rows.map((row, index) => {
            const line = row.line, refs = line.refs.join('、')
            const [need, order, cost, source, balance] = result.estimates[index]
            return <tr key={index}>
              <td>{refs}<div>{line.model || line.spec}</div><small>{(line.code || '待查') + ' · ' + line.pkg}</small></td>
              <td>{need}</td>
              {columns.map(key => <td key={key}>{numberField(key, refs + key, row[key], n => row[key] = n, row)}</td>)}
              <td>{order}</td><td>{balance}</td><td>{cost}</td><td>{source}</td>
            </tr>
          })}</tbody>
        </table>
      </div>
    </div>
    <Button className="primary" type="button" onClick={() => {
      if (fields.current?.querySelector('input:invalid')) {
        setResult({ ...result, summary: '请先修正输入。' })
        return
      }
      save(state, result.summary)
    }}>导出备料试算表（TSV）</Button>
    <p>应买量先扣库存并加备损，再按起购量与包装倍数上取整。买够一板的剩余物料可继续使用。改装配数量后要复查对应价格档。余料已扣除备损。预算未随进度保留，请单独导出。</p>
    <details>
      <summary>可选代贴范围 · 默认不选</summary>
      <p>{core ? 'U1、U3、D1、LED、按钮和阻容是表贴候选。U2 需核实固定脚与工艺。H1、H2、H3 是通孔排针，优先自己焊。' :
        '按实际封装区分表贴和插件，先查物料匹配。'}</p>
      <p>只有平台确认料号、库存、方向、工艺和报价后才能扣掉代贴物料。本表按全自焊计算，未计代贴费。</p>
    </details>
  </>
}

type Offer = { shop: string; paid: boolean; idx: number; qty: number; ship: number; cost: number }
type Draft = { raw: string; idx: number; qty: string; total: string; checked?: boolean }
type MarketProps = {
  state: BudgetState
  core: boolean
  ledger: Offer[]
  add: (name: string, fee: string, paid: boolean, items: Draft[]) => string | undefined
  read: (f: File) => Promise<Offer[]>
  save: () => void
  recognize: (f: File) => Promise<string>
  parseOffers: (text: string, rows: BudgetRow[]) => Draft[]
  cheapest: (state: BudgetState, ledger: Offer[]) => {
    spent: number; cost: number; missing: string[]; cart: (Offer & { need: number; n: number })[]
  }
}
type Host = Window & { pywebview?: { api?: {
  receipt_ocr?: (source: string) => Promise<{ text: string; error?: string }>
  part_photo?: (source: string) => Promise<{ labels: string[]; families?: string[]; error?: string }>
} } }
const platform = () => (window as Host).pywebview?.api
const shopPrompt = '平台和店铺，如淘宝·甲店'
const feePrompt = '本单运费（包邮填 0）'
const offerPrompt = '每行一件商品。如 CH32V003F4U6 | 1 | 1.55 或 C5252714 ×10 实付3.68'
const money = (c: number) => '¥' + (c / 100).toFixed(2)

function Market({ state, core, ledger, add, read, save, recognize, parseOffers, cheapest }: MarketProps) {
  const [shop, setShop] = useState(''), [fee, setFee] = useState(''), [paid, setPaid] = useState(false)
  const [text, setText] = useState(''), [notice, setNotice] = useState('')
  const [draft, setDraft] = useState<Draft[]>([])
  const file = useRef<HTMLInputElement>(null), restore = useRef<HTMLInputElement>(null)
  const scanID = useRef(0), restoreID = useRef(0)
  const [version, refresh] = useReducer(n => n + 1, 0)
  useLayoutEffect(() => {
    state.repaint = refresh
    return () => { if (state.repaint === refresh) delete state.repaint }
  }, [state])
  // Recalculate only after an accepted edit, not for every character of a shop name.
  const result = useMemo(() => state.valid ? cheapest(state, ledger) : null, [state, ledger, cheapest, version])
  const shops = new Set(result?.cart.map(x => x.shop))
  function parse(value: string, suffix = '') {
    scanID.current++
    const rows = parseOffers(value, state.rows)
    if (rows.length > 100) { setNotice('请分批处理，每批不超过 100 行。' + suffix); return }
    setDraft(rows)
    setNotice((rows.length ? '请核对原文，尤其是小数点、件数、商品总价与型号后缀。未勾选不入账。' :
      '未识别到物料，请手填一行。') + suffix)
  }
  function commit() {
    const batch = draft.filter(x => x.checked)
    const error = add(shop, fee, paid, batch)
    if (error) { setNotice(error); return }
    const remain = draft.filter(x => !x.checked)
    scanID.current++
    setDraft(remain)
    if (!remain.length) setText('')
    setNotice('已录入 ' + batch.length + ' 项。')
    refresh()
  }
  async function scan(files: File[]) {
    if (!platform()?.receipt_ocr) { setNotice('截图识别请用 ForgeLab 桌面端或比价助手启动器。'); return }
    if (files.length > 8) { setNotice('每批最多 8 张。'); return }
    if (!files.length) return
    const id = ++scanID.current
    let failed = 0, value = text
    for (const [i, item] of files.entries()) {
      setNotice('本机识别 ' + (i + 1) + ' / ' + files.length)
      try {
        const line = await recognize(item)
        value += (value ? '\n' : '') + line
      } catch { failed++ }
      if (scanID.current !== id || !file.current?.isConnected) return
    }
    setText(value)
    parse(value, failed ? ' 有 ' + failed + ' 张未识别，请裁剪后重试或粘贴文字。' : '')
  }
  async function recover(f: File) {
    const id = ++restoreID.current
    try {
      const items = await read(f)
      if (restoreID.current !== id || !restore.current?.isConnected) return
      if (confirm('用文件中的 ' + items.length + ' 行替换本次比价和已购记录？')) {
        ledger.splice(0, ledger.length, ...items)
        refresh()
      }
    } catch {
      if (restoreID.current === id) setNotice('账本格式错误或与当前板的物料不一致。')
    }
  }
  function edit(index: number, changes: Partial<Draft>) {
    scanID.current++
    setDraft(rows => rows.map((row, i) => index === i ? { ...row, ...changes } : row))
  }
  return <>
    <h3>跨店比价 · 已买记账</h3>
    <small>截图仅本机 OCR，请先裁掉姓名和地址。支持粘贴图片到文字框。报价按人民币计算，合计只含元器件与各店运费。</small>
    <p>独立于上方示例价。沿用装配片数、库存和备损。不要把已买记录再填进库存。按店分批导入，每行写型号或立创编号、数量、这批商品总价（不含运费）。</p>
    <div className="costSummary" role="status">{result ?
      '已花 ' + money(result.spent) + ' · ' + (result.missing.length ? '已覆盖部分最低追加 ' : '最低追加 ') +
      money(result.cost) + (result.missing.length ? ' · 缺 ' + result.missing.length + ' 组报价' :
        ' · 料款含运费共 ' + money(result.spent + result.cost)) : '请先修正上方数量和费用。'}</div>
    <div>
      {!!result?.missing.length && <p>未覆盖 · {result.missing.join('、')}。补齐前不估整板最低价。</p>}
      {[...shops].map(name => {
        const items = result!.cart.filter(x => x.shop === name)
        return <Fragment key={name}>
          <b>{name} · 运费 {money(items[0].ship)}</b>
          <p>{items.map(x => state.rows[x.idx].line.refs.join('/') + ' 缺 ' + x.need +
            '，买 ' + x.n + ' 包 × ' + x.qty + ' 件 ' + money(x.cost * x.n)).join(' ｜ ')}</p>
        </Fragment>
      })}
    </div>
    <div className="wActions">
      <NativeSelect aria-label="报价或已购" value={paid ? '1' : '0'} onChange={e => setPaid(e.currentTarget.value === '1')}>
        <option value="0">待买报价</option><option value="1">已经买了</option>
      </NativeSelect>
      <Input aria-label={shopPrompt} placeholder={shopPrompt} value={shop} onChange={e => setShop(e.currentTarget.value)} />
      <Input aria-label={feePrompt} placeholder={feePrompt} value={fee} onChange={e => setFee(e.currentTarget.value)} />
    </div>
    <Textarea aria-label={offerPrompt} placeholder={offerPrompt} value={text}
      onChange={e => { scanID.current++; setText(e.currentTarget.value) }}
      onPaste={e => {
        const files = Array.from(e.clipboardData.files)
        if (files.length) { e.preventDefault(); scan(files) }
      }} onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); scan(Array.from(e.dataTransfer.files)) }} />
    <div className="wActions">
      <Button variant="ghost" className="usage" onClick={() => parse(text)}>批量识别文字</Button>
      <Button variant="ghost" className="usage" onClick={() => file.current?.click()}>选截图 · 支持粘贴和拖放</Button>
      <Button variant="ghost" className="usage" onClick={() => {
        scanID.current++
        setDraft([{ raw: '自定义商品', idx: -1, qty: '1', total: '' }])
      }}>手动添加</Button>
      {core && <Button variant="ghost" className="usage" onClick={() => {
        const example = 'C2937625 | 50 | 5.64\nC455280 | 10 | 3.59\nC5252714 | 10 | 3.68'
        setPaid(false); setShop('云汉芯城'); setFee(''); setText(example); parse(example)
        setNotice('云汉公开首档，非实时结算。普通内地小额订单，广东 10 元、江浙沪 15 元、其他 18 元。请确认库存、运费和单价后勾选。')
      }}>查看公开报价样例</Button>}
      <Button variant="ghost" className="usage" onClick={save}>导出本地账本</Button>
      <Button variant="ghost" className="usage" onClick={() => restore.current?.click()}>恢复账本</Button>
    </div>
    <p role="status">{notice}</p>
    <div>
      {draft.map((row, i) => <Fragment key={i}>
        <small>{row.raw}</small>
        <div className="wActions">
          <NativeSelect aria-label={'第 ' + (i + 1) + ' 行物料'} value={row.idx + 1}
            onChange={e => edit(i, { idx: e.currentTarget.selectedIndex - 1 })}>
            <option value="0">未匹配，请选物料</option>
            {state.rows.map(({ line }, j) =>
              <option key={j} value={j + 1}>{line.refs.join('/') + ' ' + line.model}</option>)}
          </NativeSelect>
          <Input placeholder="数量" aria-label="数量" value={row.qty} onChange={e => edit(i, { qty: e.currentTarget.value })} />
          <Input placeholder="整包金额" aria-label="整包金额" value={row.total} onChange={e => edit(i, { total: e.currentTarget.value })} />
          <label><Input type="checkbox" title="核对后勾选" checked={!!row.checked}
            onChange={e => edit(i, { checked: e.currentTarget.checked })} />已核对</label>
        </div>
      </Fragment>)}
      {!!draft.length && <Button variant="ghost" className="usage" onClick={commit}>确认加入勾选行</Button>}
    </div>
    <div>
      {result && ledger.map((v, i) => <div key={i}>
        {(v.paid ? '已买' : '报价') + ' · ' + v.shop + ' · ' + state.rows[v.idx].line.refs.join('/') +
          ' · ' + v.qty + ' 件 ' + money(v.cost) + ' · 单运费 ' + money(v.ship)}
        <Button variant="ghost" className="usage" onClick={() => { ledger.splice(i, 1); refresh() }}>移除</Button>
      </div>)}
    </div>
    <Input type="file" accept="image/png,image/jpeg" multiple hidden ref={file} onChange={e => {
      scan(Array.from(e.currentTarget.files ?? [])); e.currentTarget.value = ''
    }} />
    <small>按店名合并运费，已买和待买各算一次。不同订单请在店名后加序号。报价按整包重复购买，同种料只选一家。优惠后包价和运费请按结算页填。数据只在本机，本次使用后请导出。</small>
    <Input type="file" accept=".json" hidden ref={restore} onChange={e => {
      const f = e.currentTarget.files?.[0]
      if (f) recover(f)
      e.currentTarget.value = ''
    }} />
  </>
}

type LedgerItem = { ref: string; status: string; side: string; reason: string }
type Extra = { name: string; key: string; quote: string }
function Extras({ items }: { items: Extra[] }) {
  return <>
    <strong>作者提到的实物 · 单独核对</strong>
    <small>可能已经随板或套件提供。展开原句，确认是否另购和所需数量，不重复计入。</small>
    {items.map((item, i) => <details key={i}>
      <summary>{item.name} · {item.key}</summary><p>{item.quote}</p>
    </details>)}
  </>
}
type SheetProps = {
  groups: { group?: number; label: string; qty?: number; count: number; status?: string; items: LedgerItem[] }[]
  plan: { text: string; sum: string; stages: string[] }
  warnings: string[]
  card: HTMLElement & { locate59?: (name: string) => void }
}
function Sheet({ groups, plan, warnings, card }: SheetProps) {
  const [filter, setFilter] = useState('全部')
  const [copied, setCopied] = useState(false), [manual, setManual] = useState(false)
  const output = useRef<HTMLTextAreaElement>(null)
  useLayoutEffect(() => { if (manual) output.current?.select() }, [manual])
  const items = groups.filter(g => filter === '全部' || g.items.some(v => v.status === filter)
    || (filter === '待核' && !g.items.length))
  async function copy() {
    try { await navigator.clipboard.writeText(plan.text); setCopied(true) }
    catch { setManual(true); output.current?.select() }
  }
  return <>
    <strong>单板用量 · 按原表分组</strong>
    <p className="count60">{plan.sum}</p>
    <small>计入表示按 BOM 试算，未核实型号、库存或起购量。未入表和冲突项单列，表外件另查。</small>
    {warnings.map(line => <p key={line} className="gap46">{line}</p>)}
    <Button variant="ghost" type="button" onClick={copy}>
      {copied ? '已复制本次配置' : manual ? '请在下方按 Ctrl+C' : '复制整表和装配核对单'}
    </Button>
    <details>
      <summary>按板面核对焊接位置 · 含留空与待核</summary>
      {plan.stages.map((line, i) => <p key={i}>{line}</p>)}
      <small>计入仅表示预估用量。先核对型号、极性和引脚，再检查连接器及外壳空间。</small>
    </details>
    <div className="actions59">{['全部', '计入', '留空', '待核'].map(label =>
      <Button type="button" variant="ghost" key={label} aria-pressed={label === filter}
        onClick={() => setFilter(label)}>{label}</Button>
    )}</div>
    <div className="list61" key={filter}>
      {!items.length && <p>这类位置暂无记录。</p>}
      {items.map((g, i) => {
        const count = g.items.filter(v => v.status === '待核').length
        return <details key={i}>
          <summary>{(g.group ? '#' + g.group + ' · ' : '') + g.label + '　' + (g.qty ?? '?') + ' → ' +
            g.count + ' 件' + (count ? '　待核 ' + count : '') + (!g.items.length ? ' · 位号缺失或重复' : '')}</summary>
          <small>{g.status || '核对原始表格'}</small>
          {g.items.map(item => {
            const label = item.ref + ' · ' + item.side + ' · ' + item.status + (item.reason ? ' · ' + item.reason : '')
            return card.locate59 ? <Button type="button" key={item.ref} variant="ghost" onClick={() => {
              card.locate59?.(item.ref)
              card.querySelector('.mount59 svg')?.scrollIntoView({ block: 'center' })
            }}>{label}</Button> : <p key={item.ref}>{label}</p>
          })}
        </details>
      })}
    </div>
    {manual && <Textarea readOnly value={plan.text} aria-label="装配核对单" ref={output} />}
  </>
}

type Art = {
  title: string
  pic: string
  back?: string
  url: string
  look: string
  use: string
  warn: string
  hint: string
}
type Pad = [string, number, number, number, string, number, number, number]
type Point = { ref: string; pads: Pad[]; missingBom?: boolean }
type PartsModel = {
  board: { points: Point[] }
  onLocate?: (ref: string) => void
  art: (line: Line) => Art | null
  groups: string[]
  known: Line[]
  shuffle: <T>(values: T[]) => T[]
  type: (line: Line) => string
  target: (line: Line) => string | undefined
  answers: (line: Line) => string[]
  choices: (line: Line) => Line[]
  route: Line[]
  search: (group: string, value: string) => Line[]
  match: (s: string, types?: string[]) => { message: string; options: Line[] }
  prepare: (file: File, current: () => boolean) => Promise<string | undefined>
}
type PartPage = { mode: 'details'; line: Line; art: Art } | { mode: 'practice'; first?: Line } | { mode: 'photo' }
type Navigation = {
  model: PartsModel
  open: (line: Line) => void
  locate: (ref: string) => void
  show: (page: PartPage | null) => void
}

function PartDialog({ title, close, children, practice, paste }: {
  title: string
  close: () => void
  children: React.ReactNode
  practice?: boolean
  paste?: (file: File) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useLayoutEffect(() => {
    const el = dialog.current!
    el.showModal()
    return () => el.close()
  }, [])
  return createPortal(<dialog ref={dialog} className={'partDialog' + (practice ? ' labPractice' : '')}
    aria-label={title} onCancel={e => { e.preventDefault(); close() }}
    onPaste={e => {
      const f = e.clipboardData.files[0]
      if (f && paste) { e.preventDefault(); paste(f) }
    }}>
    <div className="partHead">
      <strong>{title}</strong>
      <Button type="button" variant="ghost" onClick={close}>关闭 ×</Button>
    </div>
    {children}
  </dialog>, document.body)
}

function bounds(points: Point[]) {
  const pads = points.flatMap(p => p.pads)
  const xs = pads.map(p => p[2]), ys = pads.map(p => -p[3])
  const x = Math.min(...xs) - 6, y = Math.min(...ys) - 6
  const w = Math.max(...xs) - x + 6, h = Math.max(...ys) - y + 6
  return { x, y, w, h, viewBox: [x, y, w, h].join(' ') }
}

function Pads({ point }: { point: Point }) {
  return point.pads.map(([, , u, v, , width, height, angle], i) =>
    <rect key={i} x={-width / 2} y={-height / 2} width={width} height={height}
      transform={'translate(' + u + ' ' + -v + ') rotate(' + -angle + ')'} />)
}

function Details({ line, art, model, show, locate }: Navigation & { line: Line; art: Art }) {
  const [back, setBack] = useState<boolean | undefined>(undefined)
  const [ref, setRef] = useState(model.onLocate ? '' : line.refs[0])
  const { points } = model.board
  const part = points.find(p => p.ref === ref)
  return <PartDialog title={line.refs.join(' · ') + '　' + art.title} close={() => show(null)}>
    <div className="partSplit">
      <section>
        <img loading="lazy" src={back ? art.back : art.pic}
          alt={back === undefined ? art.title : back ? '主控底部焊盘' : '主控正面'} />
        <small>嘉立创 EDA 工程模型 · 外形示意</small>
        {art.back && <Button type="button" variant="ghost" onClick={() => setBack(!back)}>正面 / 背面</Button>}
      </section>
      <section>
        <strong>看哪里</strong><div>{art.look}</div>
        <strong>它的作用</strong><div>{art.use}</div>
        <strong>容易弄错</strong><div>{art.warn}</div>
        <strong>料袋核对</strong><div>{line.code} · {line.model} · {line.pkg} · 单板 {line.qty} 件</div>
        <a href={art.url} target="_blank" rel="noreferrer noopener">查看立创商品资料 ↗</a>
        <div className="partFilters">
          {line.refs.map((name, i) => <Button type="button" key={i} variant="ghost"
            onClick={() => model.onLocate ? locate(name) : setRef(name)}>找 {name}</Button>)}
          {model.target(line) && <Button type="button" variant="ghost"
            onClick={() => show({ mode: 'practice', first: line })}>练习这一组</Button>}
        </div>
      </section>
    </div>
    <div className="partMap">{part && points.some(p => p.pads.length) && <>
      <small>{ref} · 黄色为所选位置，按工程正面投影，含背面焊盘。仅定位，不据此判断方向。</small>
      <svg viewBox={bounds(points).viewBox}>
        {[...points.filter(p => p !== part), part].map((p, i) =>
          <g key={i} fill={p === part ? '#ffdc56' : '#8fb9ad'} stroke={p === part ? '#fff5b9' : 'none'} strokeWidth={0.5}>
            <Pads point={p} />
          </g>
        )}
      </svg>
    </>}</div>
  </PartDialog>
}

function LabelLookup({ model, open, show }: Navigation) {
  const file = useRef<HTMLInputElement>(null), revision = useRef(0)
  const [label, setLabel] = useState(''), [message, setMessage] = useState('')
  const [options, setOptions] = useState<Line[]>([]), [source, setSource] = useState('')
  const camera = !!platform()?.part_photo
  function lookup(text: string, families?: string[]) {
    revision.current++
    const result = model.match(text, families)
    setOptions(result.options)
    setMessage(result.message)
  }
  async function load(f: File) {
    const id = ++revision.current
    const current = () => id === revision.current && !!file.current?.isConnected
    setLabel(''); setOptions([]); setSource(''); setMessage('')
    try {
      const image = await model.prepare(f, current)
      if (!current() || !image) return
      setSource(image)
      setMessage('选择识别方式，或输入编号。')
    } catch {
      if (current()) setMessage('请用清晰 JPG / PNG，短边至少 64 像素，不超过 8 MB、2400 万像素。')
    }
  }
  async function read(cloud: boolean) {
    if (cloud && !confirm('确认只把预览图发送到 OpenCode Go 的 DeepSeek V4.1 Flash？会使用已保存的凭据并消耗额度。')) return
    const id = ++revision.current
    const current = () => id === revision.current && !!file.current?.isConnected
    setMessage(cloud ? '正在识别外形…' : '正在本机读取标签…')
    setOptions([])
    try {
      const api = platform()!
      if (cloud) {
        const r = await api.part_photo!(source)
        if (!current()) return
        if (r.error) { setMessage(r.error); return }
        const text = r.labels.join(' ')
        setLabel(text); lookup(text, r.families)
      } else {
        const r = await api.receipt_ocr!(source)
        if (!current()) return
        if (r.error) { setMessage(r.error); return }
        const text = r.text.replace(/\s+/g, ' ')
        setLabel(text); lookup(text)
      }
    } catch { if (current()) setMessage('识别失败，请手动填写。') }
  }
  return <PartDialog title="我手里的是什么？" practice close={() => show(null)} paste={camera ? load : undefined}>
    <section>
      <p>先读料袋标签。散装阻容只凭外观无法确定容量或阻值。编号匹配不会自动勾选任何实物。</p>
      <Input placeholder="输入或粘贴料袋编号、完整型号，例如 C5299908" aria-label="料袋编号、完整型号"
        value={label} onKeyDown={e => { if (e.key === 'Enter' && !e.nativeEvent.isComposing) lookup(label) }}
        onChange={e => { revision.current++; setLabel(e.currentTarget.value); setMessage(''); setOptions([]) }} />
      <div className="partFilters">
        <Button type="button" className="labMain" onClick={() => lookup(label)}>查本板 BOM</Button>
        {camera && <>
          <Button type="button" variant="ghost" onClick={() => file.current?.click()}>选择料袋或元件近照</Button>
          <Input type="file" accept="image/png,image/jpeg" hidden ref={file} onChange={e => {
            const f = e.currentTarget.files?.[0]
            if (f) load(f)
            e.currentTarget.value = ''
          }} />
        </>}
      </div>
      <div className="labPreview">{source && <>
        <img src={source} alt="将要识别的压缩图" />
        <p>仅本机读字。请先裁掉地址、电话和订单信息。云端识别只发送上方图片。</p>
        <Button type="button" variant="ghost" onClick={() => read(false)}>本机读标签</Button>
        <Button type="button" variant="ghost" onClick={() => read(true)}>确认后用 AI 识别</Button>
      </>}</div>
      <p role="status">{message}</p>
      <section>
        {options.map((line, i) => {
          const art = model.art(line)
          return <Button key={i} type="button" variant="ghost" onClick={() => open(line)}>
            {art && <img src={art.pic} alt={model.type(line)} />}
            {model.type(line) + ' · ' + line.code + ' · ' + line.refs.join(' / ')}
          </Button>
        })}
      </section>
      {!camera && <small>本页可用编号查找。要识别照片，请打开桌面版。</small>}
    </section>
  </PartDialog>
}

type Score = { errors: number; hints: number; independent: number }
function Exercise({ line, model, open, locate, count, next }: Navigation & {
  line: Line
  count: (key: keyof Score) => void
  next: () => void
}) {
  const [phase, setPhase] = useState<'identify' | 'position' | 'install' | 'complete'>('identify')
  const [status, setStatus] = useState(''), [helped, setHelped] = useState(false)
  const [tried, setTried] = useState<Set<Point>>(new Set())
  const [correct, setCorrect] = useState(false), [highlight, setHighlight] = useState(false)
  const [choices] = useState(() => model.choices(line))
  const answers = model.answers(line)
  const [options] = useState(() => model.shuffle(answers))
  const art = model.art(line)!, ref = model.target(line)!
  const { points } = model.board
  const point = points.find(p => p.ref === ref && p.pads.length)!
  const { x, y, w, h, viewBox } = useMemo(() => bounds(points), [points])
  const heading = useRef<HTMLHeadingElement>(null)
  useLayoutEffect(() => {
    const dialog = heading.current?.closest('dialog')
    if (dialog && phase !== 'complete') dialog.scrollTop = 0
  }, [phase])
  function tip(message: string, kind: 'hints' | 'errors' = 'hints') {
    count(kind)
    setHelped(true)
    setStatus(message)
  }
  function pick(p: Point) {
    if (correct) return
    if (p === point) {
      setCorrect(true)
      setStatus('找到了 ' + ref + ' · ' + p.pads.length + ' 个焊盘。')
      return
    }
    setTried(new Set(tried).add(p))
    tip('这里是 ' + p.ref + '。' + (p.missingBom ? '该位号未列入本版 BOM，先留空。' :
      line.refs.includes(p.ref) ? '同一种料，但请找到指定位置。' : '这组有 ' + p.pads.length + ' 个焊盘。') + '再找 ' + ref + '。', 'errors')
  }
  function hint() {
    const u = point.pads[0][2], v = -point.pads[0][3]
    tip('从' + (u < x + w / 3 ? '左' : u > x + 2 * w / 3 ? '右' : '中') +
      (v < y + h / 3 ? '上方' : v > y + 2 * h / 3 ? '下方' : '部') + '找，共 ' + point.pads.length + ' 个焊盘。')
  }
  return <>
    <h2 ref={heading}>{phase === 'identify' ? '① 这是什么元件？' :
      phase === 'position' ? '② 在板上找 ' + ref + ' · ' + art.title : '③ 装 ' + ref + ' 前要检查什么？'}</h2>
    <div className="labMsg" role="status">{status}</div>
    {phase === 'identify' && <>
      <img src={art.pic} alt="待识别元件的工程模型" />
      <div>练习料袋 · {line.code}　{line.model}</div>
      <div className="partFilters">{choices.map((choice, i) =>
        <Button type="button" key={i} variant="ghost" onClick={() => {
          if (choice !== line) {
            tip('再看看。' + model.type(choice) + ' 的特征是：' + model.art(choice)!.look + ' 当前元件：' + art.look, 'errors')
            return
          }
          setPhase('position'); setStatus('')
        }}>{model.type(choice)}</Button>
      )}</div>
      <Button type="button" variant="ghost" onClick={() => tip(art.look + ' ' + art.hint)}>提示</Button>
    </>}
    {phase === 'position' && <>
      <div>{art.use}</div>
      <p>这是板子正面的焊盘投影，包含背面焊盘。点选一组焊盘，先练定位，不据此判断焊接面。</p>
      <svg viewBox={viewBox} className="trainingBoard">{points.map((p, i) =>
        <g key={i} tabIndex={0} role="button" aria-label={'位置 ' + p.ref} data-spot={p.ref}
          className={p === point && (highlight || correct) ? 'right' : tried.has(p) ? 'tried' : ''}
          onClick={() => pick(p)} onKeyDown={e => {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(p) }
          }}>
          <Pads point={p} />
        </g>
      )}</svg>
      <div className="partFilters">{correct ?
        <Button className="labMain" onClick={() => { setPhase('install'); setStatus('') }}>下一步 · 装前检查</Button> :
        <>
          <Button variant="ghost" onClick={hint}>给我方位提示</Button>
          <Button variant="ghost" onClick={() => { tip('黄色是目标，请再亲自点一下。'); setHighlight(true) }}>高亮给我看</Button>
        </>}
      </div>
    </>}
    {(phase === 'install' || phase === 'complete') && <>
      <img src={art.back || art.pic} alt={art.back ? '元件背面' : '元件外形'} />
      <div className="partFilters">{phase === 'install' ?
        options.map(option => <Button type="button" key={option} variant="ghost" onClick={() => {
          if (option !== answers[0]) { tip('先停一下。' + art.warn, 'errors'); return }
          if (!helped) count('independent')
          setPhase('complete')
          setStatus('本题已练习 · ' + (helped ? '有提示或重试' : '首次独立答对') + '。' + art.warn)
        }}>{option}</Button>) :
        <>
          <Button className="labMain" onClick={next}>下一组</Button>
          {model.onLocate ?
            <Button variant="ghost" onClick={() => locate(ref)}>进入 {ref} 焊接教练</Button> :
            <Button variant="ghost" onClick={() => open(line)}>查看识别要点</Button>}
        </>}
      </div>
      {phase === 'complete' && <>
        <p>先断电。实物安装前按料袋、板面和手册再核对。练习结果不代表焊接合格。</p>
        <strong>只练习 · 不勾选实板进度</strong>
      </>}
    </>}
  </>
}

function Practice({ first, ...nav }: Navigation & { first?: Line }) {
  const { route } = nav.model
  const queue = first ? [first, ...route.filter(l => l !== first)] : route
  const [round, setRound] = useState(0)
  const [score, setScore] = useState<Score>({ errors: 0, hints: 0, independent: 0 })
  function count(key: keyof Score) {
    setScore(prev => ({ ...prev, [key]: prev[key] + 1 }))
  }
  return <PartDialog title="元件练习室" practice close={() => nav.show(null)}>
    <section>
      {round < queue.length ? <>
        <small>第 {round + 1} / {queue.length} 组　·　认元件 → 找位置 → 装前检查</small>
        <Exercise key={round} {...nav} count={count} line={queue[round]} next={() => setRound(round + 1)} />
      </> : <>
        <h2>本轮结束</h2>
        <p>共 {round} 组，首次独立答对 {score.independent} 组。提示 {score.hints} 次，答错或点错 {score.errors} 次。没有更改实物进度。</p>
      </>}
    </section>
  </PartDialog>
}

function Parts({ model }: { model: PartsModel }) {
  const [group, setGroup] = useState('全部'), [query, setQuery] = useState('')
  const [page, show] = useState<PartPage | null>(null)
  function locate(ref: string) {
    show(null)
    model.onLocate?.(ref)
  }
  function open(line: Line) {
    const art = model.art(line)
    if (art) show({ mode: 'details', line, art })
    else locate(line.refs[0])
  }
  const nav = { model, show, open, locate }
  const lines = model.search(group, query)
  const prompt = '输入位号、名称、型号或编号，如 U2、排针、100nF'
  return <div className="partsGuide">
    <div className="partFilters">
      {model.known.length >= 3 && <Button type="button" className="labMain"
        onClick={() => show({ mode: 'practice' })}>开始认件练习</Button>}
      <Button type="button" variant="ghost" onClick={() => show({ mode: 'photo' })}>实物与料袋识别</Button>
    </div>
    <div className="partNote">先看形状，再对料袋编号。图按各自尺寸放大，不按比例，颜色和表面字符以实物为准。</div>
    <Input type="search" value={query} aria-label={prompt} placeholder={prompt} onChange={e => setQuery(e.currentTarget.value)} />
    <div className="partFilters">{model.groups.map(name =>
      <Button key={name} type="button" variant="ghost" aria-pressed={name === group}
        onClick={() => setGroup(name)}>{name}</Button>
    )}</div>
    <div className="partGrid">
      {lines.map((line, i) => {
        const art = model.art(line)
        return <Button key={i} type="button" variant="ghost" className="materialCard" onClick={() => open(line)}>
          <small>{line.refs.join(' / ')}　× {line.qty}</small>
          {art ? <img loading="lazy" src={art.pic} alt={art.title} /> : <div>暂无核实图片 · 查看焊盘</div>}
          <strong>{art?.title || line.model}</strong><span>{art?.hint || line.pkg}</span>
          <small>{line.code} · {line.model}</small>
        </Button>
      })}
      {!lines.length && <p>没有匹配的物料。试试清空搜索，切换到全部。</p>}
    </div>
    {page?.mode === 'details' && <Details {...nav} line={page.line} art={page.art} />}
    {page?.mode === 'practice' && <Practice {...nav} first={page.first} />}
    {page?.mode === 'photo' && <LabelLookup {...nav} />}
  </div>
}

export function installSupply110() {
  Object.assign(window, { supply110: {
    budget: (host: HTMLElement, props: BudgetProps) => mount110(host, <Budget {...props} />),
    market: (host: HTMLElement, props: MarketProps) => mount110(host, <Market {...props} />),
    sheet: (host: HTMLElement, props: SheetProps) => mount110(host, <Sheet {...props} />),
    extras: (host: HTMLElement, items: Extra[]) => mount110(host, <Extras items={items} />),
    parts: (host: HTMLElement, model: PartsModel) => mount110(host, <Parts model={model} />),
  } })
}
