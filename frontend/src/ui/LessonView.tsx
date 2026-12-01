import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, type ChallengeData, type Execution, type LessonData } from '../api'
import { castName, useGame } from '../store'
import { ChallengePanel } from './ChallengePanel'
import { CodeEditor } from './CodeEditor'
import { Button, Kbd, Spinner, Tag } from './kit'
import { Inline, Markdown } from './Markdown'
import { QuestionCard } from './QuestionCard'
import { OutputView, PlotsView, ResultView, Tabs, VariablesView } from './RunOutput'
import { WIDGETS } from './widgets'

// ------------------------------------------------------------------------------------ Understand

function UnderstandPanel({ lesson, onLesson, onNext, onJump }: { lesson: LessonData; onLesson: (lesson: LessonData) => void; onNext: () => void; onJump?: (stageId: string) => void }) {
  const pid = useGame((s) => s.state!.profile.id)
  const applyState = useGame((s) => s.applyState)
  const fail = useGame((s) => s.fail)
  const questions = lesson.understand.questions
  const done = lesson.stages.find((s) => s.id === 'understand')?.done ?? false
  const briefing = lesson.kind !== 'lesson'

  const answer = async (questionId: string, value: unknown) => {
    const response = await api.answerConcept(pid, lesson.id, questionId, value)
    onLesson(response.lesson)
    applyState(response.state)
    return response
  }
  const fastTrack = async () => {
    try {
      const response = await api.fastTrack(pid, lesson.id)
      onLesson(response.lesson)
      applyState(response.state)
      onJump?.('master')
    } catch (error) {
      fail(error)
    }
  }
  const acknowledge = async () => {
    try {
      const response = await api.completeBriefing(pid, lesson.id)
      onLesson(response.lesson)
      applyState(response.state)
      onNext()
    } catch (error) {
      fail(error)
    }
  }

  return (
    <div className="grid h-full min-h-0 grid-cols-[minmax(0,1fr)_minmax(340px,410px)] gap-3 p-3">
      <article className="panel ticks min-h-0 overflow-y-auto px-10 py-8">
        <div className="mx-auto max-w-[760px]">
          <Markdown>{lesson.understand.markdown}</Markdown>
        </div>
      </article>
      <aside className="panel flex min-h-0 flex-col overflow-hidden">
        <header className="shrink-0 border-b border-ink-600 px-5 py-3.5">
          <h3 className="font-display text-[18px] font-medium">{briefing ? 'Before you start' : 'Concept checks'}</h3>
          <p className="mt-0.5 text-[12.5px] leading-snug text-paper-dim">
            {briefing
              ? 'This is a boss challenge. No method is given, the parts are assessed independently, and hidden checks cover what the specification implies.'
              : 'Predict before you run. Answering these correctly opens the next stage; if you already know the material, you can go straight to them.'}
          </p>
        </header>
        <div className="flex min-h-0 flex-1 flex-col gap-2.5 overflow-y-auto p-3">
          {questions.map((question, index) => (
            <QuestionCard key={question.id} question={question} index={index} onAnswer={(value) => answer(question.id, value)} />
          ))}
          {briefing && (
            <ul className="flex flex-col gap-2 px-2 py-1 text-[13.5px] leading-snug text-paper-dim">
              {lesson.stages.filter((s) => s.kind === 'challenge').map((stage, index) => (
                <li key={stage.id} className="flex items-center gap-2.5">
                  <span className="flex h-5 w-5 items-center justify-center rounded-full border border-ink-500 font-mono text-[10.5px]">{index + 1}</span>
                  <span className="text-paper">{stage.label}</span>
                  <span className="text-paper-faint">{lesson.challenges[stage.id]?.title}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <footer className="shrink-0 border-t border-ink-600 p-3">
          {done ? (
            <div className="flex flex-col gap-2">
              <Button variant="primary" className="w-full" onClick={onNext}>Continue</Button>
              {lesson.fast_track.eligible && (
                <>
                  <Button className="w-full" onClick={() => void fastTrack()}>Fast-track to Master</Button>
                  <p className="text-center text-[11.5px] leading-snug text-paper-faint">
                    Every check right first time. You may skip Explore, Implement and Apply (no XP for them) and go
                    straight to the independent assessment. Nothing skips Master.
                  </p>
                </>
              )}
            </div>
          ) : briefing ? (
            <Button variant="primary" className="w-full" onClick={() => void acknowledge()}>I have read the brief</Button>
          ) : (
            <p className="text-center text-[12.5px] text-paper-faint">{questions.filter((q) => q.correct).length} of {questions.length} answered correctly</p>
          )}
        </footer>
      </aside>
    </div>
  )
}

// ------------------------------------------------------------------------------------ Explore

function ExplorePanel({ lesson, onLesson, onNext }: { lesson: LessonData; onLesson: (lesson: LessonData) => void; onNext: () => void }) {
  const pid = useGame((s) => s.state!.profile.id)
  const applyState = useGame((s) => s.applyState)
  const toast = useGame((s) => s.toast)
  const fail = useGame((s) => s.fail)
  const explore = lesson.explore!
  const [code, setCode] = useState(explore.code)
  const [execution, setExecution] = useState<Execution | null>(null)
  const [busy, setBusy] = useState(false)
  const sql = explore.language === 'sql'
  const [tab, setTab] = useState<'output' | 'variables' | 'plots' | 'result'>('output')
  const done = lesson.stages.find((s) => s.id === 'explore')?.done ?? false
  const widget = explore.widget ? WIDGETS[explore.widget] : null

  const run = useCallback(async (source?: string) => {
    if (busy) return
    setBusy(true)
    try {
      const response = await api.runExplore(pid, lesson.id, source ?? code)
      setExecution(response.execution)
      onLesson(response.lesson)
      applyState(response.state)
      for (const id of response.newly_detected) {
        const experiment = response.lesson.explore?.experiments.find((e) => e.id === id)
        if (experiment) toast('good', 'Experiment observed', experiment.prompt.replace(/`/g, ''))
      }
      const charts = response.execution.figures.length + (response.execution.plotly?.length ?? 0)
      setTab(sql ? (response.execution.error ? 'output' : 'result') : charts > 0 && !response.execution.stdout ? 'plots' : 'output')
    } catch (error) {
      fail(error)
    } finally {
      setBusy(false)
    }
  }, [busy, pid, lesson.id, code, sql, onLesson, applyState, toast, fail])

  const skip = async () => {
    try {
      const response = await api.skipExplore(pid, lesson.id)
      onLesson(response.lesson)
      applyState(response.state)
      onNext()
    } catch (error) {
      fail(error)
    }
  }

  return (
    <div className="grid h-full min-h-0 grid-cols-[minmax(380px,44%)_1fr] gap-3 p-3">
      <section className="panel ticks flex min-h-0 flex-col overflow-hidden">
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
          <Markdown compact>{explore.intro}</Markdown>
          {widget && (
            <div className="mt-4 rounded-md border border-ink-600 bg-ink-900/60 p-4">
              <div className="label mb-3 !text-[var(--accent)]">{widget.title}</div>
              <widget.component params={explore.widget_params} />
            </div>
          )}
          <div className="label mt-6 mb-2">Experiments</div>
          <ol className="flex flex-col gap-2">
            {explore.experiments.map((experiment, index) => (
              <li key={experiment.id} className={`rounded-md border px-4 py-3 transition-colors ${experiment.done ? 'border-verdigris/40 bg-verdigris/[0.05]' : 'border-ink-600'}`}>
                <div className="flex gap-3">
                  <span className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full font-mono text-[10.5px] ${experiment.done ? 'bg-verdigris text-ink-950' : 'border border-ink-500 text-paper-faint'}`}>{experiment.done ? '✓' : index + 1}</span>
                  <div className="min-w-0 text-[13.5px] leading-snug">
                    <p className="text-paper"><Inline>{experiment.prompt}</Inline></p>
                    {experiment.done && experiment.insight && <p className="mt-1.5 animate-fade text-paper-dim"><Inline>{experiment.insight}</Inline></p>}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        </div>
        <footer className="flex shrink-0 items-center gap-3 border-t border-ink-600 p-3">
          {done ? (
            <Button variant="primary" className="flex-1" onClick={onNext}>Continue to Implement</Button>
          ) : (
            <>
              <span className="flex-1 text-[12.5px] text-paper-faint">Experiments are detected when you run code that completes them.</span>
              <Button size="sm" variant="quiet" onClick={() => void skip()} title="Skipping pays no XP. Nothing can skip Master.">Skip, no XP</Button>
            </>
          )}
        </footer>
      </section>

      <section className="grid min-h-0 grid-rows-[minmax(0,1.2fr)_minmax(0,1fr)] gap-3">
        <div className="panel flex min-h-0 flex-col overflow-hidden">
          <div className="flex h-10 shrink-0 items-center gap-2 border-b border-ink-600 pr-2 pl-3">
            <span className="font-mono text-[12px] text-paper-dim">{sql ? 'playground.sql' : 'playground.py'}</span>
            <span className="font-mono text-[10.5px] text-paper-faint">not graded</span>
            <div className="ml-auto flex items-center gap-1.5">
              <Button size="sm" variant="quiet" onClick={() => setCode(explore.starter)}>Reset</Button>
              <Button size="sm" variant="primary" onClick={() => void run()} disabled={busy}>{busy ? <Spinner /> : null} Run <Kbd>⌘↵</Kbd></Button>
            </div>
          </div>
          <div className="min-h-0 flex-1">
            <CodeEditor path={`${lesson.id}.explore.${sql ? 'sql' : 'py'}`} language={explore.language} value={code} onChange={setCode} onRun={(source) => void run(source)} errorLine={execution?.error?.line ?? null} />
          </div>
        </div>
        <div className="panel flex min-h-0 flex-col overflow-hidden">
          <Tabs active={tab} onChange={setTab} tabs={[
            { id: 'output', label: 'Output', badge: execution?.error ? '!' : undefined, tone: 'bad' },
            ...(sql
              ? [{ id: 'result' as const, label: 'Result', badge: execution?.variables[0]?.shape?.[0] }]
              : [
                  { id: 'variables' as const, label: 'Variables', badge: execution?.variables.length || undefined },
                  { id: 'plots' as const, label: 'Plots', badge: (execution?.figures.length ?? 0) + (execution?.plotly?.length ?? 0) || undefined },
                ]),
          ]} />
          <div className="min-h-0 flex-1 overflow-y-auto">
            {tab === 'output' && <OutputView execution={execution} />}
            {tab === 'variables' && <VariablesView variables={execution?.variables ?? []} />}
            {tab === 'plots' && <PlotsView figures={execution?.figures ?? []} plotly={execution?.plotly ?? []} />}
            {tab === 'result' && <ResultView execution={execution} />}
          </div>
        </div>
      </section>
    </div>
  )
}

// ------------------------------------------------------------------------------------ Lesson

export function LessonView({ lessonId, onBack }: { lessonId: string; onBack: () => void }) {
  const pid = useGame((s) => s.state!.profile.id)
  const curriculum = useGame((s) => s.curriculum)
  const fail = useGame((s) => s.fail)
  const setFocus = useGame((s) => s.setFocus)
  const [lesson, setLesson] = useState<LessonData | null>(null)
  const [stageId, setStageId] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const data = await api.lesson(pid, lessonId)
      setLesson(data)
      return data
    } catch (error) {
      fail(error)
      onBack()
      return null
    }
  }, [pid, lessonId, fail, onBack])

  useEffect(() => {
    void load().then((data) => {
      if (!data) return
      const next = data.stages.find((s) => s.unlocked && !s.done) ?? data.stages[data.stages.length - 1]
      setStageId(next.id)
    })
  }, [load])

  const stage = useMemo(() => lesson?.stages.find((s) => s.id === stageId) ?? null, [lesson, stageId])
  useEffect(() => {
    setFocus(lessonId, stage?.challenge_id ?? null)
    return () => setFocus(null, null)
  }, [lessonId, stage?.challenge_id, setFocus])

  if (!lesson || !stage) {
    return <div className="flex h-full items-center justify-center"><Spinner label="Opening the ticket" /></div>
  }

  const index = lesson.stages.findIndex((s) => s.id === stage.id)
  const following = lesson.stages[index + 1]
  const mastered = lesson.stages.every((s) => s.done)
  const goNext = () => {
    if (following) setStageId(following.id)
    else onBack()
  }
  const updateChallenge = (challenge: ChallengeData) =>
    setLesson((current) => (current ? { ...current, challenges: { ...current.challenges, [challenge.stage]: challenge } } : current))

  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex shrink-0 items-center gap-4 border-b border-ink-600 bg-ink-900/80 px-4 py-2.5 backdrop-blur">
        <Button size="sm" variant="quiet" onClick={onBack}>← Work queue</Button>
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[12px] text-[var(--accent)]">{lesson.id}</span>
            <h1 className="truncate font-display text-[19px] leading-none font-medium">{lesson.title}</h1>
            {mastered && <Tag tone="good">Mastered</Tag>}
          </div>
          <div className="mt-1 text-[11.5px] text-paper-faint">{lesson.module_name} · from {castName(curriculum, lesson.npc)} · about {lesson.estimated_minutes} minutes</div>
        </div>
        <nav className="ml-auto flex items-center" aria-label="Lesson stages">
          {lesson.stages.map((item, i) => {
            const active = item.id === stage.id
            return (
              <div key={item.id} className="flex items-center">
                {i > 0 && <span className={`mx-1 h-px w-5 ${lesson.stages[i - 1].done ? 'bg-[var(--accent)]' : 'bg-ink-500'}`} />}
                <button
                  disabled={!item.unlocked}
                  onClick={() => setStageId(item.id)}
                  title={item.unlocked ? item.label : `${item.label}: complete the earlier stages first`}
                  className={`flex h-8 items-center gap-2 rounded-full border px-3 text-[12px] font-semibold transition-colors ${
                    active ? 'border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_14%,transparent)] text-paper'
                    : item.done ? 'border-ink-500 text-paper-dim hover:text-paper'
                    : item.unlocked ? 'border-ink-500 text-paper-dim hover:text-paper'
                    : 'cursor-not-allowed border-ink-600 text-paper-faint opacity-60'
                  }`}
                >
                  <span className={`flex h-[17px] w-[17px] items-center justify-center rounded-full font-mono text-[10px] ${item.done ? 'bg-[var(--accent)] text-ink-950' : 'border border-current'}`}>
                    {item.done ? '✓' : item.unlocked ? i + 1 : '·'}
                  </span>
                  {item.label}
                </button>
              </div>
            )
          })}
        </nav>
      </header>

      <div className="min-h-0 flex-1">
        {stage.kind === 'understand' && <UnderstandPanel lesson={lesson} onLesson={setLesson} onNext={goNext} onJump={setStageId} />}
        {stage.kind === 'explore' && lesson.explore && <ExplorePanel key={lesson.id} lesson={lesson} onLesson={setLesson} onNext={goNext} />}
        {stage.kind === 'challenge' && lesson.challenges[stage.id] && (
          <ChallengePanel
            key={lesson.challenges[stage.id].id}
            challenge={lesson.challenges[stage.id]}
            onChallenge={updateChallenge}
            onProgress={() => void load()}
            stageDone={stage.done}
            nextLabel={following ? `Continue to ${following.label}` : 'Close the ticket'}
            onNext={goNext}
          />
        )}
      </div>
    </div>
  )
}
