import { useEffect, useState } from 'react'
import { Cpu } from 'lucide-react'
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
export function PartPhoto({ code, label }: { code: string; label: string }) {
  const media = usePartMedia(code, label)
  return <div className="relative h-32 grid place-items-center bg-canvas rounded-xl overflow-hidden">
    {!media ? <div className="absolute inset-0 bg-subtle animate-pulse" /> : media.src ? <>
      <img className="h-32 w-full object-contain" src={media.src} alt={label} onError={() => { cache.delete(code); completed.delete(code) }} />
      {media.src.startsWith('data:image/svg') && <small className="absolute right-2 bottom-1 text-muted">演示插图</small>}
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