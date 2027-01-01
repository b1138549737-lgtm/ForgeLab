import { isDemoProject, tutorialProject } from '../../api/demo'
import { useEffect, useState } from 'react'
import { Sparkles, X } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Select } from '../../components/ui/Select'
import { Input } from '../../components/ui/Input'
import { manualRail, useProject, update } from '../../stores/useAppStore'
import type { MultimeterVerdict, PowerRailPlan } from '../../types/forgelab'

export function MultimeterPanel({ rail }: { rail?: PowerRailPlan }) {
  const { board, project, probeStep, askCopilot, applyCopilotAction, hasLocalApi, selectedRef, refs } = useProject()
  const geometry = project.board_geometries?.[board]
  const choices = [...new Set([...refs, ...Object.keys(geometry?.pads ?? {}), ...(geometry?.components ?? []).map(c => c.ref)])]
  const [target, setTarget] = useState(selectedRef || choices[0] || '')
  const [expected, setExpected] = useState('3.3')
  const [label, namePoint] = useState('')
  const [values, write] = useState(() => rail?.points.map(() => '') ?? [''])
  function select(value: string) {
    setTarget(value)
    write([''])
  }
  useEffect(() => {
    if (!rail && selectedRef && selectedRef !== target) select(selectedRef)
  }, [selectedRef, rail])
  const [result, show] = useState<MultimeterVerdict>()
  const [error, fail] = useState('')
  const point = rail?.points[probeStep] ?? rail?.points[0]
  const rails = geometry?.rails?.filter(r => [1, 2].includes(r.points.length)) ?? []
  const demo = !hasLocalApi || isDemoProject(project.key)
  useEffect(() => {
    show(undefined)
    fail('')
    if (!rail && !target.trim()) return fail('请填写目标位号。')
    if (!rail && !(Number(expected) > 0 && Number(expected) <= 60)) return fail('预期电压必须大于 0 且不超过 60 V。')
    let live = true
    const timer = setTimeout(async () => {
      try {
        const api = await ready
        if (!live) return
        const { verdict } = await request(api.evaluate_multimeter({
          project_key: project.key, board_id: board,
          ...(rail ? { rail_id: rail.id, readings: values.map(v => v.trim() || null) } : {
            manual: { ref: target.trim(), net_label: label.trim() || '手动测点', expected_v: Number(expected), reading: values[0].trim() || null }
          }), ...(demo ? { demo_project: project } : {})
        }))
        if (!live) return
        show(verdict)
        if (rail?.points[verdict.next_step_index]) update({ probeStep: verdict.next_step_index })
      } catch (e) {
        if (live) fail(e instanceof Error && !(e instanceof TypeError) ? e.message : '无法评估读数，请检查桌面端版本。')
      }
    }, 300)
    return () => { live = false; clearTimeout(timer) }
  }, [values, project, board, rail, demo, target, label, expected])
  function change(index: number, value: string, quick = false) {
    const next = [...values]
    if (quick && index === 1 && !next[0].trim()) next[0] = '5.02 V'
    next[index] = value
    show(undefined)
    fail('')
    write(next)
    update({ probeStep: index, selectedRef: '', highlightedRefs: [] })
  }
  const status = result?.status
  const tone = status === 'ok' ? 'ok' : status === 'need_input' || status === 'out_of_range' ? 'warn' : 'error'
  const pad = (pin: PowerRailPlan['points'][number]['red']) => pin[0] + '.' + pin[1]
  return <Card className="p-4 space-y-3 @container">
    <div className="flex items-center flex-wrap gap-2">
      {rail && rails.length > 1 ? <Select label="电源轨" value={rail.id} options={rails.map(r => [r.id, r.title])}
        onChange={id => applyCopilotAction({ type: 'open_multimeter', rail_id: id, label: '切换电路' })} /> : <b>{rail?.title ?? '自由选点模式'}</b>}
      {!!rails.length && <Button variant="active" className="h-8 text-xs"
        onClick={() => applyCopilotAction({ type: 'open_multimeter', rail_id: rail ? manualRail : rails[0].id, label: '切换测量模式' })}>
        {rail ? '自由选点' : '自动电源轨'}
      </Button>}
      <Button title="关闭万用表" className="ml-auto size-7" onClick={() => update({ railId: '', probeStep: 0 })}><X size={16} /></Button>
    </div>
    {rail && point ? <>
      <div className={rail.points.length === 2 ? 'grid @md:grid-cols-2 gap-3' : 'grid'}>
        {rail.points.map((p, i) => <label key={p.id} className={'rounded-xl p-3 border ' + (probeStep === i ? 'bg-soft border-brand' : 'bg-canvas')}>
          <span className="flex justify-between flex-wrap gap-1 text-xs text-secondary">
            <span>{i + 1}/{rail.points.length} · {p.label.replace(/^测点\s*\d+\s*·\s*/, '')}</span>
            <code>{p.expected_min} – {p.expected_max} V</code>
          </span>
          <Input aria-label={p.label} placeholder={p.nominal.toFixed(2) + ' V'} value={values[i]}
            className="mt-2 w-full font-mono text-xl tabular-nums h-11" maxLength={24}
            onFocus={() => update({ probeStep: i, selectedRef: '', highlightedRefs: [] })}
            onChange={e => change(i, e.target.value)} />
        </label>)}
      </div>
      <div className="flex gap-2 flex-wrap items-center text-xs">
        <span className="rounded-lg bg-danger text-error font-semibold px-2 py-1">红 ＋ {pad(point.red)} ({point.net})</span>
        <span className="rounded-lg bg-stage text-silk px-2 py-1">黑 − {pad(point.black)} (GND)</span>
        <span className="text-muted">{point.face === 2 ? '背面' : '正面'} · 间距 {point.gap_mm} mm · 支持 V / mV</span>
      </div>
      {!demo && <p className="text-xs text-muted">{point.hint}</p>}
      {project.key === tutorialProject.key && rail.points.length === 2 &&
        <div className="flex flex-wrap gap-1">
          {['填正常输入 5.02V', '模拟输出偏低 0.85V', '模拟正常输出 3.31V'].map((text, i) =>
            <Button key={text} className="text-xs h-7 px-2" variant="outline"
              onClick={() => change(i ? 1 : 0, ['5.02 V', '0.85 V', '3.31 V'][i], true)}>{text}</Button>)}
        </div>}
    </> : <>
      {!rails.length && <p className="rounded-xl bg-soft p-3 text-active text-xs">当前板图未包含自动电源轨，已切换为自由选点模式</p>}
      <div className="grid gap-3 @md:grid-cols-2 text-xs text-secondary">
        <label>目标位号
          <Input className="mt-1 w-full" aria-label="目标位号" list="meter-refs" placeholder="如 C1 / U1" maxLength={64}
            value={target} onChange={e => select(e.target.value)} />
          <datalist id="meter-refs">{choices.map(ref => <option key={ref} value={ref} />)}</datalist>
        </label>
        <label>测点名称（可选）
          <Input className="mt-1 w-full" aria-label="测点名称" placeholder="如 +3V3" maxLength={64} value={label} onChange={e => namePoint(e.target.value)} />
        </label>
        <div>
          <label>预期电压（V）
            <Input className="mt-1 w-full" aria-label="预期电压" type="number" min="0" max="60" step="any" value={expected} onChange={e => setExpected(e.target.value)} />
          </label>
          <div className="flex gap-1 mt-2">
            {['3.3', '5', '12'].map(v => <Button key={v} className="px-3 h-7 text-xs" variant={v === expected ? 'active' : 'outline'}
              aria-pressed={v === expected} onClick={() => setExpected(v)}>{v}V</Button>)}
          </div>
        </div>
        <label>实测读数（V / mV）
          <Input className="mt-1 w-full" aria-label="实测读数" maxLength={24} placeholder="如 3.29 V 或 180 mV"
            value={values[0]} onChange={e => write([e.target.value])} />
        </label>
      </div>
      <p className="text-xs text-muted">请自行确认测点与地参考。更换位号时会清空读数。</p>
    </>}
    {error ? <p role="alert" className="text-error text-xs">{error}</p> : result ?
      <div role="status" className="border-t pt-3 space-y-2">
        <Badge tone={tone}>{result.title}</Badge>
        <p className="text-xs text-secondary leading-5">{result.summary}</p>
        <div className="flex gap-1 flex-wrap items-center">
          {result.suspect_refs.map(ref => <Button key={ref} className="rounded-full h-7 text-xs px-2 text-ember bg-warm"
            onClick={() => update(s => ({ selectedRef: ref, highlightedRefs: [ref], focusVersion: s.focusVersion + 1 }))}>看 {ref}</Button>)}
          <Button variant="primary" className="ml-auto text-xs" onClick={() => askCopilot(result.ai_prompt)}>
            <Sparkles size={14} />发给 AI 深入排查
          </Button>
        </div>
      </div> : <p className="text-xs text-muted" role="status">正在核对读数…</p>}
  </Card>
}
