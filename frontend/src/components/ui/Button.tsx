import { Tooltip } from './Tooltip'
import type { ComponentProps } from 'react'
import { cn } from '../../lib/cn'
export function Button({
  variant = 'ghost',
  className, title,
  ...props
}: ComponentProps<'button'> & { variant?: 'primary' | 'ghost' | 'outline' | 'active' }) {
  const button = (
    <button
      type="button"
      aria-label={title}
      className={cn(
        'inline-flex shrink-0 items-center justify-center gap-2 rounded-xl px-3 h-9 text-sm font-medium whitespace-nowrap active:scale-95',
        {
          primary: 'bg-brand hover:bg-hover text-inverse',
          ghost: 'text-secondary hover:bg-subtle hover:text-ink',
          outline: 'border bg-surface text-secondary hover:border-strong hover:text-active',
          active: 'bg-soft text-active',
        }[variant],
        className,
      )}
      {...props}
    />
  )
  return title ? <Tooltip label={title}>{button}</Tooltip> : button
}
