import { useState } from 'react'
import { McpSettings } from './McpSettings'
import { ModelSettings } from './ModelSettings'
import { Moon, Sun, Settings } from 'lucide-react'
import { useApp, update } from '../../stores/useAppStore'
import { Modal } from '../../components/ui/Modal'
import { Button } from '../../components/ui/Button'
import { Switch } from '../../components/ui/Switch'
export function Preferences() {
  const { config, save } = useApp()
  const dark = config.theme === 'dark'
  return (
    <>
      <Button
        className="size-9 px-0"
        title={dark ? '切换浅色' : '切换深色'}
        onClick={() => save({ theme: dark ? 'light' : 'dark' })}
      >
        {dark ? <Sun size={19} /> : <Moon size={19} />}
      </Button>
      <Button className="size-9 px-0" title="设置" onClick={() => update({ settings: true })}>
        <Settings size={19} />
      </Button>
    </>
  )
}
export function SettingsModal() {
  const { aiStatus, refreshAiStatus, config, save, settings } = useApp()
  const [mcp, select] = useState(settings === 'mcp')
  return (
    <Modal title="设置" close={() => update({ settings: false })}>
      <div className="flex gap-1 rounded-xl bg-subtle p-1 mb-4">
        {['通用与模型', 'MCP 工具生态'].map((label, i) =>
          <Button key={label} className={'flex-1 text-xs h-8 ' + (mcp === !!i ? 'bg-surface text-active shadow-card hover:bg-surface' : '')}
            aria-pressed={mcp === !!i} onClick={() => select(!!i)}>{label}</Button>)}
      </div>
      {mcp && <McpSettings />}
      <div hidden={mcp}>
        {aiStatus ? <ModelSettings status={aiStatus} /> :
          <Button onClick={refreshAiStatus}>重新读取 AI 模型配置</Button>}
        <h3 className="border-t mt-5 pt-4">外观主题</h3>
        <div className="grid grid-cols-2 gap-3 mt-3">
          {(['light', 'dark'] as const).map((theme) => (
            <Button
              key={theme}
              aria-pressed={theme === config.theme}
              variant={theme === config.theme ? 'active' : 'outline'}
              className="h-10"
              onClick={() => save({ theme })}
            >
              {theme === 'light' ? (
                <>
                  <Sun size={20} />
                  浅色
                </>
              ) : (
                <>
                  <Moon size={20} />
                  深色
                </>
              )}
            </Button>
          ))}
        </div>
        <fieldset className="my-6 space-y-3">
          <legend className="mb-3">AI 隐私策略</legend>
          {(['summary_only', 'full_context'] as const).map((ai_privacy_mode) => (
            <label
              key={ai_privacy_mode}
              className="flex items-center gap-2 text-secondary cursor-pointer"
            >
              <input
                type="radio"
                className="accent-brand"
                name="privacy"
                checked={config.ai_privacy_mode === ai_privacy_mode}
                onChange={() => save({ ai_privacy_mode })}
              />
              {ai_privacy_mode === 'summary_only'
                ? '仅发送精简工程摘要，不传原始本地工程文件'
                : '包含当前板件、元件和风险提示'}
            </label>
          ))}
        </fieldset>
        <h3 className="border-t pt-5">开发者选项</h3>
        <div className="flex items-center justify-between mt-3 text-secondary">
          发送 AI 请求前预览原始提示词
          <Switch
            label="发送 AI 请求前预览原始提示词"
            checked={config.dev_prompt_preview}
            onChange={(dev_prompt_preview) => save({ dev_prompt_preview })}
          />
        </div>
        <p className="text-muted text-xs mt-1">生产模式建议关闭，保持对话流畅</p>
      </div>
    </Modal>
  )
}
