import { useEffect, useRef, useState } from 'react'
import { Cpu, ExternalLink } from 'lucide-react'
import { ready, request } from '../../api/bridge'
import { mock } from '../../api/demo'
import { Button } from '../../components/ui/Button'
import { update } from '../../stores/useAppStore'

const valid = /^C[1-9]\d{0,9}$/
const cache = new Map<string, Promise<string>>()
function photo(code: string, label: string) {
  const cached = cache.get(code)
  if (cached) return cached
  const pending = ready.then(async api => {
    const result = await request(api.get_part_photo(code, label))
    const src = result.photo ?? ''
    const demo = api === mock && src.startsWith('data:image/svg+xml,')
    if (!demo && !/^data:image\/(jpeg|png|webp);base64,/i.test(src)) return ''
    const image = new Image()
    image.src = src
    await image.decode()
    return src
  }).catch(() => '')
  if (cache.size >= 100) cache.delete(cache.keys().next().value!)
  cache.set(code, pending)
  return pending
}

function usePhoto(code: string, label: string) {
  const target = useRef<HTMLDivElement>(null)
  const [src, set] = useState<string>()
  useEffect(() => {
    if (!valid.test(code)) return set('')
    let live = true
    const observer = new IntersectionObserver(entries => {
      if (!entries.some(e => e.isIntersecting)) return
      observer.disconnect()
      photo(code, label).then(url => { if (live) set(url) })
    }, { rootMargin: '150px' })
    observer.observe(target.current!)
    return () => { live = false; observer.disconnect() }
  }, [code, label])
  return { target, src, failed: () => set('') }
}

export function PartPhoto({ code, label }: { code: string; label: string }) {
  const { target, src, failed } = usePhoto(code, label)
  return <div ref={target} className="relative col-span-2 h-32 grid place-items-center bg-canvas rounded-xl overflow-hidden">
    {src === undefined ? <div className="absolute inset-0 bg-subtle animate-pulse" /> :
      src ? <>
        <img className="h-32 w-full object-contain" src={src} alt={label} onError={failed} />
        {src.startsWith('data:image/svg') && <small className="absolute right-2 bottom-1 text-muted">演示插图</small>}
      </> : <Cpu size={40} className="text-muted opacity-60" />}
  </div>
}

export function Shop({ code }: { code: string }) {
  if (!valid.test(code)) return null
  return <Button title="查看商城" className="size-8 px-1" onClick={async e => {
    e.stopPropagation()
    try { await request((await ready).open_part_link(code)) }
    catch { update({ notice: '商城暂时无法打开，请稍后重试' }) }
  }}><ExternalLink size={15} /></Button>
}
