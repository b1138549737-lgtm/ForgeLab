import { useState } from 'react'
function Keys({ split = false }: { split?: boolean }) {
  const n = split ? 5 : 3,
    w = split ? 17 : 38,
    h = split ? 16 : 40
  return (
    <g>
      <rect
        x="-7"
        y="2"
        width={split ? 98 : 166}
        height={split ? 61 : 54}
        rx="9"
        fill="var(--chip)"
      />
      <rect
        x="-7"
        y="-6"
        width={split ? 98 : 166}
        height={split ? 61 : 54}
        rx="9"
        fill="var(--key)"
      />
      {Array.from({ length: split ? 15 : 3 }, (_, i) => (
        <g key={i} transform={'translate(' + (i % n) * w + ' ' + Math.floor(i / n) * h + ')'}>
          <rect width={w - 2} height={h - 2} rx="4" fill="var(--chip)" />
          <rect
            y={split ? -5 : -10}
            width={w - 2}
            height={h - 2}
            rx="4"
            fill={
              i === n - 1
                ? 'var(--key-accent)'
                : i === n * 3 - 1
                  ? 'var(--accent-copper)'
                  : 'var(--cap)'
            }
          />
          {!split && <path d="M10 8h15M17 1v14" stroke="var(--key)" strokeWidth="2" />}
        </g>
      ))}
      {!split && (
        <g fill="var(--chip)">
          <circle cx="134" cy="20" r="18" />
          <rect x="116" y="3" width="36" height="17" />
          <circle cx="134" cy="3" r="18" stroke="var(--pad)" strokeWidth="2" />
          <path d="M134 -12v9" stroke="var(--pad)" strokeWidth="3" />
        </g>
      )}
    </g>
  )
}
export function Cover({ id, url }: { id: string; url?: string }) {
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
        {id === 'demo:macro' ? (
          <g transform="matrix(1.1 -.32 .51 .84 62 92)">
            <Keys />
          </g>
        ) : id === 'demo:split' ? (
          <>
            <g transform="matrix(.98 -.33 .32 .94 49 77)">
              <Keys split />
            </g>
            <g transform="matrix(.98 .33 -.32 .94 186 46)">
              <Keys split />
            </g>
          </>
        ) : id === 'demo:core' ? (
          <g transform="matrix(1 -.32 .44 .87 65 75)">
            <rect width="160" height="73" rx="7" fill="var(--chip)" />
            <rect y="-5" width="160" height="73" rx="7" fill="var(--mask)" />
            {Array.from({ length: 14 }, (_, i) => (
              <g key={i} transform={'translate(' + (9 + 11 * i) + ' 0)'}>
                <path d="M0 4v12l12 12v17l-12 12" stroke="var(--trace)" fill="none" />
                {[3, 60].map((y) => (
                  <circle
                    key={y}
                    cy={y}
                    r="3"
                    fill="var(--chip)"
                    stroke="var(--pad)"
                    strokeWidth="2"
                  />
                ))}
              </g>
            ))}
            <rect x="-6" y="14" width="32" height="32" rx="4" fill="var(--cap)" />
            <rect
              x="63"
              y="12"
              width="38"
              height="38"
              fill="var(--chip)"
              stroke="var(--silk)"
              strokeWidth="4"
              strokeDasharray="2 3"
            />
            <circle cx="70" cy="19" r="2" fill="var(--cap)" />
            <text x="115" y="34" fontSize="9" fill="var(--silk)">
              MCU
            </text>
          </g>
        ) : (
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
        )}
      </g>
    </svg>
  )
}
