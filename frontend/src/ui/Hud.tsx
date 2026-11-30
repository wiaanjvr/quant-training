import { objective, interact } from '../game/interactions'
import { worldFocus } from '../game/OfficeScene'
import { useGame } from '../store'
import { Crest, Kbd, Meter } from './kit'

function HudButton({ hotkey, label, onClick, badge }: { hotkey: string; label: string; onClick: () => void; badge?: number }) {
  return (
    <button onClick={onClick} className="pointer-events-auto relative flex h-10 items-center gap-2 rounded-md border border-ink-600 bg-ink-800/90 px-3 text-[12.5px] font-semibold text-paper-dim backdrop-blur transition-colors hover:border-brass-deep hover:text-paper">
      <Kbd>{hotkey}</Kbd>
      {label}
      {badge ? (
        <span className="absolute -top-1.5 -right-1.5 flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-brass px-1 font-mono text-[10.5px] font-bold text-ink-950">{badge}</span>
      ) : null}
    </button>
  )
}

export function Hud() {
  const state = useGame((s) => s.state)
  const curriculum = useGame((s) => s.curriculum)
  const prompt = useGame((s) => s.prompt)
  const open = useGame((s) => s.open)
  const overlay = useGame((s) => s.overlay)
  const dialog = useGame((s) => s.dialog)
  if (!state || !curriculum) return null

  const { profile } = state
  const span = (profile.rank_xp_ceiling ?? profile.xp) - profile.rank_xp_floor
  const progress = span > 0 ? (profile.xp - profile.rank_xp_floor) / span : 1
  const next = objective(curriculum, state)
  const quiet = overlay !== null

  return (
    <div className={`pointer-events-none absolute inset-0 z-20 transition-opacity duration-300 ${quiet ? 'opacity-0' : 'opacity-100'}`}>
      {/* a soft vignette so the lamplight reads */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_48%,rgba(4,5,8,0.72)_100%)]" />

      <div className="absolute top-4 left-4 flex items-stretch gap-3">
        <div className="panel ticks flex items-center gap-3 px-4 py-3 backdrop-blur">
          <Crest size={34} />
          <div className="min-w-[210px]">
            <div className="flex items-baseline justify-between gap-4">
              <span className="font-display text-[17px] leading-none">{profile.name}</span>
              <span className="font-mono text-[11px] text-paper-dim">{profile.xp.toLocaleString()} XP</span>
            </div>
            <div className="label mt-1.5 !text-brass">{profile.rank.name}</div>
            <Meter value={progress} className="mt-2" tone="var(--color-brass)" />
          </div>
        </div>
        <div className="panel max-w-[380px] px-4 py-3 backdrop-blur">
          <div className="label">Stage {profile.stage.id} · {profile.stage.name}</div>
          <div className="mt-1.5 text-[14px] leading-snug font-semibold text-paper">{next.text}</div>
          {next.detail && <div className="mt-0.5 text-[12px] text-paper-dim">{next.detail}</div>}
        </div>
      </div>

      <div className="absolute top-4 right-4 flex gap-2">
        <HudButton hotkey="T" label="Terminal" onClick={() => open({ kind: 'workstation' })} badge={state.reviews.length} />
        <HudButton hotkey="K" label="Curriculum" onClick={() => open({ kind: 'curriculum' })} />
        <HudButton hotkey="F" label="Firm" onClick={() => open({ kind: 'firm' })} />
        <HudButton hotkey="Esc" label="Menu" onClick={() => open({ kind: 'menu' })} />
      </div>

      {prompt && !dialog && (
        <div className="absolute inset-x-0 bottom-10 flex justify-center">
          <button
            onClick={() => worldFocus.target && interact(worldFocus.target)}
            className="pointer-events-auto flex animate-rise items-center gap-2.5 rounded-md border border-brass-deep bg-ink-800/95 px-4 py-2.5 text-[14px] font-semibold text-paper shadow-xl backdrop-blur"
          >
            <Kbd>E</Kbd> {prompt}
          </button>
        </div>
      )}
      {!prompt && !dialog && (
        <div className="absolute bottom-4 left-4 flex items-center gap-2 text-[11.5px] text-paper-faint">
          <Kbd>W</Kbd><Kbd>A</Kbd><Kbd>S</Kbd><Kbd>D</Kbd> move <span className="mx-1 opacity-40">·</span> <Kbd>E</Kbd> interact
        </div>
      )}
    </div>
  )
}
