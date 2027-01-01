import { useState } from 'react'
import { ready, request } from '../../api/bridge'
import { isDemoProject } from '../../api/demo'
import { Card } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { useProject } from '../../stores/useAppStore'
import type { FirmwareReport } from '../../types/forgelab'

function Copy({ value }: { value: string }) {
  const [text, label] = useState('复制')
  return <Button variant="outline" className="h-7 text-xs" onClick={async () => {
    try { await navigator.clipboard.writeText(value); label('已复制') }
    catch { label('请手动复制') }
  }}>{text}</Button>
}

const outcomes = {
  match: ['bg-good text-success', '芯片系列相符'],
  mismatch: ['bg-danger text-error', '目标冲突 · 停止烧录'],
  unknown: ['bg-caution text-warning', '证据不足 · 暂缓烧录'],
}
function Report({ report: r }: { report: FirmwareReport }) {
  const { boardName, askCopilot } = useProject()
  const [color, title] = outcomes[r.compat_status]
  const { board_mcu: mcu, flash_guide: guide } = r
  const target = [r.family, r.arch].filter(Boolean).join(' · ') || '未识别'
  const control = mcu ? [mcu.ref, mcu.model, mcu.family, mcu.arch].filter(Boolean).join(' · ') : '未识别'
  const integrity = !r.format_valid ? '格式或校验异常' : r.complete === false ? '分区文件不完整' :
    r.complete ? '分区文件齐全' : '格式已解析'
  const files = Object.entries(r.flash_files ?? {})
  const fields = [
    ['文件名', r.file_name], ['体积', r.size_bytes.toLocaleString() + ' B'],
    ['格式与完整性', r.format + ' · ' + integrity], ['目标芯片与架构', target],
    ['当前板 BOM 主控', control], ['识别依据', r.evidence + ' · ' + r.confidence],
    ['UF2 块数', r.block_count], ['位宽', r.bits], ['字节序', r.endian], ['机器类型', r.e_machine],
    ['入口地址', r.e_entry == null ? undefined : '0x' + r.e_entry.toString(16)],
    ['基地址', r.base_address == null ? undefined : '0x' + r.base_address.toString(16)],
    ['有效字节', r.payload_bytes], ['Flash 模式', r.flash_mode], ['Flash 容量 (MB)', r.flash_size_mb], ['最低修订版', r.min_rev],
    ...Object.entries(r.flash_settings ?? {})
  ]
  const question = ['请解读固件报告，说明证据边界和待核对项。', boardName, ...fields.filter(([,v]) => v != null).map(row => row.join(' · ')),
    r.sha256, title, r.compat_reason, r.error, r.note, ...files.map(([addr,f]) => addr + ' ' + f.file_name + ' ' + (f.sha256 || '缺失'))]
    .filter(Boolean).join('\n').slice(0, 3000)
  return <div className="space-y-4 [overflow-wrap:anywhere]">
    <section role="status" className={'rounded-xl p-4 space-y-1 ' + color}>
      <b>● {title}</b><p>{r.compat_reason}</p>
      {r.error && <p className="text-error">{r.error}</p>}
    </section>
    <dl className="grid gap-2 @lg:grid-cols-2 @4xl:grid-cols-3">
      {fields.map(([key, value]) => value != null && <div key={key} className="bg-canvas rounded-xl p-3">
        <dt className="text-xs text-muted">{key}</dt><dd className="mt-1">{value}</dd>
      </div>)}
    </dl>
    <div className="flex gap-2 items-center flex-wrap text-xs">
      <b>SHA-256</b><code className="select-all break-all">{r.sha256}</code><Copy value={r.sha256} />
    </div>
    {r.note && <p className="text-warning text-xs">{r.note}</p>}
    {!!files.length && <section><h3 className="font-semibold mb-2">分区文件 · SHA-256 摘要</h3>
      {files.map(([address, f]) => <div key={address} className="flex gap-3 items-center flex-wrap py-2 border-t text-xs">
        <code>{address}</code><span className="flex-1">{f.file_name}</span>
        <Badge tone={f.exists ? 'ok' : 'error'}>{f.exists ? '存在' : '缺失'}</Badge>
        <code title={f.sha256}>{f.sha256?.slice(0, 16) || '—'}</code>
      </div>)}
    </section>}
    <section className="border rounded-xl p-4 space-y-2">
      <h3 className="font-semibold">烧录方式与接线 · {guide.method}</h3>
      <p className="text-secondary">{guide.wiring}</p>
      <ol className="list-decimal pl-5 space-y-1">{guide.steps.map((step,i) => <li key={i}>{step}</li>)}</ol>
      {guide.sample_command && <div className="flex items-center gap-2 bg-canvas p-2 rounded-xl">
        <code className="text-xs flex-1 select-all">{guide.sample_command}</code><Copy value={guide.sample_command} />
      </div>}
    </section>
    <Button variant="active" onClick={() => askCopilot(question)}>✦ 发给 AI 解读固件报告</Button>
  </div>
}

export function FirmwareInspector() {
  const { project, board, boardName, hasLocalApi } = useProject()
  const [busy, lock] = useState(false)
  const [report, show] = useState<FirmwareReport>()
  const [error, fail] = useState('')
  async function inspect() {
    lock(true)
    show(undefined)
    fail('')
    try {
      const result = await request((await ready).inspect_firmware_file({
        project_key: project.key, board_id: board,
        ...(isDemoProject(project.key) ? { demo_project: project } : {})
      }), 300000)
      if (!result.cancelled) {
        if (!result.report) throw Error('未取得固件报告')
        show(result.report)
      }
    } catch (e) { fail(e instanceof Error ? e.message : '体检失败') }
    finally { lock(false) }
  }
  return <Card className="space-y-4">
    <div className="flex flex-wrap gap-2 items-center"><h2>多芯片固件体检</h2>
      <Badge>{boardName}</Badge>{!hasLocalApi && <Badge tone="warn">演示报告 · 不读取本地文件</Badge>}
    </div>
    <p className="text-secondary">离线静态解析 · 绝不执行固件。芯片系列相符不能证明整板兼容或具备烧录条件。</p>
    <Button variant="primary" className="whitespace-normal h-auto py-3" disabled={busy} onClick={inspect}>
      {busy ? '等待选择或解析…' : '选择本地固件体检 (.bin / .uf2 / .elf / .hex / flasher_args.json)'}
    </Button>
    {error && <p role="alert" className="text-error">{error}</p>}
    {report && <Report report={report} />}
  </Card>
}