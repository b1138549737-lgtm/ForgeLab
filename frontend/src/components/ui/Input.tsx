import type { ComponentProps } from 'react'
import { cn } from '../../lib/cn'
export function Input({ className, ...props }: ComponentProps<'input'>) {
  return (
    <input
      aria-label={props.placeholder}
      className={cn(
        'min-w-0 h-9 rounded-xl bg-surface border px-3 text-sm focus:border-brand focus:outline-none',
        className,
      )}
      {...props}
    />
  )
}
