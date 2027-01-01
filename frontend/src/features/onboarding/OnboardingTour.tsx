import { useLayoutEffect, useRef, useState } from 'react'
import { Modal } from '../../components/ui/Modal'
import { Button } from '../../components/ui/Button'
import { useApp } from '../../stores/useAppStore'

import { views } from '../../types/forgelab'
const steps = [
  ['board-stage', '认识真实板图', '点任意焊盘或元件，查看位号与封装。'],
  ['btn-3d', '切换到 3D', '点击 3D，观察器件高度与整板布局。'],
  ['btn-audit', '板件体检', '检查跨板冲突和细间距封装。关闭体检后继续。'],
  ['btn-meter', '虚拟万用表', '打开万用表，查看 +5V → +3V3 的红黑表笔测点。'],
  ['btn-assist', '开启焊接辅助', '点击「焊接辅助」，按同料号整组高亮并逐组打卡，底部实时记录焊接进度。'],
  ['tab-bom', '采购清单', '打开 BOM 查看商品图。点击卡片可查手册、写备注。'],
  ['tab-flash', '烧录与调试', '查看离线固件防错核对和串口探测入口。'],
  ['tab-sources', '补充项目资料', '在这里添加作者博客和 B 站视频笔记，供 AI 复核。'],
  ['btn-ai', '硬件副驾驶', '打开 AI 助手，结合板图和资料提问。'],
]
const clamp = (n: number, max: number) => Math.max(16, Math.min(n, max - 16))
function position(target: DOMRect, card: DOMRect) {
  const { width, height } = card
  const center = target.left + target.width / 2
  const left = clamp(center - width / 2, innerWidth - width)
  const below = innerHeight - target.bottom
  const above = below < height + 36 && target.top > below && target.top >= height + 36
  const top = clamp(above ? target.top - height - 20 : target.bottom + 20, innerHeight - height)
  return {
    frame: { left: target.left, top: target.top, width: target.width, height: target.height },
    card: { left, top },
    arrow: { left: clamp(center - left, width) - 7, [above ? 'bottom' : 'top']: -7 },
    above,
  }
}

export function WelcomeModal() {
  const open = useApp(s => s.welcomePrompt)
  const dismiss = useApp(s => s.dismissWelcome)
  const start = useApp(s => s.startOnboarding)
  if (!open) return null
  return <Modal title="欢迎使用 ForgeLab" close={dismiss}>
    <p className="leading-6 text-secondary">想用 1 分钟体验真实的 ESP32 开源教程板吗？</p>
    <p className="mt-3 rounded-xl bg-soft p-3 leading-6 text-active">跟着 9 个互动步骤探索 2D/3D 板图、板件体检、万用表、焊接辅助、采购 BOM 与 AI 副驾驶。</p>
    <div className="mt-5 flex flex-wrap justify-end gap-2">
      <Button variant="outline" onClick={dismiss}>暂不需要，进入首页</Button>
      <Button variant="primary" onClick={start}>开始互动教程</Button>
    </div>
  </Modal>
}

export function OnboardingTour() {
  const step = useApp(s => s.onboardingStep)
  return step === null ? null : <Spotlight step={step} />
}

