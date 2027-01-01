import { demoDiagnostics } from './demoDiagnostics'
import { pickBrowserImage } from './image'
import { views, type AiStatus, type CopilotAction } from '../types/forgelab'
import snapshot from './tutorialBoard.json'
import type { ProjectMeta, ProjectDetail, AppConfig } from '../types/forgelab'
import type { Bridge } from './bridge'

export const tutorialProject = snapshot as unknown as ProjectDetail
export const isDemoProject = (key: string) => key.startsWith('tutorial:') || key.startsWith('demo:')

export const defaults: AppConfig = {
  theme: 'light', onboarding_done: false,
  ai_privacy_mode: 'summary_only',
  dev_prompt_preview: false,
}
export function read<T>(key: string, fallback: T): T {
  try {
    return JSON.parse(localStorage.getItem('forge:' + key) ?? 'null') ?? fallback
  } catch {
    return fallback
  }
}
export function write(key: string, value: unknown) {
  try {
    localStorage.setItem('forge:' + key, JSON.stringify(value))
    return true
  } catch {
    return false
  }
}
function detail(key: string) {
  return key === tutorialProject.key ? tutorialProject : undefined
}
type Saved = { url?: string; key: string; ids: string[]; date: string }
const library = () => read<Saved[]>('tutorial-library', [])
function restore(entry: Saved): ProjectDetail {
  const sample = tutorialProject
  const boards = sample.boards.filter(b => entry.ids.includes(b.id))
  const publicOnly = !!entry.url && !boards.length
  const sources = entry.url ? [{ id: 'public:0', kind: 'link' as const, title: '公开项目页', url: entry.url, snippet: '浏览器模拟导入，未抓取网页' }] : sample.sources
  const bom_preview = publicOnly ? sample.bom_preview.slice(0, 5).map((p, i) => ({
    ...p, id: 'public:' + i, board: '公开资料', qty: i === 4 ? null : p.qty, status: 'review' as const,
  })) : sample.bom_preview.filter(p => entry.ids.includes(p.id.split(':')[0]))
  const board_geometries = Object.fromEntries(boards.map(b => [b.id, sample.board_geometries![b.id]]))
  const pad_count = Object.values(board_geometries).flatMap(g => Object.values(g.pads).flat()).length
  return {
    ...sample, key: entry.key, date: entry.date, title: sample.title + ' · 导入',
    ...(entry.url && { url: entry.url, title: '公开项目 · ' + new URL(entry.url).hostname,
      overview_summary: '模拟公开资料导入，以下为示例元件。可追加或同步 EDA 核对板件。',
      risk_highlights: ['公开资料与实际板件的版本及用量需独立核对。'] }),
    ...(publicOnly && { status_badge: '公开资料 · 待连 EDA' }),
    sources, star: read(entry.key, false), boards, bom_preview, board_geometries,
    stats: { ...sample.stats, source_count: sources.length, board_count: boards.length, bom_group_count: bom_preview.length, pad_count }
  }
}
function persist(ids: string[], target?: string, url?: string) {
  const entries = library()
  const old = entries.find(e => e.key === target)
  if (target && !old) return { ok: false as const, error: '目标项目不存在' }
  const key = target || 'next:' + crypto.randomUUID()
  const entry = { key, url: old?.url ?? url, ids: [...new Set([...(old?.ids ?? []), ...ids])], date: new Date().toLocaleString() }
  const saved = write('tutorial-library', [entry, ...entries.filter(e => e.key !== key)])
  if (!saved) return { ok: false as const, error: '浏览器存储空间不足，未保存项目' }
  return { ok: true as const, saved, imported_boards: ids.length, project: restore(entry) }
}
let maximized = false
let config = read('config', defaults)
const presets = [
  ['deepseek', 'DeepSeek 官方', 'deepseek-chat', 'https://api.deepseek.com/v1'],
  ['go', 'OpenCode Go', 'deepseek-v4.1-flash', 'https://opencode.ai/inference/go/openai/v1'],
  ['qwen', '通义千问', 'qwen-plus', 'https://dashscope.aliyuncs.com/compatible-mode/v1'],
  ['glm', '智谱 GLM', 'glm-4.7-flash', 'https://open.bigmodel.cn/api/paas/v4'],
  ['openai', 'OpenAI 或自定义兼容接口', 'gpt-4o-mini', 'https://api.openai.com/v1'],
].map(([id, label, default_model, default_base]) => ({
  id, label, default_model, default_base,
  supports_vault: id === 'deepseek' || id === 'go'
}))
let ai: AiStatus = {
  provider: presets[0].id, model: presets[0].default_model, base_url: presets[0].default_base,
  has_key: false, key_source: 'none', vault_saved: {}, presets,
}
const cases = [
  ['T1', '正确配套', 'A 版图纸与 A 版整包'],
  ['T2', '整包错版', 'B 版图纸与 A 版整包'],
  ['T2-recheck', '换包复查', 'B 版图纸与 B 版整包'],
  ['T3', '同名替换', '保留 B 版清单，替换同名 BIN'],
  ['T4', '缺少证据', '缺少判定引脚所需的构建证据'],
].map(([id, label, desc]) => ({ id, label, desc }))

