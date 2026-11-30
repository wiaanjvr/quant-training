import { useEffect, useState } from 'react'
import { api } from '../../api'
import { useGame } from '../../store'

/** Type a number and a format specification; real Python formats it. */
export function FormatLab({ params }: { params: Record<string, unknown> }) {
  const pid = useGame((s) => s.state!.profile.id)
  const presets = (params.specs as string[] | undefined) ?? [',.2f', '.1%', '+.2%', '>14,.2f']
  const [value, setValue] = useState(String(params.value ?? 1250000.5))
  const [spec, setSpec] = useState(presets[0])
  const [result, setResult] = useState<{ text: string; error: boolean } | null>(null)

  useEffect(() => {
    const number = Number(value)
    if (value.trim() === '' || !Number.isFinite(number)) {
      setResult({ text: 'Enter a number, using digits and a decimal point only.', error: true })
      return
    }
    let cancelled = false
    const timer = window.setTimeout(() => {
      const code = `print(repr(format(${JSON.stringify(number)}, ${JSON.stringify(spec)})))`
      api.runScratch(pid, code)
        .then(({ execution }) => {
          if (cancelled) return
          if (execution.error) setResult({ text: `${execution.error.type}: ${execution.error.message}`, error: true })
          else setResult({ text: execution.stdout.trim().slice(1, -1), error: false })
        })
        .catch(() => !cancelled && setResult({ text: 'The workstation did not answer.', error: true }))
    }, 250)
    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [value, spec, pid])

  return (
    <div>
      <div className="grid grid-cols-2 gap-4">
        <label className="block">
          <span className="label">Value</span>
          <input value={value} onChange={(e) => setValue(e.target.value)} spellCheck={false} className="mt-1.5 block h-9 w-full rounded-[5px] border border-ink-500 bg-ink-950 px-3 font-mono text-[13px] text-paper focus:border-[var(--accent)] focus:outline-none" />
        </label>
        <label className="block">
          <span className="label">Format specification</span>
          <input value={spec} onChange={(e) => setSpec(e.target.value)} spellCheck={false} className="mt-1.5 block h-9 w-full rounded-[5px] border border-ink-500 bg-ink-950 px-3 font-mono text-[13px] text-brass-bright focus:border-[var(--accent)] focus:outline-none" />
        </label>
      </div>
      <div className="mt-2.5 flex flex-wrap gap-1.5">
        {presets.map((preset) => (
          <button key={preset} onClick={() => setSpec(preset)} className={`rounded-[4px] border px-2 py-0.5 font-mono text-[12px] transition-colors ${preset === spec ? 'border-[var(--accent)] text-paper' : 'border-ink-500 text-paper-dim hover:text-paper'}`}>{preset}</button>
        ))}
      </div>
      <div className="mt-4 rounded-md border border-ink-600 bg-ink-950 px-4 py-3">
        <div className="font-mono text-[12.5px] text-paper-faint">f"{'{'}value:<span className="text-brass-bright">{spec}</span>{'}'}"</div>
        <div className={`mt-2 font-mono text-[20px] whitespace-pre ${result?.error ? 'text-[13px] text-claret' : 'text-paper'}`}>
          {result ? (result.error ? result.text : <span className="rounded-[3px] bg-[color-mix(in_srgb,var(--accent)_16%,transparent)] px-0.5 outline outline-1 outline-[color-mix(in_srgb,var(--accent)_40%,transparent)]">{result.text}</span>) : ' '}
        </div>
        {result && !result.error && <div className="mt-2 font-mono text-[11px] text-paper-faint">{result.text.length} characters wide · the shaded box shows any padding</div>}
      </div>
    </div>
  )
}