function Spotlight({ step }: { step: number }) {
  const done = useApp(s => step === 8 && s.panel)
  useLayoutEffect(() => useApp.subscribe((s, prev) => {
    if (s.onboardingStep !== step || prev.onboardingStep !== step) return
    const hit = [
      !!s.selectedRef && s.selectedRef !== prev.selectedRef,
      s.model && !prev.model, s.auditOpen && !prev.auditOpen,
      !!s.railId && !prev.railId,
      s.solderAssist && !prev.solderAssist,
      ...views.slice(1).map(v => s.view === v && prev.view !== v),
    ][step]
    if (hit) s.setOnboardingStep(step + 1)
  }), [step])
  const finish = useApp(s => s.finishOnboarding)
  const move = useApp(s => s.setOnboardingStep)
  const [anchor, title, description] = steps[step]
  const card = useRef<HTMLDivElement>(null)
  const [layout, place] = useState<ReturnType<typeof position>>()
  const last = step === steps.length - 1

  useLayoutEffect(() => {
    const box = card.current!
    let target: HTMLElement | null = null
    let frame = 0
    const resize = new ResizeObserver(schedule)
    function measure() {
      const node = document.querySelector<HTMLElement>('[data-tour="' + anchor + '"]')
      if (node !== target) {
        resize.disconnect()
        resize.observe(box)
        target = node
        if (node) {
          resize.observe(node)
          if (node.parentElement) resize.observe(node.parentElement)
          node.scrollIntoView({ block: 'nearest', inline: 'nearest' })
        }
      }
      if (node) place(position(node.getBoundingClientRect(), box.getBoundingClientRect()))
      else place(undefined)
    }
    function schedule() {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(measure)
    }
    const observer = new MutationObserver(schedule)
    observer.observe(document.body, { childList: true, subtree: true })
    measure()
    schedule()
    box.focus({ preventScroll: true })
    window.addEventListener('resize', measure)
    document.addEventListener('scroll', measure, true)
    document.addEventListener('animationend', measure)
    return () => {
      observer.disconnect()
      cancelAnimationFrame(frame)
      resize.disconnect()
      window.removeEventListener('resize', measure)
      document.removeEventListener('scroll', measure, true)
      document.removeEventListener('animationend', measure)
    }
  }, [anchor])

  useLayoutEffect(() => {
    function key(e: KeyboardEvent) {
      if (useApp.getState().auditOpen || useApp.getState().commandOpen) return
      if (e.key === 'Tab') {
        const buttons = Array.from(card.current!.querySelectorAll<HTMLButtonElement>('button:enabled'))
        const index = buttons.findIndex(b => b === document.activeElement)
        buttons[index < 0 && e.shiftKey ? buttons.length - 1 :
          (index + (e.shiftKey ? -1 : 1) + buttons.length) % buttons.length].focus()
      } else if (e.key === 'Escape') finish()
      else if (e.key === 'ArrowLeft') move(step - 1)
      else if (e.key === 'ArrowRight' || (e.key === 'Enter' && !(e.target instanceof HTMLButtonElement))) {
        if (last) finish()
        else move(step + 1)
      } else return
      e.preventDefault()
      e.stopPropagation()
    }
    window.addEventListener('keydown', key, true)
    return () => window.removeEventListener('keydown', key, true)
  }, [step, last, move, finish])

  const rect = layout?.frame
  return <div className="pointer-events-none fixed inset-0 z-[100] overflow-hidden" role="region" aria-labelledby="tour-title">
    {rect && <>
      {[
        { top: 0, left: 0, right: 0, height: rect.top },
        { top: rect.top + rect.height, left: 0, right: 0, bottom: 0 },
        { top: rect.top, height: rect.height, left: 0, width: rect.left },
        { top: rect.top, height: rect.height, left: rect.left + rect.width, right: 0 },
      ].map((style, i) => <div key={i} style={style} className="fixed pointer-events-auto bg-[#0a0e18]/55" />)}
      <div className="fixed rounded-xl ring-2 ring-brand pointer-events-none" style={rect}>
        <div className="absolute -inset-1 rounded-xl ring-4 ring-brand/40 motion-safe:animate-pulse" />
      </div>
    </>}
    <div ref={card} tabIndex={-1} style={layout?.card}
      className="pointer-events-auto absolute w-[392px] max-w-[calc(100vw-32px)] rounded-2xl bg-surface text-ink border shadow-lift outline-none">
      <div style={layout?.arrow} className={'absolute size-3.5 rotate-45 bg-surface ' + (layout?.above ? 'border-b border-r' : 'border-l border-t')} />
      <div className="relative px-4 py-3 space-y-1.5 max-h-[calc(100dvh-34px)] overflow-auto" aria-live="polite">
        <div className="flex items-center gap-3">
          <span className="bg-soft text-active rounded-full font-semibold text-xs px-2.5 py-1">{step + 1} / {steps.length}</span>
          <h2 className="text-base font-semibold" id="tour-title">{done ? '全部体验完成' : title}</h2>
        </div>
        <p className="text-sm leading-5 text-secondary">{done ? '现在可以向助手提问，或返回首页打开自己的项目。' : description}</p>
        <p className="rounded-lg px-2 py-1 text-xs bg-soft text-active">{done ? '已完成 9 步体验' : '👆 直接点击高亮区域体验'}</p>
        <div className="flex gap-2 flex-wrap">
          <Button className="mr-auto px-1" onClick={finish}>跳过引导</Button>
          <Button variant="outline" disabled={!step} onClick={() => move(step - 1)}>上一步</Button>
          <Button variant="primary" onClick={last ? finish : () => move(step + 1)}>{last ? '开始使用' : '下一步'}</Button>
        </div>
      </div>
    </div>
  </div>
}
