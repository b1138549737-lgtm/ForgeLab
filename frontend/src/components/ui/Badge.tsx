import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'
export function Badge({
  children,
  tone = 'active',
}: {
  children: ReactNode
  tone?: 'ok' | 'warn' | 'active' | 'error'
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium',
        {
          ok: 'bg-good text-success',
          warn: 'bg-caution text-warning',
          active: 'bg-soft text-active',
          error: 'bg-danger text-error',
        }[tone],
      )}
    >
      {children}
    </span>
  )
}
