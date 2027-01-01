import { memo, useEffect, useMemo, useRef, useState } from 'react'
import { FlipHorizontal2, Layers, Maximize, Minus, Plus, Type } from 'lucide-react'
import type { RealPad, NetEnd, BoardNet } from '../../types/forgelab'
import { Button } from '../../components/ui/Button'
import { focusBox, footprints, type CanvasProps } from './geometry'

function NetOverlay({ net, u }: { net: BoardNet; u: number }) {
  const color = (layer: number) => layer === 1 ? 'var(--net-top)' : 'var(--net-bottom)'
  return <g pointerEvents="none" aria-label={net.name} strokeLinecap="round">
    {net.lines.map(([layer, x1, y1, x2, y2], i) => <line key={i} x1={x1} y1={y1} x2={x2} y2={y2}
      stroke={color(layer)} strokeWidth={3} vectorEffect="non-scaling-stroke" />)}
    {net.vias.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={u * .42} fill="var(--stage)"
      stroke="var(--net-via)" strokeWidth={u * .25} />)}
    {net.ends.map(([ref, pin, layer, x, y], i) => <circle className="net-light" key={i} cx={x} cy={y}
      r={u * .38} color={color(layer)} fill="currentColor" stroke="var(--silk)" strokeWidth={u * .1}>
      <title>{ref}.{pin}</title>
    </circle>)}
  </g>
}

function Probe({ end, positive, r }: { end: NetEnd; positive: boolean; r: number }) {
  const [ref, pin, , x, y] = end
  return <g transform={`translate(${x} ${y}) scale(${r})`} pointerEvents="none"
    aria-label={(positive ? '红笔 ' : '黑笔 ') + ref + '.' + pin} color={positive ? 'var(--probe-red)' : 'var(--probe-black)'}>
    <circle className="probe-ring" r="1.14" stroke={positive ? 'currentColor' : 'white'} strokeWidth=".13" fill="none" />
    <circle r="1" fill="currentColor" stroke="white" strokeWidth=".12" />
    <path d={positive ? 'M-.5 0H.5M0 -.5V.5' : 'M-.5 0H.5'} stroke="white" strokeLinecap="round" strokeWidth=".17" />
  </g>
}

function Pad({ p }: { p: RealPad }) {
  const { x, y, w, h, angle, hole, kind } = p
  // 兼容保留原始 mil 孔径的快照。孔径超出焊盘时按 10 mil 坐标显示。
  const scale = hole && (hole[1] > w || (hole[2] ?? 0) > h) ? .1 : 1
  const dw = (hole?.[1] ?? 0) * scale
  const dh = hole?.[0] === 'SLOT' ? (hole[2] || hole[1]) * scale : dw
  return <g transform={`translate(${x} ${y}) rotate(${angle})`}>
    {kind === 'ELLIPSE' ? <ellipse rx={w / 2} ry={h / 2} /> :
      <rect x={-w / 2} y={-h / 2} width={w} height={h}
        rx={kind === 'RECT' ? 0 : Math.min(w, h) * (kind === 'ROUND' ? .22 : .5)} />}
    {hole && <rect x={-dw / 2} y={-dh / 2} width={dw} height={dh} rx={Math.min(dw, dh) / 2}
      transform={`rotate(${hole[3] || 0})`} fill="var(--stage)" stroke="none" />}
  </g>
}

const Layer = memo(function Layer({ paths, color, unit }: {
  paths?: [number, string][]; color: string; unit: number
}) {
  return <g stroke={color} strokeLinejoin="round" strokeLinecap="round">
    {paths?.map(([width, d], i) => <path key={i} d={d} fillRule="evenodd"
      fill={width < 0 ? color : 'none'} strokeWidth={width < 0 ? 0 : width || unit * .09} />)}
  </g>
})

