import { compressImage } from '../../api/image'
import { isDemoProject } from '../../api/demo'
import { useEffect, useRef, useState } from 'react'
import { Camera, X, ArrowUp, PanelRightClose, Sparkles, Square, Trash2 } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { Modal } from '../../components/ui/Modal'
import { ready, request } from '../../api/bridge'
import { update, useProject, waitForSettings } from '../../stores/useAppStore'
import type { ChatTurn, CopilotImage, CopilotChatPayload } from '../../types/forgelab'
import { Reply, UserBubble } from './Reply'

const empty: ChatTurn[] = []
const settings = () => update({ settings: true })
export function CopilotPanel() {
  const { queuedQuestion, project, board, boardName, parts, view, selectedRef, done, panel, config, aiStatus, chats, hasLocalApi } = useProject()
  const id = JSON.stringify([project.key, board])
  const messages = chats[id] ?? empty
  const part = parts.find(p => p.refs.includes(selectedRef))
  const online = hasLocalApi && aiStatus?.has_key
  const scope = JSON.stringify([online ? aiStatus?.provider : 'local', online ? aiStatus?.base_url : '', config.ai_privacy_mode])
  const provider = aiStatus?.presets.find(p => p.id === aiStatus.provider)?.label
  const [image, attach] = useState<CopilotImage>()
  const [picking, setPicking] = useState(false)
  const [draft, type] = useState('')
  const [pending, loading] = useState('')
  const [preview, review] = useState<{ payload: CopilotChatPayload; json: string }>()
  const [error, fail] = useState('')
  const version = useRef(0)
  const body = useRef<HTMLElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const suggestions = image ? ['读万用表屏幕并判断供电', '检查焊点有无连锡或偏位'] :
    !board ? ['帮我筛出待核对元件', '项目资料有哪些风险？'] : selectedRef ? [selectedRef + ' 焊接注意什么？', '查查 ' + selectedRef + ' 相关风险'] :
    ['先焊哪一组最稳？', '这张板有哪些采购坑？', '帮我筛出待核对元件']
  useEffect(() => {
    const node = body.current!
    // 拖动时裁切外框，松手后再按新宽度排版。
    const observer = new ResizeObserver(() => {
      if (node.clientWidth >= 280 && (!node.style.getPropertyValue('--rest-width') || !node.closest('[data-resizing]')))
        node.style.setProperty('--rest-width', node.clientWidth + 'px')
    })
    observer.observe(node)
    return () => { observer.disconnect(); version.current++ }
  }, [])
  useEffect(() => {
    if (panel && log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages, pending, panel, error])

  useEffect(() => {
    if (!queuedQuestion) return
    update({ queuedQuestion: '' })
    if (pending || preview || picking || image) {
      update({ notice: '请先处理当前图片或请求，再重新提问。' })
      return
    }
    ask(queuedQuestion)
  }, [queuedQuestion])

  async function pick(file?: File) {
    if (picking || pending || preview) return
    setPicking(true)
    fail('')
    const ticket = ++version.current
    try {
      const next = file ? await compressImage(file) : (await request((await ready).pick_copilot_image(), 300000)).image
      if (ticket === version.current && next) attach(next)
    } catch (e) {
      if (ticket === version.current) fail(e instanceof Error ? e.message : '图片读取失败')
    } finally { setPicking(false) }
  }
  function cancel() {
    version.current++
    loading('')
    review(undefined)
    fail('')
  }
  function clear() {
    cancel()
    attach(undefined)
    update(s => ({ chats: { ...s.chats, [id]: [] } }))
  }
  function ask(text: string) {
    const question = text.trim()
    if (!question || picking || pending || preview) return
    if (!aiStatus) return fail('无法确认模型设置，请在设置中重新读取配置。')
    const payload: CopilotChatPayload = {
      project_key: project.key, board_id: board, view, selected_ref: selectedRef,
      ...(image && { image_data_url: image.data_url }),
      question, soldered_refs: done,
      history: messages.filter(m => m.scope === scope).slice(-4).flatMap(m => [
        { role: 'user' as const, content: m.question }, { role: 'assistant' as const, content: m.reply.answer }
      ]),
      ...(isDemoProject(project.key) ? { demo_project: project } : {}),
    }
    void run(payload, config.dev_prompt_preview)
  }
  async function run(payload: CopilotChatPayload, inspect: boolean) {
    const ticket = ++version.current
    review(undefined)
    loading(payload.question)
    fail('')
    try {
      await waitForSettings()
      const api = await ready
      if (ticket !== version.current) return
      if (inspect) {
        const r = await request(api.copilot_preview(payload))
        if (ticket === version.current) review({ payload, json: JSON.stringify(r.preview, (_, v) => typeof v === 'string' && v.startsWith('data:image/') ? '[所附图片]' : v, 2) })
        return
      }
      const reply = await request(api.copilot_chat(payload), 50000)
      if (ticket !== version.current) return
      const turn = { image, question: payload.question, reply, scope }
      update(s => ({ chats: { ...s.chats, [id]: [...(s.chats[id] ?? []), turn].slice(-60) } }))
      attach(undefined)
      type(old => old.trim() === payload.question ? '' : old)
    } catch (e) {
      if (ticket === version.current) fail(e instanceof TypeError ? '请更新桌面端的 AI 服务' : e instanceof Error ? e.message : '请求失败，请重试')
    } finally {
      if (ticket === version.current) loading('')
    }
  }

  return <aside ref={body} aria-label="AI 硬件助手"
    className={panel ? 'copilot-content flex flex-col h-full w-full min-w-[280px] overflow-hidden bg-surface max-[899px]:absolute max-[899px]:inset-y-0 max-[899px]:right-0 max-[899px]:z-30 max-[899px]:w-80 max-w-[calc(100vw-56px)] max-[899px]:shadow-lift' : 'hidden'}>
    <header className="border-b p-3 space-y-2">
      <div className="flex items-center gap-1">
        <Sparkles size={16} className="text-active" />
        <b className="shrink-0 text-[13px]">AI 硬件助手</b>
        <button className="truncate mr-auto rounded-full bg-soft text-active text-[11px] px-2 py-1"
          title={online ? aiStatus?.model : '配置模型'} onClick={settings}>{online ? provider || aiStatus?.model : '本机辅助'}</button>
        <Button title="清空对话" disabled={!messages.length && !pending} className="size-7 px-0" onClick={clear}><Trash2 size={14} /></Button>
        <Button title="收起助手" className="size-7 px-0" onClick={() => update({ panel: false })}><PanelRightClose size={16} /></Button>
      </div>
      <div className="bg-subtle rounded-xl px-3 py-2 text-xs text-secondary">
        正在看：{boardName} · <b className="text-ink">{selectedRef || view}</b>
        {part && <div className="font-mono mt-1 text-muted">{[part.footprint, part.lcsc].filter(Boolean).join(' · ')}</div>}
      </div>
    </header>
    <div ref={log} role="log" className="flex-1 min-h-0 overflow-y-auto px-4 py-5 space-y-5 text-[13px]">
      {!messages.length && !pending && <div className="space-y-2">
        <Sparkles className="text-active" size={20} />
        <b className="block">{board ? '从这块板开始' : '从公开资料开始'}</b>
        <p className="text-secondary leading-6">{board ? '点选板上的器件，问我封装、采购或焊接顺序。点击回复下方的操作即可定位或筛选。' : '可以先核对资料与采购清单，追加 EDA 后再定位器件。'}</p>
      </div>}
      {messages.map((m, i) => <div key={i} className="space-y-4">
        <UserBubble turn={m} />
        <Reply reply={m.reply} />
      </div>)}
      {pending && <div className="space-y-3">
        <p className="ml-auto w-fit max-w-[90%] rounded-2xl bg-soft text-active px-3 py-2">{pending}</p>
        <p role="status" className="w-fit rounded-xl bg-subtle px-3 py-2 text-muted animate-pulse">正在分析板件…</p>
      </div>}
      {error && <p role="alert" className="text-error">{error}</p>}
    </div>
    <footer className="p-3 space-y-2">
      {image && <div className="flex gap-2 items-center bg-subtle rounded-xl p-2 text-xs">
        <img alt="待发图片" src={image.data_url} className="size-11 rounded-lg object-cover" />
        <div className="flex-1 min-w-0">
          <p className="truncate" title={image.name}>{image.name}</p>
          <p className="text-muted">{image.width} × {image.height} · {online ? '提问将发送图片' : '本机预览'}</p>
        </div>
        <Button title="移除图片" disabled={!!pending || picking} className="size-7 px-0" onClick={() => attach(undefined)}><X size={15} /></Button>
      </div>}
      <div className="flex gap-1.5 flex-wrap">
        {suggestions.map(q => <button key={q} disabled={!!pending || picking} className="text-xs px-2 py-1 rounded-full border text-secondary hover:text-active hover:border-brand" onClick={() => ask(q)}>{q}</button>)}
      </div>
      <div className="flex items-end p-2 gap-1 border rounded-2xl focus-within:border-brand shadow-card">
        <Button aria-label="传图诊断" title="传图诊断" disabled={!!pending || picking} className="size-8 px-0 text-active" onClick={() => pick()}>
          <Camera size={18} />
        </Button>
        <textarea onPaste={e => {
          const file = Array.from(e.clipboardData.files).find(f => f.type.startsWith('image/'))
          if (file) { e.preventDefault(); void pick(file) }
        }} aria-label="向 AI 提问" placeholder={board ? "问问这块板…" : "问问项目资料…"} className="flex-1 min-w-0 resize-none outline-none bg-transparent p-1 text-sm"
          maxLength={3000} rows={2} value={draft} onChange={e => type(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing && !e.repeat) { e.preventDefault(); ask(draft) } }} />
        {pending ? <Button title="停止等待" onClick={cancel} className="size-8 px-0"><Square size={14} /></Button> :
          <Button title="发送" variant="primary" disabled={picking || !draft.trim()} className="size-8 px-0" onClick={() => ask(draft)}><ArrowUp size={16} /></Button>}
      </div>
      <button className="text-[11px] text-muted text-left hover:text-active" onClick={settings}>
        {online && (messages.at(-1)?.scope !== scope || messages.at(-1)?.reply.mode !== 'local') ? aiStatus?.model + ' · ' + (config.ai_privacy_mode === 'full_context' ? '板件上下文' : '精简摘要') + ' · 含近期对话' :
          '当前为本机智能辅助 · 配置 API Key 解锁深度问答'}
      </button>
    </footer>
    {preview && <Modal title="发送前预览" close={cancel}>
      {image && <img src={image.data_url} alt={image.name} className="max-h-24 mb-2 rounded-lg" />}
      <pre className="overflow-auto max-h-[42vh] bg-subtle p-3 rounded-xl text-xs whitespace-pre-wrap">{preview.json}</pre>
      <div className="flex justify-end gap-2 mt-3"><Button onClick={cancel}>取消</Button>
        <Button variant="primary" onClick={() => run(preview.payload, false)}>确认发送</Button></div>
    </Modal>}
  </aside>
}
