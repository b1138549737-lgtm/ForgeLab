import { useEffect, useState } from 'react'
import { Check, Copy, Plug } from 'lucide-react'
import { request, ready } from '../../api/bridge'
import { useApp } from '../../stores/useAppStore'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import type { McpSnippet } from '../../types/forgelab'

export function McpSettings() {
  const browser = !useApp(s => s.hasLocalApi)
  const [config, setConfig] = useState<McpSnippet>()
  const [error, fail] = useState('')
  const [attempt, retry] = useState(0)
  const [feedback, notify] = useState<'copied' | 'manual'>()
  useEffect(() => {
    let live = true
    fail('')
    async function load() {
      const api = await ready
      const snippet = await request(api.get_mcp_snippet())
      if (live) setConfig(snippet)
    }
    load().catch(() => { if (live) fail('无法读取 MCP 配置，请检查桌面端版本。') })
    return () => { live = false }
  }, [attempt])
  useEffect(() => {
    if (!feedback) return
    const timer = setTimeout(() => notify(undefined), 3500)
    return () => clearTimeout(timer)
  }, [feedback])
  async function copy() {
    if (!config) return
    try {
      await navigator.clipboard.writeText(config.config_json)
      notify('copied')
    } catch { notify('manual') }
  }
  if (error) return <p role="alert">{error}<Button onClick={() => retry(attempt + 1)}>重试</Button></p>
  if (!config) return <p role="status" className="text-muted animate-pulse">正在读取工具配置…</p>
  return <section className="space-y-4">
    <div className="flex gap-2 items-center">
      <Plug size={18} className="text-active" />
      <h3 className="font-semibold mr-auto">ForgeLab MCP</h3>
      <Button variant="primary" className="text-xs h-8" onClick={copy}>
        {feedback === 'copied' ? <Check size={14} /> : <Copy size={14} />}一键复制配置
      </Button>
    </div>
    <p className="text-secondary text-xs leading-5">
      将配置合并到支持 JSON 的 MCP 客户端。Cursor、Claude 或 Codex 可按各自的配置格式使用此启动命令和参数。
    </p>
    {browser && <p className="text-xs text-warning">浏览器示例 · 请在桌面端复制本机专用配置。</p>}
    <div className="relative">
      <pre tabIndex={0} className="select-all bg-canvas border rounded-xl text-xs leading-5 p-3 max-h-40 overflow-auto">{config.config_json}</pre>
      {feedback && <div role="status" className="absolute top-2 right-2 rounded-lg px-3 py-2 bg-ink text-canvas shadow-card text-xs pointer-events-none">
        {feedback === 'copied' ? 'MCP 配置已复制' : '剪贴板不可用，请选中配置后按 Ctrl+C'}
      </div>}
    </div>
    <h3 className="font-semibold">可用工具 · {config.tools.length}</h3>
    <ul className="divide-y">
      {config.tools.map(tool => <li key={tool.name} className="py-3 space-y-1">
        <div className="flex items-center gap-2">
          <b className="mr-auto text-sm">{tool.title}</b>
          <Badge tone={tool.read_only ? 'ok' : 'warn'}>{tool.read_only ? '只读' : '检查权限'}</Badge>
        </div>
        <code className="block text-xs text-active">{tool.name}</code>
        <p className="text-secondary text-xs leading-5">{tool.description}</p>
      </li>)}
    </ul>
  </section>
}
