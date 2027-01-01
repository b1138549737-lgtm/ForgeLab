import { EdaLocateButton } from './EdaLocateButton'
import { Select } from '../../components/ui/Select'
import { MultimeterPanel } from './MultimeterPanel'
import { BoardAuditModal } from './BoardAuditModal'
import { Stethoscope, Zap } from 'lucide-react'
import { lazy, Suspense, useLayoutEffect, useRef, useState } from 'react'
import { Check, CircuitBoard, FolderOpen, Flame, LocateFixed } from 'lucide-react'
import { update, useProject } from '../../stores/useAppStore'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { boardBounds, type Box } from './geometry'
import PcbCanvas2D from './PcbCanvas2D'

const PcbCanvas3D = lazy(() => import('./PcbCanvas3D'))

export function BoardWorkspace() {
  const { auditOpen: audit, solderAssist: assist, railId, probeStep, tracedNet, applyCopilotAction, board, boardName, project, parts, done, refs, highlightedRefs, focusVersion, model, showModel: setModel, selectedRef: ref, mark, grouped } = useProject()
  const geometry = project.board_geometries?.[board]
  const inspect = (auditOpen: boolean) => update({ auditOpen })
  const rails = geometry?.rails ?? []
  const rail = rails.find(r => r.id === railId)
  const nets = geometry?.nets ?? {}
  const names = Object.keys(nets)
  const stage = useRef<HTMLElement>(null)
  useLayoutEffect(() => {
    if (focusVersion) stage.current?.scrollIntoView({ block: 'nearest' })
  }, [focusVersion])
  const path = useRef<SVGPathElement>(null)
  const [bounds, measure] = useState<Box>()
  const [manual, clicked] = useState('')
  useLayoutEffect(() => {
    if (geometry && path.current) measure(boardBounds(geometry, path.current))
  }, [geometry])
  const part = parts.find(p => p.refs.includes(ref))
  const selected = highlightedRefs.length ? highlightedRefs : (grouped || assist) && part ? part.refs : ref ? [ref] : []
  const completed = new Set(done)
  const pending = parts.filter(p => p.refs.some(r => !completed.has(r)))
  const pendingSet = new Set(pending)
  const count = refs.filter(r => done.includes(r)).length
  const partial = parts.length < (project.boards.find(b => b.id === board)?.bom_count ?? 0)
  const located = geometry && ref && (Object.hasOwn(geometry.pads, ref) || geometry.components.some(c => c.ref === ref))
  const component = geometry?.components.find(c => c.ref === ref)
  const Canvas = model ? PcbCanvas3D : PcbCanvas2D

  function select(id: string, group = false) {
    clicked('')
    update({ highlightedRefs: [], selectedRef: id, grouped: group })
  }
  function choose(id: string) {
    clicked(id)
    update({ highlightedRefs: [], selectedRef: id, grouped: assist })
  }
  function advance(complete: boolean) {
    const index = part ? parts.indexOf(part) : -1
    const ordered = index < 0 ? parts : [...parts.slice(index + 1), ...parts.slice(0, index)]
    const next = ordered.find(p => pendingSet.has(p))
    if (complete && part) mark(part.refs)
    const id = next?.refs.find(r => !done.includes(r))
    if (id) select(id, true)
    else if (complete) update({ notice: '当前清单中的位号已全部标记' })
  }
  function toggleAssist() {
    if (railId || tracedNet) update({ railId: '', tracedNet: '' })
    update({ solderAssist: !assist })
    if (assist) update({ grouped: false })
    else if (part && pendingSet.has(part)) select(ref, true)
    else advance(false)
  }
  return <div className="flex flex-col gap-3 min-h-full">
    {audit && <BoardAuditModal close={() => inspect(false)} />}
    <div className="flex flex-wrap items-center gap-2">
      {names.length > 0 && <Select label="追踪走线" value={tracedNet ? 'net:' + tracedNet : 'off'}
        options={[['off', tracedNet ? '清除追踪' : '追踪走线'], ...names.map((n): [string, string] => ['net:' + n, n])]}
        onChange={v => v === 'off' ? update({ tracedNet: '' }) : applyCopilotAction({ type: 'trace_net', net: v.slice(4), label: '追踪' })} />}
      {geometry && <div className="flex rounded-xl bg-subtle p-1">
        {['2D', '3D'].map((text, i) => <Button data-tour={i ? 'btn-3d' : undefined} key={text} aria-pressed={model === !!i}
          className={model === !!i ? 'bg-surface shadow-card text-active h-7' : 'h-7'}
          onClick={() => { clicked(''); setModel(!!i) }}>{text}</Button>)}
      </div>}
      <Button data-tour="btn-meter" className="ml-auto text-xs px-2" variant={railId ? 'active' : 'outline'} aria-pressed={!!railId}
        onClick={() => railId ? update({ railId: '' }) : applyCopilotAction({ type: 'open_multimeter', rail_id: rails[0]?.id ?? '', label: '万用表排错' })}>
        <Zap size={15} className={rails.length ? 'text-ember' : 'text-muted'} />万用表排错
      </Button>
      <Button data-tour="btn-audit" className="text-xs px-2" variant="outline" onClick={() => inspect(true)}><Stethoscope size={15} />板件体检</Button>
      <Button data-tour="btn-assist" className="text-xs px-2" variant={assist ? 'active' : 'outline'} aria-pressed={assist}
        disabled={!refs.length} onClick={toggleAssist}><Flame size={16} />焊接辅助</Button>
    </div>
    {geometry?.warning?.trim() && geometry.warning.trim() !== '已读取 PCB 与 BOM，原理图连接须另行核对。' && <p className="text-xs text-warning">{geometry.warning}</p>}
    <section data-tour="board-stage" ref={stage} className={'relative isolate overflow-hidden stage bg-stage text-silk rounded-2xl flex-1 ' +
      (railId ? 'min-h-48' : 'min-h-80')}>
      {geometry ? <>
        <svg width="0" height="0" className="absolute" aria-hidden>
          <path ref={path} d={geometry.border} />
        </svg>
        {bounds && <Suspense fallback={<p className="p-6">正在加载 3D…</p>}>
          <Canvas tracedNet={nets[tracedNet]} activeProbe={!ref ? rail?.points[probeStep] : undefined} focusVersion={focusVersion} board={geometry} bounds={bounds} selected={selected} choose={choose}
            focus={!highlightedRefs.length && manual === ref ? undefined : ref} />
        </Suspense>}
      </> : <div className="p-6 text-center space-y-5">
        <h2>位号示意 · 暂无板图坐标</h2>
        <div className="flex justify-center gap-2 flex-wrap">
          <Button variant="primary" onClick={() => update({ importing: 'scan' })}><CircuitBoard size={16} />从嘉立创 EDA 读取当前板</Button>
          <Button variant="outline" onClick={() => update({ importing: 'local' })}><FolderOpen size={16} />导入板图快照</Button>
        </div>
        <div className="flex gap-2 flex-wrap justify-center">
          {refs.map(id => <button key={id} className="rounded-lg bg-panel border border-grid px-4 py-3 font-mono aria-pressed:border-copper aria-pressed:text-copper"
            aria-pressed={selected.includes(id)} onClick={() => choose(id)}>{id}</button>)}
        </div>
      </div>}
    </section>
    {railId && <MultimeterPanel key={railId} rail={rail} />}
    {(!railId || ref) && <Card className="p-4 space-y-3">
      <div className="flex flex-wrap gap-2 items-center">
        {ref ? <>
          <code className="bg-warm text-ember rounded-lg px-3 py-2 font-bold">{ref}</code>
          <div className="mr-auto">
            <b>{part?.name || component?.label || '暂无 BOM 信息'}</b>
            <p className="text-xs text-muted">{part?.footprint || '封装待核对'} · {part?.lcsc || '暂无料号'}
              {component && (component.side === 'B' ? ' · 背面' : ' · 正面')}
              {part?.status === 'optional' && ' · 选装'}</p>
            {geometry && !located && <p className="text-xs text-warning">板图中未找到该位号</p>}
            {part?.note && <p className="text-xs text-warning">{part.note}{part.noteSource && <span className="ml-2 text-muted">来源：{part.noteSource}</span>}</p>}
          </div>
          <EdaLocateButton designator={ref} boardName={boardName} />
          {part && <Button variant="outline" aria-pressed={done.includes(ref)} onClick={() => mark(ref)}>
            <Check size={15} />{done.includes(ref) ? '撤销已焊' : '标记已焊'}</Button>}
          {(assist || grouped) && part && <Button variant="primary" disabled={!pendingSet.has(part)}
            onClick={() => advance(true)}>标记本组已焊 · {part.refs.length}</Button>}
          {assist && pending.some(p => p !== part) && <Button onClick={() => advance(false)}>下一组</Button>}
        </> : <span className="flex gap-2 items-center text-secondary"><LocateFixed size={16} />点击位号或焊盘查看元件</span>}
      </div>
      {geometry && !!refs.length && <div className="flex flex-wrap max-h-20 overflow-auto gap-1">
        {refs.map(id => <button key={id} aria-pressed={selected.includes(id)} aria-current={ref === id}
          className="px-2 py-1 bg-subtle rounded-md text-xs font-mono aria-[current=true]:ring-1 ring-inset ring-copper aria-pressed:bg-warm aria-pressed:text-ember"
          onClick={() => select(id, !!grouped || assist)}>{done.includes(id) ? '✓ ' : ''}{id}</button>)}
      </div>}
      <div className="flex gap-3 items-center text-xs text-muted">
        {partial ? 'BOM 预览范围内的进度' : '本地焊接进度'}
        <progress aria-label="本地焊接进度" className="flex-1 min-w-0 h-1.5 accent-brand" value={count} max={refs.length || 1} />
        <code>{count} / {refs.length}</code>
      </div>
    </Card>}
  </div>
}
