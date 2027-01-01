import { EdaLocateButton } from './EdaLocateButton'
import { useState } from 'react'
import { ready, request } from '../../api/bridge'
import { Modal } from '../../components/ui/Modal'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { acceptMeta, useProject } from '../../stores/useAppStore'
import type { Part } from '../../types/forgelab'
import { Shop, PartPhoto, openLink, usePartMedia } from './PartPhoto'

export function PartDetailModal({ part, close }: { part: Part; close: () => void }) {
  const { project, board, boardName, applyCopilotAction, askCopilot } = useProject()
  const { name, footprint, lcsc, refs, status } = part
  const media = usePartMedia(lcsc, name)
  const [draft, edit] = useState<string>()
  const [message, report] = useState('')
  const [busy, lock] = useState(false)
  function locate(ids: string[]) {
    close()
    applyCopilotAction({ type: 'highlight_refs', refs: ids, label: '定位' })
  }
  async function save() {
    lock(true)
    try {
      const { meta } = await request((await ready).set_part_note({ project_key: project.key, board_id: board, refs, note: draft?.trim() ?? '' }))
      acceptMeta(project, meta)
      report(draft?.trim() ? '已保存备注' : '已删除手写备注，恢复原始信息')
      edit(undefined)
    } catch (e) { report(e instanceof Error ? e.message : '保存失败') }
    finally { lock(false) }
  }
  return <Modal title={name || '元器件详情'} close={close}>
    <div className="space-y-3 text-sm break-words">
      <PartPhoto code={lcsc} label={name} />
      <div className="flex items-center gap-2">
        <Badge tone={status === 'aligned' ? 'ok' : 'warn'}>{{ aligned: '已对齐', review: '待核对', optional: '选装' }[status]}</Badge>
        <b>{part.qty == null ? '—' : '× ' + part.qty}</b><span className="text-secondary">{media?.model !== name && media?.model}</span>
      </div>
      <dl className="grid grid-cols-2 gap-3 rounded-xl bg-canvas p-3 text-xs">
        {[['品牌厂商', media?.brand], ['封装', footprint || media?.pkg], ['立创编号', lcsc], ['所属板件', boardName]].map(([key, value]) =>
          <div key={key}><dt className="text-muted mb-1">{key}</dt><dd>{value || '暂无'}
            {key === '立创编号' && lcsc && <button className="ml-2 text-active" onClick={async () => {
              try { await navigator.clipboard.writeText(lcsc); report('编号已复制') } catch { report('请手动复制编号') }
            }}>复制</button>}</dd></div>)}
      </dl>
      <div className="flex gap-1 flex-wrap items-center">
        {refs.map(ref => <Button disabled={!board} key={ref} className="h-7 px-2 text-xs font-mono" variant="active" onClick={() => locate([ref])}>{ref}</Button>)}
        <Button className="ml-auto text-xs" disabled={!board || !refs.length} onClick={() => locate(refs)}>在板图高亮全部</Button>
        <EdaLocateButton designator={refs[0]} boardName={boardName} report={report} />
      </div>
      <div className="flex gap-2 flex-wrap"><Shop code={lcsc} full />
        {media?.datasheetUrl && <Button variant="outline" className="text-xs" onClick={() => openLink(media.datasheetUrl)}>查看数据手册 PDF ↗</Button>}
      </div>
      <label className="block">工艺 / 采购备注
        {part.noteSource && <span className="ml-2 text-xs text-muted">来源：{part.noteSource}</span>}
        <textarea readOnly={!board} className="mt-2 block w-full bg-canvas rounded-xl p-3 border focus:border-brand" rows={3} maxLength={300}
          value={draft ?? part.note} onChange={e => edit(e.target.value)} />
      </label>
      <p className="text-xs text-muted">{board ? '保存将更新本组全部位号，清空可移除自定义备注。' : '同步 EDA 后可编辑板件备注。'}</p>
      {message && <p role="status" className="text-active">{message}</p>}
      <div className="flex justify-between gap-2 flex-wrap">
        <Button variant="outline" disabled={!board || busy || draft === undefined || !refs.length} onClick={save}>保存备注</Button>
        <Button variant="primary" onClick={() => { close(); askCopilot([name, footprint, refs.join('、'), '焊接时要注意什么？如何核对替代料？'].join(' · ')) }}>✦ 问 AI 焊接与替代料</Button>
      </div>
    </div>
  </Modal>
}
