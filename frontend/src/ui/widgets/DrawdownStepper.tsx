import { useEffect, useMemo, useState } from 'react'
import { Button } from '../kit'
import { Plot } from '../Plot'

/** Walk a loop one iteration at a time and watch the accumulators change. */
export function DrawdownStepper({ params }: { params: Record<string, unknown> }) {
  const prices = useMemo(() => (params.prices as number[] | undefined) ?? [100, 104, 112, 108, 96, 91, 99, 107, 118, 111, 103, 109], [params.prices])
  const label = String(params.label ?? 'Price path')
  const [step, setStep] = useState(0)
  const [playing, setPlaying] = useState(false)

  const states = useMemo(() => {
    let peak = -Infinity
    let worst = 0
    return prices.map((price) => {
      const newPeak = price > peak
      if (newPeak) peak = price
      const drawdown = price / peak - 1
      const newWorst = drawdown < worst
      if (newWorst) worst = drawdown
      return { price, peak, drawdown, worst, newPeak, newWorst }
    })
  }, [prices])

  useEffect(() => {
    if (!playing) return
    if (step >= prices.length - 1) {
      setPlaying(false)
      return
    }
    const timer = window.setTimeout(() => setStep((s) => s + 1), 750)
    return () => window.clearTimeout(timer)
  }, [playing, step, prices.length])

  const now = states[step]
  const xs = prices.map((_, i) => i)
  const pct = (value: number) => `${(value * 100).toFixed(1)}%`

  return (
    <div>
      <div className="label mb-1">{label}</div>
      <Plot
        height={210}
        data={[
          { x: xs, y: prices, type: 'scatter', mode: 'lines', line: { color: '#33404F', width: 1.5 }, hoverinfo: 'skip' },
          { x: xs.slice(0, step + 1), y: states.slice(0, step + 1).map((s) => s.peak), type: 'scatter', mode: 'lines', line: { color: '#4FA89A', width: 1.5, shape: 'hv', dash: 'dot' }, hovertemplate: 'peak %{y}<extra></extra>' },
          { x: xs.slice(0, step + 1), y: prices.slice(0, step + 1), type: 'scatter', mode: 'lines+markers', line: { color: '#C9A45C', width: 2.2 }, marker: { size: 5 }, hovertemplate: 'price %{y}<extra></extra>' },
          { x: [step], y: [now.price], type: 'scatter', mode: 'markers', marker: { size: 12, color: '#E6C680', line: { color: '#0B0E13', width: 2 } }, hoverinfo: 'skip' },
        ]}
        layout={{ xaxis: { title: { text: 'Loop iteration (i)' }, dtick: 1 }, margin: { l: 44, r: 12, t: 8, b: 38 } }}
      />
      <div className="mt-1 grid grid-cols-[1fr_auto] gap-4">
        <pre className="overflow-x-auto rounded-[5px] border border-ink-600 bg-ink-950 px-3 py-2 font-mono text-[12px] leading-[1.7] text-paper-dim">
          <span className="text-paper-faint">{'for price in prices:        # i = '}{step}{', price = '}{now.price}{'\n'}</span>
          <span className={now.newPeak ? 'text-verdigris' : ''}>{'    if price > peak:\n        peak = price'}{now.newPeak ? '         # new high' : ''}{'\n'}</span>
          <span>{'    drawdown = price / peak - 1\n'}</span>
          <span className={now.newWorst ? 'text-claret' : ''}>{'    if drawdown < worst:\n        worst = drawdown'}{now.newWorst ? '     # new low' : ''}</span>
        </pre>
        <dl className="grid w-[200px] grid-cols-2 content-start gap-x-3 gap-y-2 font-mono text-[13px]">
          <dt className="label self-center">peak</dt><dd className={`text-right ${now.newPeak ? 'text-verdigris' : 'text-paper'}`}>{now.peak}</dd>
          <dt className="label self-center">drawdown</dt><dd className="text-right text-paper">{pct(now.drawdown)}</dd>
          <dt className="label self-center">worst</dt><dd className={`text-right ${now.newWorst ? 'text-claret' : 'text-paper'}`}>{pct(now.worst)}</dd>
        </dl>
      </div>
      <div className="mt-3 flex items-center gap-2">
        <Button size="sm" onClick={() => { setPlaying(false); setStep(Math.max(0, step - 1)) }} disabled={step === 0}>Back</Button>
        <Button size="sm" variant="primary" onClick={() => { setPlaying(false); setStep(Math.min(prices.length - 1, step + 1)) }} disabled={step === prices.length - 1}>Step</Button>
        <Button size="sm" onClick={() => { if (step >= prices.length - 1) setStep(0); setPlaying(!playing) }}>{playing ? 'Pause' : 'Play'}</Button>
        <Button size="sm" variant="quiet" onClick={() => { setPlaying(false); setStep(0) }}>Restart</Button>
        <span className="ml-auto font-mono text-[11.5px] text-paper-faint">iteration {step + 1} of {prices.length}</span>
      </div>
    </div>
  )
}
