import { isDemoProject } from '../../api/demo'
import { useEffect, useState } from 'react'
import { Crosshair, Sparkles } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { Modal } from '../../components/ui/Modal'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { acceptMeta, useProject } from '../../stores/useAppStore'
import type { BoardAuditReport } from '../../types/forgelab'

const levels = ['error', 'warn', 'info'] as const
const labels = { error: '错误', warn: '警告', info: '提示' }
const tone = { error: 'error', warn: 'warn', info: 'active' } as const

export function BoardAuditModal({ close }: { close: () => void }) {
  const { onboardingStep, projectMeta, project, board, boardName, askCopilot, applyCopilotAction, hasLocalApi, refs } = useProject()
  const [editing, edit] = useState('')
  const [reason, explain] = useState('')
  const [busy, lock] = useState(false)
  const [problem, report] = useState('')
  async function override(finding_key: string, active: boolean) {
    lock(true)
    report('')
    try {
      const { meta } = await request((await ready).set_audit_override({
        project_key: project.key, finding_key, active, board: boardName, reason: reason.trim()
      }))
      acceptMeta(project, meta)
      edit('')
      explain('')
      show(undefined)
    } catch (e) { report(e instanceof Error ? e.message : '无法更新核实记录') }
    finally { lock(false) }
  }
  const [audit, show] = useState<BoardAuditReport>()
  const [error, fail] = useState('')
  const [attempt, retry] = useState(0)
  const geo = project.board_geometries?.[board]
  const known = new Set([...refs, ...Object.keys(geo?.pads ?? {}), ...(geo?.components.map(c => c.ref) ?? [])])
  useEffect(() => {
    let live = true
    fail('')
    async function load() {
      const api = await ready
      const result = await request(api.run_board_audit({
        project_key: project.key, board_id: board,
        ...(!hasLocalApi || isDemoProject(project.key) ? { demo_project: project } : {})
      }))
      if (live) show(result.audit)
    }
    load().catch(e => { if (live) fail(e instanceof TypeError ? '请更新桌面端以使用板件体检。' : e.message) })
    return () => { live = false }
  }, [project, board, attempt, hasLocalApi, projectMeta])
  return <Modal title={'板件体检 · ' + boardName} close={close}>
    {onboardingStep === 3 && <Button className="mb-3" variant="active" onClick={close}>关闭体检，继续体验万用表 →</Button>}
    {error ? <p role="alert">{error}<Button onClick={() => retry(attempt + 1)}>重试</Button></p> : !audit ?
      <p role="status" className="animate-pulse">正在核对 BOM 与焊盘…</p> : <>
        <div className="bg-soft rounded-2xl p-4 flex items-center gap-4 flex-wrap">
          <div className="text-active font-mono"><b className="text-4xl">{audit.score}</b> / 100</div>
          <div className="flex gap-1">{levels.map(level => <Badge key={level} tone={tone[level]}>{labels[level]} {audit.counts[level]}</Badge>)}</div>
          {!!audit.counts.dismissed && <Badge tone="ok">已核实 {audit.counts.dismissed}</Badge>}
          {problem && <p role="alert" className="text-error">{problem}</p>}
          <p className="text-xs text-secondary">{audit.summary}</p>
        </div>
        <div className="max-h-[48vh] overflow-auto mt-3 space-y-2">
          {levels.flatMap(level => audit.findings.filter(f => f.severity === level).map(f => {
            const candidates = f.category === 'power' && !f.refs.length ? geo?.rails?.flatMap(r => r.related_refs) ?? [] : f.refs
            const targets = candidates.filter(ref => known.has(ref))
            return <article key={f.id} className={'rounded-xl border p-3 space-y-2 ' + (f.dismissed ? 'bg-canvas' : '')}>
              <div className="flex items-center gap-2">{f.dismissed ? <Badge tone="ok">已按资料核实</Badge> : <Badge tone={tone[level]}>{labels[level]}</Badge>}<b>{f.title}</b></div>
              <p className="text-xs leading-5 text-secondary">{f.detail}</p>
              {f.dismissed ? <div className="text-xs text-secondary break-words">
                依据来源：《{f.dismiss_source}》 · {f.dismiss_reason}
                <Button disabled={busy} className="text-xs" onClick={() => override(f.finding_key, false)}>撤销核实</Button>
              </div> : level !== 'info' && (editing === f.finding_key ?
                <div className="flex gap-2">
                  <input aria-label="核实原因" className="rounded-xl border bg-canvas px-3 min-w-0 flex-1" placeholder="填写核实原因或资料依据" maxLength={300}
                    value={reason} onChange={e => explain(e.target.value)} />
                  <Button variant="active" disabled={busy || !reason.trim()} onClick={() => override(f.finding_key, true)}>确认核实</Button>
                  <Button onClick={() => edit('')}>取消</Button>
                </div> : <Button className="text-xs h-7 text-active" onClick={() => { edit(f.finding_key); explain('') }}>手动标记已核实</Button>)}
              <code className="text-xs text-ember block">{f.refs.join(' · ')}</code>
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" disabled={!targets.length} className="text-xs h-8" onClick={() => {
                  close()
                  applyCopilotAction({ type: 'highlight_refs', refs: targets, label: f.title })
                }}><Crosshair size={14} />{targets.length ? '板图高亮' : '无对应位号'}</Button>
                <Button variant="active" className="text-xs h-8" onClick={() => {
                  close()
                  askCopilot([boardName + ' 体检', f.title, f.detail, f.refs.join('、'), '请给出处理建议。'].join(' · '))
                }}><Sparkles size={14} />问 AI 怎么处理</Button>
              </div>
            </article>
          }))}
        </div>
      </>}
  </Modal>
}
