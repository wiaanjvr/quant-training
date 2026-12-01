import { useState } from 'react'
import type { Question } from '../api'
import { Button } from './kit'
import { Inline } from './Markdown'

interface Reply { correct: boolean; tries: number; explain: string | null }

/** A concept check or interpretation question. Wrong answers get a nudge first, the explanation second. */
export function QuestionCard({ question, index, onAnswer }: { question: Question; index: number; onAnswer: (answer: unknown) => Promise<Reply> }) {
  const [choice, setChoice] = useState<number | null>(null)
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [reply, setReply] = useState<Reply | null>(null)
  const solved = question.correct
  const explain = question.explain ?? reply?.explain

  const submit = async () => {
    const answer = question.type === 'mcq' ? choice : text
    if (answer === null || answer === '' || busy) return
    setBusy(true)
    try {
      setReply(await onAnswer(answer))
    } finally {
      setBusy(false)
    }
  }

  const wrong = reply && !reply.correct && !solved
  return (
    <div className={`rounded-md border px-4 py-3.5 transition-colors ${solved ? 'border-verdigris/40 bg-verdigris/[0.05]' : wrong ? 'border-claret/40' : 'border-ink-600 bg-ink-800'}`}>
      <div className="flex gap-3">
        <span className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border font-mono text-[10.5px] ${solved ? 'border-verdigris bg-verdigris text-ink-950' : 'border-ink-500 text-paper-faint'}`}>
          {solved ? '✓' : index + 1}
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-[14px] leading-snug font-medium text-paper"><Inline>{question.prompt}</Inline></p>
          {question.code && (
            <pre className="mt-2 overflow-x-auto rounded-[5px] border border-ink-600 bg-ink-950 px-3 py-2 font-mono text-[12.5px] leading-relaxed text-paper">{question.code.trimEnd()}</pre>
          )}

          {question.type === 'mcq' && question.options && (
            <div className="mt-3 flex flex-col gap-1.5" role="radiogroup">
              {question.options.map((option, i) => {
                const isAnswer = solved && question.answer === i
                return (
                  <button
                    key={i}
                    role="radio"
                    aria-checked={choice === i}
                    disabled={solved}
                    onClick={() => { setChoice(i); setReply(null) }}
                    className={`flex items-start gap-2.5 rounded-[5px] border px-3 py-2 text-left text-[13.5px] leading-snug transition-colors ${
                      isAnswer ? 'border-verdigris/60 bg-verdigris/10 text-paper'
                      : choice === i && !solved ? 'border-[var(--accent)] bg-ink-700 text-paper'
                      : 'border-ink-600 text-paper-dim hover:border-ink-500 hover:text-paper disabled:hover:border-ink-600 disabled:hover:text-paper-dim'
                    }`}
                  >
                    <span className={`mt-[3px] h-3 w-3 shrink-0 rounded-full border ${isAnswer ? 'border-verdigris bg-verdigris' : choice === i && !solved ? 'border-[var(--accent)] bg-[var(--accent)]' : 'border-ink-500'}`} />
                    <span><Inline>{option}</Inline></span>
                  </button>
                )
              })}
            </div>
          )}

          {question.type === 'numeric' && !solved && (
            <input
              value={text}
              onChange={(event) => { setText(event.target.value); setReply(null) }}
              onKeyDown={(event) => { if (event.key === 'Enter') void submit() }}
              placeholder="A number"
              spellCheck={false}
              inputMode="decimal"
              aria-label="Your answer"
              className="mt-3 h-9 w-full rounded-[5px] border border-ink-500 bg-ink-950 px-3 font-mono text-[13px] text-paper placeholder:text-paper-faint focus:border-[var(--accent)] focus:outline-none"
            />
          )}
          {question.type === 'predict' && !solved && (
            <>
              <textarea
                value={text}
                onChange={(event) => { setText(event.target.value); setReply(null) }}
                onKeyDown={(event) => {
                  // Enter starts a new line, because output often has several; Ctrl/Cmd+Enter checks.
                  if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) {
                    event.preventDefault()
                    void submit()
                  }
                }}
                rows={Math.min(8, Math.max(2, text.split('\n').length + 1))}
                placeholder={'Exactly what Python prints.\nOne line of output per line.'}
                spellCheck={false}
                aria-label="What Python prints"
                className="mt-3 block w-full resize-y rounded-[5px] border border-ink-500 bg-ink-950 px-3 py-2 font-mono text-[13px] leading-relaxed text-paper placeholder:text-paper-faint focus:border-[var(--accent)] focus:outline-none"
              />
              <p className="mt-1 text-[11px] text-paper-faint">Enter for a new line · Ctrl or Cmd + Enter to check</p>
            </>
          )}
          {question.type !== 'mcq' && solved && (
            <pre className="mt-2 font-mono text-[13px] whitespace-pre-wrap text-verdigris">{String(question.answer).trimEnd()}</pre>
          )}

          {!solved && (
            <div className="mt-3 flex items-center gap-3">
              <Button size="sm" variant="primary" disabled={busy || (question.type === 'mcq' ? choice === null : !text.trim())} onClick={() => void submit()}>Check</Button>
              {wrong && (
                <span className="text-[12.5px] text-claret">
                  Not yet. {reply.explain ? 'Read the explanation, then answer again.' : 'Look again before the explanation is offered.'}
                </span>
              )}
            </div>
          )}
          {explain && (
            <p className={`mt-3 rounded-[5px] border-l-2 px-3 py-2 text-[13px] leading-relaxed ${solved ? 'border-verdigris bg-ink-900/60 text-paper-dim' : 'border-amber bg-amber/[0.06] text-paper-dim'}`}>
              <Inline>{explain}</Inline>
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
