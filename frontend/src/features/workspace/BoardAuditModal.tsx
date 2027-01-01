import { isDemoProject } from '../../api/demo'
import { useEffect, useState } from 'react'
import { Crosshair, Sparkles } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { Modal } from '../../components/ui/Modal'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { useProject } from '../../stores/useAppStore'
import type { BoardAuditReport } from '../../types/forgelab'

const levels = ['error', 'warn', 'info'] as const
const labels = { error: '错误', warn: '警告', info: '提示' }
const tone = { error: 'error', warn: 'warn', info: 'active' } as const

export function BoardAuditModal({ close }: { close: () => void }) {
  const { project, board, boardName, askCopilot, applyCopilotAction, hasLocalApi, refs } = useProject()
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
  }, [project, board, attempt, hasLocalApi])
  return <Modal title={'板件体检 · ' + boardName} close={close}>
    {error ? <p role="alert">{error}<Button onClick={() => retry(attempt + 1)}>重试</Button></p> : !audit ?
      <p role="status" className="animate-pulse">正在核对 BOM 与焊盘…</p> : <>
        <div className="bg-soft rounded-2xl p-4 flex items-center gap-4 flex-wrap">
          <div className="text-active font-mono"><b className="text-4xl">{audit.score}</b> / 100</div>
          <div className="flex gap-1">{levels.map(level => <Badge key={level} tone={tone[level]}>{labels[level]} {audit.counts[level]}</Badge>)}</div>
          <p className="text-xs text-secondary">{audit.summary}</p>
        </div>
        <div className="max-h-[48vh] overflow-auto mt-3 space-y-2">
          {levels.flatMap(level => audit.findings.filter(f => f.severity === level).map(f => {
            const candidates = f.category === 'power' && !f.refs.length ? geo?.rails?.flatMap(r => r.related_refs) ?? [] : f.refs
            const targets = candidates.filter(ref => known.has(ref))
            return <article key={f.id} className="rounded-xl border p-3 space-y-2">
              <div className="flex items-center gap-2"><Badge tone={tone[level]}>{labels[level]}</Badge><b>{f.title}</b></div>
              <p className="text-xs leading-5 text-secondary">{f.detail}</p>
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
