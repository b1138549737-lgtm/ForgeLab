import { useEffect, useState } from 'react'
import { ArrowRight, Fingerprint, GitCompareArrows, ShieldCheck } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { Card } from '../../components/ui/Card'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import type { FirmwareCase, FirmwareCheckReport } from '../../types/forgelab'
import { FlashStation } from './SerialProbe'
import { SerialMonitorPanel } from './SerialMonitorPanel'
import { FirmwareInspector } from './FirmwareInspector'

const verdicts = {
  SCOPED_MATCH: ['ok', '文件与已查信号一致'],
  SIGNAL_CONFLICT: ['error', '整包错版 · 引脚冲突'],
  FILE_MISMATCH: ['error', '同名文件被替换 · 停止推断'],
  UNKNOWN: ['warn', '证据不足 · 请先补件'],
} as const
const states = {
  MATCH: ['ok', '一致'], MISMATCH: ['error', '不一致'],
  UNKNOWN: ['warn', '未知'], NOT_EVALUATED: ['warn', '未推断'],
} as const
const lights = { error: 'bg-error', warn: 'bg-warning', ok: 'bg-success' }
const gpio = (n: number | null) => n == null ? '—' : 'GPIO' + n

function Evidence({ report: r, recheck }: { report: FirmwareCheckReport; recheck?: () => void }) {
  const [tone, label] = verdicts[r.overall]
  const [fileTone, fileLabel] = states[r.file_status]
  const source = r.evidence_kind === 'real' ? '真实证据' : r.evidence_kind === 'mixed' ? '混合证据' : '模拟证据'
  return <>
    <div role="status" className="flex items-center gap-4 rounded-2xl bg-canvas p-4">
      <div className="flex flex-col gap-1.5 bg-surface border rounded-full p-2 shadow-card" aria-hidden>
        {(['error', 'warn', 'ok'] as const).map(key => <span key={key}
          className={'size-3 rounded-full ' + lights[key] + (tone === key ? ' ring-4 ring-subtle' : ' opacity-15')} />)}
      </div>
      <div className="space-y-2">
        <Badge tone={tone}>{label}</Badge>
        <p className="text-sm leading-6">{r.summary}</p>
        {!!r.missing.length && <p className="text-xs text-warning">待补 · {r.missing.join('、')}</p>}
      </div>
    </div>
    <div className="grid gap-3 @2xl:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
      <section className="border rounded-2xl p-4 space-y-3">
        <div className="flex gap-2 items-center flex-wrap">
          <Fingerprint className="text-active" size={17} />
          <b className="mr-auto">应用文件校验 <code className="text-xs">SHA-256</code></b>
          <Badge tone={fileTone}>{fileLabel}</Badge>
        </div>
        {[['期望', r.expected_sha256], ['实际', r.actual_sha256]].map(([title, hash]) =>
          <div key={title} className="flex gap-3 text-xs items-center">
            <span className="text-muted">{title}</span>
            <code title={hash || undefined} className="select-all tracking-wide">{hash ? hash.slice(0, 16) + '…' : '—'}</code>
          </div>)}
        <p className="text-secondary text-xs leading-5">{r.file_reason}</p>
        {r.overall === 'SIGNAL_CONFLICT' && <p className="text-xs text-error leading-5">指纹通过只说明文件与清单相符，整包仍可能与这块板不配套。</p>}
        <details className="text-xs text-muted">
          <summary>构建记录 · {r.build_status === 'PORTABLE_CONSISTENT' ? '内部一致' : '待核对'}</summary>
          <p className="mt-2">{r.build_reason}</p>
        </details>
      </section>
      <section className="border rounded-2xl p-4 min-w-0">
        <h3 className="flex gap-2 items-center font-semibold"><GitCompareArrows size={17} className="text-ember" />引脚信号逐项对照</h3>
        <div className="overflow-x-auto mt-3">
          <table className="w-full text-xs text-left whitespace-nowrap">
            <thead className="text-muted"><tr>{['信号', '图纸 GPIO', '固件构建 GPIO', '状态'].map(t =>
              <th className="font-medium py-2 px-1" key={t}>{t}</th>)}</tr></thead>
            <tbody>{r.signal_checks.map(row => {
              const [color, text] = states[row.status]
              return <tr key={row.signal} title={row.reason} className={color === 'error' ? 'bg-danger text-error' : 'border-t'}>
                <th className="px-1 py-2 font-mono">{row.signal}</th>
                <td className="px-1 font-mono">{gpio(row.diagram_gpio)}</td>
                <td className="px-1 font-mono">{gpio(row.firmware_gpio)}</td>
                <td><Badge tone={color}>{color === 'error' ? '冲突' : text}</Badge></td>
              </tr>
            })}</tbody>
          </table>
        </div>
        {!r.signal_checks.length && <p className="text-warning text-xs mt-3">未取得可对照的引脚记录</p>}
      </section>
    </div>
    <div className="flex gap-3 flex-wrap items-center bg-soft text-active p-3 rounded-xl">
      <ArrowRight size={16} /><b>下一步</b>
      <span className="flex-1 min-w-40">{r.next_action_label}</span>
      {recheck && <Button variant="primary" className="text-xs h-8" onClick={recheck}>查看换包复查</Button>}
    </div>
    <p className="text-xs text-muted">离线案例复现 · {source} · 仅核对案例文件与已查信号，不能据此判断当前板件可烧录。</p>
  </>
}

