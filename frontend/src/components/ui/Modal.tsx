import { useEffect, useRef, type ReactNode } from 'react'
import { X } from 'lucide-react'
import { Button } from './Button'
export function Modal({
  title,
  close,
  children, locked,
}: {
  title: string
  close: () => void
  locked?: boolean
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current!
    d.showModal()
    return () => d.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={e => { e.preventDefault(); if (!locked) close() }}
      className="enter m-auto w-[min(92vw,470px)] bg-surface text-ink rounded-2xl shadow-lift border p-6"
    >
      <header className="mb-5 flex justify-between items-center">
        <h2 className="text-lg">{title}</h2>
        <Button disabled={locked} title="关闭" onClick={close}>
          <X size={18} />
        </Button>
      </header>
      {children}
    </dialog>
  )
}
