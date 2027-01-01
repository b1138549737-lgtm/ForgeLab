export interface HealthInfo {
  ok: boolean
  preview?: string
  db_path?: string
  project_count?: number
  version?: string
  error?: string
}
export interface AppConfig {
  theme: 'light' | 'dark'
  ai_privacy_mode: 'summary_only' | 'full_context'
  dev_prompt_preview: boolean
}
export interface ProjectBase {
  key: string
  title: string
  star: boolean
  date: string
  cover: string
  url: string
}
export interface ProjectSummary extends ProjectBase {
  deletable?: boolean
  status_badge: string
  status_tone: 'ok' | 'warn' | 'info' | 'error'
  has_board: boolean
  has_evidence: boolean
  unreadable: boolean
  pos: number
  verified: number
}
export interface Board {
  id: string
  name: string
  ref_count: number
  bom_count: number
  has_pads: boolean
  has_3d: boolean
}
export interface Part {
  refs: string[]
  name: string
  footprint: string
  qty: number
  lcsc: string
  status: 'aligned' | 'review' | 'optional'
  board: string
  id: string
  note: string
}
export interface Source {
  id: string
  title: string
  kind: 'author_note' | 'link' | 'attachment' | 'eda'
  snippet: string
  url: string
}
export interface RealPad {
  pin: string; layer: number; x: number; y: number
  kind: 'RECT' | 'ELLIPSE' | 'OVAL' | 'ROUND'
  w: number; h: number; angle: number
  hole?: [string, ...number[]] | null
}
export interface BoardGeometry {
  border: string
  layers: Record<string, [number, string][]>
  pads: Record<string, RealPad[]>
  components: { ref: string; side: 'T' | 'B'; x: number; y: number; label: string }[]
  warning?: string
}
export interface EdaBoards {
  project?: string
  title?: string
  active_uuid?: string
  items?: { uuid: string; name: string }[]
}
export interface EdaSession { id: string; title: string; project?: string; board?: string }
export interface ProjectDetail extends ProjectBase {
  board_geometries?: Record<string, BoardGeometry>
  boards: Board[]
  overview_summary: string
  risk_highlights: string[]
  bom_preview: Part[]
  sources: Source[]
  read_only_warning: string
  stats: { board_count: number; bom_group_count: number; pad_count: number; source_count: number }
}
export const views = ['2D/3D 板图与焊接', '总览与采购 BOM', '烧录与调试', '项目资料'] as const
export type View = (typeof views)[number]

export interface AiPreset {
  id: string
  label: string
  default_base: string
  default_model: string
  supports_vault: boolean
}
export interface AiStatus {
  provider: string
  model: string
  base_url: string
  has_key: boolean
  key_source: 'local' | 'vault' | 'session' | 'none'
  vault_saved: Record<string, boolean>
  presets: AiPreset[]
}
export interface AiConfig {
  provider: string
  model: string
  base_url?: string
  api_key?: string
  remember_in_vault?: boolean
  clear_key?: boolean
}
export type CopilotAction =
  | { type: 'highlight_refs'; refs: string[]; label: string }
  | { type: 'switch_view'; view: View; mode_3d?: boolean; label: string }
  | { type: 'filter_bom'; query?: string; status?: '' | Part['status']; label: string }
  | { type: 'mark_soldered'; refs: string[]; label: string }

export interface CopilotChatPayload {
  project_key: string
  board_id: string
  question: string
  view: View
  selected_ref: string
  soldered_refs: string[]
  demo_project?: ProjectDetail
  history: { role: 'user' | 'assistant'; content: string }[]
}
export interface CopilotReply {
  mode: 'online' | 'local'
  provider_label: string
  badge: string
  answer: string
  actions: CopilotAction[]
}
export type ChatTurn = { scope: string; question: string; reply: CopilotReply }