export const previewMeta = (key: string) => read<ProjectMeta>('meta:' + key, { custom_sources: [], audit_overrides: {}, part_notes: {} })
function saveMeta(key: string, meta: ProjectMeta) {
  if (!write('meta:' + key, meta)) throw Error('浏览器存储空间不足，未保存')
  return { ok: true as const, meta }
}
function webUrl(value: string) {
  try {
    const u = new URL(value)
    return /^https?:$/.test(u.protocol) && !u.username && !u.password && u.hostname.includes('.') &&
      !/^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.|0\.)/i.test(u.hostname)
  } catch { return false }
}
const shop = (code: string) => 'https://so.szlcsc.com/global.html?k=' + encodeURIComponent(code)
let pendingFlash: { port: string; ticket: string } | undefined
let simulatedPort = ''
let logLines: string[] = []
let logIndex = 0
const stream = ['rst:0x1 (POWERON_RESET)', 'boot: SPI_FAST_FLASH_BOOT', 'I (322) wifi: starting', 'Brownout detector was triggered', 'rst:0xf (BROWNOUT_RESET)']
const snapshotLog = () => ({ ok: true as const, running: !!simulatedPort, lines: [...logLines],
  status: simulatedPort ? '模拟监视中 · ' + simulatedPort : '模拟监视已停止' })

