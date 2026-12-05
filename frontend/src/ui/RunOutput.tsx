import { useState } from 'react'
import type { Execution, PlotlyFigureJson, VariableInfo } from '../api'
import { Inline, Markdown } from './Markdown'
import { PlayerPlotly } from './Plot'

/** What went wrong, explained as a concept rather than a fix. */
export function ErrorTutor({ execution }: { execution: Execution }) {
  const { error, explanation } = execution
  if (!error) return null
  return (
    <div className="animate-rise overflow-hidden rounded-md border border-claret/50 bg-claret/[0.07]">
      <div className="flex items-baseline gap-3 border-b border-claret/30 px-4 py-2.5">
        <span className="font-mono text-[12px] font-semibold text-claret">{error.type}</span>
        <span className="font-display text-[16px] text-paper">{explanation?.title ?? error.message}</span>
        {error.line != null && <span className="ml-auto font-mono text-[11px] text-paper-faint">line {error.line}</span>}
      </div>
      {explanation && (
        <div className="grid gap-3 px-4 py-3 text-[13.5px] leading-relaxed">
          <div>
            <div className="label mb-0.5">What happened</div>
            <p className="text-paper"><Inline>{explanation.what}</Inline></p>
          </div>
          <div>
            <div className="label mb-0.5">The idea behind it</div>
            <p className="text-paper-dim"><Inline>{explanation.concept}</Inline></p>
          </div>
          <div className="rounded-[5px] border-l-2 border-brass bg-ink-900/70 px-3 py-2">
            <div className="label mb-0.5 !text-brass">Ask yourself</div>
            <p className="text-paper"><Inline>{explanation.ask}</Inline></p>
          </div>
        </div>
      )}
      {error.traceback && (
        <details className="border-t border-claret/30 px-4 py-2">
          <summary className="cursor-pointer text-[12px] text-paper-dim hover:text-paper">Python's own traceback</summary>
          <pre className="mt-2 overflow-x-auto font-mono text-[12px] leading-relaxed whitespace-pre text-paper-dim">{error.traceback}</pre>
        </details>
      )}
    </div>
  )
}

export function OutputView({ execution }: { execution: Execution | null }) {
  if (!execution) {
    return <p className="p-4 text-[13px] text-paper-faint">Nothing has run yet. <span className="kbd">Ctrl</span> <span className="kbd">Enter</span> runs your code as it stands.</p>
  }
  const empty = !execution.stdout && !execution.stderr && !execution.error
  return (
    <div className="flex flex-col gap-3 p-4">
      {execution.error && <ErrorTutor execution={execution} />}
      {execution.stdout && (
        <pre className="overflow-x-auto font-mono text-[13px] leading-relaxed whitespace-pre-wrap text-paper">{execution.stdout}</pre>
      )}
      {execution.stdout_truncated && <p className="text-[12px] text-amber">Output was truncated. Print less, or inspect values in the Variables tab.</p>}
      {execution.stderr && (
        <pre className="overflow-x-auto rounded-[5px] border border-amber/30 bg-amber/[0.06] p-3 font-mono text-[12px] leading-relaxed whitespace-pre-wrap text-amber">{execution.stderr}</pre>
      )}
      {empty && <p className="text-[13px] text-paper-faint">Ran without output. Use <code className="font-mono text-brass-bright">print()</code> to see values, or open the Variables tab.</p>}
      <p className="font-mono text-[10.5px] text-paper-faint">ran in {execution.duration_ms.toFixed(0)} ms · {execution.sandbox}</p>
    </div>
  )
}

