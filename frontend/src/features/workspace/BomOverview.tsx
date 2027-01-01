import { PartPhoto, Shop } from './PartPhoto'
import { Select } from '../../components/ui/Select'
import type { Part } from '../../types/forgelab'
import { useState } from 'react'
import { Sparkles, TriangleAlert, LayoutGrid, Rows3, LocateFixed } from 'lucide-react'
import { views } from '../../types/forgelab'
import { update, useProject } from '../../stores/useAppStore'
import { Card } from '../../components/ui/Card'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Badge } from '../../components/ui/Badge'
import { cn } from '../../lib/cn'
const labels = { aligned: '已对齐', review: '待核对', optional: '选装' }
export function BomOverview() {
  const { project: p, parts, go, board, bomQuery: query, bomStatus } = useProject()
  const status = bomStatus || 'all'
  const [grid, toggle] = useState(true)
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
      </Card>
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="mr-auto">采购清单</h2>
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
      </div>
      {parts.length < (p.boards.find((b) => b.id === board)?.bom_count ?? 0) && (
        <p className="text-muted text-xs">当前板件仅显示预览中的 {parts.length} 组元件</p>
      )}
      <div
        role={grid ? 'list' : 'table'}
        className={cn(
          grid ? 'grid gap-3 @md:grid-cols-2 @4xl:grid-cols-3' : 'border rounded-2xl bg-surface divide-y',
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
        {rows.map((r) => (
          <div
            key={r.id} onClick={() => locate(r)}
            role={grid ? 'listitem' : 'row'}
            className={cn(
              'text-xs items-center gap-2 cursor-pointer hover:bg-soft hover:border-brand',
              grid
                ? 'grid grid-cols-2 rounded-2xl bg-surface p-4 border'
                : 'bom-row flex flex-wrap @3xl:grid',
            )}
          >
            {grid && <PartPhoto key={r.lcsc} code={r.lcsc} label={r.name} />}
            <div className="flex gap-1 flex-wrap col-span-2 @3xl:col-auto">
              {[...new Set(r.refs)].map((id) => (
                <button
                  title={'定位 ' + id}
                  key={id}
                  className="font-mono rounded-md bg-soft px-2 py-1 text-active"
                  onClick={e => { e.stopPropagation(); go(views[0], id) }}
                >
                  {id}
                </button>
              ))}
            </div>
            <b className="font-mono">{r.name || '待确认器件'}</b>
            <code>{r.footprint || '—'}</code>
            <code>× {r.qty}</code>
            <code>{r.lcsc || '—'}</code>
            <div>
              <Badge
                tone={r.status === 'aligned' ? 'ok' : r.status === 'optional' ? 'active' : 'warn'}
              >
                {labels[r.status]}
              </Badge>
            </div>
            <div className="flex items-center justify-end">
              <Shop code={r.lcsc} />
              <Button title="定位板图" disabled={!r.refs.length} className="size-8 text-active px-1">
                <LocateFixed size={16} />
              </Button>
            </div>
          </div>
        ))}
        {!rows.length && <p className="p-6 text-muted">没有匹配的元件</p>}
      </div>
    </div>
  )
}
