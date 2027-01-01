import type { AiStatus, CopilotAction, ChatTurn } from '../types/forgelab'
import { create } from 'zustand'
import { ready, request } from '../api/bridge'
import { defaults, demos, mock, read, write } from '../api/demo'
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
  if (state.hasLocalApi && !state.demo && current.key?.startsWith('demo:')) return { past: [], future: [] }
  return { past: [...state.past.slice(-39), current], future: [] }
}
const emptyFocus = { bomQuery: '', bomStatus: '', highlightedRefs: [] as string[] }
let statusVersion = 0
type State = {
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
  loadDemo: () => void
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
  applyCopilotAction(action) {
    const s = get()
    const { project, board } = s
    if (!project || s.loading) return
    const geometry = project.board_geometries?.[board]
    if (action.type === 'switch_view' && views.includes(action.view)) {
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
    if (get().project) set({ ...checkpoint(get()), project: undefined, board: '', selectedRef: '', done: [], model: false })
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
        const api = state.demo ? mock : await ready
        project = (await request(api.open_project(dest.key))).project
        if (!project) throw Error('项目暂时无法打开')
      }
      const board = project?.boards.some(b => b.id === dest.board) ? dest.board : project?.boards[0]?.id ?? ''
      const reverse = [...(back ? state.future : state.past), page(state)]
      set({
        past: back ? stack.slice(0, -1) : reverse, future: back ? reverse : stack.slice(0, -1),
        ...emptyFocus, project, board, view: dest.view, model: dest.model, selectedRef: dest.selectedRef, grouped: dest.grouped,
        done: project ? read(progress(project.key, board), []) : []
      })
    } catch (e) { set({ notice: failure(e) }) }
    finally { set({ loading: false }) }
  },
  showModel(model) {
    const s = get()
    if (s.view !== views[0] || s.model !== model) set({ ...checkpoint(s), view: views[0], model })
  },
  async refresh() {
    const api = await ready
    const { items } = await request(api.list_projects())
    const switched = get().demo && api !== mock
    set({
      items, demo: api === mock, recent: items.slice(0, 5).map(p => p.key),
      ...(switched ? { past: [], future: [] } : {})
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
  },
  loadDemo: () => set({ demo: true, past: [], future: [], items: [...demos], recent: demos.map((p) => p.key) }),
  async open(key) {
    if (get().loading) return
    set({ loading: true })
    try {
      const api = get().demo ? mock : await ready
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
      view: views[0], done: read(progress(key, board), []),
      recent: [key, ...get().recent.filter(k => k !== key)].slice(0, 5)
    })
  },
  async star(key) {
    if (busy.has(key)) return
    busy.add(key)
    try {
      const api = get().demo ? mock : await ready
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
  go: (view, selectedRef = '') => set({ ...(view !== get().view ? checkpoint(get()) : {}), view, highlightedRefs: [], selectedRef, grouped: !!selectedRef && get().view === views[1] }),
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
export function useProject() {
  const s = useApp()
  const project = s.project!
  // Bridge 给每行分配「板件 ID:行号」，板件名称可以重复。
  const parts = boardParts(project, s.board)
  const refs = [...new Set(parts.flatMap((p) => p.refs ?? []))]
  const boardName = project.boards?.find((b) => b.id === s.board)?.name ?? '主板'
  return { ...s, project, parts, refs, boardName }
}

function boardParts(project: ProjectDetail, board: string) {
  return (project.bom_preview ?? []).filter(p => !board || p.id.slice(0, p.id.lastIndexOf(':')) === board)
}
export async function waitForSettings() {
  await saves
  if (privacyFailed) throw Error('隐私策略尚未保存，请在设置中重新选择后发送。')
}
