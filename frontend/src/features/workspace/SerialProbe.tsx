import { useEffect, useRef, useState } from 'react'
import { Cable, RefreshCw } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { Card } from '../../components/ui/Card'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { Select } from '../../components/ui/Select'
import { useApp } from '../../stores/useAppStore'
import type { EspDevice, SerialPortInfo } from '../../types/forgelab'

export function SerialProbe() {
  const browser = !useApp(s => s.hasLocalApi)
  const [ports, list] = useState<SerialPortInfo[]>([])
  const [port, select] = useState('')
  const [device, show] = useState<EspDevice>()
  const [busy, loading] = useState<'scan' | 'probe' | ''>('')
  const [error, fail] = useState('')
  const ticket = useRef(0)
  const selected = ports.find(p => p.port === port)
  async function run(mode: 'scan' | 'probe') {
    const token = ++ticket.current
    loading(mode)
    fail('')
    show(undefined)
    try {
      const api = await ready
      if (token !== ticket.current) return
      if (mode === 'scan') {
        const result = await request(api.list_serial_ports())
        const { items } = result
        if (token !== ticket.current) return
        if ('notice' in result && typeof result.notice === 'string') fail(result.notice)
        list(items)
        select(items.find(p => p.port === port)?.port ?? items.find(p => !p.bluetooth)?.port ?? items[0]?.port ?? '')
      } else {
        const result = await request(api.probe_esp_chip(port), 45000)
        if (token !== ticket.current) return
        if (!result.device || result.device.port !== port) throw Error('未获得当前串口的有效芯片信息。')
        show(result.device)
      }
    } catch (e) {
      if (token !== ticket.current) return
      if (mode === 'scan') { list([]); select('') }
      fail(e instanceof Error && !(e instanceof TypeError) ? e.message : '串口服务不可用，请检查桌面端。')
    } finally {
      if (token === ticket.current) loading('')
    }
  }
  useEffect(() => {
    void run('scan')
    return () => { ticket.current++ }
  }, [])
  return <Card className="space-y-3 min-w-0">
    <div className="flex items-center flex-wrap gap-2">
      <Cable className="text-ember" size={20} /><h2>设备串口只读检测</h2>
      {browser && <Badge tone="warn">模拟串口</Badge>}
      <Button className="ml-auto text-xs" disabled={!!busy} onClick={() => run('scan')}>
        <RefreshCw size={14} className={busy === 'scan' ? 'animate-spin' : ''} />刷新端口
      </Button>
    </div>
    <div className="flex gap-3 items-center flex-wrap">
      {port ? <Select label="串口" value={port} disabled={!!busy}
        options={ports.map(p => [p.port, [p.port, p.bluetooth ? '' : p.label.replace(p.port, '').trim(), p.bluetooth ? '蓝牙虚拟口' : ''].filter(Boolean).join(' · ')])}
        onChange={value => { select(value); show(undefined); fail('') }} /> :
        <p className="text-sm text-muted">{busy ? '正在查找串口…' : '未发现串口，请连接设备后刷新。'}</p>}
      <Button variant="primary" disabled={!!busy || !selected || selected.bluetooth} onClick={() => run('probe')}>
        {busy === 'probe' ? '正在识别…' : '只读检测芯片'}
      </Button>
    </div>
    {selected?.bluetooth && <p className="text-warning text-xs">蓝牙虚拟口，请改选开发板对应的 USB 串口。</p>}
    {error && <p role="alert" className="text-error">{error}</p>}
    {device && <dl className="grid grid-cols-2 @xl:grid-cols-5 gap-2" aria-live="polite">
      {[
        ['芯片型号', device.chip], ['修订版', device.revision], ['Flash 容量', device.mb > 0 ? device.mb + ' MB' : '未知'],
        ['PSRAM', device.psram], ['esptool 版本', device.version],
      ].map(([label, value]) => <div className="bg-canvas p-3 rounded-xl" key={label}>
        <dt className="text-muted text-xs">{label}</dt>
        <dd className="font-mono mt-1 font-semibold">{value || '未知'}</dd>
      </div>)}
    </dl>}
    <p className="text-muted text-xs">当前仅执行只读识别（flash-id），绝不自动擦除或写入固件。</p>
  </Card>
}
