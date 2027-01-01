import * as Tip from '@radix-ui/react-tooltip'
import type { ReactElement } from 'react'

export function Tooltip({ label, children }: { label: string; children: ReactElement }) {
  return <Tip.Root>
    <Tip.Trigger asChild>{children}</Tip.Trigger>
    <Tip.Portal>
      <Tip.Content sideOffset={7} collisionPadding={8}
        className="enter z-50 rounded-lg bg-ink text-canvas shadow-card px-3 py-1.5 text-xs">
        {label}
        <Tip.Arrow className="fill-ink" />
      </Tip.Content>
    </Tip.Portal>
  </Tip.Root>
}
