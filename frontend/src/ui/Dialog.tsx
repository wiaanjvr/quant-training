import { useCallback, useEffect, useState } from 'react'
import { castName, useGame } from '../store'
import { Kbd } from './kit'
import { Inline } from './Inline'

/** Conversation box. Text types itself out; any confirm key completes the line, then advances. */
export function Dialog() {
  const dialog = useGame((s) => s.dialog)
  const curriculum = useGame((s) => s.curriculum)
  const playerName = useGame((s) => s.state?.profile.name ?? 'You')
  const endDialog = useGame((s) => s.endDialog)
  const [index, setIndex] = useState(0)
  const [shown, setShown] = useState(0)

  const line = dialog?.lines[index]
  const full = line?.text ?? ''

  useEffect(() => {
    setIndex(0)
    setShown(0)
  }, [dialog])

  useEffect(() => {
    if (!line || shown >= full.length) return
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduced) {
      setShown(full.length)
      return
    }
    const timer = window.setTimeout(() => setShown((n) => Math.min(full.length, n + 2)), 14)
    return () => window.clearTimeout(timer)
  }, [line, shown, full.length])

  const advance = useCallback(() => {
    if (!dialog) return
    if (shown < full.length) {
      setShown(full.length)
    } else if (index < dialog.lines.length - 1) {
      setIndex(index + 1)
      setShown(0)
    } else {
      endDialog()
    }
  }, [dialog, shown, full.length, index, endDialog])

  useEffect(() => {
    if (!dialog) return
    const onKey = (event: KeyboardEvent) => {
      if (['e', 'E', 'Enter', ' '].includes(event.key)) {
        event.preventDefault()
        advance()
      } else if (event.key === 'Escape') {
        event.preventDefault()
        endDialog()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [dialog, advance, endDialog])

  if (!dialog || !line) return null
  const member = curriculum?.cast.find((c) => c.id === line.who)
  const isPlayer = line.who === 'player'
  const colour = isPlayer ? '#C9A45C' : member?.colour ?? '#A5ADB8'

  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex justify-center p-6">
      <button
        type="button"
        onClick={advance}
        className="panel ticks pointer-events-auto w-full max-w-[820px] animate-rise cursor-pointer px-6 pt-4 pb-4 text-left shadow-[0_24px_60px_-20px_rgba(0,0,0,0.9)]"
        style={{ '--accent': colour } as React.CSSProperties}
      >
        <div className="mb-2 flex items-baseline gap-3">
          <span className="font-display text-[19px] font-medium" style={{ color: colour }}>
            {castName(curriculum, line.who, playerName)}
          </span>
          {member && !isPlayer && <span className="label">{member.role}</span>}
          <span className="ml-auto font-mono text-[11px] text-paper-faint">{index + 1} / {dialog.lines.length}</span>
        </div>
        <p className="min-h-[52px] text-[16px] leading-relaxed text-paper">
          {/* Render code spans once the line is complete; while typing, hide the backticks themselves. */}
          {shown >= full.length ? <Inline>{full}</Inline> : full.slice(0, shown).replace(/`/g, '')}
          {shown < full.length && <span className="invisible">{full.slice(shown).replace(/`/g, '')}</span>}
        </p>
        <div className="mt-2 flex items-center justify-end gap-2 text-[11.5px] text-paper-faint">
          <Kbd>E</Kbd> {index < dialog.lines.length - 1 ? 'continue' : 'close'}
        </div>
      </button>
    </div>
  )
}
