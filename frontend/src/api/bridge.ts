import type { ProjectMeta, CustomSource, PartPhotoInfo, MultimeterPayload, MultimeterVerdict, BoardAuditReport } from '../types/forgelab'
import type { FirmwareReport, FlashEnvironment, StationAction, StationResult, MonitorSnapshot, FirmwareCase, FirmwareCheckReport, EspDevice, SerialPortInfo, McpSnippet } from '../types/forgelab'
import type { AiConfig, AiStatus, CopilotImage, CopilotChatPayload, CopilotReply } from '../types/forgelab'
import type { EdaBoards, EdaSession, AppConfig, HealthInfo, ProjectDetail, ProjectSummary } from '../types/forgelab'
import { mock } from './demo'
type Result<T> = Promise<({ ok: true } & T) | { ok: false; error?: string }>
export interface Bridge {
  inspect_firmware_file(payload: { file_path?: string; project_key?: string; board_id?: string; demo_project?: ProjectDetail }): Result<{ cancelled?: boolean; report?: FirmwareReport }>
  detect_flash_environment(): Result<FlashEnvironment>
  esp_station_action(payload: { action: StationAction; port: string; ticket?: string }): Result<StationResult>
  serial_monitor_start(port: string, baud?: number): Result<MonitorSnapshot>
  serial_monitor_poll(): Result<MonitorSnapshot>
  serial_monitor_stop(): Result<MonitorSnapshot>
  serial_monitor_clear(): Result<MonitorSnapshot>
  evaluate_multimeter(payload: MultimeterPayload): Result<{ verdict: MultimeterVerdict }>
  run_board_audit(payload: { project_key: string; board_id?: string; demo_project?: ProjectDetail }): Result<{ audit: BoardAuditReport }>
  run_firmware_check(caseId?: string): Result<{ cases: FirmwareCase[]; report: FirmwareCheckReport }>
  list_serial_ports(): Result<{ items: SerialPortInfo[]; notice?: string }>
  probe_esp_chip(port: string): Result<{ device?: EspDevice }>
  get_mcp_snippet(): Result<McpSnippet>
  get_ai_status(): Result<{ status: AiStatus }>
  save_ai_config(payload: AiConfig): Result<{ status: AiStatus; notice?: string }>
  import_public_url(url: string): Result<{ project?: ProjectDetail; saved?: boolean }>
  pick_copilot_image(): Result<{ cancelled?: boolean; image?: CopilotImage }>
  copilot_preview(payload: CopilotChatPayload): Result<{ preview: { endpoint: string; model: string; messages: unknown[] } }>
  copilot_chat(payload: CopilotChatPayload): Result<CopilotReply>
  eda_highlight_ref(ref: string, boardName?: string): Result<{ ref?: string; board?: string; matched?: number; message?: string }>
  eda_scan(): Result<{ items?: EdaSession[] }>
  window_info(): Result<{ frameless: boolean; maximized: boolean }>
  window_minimize(): Result<{}>
  window_toggle_maximize(): Result<{ maximized: boolean }>
  window_close(): Result<{}>
  eda_list_project_boards(sid: string): Result<EdaBoards>
  eda_import_active(sid: string, mode?: 'all' | 'active', targetProjectKey?: string): Result<{
    project?: ProjectDetail; imported_boards?: number; skipped_boards?: string[]; saved?: boolean
  }>
  import_local_board(filePath?: string, targetProjectKey?: string): Result<{
    cancelled?: boolean; project?: ProjectDetail; saved?: boolean
  }>
  delete_project(key: string): Result<{}>
  export_bom_csv(projectKey: string, boardId?: string, destPath?: string, multiplier?: number): Result<{ cancelled?: boolean; path?: string }>
  get_part_photo(lcscCode: string, label?: string): Result<PartPhotoInfo>
  open_external_url(url: string): Result<{ url?: string }>
  get_project_meta(key: string): Result<{ meta: ProjectMeta }>
  add_project_source(p: { project_key: string; kind: CustomSource['kind']; title: string; content?: string; url?: string }): Result<{ cancelled?: boolean; source?: CustomSource; meta?: ProjectMeta }>
  delete_project_source(key: string, id: string): Result<{ meta: ProjectMeta }>
  set_audit_override(p: { project_key: string; finding_key: string; board?: string; reason?: string; source_title?: string; active: boolean }): Result<{ meta: ProjectMeta }>
  set_part_note(p: { project_key: string; board_id: string; refs: string[]; note: string; source_title?: string }): Result<{ meta: ProjectMeta }>
  open_part_link(lcscCode: string): Result<{ url?: string }>
  health(): Promise<HealthInfo>
  list_projects(): Result<{ items: ProjectSummary[]; db_path: string }>
  open_project(key: string): Result<{ project?: ProjectDetail }>
  toggle_star(key: string): Result<{ star?: boolean }>
  get_app_config(): Result<{ config: AppConfig }>
  save_app_config(patch: Partial<AppConfig>): Result<{ config: AppConfig }>
}
declare global {
  interface Window {
    pywebview?: { api?: Bridge }
  }
}
export const ready = new Promise<Bridge>((resolve) => {
  const finish = () => {
    clearTimeout(timer)
    window.removeEventListener('pywebviewready', check)
    resolve(window.pywebview?.api ?? mock)
  }
  function check() {
    if (window.pywebview?.api) finish()
  }
  const timer = setTimeout(finish, 1500)
  window.addEventListener('pywebviewready', check)
  check()
})
export async function request<T extends { ok: boolean; error?: string }>(
  promise: Promise<T>, timeout = 12000,
): Promise<T & { ok: true }> {
  let timer: number | undefined
  try {
    const result = await Promise.race([
      promise,
      new Promise<never>((_, reject) => {
        timer = window.setTimeout(() => reject(Error('响应超时，请重试')), timeout)
      }),
    ])
    if (!result.ok) throw Error(result.error || '操作未完成，请重试')
    return Object.assign({}, result, { ok: true as const })
  } finally {
    clearTimeout(timer)
  }
}