export function FlashDebugView() {
  const [tab, select] = useState(0)
  return <div className="space-y-4 @container">
    <nav aria-label="烧录与调试工具" className="flex flex-wrap gap-1 p-1 rounded-xl bg-subtle">
      {['通用固件体检', 'ESP32 烧录站 & 多芯片工具', '串口日志 & AI 秒诊'].map((text, i) =>
        <Button key={text} aria-pressed={tab === i} onClick={() => select(i)}
          className={'grow text-xs ' + (tab === i ? 'bg-surface shadow-card text-active' : '')}>{text}</Button>)}
    </nav>
    <div hidden={tab !== 0} className="space-y-4">
      <FirmwareInspector />
      <details className="rounded-2xl border bg-surface">
        <summary className="p-4 font-semibold cursor-pointer">离线防错版案例验证（T1–T4 赛审演示）</summary>
        <Cases />
      </details>
    </div>
    {tab === 1 && <FlashStation />}
    {tab === 2 && <SerialMonitorPanel />}
  </div>
}

function Cases() {
  const [cases, list] = useState<FirmwareCase[]>([])
  const [id, select] = useState('T2')
  const [report, show] = useState<FirmwareCheckReport>()
  const [error, fail] = useState('')
  const [attempt, retry] = useState(0)
  useEffect(() => {
    let live = true
    show(undefined)
    fail('')
    async function check() {
      const api = await ready
      const result = await request(api.run_firmware_check(id), 30000)
      if (!live) return
      if (result.report.case_id !== id) throw Error('返回的核对场景不匹配，请重试。')
      list(result.cases)
      show(result.report)
    }
    check().catch(e => { if (live) fail(e instanceof TypeError ? '请更新桌面端以使用固件核对。' : e.message) })
    return () => { live = false }
  }, [id, attempt])
  const recheck = cases.find(c => c.id.toLowerCase() === 't2-recheck')
  return <div className="grid gap-4 @container">
    <Card className="space-y-4 min-w-0">
      <div className="flex items-center gap-2">
        <ShieldCheck size={20} className="text-active" /><h2>固件防错版核对</h2>
        <Badge>离线案例</Badge>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {cases.map(c => <Button key={c.id} title={c.desc} aria-label={c.label.startsWith(c.id) ? c.label : c.id + ' ' + c.label}
          aria-pressed={id === c.id} variant={id === c.id ? 'active' : 'outline'}
          className="rounded-full text-xs h-8" onClick={() => select(c.id)}>
          <code>{c.id}</code>{c.label.replace(c.id, '').trim()}
        </Button>)}
      </div>
      {error ? <div role="alert" className="text-error">{error}<Button onClick={() => retry(attempt + 1)}>重试</Button></div> :
        report?.case_id === id ? <Evidence report={report} recheck={id === 'T2' && recheck ? () => select(recheck.id) : undefined} /> :
          <p role="status" className="animate-pulse py-8 text-muted">正在核对 {id} 的文件与构建证据…</p>}
    </Card>

  </div>
}
