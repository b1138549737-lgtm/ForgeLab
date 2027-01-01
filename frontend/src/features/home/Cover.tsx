import { useState } from 'react'
export function Cover({ url }: { url?: string }) {
  const [bad, setBad] = useState(false)
  if (url && !bad)
    return (
      <img
        className="size-full object-cover"
        src={url}
        alt=""
        referrerPolicy="no-referrer"
        onError={() => setBad(true)}
      />
    )
  return (
    <svg viewBox="0 0 320 160" className="size-full" aria-hidden>
      <g stroke="var(--border-strong)" fill="none">
        {[0, 1, 2, 3].map((i) => (
          <path
            key={i}
            d={'M0 ' + (80 + i * 9) + 'h60l48 -48h75l70 70h67'}
            transform={'translate(0 ' + i * 2 + ')'}
          />
        ))}
      </g>
      <g className="hardware-shadow">
        <g fill="none" strokeWidth="2" stroke="var(--accent-primary)">
          {[0, 1, 2, 3].map((i) => (
            <g key={i} transform={'rotate(' + i * 90 + ' 160 80)'}>
              <path d="M146 58V40l-15 -15h-23M157 58V15M169 58V32l17 -17" />
              <circle cx="108" cy="25" r="4" />
              <circle cx="157" cy="15" r="3" />
              <circle cx="186" cy="15" r="4" stroke="var(--accent-copper)" />
            </g>
          ))}
          <rect
            x="138"
            y="58"
            width="44"
            height="44"
            rx="9"
            fill="var(--accent-primary-soft)"
          />
          <rect x="149" y="69" width="22" height="22" rx="5" />
        </g>
      </g>
    </svg>
  )
}
