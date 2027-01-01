import type { BoardGeometry, RealPad } from '../../types/forgelab'

export type Box = { x: number; y: number; w: number; h: number }
export type CanvasProps = {
  board: BoardGeometry
  bounds: Box
  selected: string[]
  tracedNet?: import('../../types/forgelab').BoardNet
  activeProbe?: import('../../types/forgelab').ProbePoint
  focusVersion: number
  focus?: string
  choose: (ref: string) => void
}
export function padBounds(pads: RealPad[], fallback: Box): Box {
  if (!pads.length) return fallback
  let l = Infinity, r = -Infinity, b = Infinity, t = -Infinity
  for (const p of pads) {
    const a = p.angle * Math.PI / 180, c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a))
    const dx = (c * p.w + s * p.h) / 2, dy = (s * p.w + c * p.h) / 2
    l = Math.min(l, p.x - dx)
    r = Math.max(r, p.x + dx)
    b = Math.min(b, p.y - dy)
    t = Math.max(t, p.y + dy)
  }
  return { x: (l + r) / 2, y: (b + t) / 2, w: r - l, h: t - b }
}

// 用浏览器的 SVG 实现计算曲线与圆弧的极值。
export function boardBounds(board: BoardGeometry, path: SVGPathElement) {
  const { x, y, width: w, height: h } = path.getBBox()
  const fallback = { x: x + w / 2, y: y + h / 2, w: w || 1, h: h || 1 }
  const pads = padBounds(Object.values(board.pads).flat(), fallback)
  if (!w || !h) return pads
  const l = Math.min(x, pads.x - pads.w / 2), b = Math.min(y, pads.y - pads.h / 2)
  const r = Math.max(x + w, pads.x + pads.w / 2), t = Math.max(y + h, pads.y + pads.h / 2)
  return { x: (r + l) / 2, y: (t + b) / 2, w: r - l, h: t - b }
}

export function footprints(board: BoardGeometry, bounds: Box) {
  const positions = new Map(board.components.map(c => [c.ref, c]))
  const size = Math.max(bounds.w, bounds.h) * .025
  return [...new Set([...positions.keys(), ...Object.keys(board.pads)])].map(ref => {
    const c = positions.get(ref)
    const pads = Object.hasOwn(board.pads, ref) ? board.pads[ref] : []
    const box = padBounds(pads, { x: c?.x ?? 0, y: c?.y ?? 0, w: size, h: size })
    return { ref, pads, box, back: c ? c.side === 'B' : pads[0]?.layer === 2 }
  })
}

// 组内跨度大时同时纳入同面的器件。翻面仍由当前位号决定。
export function focusBox(items: ReturnType<typeof footprints>, ref: string, selected: string[]) {
  const item = items.find(c => c.ref === ref)
  if (!item) return
  const group = new Set(selected)
  const boxes = items.filter(c => c.back === item.back && group.has(c.ref)).map(c => c.box)
  if (boxes.length < 2) return item
  const l = Math.min(...boxes.map(b => b.x - b.w / 2)), r = Math.max(...boxes.map(b => b.x + b.w / 2))
  const t = Math.max(...boxes.map(b => b.y + b.h / 2)), b = Math.min(...boxes.map(b => b.y - b.h / 2))
  return { ...item, box: { x: (l + r) / 2, y: (t + b) / 2, w: r - l, h: t - b } }
}
