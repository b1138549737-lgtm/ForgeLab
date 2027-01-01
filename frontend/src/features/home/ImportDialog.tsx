import { useEffect, useState } from 'react'
import { CircuitBoard, RefreshCw, FolderOpen } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { update, useApp } from '../../stores/useAppStore'
import { Modal } from '../../components/ui/Modal'
import { Button } from '../../components/ui/Button'
import type { EdaSession, EdaBoards, ProjectDetail } from '../../types/forgelab'

type Operation = { kind: 'scan' } | { kind: 'local' } | { kind: 'list'; sid: string } |
{ kind: 'import'; sid: string; mode: 'active' | 'all' }
type ImportResult = {
  project?: ProjectDetail
  saved?: boolean
  cancelled?: boolean
  imported_boards?: number
  skipped_boards?: string[]
}
const close = () => update({ importing: undefined })
export function ImportDialog() {
  const mode = useApp(s => s.importing)
  return mode && <SessionPicker key={mode} mode={mode} />
}

function SessionPicker({ mode }: { mode: 'scan' | 'local' }) {
  const current = useApp(s => s.project)
  const browser = !useApp(s => s.hasLocalApi)
  const existing = current?.key.startsWith('next:') ? current.key : ''
  const [append, setAppend] = useState(!!existing)
  const target = append ? existing : ''
  const [sessions, list] = useState<EdaSession[]>([])
  const [tree, boards] = useState<EdaBoards & { sid: string }>()
  const [op, run] = useState<Operation>({ kind: mode })
  const [busy, loading] = useState(true)
  const [error, fail] = useState('')
  const local = op.kind === 'local'
  const saving = local || op.kind === 'import'
  useEffect(() => {
    let live = true
    async function load() {
      loading(true)
      fail('')
      const api = await ready
      if (!live) return
      if (op.kind === 'scan') {
        boards(undefined)
        list([])
        const result = await request(api.eda_scan())
        if (live) list(result.items ?? [])
        return
      }
      if (op.kind === 'list') {
        const result = await request(api.eda_list_project_boards(op.sid), 30000)
        if (live) boards({ ...result, sid: op.sid })
        return
      }
      const result: ImportResult = op.kind === 'local'
        ? await request(api.import_local_board('', target), 300000)
        : await request(api.eda_import_active(op.sid, op.mode, target), 600000)
      if (!live) return
      if (result.cancelled) return close()
      if (!result.project) throw Error('未读到板图，请检查文件或当前 PCB 标签页。')
      const project = result.project
      const count = result.imported_boards ?? (target ? undefined : project.boards.length)
      const skipped = result.skipped_boards ?? []
      let notice = count === undefined ? '已导入板件' : '已导入 ' + count + ' 块板'
      notice += result.saved ? '并自动保存到本地' : '，未确认保存'
      if (skipped.length) notice += ' · 已跳过 ' + skipped.join('、')
      try { await useApp.getState().refresh() }
      catch { notice += ' · 项目列表刷新失败' }
      if (!live) return
      useApp.getState().enter(project)
      update({ notice })
    }
    load().catch(e => {
      if (live) fail(e instanceof TypeError ? '请更新桌面端以使用多板导入。' : e.message || '读取失败')
    }).finally(() => { if (live) loading(false) })
    return () => { live = false }
  }, [op])

  const items = tree?.items ?? []
  const title = target ? '向「' + current!.title + '」追加或同步' + (local ? '板图快照' : ' EDA 板件')
    : local ? '导入板图快照' : '嘉立创 EDA · 导入工程'
  return <Modal title={title} close={close} locked={saving && busy}>
    {browser && <p className="text-xs text-warning mb-3">浏览器演示 · 使用内置快照，保存在当前浏览器</p>}
    {busy ? <p role="status" className="animate-pulse text-active">{saving ? '正在导入，请等待完成…' : '正在读取…'}</p> :
      <div className="space-y-3">
        {existing && !local && <div className="rounded-xl bg-subtle p-3 space-y-1">
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" className="accent-brand" checked={append}
              onChange={e => setAppend(e.target.checked)} />追加 / 同步到当前项目
          </label>
          <p className="text-xs text-secondary">{append ? '同名板件将更新，其他板件保留。' : '将另存为新项目。'}</p>
        </div>}
        {error && <p role="alert" className="text-error">{error}</p>}
        {local ? <Button variant="outline" onClick={() => run({ kind: 'local' })}>重新选择</Button> :
          tree ? <>
            <p>检测到工程「{tree.title || tree.project}」共 {items.length} 块板</p>
            <div className="max-h-48 overflow-auto space-y-1">
              {items.map(item => <div key={item.uuid} className="flex gap-2 items-center p-3 rounded-xl bg-subtle">
                <CircuitBoard size={16} className="text-active" />{item.name}
                {tree.active_uuid === item.uuid && <span className="ml-auto text-xs text-active">当前激活</span>}
              </div>)}
            </div>
            {items.length > 10 && <p className="text-warning">整工程导入最多支持 10 块板，请改选当前板。</p>}
            <Button className="w-full" variant="primary" disabled={!items.length || items.length > 10}
              onClick={() => run({ kind: 'import', sid: tree.sid, mode: 'all' })}>导入全部板件（{items.length} 块）</Button>
            <Button className="w-full" variant="outline"
              onClick={() => run({ kind: 'import', sid: tree.sid, mode: 'active' })}>仅导入当前激活板</Button>
            <Button onClick={() => run({ kind: 'scan' })}>返回会话列表</Button>
          </> : <>
            {!sessions.length && <p className="text-secondary">请先打开嘉立创 EDA 专业版并激活 PCB 标签页</p>}
            {sessions.map(item => <button key={item.id} onClick={() => run({ kind: 'list', sid: item.id })}
              className="flex w-full items-center gap-3 text-left p-4 rounded-xl border hover:bg-soft hover:border-brand">
              <CircuitBoard className="text-active" /><span><b>{item.title || item.project || 'EDA 会话'}</b>
                <small className="block text-muted">{[item.project, item.board].filter(Boolean).join(' · ')}</small></span>
            </button>)}
            <Button variant="outline" onClick={() => run({ kind: 'scan' })}><RefreshCw size={14} />重新扫描</Button>
            <Button onClick={() => run({ kind: 'local' })}><FolderOpen size={15} />导入板图快照</Button>
          </>}
      </div>}
  </Modal>
}
