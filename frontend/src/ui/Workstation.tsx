import { useEffect, useState } from 'react'
import { api, type ChallengeData, type Execution, type LessonBrief } from '../api'
import { castName, trackOf, useGame } from '../store'
import { ChallengePanel } from './ChallengePanel'
import { CodeEditor } from './CodeEditor'
import { Button, Crest, Kbd, Meter, Spinner, Tag } from './kit'
import { LessonView } from './LessonView'
import { OutputView, PlotsView, Tabs, VariablesView } from './RunOutput'

const SCRATCH = `# Scratchpad: nothing here is assessed or saved to a ticket.
import numpy as np

returns = np.array([0.021, -0.013, 0.008, 0.034, -0.027])
print("mean:", returns.mean().round(4), " volatility:", returns.std(ddof=1).round(4))
`

function Scratchpad() {
  const pid = useGame((s) => s.state!.profile.id)
  const fail = useGame((s) => s.fail)
  const [code, setCode] = useState(() => {
    try { return window.localStorage.getItem('quantum.scratch') ?? SCRATCH } catch { return SCRATCH }
  })
  const [execution, setExecution] = useState<Execution | null>(null)
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState<'output' | 'variables' | 'plots'>('output')
  const run = async (source: string = code) => {
    if (busy) return
    setBusy(true)
    try {
      try { window.localStorage.setItem('quantum.scratch', source) } catch { /* private mode */ }
      const { execution: result } = await api.runScratch(pid, source)
      setExecution(result)
      setTab(result.figures.length + (result.plotly?.length ?? 0) > 0 && !result.stdout ? 'plots' : 'output')
    } catch (error) {
      fail(error)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="grid h-full min-h-0 grid-cols-2 gap-3 p-3">
      <div className="panel flex min-h-0 flex-col overflow-hidden">
        <div className="flex h-10 shrink-0 items-center gap-2 border-b border-ink-600 pr-2 pl-3">
          <span className="font-mono text-[12px] text-paper-dim">scratch.py</span>
          <Button size="sm" variant="primary" className="ml-auto" onClick={() => void run()} disabled={busy}>{busy ? <Spinner /> : null} Run <Kbd>⌘↵</Kbd></Button>
        </div>
        <div className="min-h-0 flex-1"><CodeEditor path="scratch.py" value={code} onChange={setCode} onRun={(source) => void run(source)} errorLine={execution?.error?.line ?? null} /></div>
      </div>
      <div className="panel flex min-h-0 flex-col overflow-hidden">
        <Tabs active={tab} onChange={setTab} tabs={[
          { id: 'output', label: 'Output', badge: execution?.error ? '!' : undefined, tone: 'bad' },
          { id: 'variables', label: 'Variables', badge: execution?.variables.length || undefined },
          { id: 'plots', label: 'Plots', badge: (execution?.figures.length ?? 0) + (execution?.plotly?.length ?? 0) || undefined },
        ]} />
        <div className="min-h-0 flex-1 overflow-y-auto">
          {tab === 'output' && <OutputView execution={execution} />}
          {tab === 'variables' && <VariablesView variables={execution?.variables ?? []} />}
          {tab === 'plots' && <PlotsView figures={execution?.figures ?? []} plotly={execution?.plotly ?? []} />}
        </div>
      </div>
    </div>
  )
}

function DrillView({ drillId, onBack }: { drillId: string; onBack: () => void }) {
  const pid = useGame((s) => s.state!.profile.id)
  const fail = useGame((s) => s.fail)
  const setFocus = useGame((s) => s.setFocus)
  const [drill, setDrill] = useState<ChallengeData | null>(null)
  useEffect(() => {
    api.challenge(pid, drillId).then(setDrill).catch((error) => { fail(error); onBack() })
    setFocus(null, drillId)
    return () => setFocus(null, null)
  }, [pid, drillId, fail, onBack, setFocus])
  if (!drill) return <div className="flex h-full items-center justify-center"><Spinner label="Fetching the request" /></div>
  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex shrink-0 items-center gap-4 border-b border-ink-600 bg-ink-900/80 px-4 py-2.5">
        <Button size="sm" variant="quiet" onClick={onBack}>← Work queue</Button>
        <div>
          <div className="flex items-center gap-2"><Tag tone="accent">Review</Tag><h1 className="font-display text-[19px] leading-none font-medium">{drill.title}</h1></div>
          <div className="mt-1 text-[11.5px] text-paper-faint">Spaced repetition: pass first time, without hints, and the interval lengthens. Otherwise it returns tomorrow.</div>
        </div>
      </header>
      <div className="min-h-0 flex-1">
        <ChallengePanel challenge={drill} onChallenge={setDrill} stageDone nextLabel="Back to the queue" onNext={onBack} />
      </div>
    </div>
  )
}

