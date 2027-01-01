import { Gauge, Route, Check, Crosshair, Layers, ListFilter } from 'lucide-react'
import type { ChatTurn, CopilotReply } from '../../types/forgelab'
import { useApp } from '../../stores/useAppStore'

export function UserBubble({ turn }: { turn: ChatTurn }) {
  return <div className="ml-auto max-w-[90%] w-fit rounded-2xl rounded-tr-sm bg-brand text-inverse px-3 py-2 whitespace-pre-wrap break-words">
    {turn.image && <img className="mb-2 max-w-full max-h-28 rounded-lg" src={turn.image.data_url} alt={turn.image.name} />}
    {turn.question}
  </div>
}

function inline(text: string) {
  return text.split(/(\x60[^\x60]+\x60|\b[A-Z]{1,8}\d+[A-Z]?\b|\*\*[^*]+\*\*)/g).map((s, i) =>
    i % 2 === 0 ? s : s.startsWith('**') ? <strong key={i}>{s.slice(2, -2)}</strong> :
      <code key={i} className="px-1 rounded bg-warm text-ember text-xs">{s.replaceAll('\x60', '')}</code>)
}

function paragraphs(text: string) {
  const lines = text.split(/\r?\n/)
  const blocks = []
  for (let i = 0; i < lines.length;) {
    const line = lines[i++].trim()
    if (!line) continue
    const ordered = /^\d+[.)、]\s*/
    const bullet = /^[-*•]\s+/
    const pattern = ordered.test(line) ? ordered : bullet.test(line) ? bullet : null
    if (!pattern) {
      blocks.push(<p key={i}>{inline(line)}</p>)
      continue
    }
    const items = [line]
    while (i < lines.length && pattern.test(lines[i].trim())) items.push(lines[i++].trim())
    const List = pattern === ordered ? 'ol' : 'ul'
    blocks.push(<List key={i} className={List === 'ol' ? 'list-decimal pl-5' : 'list-disc pl-5'}>
      {items.map((item, j) => <li key={j}>{inline(item.replace(pattern, ''))}</li>)}
    </List>)
  }
  return blocks
}

const icons = { dismiss_audit_finding: Check, update_part_note: Check, open_multimeter: Gauge, trace_net: Route, highlight_refs: Crosshair, switch_view: Layers, filter_bom: ListFilter, mark_soldered: Check }
export function Reply({ reply }: { reply: CopilotReply }) {
  const apply = useApp(s => s.applyCopilotAction)
  return <div className="space-y-2 leading-6">
    {!!reply.trace?.length && <details className="rounded-xl bg-subtle p-2 text-xs text-secondary">
      <summary className="text-active">✦ 已完成 {reply.trace.length} 步板件检索</summary>
      <ol className="list-decimal pl-5 mt-2 space-y-1">{reply.trace.map((step, i) => <li key={i}>{step}</li>)}</ol>
    </details>}
    {paragraphs(reply.answer)}
    <div className="text-muted text-[11px] leading-4">{reply.provider_label} · {reply.badge}</div>
    <div className="flex flex-wrap gap-1.5">
      {reply.actions.map((action, i) => {
        const Icon = icons[action.type]
        const label = action.type === 'mark_soldered' ? '标记已焊 · ' + action.refs.join('、') : action.label
        return <button key={i} onClick={() => {
          if (action.type === 'dismiss_audit_finding' || action.type === 'update_part_note') {
            const change = action.type === 'update_part_note' ? '写入 ' + action.refs.join('、') + ' 备注\n' + action.note :
              '核实体检项并更新得分\n' + action.reason
            if (!window.confirm(change + '\n依据《' + action.source_title + '》\n确认保存？')) return
          }
          apply(action)
        }}
          className="inline-flex items-center gap-1 text-left text-xs text-active rounded-2xl px-2.5 py-1.5 bg-soft hover:shadow-card">
          <Icon size={13} />{label}
        </button>
      })}
    </div>
  </div>
}
