import type { ComponentProps } from 'react'
import { cn } from '../../lib/cn'
export function Card({ className, ...props }: ComponentProps<'article'>) {
  return (
    <article
      className={cn('rounded-2xl border bg-surface p-5 shadow-card', className)}
      {...props}
    />
  )
}
