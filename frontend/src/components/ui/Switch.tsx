import { cn } from '../../lib/cn'
export function Switch({
  checked,
  onChange,
  label,
}: {
  checked: boolean
  onChange: (v: boolean) => void
  label: string
}) {
  return (
    <button
      type="button"
      aria-label={label}
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={cn('w-10 shrink-0 rounded-full p-1', checked ? 'bg-brand' : 'bg-strong')}
    >
      <span
        className={cn(
          'block size-4 bg-inverse rounded-full transition-transform',
          checked && 'translate-x-4',
        )}
      />
    </button>
  )
}
