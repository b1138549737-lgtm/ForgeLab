import { Crosshair } from 'lucide-react'
import { useState } from 'react'
import { ready, request } from '../../api/bridge'
import { isDemoProject } from '../../api/demo'
import { Button } from '../../components/ui/Button'
import { update, useApp } from '../../stores/useAppStore'

type Props = {
  designator?: string
  boardName: string
  report?: (message: string) => void
}

export function EdaLocateButton({ designator, boardName, report }: Props) {
  const [busy, setBusy] = useState(false)
  const project = useApp(s => s.project)
  const board = useApp(s => s.board)
  function notify(notice: string) {
    const current = useApp.getState()
    if (current.project !== project || current.board !== board) return
    update({ notice })
    // 原生模态框会遮住全局提示，在详情内同步显示结果。
    report?.(notice)
  }
  async function locate() {
    if (busy || !project || !board || !designator) return
    if (isDemoProject(project.key))
      return notify('教程板为离线示例，导入真实嘉立创 EDA 工程后即可双向联动定位')
    setBusy(true)
    try {
      const api = await ready
      const res = await request(api.eda_highlight_ref(designator, boardName))
      notify(res.message || '已在嘉立创 EDA 定位 ' + designator)
    } catch (e) {
      notify(e instanceof TypeError ? '请更新桌面端以使用 EDA 定位' :
        e instanceof Error ? e.message : '嘉立创 EDA 定位失败，请重试')
    } finally { setBusy(false) }
  }
  return <Button variant="outline" className="text-xs px-2" disabled={busy || !board || !designator}
    aria-busy={busy} onClick={locate}>
    <Crosshair size={15} />{busy ? '正在定位…' : '在立创 EDA 中定位'}
  </Button>
}
