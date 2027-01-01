import { useState } from 'react'
import * as R from '@radix-ui/react-select'
import { Check, ChevronDown } from 'lucide-react'

type Props = {
  label: string
  value: string
  options: [string, string][]
  disabled?: boolean
  onChange: (value: string) => void
}
export function Select({ label, options, value, disabled, onChange }: Props) {
  const [container, portal] = useState<HTMLDialogElement | null>(null)
  return <R.Root value={value} disabled={disabled} onValueChange={onChange}>
    <R.Trigger ref={node => { if (node) portal(node.closest('dialog')) }} aria-label={label} className="flex items-center gap-2 min-w-0 max-w-56 rounded-xl border px-3 h-9 text-xs font-semibold bg-surface hover:border-brand">
      <span className="truncate"><R.Value /></span><R.Icon><ChevronDown size={14} /></R.Icon>
    </R.Trigger>
    <R.Portal container={container}>
      <R.Content position="popper" sideOffset={5} collisionPadding={8}
        className="enter z-50 min-w-[var(--radix-select-trigger-width)] max-w-[80vw] overflow-hidden bg-surface border shadow-lift rounded-xl">
        <R.Viewport className="p-1 max-h-[min(45vh,var(--radix-select-content-available-height))]">
          {options.map(([id, text]) => <R.Item key={id} value={id}
            className="cursor-pointer flex items-center justify-between gap-4 rounded-lg px-3 py-2 outline-none text-sm data-[highlighted]:bg-soft data-[state=checked]:text-active">
            <R.ItemText>{text}</R.ItemText><R.ItemIndicator><Check size={15} /></R.ItemIndicator>
          </R.Item>)}
        </R.Viewport>
      </R.Content>
    </R.Portal>
  </R.Root>
}
