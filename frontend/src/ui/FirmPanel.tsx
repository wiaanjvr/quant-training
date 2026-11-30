import { formatDuration, useGame } from '../store'
import { Meter, Sheet, Tag } from './kit'

/** The firm ledger: what the firm can do now, what it will be able to do, and what stands between. */
export function FirmPanel() {
  const curriculum = useGame((s) => s.curriculum)!
  const state = useGame((s) => s.state)!
  const close = useGame((s) => s.close)
  const { profile } = state
  const ranks = Object.fromEntries(curriculum.ranks.map((r) => [r.tier, r.name]))
  const moduleName = (id: string) => curriculum.tracks.flatMap((t) => t.modules).find((m) => m.id === id)?.name ?? id
  const weak = Object.values(state.concepts).filter((c) => c.weak)
  const due = Object.values(state.concepts).filter((c) => c.state === 'mastered' && c.due_at).length

  return (
    <Sheet wide title={`${curriculum.firm.name}: the firm ledger`} subtitle={`Stage ${profile.stage.id} of ${curriculum.stages.length}. ${profile.stage.name}. ${profile.stage.summary}`} onClose={close}>
      <div className="grid gap-6 p-6 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
        <section>
          <h3 className="label mb-3">How the firm grows</h3>
          <ol className="relative flex flex-col gap-3 border-l border-ink-600 pl-6">
            {curriculum.stages.map((stage) => {
              const mastered = stage.modules.filter((m) => state.modules[m]?.mastered).length
              const current = stage.id === profile.stage.id
              const done = stage.id < profile.stage.id
              return (
                <li key={stage.id} className={`relative rounded-md border px-4 py-3.5 ${current ? 'border-brass-deep bg-ink-700/50' : 'border-ink-600 bg-ink-800'} ${!current && !done ? 'opacity-70' : ''}`}>
                  <span className={`absolute top-4 -left-[31px] flex h-3.5 w-3.5 items-center justify-center rounded-full border ${done ? 'border-brass bg-brass' : current ? 'border-brass-bright bg-ink-900' : 'border-ink-500 bg-ink-900'}`}>
                    {current && <span className="h-1.5 w-1.5 animate-glow rounded-full bg-brass-bright" />}
                  </span>
                  <div className="flex items-baseline gap-3">
                    <span className="font-mono text-[11px] text-paper-faint">STAGE {stage.id}</span>
                    <h4 className="font-display text-[18px] leading-tight font-medium">{stage.name}</h4>
                    {current && <Tag tone="accent">Current</Tag>}
                    {stage.modules.length > 0 && <span className="ml-auto font-mono text-[11px] text-paper-dim">{mastered}/{stage.modules.length} modules</span>}
                  </div>
                  <p className="mt-1 text-[13px] text-paper-dim">{stage.summary}</p>
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {stage.builds.map((build) => (
                      <span key={build} className="rounded-[4px] border border-ink-500 px-2 py-0.5 text-[11.5px] text-paper-dim">{build}</span>
                    ))}
                  </div>
                  {stage.modules.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1">
                      {stage.modules.map((id) => (
                        <span key={id} title={moduleName(id)} className={`rounded-[3px] border px-1.5 py-px font-mono text-[10.5px] ${state.modules[id]?.mastered ? 'border-brass text-brass-bright' : state.modules[id]?.lessons_mastered ? 'border-ink-500 text-paper' : 'border-ink-600 text-paper-faint'}`}>{id}</span>
                      ))}
                    </div>
                  )}
                </li>
              )
            })}
          </ol>
        </section>

        <div className="flex flex-col gap-5">
          <section className="panel ticks p-5">
            <h3 className="label mb-3">Capabilities you have built</h3>
            {state.capabilities.length === 0 ? (
              <p className="text-[13.5px] leading-relaxed text-paper-faint">None yet. Every lesson you master leaves the firm able to do something it could not, and the office changes to show it.</p>
            ) : (
              <ul className="flex flex-col gap-2.5">
                {state.capabilities.map((capability) => (
                  <li key={capability.id} className="border-l-2 border-brass pl-3">
                    <div className="flex items-baseline gap-2">
                      <span className="font-display text-[16.5px] leading-tight">{capability.name}</span>
                      <span className="font-mono text-[10.5px] text-paper-faint">{capability.lesson_id}</span>
                    </div>
                    <p className="mt-0.5 text-[12.5px] leading-snug text-paper-dim">{capability.description}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel p-5">
            <div className="flex items-baseline justify-between">
              <h3 className="label">Standing</h3>
              <span className="font-display text-[17px] text-brass-bright">{profile.rank.name}</span>
            </div>
            <Meter className="mt-3" tone="var(--color-brass)" value={profile.rank_xp_ceiling ? (profile.xp - profile.rank_xp_floor) / (profile.rank_xp_ceiling - profile.rank_xp_floor) : 1} />
            <p className="mt-1.5 font-mono text-[11px] text-paper-faint">{profile.xp.toLocaleString()} XP{profile.rank_xp_ceiling ? ` of ${profile.rank_xp_ceiling.toLocaleString()}` : ''}. XP records work done; it does not promote.</p>
            {profile.next_rank && (
              <div className="mt-4">
                <div className="text-[13px] text-paper-dim">Promotion to <span className="text-paper">{profile.next_rank.name}</span> requires mastery of:</div>
                <ul className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1">
                  {profile.next_rank.modules.map((module) => (
                    <li key={module.id} className="flex items-center gap-2 text-[12.5px]">
                      <span className={`flex h-3.5 w-3.5 items-center justify-center rounded-full border text-[9px] ${module.mastered ? 'border-verdigris bg-verdigris text-ink-950' : 'border-ink-500'}`}>{module.mastered ? '✓' : ''}</span>
                      <span className="font-mono text-[10.5px] text-paper-faint">{module.id}</span>
                      <span className="truncate text-paper-dim">{module.name}</span>
                    </li>
                  ))}
                </ul>
                {profile.next_rank.capstones.length > 0 && (
                  <ul className="mt-2 flex flex-col gap-1">
                    {profile.next_rank.capstones.map((capstone) => (
                      <li key={capstone.id} className="flex items-center gap-2 text-[12.5px]">
                        <span className={`flex h-3.5 w-3.5 items-center justify-center rounded-full border text-[9px] ${capstone.done ? 'border-verdigris bg-verdigris text-ink-950' : 'border-ink-500'}`}>{capstone.done ? '✓' : ''}</span>
                        <Tag tone="warn">Capstone</Tag>
                        <span className="text-paper-dim">{capstone.name}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </section>

          <section className="panel p-5">
            <h3 className="label mb-3">Your record</h3>
            <dl className="grid grid-cols-3 gap-x-4 gap-y-3">
              {[
                ['Time at the firm', formatDuration(profile.seconds_played)],
                ['Lessons mastered', state.stats.lessons_mastered],
                ['Challenges passed', state.stats.challenges_passed],
                ['Submissions', state.stats.attempts],
                ['Hints taken', state.stats.hints_used],
                ['Clean reviews', state.stats.reviews_passed],
                ['Concepts mastered', state.stats.concepts_mastered],
                ['On review schedule', due],
                ['Flagged weak', weak.length],
              ].map(([label, value]) => (
                <div key={label as string}>
                  <dt className="label">{label}</dt>
                  <dd className="mt-0.5 font-mono text-[17px] text-paper">{value}</dd>
                </div>
              ))}
            </dl>
            {weak.length > 0 && (
              <div className="mt-4 border-t border-ink-600 pt-3">
                <div className="label mb-1.5 !text-amber">Weak concepts</div>
                <div className="flex flex-wrap gap-1.5">
                  {weak.map((concept) => <span key={concept.name} title={concept.weak_reason ?? ''} className="rounded-[4px] border border-amber/50 px-2 py-0.5 text-[11.5px] text-amber">{concept.name}</span>)}
                </div>
              </div>
            )}
          </section>

          <section className="panel p-5">
            <h3 className="label mb-3">Capstone projects</h3>
            <ul className="flex flex-col gap-1.5">
              {curriculum.capstones.map((capstone) => (
                <li key={capstone.id} className="flex items-baseline gap-2.5 text-[12.5px]">
                  <span className="font-mono text-[10.5px] text-paper-faint">{capstone.id}</span>
                  <span className="min-w-0 flex-1 text-paper-dim">{capstone.name}</span>
                  <span className="shrink-0 font-mono text-[10.5px] text-paper-faint">Stage {capstone.stage} · {ranks[capstone.tier]}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-[12px] leading-snug text-paper-faint">Capstones arrive with Milestone 8. Each is a business problem with an acceptance specification and no method.</p>
          </section>
        </div>
      </div>
    </Sheet>
  )
}
