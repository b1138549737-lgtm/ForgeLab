import { useEffect, useState } from 'react'
import { Cable, RefreshCw } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { Card } from '../../components/ui/Card'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { Select } from '../../components/ui/Select'
import { useApp } from '../../stores/useAppStore'
import type { EspDevice, SerialPortInfo, FlashEnvironment, StationAction, StationResult } from '../../types/forgelab'

export function PortPicker({ port, change, disabled, monitoring = false }: {
  port: string; change: (value: string) => void; disabled: boolean; monitoring?: boolean
}) {
  const [items, list] = useState<SerialPortInfo[]>([])
  const [preferred, prefer] = useState('')
  const [scanning, scan] = useState(true)
  const [notice, notify] = useState('')
  useEffect(() => {
    if (!scanning) return
    let live = true
    async function refresh() {
      const result = await request((await ready).list_serial_ports())
      if (!live) return
      const ports = result.items.filter(p => !p.bluetooth)
      list(ports)
      change(ports.find(p => p.port === preferred)?.port ?? ports[0]?.port ?? '')
      notify('notice' in result && typeof result.notice === 'string' ? result.notice :
        ports.length < result.items.length ? '已过滤蓝牙虚拟串口' : '')
    }
    refresh().catch(e => {
      if (!live) return
      change('')
      list([])
      notify(e.message)
    }).finally(() => { if (live) scan(false) })
    return () => { live = false }
  }, [scanning, preferred])
  return <>
    {port ? <Select label="串口" value={port} disabled={disabled || scanning}
      options={items.map(p => [p.port, [p.port, p.label.replace(p.port, '').trim()].filter(Boolean).join(' · ')])}
      onChange={change} /> : <span className="text-xs text-muted">{scanning ? '正在扫描…' : '未发现串口，请连接设备后刷新'}</span>}
    <Button variant="outline" className="text-xs" disabled={disabled || scanning || monitoring}
      onClick={() => { prefer(port); change(''); scan(true) }}>
      <RefreshCw size={14} className={scanning ? 'animate-spin' : ''} />刷新端口
    </Button>
    {notice && <span className="text-xs text-muted">{notice}</span>}
  </>
}

const workflows = [
  ['inspect', '选包核对 (flasher_args.json / .bin)'], ['backup', '备份原程序 (.flapp)'],
  ['restore', '恢复备份'], ['update', '仅更新应用'],
] as const