function TicketCard({ lesson, action, children, tone }: { lesson: LessonBrief; action?: React.ReactNode; children?: React.ReactNode; tone?: 'active' | 'muted' }) {
  const curriculum = useGame((s) => s.curriculum)
  return (
    <div className={`rounded-md border px-4 py-3.5 transition-colors ${tone === 'active' ? 'border-brass-deep bg-ink-700/50' : 'border-ink-600 bg-ink-800'}`}>
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 font-mono text-[11px] text-paper-faint">
            <span className="text-[var(--accent)]">{lesson.id}</span>
            {lesson.kind === 'boss' && <Tag tone="warn">Boss</Tag>}
            <span>from {castName(curriculum, lesson.npc)}</span>
          </div>
          <h3 className="mt-1 font-display text-[18px] leading-tight font-medium">{lesson.title}</h3>
          <p className="mt-1 text-[13px] leading-snug text-paper-dim">{lesson.ticket.subject}</p>
        </div>
        {action}
      </div>
      {children}
    </div>
  )
}

function Queue({ onOpenLesson, onOpenDrill }: { onOpenLesson: (id: string) => void; onOpenDrill: (id: string) => void }) {
  const curriculum = useGame((s) => s.curriculum)!
  const state = useGame((s) => s.state)!
  const lessons = Object.values(curriculum.lessons)
  const byStatus = (status: string) => lessons.filter((l) => state.lessons[l.id]?.status === status)
  const active = byStatus('active')
  const available = byStatus('available')
  const mastered = byStatus('mastered')
  const locked = byStatus('locked')
  const weak = Object.entries(state.concepts).filter(([, c]) => c.weak)

  return (
    <div className="mx-auto grid h-full min-h-0 max-w-[1320px] grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] gap-5 overflow-y-auto p-6">
      <div className="flex flex-col gap-6">
        <section>
          <h2 className="label mb-2.5">On your desk</h2>
          {active.length === 0 ? (
            <p className="rounded-md border border-dashed border-ink-500 px-4 py-5 text-[13.5px] text-paper-faint">
              {available.length > 0
                ? `Nothing open. ${castName(curriculum, available[0].npc)} has something for you: go and speak to them.`
                : 'Nothing open. Every ticket currently available is closed.'}
            </p>
          ) : (
            <div className="flex flex-col gap-2.5">
              {active.map((lesson) => {
                const stages = state.lessons[lesson.id].stages
                const done = lesson.stages.filter((s) => stages[s.id]?.done).length
                const next = lesson.stages.find((s) => !stages[s.id]?.done)
                return (
                  <TicketCard key={lesson.id} lesson={lesson} tone="active" action={<Button variant="primary" onClick={() => onOpenLesson(lesson.id)}>{done === 0 ? 'Start' : 'Continue'}</Button>}>
                    <div className="mt-3 flex items-center gap-3">
                      <div className="flex flex-1 gap-1">
                        {lesson.stages.map((s) => (
                          <span key={s.id} title={s.label} className={`h-1.5 flex-1 rounded-full ${stages[s.id]?.done ? 'bg-[var(--accent)]' : 'bg-ink-600'}`} />
                        ))}
                      </div>
                      <span className="font-mono text-[11px] text-paper-dim">{next ? `next: ${next.label}` : 'complete'}</span>
                    </div>
                  </TicketCard>
                )
              })}
            </div>
          )}
        </section>

        {state.reviews.length > 0 && (
          <section>
            <h2 className="label mb-2.5">Favours: reviews due <span className="ml-1 text-brass">{state.reviews.length}</span></h2>
            <div className="flex flex-col gap-2">
              {state.reviews.map((review) => (
                <div key={review.drill_id} className="flex items-center gap-3 rounded-md border border-ink-600 bg-ink-800 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 text-[11px] text-paper-faint">
                      {review.npc && <span>A favour for {castName(curriculum, review.npc)}</span>}
                      {review.weak && <Tag tone="warn">Weak concept</Tag>}
                      {review.overdue_days > 0 && <span className="font-mono">{review.overdue_days}d overdue</span>}
                    </div>
                    <div className="mt-0.5 font-display text-[16.5px] leading-tight">{review.title}</div>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {review.concept_names.map((name) => <span key={name} className="rounded-[4px] border border-ink-500 px-1.5 py-px text-[11px] text-paper-dim">{name}</span>)}
                    </div>
                  </div>
                  <Button onClick={() => onOpenDrill(review.drill_id)}>Do it now</Button>
                </div>
              ))}
            </div>
          </section>
        )}

        {available.length > 0 && (
          <section>
            <h2 className="label mb-2.5">Waiting for you in the office</h2>
            <div className="flex flex-col gap-2.5">
              {available.map((lesson) => (
                <TicketCard key={lesson.id} lesson={lesson} action={<Tag>Speak to {castName(curriculum, lesson.npc).split(' ')[0]}</Tag>} />
              ))}
            </div>
          </section>
        )}

        {mastered.length > 0 && (
          <section>
            <h2 className="label mb-2.5">Archive: closed tickets</h2>
            <div className="grid grid-cols-2 gap-2">
              {mastered.map((lesson) => (
                <button key={lesson.id} onClick={() => onOpenLesson(lesson.id)} className="rounded-md border border-ink-600 bg-ink-800 px-3.5 py-2.5 text-left transition-colors hover:border-ink-500">
                  <div className="flex items-center gap-2 font-mono text-[11px]"><span className="text-verdigris">✓</span><span className="text-paper-faint">{lesson.id}</span></div>
                  <div className="mt-0.5 font-display text-[15px] leading-tight text-paper">{lesson.title}</div>
                  <div className="mt-0.5 text-[11.5px] text-paper-faint">Revisit the lesson, your code and the reference solutions</div>
                </button>
              ))}
            </div>
          </section>
        )}
      </div>

      <aside className="flex flex-col gap-5">
        <section className="panel ticks p-5">
          <div className="flex items-center gap-3">
            <Crest size={30} />
            <div>
              <div className="font-display text-[17px] leading-none">{state.profile.rank.name}</div>
              <div className="mt-1 font-mono text-[11px] text-paper-dim">{state.profile.xp.toLocaleString()} XP · {state.stats.lessons_mastered} lessons mastered</div>
            </div>
          </div>
          <dl className="mt-4 grid grid-cols-3 gap-3 border-t border-ink-600 pt-3">
            {[['Challenges passed', state.stats.challenges_passed], ['Concepts mastered', state.stats.concepts_mastered], ['Hints taken', state.stats.hints_used]].map(([label, value]) => (
              <div key={label as string}><dt className="label">{label}</dt><dd className="mt-0.5 font-mono text-[18px]">{value}</dd></div>
            ))}
          </dl>
        </section>

        {weak.length > 0 && (
          <section className="panel p-5">
            <h2 className="label mb-2 !text-amber">Concepts flagged weak</h2>
            <p className="mb-3 text-[12.5px] leading-snug text-paper-dim">These needed more help than the rest. They come back first in review, and clear when you pass one cleanly.</p>
            <ul className="flex flex-col gap-1.5">
              {weak.map(([id, concept]) => (
                <li key={id} className="flex items-baseline justify-between gap-3 text-[13px]">
                  <span className="text-paper">{concept.name}</span>
                  <span className="shrink-0 text-[11.5px] text-paper-faint">{concept.weak_reason}</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {locked.length > 0 && (
          <section className="panel p-5">
            <h2 className="label mb-2.5">Coming up</h2>
            <ul className="flex flex-col gap-2">
              {locked.slice(0, 5).map((lesson) => (
                <li key={lesson.id} className="flex items-baseline gap-2.5 text-[13px] text-paper-dim">
                  <span className="font-mono text-[11px] text-paper-faint">{lesson.id}</span>
                  <span>{lesson.title}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-[12px] text-paper-faint">Each opens when the one before it is mastered. XP does not unlock anything.</p>
          </section>
        )}

        <section className="panel p-5">
          <h2 className="label mb-2">This workstation</h2>
          <p className="text-[12.5px] leading-relaxed text-paper-dim">
            Python 3.12 and SQLite in an isolated sandbox: no network, no access outside your workspace, time and
            memory limits. Installed libraries: <span className="font-mono text-brass-bright">numpy pandas scipy
            matplotlib seaborn plotly polars pyarrow pydantic pytest</span>.
          </p>
          {(() => {
            // progress in the module the player is working on now, or the first not yet mastered
            const activeModule = active[0]?.module_id ?? available[0]?.module_id
              ?? Object.keys(state.modules).find((id) => state.modules[id].available && !state.modules[id].mastered) ?? 'A1'
            const info = state.modules[activeModule]
            const name = curriculum.tracks.flatMap((t) => t.modules).find((m) => m.id === activeModule)?.name ?? activeModule
            return (
              <>
                <Meter value={info ? info.lessons_mastered / Math.max(1, info.lessons_total) : 0} className="mt-4" />
                <p className="mt-1.5 font-mono text-[11px] text-paper-faint">{name}: {info?.lessons_mastered ?? 0} of {info?.lessons_total ?? 0} lessons mastered</p>
              </>
            )
          })()}
        </section>
      </aside>
    </div>
  )
}

/** The player's terminal: work queue, lessons, reviews and a scratchpad. */
export function Workstation() {
  const overlay = useGame((s) => s.overlay)
  const curriculum = useGame((s) => s.curriculum)
  const open = useGame((s) => s.open)
  const close = useGame((s) => s.close)
  const refresh = useGame((s) => s.refresh)
  const [scratch, setScratch] = useState(false)
  if (overlay?.kind !== 'workstation' || !curriculum) return null

  const lessonId = overlay.lessonId
  const drillId = overlay.drillId
  const lesson = lessonId ? curriculum.lessons[lessonId] : null
  const track = lesson ? trackOf(curriculum, lesson.module_id) : null
  const module = lesson ? track?.modules.find((m) => m.id === lesson.module_id) : null
  const environment = lessonId || drillId ? lesson?.environment ?? module?.environment ?? track?.environment ?? 'programming' : 'markets'
  const toQueue = () => {
    void refresh()
    open({ kind: 'workstation' })
  }

  return (
    <div className={`env env-${environment} absolute inset-0 z-40 flex animate-fade flex-col`}>
      {!lessonId && !drillId && (
        <header className="flex shrink-0 items-center gap-4 border-b border-ink-600 bg-ink-900/85 px-5 py-3">
          <div>
            <h1 className="font-display text-[22px] leading-none font-medium">Your terminal</h1>
            <p className="mt-1 text-[12px] text-paper-faint">{curriculum.firm.name} · The Quant Corner</p>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <Button size="sm" variant={scratch ? 'quiet' : 'ghost'} onClick={() => setScratch(false)}>Work queue</Button>
            <Button size="sm" variant={scratch ? 'ghost' : 'quiet'} onClick={() => setScratch(true)}>Scratchpad</Button>
            <span className="mx-1 h-5 w-px bg-ink-600" />
            <Button size="sm" variant="quiet" onClick={close}>Back to the office <Kbd>Esc</Kbd></Button>
          </div>
        </header>
      )}
      <div className="min-h-0 flex-1">
        {lessonId ? (
          <LessonView key={lessonId} lessonId={lessonId} onBack={toQueue} />
        ) : drillId ? (
          <DrillView key={drillId} drillId={drillId} onBack={toQueue} />
        ) : scratch ? (
          <Scratchpad />
        ) : (
          <Queue onOpenLesson={(id) => open({ kind: 'workstation', lessonId: id })} onOpenDrill={(id) => open({ kind: 'workstation', drillId: id })} />
        )}
      </div>
    </div>
  )
}
