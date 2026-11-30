// Small shared interface pieces. Everything here follows the Lamplight Ledger design system.

import type { ButtonHTMLAttributes, ReactNode } from 'react'

type Variant = 'primary' | 'ghost' | 'quiet' | 'danger'

const VARIANTS: Record<Variant, string> = {
  primary:
    'bg-brass text-ink-950 hover:bg-brass-bright border border-brass-bright/60 shadow-[0_0_0_1px_rgba(0,0,0,0.4),0_6px_18px_-8px_rgba(201,164,92,0.7)]',
  ghost: 'bg-ink-700/70 text-paper hover:bg-ink-600 border border-ink-500',
  quiet: 'bg-transparent text-paper-dim hover:text-paper hover:bg-ink-700 border border-transparent',
  danger: 'bg-transparent text-claret hover:bg-claret/15 border border-claret/50',
}

export function Button({
  variant = 'ghost', size = 'md', className = '', children, ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: 'sm' | 'md' | 'lg' }) {
  const sizes = { sm: 'h-7 px-2.5 text-[12px]', md: 'h-9 px-3.5 text-[13px]', lg: 'h-11 px-5 text-[14px]' }
  return (
    <button
      {...rest}
      className={`inline-flex items-center justify-center gap-2 rounded-[5px] font-semibold tracking-wide transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-40 ${sizes[size]} ${VARIANTS[variant]} ${className}`}
    >
      {children}
    </button>
  )
}

export function Kbd({ children }: { children: ReactNode }) {
  return <span className="kbd">{children}</span>
}

export function Tag({ children, tone = 'neutral', title }: { children: ReactNode; tone?: 'neutral' | 'accent' | 'good' | 'warn' | 'bad'; title?: string }) {
  const tones = {
    neutral: 'border-ink-500 text-paper-dim',
    accent: 'border-[color-mix(in_srgb,var(--accent)_55%,transparent)] text-[var(--accent)]',
    good: 'border-verdigris/50 text-verdigris',
    warn: 'border-amber/50 text-amber',
    bad: 'border-claret/50 text-claret',
  }
  return (
    <span title={title} className={`inline-flex h-[21px] items-center rounded-[4px] border px-1.5 text-[10.5px] font-semibold uppercase tracking-[0.1em] ${tones[tone]}`}>
      {children}
    </span>
  )
}

export function Meter({ value, tone = 'var(--accent)', className = '' }: { value: number; tone?: string; className?: string }) {
  return (
    <div className={`h-[5px] overflow-hidden rounded-full bg-ink-600 ${className}`} role="progressbar" aria-valuenow={Math.round(value * 100)} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-full rounded-full transition-[width] duration-700 ease-[var(--ease-ledger)]" style={{ width: `${Math.max(0, Math.min(1, value)) * 100}%`, background: tone }} />
    </div>
  )
}

export function Crest({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden>
      <path d="M32 6 54 17v17c0 12-9 20.500-22 24C19 54.500 10 46 10 34V17z" fill="#0B0E13" stroke="#C9A45C" strokeWidth="2.4" strokeLinejoin="round" />
      <path d="M20 40 28 30l6 5 10-14" fill="none" stroke="#E6C680" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="44" cy="21" r="2.8" fill="#E6C680" />
    </svg>
  )
}

/** Full-screen sheet used by the curriculum board, the firm ledger and the menu. */
export function Sheet({ title, subtitle, onClose, children, accent, wide }: {
  title: string; subtitle?: string; onClose: () => void; children: ReactNode; accent?: string; wide?: boolean
}) {
  return (
    <div className="absolute inset-0 z-40 flex animate-fade items-stretch justify-center bg-ink-950/80 p-5 backdrop-blur-[3px]" style={accent ? ({ '--accent': accent } as React.CSSProperties) : undefined}>
      <div className={`panel ticks flex w-full ${wide ? 'max-w-[1500px]' : 'max-w-[1040px]'} animate-rise flex-col overflow-hidden shadow-2xl`}>
        <header className="flex items-center gap-4 border-b border-ink-600 px-6 py-4">
          <div className="min-w-0 flex-1">
            <h2 className="font-display text-[24px] leading-tight font-medium">{title}</h2>
            {subtitle && <p className="mt-0.5 text-[13px] text-paper-dim">{subtitle}</p>}
          </div>
          <Button variant="quiet" onClick={onClose} aria-label="Close">Close <Kbd>Esc</Kbd></Button>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
      </div>
    </div>
  )
}

export function Spinner({ label }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-[12px] text-paper-dim">
      <span className="inline-block h-3 w-3 animate-spin rounded-full border-[1.5px] border-ink-500 border-t-[var(--accent)]" />
      {label}
    </span>
  )
}