type DrawingProps = CanvasProps & { back: boolean; copper: boolean; silk: boolean }
const Drawing = memo(function Drawing({ board, bounds, back, copper, silk, selected, choose, tracedNet }: DrawingProps) {
  const items = useMemo(() => footprints(board, bounds), [board, bounds])
  const endpoints = new Set(tracedNet?.ends.map(([ref, pin]) => ref + "." + pin))
  const highlights = new Set(selected)
  const u = Math.max(bounds.w, bounds.h) / 100
  const layer = (id: number, color: string) => <Layer paths={board.layers[id]} color={color} unit={u} />
  return <>
    <path d={board.border} fillRule="evenodd" fill={board.warning?.includes('未能拼成') ? 'none' : 'var(--mask)'}
      stroke="var(--trace)" strokeWidth={u * .22} />
    {copper && layer(back ? 2 : 1, 'var(--trace)')}
    {layer(12, 'var(--stage)')}
    {silk && layer(back ? 4 : 3, 'var(--silk)')}
    {items.map(({ ref, pads, box, back: bottom }) => {
      const visible = pads.filter(p => p.layer === 12 || p.layer === (back ? 2 : 1))
      if (bottom !== back && !visible.length) return null
      const active = highlights.has(ref)
      const { x, y, w, h } = box
      const gap = u * .35
      return <g key={ref} role="button" aria-label={ref} tabIndex={0} className="cursor-pointer pcb-part"
        onClick={() => choose(ref)} onKeyDown={e => { if (e.key === 'Enter') choose(ref) }}
        fill={active ? 'var(--accent-copper)' : 'var(--pad)'}>
        <rect x={x - w / 2 - gap} y={y - h / 2 - gap} width={w + gap * 2} height={h + gap * 2} rx={gap}
          stroke={active ? 'var(--accent-copper)' : 'transparent'} vectorEffect="non-scaling-stroke" strokeWidth={active ? 2 : 1.5}
          fill={active ? 'var(--accent-copper)' : 'transparent'} fillOpacity=".17"
          className={active ? 'pcb-glow' : ''} />
        {visible.map((p, i) => <g key={i} opacity={tracedNet && !endpoints.has(ref + "." + p.pin) ? .35 : 1}><Pad p={p} /></g>)}
        {(silk || active) && <text textAnchor="middle" fontSize={u * 1.2} fontFamily="monospace"
          fill={active ? 'var(--pad)' : 'var(--silk)'} pointerEvents="none"
          transform={`translate(${x} ${y + h / 2 + gap * 2}) scale(${back ? -1 : 1} -1)`}>{ref}</text>}
      </g>
    })}
    {tracedNet && <NetOverlay net={tracedNet} u={u} />}
  </>
})

