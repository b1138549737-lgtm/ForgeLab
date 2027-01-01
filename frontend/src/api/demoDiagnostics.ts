import { previewMeta } from './demo'
import type { Bridge } from './bridge'
import type { BoardAuditReport, MultimeterVerdict } from '../types/forgelab'

function volts(value: number | string | null) {
  if (value == null || !String(value).trim()) return null
  const match = String(value).trim().match(/^([+-]?(?:\d{1,6}(?:\.\d{1,8})?|\.\d{1,8}))\s*(mv|v|毫伏|伏)?$/i)
  if (!match) throw Error('请填写有效电压，例如 3.29 V 或 180 mV')
  return Number(match[1]) / (/^(mv|毫伏)$/i.test(match[2]) ? 1000 : 1)
}

export const demoDiagnostics: Pick<Bridge, 'evaluate_multimeter' | 'run_board_audit'> = {
  async evaluate_multimeter(p) {
    const manual = p.manual
    const rails = p.demo_project?.board_geometries?.[p.board_id]?.rails ?? []
    const rail = rails.find(r => !p.rail_id || r.id === p.rail_id)
    if (!manual && (p.readings?.length ?? 0) > (rail?.points.length ?? 0))
      return { ok: false, error: '读数数量超过可用测点。' }
    if (manual || rail?.points.length === 1) {
      const v = manual?.expected_v ?? rail?.points[0].nominal
      if (!v || v <= 0 || v > 60) return { ok: false, error: '预期电压必须大于 0 且不超过 60 V。' }
      const ref = manual ? manual.ref.trim() : rail!.points[0].red[0]
      const net = manual?.net_label.trim()
      if (!ref || (manual && !net)) return { ok: false, error: '请填写目标位号和测点名称。' }
      const point = net ? {
        id: 'manual', label: net, net, nominal: v, hint: '手动测点，请自行确认地参考。',
        expected_min: v === 3.3 ? 3 : Number((v * .9).toFixed(8)),
        expected_max: v === 3.3 ? 3.6 : Number((v * 1.1).toFixed(8)),
      } : rail!.points[0]
      const value = volts(manual ? manual.reading : p.readings?.[0] ?? null)
      const { expected_min: low, expected_max: high } = point
      const [status, title]: [MultimeterVerdict['status'], string] =
        value === null ? ['need_input', '请输入测点电压'] :
        value < 0 || value > 60 ? ['out_of_range', '检查极性、档位和单位'] :
        value >= low && value <= high ? ['ok', '该测点接近预期，其他电源轨仍需独立核对'] :
        ['fault_stage', '测点电压偏离预期，复核供电、地参考及负载']
      const summary = '离线模拟。' + ref + ' ' + point.net + ' 参考 ' + low + '～' + high +
        ' V，读数 ' + (value === null ? '未填' : value + ' V') + '。'
      return { ok: true, verdict: { status, title, summary, suspect_refs: [ref], next_step_index: 0,
        active_point: point, readings_v: [value], ai_prompt: summary + title + '。请给出下一步排查建议。' } }
    }
    if (rail?.points.length !== 2) return { ok: false, error: '未找到可用测点，请使用手动模式。' }
    const readings_v = rail.points.map((_, i) => volts(p.readings?.[i] ?? null))
    const points = rail.points, titleText = rail.title
    function result(status: MultimeterVerdict['status'], title: string, detail: string, refs: string[], index: number) {
      const summary = '离线模拟 · ' + detail
      const ai_prompt = titleText + '，模拟读数（V）为 ' + readings_v.map(v => v ?? '未填').join('、') + '。' + title + '。' + summary + ' 请结合 ' + refs.join('、') + ' 给出排查建议。'
      return { ok: true as const, verdict: { status, title, summary, suspect_refs: refs, ai_prompt, readings_v, next_step_index: index, active_point: points[index] } }
    }
    const invalid = readings_v.findIndex(v => v !== null && (!Number.isFinite(v) || v < 0 || v > 60))
    if (invalid >= 0) return result('out_of_range', '读数超出范围', '请核对单位、档位、地参考和极性。', [], invalid)
    for (const [i, point] of rail.points.entries()) {
      const v = readings_v[i]
      if (v === null) return result('need_input', i ? '输入正常，请录入输出电压' : '请录入输入供电', point.hint, [point.red[0]], i)
      if ((!i && v < .2) || v < point.expected_min || v > point.expected_max) {
        if (!i) return result('fault_input', '输入供电异常', '请先核对上游供电，暂不判断输出。', [point.red[0], rail.ic].filter(Boolean), 0)
        return result('fault_stage', v < point.nominal * .5 ? (rail.kind === 'boost' ? '输入正常，但输出未明显升高' : '输出明显偏低') : '输出电压偏离预期范围',
          '断电后复核装配与负载，单次读数不能证明芯片损坏。', rail.related_refs, 1)
      }
    }
    return result('ok', '两级供电测点接近预期', '继续核对排线接触与固件初始化。', rail.output_refs, 1)
  },
  async run_board_audit({ demo_project: project, board_id }) {
    const board = project?.boards.find(b => b.id === (board_id || project.boards[0]?.id))
    if (!project || !board) return { ok: false, error: '未找到当前板' }
    const geometry = project.board_geometries?.[board.id]
    const findings: BoardAuditReport['findings'] = []
    function add(severity: 'error' | 'warn' | 'info', category: string, title: string, detail: string, refs: string[]) {
      findings.push({ finding_key: '', id: String(findings.length), severity, category, title, detail, refs: [...new Set(refs)].sort(), board: board!.name })
    }
    const seen = new Map<string, number>()
    const variants = new Map<string, { boards: Set<string>; signatures: Set<string> }>()
    const optional: string[][] = []
    for (const row of project.bom_preview) {
      const id = row.board_id || row.id.slice(0, row.id.lastIndexOf(':'))
      const name = project.boards.find(b => b.id === id)?.name || row.board || board.name
      const refs = row.refs.map(r => r.trim().toUpperCase()).filter(Boolean)
      const signature = [row.name, row.footprint, row.lcsc].map(x => x?.trim().toLowerCase() || '')
      for (const ref of refs) {
        const group = variants.get(ref) ?? { boards: new Set<string>(), signatures: new Set<string>() }
        group.boards.add(name)
        group.signatures.add(JSON.stringify(signature))
        variants.set(ref, group)
      }
      if (name !== board.name) continue
      for (const ref of refs) seen.set(ref, (seen.get(ref) ?? 0) + 1)
      if (row.qty !== new Set(refs).size) add('error', 'bom', '数量与唯一位号数不一致', '表列 ' + row.qty + '，唯一位号 ' + new Set(refs).size + '。', refs)
      if (row.optional || ['optional', 'DNP'].includes(row.status) || /\bDNP\b|选装|不贴/i.test(row.note)) optional.push(refs)
      else if (!signature[1] || !signature[2]) {
        const buy = refs.filter(r => !/^(TP|H|MH|FID|HOLE|PAD|JP|SJ)/.test(r))
        if (buy.length || !refs.length) add('warn', 'bom', '必装项缺少立创料号或封装', '采购前核对型号、封装和料号。', buy)
      }
    }
    for (const [ref, count] of seen)
      if (count > 1) add('error', 'bom', '同板重复位号', ref + ' 出现 ' + count + ' 次。', [ref])
    const basic: string[] = []
    for (const [ref, group] of variants) {
      if (group.boards.size < 2 || group.signatures.size < 2) continue
      if (/^(R|C|L|FB|D|LED|RN)\d/.test(ref)) basic.push(ref)
      else add('warn', 'cross_board', '跨板核心件同名异料', ref + ' 在 ' + [...group.boards].join('、') + ' 用料不同，请核对引脚和封装。', [ref])
    }
    if (basic.length) add('info', 'cross_board', '多板独立编号提醒', '以下阻容/基础器件在多块子板各自独立编号且参数不同，属正常现象，备料与焊接时按板分袋即可。', basic)
    if (optional.length) add('info', 'bom', '选装 / DNP 项', optional.length + ' 组，采购前核对装配版本。', optional.flat())
    const pads = Object.entries(geometry?.pads ?? {})
    const mounted = new Set(pads.filter(([, group]) => group.length).map(([r]) => r.toUpperCase()))
    const pcb = new Set([...mounted, ...(geometry?.components ?? []).map(c => c.ref.toUpperCase())])
    if (!pcb.size && !seen.size) return { ok: false, error: '当前板缺少 BOM 位号及板图器件，无法评分。' }
    const orphan = [...pcb].filter(r => !seen.has(r))
    const missing = [...seen.keys()].filter(r => !mounted.has(r))
    if (orphan.length) add('warn', 'geometry', 'PCB 孤立位号', '板图有器件，BOM 未列出。', orphan)
    if (missing.length) add('warn', 'geometry', 'BOM 位号未找到焊盘', '请补充板图或核对位号，缺少数据不能证明板上缺件。', missing)
    for (const [ref, group] of pads) {
      if (new Set(group.map(p => p.pin)).size < 8) continue
      const fine = group.some((a, i) => group.slice(0, i).some(b => {
        const gap = Math.hypot(a.x - b.x, a.y - b.y) * .254
        return a.layer === b.layer && gap > 0 && gap < .55
      }))
      if (fine) add('info', 'dfm', '细间距焊盘', '中心距小于 0.55 mm，注意对位并检查连锡。', [ref])
    }
    const warning = geometry?.warning?.trim()
    if (warning && warning !== '已读取 PCB 与 BOM，原理图连接须另行核对。') add('warn', 'geometry', '板图或板框提示', warning, [])
    if (geometry?.rails?.length) add('info', 'power', '可打开虚拟万用表', '已有电源轨测点，可分级录入读数排查。', [])
    const counts = { error: 0, warn: 0, info: 0, dismissed: 0 }
    const overrides = previewMeta(project.key).audit_overrides
    const occurrences = new Map<string, number>()
    // 和桌面端 JSON 序列化保持相同分隔符，证据变化时重新提醒。
    const json = (items: unknown[]): string => '[' + items.map(x => Array.isArray(x) ? json(x) : JSON.stringify(x)).join(', ') + ']'
    for (const f of findings) {
      const identity = [board.id, f.severity, f.category, f.title, f.detail, f.refs]
      const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(json(identity)))
      const digest = Array.from(new Uint8Array(hash).slice(0, 12), b => b.toString(16).padStart(2, '0')).join('')
      const n = (occurrences.get(digest) ?? 0) + 1
      occurrences.set(digest, n)
      f.finding_key = f.category + ':' + digest + ':' + n
      const ov = overrides[f.finding_key]
      if (ov) {
        Object.assign(f, { dismissed: true, dismiss_reason: ov.reason, dismiss_source: ov.source_title, dismissed_at: ov.dismissed_at })
        counts.dismissed++
      } else counts[f.severity]++
    }
    return { ok: true, audit: { counts, findings, score: Math.max(10, 100 - counts.error * 15 - counts.warn * 5), summary: board.name + ' · 离线模拟检查，未验证实板。' } }
  },
}
