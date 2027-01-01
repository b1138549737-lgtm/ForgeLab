import type { BoardGeometry, RealPad } from '../types/forgelab'

// 尺寸按毫米构造。走线只示范显示效果，不作为电气连接依据。
function makeBoard(display: boolean): BoardGeometry {
  const width = display ? 44 : 84, height = display ? 24 : 38
  const layers: BoardGeometry['layers'] = { 1: [], 2: [], 3: [], 4: [] }
  const pads: BoardGeometry['pads'] = {}
  const components: BoardGeometry['components'] = []
  const border = `M3 0H${width - 3}q3 0 3 3V${height - 3}q0 3 -3 3H3q-3 0 -3 -3V3Q0 0 3 0Z`
  function place(ref: string, x: number, y: number, w: number, h: number, back = false) {
    components.push({ ref, x, y, side: back ? 'B' : 'T', label: ref })
    const row = pads[ref] = [] as RealPad[]
    layers[back ? 4 : 3].push([.14, `M${x - w / 2} ${y - h / 2}h${w}v${h}h-${w}Z`])
    return (dx: number, dy: number, pw: number, ph: number, kind: RealPad['kind'] = 'RECT', angle = 0, drill = 0) => {
      row.push({
        pin: String(row.length + 1), x: x + dx, y: y + dy, w: pw, h: ph, kind, angle,
        layer: drill ? 12 : back ? 2 : 1, hole: drill ? ['ROUND', drill] : null
      })
    }
  }
  const fpc = place('FPC1', display ? 22 : 12, display ? 4 : 34, 9, 5)
  for (let i = 0; i < 12; i++) fpc((i - 5.5) * .5, 0, .3, 1.65)
  function passive(ref: string, x: number, y: number, back = false) {
    const pin = place(ref, x, y, 2.8, 1.5, back)
    for (const d of [-.8, .8]) pin(d, 0, .85, .95, 'ROUND')
  }
  function trace(layer: number, a: string, i: number, b: string, j: number, offset = 0) {
    const p = pads[a][i], q = pads[b][j], y = (p.y + q.y) / 2 + offset
    const bend = Math.min(Math.abs(q.x - p.x), Math.abs(q.y - y), 2)
    layers[layer].push([.16, `M${p.x} ${p.y}V${y}L${p.x + Math.sign(q.x - p.x) * bend} ${y + Math.sign(q.y - y) * bend}H${q.x}V${q.y}`])
  }
  if (display) {
    const screen = place('OLED1', 22, 15, 30, 14)
    for (let i = 0; i < 12; i++) {
      screen((i - 5.5) * 2, 0, 1.3, 1.3, 'ELLIPSE', 0, .75)
      trace(1, 'FPC1', i, 'OLED1', i, Math.abs(i - 5.5) * .34)
    }
    passive('C1', 38, 5, true)
    passive('C2', 6, 5, true)
    trace(2, 'C1', 0, 'OLED1', 11)
    trace(2, 'C2', 1, 'OLED1', 0)
  } else {
    const chip = place('U3', 27, 29, 4.4, 4.4)
    for (let side = 0; side < 4; side++) for (let i = 0; i < 6; i++) {
      const t = (i - 2.5) * .5
      chip([-2, t, 2, -t][side], [t, 2, -t, -2][side], .95, .27, 'RECT', 90 * side)
    }
    for (let i = 0; i < 6; i++) {
      trace(1, 'FPC1', i, 'U3', 5 - i, i * .35)
      trace(1, 'FPC1', i + 6, 'U3', 6 + i, -i * .33)
    }
    passive('C13', 33, 30)
    passive('R1', 39, 29)
    passive('R2', 46, 29)
    passive('D3', 54, 29, true)
    const coil = place('L1', 34, 35, 4, 3)
    coil(-1.3, 0, 1.1, 2.4, 'OVAL')
    coil(1.3, 0, 1.1, 2.4, 'OVAL')
    const encoder = place('EC1', 71, 19, 12, 14)
    for (const dx of [-2.5, 0, 2.5]) encoder(dx, -6, 1.9, 1.9, 'ELLIPSE', 0, 1)
    for (const dx of [-2.5, 2.5]) encoder(dx, 6, 2, 2, 'ELLIPSE', 0, 1)
    for (let i = 0; i < 3; i++) {
      const ref = 'SW' + (i + 1)
      const sw = place(ref, 11 + 19.05 * i, 12, 14, 14)
      sw(-3.81, 2.54, 2.6, 2.6, 'ELLIPSE', 0, 1.5)
      sw(2.54, 5.08, 3.4, 2.5, 'OVAL', 45, 1.5)
      trace(1, ref, 1, 'U3', 23 - i, i * .8)
      trace(2, ref, 0, 'EC1', i, -7 + i * .6)
    }
    trace(1, 'U3', 12, 'C13', 0)
    trace(1, 'C13', 1, 'L1', 0)
    trace(1, 'R1', 0, 'U3', 16)
    trace(1, 'R2', 1, 'EC1', 4)
    trace(2, 'D3', 1, 'EC1', 3)
  }
  return { border, layers, pads, components }
}
export const macroBoards = { pcb_main: makeBoard(false), pcb_disp: makeBoard(true) }
