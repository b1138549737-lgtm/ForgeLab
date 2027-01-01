import { useEffect, useRef, useState } from 'react'
import { Modal } from '../../components/ui/Modal'
import { Input } from '../../components/ui/Input'
import { update, useApp } from '../../stores/useAppStore'
import { views } from '../../types/forgelab'

type Command = { group: string; label: string; hint?: string; run: () => void }
const close = () => update({ commandOpen: false })

export function CommandPalette() {
  const open = useApp(s => s.commandOpen)
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'k') return
      e.preventDefault()
      if (e.repeat || e.isComposing) return
      const s = useApp.getState()
      if (!s.commandOpen && document.querySelector('dialog[open]')) return
      update({ commandOpen: !s.commandOpen })
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [])
  return open && <Commands />
}

function score(command: Command, query: string) {
  const label = command.label.toLowerCase()
  if (label === query) return 0
  if (label.startsWith(query)) return 1
  const text = label + ' ' + (command.hint ?? '').toLowerCase()
  if (text.includes(query)) return 2
  let index = 0
  for (const char of query) {
    index = text.indexOf(char, index)
    if (index < 0) return Infinity
    index++
  }
  return 3
}

function Commands() {
  const s = useApp()
  const { project, board, config } = s
  const [query, search] = useState('')
  const [index, move] = useState(0)
  const input = useRef<HTMLInputElement>(null)
  const active = useRef<HTMLButtonElement>(null)
  useEffect(() => input.current?.focus(), [])
  useEffect(() => active.current?.scrollIntoView({ block: 'nearest' }), [index, query])
  const commands: Command[] = []
  const action = (label: string, run: Command['run']) => commands.push({ group: '快捷操作', label, run })
  const view = (label: string, run: Command['run']) => commands.push({ group: '视图切换', label, run })
  if (project) {
    const geometry = project.board_geometries?.[board]
    if (board) {
      view('2D 焊盘视图', () => s.showModel(false))
      if (geometry) view('3D 实物模型', () => s.showModel(true))
    }
    for (const v of views.slice(1)) view(v, () => s.go(v))
    if (board) {
      action('打开板件体检', () => { s.showModel(false); update({ auditOpen: true }) })
      action('打开虚拟万用表', () => s.applyCopilotAction({ type: 'open_multimeter', rail_id: geometry?.rails?.[0]?.id ?? '', label: '万用表' }))
      action((s.solderAssist ? '关闭' : '开启') + '焊接辅助', () => {
        s.showModel(false)
        const pending = project.bom_preview.filter(p => p.id.startsWith(board + ':') && p.refs.some(ref => !s.done.includes(ref)))
        const selectedRef = s.solderAssist || pending.some(p => p.refs.includes(s.selectedRef))
          ? s.selectedRef : pending[0]?.refs.find(ref => !s.done.includes(ref)) ?? ''
        update({ selectedRef, highlightedRefs: [], grouped: !s.solderAssist,
          solderAssist: !s.solderAssist, railId: '', tracedNet: '' })
      })
    }
    action((s.panel ? '收起' : '展开') + ' AI 助手', () => update({ panel: !s.panel }))
    action('返回项目首页', s.home)
    const refs = new Map<string, string>()
    for (const c of geometry?.components ?? []) refs.set(c.ref, c.label)
    for (const ref of Object.keys(geometry?.pads ?? {})) if (!refs.has(ref)) refs.set(ref, '')
    for (const part of project.bom_preview ?? []) {
      if (!board || part.id.slice(0, part.id.lastIndexOf(':')) !== board) continue
      for (const ref of part.refs) refs.set(ref, [part.name, part.footprint, part.lcsc].join(' · '))
    }
    for (const [ref, hint] of refs) commands.push({
      group: '当前板器件位号', label: ref, hint,
      run: () => s.applyCopilotAction({ type: 'highlight_refs', refs: [ref], label: ref }),
    })
  }
  action('切换浅色 / 深色模式', () => s.save({ theme: config.theme === 'light' ? 'dark' : 'light' }))
  action('从嘉立创 EDA 导入', () => update({ importing: 'scan' }))
  action('重播新手交互引导', s.startOnboarding)
  action('偏好设置', () => update({ settings: true }))
  const q = query.trim().toLowerCase()
  const matches = commands.map(c => ({ ...c, rank: score(c, q) })).filter(c => isFinite(c.rank))
    .sort((a, b) => a.rank - b.rank)
  const groups = [...new Set(matches.map(c => c.group))]
  const rows = groups.flatMap(group => matches.filter(c => c.group === group))
  const selected = rows[index] ? index : 0
  function execute(command?: Command) {
    if (!command || s.loading) return
    if (s.onboardingStep !== null) s.finishOnboarding()
    close()
    command.run()
  }
  return <Modal title="搜索与命令" close={close}>
    <Input ref={input} role="combobox" aria-expanded aria-controls="commands"
      aria-activedescendant={rows.length ? 'cmd-' + selected : undefined}
      className="w-full" placeholder="搜索位号、型号、封装、立创编号或操作" value={query}
      onChange={e => { search(e.target.value); move(0) }}
      onKeyDown={e => {
        if (e.nativeEvent.isComposing) return
        if (e.key === 'Enter') { e.preventDefault(); execute(rows[selected]) }
        if (rows.length && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
          e.preventDefault()
          move((selected + (e.key === 'ArrowDown' ? 1 : -1) + rows.length) % rows.length)
        }
      }} />
    <div role="listbox" id="commands" className="mt-2 max-h-[52vh] overflow-auto text-sm">
      {!rows.length && <p className="py-4 text-center text-muted">没有匹配项</p>}
      {rows.map((c, i) => <div key={c.group + c.label}>
        {c.group !== rows[i - 1]?.group && <p className="px-3 pt-3 pb-1 text-muted text-xs">{c.group}</p>}
        <button role="option" aria-selected={selected === i} id={'cmd-' + i} disabled={s.loading}
          tabIndex={-1} ref={selected === i ? active : null} onClick={() => execute(c)}
          className="w-full text-left flex gap-3 items-center px-3 py-2 rounded-lg hover:bg-subtle aria-selected:bg-soft aria-selected:text-active">
          <span className="shrink-0">{c.label}</span><span className="truncate text-xs text-muted">{c.hint}</span>
        </button>
      </div>)}
    </div>
    <p className="mt-3 text-xs text-muted">↑ ↓ 选择　Enter 执行　Esc 关闭</p>
  </Modal>
}
