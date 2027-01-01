import type { ProjectMeta, AiStatus, CopilotAction, ChatTurn } from '../types/forgelab'
import { create } from 'zustand'
import { ready, request } from '../api/bridge'
import { defaults, tutorialProject, isDemoProject, mock, read, write } from '../api/demo'
import {
  views,
  type AppConfig,
  type ProjectSummary,
  type ProjectDetail,
  type View,
} from '../types/forgelab'
type Page = { key?: string; board: string; view: View; model: boolean; selectedRef: string; grouped?: boolean }
function page({ project, board, view, model, selectedRef, grouped }: State): Page {
  return { key: project?.key, board, view, model, selectedRef, grouped }
}
function checkpoint(state: State) {
  const current = page(state)
  return { past: [...state.past.slice(-39), current], future: [] }
}
export const manualRail = '__manual__'
const resetTools = { solderAssist: false, auditOpen: false, railId: '', tracedNet: '', probeStep: 0 }
const emptyFocus = { ...resetTools, queuedQuestion: '', bomQuery: '', bomStatus: '', highlightedRefs: [] as string[] }
let statusVersion = 0
type State = {
  commandOpen: boolean
  bomMultiplier: number
  exporting: boolean
  exportCsv: () => Promise<void>
  auditOpen: boolean
  projectMeta?: ProjectMeta
  refreshProjectMeta: () => Promise<void>
  railId: string
  tracedNet: string
  probeStep: number
  queuedQuestion: string
  askCopilot: (question: string) => void
  bomQuery: string
  bomStatus: string
  highlightedRefs: string[]
  focusVersion: number
  aiStatus?: AiStatus
  refreshAiStatus: () => Promise<void>
  applyCopilotAction: (action: CopilotAction) => void
  chats: Record<string, ChatTurn[]>

  revision: number
  past: Page[]
  future: Page[]
  model: boolean
  home: () => void
  travel: (back: boolean) => Promise<void>
  showModel: (model: boolean) => void
  remove: (key: string) => Promise<void>
  refresh: () => Promise<void>
  importing?: 'scan' | 'local'
  grouped?: boolean
  enter: (project: ProjectDetail) => void
  loading: boolean
  demo: boolean
  hasLocalApi: boolean
  version: string
  notice: string
  settings: boolean | 'mcp'
  panel: boolean
  config: AppConfig
  items: ProjectSummary[]
  recent: string[]
  project?: ProjectDetail
  board: string
  view: View
  selectedRef: string
  done: string[]
  init: () => Promise<void>
  solderAssist: boolean
  welcomePrompt: boolean
  dismissWelcome: () => void
  onboardingStep: number | null
  startOnboarding: () => void
  setOnboardingStep: (step: number | null) => void
  finishOnboarding: () => void
  open: (key: string) => Promise<void>
  star: (key: string) => Promise<void>
  selectBoard: (board: string) => void
  go: (view: View, ref?: string) => void
  mark: (ref: string | string[]) => void
  save: (patch: Partial<AppConfig>) => void
}
let pendingConfig: Partial<AppConfig> = {}
let saves = Promise.resolve()
let privacyFailed = false
const busy = new Set<string>()
const progress = (key: string, board: string) => JSON.stringify(['solder', key, board])
const failure = (err: unknown) => (err instanceof Error ? err.message : '连接失败，请重试')
export const useApp = create<State>((set, get) => ({
  commandOpen: false, bomMultiplier: 1, exporting: false,
  async exportCsv() {
    const { project, board, bomMultiplier, exporting } = get()
    if (!project || exporting) return
    set({ exporting: true })
    try {
      const api = isDemoProject(project.key) ? mock : await ready
      const result = await request(api.export_bom_csv(project.key, board, '', bomMultiplier), 300000)
      if (!result.cancelled) set({ notice: result.path ? 'BOM 已导出至 ' + result.path : '已发起 BOM 下载' })
    } catch (e) { set({ notice: failure(e) }) }
    finally { set({ exporting: false }) }
  },
  async refreshProjectMeta() {
    const project = get().project
    const version = ++metaVersion
    if (!project) return
    try {
      const { meta } = await request((await ready).get_project_meta(project.key))
      if (version === metaVersion && get().project === project) set({ projectMeta: meta })
    } catch (e) {
      if (version === metaVersion) set({ notice: failure(e) })
    }
  },
  ...emptyFocus, chats: {}, focusVersion: 0,
  async refreshAiStatus() {
    const version = ++statusVersion
    try {
      const api = await ready
      const { status } = await request(api.get_ai_status())
      if (version === statusVersion) set({ aiStatus: status })
    } catch {
      if (version === statusVersion) set({ aiStatus: undefined })
    }
  },
  askCopilot(question) {
    set({ panel: true, queuedQuestion: question })
  },
  async applyCopilotAction(action) {
    const s = get()
    const { project, board } = s
    if (!project || s.loading) return
    if (!board && action.type !== 'filter_bom' && !(action.type === 'switch_view' && action.view !== views[0]))
      return set({ notice: '请先追加 / 同步 EDA，再使用板件工具。' })
    if (action.type === 'dismiss_audit_finding' || action.type === 'update_part_note') {
      try {
        const api = await ready
        if (get().project !== project || get().board !== board) return
        const source_title = action.source_title
        const result = action.type === 'dismiss_audit_finding'
          ? await request(api.set_audit_override({ project_key: project.key, board: project.boards.find(b => b.id === board)?.name,
              finding_key: action.finding_key, reason: action.reason, source_title, active: true }))
          : await request(api.set_part_note({ project_key: project.key, board_id: board, refs: action.refs, note: action.note, source_title }))
        acceptMeta(project, result.meta, action.type === 'dismiss_audit_finding'
          ? '已按《' + source_title + '》核实该项，体检得分已更新' : '已写入备注 · ' + action.refs.join('、'))
      } catch (e) { if (get().project === project) set({ notice: failure(e) }) }
      return
    }
    const geometry = project.board_geometries?.[board]
    if (action.type === 'open_multimeter' || action.type === 'trace_net') {
      const rails = geometry?.rails?.filter(r => [1, 2].includes(r.points.length)) ?? []
      const railId = action.type === 'trace_net' ? '' : action.rail_id === manualRail ? manualRail :
        rails.find(r => r.id === action.rail_id)?.id ?? rails[0]?.id ?? manualRail
      const tracedNet = action.type === 'trace_net' ? action.net : ''
      if (action.type === 'trace_net' && !Object.hasOwn(geometry?.nets ?? {}, tracedNet))
        return set({ notice: '当前板没有这条网络的走线数据。' })
      s.go(views[0], railId === manualRail ? s.selectedRef : '')
      set({ model: false, railId, tracedNet, probeStep: 0, focusVersion: s.focusVersion + 1 })
    } else if (action.type === 'switch_view' && views.includes(action.view)) {
      if (action.view === views[0] && geometry && typeof action.mode_3d === 'boolean') s.showModel(action.mode_3d)
      else s.go(action.view)
    } else if (action.type === 'filter_bom') {
      s.go(views[1])
      set({ bomQuery: action.query ?? '', bomStatus: action.status || '' })
    } else if (action.type === 'highlight_refs' || action.type === 'mark_soldered') {
      const known = new Set(boardParts(project, board).flatMap(p => p.refs))
      if (geometry && action.type === 'highlight_refs') {
        for (const c of geometry.components) known.add(c.ref)
        for (const ref of Object.keys(geometry.pads)) known.add(ref)
      }
      const refs = [...new Set(action.refs)].filter(ref => known.has(ref))
      if (!refs.length || refs.length !== new Set(action.refs).size) {
        set({ notice: '位号与当前板不匹配，请重新提问' })
        return
      }
      if (action.type === 'mark_soldered') {
        set({ notice: '已标记焊接 · ' + refs.join('、') })
        s.mark(refs)
      } else {
        s.go(views[0], refs[0])
        set({ highlightedRefs: refs, grouped: false, focusVersion: s.focusVersion + 1 })
      }
    }
    if (window.innerWidth < 900) set({ panel: false })
  },
  revision: 0, past: [], future: [], model: false,
  home() {
    if (get().project) set({ ...checkpoint(get()), ...emptyFocus, onboardingStep: null, project: undefined, board: '', selectedRef: '', done: [], model: false })
  },
  async travel(back) {
    const state = get()
    const stack = back ? state.past : state.future
    const dest = stack.at(-1)
    if (!dest || state.loading) return
    set({ loading: true })
    try {
      let project = state.project
      if (!dest.key) project = undefined
      else if (project?.key !== dest.key) {
        const api = isDemoProject(dest.key) ? mock : await ready
        project = (await request(api.open_project(dest.key))).project
        if (!project) throw Error('项目暂时无法打开')
      }
      const board = project?.boards.some(b => b.id === dest.board) ? dest.board : project?.boards[0]?.id ?? ''
      const reverse = [...(back ? state.future : state.past), page(state)]
      set({
        past: back ? stack.slice(0, -1) : reverse, future: back ? reverse : stack.slice(0, -1),
        ...emptyFocus, bomMultiplier: project === state.project ? state.bomMultiplier : 1,
        project, board, view: project && !board && dest.view === views[0] ? views[1] : dest.view, model: dest.model, selectedRef: dest.selectedRef, grouped: dest.grouped,
        done: project ? read(progress(project.key, board), []) : []
      })
    } catch (e) { set({ notice: failure(e) }) }
    finally { set({ loading: false }) }
  },
  showModel(model) {
    const s = get()
    if (s.view !== views[0] || s.model !== model) set({ ...checkpoint(s), view: views[0], model, ...resetTools })
  },
  async refresh() {
    const api = await ready
    const { items } = await request(api.list_projects())
    set({
      items, demo: api === mock, recent: items.slice(0, 5).map(p => p.key),
    })
  },
  async remove(key) {
    const state = get()
    if (state.loading || !state.items.some(p => p.key === key && p.deletable === true)) return
    set({ loading: true })
    try {
      await request((await ready).delete_project(key))
      set({
        chats: Object.fromEntries(Object.entries(state.chats).filter(([id]) => JSON.parse(id)[0] !== key)),
        items: state.items.filter(p => p.key !== key), past: state.past.filter(p => p.key !== key),
        future: state.future.filter(p => p.key !== key), notice: '项目已删除'
      })
      await get().refresh().catch(() => set({ notice: '项目已删除，列表刷新失败' }))
    } catch (e) { set({ notice: failure(e) }) }
    finally { set({ loading: false }) }
  },
  loading: true,
  demo: false,
  hasLocalApi: false,
  version: '',
  notice: '',
  settings: false,
  panel: window.innerWidth >= 900,
  config: defaults,
  items: [],
  recent: [],
  board: '',
  view: views[0],
  selectedRef: '',
  done: [],
  async init() {
    set({ loading: true, past: [], future: [], items: [], recent: [] })
    const api = await ready
    void get().refreshAiStatus()
    set({ demo: api === mock, hasLocalApi: api !== mock })
    await saves
    await Promise.all(
      [
        request(api.health()).then((h) => set({ version: h.version ?? '' })),
        request(api.get_app_config()).then((r) =>
          set({ config: { ...defaults, ...r.config, ...pendingConfig } }),
        ),
        request(api.list_projects()).then((r) =>
          set({ items: r.items, recent: r.items.slice(0, 5).map((p) => p.key) }),
        ),
      ].map((p) => p.catch((e) => set({ notice: failure(e) }))),
    )
    pendingConfig = {}
    set({ loading: false })
    set({ welcomePrompt: get().config.onboarding_done !== true && !get().project })
  },
  onboardingStep: null,
  welcomePrompt: false,
  dismissWelcome() {
    set({ welcomePrompt: false, notice: '已跳过，可随时在顶部「帮助 → 新手交互引导」开启' })
    get().save({ onboarding_done: true })
  },
  startOnboarding() {
    const s = get()
    const board = tutorialProject.boards[0].id
    set({
      ...checkpoint(s), ...emptyFocus, bomMultiplier: 1, project: tutorialProject, board,
      revision: s.revision + 1, view: views[0], model: false, selectedRef: '', grouped: false,
      done: read(progress(tutorialProject.key, board), []), importing: undefined,
      settings: false, panel: false, welcomePrompt: false, onboardingStep: 0,
    })
  },
  setOnboardingStep(step) {
    if (step === null) return set({ onboardingStep: null })
    const next = Math.max(0, Math.min(8, Math.trunc(step)))
    const back = next < (get().onboardingStep ?? 0)
    set({
      onboardingStep: next, auditOpen: next === 3 && get().auditOpen,
      ...(next <= 3 ? { view: views[0], railId: '', model: next === 2 && get().model } : {}),
      ...(next === 0 ? { selectedRef: '' } : {}),
      ...(back ? { view: views[Math.max(0, next - 5)], panel: false, solderAssist: false, grouped: false } : {}),
    })
  },
  finishOnboarding() {
    set({ onboardingStep: null })
    get().save({ onboarding_done: true })
  },
  async open(key) {
    if (get().loading) return
    set({ loading: true })
    try {
      const api = await ready
      const { project } = await request(api.open_project(key))
      if (!project) throw Error('项目暂时无法打开')
      get().enter(project)
    } catch (e) {
      set({ notice: failure(e) })
    } finally {
      set({ loading: false })
    }
  },
  enter(project) {
    const { key } = project
    const current = get()
    const keep = current.project?.key === key && project.boards.some(b => b.id === current.board)
    const board = keep ? current.board : project.boards?.[0]?.id ?? ''
    set({
      ...emptyFocus, revision: current.revision + 1,
      ...(keep && current.view === views[0] ? { future: [] } : checkpoint(current)), model: false, project, board, selectedRef: '', grouped: false, importing: undefined,
      bomMultiplier: 1, view: board ? views[0] : views[1], done: read(progress(key, board), []),
      recent: [key, ...get().recent.filter(k => k !== key)].slice(0, 5)
    })
  },
  async star(key) {
    if (busy.has(key)) return
    busy.add(key)
    try {
      const api = await ready
      const { star } = await request(api.toggle_star(key))
      if (typeof star === 'boolean')
        set({ items: get().items.map((p) => (p.key === key ? { ...p, star } : p)) })
    } catch (e) {
      set({ notice: failure(e) })
    } finally {
      busy.delete(key)
    }
  },
  selectBoard(board) {
    set({ ...checkpoint(get()), ...emptyFocus, model: false, board, grouped: false, selectedRef: '', done: read(progress(get().project!.key, board), []) })
  },
  go: (view, selectedRef = '') => set({ ...(view !== get().view ? checkpoint(get()) : {}), view, ...resetTools, highlightedRefs: [], selectedRef, grouped: !!selectedRef && get().view === views[1] }),
  mark(ref) {
    const { done, project, board } = get()
    const next = Array.isArray(ref) ? [...new Set([...done, ...ref])] : done.includes(ref) ? done.filter((x) => x !== ref) : [...done, ref]
    set({ done: next })
    if (!write(progress(project!.key, board), next)) set({ notice: '进度仅在本次打开时有效' })
  },
  save(patch) {
    if (get().loading) pendingConfig = { ...pendingConfig, ...patch }
    set({ config: { ...get().config, ...patch } })
    saves = saves
      .then(async () => {
        await request((await ready).save_app_config(patch))
        if (patch.ai_privacy_mode) privacyFailed = false
      })
      .catch(() => {
        if (patch.ai_privacy_mode) privacyFailed = true
        set({ notice: '设置未能保存到本地，请重试' })
      })
  },
}))
export const update = useApp.setState
let metaVersion = 0
export function acceptMeta(project: ProjectDetail, meta: ProjectMeta, notice = '') {
  if (useApp.getState().project !== project) return
  metaVersion++
  update({ projectMeta: meta, notice })
}
useApp.subscribe((s, prev) => {
  if (s.project !== prev.project || s.revision !== prev.revision) {
    update({ projectMeta: undefined })
    void s.refreshProjectMeta()
  }
})
export function useProject() {
  const s = useApp()
  const project = s.project!
  // Bridge 给每行分配「板件 ID:行号」，板件名称可以重复。
  const parts = boardParts(project, s.board).map(part => {
    const entries = part.refs.map(ref => ({ ref, value: s.projectMeta?.part_notes[s.board + ':' + ref.trim().toUpperCase()] }))
    const notes = entries.filter(e => e.value)
    if (!notes.length) return part
    const selected = notes.find(e => e.ref === s.selectedRef && s.view === views[0])
    const common = notes.length === entries.length && notes.every(e => e.value?.note === notes[0].value?.note)
    const note = selected?.value?.note ?? (common ? notes[0].value!.note : notes.map(e => e.ref + ' · ' + e.value!.note).join(' / '))
    return { ...part, note, noteSource: selected?.value?.source_title ?? [...new Set(notes.map(e => e.value!.source_title))].join('、') }
  })
  const refs = [...new Set(parts.flatMap((p) => p.refs ?? []))]
  const boardName = project.boards?.find((b) => b.id === s.board)?.name ?? (s.board ? '主板' : project.status_badge || '公开资料 · 待连 EDA')
  return { ...s, project, parts, refs, boardName }
}

function boardParts(project: ProjectDetail, board: string) {
  return (project.bom_preview ?? []).filter(p => !board || p.id.slice(0, p.id.lastIndexOf(':')) === board)
}
export async function waitForSettings() {
  await saves
  if (privacyFailed) throw Error('隐私策略尚未保存，请在设置中重新选择后发送。')
}