function Frame({ variable, tall }: { variable: VariableInfo; tall?: boolean }) {
  const preview = variable.preview
  if (!preview) return null
  return (
    <div className={`mt-2 overflow-auto rounded-[5px] border border-ink-600 ${tall ? 'max-h-full' : 'max-h-[260px]'}`}>
      <table className="w-full border-collapse font-mono text-[11.5px]">
        <thead className="sticky top-0 bg-ink-700">
          <tr>
            <th className="border-b border-ink-500 px-2 py-1 text-left font-medium text-paper-faint" />
            {preview.columns.map((column, i) => (
              <th key={column} className="border-b border-ink-500 px-2 py-1 text-right font-semibold text-paper">
                {column}
                {preview.dtypes[i] && <span className="block text-[9.5px] font-normal text-paper-faint">{preview.dtypes[i]}</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {preview.rows.map((row, r) => (
            <tr key={r} className="odd:bg-ink-800 even:bg-ink-900/60">
              <td className="px-2 py-[3px] text-paper-faint">{preview.index[r]}</td>
              {row.map((cell, c) => (
                <td key={c} className="px-2 py-[3px] text-right text-paper-dim">{cell === null ? <span className="text-claret">NaN</span> : typeof cell === 'number' ? Number(cell.toPrecision(8)).toString() : String(cell)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {preview.total_rows > preview.rows.length && (
        <div className="bg-ink-700 px-2 py-1 font-mono text-[10.5px] text-paper-faint">showing {preview.rows.length} of {preview.total_rows.toLocaleString()} rows</div>
      )}
    </div>
  )
}

export function VariablesView({ variables }: { variables: VariableInfo[] }) {
  const [open, setOpen] = useState<string | null>(null)
  if (variables.length === 0) {
    return <p className="p-4 text-[13px] text-paper-faint">No variables yet. After a run, every name your code created is listed here with its type and value.</p>
  }
  return (
    <div className="p-2">
      <table className="w-full border-collapse text-[12.5px]">
        <thead>
          <tr className="label">
            <th className="px-2 py-1.5 text-left">Name</th>
            <th className="px-2 py-1.5 text-left">Type</th>
            <th className="px-2 py-1.5 text-left">Value</th>
          </tr>
        </thead>
        <tbody className="font-mono">
          {variables.map((variable) => {
            const expandable = variable.kind === 'dataframe'
            const size = variable.shape ? variable.shape.join(' x ') : variable.length != null ? `len ${variable.length}` : ''
            return (
              <tr key={variable.name} className="border-t border-ink-600 align-top">
                <td className="px-2 py-1.5 font-semibold text-paper">{variable.name}</td>
                <td className="px-2 py-1.5 whitespace-nowrap text-[var(--accent)]">
                  {variable.type}
                  {size && <span className="ml-1.5 text-paper-faint">{size}</span>}
                </td>
                <td className="px-2 py-1.5 text-paper-dim">
                  {expandable ? (
                    <>
                      <button className="text-left underline decoration-ink-500 underline-offset-2 hover:text-paper" onClick={() => setOpen(open === variable.name ? null : variable.name)}>
                        {variable.repr} {open === variable.name ? '(hide)' : '(view)'}
                      </button>
                      {open === variable.name && <Frame variable={variable} />}
                    </>
                  ) : (
                    <span className="break-all whitespace-pre-wrap">{variable.repr}</span>
                  )}
                  {variable.doc && <span className="mt-0.5 block font-sans text-[11.5px] text-paper-faint">{variable.doc}</span>}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

/** The rows a SQL query returned. */
export function ResultView({ execution }: { execution: Execution | null }) {
  const result = execution?.variables.find((v) => v.name === 'result')
  if (!execution) return <p className="p-4 text-[13px] text-paper-faint">Run your query to see the rows it returns.</p>
  if (!result) return <p className="p-4 text-[13px] text-paper-faint">The last statement returned no rows to show. End with a SELECT to see a result.</p>
  return (
    <div className="flex h-full min-h-0 flex-col p-3">
      <div className="font-mono text-[11.5px] text-paper-dim">{result.repr}</div>
      <div className="min-h-0 flex-1"><Frame variable={result} tall /></div>
    </div>
  )
}

export function PlotsView({ figures, plotly = [] }: { figures: string[]; plotly?: PlotlyFigureJson[] }) {
  if (figures.length === 0 && plotly.length === 0) {
    return <p className="p-4 text-[13px] text-paper-faint">No charts yet. Any matplotlib or Plotly figure your code creates appears here, in the house style.</p>
  }
  return (
    <div className="flex flex-col gap-3 p-4">
      {plotly.map((figure, index) => <PlayerPlotly key={`plotly-${index}`} figure={figure} />)}
      {figures.map((figure, index) => (
        <img key={index} src={`data:image/png;base64,${figure}`} alt={`Chart ${index + 1} produced by your code`} className="max-w-full self-start rounded-md border border-ink-600" />
      ))}
    </div>
  )
}

export function Tabs<T extends string>({ tabs, active, onChange }: { tabs: { id: T; label: string; badge?: string | number; tone?: 'good' | 'bad' | 'warn' }[]; active: T; onChange: (id: T) => void }) {
  const tones = { good: 'bg-verdigris/20 text-verdigris', bad: 'bg-claret/20 text-claret', warn: 'bg-amber/20 text-amber' }
  return (
    <div className="flex shrink-0 gap-0.5 border-b border-ink-600 px-2" role="tablist">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          role="tab"
          aria-selected={active === tab.id}
          onClick={() => onChange(tab.id)}
          className={`relative flex h-9 items-center gap-1.5 px-3 text-[12px] font-semibold tracking-wide transition-colors ${active === tab.id ? 'text-paper' : 'text-paper-faint hover:text-paper-dim'}`}
        >
          {tab.label}
          {tab.badge != null && tab.badge !== '' && (
            <span className={`rounded-[3px] px-1 font-mono text-[10px] ${tab.tone ? tones[tab.tone] : 'bg-ink-600 text-paper-dim'}`}>{tab.badge}</span>
          )}
          {active === tab.id && <span className="absolute inset-x-2 -bottom-px h-[2px] rounded-full bg-[var(--accent)]" />}
        </button>
      ))}
    </div>
  )
}


/** Markdown reports the player's code wrote (a research report), rendered as the reader will see them. */
export function ReportView({ documents }: { documents: { name: string; text: string; truncated: boolean }[] }) {
  if (documents.length === 0) {
    return <p className="p-4 text-[13px] text-paper-faint">No report yet. Code that writes a <code>.md</code> file shows it here.</p>
  }
  return (
    <div className="space-y-6 p-4">
      {documents.map((doc) => (
        <article key={doc.name} className="rounded-[6px] border border-ink-600 bg-ink-900/60 px-5 py-4">
          <div className="label mb-3">{doc.name}{doc.truncated ? ' (shortened)' : ''}</div>
          <Markdown>{doc.text}</Markdown>
        </article>
      ))}
    </div>
  )
}
