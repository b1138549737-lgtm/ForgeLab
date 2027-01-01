import { useEffect, useRef, useState } from 'react'
import { Cpu, ZoomIn, X } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { mock } from '../../api/demo'
import { Button } from '../../components/ui/Button'
import { update } from '../../stores/useAppStore'

const valid = /^C[1-9]\d{0,9}$/
const blank = { src: '', model: '', brand: '', pkg: '', datasheetUrl: '', shopUrl: '' }
type Media = typeof blank
const cache = new Map<string, Promise<Media>>()
const completed = new Set<string>()
const queue: (() => void)[] = []
let active = 0
async function load(code: string, label: string) {
  if (active >= 4) await new Promise<void>(resolve => queue.push(resolve))
  else active++
  try {
    const api = await ready
    const r = await request(api.get_part_photo(code, label), 25000)
    const src = r.photo || ''
    const media = { src: '', model: r.model || label, brand: r.brand || '', pkg: r.package || '',
      datasheetUrl: r.datasheet_url || '', shopUrl: r.url || '' }
    if (/^data:image\/(jpeg|png|webp);base64,/i.test(src) || (api === mock && src.startsWith('data:image/svg+xml,'))) {
      const image = new Image()
      image.src = src
      try { await image.decode(); media.src = src } catch { /* 保留手册等非图片字段 */ }
    }
    return media
  } finally {
    const next = queue.shift()
    if (next) next()
    else active--
  }
}
export function fetchPartMedia(code: string, label = '') {
  if (!valid.test(code)) return Promise.resolve(blank)
  const cached = cache.get(code)
  if (cached) return cached
  const pending = load(code, label).catch(() => blank).then(media => {
    if (!media.src) cache.delete(code)
    else {
      completed.add(code)
      if (completed.size > 100) {
        const oldest = completed.values().next().value!
        completed.delete(oldest)
        cache.delete(oldest)
      }
    }
    return media
  })
  cache.set(code, pending)
  return pending
}
export function usePartMedia(code: string, label = '') {
  const [item, set] = useState<{ code: string; media: Media }>()
  useEffect(() => {
    let live = true
    fetchPartMedia(code, label).then(media => { if (live) set({ code, media }) })
    return () => { live = false }
  }, [code, label])
  return item?.code === code ? item.media : undefined
}
function ImageLightbox({ src, title, close }: { src: string; title: string; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const drag = useRef<{ x: number; y: number; id: number } | null>(null)
  const [scale, setScale] = useState(1)
  const [offset, move] = useState({ x: 0, y: 0 })
  useEffect(() => {
    const node = dialog.current!
    node.showModal()
    return () => node.close()
  }, [])
  function zoom(value: number) {
    const next = Math.min(4, Math.max(.5, value))
    setScale(next)
    move({ x: 0, y: 0 })
    drag.current = null
  }
  return <dialog ref={dialog} aria-label={'图片预览 · ' + title}
    className="m-auto w-[min(92vw,1080px)] rounded-2xl bg-surface text-ink border shadow-lift overflow-hidden"
    onCancel={e => { e.preventDefault(); e.stopPropagation(); close() }}
    onClick={e => { e.stopPropagation(); if (e.target === e.currentTarget) close() }}>
    <header className="flex items-center justify-between gap-3 p-3">
      <h2 className="truncate font-mono" title={title}>{title}</h2>
      <Button title="关闭图片" onClick={close}><X size={18} /></Button>
    </header>
    <div className={'relative h-[min(68dvh,760px)] bg-canvas overflow-hidden touch-none select-none ' +
        (scale > 1 ? 'cursor-grab active:cursor-grabbing' : '')}
      onWheel={e => { e.stopPropagation(); zoom(scale - Math.sign(e.deltaY) * .25) }}
      onPointerDown={e => {
        if (scale <= 1 || e.button !== 0) return
        e.currentTarget.setPointerCapture(e.pointerId)
        drag.current = { id: e.pointerId, x: e.clientX - offset.x, y: e.clientY - offset.y }
      }}
      onLostPointerCapture={() => { drag.current = null }}
      onPointerMove={e => {
        const start = drag.current
        if (!start || start.id !== e.pointerId) return
        const limit = (n: number, size: number) => Math.sign(n) * Math.min(Math.abs(n), size * (scale - 1) / 2)
        move({ x: limit(e.clientX - start.x, e.currentTarget.clientWidth), y: limit(e.clientY - start.y, e.currentTarget.clientHeight) })
      }}>
      <img alt={title} draggable={false} src={src} className="size-full object-contain pointer-events-none"
        style={{ transform: 'translate(' + offset.x + 'px,' + offset.y + 'px) scale(' + scale + ')' }} />
      {src.startsWith('data:image/svg') && <small className="absolute bottom-2 right-2 bg-surface rounded-lg p-1 text-muted">演示插图</small>}
    </div>
    <footer className="flex items-center justify-center gap-2 p-3">
      <Button variant="outline" title="缩小图片" disabled={scale <= .5} onClick={() => zoom(scale - .25)}>−</Button>
      <Button className="font-mono w-20" onClick={() => zoom(1)}>{scale * 100}%</Button>
      <Button variant="outline" title="放大图片" disabled={scale >= 4} onClick={() => zoom(scale + .25)}>+</Button>
      <Button variant="active" onClick={() => zoom(1)}>复位</Button>
    </footer>
  </dialog>
}

export function PartPhoto({ code, label }: { code: string; label: string }) {
  const media = usePartMedia(code, label)
  const [expanded, expand] = useState(false)
  return <div className="relative h-32 grid place-items-center bg-canvas rounded-xl overflow-hidden">
    {!media ? <div className="absolute inset-0 bg-subtle animate-pulse" /> : media.src ? <>
      <button type="button" aria-label={'放大查看 ' + label} className="group relative size-full cursor-zoom-in"
        onClick={e => { e.stopPropagation(); expand(true) }}>
      <img className="h-32 w-full object-contain" src={media.src} alt={label} onError={() => { cache.delete(code); completed.delete(code) }} />
      <span className="absolute right-2 bottom-2 bg-surface text-active rounded-full shadow-card p-2 opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100"><ZoomIn size={16} /></span>
      </button>
      {expanded && <ImageLightbox src={media.src} title={label + ' · ' + code} close={() => expand(false)} />}
      {media.src.startsWith('data:image/svg') && <small className="pointer-events-none absolute left-2 bottom-1 text-muted">演示插图</small>}
    </> : <Cpu size={40} className="text-muted opacity-60" />}
  </div>
}
export async function openLink(url: string) {
  try { await request((await ready).open_external_url(url)) }
  catch { update({ notice: '无法打开链接，请核对公网地址' }) }
}
export function Shop({ code, full }: { code: string; full?: boolean }) {
  if (!valid.test(code)) return null
  return <Button variant="active" className="text-xs px-2" onClick={async e => {
    e.stopPropagation()
    try { await request((await ready).open_part_link(code)) }
    catch { update({ notice: '商城暂时无法打开，请稍后重试' }) }
  }}>{full ? '去立创中文商城 ↗' : '立创站 ↗'}</Button>
}