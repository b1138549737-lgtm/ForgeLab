import { views, type AiStatus, type CopilotAction } from '../types/forgelab'
import { macroBoards } from './demoGeometry'
import type { ProjectSummary, ProjectDetail, AppConfig, Source } from '../types/forgelab'
import type { Bridge } from './bridge'
function part(
  ids: string,
  name: string,
  pkg: string,
  lcsc = '',
): ProjectDetail['bom_preview'][number] {
  const refs = ids.split(' ')
  return {
    refs,
    name,
    id: '',
    board: '',
    note: '',
    footprint: pkg,
    qty: refs.length,
    lcsc,
    status: lcsc ? 'aligned' : 'review',
  }
}
const passive = [
  part('R1 R2', '10kΩ', '0603', 'C25804'),
  part('C1 C2', '100nF', '0603', 'C14663'),
]
const usb = part('J1', 'USB Type-C', '16P')
const chip = part('U3', 'RP2040', 'QFN-56', 'C2040')
const fixtures = [
  {
    key: 'demo:macro',
    title: '3Plus 宏键盘',
    date: '2026-12-31',
    status: '已对齐 EDA',
    star: true,
    boards: [{ id: 'pcb_main', name: '主板' }, { id: 'pcb_disp', name: '显示板' }],
    overview_summary: '三键桌面快捷键盘，配有旋转编码器，支持快速调节音量。',
    risk_highlights: ['旋钮轴长要和面板厚度一起核对。'],
    bom_preview: [
      ...[
        passive[0],
        part('C13', '100nF', '0603', 'C14663'),
        part('L1', '功率电感', '3 × 3 mm'),
        part('D3', '指示灯', '0603'),
        { ...part('FPC1', '排线连接器', '0.5mm 12P', 'C2856808'), status: 'review' as const },
        part('U3', '控制芯片', 'QFN-24'),
        part('SW1 SW2 SW3', '机械轴座', 'MX'),
        part('EC1', '旋转编码器', 'EC11'),
      ].map(p => ({ ...p, board: 'pcb_main' })),
      ...[passive[1], part('FPC1', '排线连接器', '0.5mm 12P'), part('OLED1', '显示模块', '12P')]
        .map(p => ({ ...p, board: 'pcb_disp' })),
    ],
    sources: [
      { kind: 'author_note', title: '组装笔记', snippet: '先装低矮贴片件，再装轴座和旋钮。' },
      { kind: 'eda', title: '主板 · Rev B', snippet: '演示快照 · 双层板' },
    ],
  },
  {
    key: 'demo:split',
    title: '分体矮轴键盘',
    date: '2026-12-26',
    status: '待补充资料',
    star: false,
    boards: [
      { id: 'L', name: '左手板' },
      { id: 'R', name: '右手板' },
    ],
    overview_summary: '左右独立的小型键盘，采用矮轴和排线连接。',
    risk_highlights: ['排线触点方向待确认。'],
    bom_preview: ['L', 'R'].flatMap((id) =>
      [
        part('FPC1', '排线连接器', '0.5mm 12P'),
        id === 'L' ? chip : part('U1', 'IO 扩展', 'TSSOP-24'),
        part('SW1 SW2 SW3 SW4', '矮轴座', 'Choc'),
        ...passive,
      ].map((p) => ({ ...p, board: id })),
    ),
    sources: [
      { kind: 'attachment', title: '定位板尺寸图.dxf', snippet: '演示附件索引 · 左右镜像' },
    ],
  },
  {
    key: 'demo:core',
    title: 'CH32V003 核心板',
    date: '2026-12-18',
    status: '已对齐 EDA',
    star: false,
    boards: [{ id: 'main', name: '核心板' }],
    overview_summary: '基于 RISC-V 的入门开发板，板载状态灯与单线调试接口。',
    risk_highlights: ['核对芯片第一脚与丝印圆点。'],
    bom_preview: [
      part('U1', 'CH32V003F4P6', 'TSSOP-20', 'C5299905'),
      usb,
      part('D1', '绿色 LED', '0603'),
      ...passive,
    ],
    solder_count: 48,
    sources: [{ kind: 'link', title: '沁恒微电子', url: 'https://www.wch.cn/' }],
  },
]
export const defaults: AppConfig = {
  theme: 'light',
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
export const demos: ProjectSummary[] = fixtures.map(({ key, title, status, date, star }) => ({
  key,
  title,
  status_badge: status,
  status_tone: status === '已对齐 EDA' ? 'ok' : 'warn',
  date,
  star: read(key, star),
  cover: '',
  url: '',
  has_board: true,
  has_evidence: status === '已对齐 EDA',
  unreadable: false,
  pos: 0,
  verified: 0,
}))
function detail(key: string): ProjectDetail | undefined {
  const sample = fixtures.find((p) => p.key === key)
  const base = demos.find((p) => p.key === key)
  if (!sample || !base) return
  const geometry = key === "demo:macro" ? macroBoards : undefined
  const boards = sample.boards.map((b) => {
    const rows = sample.bom_preview.filter((r) => !r.board || r.board === b.id)
    return {
      ...b,
      bom_count: rows.length,
      ref_count: rows.flatMap((r) => r.refs).length,
      has_pads: !!geometry,
      has_3d: !!geometry,
    }
  })
  const bom_preview = sample.bom_preview.map((r, i) => {
    const b = boards.find((b) => b.id === r.board) ?? boards[0]
    return { ...r, id: b.id + ':' + i, board: b.name }
  })
  const sources: Source[] = sample.sources.map((s, i) => ({
    snippet: '',
    url: '',
    ...s,
    id: String(i),
    kind: s.kind as Source['kind'],
  }))
  return {
    ...base,
    boards,
    board_geometries: geometry,
    bom_preview,
    sources,
    overview_summary: sample.overview_summary,
    risk_highlights: sample.risk_highlights,
    read_only_warning: geometry ? '模拟板图与料号仅供交互演示，请勿据此采购或生产。' : '',
    stats: {
      board_count: boards.length,
      bom_group_count: bom_preview.length,
      pad_count: geometry ? Object.values(geometry).flatMap(g => Object.values(g.pads).flat()).length : sample.solder_count ?? 0,
      source_count: sources.length,
    },
  }
}
type Saved = { key: string; ids: string[]; date: string }
const library = () => read<Saved[]>('next-library', [])
function restore(entry: Saved): ProjectDetail {
  const sample = detail('demo:macro')!
  const boards = sample.boards.filter(b => entry.ids.includes(b.id))
  const bom_preview = sample.bom_preview.filter(p => entry.ids.includes(p.id.split(':')[0]))
  const board_geometries = Object.fromEntries(boards.map(b => [b.id, sample.board_geometries![b.id]]))
  const pad_count = Object.values(board_geometries).flatMap(g => Object.values(g.pads).flat()).length
  return {
    ...sample, key: entry.key, date: entry.date, title: sample.title + ' · 导入',
    star: read(entry.key, false), boards, bom_preview, board_geometries,
    stats: { ...sample.stats, board_count: boards.length, bom_group_count: bom_preview.length, pad_count }
  }
}
function persist(ids: string[], target?: string) {
  const entries = library()
  const old = entries.find(e => e.key === target)
  if (target && !old) return { ok: false as const, error: '目标项目不存在' }
  const key = target || 'next:' + crypto.randomUUID()
  const entry = { key, ids: [...new Set([...(old?.ids ?? []), ...ids])], date: new Date().toLocaleString() }
  const saved = write('next-library', [entry, ...entries.filter(e => e.key !== key)])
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

export const mock: Bridge = {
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
  async copilot_preview(p) {
    return {
      ok: true, preview: {
        endpoint: 'local://demo', model: ai.model,
        messages: [{ role: 'system', content: '演示板件 ' + p.board_id + ' · ' + p.selected_ref }, ...p.history, { role: 'user', content: p.question }]
      }
    }
  },
  async copilot_chat(p) {
    await new Promise(resolve => setTimeout(resolve, 450))
    const result = await mock.open_project(p.project_key)
    const project = result.ok ? result.project : undefined
    const parts = project?.bom_preview.filter(r => r.id.startsWith(p.board_id + ':')) ?? []
    const all = parts.flatMap(r => r.refs)
    const asked = all.filter(id => p.question.toUpperCase().split(/[^A-Z0-9_.+-]+/).includes(id))
    const first = asked[0] || p.selected_ref || all.find(r => !p.soldered_refs.includes(r)) || all[0]
    const part = parts.find(r => r.refs.includes(first))
    const refs = asked.length ? asked : part?.refs ?? []
    const actions: CopilotAction[] = []
    const review = parts.filter(r => r.status === 'review')
    const sourcing = /采购|筛|核对|BOM/i.test(p.question)
    const answer = sourcing
      ? '当前板有 ' + review.length + ' 组待核对元件。\n- 先核对封装和料号。\n- 再看选装标记及各板用量。'
      : part ? refs.join('、') + ' · ' + part.name + ' · ' + part.footprint + '\n1. 核对位号、封装和方向，先确认是否选装。\n2. 完成后放大检查焊点，再手动标记。\n' + (project?.risk_highlights[0] || '')
        : '当前没有匹配的位号，可以先查看采购清单。'
    if (refs.length) actions.push({ type: 'highlight_refs', refs, label: '高亮 ' + refs.join('、') })
    if (project?.board_geometries?.[p.board_id]) actions.push({ type: 'switch_view', view: views[0], mode_3d: true, label: '切到 3D 查看' })
    actions.push({ type: 'filter_bom', status: 'review', label: '在 BOM 筛选待核对' })
    if (refs.length && !sourcing) actions.push({ type: 'mark_soldered', refs, label: '标记已焊' })
    return { ok: true, mode: 'local', provider_label: '本机辅助', badge: '本机 · 演示数据', answer, actions }
  },
  async eda_scan() {
    return { ok: true, items: fixtures[0].boards.map(b => ({ id: b.id, title: b.name, project: fixtures[0].title, board: b.id })) }
  },
  async window_info() { return { ok: true, frameless: false, maximized } },
  async window_minimize() { return { ok: true } },
  async window_toggle_maximize() { maximized = !maximized; return { ok: true, maximized } },
  async window_close() { return { ok: true } },
  async eda_list_project_boards(sid) {
    const { title, boards } = fixtures[0]
    return { ok: true, project: title, active_uuid: sid, items: boards.map(b => ({ uuid: b.id, name: b.name })) }
  },
  async eda_import_active(sid, mode = 'active', target) {
    const ids = fixtures[0].boards.map(b => b.id)
    if (!ids.includes(sid)) return { ok: false, error: '会话已关闭' }
    return persist(mode === 'all' ? ids : [sid], target)
  },
  async import_local_board(_path, target) {
    return persist(['pcb_main'], target)
  },
  async delete_project(key) {
    const entries = library()
    if (!entries.some(e => e.key === key)) return { ok: false, error: '无法删除此项目' }
    return { ok: write('next-library', entries.filter(e => e.key !== key)) }
  },
  async export_bom_csv(key, boardId) {
    const entry = library().find(e => e.key === key)
    const project = entry ? restore(entry) : detail(key)
    if (!project) return { ok: false }
    const rows = project.bom_preview.filter(p => !boardId || p.id.startsWith(boardId + ':'))
    const data = [['板件', '位号', '器件', '封装', '数量', '立创编号'],
    ...rows.map(p => [p.board, p.refs.join(' '), p.name, p.footprint, String(p.qty), p.lcsc])]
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
    return { ok: true, status: 'demo', model, code, photo: 'data:image/svg+xml,' + encodeURIComponent(svg) }
  },
  async open_part_link(code) {
    if (!/^C[1-9]\d{0,9}$/.test(code)) return { ok: false }
    const url = 'https://www.lcsc.com/product-detail/' + code + '.html'
    window.open(url, '_blank', 'noopener,noreferrer')
    return { ok: true, url }
  },
  async health() {
    return {
      ok: true,
      version: '0.1.0',
      db_path: '',
      project_count: demos.length,
      preview: 'demo',
    }
  },
  async list_projects() {
    const saved = library().map(entry => {
      const { key, title, date, star } = restore(entry)
      return { ...demos[0], key, title, date, star, deletable: true, status_badge: '已保存 · 演示' }
    })
    return { ok: true, items: [...saved, ...demos], db_path: '' }
  },
  async open_project(key) {
    const entry = library().find(e => e.key === key)
    const project = entry ? restore(entry) : detail(key)
    return { ok: !!project, project }
  },
  async toggle_star(key) {
    const entry = library().find(e => e.key === key)
    const item = entry ? restore(entry) : demos.find((p) => p.key === key)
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
