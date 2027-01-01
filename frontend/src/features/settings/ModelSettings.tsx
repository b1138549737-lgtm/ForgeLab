import { useRef, useState } from 'react'
import { request, ready } from '../../api/bridge'
import { Button } from '../../components/ui/Button'
import { Select } from '../../components/ui/Select'
import { Input } from '../../components/ui/Input'
import { update, useApp } from '../../stores/useAppStore'
import type { AiStatus } from '../../types/forgelab'

export function ModelSettings({ status }: { status: AiStatus }) {
  const [provider, choose] = useState(status.provider)
  const [model, name] = useState(status.model)
  const [base, address] = useState(status.base_url)
  const [busy, saving] = useState(false)
  const [error, fail] = useState('')
  const secret = useRef<HTMLInputElement>(null)
  const browser = !useApp(s => s.hasLocalApi)
  const preset = status.presets.find(p => p.id === provider)
  const source = provider === status.provider ? status.key_source : status.vault_saved[provider] ? 'vault' : 'none'
  const configured = source !== 'none'
  const placeholder = {
    local: '已加密保存在本地（留空保持不变）',
    vault: '已自动复用本机开发凭据（输入可覆盖保存到本地）',
    session: '本次会话已配置（留空保持不变）',
    none: '输入 API Key（将自动加密保存在本地）',
  }[source]
  const custom = provider === 'openai'
  function change(id: string) {
    const p = status.presets.find(item => item.id === id)!
    choose(id)
    name(id === status.provider ? status.model : p.default_model)
    address(id === status.provider ? status.base_url : p.default_base)
    fail('')
    if (secret.current) secret.current.value = ''
  }
  async function submit(clear = false) {
    if (busy || !preset) return
    const key = secret.current?.value.trim()
    if (!/^[A-Za-z0-9_][A-Za-z0-9_./:-]{0,119}$/.test(model.trim())) return fail('请检查模型名称，仅限字母、数字和 _ . / : -')
    if (custom && !clear) {
      try {
        const url = new URL(base.trim())
        if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash) throw Error()
      } catch { return fail('请填写不含账号、参数和片段的 HTTPS 根地址') }
      if (configured && base.trim() !== status.base_url && !key) return fail('地址已更改，请重新输入该地址对应的密钥')
    }
    saving(true)
    fail('')
    try {
      const api = await ready
      const result = await request(api.save_ai_config({
        provider, model: model.trim(), ...(custom ? { base_url: base.trim() } : {}),
        ...(clear ? { clear_key: true } : key ? { api_key: key } : {}),
      }))
      update({ aiStatus: result.status, notice: result.notice || (clear ? '密钥已清除' : '模型配置已保存'), settings: false })
      void useApp.getState().refreshAiStatus()
    } catch {
      fail('保存失败，请检查模型、地址与本地目录权限。')
    } finally {
      if (secret.current) secret.current.value = ''
      saving(false)
    }
  }
  return <form onSubmit={e => { e.preventDefault(); void submit() }}>
    <fieldset disabled={busy} className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold">AI 模型配置</h3>
        {configured && <span className="text-xs px-2 py-1 rounded-full bg-good text-success">已配置</span>}
      </div>
      {browser && <p className="text-xs text-warning">浏览器仅模拟配置，请使用测试值。不会联网或保存密钥。</p>}
      <div className="flex gap-2 items-end flex-wrap">
        <div className="space-y-1"><div className="text-xs text-muted">模型厂商</div>
          <Select label="模型厂商" value={provider} onChange={change} disabled={busy}
            options={status.presets.map(p => [p.id, p.label])} />
        </div>
        <label className="flex-1 min-w-36 text-xs text-muted">模型名称
          <Input className="w-full mt-1 text-ink" aria-label="模型名称" value={model} onChange={e => name(e.target.value)} />
        </label>
      </div>
      {custom && <label className="block text-xs text-muted">API 根地址 (HTTPS)
        <Input className="w-full mt-1 text-ink" aria-label="API 根地址" value={base} onChange={e => address(e.target.value)} />
      </label>}
      <label className="block text-xs text-muted">API Key
        <Input className="w-full mt-1 text-ink text-xs" aria-label="API Key" type="password" ref={secret}
          autoComplete="new-password" placeholder={placeholder} />
      </label>
      {error && <p role="alert" className="text-xs text-error">{error}</p>}
      <div className="flex gap-2">
        <Button type="submit" variant="primary" disabled={busy}>{busy ? '正在保存…' : '保存模型配置'}</Button>
        {configured && <Button className="text-error" onClick={() => submit(true)}>清除密钥</Button>}
      </div>
    </fieldset>
  </form>
}
