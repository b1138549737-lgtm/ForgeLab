import type { ReactNode } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { flushSync } from 'react-dom'

// Controllers bind the remaining native canvas, focus and file APIs immediately
// after a render. Keep a single live tree per host across subsequent updates.
const roots = new WeakMap<Element, Root>()

export function mount110(host: Element, content: ReactNode): Root {
  let root = roots.get(host)
  if (!root) {
    root = createRoot(host)
    roots.set(host, root)
  }
  flushSync(() => root.render(content))
  return root
}

export function unmount110(host: Element) {
  const root = roots.get(host)
  if (root) {
    roots.delete(host)
    root.unmount()
  }
}