export default function PcbCanvas2D(props: CanvasProps) {
  const { bounds, board, focus, activeProbe, tracedNet } = props
  const svg = useRef<SVGSVGElement>(null)
  const [back, flip] = useState(false), [copper, traces] = useState(true), [silk, print] = useState(true)
  const [camera, move] = useState(bounds)
  const drag = useRef<{ x: number; y: number; id: number; moved: boolean } | null>(null)
  const animation = useRef(0)
  const stop = () => cancelAnimationFrame(animation.current)
  const unit = Math.max(bounds.w, bounds.h)
  useEffect(() => {
    stop()
    if (activeProbe) {
      const { red, black, face } = activeProbe
      flip(face === 2)
      const x = (red[3] + black[3]) / 2, y = (red[4] + black[4]) / 2
      const span = Math.max(Math.hypot(red[3] - black[3], red[4] - black[4]) * 6, unit * .06)
      const start = performance.now()
      const animate = (now: number) => {
        const t = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 :
          1 - Math.pow(1 - Math.min(1, Math.max(0, now - start) / 320), 3)
        move({
          x: camera.x + (x - camera.x) * t, y: camera.y + (y - camera.y) * t,
          w: camera.w + (span - camera.w) * t, h: camera.h + (span - camera.h) * t
        })
        if (t < 1) animation.current = requestAnimationFrame(animate)
      }
      animation.current = requestAnimationFrame(animate)
      return stop
    }
    if (tracedNet && !focus) {
      const points = [...tracedNet.ends.map(e => [e[3], e[4]]), ...tracedNet.vias]
      for (const [, x, y, a, b] of tracedNet.lines) points.push([x, y], [a, b])
      if (points.length) {
        let left = Infinity, right = -Infinity, bottom = Infinity, top = -Infinity
        for (const [x, y] of points) {
          left = Math.min(left, x)
          right = Math.max(right, x)
          bottom = Math.min(bottom, y)
          top = Math.max(top, y)
        }
        move({ x: (left + right) / 2, y: (top + bottom) / 2, w: Math.max(unit * .22, (right - left) * 1.35), h: Math.max(unit * .22, (top - bottom) * 1.6) })
        return
      }
    }
    if (!focus) { move(bounds); return }
    const target = focusBox(footprints(board, bounds), focus, props.selected)
    if (!target) return
    flip(target.back)
    const { x, y, w, h } = target.box
    const scale = Math.min(1, Math.max(.27, 1.5 * w / bounds.w, 1.5 * h / bounds.h))
    move(scale === 1 ? bounds : { x, y, w: bounds.w * scale, h: bounds.h * scale })
  }, [focus, board, bounds, props.focusVersion, activeProbe, tracedNet])
  function zoom(factor: number) {
    stop()
    move(c => {
      const k = Math.max(bounds.w / 100, Math.min(bounds.w * 3, c.w * factor)) / c.w
      return { ...c, w: c.w * k, h: c.h * k }
    })
  }
  useEffect(() => {
    const node = svg.current!
    function wheel(e: WheelEvent) {
      e.preventDefault()
      zoom(Math.exp(Math.sign(e.deltaY) * .16))
    }
    node.addEventListener('wheel', wheel, { passive: false })
    return () => node.removeEventListener('wheel', wheel)
  }, [bounds])
  const margin = unit * .06 * camera.w / bounds.w
  const w = camera.w + margin * 2, h = camera.h + margin * 2, sign = back ? -1 : 1
  const radius = activeProbe ? Math.min(Math.hypot(activeProbe.red[3] - activeProbe.black[3], activeProbe.red[4] - activeProbe.black[4]) * .23, Math.min(w, h) * .043) : 0
  return <>
    <svg ref={svg} aria-label="PCB 二维板图" className="absolute inset-0 size-full touch-none select-none cursor-grab active:cursor-grabbing"
      viewBox={`${sign * camera.x - w / 2} ${-camera.y - h / 2} ${w} ${h}`}
      onPointerDown={e => {
        stop()
        if (e.button !== 0) return
        const target = e.target as Element
        target.setPointerCapture(e.pointerId)
        drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId, moved: false }
      }}
      onPointerMove={e => {
        const d = drag.current
        if (!d || d.id !== e.pointerId || !(e.buttons & 1)) return
        const dx = e.clientX - d.x, dy = e.clientY - d.y
        if (!d.moved && Math.hypot(dx, dy) < 4) return
        d.moved = true
        const scale = e.currentTarget.getScreenCTM()!.a
        move(c => ({ ...c, x: c.x - sign * dx / scale, y: c.y + dy / scale }))
        d.x = e.clientX
        d.y = e.clientY
      }}
      onClickCapture={e => { if (drag.current?.moved && e.detail) e.stopPropagation(); drag.current = null }}>
      <g transform={`scale(${sign} -1)`}><Drawing {...props} back={back} copper={copper} silk={silk} />
        {activeProbe && <>
          <Probe end={activeProbe.red} positive r={radius} />
          <Probe end={activeProbe.black} positive={false} r={radius} />
        </>}
      </g>
    </svg>
    {tracedNet && <div className="absolute left-3 bottom-3 flex flex-wrap gap-3 bg-panel rounded-xl px-3 py-2 text-xs pointer-events-none">
      <b>{tracedNet.name}</b>
      <span className="text-[var(--net-top)]">● 顶层</span><span className="text-[var(--net-bottom)]">● 底层</span>
      <span className="text-[var(--net-via)]">◎ 过孔</span>
      <span>{tracedNet.ends.slice(0, 5).map(([ref, pin]) => ref + '.' + pin).join(' · ')}{tracedNet.ends.length > 5 ? ' …' : ''}</span>
    </div>}
    <div className="pcb-tools">
      <Button title="水平翻转板件" onClick={() => flip(!back)}><FlipHorizontal2 size={15} />{back ? '背面 B' : '正面 T'}</Button>
      <Button title="铜层" aria-pressed={copper} onClick={() => traces(!copper)}><Layers size={16} /></Button>
      <Button title="丝印" aria-pressed={silk} onClick={() => print(!silk)}><Type size={16} /></Button>
      <Button title="缩小" onClick={() => zoom(1.3)}><Minus size={16} /></Button>
      <Button title="放大" onClick={() => zoom(1 / 1.3)}><Plus size={16} /></Button>
      <Button title="适应整板" onClick={() => { stop(); move(bounds) }}><Maximize size={16} /></Button>
    </div>
  </>
}
