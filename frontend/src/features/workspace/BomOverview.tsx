import { PartDetailModal } from './PartDetailModal'
import { PartPhoto, Shop } from './PartPhoto'
import { Select } from '../../components/ui/Select'
import type { Part } from '../../types/forgelab'
import { useState } from 'react'
import { Sparkles, TriangleAlert, LayoutGrid, Rows3 } from 'lucide-react'
import { views } from '../../types/forgelab'
import { update, useProject } from '../../stores/useAppStore'
import { Card } from '../../components/ui/Card'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Badge } from '../../components/ui/Badge'
import { cn } from '../../lib/cn'
const labels = { aligned: '已对齐', review: '待核对', optional: '选装' }
export function BomOverview() {
  const { project: p, parts, go, board, bomQuery: query, bomStatus, bomMultiplier, exportCsv, exporting } = useProject()
  const status = bomStatus || 'all'
  const [invalid, setInvalid] = useState(false)
  const [grid, toggle] = useState(true)
  const [detail, select] = useState('')
  const current = parts.find(r => r.id === detail)
  const q = query.trim().toLowerCase()
  function locate(r: Part) {
    const ref = r.refs.find(id => id.toLowerCase() === q) ?? r.refs.find(id => id.toLowerCase().includes(q)) ?? r.refs[0]
    if (ref) go(views[0], ref)
  }
  const rows = parts.filter(
    (r) =>
      (status === 'all' || status === r.status) &&
      [...r.refs, r.name, r.footprint, r.lcsc].join(' ').toLowerCase().includes(q),
  )
  return (
    <div className="space-y-5 enter @container">
      {current && <PartDetailModal part={current} close={() => select('')} />}
      <Card>
        <h2 className="flex gap-2 items-center">
          <Sparkles size={18} className="text-active" />
          项目速览
        </h2>
        <p className="my-4 text-secondary leading-6">{p.overview_summary || '暂无项目摘要'}</p>
        <div className="grid grid-cols-4 gap-2">
          {[
            ['板件数', p.stats.board_count],
            ['BOM 组数', p.stats.bom_group_count],
            ['焊点数', p.stats.pad_count],
            ['资料数', p.stats.source_count],
          ].map(([label, n]) => (
            <div key={label} className="rounded-xl bg-canvas p-3 text-muted text-xs">
              {label}
              <div className="mt-2 text-xl text-ink font-mono">{n ?? '—'}</div>
            </div>
          ))}
        </div>
        {p.risk_highlights?.map((r) => (
          <p key={r} className="flex gap-2 items-center mt-3 text-warning text-xs">
            <TriangleAlert size={15} />
            {r}
          </p>
        ))}
        {!board && <div className="mt-4 border-t pt-3 text-xs space-y-2">
          <button className="text-active" onClick={() => go(views[3])}>项目资料 · 查看全部 →</button>
          {p.sources?.slice(0, 3).map(source => <p key={source.id} className="truncate text-secondary">
            {source.title} {source.snippet}
          </p>)}
        </div>}
      </Card>
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="mr-auto">采购清单</h2>
        <label className="flex items-center gap-2 text-xs text-secondary">制作套数
          <Input type="number" min={1} max={1000} step={1} required aria-invalid={invalid} className="w-21 px-2 aria-invalid:border-error" defaultValue={bomMultiplier}
            onChange={e => {
              setInvalid(!e.target.validity.valid)
              if (e.target.validity.valid)
                update({ bomMultiplier: e.target.valueAsNumber })
            }}
            onBlur={e => { e.target.value = String(bomMultiplier); setInvalid(false) }} />
        </label>
        {invalid && <span className="text-xs text-error" role="alert">请输入 1 至 1000 的整数</span>}
        <Input
          type="search"
          className="w-36"
          placeholder="搜索位号 / 型号"
          value={query}
          onChange={(e) => update({ bomQuery: e.target.value })}
        />
        <Select label="状态" value={status} onChange={value => update({ bomStatus: value === 'all' ? '' : value })}
          options={[['all', '全部状态'], ...Object.entries(labels).map(([id, label]): [string, string] => [id, label])]} />
        <Button
          title="表格"
          className="px-2"
          variant={!grid ? 'active' : 'ghost'}
          onClick={() => toggle(false)}
        >
          <Rows3 size={16} />
        </Button>
        <Button
          title="商品卡片"
          className="px-2"
          variant={grid ? 'active' : 'ghost'}
          onClick={() => toggle(true)}
        >
          <LayoutGrid size={16} />
        </Button>
        <Button variant="outline" className="text-xs" onClick={exportCsv} disabled={exporting || !parts.length}>导出 CSV</Button>
      </div>
      {parts.length < (p.boards.find((b) => b.id === board)?.bom_count ?? 0) && (
        <p className="text-muted text-xs">当前板件仅显示预览中的 {parts.length} 组元件</p>
      )}
      <div
        role={grid ? 'list' : 'table'}
        className={cn(
          grid ? 'grid gap-4 grid-cols-[repeat(auto-fill,minmax(min(100%,264px),1fr))]' : 'border rounded-2xl bg-surface divide-y',
        )}
      >
        {!grid && (
          <div role="row" className="bom-row text-muted hidden @3xl:grid">
            {['位号', '器件', '封装', '数量', '立创编号', '状态', '操作'].map((x) => (
              <span role="columnheader" key={x}>
                {x}
              </span>
            ))}
          </div>
        )}
        {rows.map(r => {
          const quantity = r.qty == null ? '—' : <>
            <code>× {r.qty * bomMultiplier}</code>
            {bomMultiplier > 1 && <span className="block text-muted text-[11px]">单板 {r.qty}×{bomMultiplier}套</span>}
          </>
          const badge = <Badge tone={r.status === 'aligned' ? 'ok' : r.status === 'optional' ? 'active' : 'warn'}>{labels[r.status]}</Badge>
          const refs = <div className="flex gap-1 flex-wrap">
            {r.refs.slice(0, grid ? 6 : undefined).map(id => <button disabled={!board} key={id} className="font-mono rounded-md bg-soft px-2 py-1 text-active"
              onClick={e => { e.stopPropagation(); go(views[0], id) }}>{id}</button>)}
            {grid && r.refs.length > 6 && <span className="text-muted py-1">+{r.refs.length - 6}</span>}
          </div>
          const actions = <div className="flex items-center gap-1">
            <Shop code={r.lcsc} />
            <Button variant="outline" disabled={!board || !r.refs.length} className="text-xs px-2"
              onClick={e => { e.stopPropagation(); locate(r) }}>定位</Button>
          </div>
          return <div key={r.id} tabIndex={0} onClick={() => select(r.id)}
            onKeyDown={e => { if (e.target === e.currentTarget && e.key === 'Enter') select(r.id) }}
            role={grid ? 'listitem' : 'row'}
            className={cn('min-w-0 text-xs gap-2 cursor-pointer hover:border-brand',
              grid ? 'flex flex-col rounded-2xl bg-surface p-3 border hover:shadow-card' : 'bom-row items-center flex flex-wrap @3xl:grid hover:bg-soft')}>
            {grid ? <>
              <div className="relative">
                <PartPhoto code={r.lcsc} label={r.name} />
                <div className="pointer-events-none absolute left-2 top-2">{badge}</div>
                <div className="pointer-events-none absolute right-2 top-2 text-right bg-surface rounded-xl px-2 py-1 shadow-card">{quantity}</div>
              </div>
              <b className="font-mono font-bold text-sm truncate" title={r.name}>{r.name || '待确认器件'}</b>
              <div className="flex gap-2 items-center text-secondary">
                <span className="bg-subtle rounded-full px-2 py-1 truncate" title={r.footprint}>{r.footprint || '封装待查'}</span>
                · <code>{r.lcsc || '暂无编号'}</code>
              </div>
              {refs}
              {r.note && <p className="truncate text-muted" title={r.note}>{r.note}</p>}
              <div className="mt-auto border-t pt-2.5 flex items-center justify-between"><span className="text-muted">点击看详情</span>{actions}</div>
            </> : <>{refs}<div className="min-w-0"><b>{r.name}</b><p className="truncate text-muted">{r.note}</p></div>
              <code>{r.footprint}</code><div>{quantity}</div><code>{r.lcsc}</code>{badge}{actions}</>}
          </div>
        })}
        {!rows.length && <p className="p-6 text-muted">{parts.length ? '没有匹配的元件' : '暂无 BOM，可追加 / 同步 EDA 获取板件清单'}</p>}
      </div>
    </div>
  )
}
