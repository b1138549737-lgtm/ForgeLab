import { useEffect, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, Copy, Cpu, Minus, Square, X } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { isDemoProject, mock } from '../../api/demo'
import { Modal } from '../../components/ui/Modal'
import { update, useApp } from '../../stores/useAppStore'

type Action = [string, () => void, boolean?]
function report(error: unknown) {
  update({
    notice: error instanceof TypeError ? '请更新桌面端以使用此功能' :
      error instanceof Error ? error.message : '操作未完成'
  })
}

export function TitleBar() {
  const s = useApp()
  const [menu, show] = useState('')
  const [help, explain] = useState(false)
  const [exporting, busy] = useState(false)
  const [info, windowState] = useState({ frameless: false, maximized: false })
  const nav = useRef<HTMLElement>(null)
  const { project, board, loading } = s
  useEffect(() => {
    let timer = 0
    async function sync() {
      const api = await ready
      if (api.window_info) windowState(await request(api.window_info()))
    }
    const resize = () => {
      clearTimeout(timer)
      timer = window.setTimeout(() => void sync().catch(report), 180)
    }
    void sync().catch(report)
    window.addEventListener('resize', resize)
    return () => { clearTimeout(timer); window.removeEventListener('resize', resize) }
  }, [])
  useEffect(() => {
    if (!menu) return
    const outside = (e: Event) => { if (!nav.current?.contains(e.target as Node)) show('') }
    const escape = (e: KeyboardEvent) => { if (e.key === 'Escape') show('') }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('focusin', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('focusin', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [menu])
  async function control(action: 'min' | 'max' | 'close') {
    if (!info.frameless) return
    try {
      const api = await ready
      if (action === 'max') {
        const { maximized } = await request(api.window_toggle_maximize())
        windowState({ frameless: true, maximized })
      } else await request(action === 'min' ? api.window_minimize() : api.window_close())
    } catch (e) { report(e) }
  }
  async function exportCsv() {
    if (!project || exporting) return
    busy(true)
    try {
      const api = s.demo || isDemoProject(project.key) ? mock : await ready
      const result = await request(api.export_bom_csv(project.key, board), 300000)
      if (!result.cancelled) update({ notice: result.path ? 'BOM 已导出至 ' + result.path : '已发起 BOM 下载' })
    } catch (e) { report(e) }
    finally { busy(false) }
  }
  const scan = () => update({ importing: 'scan' })
  const menus: Record<string, Action[]> = {
    文件: [
      ['从嘉立创 EDA 导入…', scan],
      ['导入本地板图快照…', () => update({ importing: 'local' })],
      ['导出当前板 BOM (CSV)', exportCsv, !board || !project || exporting],
      ['返回项目首页', s.home, !project],
    ],
    视图: [
      ['2D 焊盘视图', () => s.showModel(false), !project],
      ['3D 实物模型', () => s.showModel(true), !project?.board_geometries?.[board]],
      ['切换浅色 / 深色模式', () => s.save({ theme: s.config.theme === 'light' ? 'dark' : 'light' })],
      ['展开 / 收起 AI 助手', () => update({ panel: !s.panel }), !project],
    ],
    工具: [['同步或追加当前板件', scan, !project || isDemoProject(project.key)], ['偏好设置', () => update({ settings: true })]],
    帮助: [['新手交互引导', s.startOnboarding, s.loading], ['快捷键与使用说明', () => explain(true)]],
  }
  return <header className="relative z-40 flex items-center shrink-0 h-9 border-b bg-surface select-none text-xs text-secondary">
    <span className="mx-3 size-[18px] rounded-md grid place-items-center bg-brand text-inverse"><Cpu size={14} /></span>
    <button aria-label="后退" className="chrome-item" disabled={loading || !s.past.length} onClick={() => s.travel(true)}><ChevronLeft size={16} /></button>
    <button aria-label="前进" className="chrome-item" disabled={loading || !s.future.length} onClick={() => s.travel(false)}><ChevronRight size={16} /></button>
    <nav ref={nav} className="ml-1 flex">
      {Object.entries(menus).map(([label, actions]) => <div key={label} className="relative">
        <button className="chrome-item" aria-expanded={menu === label} onClick={() => show(menu === label ? '' : label)}>{label}</button>
        {menu === label && <div className="enter absolute top-full mt-1 min-w-52 p-1 rounded-xl shadow-lift border bg-surface max-[520px]:fixed max-[520px]:left-2 max-[520px]:top-8">
          {actions.map(([name, act, disabled]) => <button key={name} disabled={disabled || loading}
            onClick={() => { show(''); act() }}
            className="w-full text-left px-3 py-2 rounded-lg enabled:hover:bg-soft enabled:hover:text-active">{name}</button>)}
        </div>}
      </div>)}
    </nav>
    <div className="pywebview-drag-region flex-1 min-w-0 h-full text-center leading-9 truncate text-muted px-2"
      onDoubleClick={() => control('max')}>
      <span className="pointer-events-none block truncate min-[900px]:absolute min-[900px]:top-0 min-[900px]:left-1/2 min-[900px]:-translate-x-1/2 min-[900px]:max-w-[calc(100%-560px)]">
        ForgeLab{project && ' · ' + project.title}
      </span>
    </div>
    {info.frameless && <div className="flex h-full">
      <button className="window-key" aria-label="最小化" onClick={() => control('min')}><Minus size={14} /></button>
      <button className="window-key" aria-label={info.maximized ? '还原' : '最大化'} onClick={() => control('max')}>
        {info.maximized ? <Copy size={12} /> : <Square size={12} />}
      </button>
      <button className="window-key close-key" aria-label="关闭窗口" onClick={() => control('close')}><X size={16} /></button>
    </div>}
    {help && <Modal title="快捷键与使用说明" close={() => explain(false)}>
      <div className="space-y-3 text-sm leading-6 text-secondary">
        <p>用左上角箭头后退和前进。按 Esc 关闭菜单。</p>
        <p>滚轮缩放。左键拖动平移 2D 板图或旋转 3D 模型，右键拖动平移 3D 模型。</p>
        <p>拖动 AI 助手左侧分隔线调整宽度，点击右上角胶囊按钮收起助手。</p>
        <p>在首页选择 EDA 工程后可导入全部板件或当前板。进入已保存的新版项目后，使用「追加 / 同步 EDA」更新板件。</p>
      </div>
    </Modal>}
  </header>
}
