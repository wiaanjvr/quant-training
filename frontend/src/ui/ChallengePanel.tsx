import { useCallback, useEffect, useRef, useState } from 'react'
import { api, type AIEvaluation, type AITrace, type ChallengeData, type Execution, type MLExperiment, type MLJob, type MLModelCard, type Report } from '../api'
import { castName, useGame } from '../store'
import { CodeEditor } from './CodeEditor'
import { Button, Kbd, Meter, Spinner, Tag } from './kit'
import { Inline, Markdown } from './Markdown'
import { QuestionCard } from './QuestionCard'
import { ErrorTutor, OutputView, PlotsView, ReportView, ResultView, Tabs, VariablesView } from './RunOutput'

const TYPE_LABELS: Record<string, string> = {
  programming_puzzle: 'Programming puzzle', data: 'Data challenge', mathematical: 'Mathematical challenge',
  research: 'Research challenge', ml: 'ML challenge', architecture: 'Architecture challenge',
  debugging: 'Debugging challenge', production: 'Production challenge', boss: 'Boss challenge', review: 'Review drill',
}
const MODE_HELP: Record<string, string> = {
  guided: 'Guided: the brief states the exact task and signatures.',
  scaffolded: 'Scaffolded: the interface is given. The method is yours.',
  specified: 'Specified: a colleague\'s specification. No method given.',
  open: 'Open: you design the methodology.',
  defended: 'Defended: you design, build and defend your decisions.',
}
const HINT_NAMES = ['A nudge', 'The technique', 'The approach', 'Pseudocode', 'Partial implementation']
const CATEGORY_TONE: Record<string, string> = {
  correctness: 'text-paper-dim', edge: 'text-amber', numerical: 'text-track-b', efficiency: 'text-track-a', quality: 'text-verdigris',
}

type LeftTab = 'brief' | 'hints' | 'reference' | 'history'
type BottomTab = 'checks' | 'output' | 'variables' | 'plots' | 'report' | 'review' | 'interpret' | 'result' | 'lab' | 'ai'

interface Props {
  challenge: ChallengeData
  onChallenge: (challenge: ChallengeData) => void
  onProgress?: () => void
  stageDone?: boolean
  nextLabel?: string
  onNext?: () => void
}