export function FlashStation() {
  const demo = !useApp(s => s.hasLocalApi)
  const [port, select] = useState('')
  const [device, show] = useState<EspDevice>()
  const [busy, loading] = useState<StationAction>()
  const [result, display] = useState<StationResult>()
  const [error, fail] = useState('')
  const ticket = result?.ticket
  function change(value: string) {
    select(value)
    show(undefined)
    display(undefined)
    fail('')
  }
  async function run(action: StationAction) {
    if (busy || !port || (action !== 'probe' && device?.port !== port) || (action === 'write' && !ticket)) return
    loading(action)
    display(undefined)
    fail('')
    if (action === 'probe') show(undefined)
    try {
      const api = await ready
      const response = await request(api.esp_station_action({
        action, port, ...(action === 'write' ? { ticket } : {})
      }), action === 'probe' ? 45000 : 600000)
      if (response.cancelled) {
        display({ message: response.message || '已取消，未写入。' })
        return
      }
      if (action === 'probe') {
        if (response.device?.port !== port) throw Error('未获得当前串口的有效芯片信息。')
        show(response.device)
      }
      const staged = action === 'inspect' || action === 'restore' || action === 'update'
      display({ ...response, ticket: staged ? response.ticket?.trim() : undefined })
    } catch (e) {
      show(undefined)
      fail(e instanceof Error && e.message.includes('超时') && action === 'write'
        ? '等待写入结果超时，设备状态未知。请勿断开或重复写入，先核实工具状态。'
        : e instanceof Error ? e.message : '设备操作失败，请重新识别。')
    } finally {
      if (action === 'write') show(undefined)
      loading(undefined)
    }
  }
  return <div className="space-y-4 enter">
    <Card className="space-y-4">
      <div className="flex items-center gap-2 flex-wrap">
        <Cable className="text-ember" size={20} /><h2>ESP32 安全烧录站</h2>
        {demo && <Badge tone="warn">模拟串口 · 不操作实物</Badge>}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <PortPicker port={port} disabled={!!busy} change={change} />
        <Button variant="primary" disabled={!!busy || !port} onClick={() => run('probe')}>只读识别芯片</Button>
      </div>
      {device && <>
        <dl className="grid grid-cols-2 @2xl:grid-cols-5 gap-2">
          {[
            ['芯片型号', device.chip], ['修订版', device.revision], ['Flash 容量', device.mb > 0 ? device.mb + ' MB' : '未知'],
            ['PSRAM', device.psram], ['esptool 版本', device.version],
          ].map(([label, value]) => <div className="rounded-xl bg-canvas p-3" key={label}>
            <dt className="text-xs text-muted">{label}</dt><dd className="mt-1 font-mono font-semibold">{value || '未知'}</dd>
          </div>)}
        </dl>
        <div className="flex flex-wrap gap-2">
          {workflows.map(([action, label]) => <Button key={action} variant={action === 'inspect' ? 'active' : 'outline'}
            className="text-xs" disabled={!!busy} onClick={() => run(action)}>{label}</Button>)}
        </div>
      </>}
      {busy && <p role="status" className="text-active">{busy === 'write' ? '等待确认或写入结果，请勿断开设备。' : '正在处理，请留意桌面窗口…'}</p>}
      {error && <p role="alert" className="text-error">{error}</p>}
      {result?.message && <p role="status" className="text-secondary">{result.message}</p>}
      {!!result?.details?.length && <div className="bg-canvas rounded-xl p-3 space-y-2 text-xs">
        <b>核对详情 · 地址与 SHA-256</b>
        {result.details.map((line,i) => <p key={i} className="font-mono break-all">{line}</p>)}
      </div>}
      {device && <div className="border-t pt-3 space-y-2">
        <Button variant="outline" className="text-error bg-danger" disabled={!!busy || !ticket} onClick={() => run('write')}>确认写入实物</Button>
        <p className="text-xs text-secondary">桌面端点击后弹出 Windows 原生二次确认框，默认否，绝不自动写入。写入会覆盖对应区域，请先核对设备和备份。</p>
      </div>}
    </Card>
    <Environment />
  </div>
}

function Environment() {
  const [data, show] = useState<FlashEnvironment>()
  const [busy, refresh] = useState(true)
  const [error, fail] = useState('')
  useEffect(() => {
    if (!busy) return
    let live = true
    fail('')
    show(undefined)
    ready.then(api => request(api.detect_flash_environment(), 30000))
      .then(result => { if (live) show(result) })
      .catch(e => { if (live) fail(e.message) })
      .finally(() => { if (live) refresh(false) })
    return () => { live = false }
  }, [busy])
  return <Card className="space-y-4">
    <div className="flex items-center gap-2 flex-wrap">
      <h2 className="mr-auto">多芯片本机环境</h2>
      <Button variant="outline" disabled={busy} onClick={() => refresh(true)}>
        <RefreshCw size={14} className={busy ? 'animate-spin' : ''} />刷新环境
      </Button>
    </div>
    {error && <p role="alert" className="text-error">{error}</p>}
    {data && <>
      <p className="text-xs text-secondary">{data.status}</p>
      <div className="rounded-xl bg-soft p-3 space-y-2">
        <h3 className="font-semibold text-active">RP2040 / RP2350 · UF2 磁盘</h3>
        {data.uf2_drives.length ? data.uf2_drives.map(d => <p key={d.drive} className="font-mono text-xs break-all">
          {d.drive} {d.label} · {d.model || '型号未知'} · Board-ID {d.board_id || '未知'}
        </p>) : <p className="text-secondary text-xs">未发现 INFO_UF2.TXT，按住 BOOTSEL 插入 USB 后点刷新。</p>}
      </div>
      <h3 className="font-semibold">本机官方工具链</h3>
      <div className="grid gap-3 @lg:grid-cols-2 @4xl:grid-cols-3">
        {data.toolchains.map(tool => <section key={tool.id} className="rounded-xl border p-3 space-y-2 text-xs [overflow-wrap:anywhere]">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <b className="font-mono">{tool.name}</b>
            <Badge tone={tool.available ? 'ok' : 'warn'}>{tool.available ? '已就绪' : '未检测'}</Badge>
          </div>
          <p>{tool.family} · {tool.path_hint || '未找到工具文件'}</p>
          <p className="text-muted">{tool.guide}</p>
        </section>)}
      </div>
    </>}
  </Card>
}
