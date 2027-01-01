export interface HealthInfo {
  ok: boolean
  preview?: string
  db_path?: string
  project_count?: number
  version?: string
  error?: string
}
export interface AppConfig {
  onboarding_done?: boolean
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
export interface CustomSource {
  id: string; kind: 'note' | 'link' | 'file'; title: string; content: string; url: string; created_at: string
}
export interface AuditOverride {
  finding_key: string; board: string; reason: string; source_title: string; dismissed_at: string
}
export interface PartNote { note: string; source_title: string; updated_at: string }
export interface ProjectMeta {
  custom_sources: CustomSource[]
  audit_overrides: Record<string, AuditOverride>
  part_notes: Record<string, PartNote>
}
export interface PartPhotoInfo {
  status: string; code?: string; model?: string; brand?: string; package?: string
  datasheet_url?: string; photo?: string; url?: string
}
export interface Part {
  noteSource?: string
  board_id?: string
  optional?: boolean
  refs: string[]
  name: string
  footprint: string
  qty?: number | null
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
export type NetEnd = [string, string, number, number, number]
export interface BoardNet {
  name: string
  ends: NetEnd[]
  lines: [number, number, number, number, number][]
  vias: [number, number][]
}
export interface ProbePoint {
  id: string; label: string; net: string
  expected_min: number; expected_max: number; nominal: number
  red: NetEnd; black: NetEnd; gap_mm: number; face: number; hint: string
}
export interface PowerRailPlan {
  id: string; title: string; kind: string; ic: string
  related_refs: string[]; output_refs: string[]; points: ProbePoint[]
}
export interface BoardGeometry {
  nets?: Record<string, BoardNet>
  rails?: PowerRailPlan[]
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
  status_badge?: string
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
  | { type: 'dismiss_audit_finding'; finding_key: string; reason: string; source_title: string; label: string }
  | { type: 'update_part_note'; refs: string[]; note: string; source_title: string; label: string }
  | { type: 'open_multimeter'; rail_id: string; label: string }
  | { type: 'trace_net'; net: string; label: string }
  | { type: 'highlight_refs'; refs: string[]; label: string }
  | { type: 'switch_view'; view: View; mode_3d?: boolean; label: string }
  | { type: 'filter_bom'; query?: string; status?: '' | Part['status']; label: string }
  | { type: 'mark_soldered'; refs: string[]; label: string }

export interface CopilotImage {
  name: string
  data_url: string
  width: number
  height: number
  size_bytes: number
}
export interface CopilotChatPayload {
  image_data_url?: string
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
  trace?: string[]
  mode: 'online' | 'local'
  provider_label: string
  badge: string
  answer: string
  actions: CopilotAction[]
}
export type ChatTurn = { image?: CopilotImage; scope: string; question: string; reply: CopilotReply }

export interface FirmwareReport {
  file_name: string; size_bytes: number; sha256: string; format: string; format_valid: boolean
  family: string; arch: string; confidence: string; evidence: string
  board_mcu: { family: string; arch: string; ref: string; model: string } | null
  compat_status: 'match' | 'mismatch' | 'unknown'; compat_reason: string
  flash_guide: { method: string; wiring: string; steps: string[]; sample_command: string }
  error?: string; note?: string; block_count?: number; bits?: number; endian?: string
  e_machine?: number; e_entry?: number; base_address?: number; payload_bytes?: number
  flash_mode?: string; flash_size_mb?: number; min_rev?: number; complete?: boolean
  flash_files?: Record<string, { file_name: string; exists: boolean; size_bytes?: number; sha256?: string; family?: string }>
  flash_settings?: Record<string, string | null>
}
export interface FlashEnvironment {
  toolchains: { id: string; name: string; family: string; available: boolean; path_hint: string; guide: string }[]
  uf2_drives: { drive: string; label: string; model: string; board_id: string }[]
  status: string
}
export type StationAction = 'probe' | 'inspect' | 'backup' | 'restore' | 'update' | 'write'
export interface StationResult {
  cancelled?: boolean; device?: EspDevice; message?: string; details?: string[]; ticket?: string; done?: boolean
}
export interface MonitorSnapshot { lines: string[]; running: boolean | null; status: string }

export interface FirmwareCase { id: string; label: string; desc: string }
type CheckStatus = 'MATCH' | 'MISMATCH' | 'UNKNOWN'
export interface FirmwareCheckReport {
  case_id: string
  case_label: string
  overall: 'SCOPED_MATCH' | 'SIGNAL_CONFLICT' | 'FILE_MISMATCH' | 'UNKNOWN'
  evidence_kind: string
  file_status: CheckStatus
  file_reason: string
  expected_sha256: string | null
  actual_sha256: string | null
  build_status: string
  build_reason: string
  signal_checks: {
    signal: string
    status: CheckStatus | 'NOT_EVALUATED'
    diagram_gpio: number | null
    firmware_gpio: number | null
    reason: string
  }[]
  missing: string[]
  next_action_label: string
  summary: string
}
export interface SerialPortInfo { port: string; label: string; bluetooth: boolean }
export interface EspDevice {
  port: string
  chip: string
  revision: string
  mb: number
  psram: string
  version: string
}
export interface McpSnippet {
  command: string
  args: string[]
  config_json: string
  tools: { name: string; title: string; description: string; read_only: boolean }[]
}

export interface MultimeterPayload {
  project_key: string
  board_id: string
  demo_project?: ProjectDetail
  rail_id?: string
  readings?: (number | string | null)[]
  manual?: { ref: string; net_label: string; expected_v: number; reading: string | null }
}

export interface MultimeterVerdict {
  status: 'ok' | 'need_input' | 'fault_input' | 'fault_stage' | 'out_of_range'
  title: string; summary: string; suspect_refs: string[]; next_step_index: number
  active_point: ProbePoint | Omit<ProbePoint, 'red' | 'black' | 'face' | 'gap_mm'>; readings_v: (number | null)[]; ai_prompt: string
}
export interface BoardAuditReport {
  score: number; summary: string; counts: Record<'error' | 'warn' | 'info', number> & { dismissed?: number }
  findings: { finding_key: string; dismissed?: boolean; dismiss_reason?: string; dismiss_source?: string; dismissed_at?: string
    id: string; severity: 'error' | 'warn' | 'info'; category: string; title: string; detail: string; refs: string[]; board: string }[]
}