export const mock: Bridge = {
  async inspect_firmware_file() {
    // 固定的 ESP 镜像头样本，只用于静态字段和摘要演示。
    const bytes = new Uint8Array(36)
    bytes.set([0xe9, 1, 2, 0x20])
    const digest = await crypto.subtle.digest('SHA-256', bytes)
    const sha256 = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('')
    return { ok: true, report: {
      file_name: 'esp32-header-demo.bin', size_bytes: bytes.length, sha256, format: 'bin', format_valid: true,
      family: 'ESP32', arch: 'Xtensa', confidence: 'declared', flash_mode: 'DIO', flash_size_mb: 4, min_rev: 0,
      board_mcu: { family: 'ESP32', arch: 'Xtensa', ref: 'U1', model: 'ESP32-WROOM-32E-N8' },
      evidence: '浏览器演示 · 固定教程板与模拟镜像头', compat_status: 'match',
      compat_reason: '示例镜像头与教程板 U1 都指向 ESP32，仅芯片系列相符。',
      note: '样本仅含镜像头，不能用于烧录。未读取本机文件。',
      flash_guide: { method: 'ESP32 · USB 串口', wiring: '按开发板说明确认 USB 数据接口与下载模式。',
        steps: ['只读识别设备，核对芯片及容量。', '另行取得完整工程清单并核实分区与备份。'],
        sample_command: 'esptool --chip esp32 flash-id' }
    } }
  },
  async detect_flash_environment() {
    return { ok: true, status: '演示环境 · 未扫描本机', uf2_drives: [],
      toolchains: ['esptool', 'STM32_Programmer_CLI', 'openocd', 'pyocd', 'st-flash', 'wlink', 'picotool'].map((name, i) => ({
        name, id: name, family: ['ESP32', 'STM32', 'STM32', 'STM32', 'STM32', 'CH32V', 'RP2040 / RP2350'][i],
        available: i % 3 === 0, path_hint: i % 3 === 0 ? name + '.exe' : '', guide: '演示环境 · 仅展示检测结果样式'
      })) }
  },
  async esp_station_action({ action, port, ticket }) {
    const prior = pendingFlash
    pendingFlash = undefined
    if (action === 'probe') return mock.probe_esp_chip(port)
    if (action === 'backup') return { ok: true, message: '模拟备份完成，未生成文件。' }
    if (action === 'write') {
      if (!ticket || ticket !== prior?.ticket || prior.port !== port) return { ok: false, error: '票据无效，请重新核对。' }
      return { ok: true, done: true, message: '模拟写入结束，未操作设备。' }
    }
    pendingFlash = { port, ticket: crypto.randomUUID() }
    return { ok: true, ticket: pendingFlash.ticket, message: '模拟核对 · SHA-256 摘要',
      details: [...(action === 'inspect' ? ['0x0000  bootloader.bin · c43d2094ab51', '0x8000  partitions.bin · 6c59a78edf71'] : []),
        '0x10000  application.bin · b604881ca7d0'] }
  },
  async serial_monitor_start(port, baud = 115200) {
    simulatedPort = port
    logIndex = 0
    logLines = ['演示串口 ' + port + ' · ' + baud]
    return snapshotLog()
  },
  async serial_monitor_poll() {
    if (simulatedPort) logLines = [...logLines.slice(-299), stream[logIndex++ % stream.length]]
    return snapshotLog()
  },
  async serial_monitor_stop() { simulatedPort = ''; return snapshotLog() },
  async serial_monitor_clear() { logLines = []; return snapshotLog() },
  async open_external_url(url) {
    if (!webUrl(url)) return { ok: false, error: '请输入公网 HTTP(S) 地址' }
    window.open(url, '_blank', 'noopener,noreferrer')
    return { ok: true, url }
  },
  async get_project_meta(key) { return { ok: true, meta: previewMeta(key) } },
  async add_project_source({ project_key, title, kind, content = '', url = '' }) {
    const meta = previewMeta(project_key)
    if (meta.custom_sources.length >= 50 || content.length > 8000 || title.length > 120)
      return { ok: false, error: '最多 50 条资料，标题限 120 字，正文限 8000 字' }
    if ((kind === 'link' || url) && !webUrl(url)) return { ok: false, error: '请填写有效的公网链接' }
    const source = { id: 'note:' + crypto.randomUUID().replaceAll('-', '').slice(0, 12), kind, title, content, url, created_at: new Date().toISOString() }
    meta.custom_sources.push(source)
    return { ...saveMeta(project_key, meta), source }
  },
  async delete_project_source(key, id) {
    const meta = previewMeta(key)
    meta.custom_sources = meta.custom_sources.filter(s => s.id !== id)
    return saveMeta(key, meta)
  },
  async set_part_note({ project_key, board_id, refs, note, source_title }) {
    if (!refs.length || note.length > 300 || refs.some(r => !r.trim() || r.includes(':'))) return { ok: false, error: '请核对位号和备注长度' }
    const meta = previewMeta(project_key)
    for (const ref of refs) {
      const key = board_id + ':' + ref.trim().toUpperCase()
      if (note.trim()) meta.part_notes[key] = { note, source_title: source_title || '用户手动备注', updated_at: new Date().toISOString() }
      else delete meta.part_notes[key]
    }
    return saveMeta(project_key, meta)
  },
  async set_audit_override({ project_key, finding_key, board = '', active, reason = '', source_title }) {
    const meta = previewMeta(project_key)
    if (active && (!reason.trim() || reason.length > 300)) return { ok: false, error: '请填写 1～300 字核实原因' }
    if (active) meta.audit_overrides[finding_key] = { finding_key, board, reason, source_title: source_title || '用户手动核实', dismissed_at: new Date().toISOString() }
    else delete meta.audit_overrides[finding_key]
    return saveMeta(project_key, meta)
  },
  ...demoDiagnostics,
  async run_firmware_check(id = 'T2') {
    const item = cases.find(c => c.id === id)
    if (!item) return { ok: false, error: '未知核对场景' }
    const conflict = id === 'T2', replaced = id === 'T3', missing = id === 'T4'
    // 取自 4A 离线模拟样例，仅用于浏览器演示。
    const a = '811fa6d9fe2e09b94c9ea7ac47d52ddcf9561ba677f1508e4008bdc87f11ec23'
    const b = 'cf17a88ef7487bddc319b3e3b44bbcb607623bec7c0bcd8570454747aa7e2c5d'
    const expected = id === 'T1' || conflict ? a : b
    const blocked = replaced || missing
    return {
      ok: true, cases, report: {
        case_id: id, case_label: item.label, evidence_kind: missing ? 'mixed' : 'simulated',
        overall: conflict ? 'SIGNAL_CONFLICT' : replaced ? 'FILE_MISMATCH' : missing ? 'UNKNOWN' : 'SCOPED_MATCH',
        expected_sha256: expected, actual_sha256: replaced ? a : expected,
        file_status: replaced ? 'MISMATCH' : 'MATCH',
        file_reason: replaced ? '文件名相同，实际字节与清单不符。' : '应用文件与随包清单的指纹一致。',
        build_status: missing ? 'UNKNOWN' : 'PORTABLE_CONSISTENT',
        build_reason: missing ? '缺少构建记录。' : '随包构建证据内部一致。',
        signal_checks: ['SDA', 'SCL'].map((signal, i) => ({
          signal, diagram_gpio: i ? 9 : id === 'T1' ? 8 : 10,
          firmware_gpio: blocked ? null : i ? 9 : id === 'T1' || conflict ? 8 : 10,
          status: missing ? 'UNKNOWN' : replaced ? 'NOT_EVALUATED' : conflict && !i ? 'MISMATCH' : 'MATCH',
          reason: blocked ? '当前文件无法关联到构建配置。' : conflict && !i ? '数据线使用了不同的引脚。' : '已查引脚一致。'
        })),
        missing: missing ? ['便携构建证据 portable-evidence.json'] : [],
        summary: conflict ? '指纹只能确认文件与清单一致。图纸的 SDA 接 GPIO10，整包却按 GPIO8 构建。' :
          replaced ? '文件已变化，无法沿用原清单推断引脚。' : missing ? '文件指纹通过，但缺少生效构建配置，无法判断引脚。' : '应用文件与两条已查信号一致，仍需确认其他连接。',
        next_action_label: conflict ? '向作者确认 B 版配套整包，再重新核对。' : replaced ? '重新获取完整发布包，保留原文件。' :
          missing ? '补齐同次构建的便携证据。' : '继续核对供电与其他外设连接。'
      }
    }
  },
  async list_serial_ports() {
    return {
      ok: true, items: [
        { port: 'COM3', label: 'USB Serial · S3', bluetooth: false },
        { port: 'COM5', label: 'USB Serial · C3', bluetooth: false },
        { port: 'COM8', label: 'Bluetooth', bluetooth: true }
      ]
    }
  },
  async probe_esp_chip(port) {
    if (!['COM3', 'COM5'].includes(port)) return { ok: false, error: '请选择模拟 USB 串口' }
    await new Promise(resolve => setTimeout(resolve, 380))
    const s3 = port === 'COM3'
    return {
      ok: true, device: {
        port, chip: s3 ? 'ESP32-S3' : 'ESP32-C3', revision: s3 ? 'v0.2' : 'v0.4',
        mb: s3 ? 16 : 4, psram: s3 ? '8 MB' : '未检测到', version: '5.1.0'
      }
    }
  },
  async get_mcp_snippet() {
    const command = 'python', args = ['-m', 'src.mcp_server']
    const tools = [
      ['analyze_public_project_url', '读取公开项目', '联网读取指定的公开工程页面。'],
      ['analyze_material_text', '整理资料', '离线整理项目说明和文件线索。'],
      ['check_firmware_compatibility', '核对固件配套', '离线核对文件指纹、SDA 与 SCL。'],
      ['eda_list_open_boards', '列出打开的 PCB', '查询嘉立创 EDA 会话与板件。'],
      ['eda_audit_board_bom', '审计多板 BOM', '检查同名异料、数量、料号与选装项。'],
      ['list_saved_workspaces', '列出本地项目', '查看本地项目标识和脱敏摘要。'],
    ].map(([name, title, description]) => ({ name, title, description, read_only: true }))
    return { ok: true, command, args, tools, config_json: JSON.stringify({ mcpServers: { forgelab: { command, args } } }, null, 2) }
  },
  async get_ai_status() { return { ok: true, status: ai } },
  async save_ai_config(p) {
    const preset = presets.find(item => item.id === p.provider)
    if (!preset) return { ok: false, error: '未知厂商' }
    const vault_saved = { ...ai.vault_saved }
    if (p.clear_key || p.api_key) vault_saved[p.provider] = !!(p.api_key && p.remember_in_vault && !p.clear_key)
    const has_key = !p.clear_key && !!(p.api_key || vault_saved[p.provider] || (ai.provider === p.provider && ai.has_key))
    ai = {
      provider: p.provider, model: p.model, base_url: p.base_url || preset.default_base, has_key,
      key_source: vault_saved[p.provider] ? 'vault' : has_key ? 'session' : 'none', vault_saved, presets
    }
    return { ok: true, status: ai, notice: '模拟配置已更新，本次演示不存储密钥、不联网' }
  },
  pick_copilot_image: pickBrowserImage,
  async import_public_url(url) {
    if (!URL.canParse(url) || new URL(url).protocol !== 'https:')
      return { ok: false, error: '请输入有效的 HTTPS 公开项目链接' }
    const page = new URL(url)
    if (/(^|\.)(pan\.baidu\.com|aliyundrive\.com|alipan\.com|pan\.quark\.cn|lanzou\w\.com)$/.test(page.hostname))
      return { ok: false, error: '不支持网盘链接，请粘贴公开项目页' }
    if (page.username || page.password || /\.(zip|rar|7z|exe|bin)$/i.test(page.pathname))
      return { ok: false, error: '请使用无需登录的公开网页链接' }
    return persist([], undefined, url)
  },
  async copilot_preview(p) {
    const meta = previewMeta(p.project_key)
    const context = {
      custom_sources: meta.custom_sources.slice(0, 10).map(s => ({ ...s, content: s.content.slice(0, 800) })),
      part_notes: Object.fromEntries(Object.entries(meta.part_notes).filter(([k]) => k.startsWith(p.board_id + ':'))),
    }
    return {
      ok: true, preview: {
        endpoint: 'local://demo', model: ai.model,
        messages: [{ role: 'system', content: '演示板件 ' + p.board_id + ' · ' + p.selected_ref + '\n' + JSON.stringify(context) }, ...p.history, { role: 'user', content: p.image_data_url ? [{ type: 'text', text: p.question }, { type: 'image_url', image_url: { url: '[已附 JPEG 图片]' } }] : p.question }]
      }
    }
  },
  async copilot_chat(p) {
    await new Promise(resolve => setTimeout(resolve, 450))
    if (p.image_data_url) return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '离线模拟',
      answer: '已收到图片。浏览器演示不执行视觉识别，无法据此判断供电或焊点状态。', actions: [], trace: [] }
    const result = await mock.open_project(p.project_key)
    const project = p.demo_project ?? (result.ok ? result.project : undefined)
    const parts = project?.bom_preview.filter(r => !p.board_id || r.id.startsWith(p.board_id + ':')) ?? []
    const all = parts.flatMap(r => r.refs)
    const asked = all.filter(id => p.question.toUpperCase().split(/[^A-Z0-9_.+-]+/).includes(id))
    const first = asked[0] || p.selected_ref || all.find(r => !p.soldered_refs.includes(r)) || all[0]
    const part = parts.find(r => r.refs.includes(first))
    const refs = asked.length ? asked : part?.refs ?? []
    const actions: CopilotAction[] = []
    const geometry = project?.board_geometries?.[p.board_id]
    const rail = geometry?.rails?.[0]
    const net = Object.keys(geometry?.nets ?? {}).find(n => p.question.toUpperCase().includes(n))
    const trace = ['读取当前板 BOM，共 ' + parts.length + ' 组', '核对相关位号与板图网络']
    const meta = previewMeta(p.project_key)
    const source = meta.custom_sources.find(s => p.question.includes('《' + s.title + '》'))
    if (source) {
      const targets = all.filter(r => source.content.toUpperCase().split(/[^A-Z0-9_.+-]+/).includes(r))
      if (targets.length) actions.push({ type: 'highlight_refs', refs: targets, label: '定位资料中的位号' })
      const answer = '《' + source.title + '》' + (source.content ? '记录了以下要点。\n' + source.content.slice(0, 400) : '尚无文字摘要，请补充链接中的装配要点。') +
        '\n离线预览未访问外链。请对照板图、封装和版本核实，确认后再标记。'
      return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '离线模拟', answer, actions, trace }
    }
    if (p.question.startsWith('请解读固件报告')) {
      return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '离线模拟', actions, trace,
        answer: '示例镜像头与教程板主控均指向 ESP32。这个 36 字节样本不包含完整应用，不能烧录。请向作者索取对应板版的完整工程清单和分区文件，再逐项核对。' }
    }
    if (/Brownout/i.test(p.question)) {
      if (rail) actions.push({ type: 'open_multimeter', rail_id: rail.id, label: '查看供电测点' })
      return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '离线模拟', actions, trace,
        answer: 'Brownout 提示欠压复位。请先核对供电来源、线缆和负载，再对照板图确认电源轨。日志无法单独确定故障器件。' }
    }
    if (/体检/.test(p.question)) {
      const issue = /跨板.*同名异料/.test(p.question) ? '跨板重复位号需要按板名分别比对封装、料号和数量，先不要合并采购。' :
        /间距/.test(p.question) ? '先核对封装尺寸和一脚方向，再放大检查相邻焊盘。' : '先在 BOM 中核对规格与封装，再对照板图位号，缺失的信息请向作者确认。'
      if (asked.length) actions.push({ type: 'highlight_refs', refs: asked, label: '定位 ' + asked.join('、') })
      actions.push({ type: 'switch_view', view: views[1], label: '打开 BOM' })
      return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '离线模拟', answer: issue, actions, trace }
    }
    if (rail && (net || /背光|黑屏|不亮|供电|升压|万用表|电压|排查|走线/.test(p.question))) {
      const target = net || rail.points.at(-1)?.net
      const route = target && geometry?.nets?.[target]
      actions.push({ type: 'open_multimeter', rail_id: rail.id, label: '打开万用表' })
      if (route) actions.push({ type: 'trace_net', net: target, label: '追踪 ' + target })
      if (asked.length) actions.push({ type: 'highlight_refs', refs: asked, label: '定位测点' })
      trace.push('核对 ' + rail.title + ' 的参考测点')
      const answer = (route ? target + ' 连接 ' + route.ends.map(e => e[0] + '.' + e[1]).join('、') + '。' : '') +
        (/输入供电异常/.test(p.question) ? '先复核输入供电与地参考，输入异常时暂不判断后级。' :
          /偏低|偏离|未明显升高/.test(p.question) ? '断电后核对器件方向、焊点和负载，单次读数不能证明芯片损坏。' :
          '请按图核对测点与地参考，其他电源轨仍需独立检查。')
      return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '离线模拟', answer, actions, trace }
    }
    const review = parts.filter(r => r.status === 'review')
    const sourcing = /采购|筛|核对|BOM/i.test(p.question)
    const answer = sourcing
      ? '当前板有 ' + review.length + ' 组待核对元件。\n- 先核对封装和料号。\n- 再看选装标记及各板用量。'
      : part ? refs.join('、') + ' · ' + part.name + ' · ' + part.footprint + '\n1. 核对位号、封装和方向，先确认是否选装。\n2. 完成后放大检查焊点，再手动标记。\n' + (project?.risk_highlights[0] || '')
        : '当前没有匹配的位号，可以先查看采购清单。'
    if (p.board_id && refs.length) actions.push({ type: 'highlight_refs', refs, label: '高亮 ' + refs.join('、') })
    if (project?.board_geometries?.[p.board_id]) actions.push({ type: 'switch_view', view: views[0], mode_3d: true, label: '切到 3D 查看' })
    actions.push({ type: 'filter_bom', status: 'review', label: '在 BOM 筛选待核对' })
    if (p.board_id && refs.length && !sourcing) actions.push({ type: 'mark_soldered', refs, label: '标记已焊' })
    return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '本机 · 演示数据', answer, actions, trace }
  },
  async eda_highlight_ref() {
    return { ok: false, error: '浏览器演示模式未连接桌面嘉立创 EDA，请在桌面端导入真实板件后使用。' }
  },
  async eda_scan() {
    return { ok: true, items: tutorialProject.boards.map(b => ({ id: b.id, title: b.name, project: tutorialProject.title, board: b.id })) }
  },
  async window_info() { return { ok: true, frameless: false, maximized } },
  async window_minimize() { return { ok: true } },
  async window_toggle_maximize() { maximized = !maximized; return { ok: true, maximized } },
  async window_close() { return { ok: true } },
  async eda_list_project_boards(sid) {
    const { title, boards } = tutorialProject
    return { ok: true, project: title, active_uuid: sid, items: boards.map(b => ({ uuid: b.id, name: b.name })) }
  },
  async eda_import_active(sid, mode = 'active', target) {
    const ids = tutorialProject.boards.map(b => b.id)
    if (!ids.includes(sid)) return { ok: false, error: '会话已关闭' }
    return persist(mode === 'all' ? ids : [sid], target)
  },
  async import_local_board(_path, target) {
    return persist([tutorialProject.boards[0].id], target)
  },
  async delete_project(key) {
    const entries = library()
    if (!entries.some(e => e.key === key)) return { ok: false, error: '无法删除此项目' }
    return { ok: write('tutorial-library', entries.filter(e => e.key !== key)) }
  },
  async export_bom_csv(key, boardId, _dest, multiplier = 1) {
    if (!Number.isInteger(multiplier) || multiplier < 1 || multiplier > 1000)
      return { ok: false, error: '制作套数须为 1 至 1000 的整数' }
    const entry = library().find(e => e.key === key)
    const project = entry ? restore(entry) : detail(key)
    if (!project) return { ok: false }
    const rows = project.bom_preview.filter(p => !boardId || p.id.startsWith(boardId + ':'))
    if (!rows.length) return { ok: false, error: '没有可导出的 BOM' }
    const data = [['板件', '位号', '器件', '封装', '数量', ...(multiplier > 1 ? ['总采购量(×' + multiplier + '套)'] : []), '立创编号'],
    ...rows.map(p => [p.board, p.refs.join(' '), p.name, p.footprint, String(p.qty ?? ''),
      ...(multiplier > 1 ? [p.qty == null ? '' : String(p.qty * multiplier)] : []), p.lcsc])]
    const csv = data.map(row => row.map(v => '"' + v.replaceAll('"', '""') + '"').join(',')).join('\r\n')
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }))
    link.download = 'ForgeLab-' + (boardId || 'BOM') + '.csv'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 30000)
    return { ok: true }
  },
  async get_part_photo(code, model) {
    const color = code === 'C14663' ? '#b78148' : '#252b36'
    const pins = Array.from({ length: 12 }, (_, i) => '<rect x="' + (63 + i * 10) + '" y="20" width="5" height="36" fill="#daa452"/>').join('')
    const body = code === 'C2856808'
      ? pins + '<rect x="44" y="43" width="152" height="46" rx="5" fill="#cfd5e1"/><path d="M52 60h136v22H52Z" fill="#303746"/>'
      : '<rect x="56" y="30" width="128" height="60" rx="6" fill="#aeb8cb"/><rect x="80" y="30" width="80" height="60" fill="' + color + '"/>'
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 120"><g transform="rotate(-15 120 60)">' + body + '</g></svg>'
    return { ok: true, status: 'demo', model, code, brand: '', package: '', datasheet_url: '', url: shop(code), photo: 'data:image/svg+xml,' + encodeURIComponent(svg) }
  },
  async open_part_link(code) {
    if (!/^C[1-9]\d{0,9}$/.test(code)) return { ok: false }
    const url = shop(code)
    window.open(url, '_blank', 'noopener,noreferrer')
    return { ok: true, url }
  },
  async health() {
    return {
      ok: true,
      version: '0.1.0',
      db_path: '',
      project_count: library().length,
      preview: 'demo',
    }
  },
  async list_projects() {
    const saved = library().map(entry => {
      const { key, title, date, star, status_badge, boards, url } = restore(entry)
      return { cover: '', url, status_tone: status_badge ? 'warn' as const : 'info' as const, has_board: !!boards.length,
        has_evidence: false, unreadable: false, pos: 0, verified: 0, key, title, date, star, deletable: true, status_badge: status_badge || '已保存 · 演示' }
    })
    return { ok: true, items: saved, db_path: '' }
  },
  async open_project(key) {
    const entry = library().find(e => e.key === key)
    const project = entry ? restore(entry) : detail(key)
    return { ok: !!project, project }
  },
  async toggle_star(key) {
    const entry = library().find(e => e.key === key)
    const item = entry ? restore(entry) : undefined
    if (!item) return { ok: false }
    if (!write(key, !item.star)) return { ok: false, error: '当前浏览器无法保存收藏' }
    item.star = !item.star
    return { ok: true, star: item.star }
  },
  async get_app_config() {
    return { ok: true, config }
  },
  async save_app_config(patch) {
    config = { ...config, ...patch }
    return { ok: write('config', config), config }
  },
}