export function ChallengePanel({ challenge, onChallenge, onProgress, stageDone, nextLabel, onNext }: Props) {
  const pid = useGame((s) => s.state!.profile.id)
  const curriculum = useGame((s) => s.curriculum)
  const applyState = useGame((s) => s.applyState)
  const toast = useGame((s) => s.toast)
  const fail = useGame((s) => s.fail)

  const [code, setCode] = useState(challenge.draft ?? challenge.starter)
  const [execution, setExecution] = useState<Execution | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [busy, setBusy] = useState<'run' | 'submit' | null>(null)
  const [left, setLeft] = useState<LeftTab>('brief')
  const [bottom, setBottom] = useState<BottomTab>(challenge.understanding_pending ? 'interpret' : 'checks')
  const [saved, setSaved] = useState(true)
  const [confirmReset, setConfirmReset] = useState(false)
  const [confirmReveal, setConfirmReveal] = useState(false)
  const [environment, setEnvironment] = useState('baseline')
  const [history, setHistory] = useState<Awaited<ReturnType<typeof api.attempts>> | null>(null)
  const [experiments, setExperiments] = useState<MLExperiment[]>([])
  const [modelCards, setModelCards] = useState<MLModelCard[]>([])
  const [mlJob, setMlJob] = useState<MLJob | null>(null)
  const [aiTraces, setAiTraces] = useState<AITrace[]>([])
  const [aiEvaluations, setAiEvaluations] = useState<AIEvaluation[]>([])
  const codeRef = useRef(code)
  codeRef.current = code

  // Drafts are saved as you type, so closing the terminal never loses work.
  useEffect(() => {
    if (saved) return
    const timer = window.setTimeout(() => {
      void api.saveDraft(pid, challenge.id, codeRef.current).then(() => setSaved(true)).catch(() => undefined)
    }, 1200)
    return () => window.clearTimeout(timer)
  }, [code, saved, pid, challenge.id])

  useEffect(() => {
    if (challenge.type !== 'ml') return
    Promise.all([api.mlExperiments(pid), api.mlModelCards(pid)])
      .then(([runs, cards]) => {
        setExperiments(runs)
        setModelCards(cards)
      })
      .catch(() => undefined)
  }, [pid, challenge.id, challenge.type])

  useEffect(() => {
    if (!challenge.lesson_id?.startsWith('E')) return
    Promise.all([api.aiTraces(pid), api.aiEvaluations(pid)])
      .then(([traces, evaluations]) => {
        setAiTraces(traces)
        setAiEvaluations(evaluations)
      })
      .catch(() => undefined)
  }, [pid, challenge.id, challenge.lesson_id])

  const edit = (next: string) => {
    setCode(next)
    setSaved(false)
  }

  const run = useCallback(async (source?: string) => {
    if (busy) return
    setBusy('run')
    try {
      const selected = environment === 'baseline' ? undefined : environment
      let result: Execution
      if (challenge.type === 'ml') {
        let job = await api.startMLJob(pid, challenge.id, source ?? codeRef.current, selected)
        setMlJob(job)
        while (job.status === 'queued' || job.status === 'running') {
          await new Promise((resolve) => window.setTimeout(resolve, 200))
          job = await api.mlJob(pid, job.id)
          setMlJob(job)
        }
        if (!job.result) {
          throw new Error(job.error ?? 'The ML run ended without an execution result.')
        }
        result = job.result
      } else {
        const response = await api.run(pid, challenge.id, source ?? codeRef.current, selected)
        result = response.execution
      }
      setExecution(result)
      setSaved(true)
      const charts = result.figures.length + (result.plotly?.length ?? 0)
      if (challenge.language === 'sql') setBottom(result.error ? 'output' : 'result')
      else setBottom(charts > 0 && !result.error && !result.stdout ? 'plots' : 'output')
    } catch (error) {
      fail(error)
    } finally {
      setBusy(null)
    }
  }, [busy, pid, challenge.id, challenge.language, challenge.type, environment, fail])

  const cancelRun = useCallback(async () => {
    if (!mlJob || !['queued', 'running'].includes(mlJob.status)) return
    try {
      setMlJob(await api.cancelMLJob(pid, mlJob.id))
    } catch (error) {
      fail(error)
    }
  }, [pid, mlJob, fail])

  const recordRun = useCallback(async () => {
    if (!execution) return
    try {
      const run = await api.recordMLExperiment(pid, {
        name: challenge.title,
        challenge_id: challenge.id,
        parameters: { seed: 2026 },
        metrics: { duration_ms: execution.duration_ms },
        seed: 2026,
        tags: [challenge.stage, execution.status],
        baseline_name: 'naive',
        baseline_metric: null,
        validation: 'Fixed-seed local run',
      })
      setExperiments((current) => [run, ...current])
      toast('good', 'Experiment recorded', run.name)
    } catch (error) {
      fail(error)
    }
  }, [pid, execution, challenge, fail, toast])

  const recordModelCard = useCallback(async () => {
    try {
      const card = await api.recordMLModelCard(pid, {
        name: challenge.title,
        challenge_id: challenge.id,
        intended_use: 'Research support; not autonomous investment advice or execution',
        limitations: 'A historical result is not proof of future performance. Costs, regime change and implementation error remain.',
        validation: 'Time-aware holdout or rolling validation, with preprocessing fitted inside training folds',
        baseline: 'Named naive baseline on the same held-out period',
        metrics: {},
        seed: 2026,
      })
      setModelCards((current) => [card, ...current])
      toast('good', 'Model card recorded', card.name)
    } catch (error) {
      fail(error)
    }
  }, [pid, challenge, fail, toast])

  const recordAITrace = useCallback(async () => {
    try {
      const trace = await api.aiGateway(
        pid,
        `${challenge.title}. Use retrieved evidence, cite the source and state that the result is research support.`,
        challenge.title,
        challenge.id,
      )
      setAiTraces((current) => [trace, ...current])
      toast('good', 'Model call recorded', 'The trace is attached to this save.')
    } catch (error) {
      fail(error)
    }
  }, [pid, challenge, fail, toast])

  const submit = useCallback(async (source?: string) => {
    if (busy) return
    setBusy('submit')
    try {
      const response = await api.submit(pid, challenge.id, source ?? codeRef.current)
      setReport(response.report)
      setExecution(response.report.execution)
      setSaved(true)
      onChallenge(response.challenge)
      applyState(response.state)
      const { outcome } = response
      if (outcome.review) {
        if (response.report.passed) {
          toast(outcome.review.clean ? 'good' : 'warn',
            outcome.review.clean ? 'Review passed' : 'Review completed, counted as a miss',
            outcome.review.clean
              ? `+${outcome.review.xp} XP. Next review in ${outcome.review.next_due_days} days.`
              : 'A failed attempt or a hint resets the interval. It returns tomorrow.')
        }
      } else if (outcome.first_pass) {
        toast('good', 'All checks passed', `+${outcome.xp} XP`)
        if (outcome.credited && outcome.credited.length > 0) {
          toast('info', 'Earlier concepts reinforced', `Unaided, so this also counts as review for: ${outcome.credited.slice(0, 4).join(', ')}${outcome.credited.length > 4 ? ' and more' : ''}.`)
        }
      }
      setBottom(response.report.passed && response.challenge.understanding_pending ? 'interpret' : 'checks')
      if (outcome.stage_complete || outcome.review) onProgress?.()
    } catch (error) {
      fail(error)
    } finally {
      setBusy(null)
    }
  }, [busy, pid, challenge.id, onChallenge, applyState, toast, fail, onProgress])

  const revealHint = async () => {
    try {
      const response = await api.hint(pid, challenge.id)
      onChallenge(response.challenge)
    } catch (error) {
      fail(error)
    }
  }

  const revealSolution = async () => {
    try {
      const response = await api.reveal(pid, challenge.id)
      onChallenge(response.challenge)
      setConfirmReveal(false)
      setLeft('reference')
    } catch (error) {
      fail(error)
    }
  }

  const answer = async (questionId: string, value: unknown) => {
    const response = await api.answerUnderstanding(pid, challenge.id, questionId, value)
    onChallenge(response.challenge)
    applyState(response.state)
    if (response.stage_complete) onProgress?.()
    return response
  }

  useEffect(() => {
    if (left === 'history') void api.attempts(pid, challenge.id).then(setHistory).catch(fail)
  }, [left, pid, challenge.id, fail, report])

  const hints = challenge.hints
  const nextHint = hints.revealed.length + 1
  const canHint = hints.revealed.length < hints.cap
  const notes = report?.review_notes ?? []
  const figures = execution?.figures ?? []
  const plotly = execution?.plotly ?? []
  const documents = execution?.documents ?? []
  const sql = challenge.language === 'sql'
  const fileName = sql ? 'query.sql' : 'solution.py'
  const interpretationOpen = challenge.passed && challenge.understanding.length > 0
  const isReview = challenge.stage === 'review'
  const marketEnvironments = challenge.market_environments ?? []
  const selectedEnvironment = marketEnvironments.find((item) => item.id === environment)

  return (
    <div className="grid h-full min-h-0 grid-cols-[minmax(340px,37%)_1fr] gap-3 p-3">
      {/* ---------------------------------------------------------------- brief side */}
      <section className="panel ticks flex min-h-0 flex-col overflow-hidden">
        <Tabs<LeftTab>
          active={left}
          onChange={setLeft}
          tabs={[
            { id: 'brief', label: 'Brief' },
            { id: 'hints', label: 'Hints', badge: `${hints.revealed.length}/${hints.cap}` },
            ...(challenge.solution ? [{ id: 'reference' as const, label: 'Reference' }] : []),
            { id: 'history', label: 'Attempts', badge: challenge.submissions || undefined },
          ]}
        />
        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
          {left === 'brief' && (
            <div className="animate-fade">
              <div className="mb-3 flex flex-wrap items-center gap-1.5">
                <Tag tone="accent">{TYPE_LABELS[challenge.type] ?? challenge.type}</Tag>
                <Tag title={MODE_HELP[challenge.brief_mode]}>{challenge.brief_mode}</Tag>
                {challenge.independent && <Tag tone="warn" title="Hidden checks, hints capped, no solution reveal before you pass.">Independent</Tag>}
                {challenge.passed && <Tag tone="good">Passed</Tag>}
              </div>
              <h2 className="font-display text-[23px] leading-tight font-medium">{challenge.title}</h2>
              {challenge.npc && <p className="mt-1 text-[12.5px] text-paper-faint">Requested by {castName(curriculum, challenge.npc)}</p>}
              <div className="hairline my-4" />
              <Markdown compact>{challenge.brief}</Markdown>

              {challenge.acceptance.length > 0 && (
                <div className="mt-5">
                  <div className="label mb-2">Acceptance</div>
                  <ul className="flex flex-col gap-1.5">
                    {challenge.acceptance.map((item, index) => (
                      <li key={index} className="flex gap-2.5 text-[13.5px] leading-snug text-paper-dim">
                        <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-[var(--accent)]" />
                        <span><Inline>{item}</Inline></span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="mt-5">
                <div className="label mb-2">Concepts assessed</div>
                <div className="flex flex-wrap gap-1.5">
                  {challenge.concepts.map((concept) => (
                    <span key={concept.id} title={`${concept.id} · ${concept.state}${concept.weak ? ' · flagged weak' : ''}`}
                      className={`rounded-[4px] border px-2 py-0.5 text-[11.5px] ${concept.weak ? 'border-amber/50 text-amber' : concept.state === 'mastered' ? 'border-verdigris/50 text-verdigris' : 'border-ink-500 text-paper-dim'}`}>
                      {concept.name}
                    </span>
                  ))}
                  {challenge.revisits.map((concept) => (
                    <span key={concept.id} title={`Revisited from an earlier lesson · ${concept.id}`} className="rounded-[4px] border border-dashed border-ink-500 px-2 py-0.5 text-[11.5px] text-paper-faint">
                      ↺ {concept.name}
                    </span>
                  ))}
                </div>
              </div>
              {challenge.datasets.length > 0 && (
                <div className="mt-5">
                  <div className="label mb-1.5">Files in your workspace</div>
                  <div className="flex flex-wrap gap-1.5 font-mono text-[12px] text-brass-bright">
                    {challenge.datasets.map((name) => <span key={name} className="rounded-[4px] border border-ink-600 bg-ink-900 px-2 py-0.5">{name.split('/').pop()}</span>)}
                  </div>
                </div>
              )}
              {challenge.passed && challenge.debrief && (
                <div className="mt-5 rounded-md border border-verdigris/30 bg-verdigris/[0.05] px-4 py-3">
                  <div className="label mb-1 !text-verdigris">What a professional would notice</div>
                  <p className="text-[13.5px] leading-relaxed text-paper-dim"><Inline>{challenge.debrief}</Inline></p>
                </div>
              )}
            </div>
          )}

          {left === 'hints' && (
            <div className="animate-fade">
              <p className="text-[13px] leading-relaxed text-paper-dim">
                Hints are a ladder: each rung says a little more. Each one you take costs 10% of this challenge's XP
                (never below half), and is recorded separately from mastery.
                {challenge.independent && ' This is an independent assessment, so the ladder stops at the approach.'}
              </p>
              <div className="mt-3 flex items-center gap-3">
                <Meter value={challenge.xp.factor} className="flex-1" />
                <span className="font-mono text-[12px] text-paper-dim">{challenge.xp.available} / {challenge.xp.base} XP available</span>
              </div>
              <ol className="mt-5 flex flex-col gap-2.5">
                {Array.from({ length: hints.total }, (_, index) => {
                  const level = index + 1
                  const text = hints.revealed[index]
                  const locked = level > hints.cap
                  return (
                    <li key={level} className={`rounded-md border px-4 py-3 ${text ? 'border-brass-deep/60 bg-ink-700/40' : 'border-ink-600'}`}>
                      <div className="flex items-center gap-2">
                        <span className={`flex h-5 w-5 items-center justify-center rounded-full font-mono text-[10.5px] ${text ? 'bg-brass text-ink-950' : 'border border-ink-500 text-paper-faint'}`}>{level}</span>
                        <span className="label">{HINT_NAMES[index] ?? `Level ${level}`}</span>
                        {locked && <span className="ml-auto text-[11px] text-paper-faint">Not available in an independent assessment</span>}
                        {!text && !locked && level === nextHint && canHint && !challenge.passed && (
                          <Button size="sm" className="ml-auto" onClick={() => void revealHint()}>Reveal</Button>
                        )}
                      </div>
                      {text && <div className="mt-2"><Markdown compact>{text}</Markdown></div>}
                    </li>
                  )
                })}
              </ol>
              {!challenge.passed && !challenge.solution && (
                <div className="mt-5 rounded-md border border-ink-600 px-4 py-3">
                  <div className="label">Full solution</div>
                  {challenge.can_reveal.allowed ? (
                    confirmReveal ? (
                      <div className="mt-2">
                        <p className="text-[13px] leading-relaxed text-paper-dim">Revealing pays 25% of the XP and flags these concepts as weak, so they return sooner in review. Are you sure?</p>
                        <div className="mt-2.5 flex gap-2">
                          <Button size="sm" variant="danger" onClick={() => void revealSolution()}>Reveal the solution</Button>
                          <Button size="sm" variant="quiet" onClick={() => setConfirmReveal(false)}>Keep trying</Button>
                        </div>
                      </div>
                    ) : (
                      <Button size="sm" className="mt-2" onClick={() => setConfirmReveal(true)}>Reveal the solution</Button>
                    )
                  ) : (
                    <p className="mt-1.5 text-[13px] text-paper-faint">{challenge.can_reveal.reason}</p>
                  )}
                </div>
              )}
            </div>
          )}

          {left === 'reference' && challenge.solution && (
            <div className="animate-fade">
              <p className="mb-3 text-[13px] leading-relaxed text-paper-dim">
                {challenge.passed
                  ? 'One sound way to do it. Yours may differ and still be right: compare the two and ask which a colleague would rather maintain.'
                  : 'You chose to reveal this. Read it until every line makes sense, then write your own from memory.'}
              </p>
              <div className="label mb-1.5">Reference solution</div>
              <Markdown compact>{'```python\n' + challenge.solution.trimEnd() + '\n```'}</Markdown>
              {challenge.passed_code && (
                <>
                  <div className="label mt-4 mb-1.5">Your passing submission</div>
                  <Markdown compact>{'```python\n' + challenge.passed_code.trimEnd() + '\n```'}</Markdown>
                </>
              )}
            </div>
          )}

          {left === 'history' && (
            <div className="animate-fade">
              {history === null ? <Spinner label="Reading the record" /> : history.length === 0 ? (
                <p className="text-[13px] text-paper-faint">No submissions yet. Every submission is kept here so that you can return to an earlier idea.</p>
              ) : (
                <ul className="flex flex-col gap-1.5">
                  {history.map((attempt) => (
                    <li key={attempt.id} className="flex items-center gap-3 rounded-[5px] border border-ink-600 px-3 py-2 text-[12.5px]">
                      <span className={`h-2 w-2 rounded-full ${attempt.passed ? 'bg-verdigris' : 'bg-claret'}`} />
                      <span className="font-mono text-paper-dim">{new Date(attempt.created_at + 'Z').toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}</span>
                      <span className="font-mono text-paper-faint">{attempt.passed ? 'passed' : attempt.error_type ?? 'failed'} · {Math.round(attempt.score * 100)}%</span>
                      <Button size="sm" variant="quiet" className="ml-auto" onClick={() => edit(attempt.code)}>Load into editor</Button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </section>

      {/* ---------------------------------------------------------------- editor side */}
      <section className="grid min-h-0 grid-rows-[minmax(0,1.3fr)_minmax(0,1fr)] gap-3">
        <div className="panel flex min-h-0 flex-col overflow-hidden">
          <div className="flex h-10 shrink-0 items-center gap-2 border-b border-ink-600 pr-2 pl-3">
            <span className="font-mono text-[12px] text-paper-dim">{fileName}</span>
            {sql && <span className="rounded-[3px] border border-ink-500 px-1 font-mono text-[10px] text-paper-faint">SQLite</span>}
            <span className="font-mono text-[10.5px] text-paper-faint">{saved ? 'saved' : 'unsaved'}</span>
            <div className="ml-auto flex items-center gap-1.5">
              {marketEnvironments.length > 0 && (
                <>
                  <label className="sr-only" htmlFor="market-environment">Test market environment</label>
                  <select
                    id="market-environment"
                    value={environment}
                    onChange={(event) => setEnvironment(event.target.value)}
                    className="h-7 max-w-44 rounded-[4px] border border-ink-500 bg-ink-800 px-2 font-mono text-[10.5px] text-paper-dim outline-none focus:border-brass"
                    title={selectedEnvironment
                      ? `Run only: ${selectedEnvironment.story} Submit always uses the challenge's declared data.`
                      : "Alternative history for Run only. Submit always uses the challenge's declared data."}
                  >
                    <option value="baseline">Base market</option>
                    {marketEnvironments.map((item) => (
                      <option key={item.id} value={item.id}>{item.id.replaceAll('_', ' ')}</option>
                    ))}
                  </select>
                </>
              )}
              {confirmReset ? (
                <>
                  <span className="text-[12px] text-paper-dim">Discard your code?</span>
                  <Button size="sm" variant="danger" onClick={() => { edit(challenge.starter); setConfirmReset(false) }}>Reset</Button>
                  <Button size="sm" variant="quiet" onClick={() => setConfirmReset(false)}>Cancel</Button>
                </>
              ) : (
                <Button size="sm" variant="quiet" onClick={() => setConfirmReset(true)}>Reset</Button>
              )}
              {mlJob && ['queued', 'running'].includes(mlJob.status) && (
                <Button size="sm" variant="danger" onClick={() => void cancelRun()}>Cancel</Button>
              )}
              {mlJob && (
                <span className="font-mono text-[10.5px] text-paper-faint">{mlJob.status} {mlJob.progress}%</span>
              )}
              <Button size="sm" onClick={() => void run()} disabled={busy !== null} title="Run your code as it stands">
                {busy === 'run' ? <Spinner /> : null} Run <Kbd>⌘↵</Kbd>
              </Button>
              <Button size="sm" variant="primary" onClick={() => void submit()} disabled={busy !== null} title="Assess your code against every check">
                {busy === 'submit' ? <Spinner /> : null} Submit <Kbd>⇧⌘↵</Kbd>
              </Button>
            </div>
          </div>
          <div className="min-h-0 flex-1">
            <CodeEditor path={`${challenge.id}.${sql ? 'sql' : 'py'}`} language={challenge.language} value={code} onChange={edit} onRun={(source) => void run(source)} onSubmit={(source) => void submit(source)} errorLine={execution?.error?.line ?? null} notes={notes} />
          </div>
        </div>

        <div className="panel flex min-h-0 flex-col overflow-hidden">
          <Tabs<BottomTab>
            active={bottom}
            onChange={setBottom}
            tabs={[
              { id: 'checks', label: 'Checks', badge: report ? `${report.checks_passed}/${report.checks_total}` : challenge.passed ? 'passed' : challenge.checks.length, tone: report ? (report.passed ? 'good' : 'bad') : challenge.passed ? 'good' : undefined },
              { id: 'output', label: 'Output', badge: execution?.error ? '!' : undefined, tone: 'bad' },
              ...(sql
                ? [{ id: 'result' as const, label: 'Result', badge: execution?.variables[0]?.shape?.[0] }]
                : [
                    { id: 'variables' as const, label: 'Variables', badge: execution?.variables.length || undefined },
                    { id: 'plots' as const, label: 'Plots', badge: figures.length + plotly.length || undefined },
                    ...(documents.length > 0 ? [{ id: 'report' as const, label: 'Report', badge: documents.length }] : []),
                    { id: 'review' as const, label: 'Code review', badge: notes.length || undefined, tone: 'warn' as const },
                    ...(challenge.type === 'ml'
                      ? [{ id: 'lab' as const, label: 'ML lab', badge: experiments.length || undefined, tone: 'good' as const }]
                      : []),
                    ...(challenge.lesson_id?.startsWith('E')
                      ? [{ id: 'ai' as const, label: 'AI lab', badge: aiTraces.length || undefined, tone: 'good' as const }]
                      : []),
                  ]),
              ...(interpretationOpen ? [{ id: 'interpret' as const, label: 'Interpretation', badge: challenge.understanding_pending ? 'due' : '✓', tone: challenge.understanding_pending ? 'warn' as const : 'good' as const }] : []),
            ]}
          />
          <div className="min-h-0 flex-1 overflow-y-auto">
            {bottom === 'checks' && (
              <div className="p-4">
                {challenge.passed && (
                  <div className="mb-3 flex animate-rise items-center gap-3 rounded-md border border-verdigris/40 bg-verdigris/[0.07] px-4 py-2.5">
                    <span className="flex h-6 w-6 items-center justify-center rounded-full bg-verdigris text-[13px] font-bold text-ink-950">✓</span>
                    <div className="min-w-0 flex-1 text-[13.5px]">
                      <span className="font-semibold text-paper">Passed.</span>{' '}
                      <span className="text-paper-dim">
                        {challenge.understanding_pending
                          ? 'One thing left: the interpretation questions.'
                          : isReview ? 'This review is complete.' : stageDone ? 'This stage is complete.' : ''}
                        {challenge.xp.awarded > 0 && ` +${challenge.xp.awarded} XP earned.`}
                      </span>
                    </div>
                    {challenge.understanding_pending ? (
                      <Button size="sm" variant="primary" onClick={() => setBottom('interpret')}>Answer them</Button>
                    ) : onNext && (stageDone || isReview) ? (
                      <Button size="sm" variant="primary" onClick={onNext}>{nextLabel ?? 'Continue'}</Button>
                    ) : null}
                  </div>
                )}
                {report?.execution.error && (
                  <div className="mb-3">
                    <p className="mb-2 text-[13px] text-paper-dim">Your code stopped before the checks could run. Fix this first:</p>
                    <ErrorTutor execution={report.execution} />
                  </div>
                )}
                {report && !report.execution.error && (
                  <div className="mb-3 flex flex-wrap items-center gap-x-5 gap-y-1.5">
                    <span className="font-mono text-[13px] text-paper">score {Math.round(report.score * 100)}%</span>
                    {Object.entries(report.categories).map(([name, category]) => (
                      <span key={name} className="flex items-center gap-1.5 font-mono text-[11.5px] text-paper-dim">
                        <span className={CATEGORY_TONE[name] ?? 'text-paper-dim'}>{category.label}</span>
                        {category.earned}/{category.total}
                      </span>
                    ))}
                  </div>
                )}
                <ul className="flex flex-col gap-1.5">
                  {(report && !report.execution.error ? report.checks : challenge.checks.map((c) => ({ ...c, passed: null as boolean | null, message: '', kind: 'pending' }))).map((item) => {
                    const state = item.passed === null ? 'pending' : item.passed ? 'pass' : 'fail'
                    const [specific, ...guidance] = item.message.split('\n')
                    return (
                      <li key={item.id} className={`rounded-[5px] border px-3 py-2 ${state === 'fail' ? 'border-claret/40 bg-claret/[0.05]' : 'border-ink-600'}`}>
                        <div className="flex items-start gap-2.5">
                          <span className={`mt-px flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full text-[11px] font-bold ${state === 'pass' ? 'bg-verdigris text-ink-950' : state === 'fail' ? 'bg-claret text-paper' : 'border border-ink-500 text-paper-faint'}`}>
                            {state === 'pass' ? '✓' : state === 'fail' ? '✕' : ''}
                          </span>
                          <span className={`min-w-0 flex-1 text-[13.5px] leading-snug ${state === 'pending' ? 'text-paper-dim' : 'text-paper'} ${item.hidden ? 'italic' : ''}`}>
                            <Inline>{item.title}</Inline>
                          </span>
                          <span className={`shrink-0 font-mono text-[10.5px] tracking-wide uppercase ${CATEGORY_TONE[item.category] ?? 'text-paper-faint'}`}>{item.category}</span>
                        </div>
                        {state === 'fail' && specific && (
                          <div className="mt-1.5 ml-7 text-[13px] leading-relaxed">
                            <p className="text-paper"><Inline>{specific}</Inline></p>
                            {guidance.length > 0 && <p className="mt-1 text-paper-dim"><Inline>{guidance.join(' ')}</Inline></p>}
                          </div>
                        )}
                      </li>
                    )
                  })}
                </ul>
                {!report && !challenge.passed && (
                  <p className="mt-3 text-[12.5px] text-paper-faint">Submit when you are ready. Hidden checks test cases the brief implies but does not list; if one fails you are told the kind of case, never the input.</p>
                )}
              </div>
            )}
            {bottom === 'lab' && challenge.type === 'ml' && (
              <div className="flex flex-col gap-4 p-4">
                <div className="flex items-center gap-2">
                  <div className="min-w-0 flex-1">
                    <h3 className="font-display text-[17px] text-paper">ML laboratory</h3>
                    <p className="mt-1 text-[12.5px] text-paper-dim">Runs, baselines and model cards remain attached to this save.</p>
                  </div>
                  <Button size="sm" variant="primary" disabled={!execution} onClick={() => void recordRun()}>
                    Record this run
                  </Button>
                  <Button size="sm" variant="quiet" onClick={() => void recordModelCard()}>
                    Record model card
                  </Button>
                </div>
                <section>
                  <h4 className="label mb-2">Experiment runs</h4>
                  {experiments.length === 0 ? (
                    <p className="rounded-md border border-dashed border-ink-500 px-3 py-4 text-[12.5px] text-paper-faint">No experiment runs recorded.</p>
                  ) : (
                    <div className="flex flex-col gap-2">
                      {experiments.map((run) => (
                        <div key={run.id} className="flex items-start gap-3 rounded-md border border-ink-600 bg-ink-800 px-3 py-2.5">
                          <div className="min-w-0 flex-1">
                            <div className="text-[13px] font-medium text-paper">{run.name}</div>
                            <div className="mt-1 font-mono text-[10.5px] text-paper-dim">
                              seed {run.seed ?? 'none'} · {Object.entries(run.metrics).map(([key, value]) => `${key}=${value}`).join(' · ') || 'no metrics'}
                            </div>
                          </div>
                          <Button size="sm" variant="quiet" onClick={async () => {
                            try {
                              await api.deleteMLExperiment(pid, run.id)
                              setExperiments((current) => current.filter((item) => item.id !== run.id))
                            } catch (error) { fail(error) }
                          }}>Delete</Button>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
                <section>
                  <h4 className="label mb-2">Model cards</h4>
                  {modelCards.length === 0 ? (
                    <p className="rounded-md border border-dashed border-ink-500 px-3 py-4 text-[12.5px] text-paper-faint">No model cards recorded.</p>
                  ) : (
                    <div className="flex flex-col gap-2">
                      {modelCards.map((card) => (
                        <div key={card.id} className="flex items-start gap-3 rounded-md border border-ink-600 bg-ink-800 px-3 py-2.5">
                          <div className="min-w-0 flex-1">
                            <div className="text-[13px] font-medium text-paper">{card.name}</div>
                            <p className="mt-1 text-[12.5px] leading-relaxed text-paper-dim">{card.limitations}</p>
                          </div>
                          <Button size="sm" variant="quiet" onClick={async () => {
                            try {
                              await api.deleteMLModelCard(pid, card.id)
                              setModelCards((current) => current.filter((item) => item.id !== card.id))
                            } catch (error) { fail(error) }
                          }}>Delete</Button>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            )}
            {bottom === 'ai' && challenge.lesson_id?.startsWith('E') && (
              <div className="flex flex-col gap-4 p-4">
                <div className="flex items-center gap-2">
                  <div className="min-w-0 flex-1">
                    <h3 className="font-display text-[17px] text-paper">AI research laboratory</h3>
                    <p className="mt-1 text-[12.5px] text-paper-dim">Recorded model calls, traces and evaluations remain attached to this save.</p>
                  </div>
                  <Button size="sm" variant="primary" onClick={() => void recordAITrace()}>
                    Record model call
                  </Button>
                </div>
                <section>
                  <h4 className="label mb-2">Gateway traces</h4>
                  {aiTraces.length === 0 ? (
                    <p className="rounded-md border border-dashed border-ink-500 px-3 py-4 text-[12.5px] text-paper-faint">No model traces recorded.</p>
                  ) : (
                    <div className="flex flex-col gap-2">
                      {aiTraces.map((trace) => (
                        <div key={trace.id} className="rounded-md border border-ink-600 bg-ink-800 px-3 py-2.5">
                          <div className="flex items-center gap-2">
                            <span className="flex-1 text-[13px] font-medium text-paper">{trace.name}</span>
                            <Tag tone={trace.cached ? 'good' : 'accent'}>{trace.cached ? 'recorded' : trace.model}</Tag>
                            <span className="font-mono text-[10.5px] text-paper-faint">{trace.usage.total_tokens ?? 0} tokens</span>
                          </div>
                          <p className="mt-1.5 text-[12.5px] leading-relaxed text-paper-dim">{trace.answer}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
                <section>
                  <h4 className="label mb-2">Evaluations</h4>
                  {aiEvaluations.length === 0 ? (
                    <p className="rounded-md border border-dashed border-ink-500 px-3 py-4 text-[12.5px] text-paper-faint">No retrieval or rubric evaluations recorded.</p>
                  ) : (
                    <div className="flex flex-col gap-2">
                      {aiEvaluations.map((evaluation) => (
                        <div key={evaluation.id} className="flex items-start gap-3 rounded-md border border-ink-600 bg-ink-800 px-3 py-2.5">
                          <div className="min-w-0 flex-1">
                            <div className="text-[13px] font-medium text-paper">{evaluation.name}</div>
                            <div className="mt-1 font-mono text-[10.5px] text-paper-dim">
                              {evaluation.kind} · {Object.entries(evaluation.metrics).map(([key, value]) => `${key}=${String(value)}`).join(' · ')}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            )}
            {bottom === 'output' && <OutputView execution={execution} />}
            {bottom === 'variables' && <VariablesView variables={execution?.variables ?? []} />}
            {bottom === 'plots' && <PlotsView figures={figures} plotly={plotly} />}
            {bottom === 'report' && <ReportView documents={documents} />}
            {bottom === 'result' && <ResultView execution={execution} />}
            {bottom === 'review' && (
              <div className="p-4">
                {!report ? (
                  <p className="text-[13px] text-paper-faint">Tobias Harrow reads every submission. His notes appear here after you submit.</p>
                ) : notes.length === 0 ? (
                  <p className="text-[13.5px] text-paper-dim"><span className="font-display text-[16px] text-paper">Tobias Harrow:</span> "Nothing to add. I could maintain this."</p>
                ) : (
                  <>
                    <p className="mb-3 text-[13.5px] text-paper-dim"><span className="font-display text-[16px] text-paper">Tobias Harrow:</span> "It runs. That is the start of the conversation, not the end of it."</p>
                    <ul className="flex flex-col gap-2">
                      {notes.map((note, index) => (
                        <li key={index} className="rounded-[5px] border border-amber/30 px-3 py-2.5">
                          <div className="flex items-baseline gap-2 text-[13.5px]">
                            <span className="font-mono text-[11px] text-amber">line {note.line}</span>
                            <span className="font-medium text-paper"><Inline>{note.message}</Inline></span>
                          </div>
                          <p className="mt-1 text-[13px] leading-relaxed text-paper-dim"><Inline>{note.why}</Inline></p>
                        </li>
                      ))}
                    </ul>
                    <p className="mt-3 text-[12px] text-paper-faint">Review notes are advisory at this tier. From Quantitative Analyst onwards, they count.</p>
                  </>
                )}
              </div>
            )}
            {bottom === 'interpret' && interpretationOpen && (
              <div className="flex flex-col gap-3 p-4">
                <p className="text-[13.5px] leading-relaxed text-paper-dim">
                  The code works. Now show that you know what its results mean, and what they do not.
                </p>
                {challenge.understanding.map((question, index) => (
                  <QuestionCard key={question.id} question={question} index={index} onAnswer={(value) => answer(question.id, value)} />
                ))}
                {!challenge.understanding_pending && onNext && stageDone && (
                  <Button variant="primary" className="self-start" onClick={onNext}>{nextLabel ?? 'Continue'}</Button>
                )}
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}
