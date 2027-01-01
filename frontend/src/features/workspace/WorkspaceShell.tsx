import { useEffect, useState } from 'react'
import { Group, Panel, Separator, usePanelRef } from 'react-resizable-panels'
import { Select } from '../../components/ui/Select'
import { ArrowLeft, Sparkles, Plus } from 'lucide-react'
import { isDemoProject } from '../../api/demo'
import { views } from '../../types/forgelab'
import { useProject, update } from '../../stores/useAppStore'
import { Button } from '../../components/ui/Button'
import { Preferences } from '../settings/SettingsModal'
import { CopilotPanel } from '../copilot/CopilotPanel'
import { BoardWorkspace } from './BoardWorkspace'
import { BomOverview } from './BomOverview'
import { FlashDebugView } from './FlashDebugView'
import { SourcesView } from './SourcesView'
const screens = [BoardWorkspace, BomOverview, FlashDebugView, SourcesView]
export function WorkspaceShell() {
  const { project, home, board, selectBoard, view, go, boardName, panel, loading, demo } =
    useProject()
  const Screen = screens[views.indexOf(view)]
  const [narrow, resize] = useState(() => innerWidth < 900)
  const ai = usePanelRef()
  useEffect(() => {
    const media = matchMedia('(width < 900px)')
    const sync = () => resize(media.matches)
    media.addEventListener('change', sync)
    return () => media.removeEventListener('change', sync)
  }, [])
  useEffect(() => {
    if (!narrow) {
      if (panel) ai.current?.expand()
      else ai.current?.collapse()
    }
  }, [narrow, panel, ai])
  return (
    <div className="relative flex h-full enter">
      <nav className="w-14 shrink-0 bg-surface border-r py-3 flex flex-col gap-2 items-center overflow-auto">
        <Button
          disabled={loading}
          title="返回首页"
          onClick={home}
        >
          <ArrowLeft size={19} />
        </Button>
        <div className="mt-auto" />
        <Preferences />
      </nav>
      <Group className="min-w-0 flex-1" orientation="horizontal">
        <Panel minSize="48%">
          <div className="h-full flex flex-col min-w-0">
            <header className="border-b bg-surface p-3 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 flex-wrap min-w-0 px-1">
                <h2 className="truncate font-semibold text-sm max-w-[220px]" title={project.title}>{project.title}</h2>
                {demo && <span className="text-xs text-muted shrink-0">演示</span>}
                {project.boards?.length > 1 ? <Select label="当前板件" value={board}
                  options={project.boards.map(b => [b.id, b.name])} onChange={selectBoard} /> : <span className="bg-subtle px-2 py-1 text-xs rounded-lg text-secondary">{boardName}</span>}
                {!isDemoProject(project.key) && <Button variant="active" className="text-xs" disabled={loading}
                  onClick={() => update({ importing: 'scan' })}><Plus size={14} />追加 / 同步 EDA</Button>}
              </div>
              <div className="flex items-center gap-2 min-w-0 ml-auto">
                <div className="flex flex-wrap p-1 rounded-xl bg-subtle">
                  {views.map((v) => (
                    <Button
                      key={v}
                      disabled={!board && v === views[0]}
                      data-tour={[undefined, 'tab-bom', 'tab-flash', 'tab-sources'][views.indexOf(v)]}
                      aria-pressed={v === view}
                      className={
                        'h-8 grow text-xs px-2 ' +
                        (v === view ? 'bg-surface text-active hover:bg-surface shadow-card' : '')
                      }
                      onClick={() => go(v)}
                    >
                      {v}
                    </Button>
                  ))}
                </div>
                <Button data-tour="btn-ai" variant={panel ? 'active' : 'outline'} aria-pressed={panel}
                  className="rounded-full text-xs" onClick={() => update({ panel: !panel })}>
                  <Sparkles size={15} />AI 助手
                </Button>
              </div>
            </header>
            {project.read_only_warning && (
              <p className="bg-caution text-warning text-xs p-2">{project.read_only_warning}</p>
            )}
            <main key={JSON.stringify([view, board])} className="p-4 flex-1 overflow-auto">
              <Screen />
            </main>
          </div>
        </Panel>
        {!narrow && <Separator disabled={!panel} className="split-line" />}
        {!narrow && <Panel className="overflow-hidden" panelRef={ai} collapsible minSize="280px" defaultSize="340px" maxSize="50%"
          onResize={size => { if (size.inPixels === 0 && panel) update({ panel: false }) }}>
          <div className="h-full overflow-hidden"><CopilotPanel key={board} /></div>
        </Panel>}
      </Group>
      {narrow && <CopilotPanel key={board} />}
    </div>
  )
}
