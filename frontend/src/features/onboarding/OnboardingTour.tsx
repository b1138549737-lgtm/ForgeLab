import { useLayoutEffect, useRef, useState } from 'react'
import { Button } from '../../components/ui/Button'
import { useApp } from '../../stores/useAppStore'

const steps = [
  ['board-stage', '真实 2D / 3D 交互板图', '按立创 EDA 真实坐标绘制。点焊盘查型号与封装，焊接时可整组高亮同料号器件。'],
  ['btn-audit', '一键板件体检', '打板买料前先检查跨板核心件冲突和细间距焊接难点。比如本板的 CP2102N 采用 QFN-28 封装，引脚间距仅 0.5 mm。'],
  ['btn-meter', '虚拟万用表排错', '沿 +5V → +3V3 供电路径查看红黑表笔位置，填入读数逐级排查。没有网络表时，也能自由选点、手动录入电压。'],
  ['tab-bom', '总览与采购 BOM', '按型号与封装归组，查看立创料号和可用的元件实物图。通过「文件」菜单一键导出当前板的采购 CSV。'],
  ['btn-ai', 'AI 硬件副驾驶', '右上角的助手能结合板图、BOM 和你提供的排错读数，用大白话给出建议。点击回复中的定位按钮，就能在板上高亮相关器件。'],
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

export function OnboardingTour() {
  const step = useApp(s => s.onboardingStep)
  return step === null ? null : <Spotlight step={step} />
}

function Spotlight({ step }: { step: number }) {
  const finish = useApp(s => s.finishOnboarding)
  const move = useApp(s => s.setOnboardingStep)
  const [anchor, title, description] = steps[step]
  const card = useRef<HTMLDivElement>(null)
  const [layout, place] = useState<ReturnType<typeof position>>()
  const last = step === steps.length - 1

  useLayoutEffect(() => {
    const box = card.current!
    const target = document.querySelector<HTMLElement>('[data-tour="' + anchor + '"]')
    if (!target) return
    const measure = () => place(position(target.getBoundingClientRect(), box.getBoundingClientRect()))
    const observer = new ResizeObserver(measure)
    observer.observe(box)
    observer.observe(target)
    if (target.parentElement) observer.observe(target.parentElement)
    target.scrollIntoView({ block: 'nearest', inline: 'nearest' })
    measure()
    box.focus({ preventScroll: true })
    window.addEventListener('resize', measure)
    document.addEventListener('scroll', measure, true)
    document.addEventListener('animationend', measure)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', measure)
      document.removeEventListener('scroll', measure, true)
      document.removeEventListener('animationend', measure)
    }
  }, [anchor])

  useLayoutEffect(() => {
    function key(e: KeyboardEvent) {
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

  return <div className="fixed inset-0 z-[100] overflow-hidden" role="dialog" aria-modal="true" aria-labelledby="tour-title">
    {layout && <div className="absolute rounded-xl motion-safe:transition-all duration-300"
      style={{ ...layout.frame, boxShadow: '0 0 0 3px var(--brand, var(--accent-primary)), 0 0 0 9999px rgba(10, 14, 24, 0.56)' }} />}
    <div ref={card} tabIndex={-1} style={layout?.card}
      className="absolute w-[392px] max-w-[calc(100vw-32px)] rounded-2xl bg-surface text-ink border shadow-lift outline-none">
      <div style={layout?.arrow} className={'absolute size-3.5 rotate-45 bg-surface ' + (layout?.above ? 'border-b border-r' : 'border-l border-t')} />
      <div className="relative px-5 py-4 space-y-2 max-h-[calc(100dvh-34px)] overflow-auto" aria-live="polite">
        <div className="flex items-center gap-3">
          <span className="bg-soft text-active rounded-full font-semibold text-xs px-2.5 py-1">{step + 1} / {steps.length}</span>
          <h2 className="text-base font-semibold" id="tour-title">{title}</h2>
        </div>
        <p className="text-sm leading-6 text-secondary">{description}</p>
        <div className="flex gap-2 flex-wrap">
          <Button className="mr-auto px-1" onClick={finish}>跳过引导</Button>
          <Button variant="outline" disabled={!step} onClick={() => move(step - 1)}>上一步</Button>
          <Button variant="primary" onClick={last ? finish : () => move(step + 1)}>{last ? '开始体验' : '下一步'}</Button>
        </div>
      </div>
    </div>
  </div>
}
