import { useRef, useState } from 'react'
import { acceptMeta, useProject } from '../../stores/useAppStore'
import { ready, request } from '../../api/bridge'
import { Card } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { openLink } from './PartPhoto'
import type { CustomSource } from '../../types/forgelab'

const kinds = { note: '文字 / 视频笔记', link: '博客 / 视频链接', file: '导入本地文档 (.md/.txt)' }
type Kind = CustomSource['kind']
export function SourcesView() {
  const { project, projectMeta, hasLocalApi, askCopilot } = useProject()
  const [kind, choose] = useState<Kind>()
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [url, setUrl] = useState('')
  const [error, fail] = useState('')
  const [busy, lock] = useState(false)
  const file = useRef<HTMLInputElement>(null)
  async function change(id?: string, doc?: File) {
    lock(true)
    fail('')
    try {
      const api = await ready
      if (id) {
        const { meta } = await request(api.delete_project_source(project.key, id))
        acceptMeta(project, meta)
        return
      }
      if (!kind) return
      if (doc && (!/\.(md|txt)$/i.test(doc.name) || doc.size > 200 * 1024)) throw Error('请选择 200 KB 以内的 Markdown 或文本文件')
      const data = kind === 'file' ? (doc ? { content: new TextDecoder('utf-8', { fatal: true }).decode(await doc.arrayBuffer()).slice(0, 8000) } : {}) :
        { content, ...(kind === 'link' ? { url: url.trim() } : {}) }
      const result = await request(api.add_project_source({ project_key: project.key, kind, title: title.trim() || doc?.name || '', ...data }), 300000)
      if (result.cancelled) return
      if (result.meta) acceptMeta(project, result.meta)
      choose(undefined); setTitle(''); setContent(''); setUrl('')
    } catch (e) { fail(e instanceof Error ? e.message : '资料保存失败') }
    finally { lock(false) }
  }
  const sources = projectMeta?.custom_sources ?? []
  return <div className="space-y-4 enter">
    <Card className="space-y-4">
      <header className="flex justify-between items-center flex-wrap gap-2"><h2>补充资料库 · 自动同步给 AI</h2>
        <Button variant="primary" disabled={busy} onClick={() => { fail(''); choose(kind ? undefined : 'note') }}>{kind ? '取消' : '+ 补充资料'}</Button>
      </header>
      <p className="text-muted text-xs">提问时按当前隐私设置使用资料。链接请附要点，保存不会自动发送请求。</p>
      {kind && <div className="space-y-3 bg-canvas rounded-xl p-4">
        <div className="flex gap-1 flex-wrap">{(Object.keys(kinds) as Kind[]).map(k =>
          <Button key={k} disabled={busy} variant={kind === k ? 'active' : 'ghost'} onClick={() => choose(k)}>{kinds[k]}</Button>)}</div>
        <Input className="w-full" placeholder="资料标题" maxLength={120} value={title} onChange={e => setTitle(e.target.value)} />
        {kind === 'link' && <Input className="w-full" placeholder="https://" value={url} onChange={e => setUrl(e.target.value)} />}
        {kind !== 'file' && <textarea className="block bg-surface border rounded-xl w-full p-3" rows={5} maxLength={8000}
          placeholder={kind === 'note' ? '粘贴 B 站视频简介、作者博客要点或群聊避坑记录…' : '要点摘要（可选）'}
          value={content} onChange={e => setContent(e.target.value)} />}
        {kind === 'file' && <p className="text-xs text-muted">UTF-8 文本，最大 200 KB，保留前 8000 字。</p>}
        <input hidden type="file" accept=".md,.txt" ref={file} onChange={e => {
          const doc = e.target.files?.[0]
          if (doc) void change(undefined, doc)
          e.target.value = ''
        }} />
        <Button variant="primary" disabled={busy || (kind !== 'file' && !title.trim()) || (kind === 'link' && !/^https:\/\//i.test(url.trim())) || (kind === 'note' && !content.trim())}
          onClick={() => kind === 'file' && !hasLocalApi ? file.current?.click() : change()}>{kind === 'file' ? '选择文档并导入' : '保存资料'}</Button>
      </div>}
      {error && <p role="alert" className="text-error">{error}</p>}
      {!sources.length && <p className="text-secondary">还没有补充资料，可添加作者说明或装配记录。</p>}
      {sources.map(s => <article key={s.id} className="space-y-3 border rounded-xl p-4 break-words">
        <Badge>{kinds[s.kind]}</Badge> <b>{s.title}</b>
        <p className="whitespace-pre-wrap text-secondary line-clamp-4">{s.content || s.url}</p>
        <div className="flex gap-2 flex-wrap">
          {s.url && <Button onClick={() => openLink(s.url)}>打开链接 ↗</Button>}
          <Button variant="active" onClick={() => askCopilot('请结合补充资料《' + s.title + '》复核当前板的体检项和装配备注，说明依据。')}>让 AI 结合此资料复核</Button>
          <Button className="ml-auto text-error" disabled={busy} onClick={() => { if (window.confirm('删除《' + s.title + '》？')) void change(s.id) }}>删除</Button>
        </div>
      </article>)}
    </Card>
    <Card><h2>项目原始资料</h2>
      {!project.sources?.length && <p className="mt-3 text-muted">暂时没有资料</p>}
      {project.sources?.map(s => <div key={s.id} className="mt-4 border-t pt-3 break-words">
        <b>{s.title}</b>{s.url && /^https?:\/\//i.test(s.url) && <Button className="text-active" onClick={() => openLink(s.url)}>打开链接 ↗</Button>}
        <p className="text-secondary whitespace-pre-wrap">{s.snippet || s.url}</p>
      </div>)}
    </Card>
  </div>
}