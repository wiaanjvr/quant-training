import { useMemo, useState } from 'react'
import { Plot } from '../Plot'

const FREQUENCIES = [
  { label: 'Annually', n: 1 }, { label: 'Quarterly', n: 4 }, { label: 'Monthly', n: 12 }, { label: 'Daily', n: 365 },
]
const money = (value: number) => value.toLocaleString('en-GB', { maximumFractionDigits: 0 })

/** Growth on growth: the curve bends, and the bend is where the money is. */
export function CompoundGrowth({ params }: { params: Record<string, unknown> }) {
  const start = Number(params.start ?? 1_000_000)
  const [rate, setRate] = useState(Number(params.rate ?? 0.08))
  const [years, setYears] = useState(Number(params.years ?? 20))
  const [frequency, setFrequency] = useState(1)

  const series = useMemo(() => {
    const xs: number[] = []
    const compound: number[] = []
    const simple: number[] = []
    for (let year = 0; year <= years; year++) {
      xs.push(year)
      compound.push(start * (1 + rate / frequency) ** (frequency * year))
      simple.push(start * (1 + rate * year))
    }
    return { xs, compound, simple }
  }, [start, rate, years, frequency])

  const final = series.compound[series.compound.length - 1]
  const linear = series.simple[series.simple.length - 1]
  const doubling = rate > 0 ? Math.log(2) / (frequency * Math.log(1 + rate / frequency)) : Infinity

  return (
    <div>
      <div className="grid grid-cols-3 gap-4">
        <label className="block">
          <span className="label">Annual rate</span>
          <span className="ml-2 font-mono text-[13px] text-paper">{(rate * 100).toFixed(1)}%</span>
          <input type="range" min={0} max={0.15} step={0.005} value={rate} onChange={(e) => setRate(Number(e.target.value))} className="mt-1.5 w-full accent-[var(--accent)]" />
        </label>
        <label className="block">
          <span className="label">Horizon</span>
          <span className="ml-2 font-mono text-[13px] text-paper">{years} years</span>
          <input type="range" min={1} max={40} step={1} value={years} onChange={(e) => setYears(Number(e.target.value))} className="mt-1.5 w-full accent-[var(--accent)]" />
        </label>
        <label className="block">
          <span className="label">Compounded</span>
          <select value={frequency} onChange={(e) => setFrequency(Number(e.target.value))} className="mt-1.5 block h-8 w-full rounded-[5px] border border-ink-500 bg-ink-900 px-2 text-[13px] text-paper">
            {FREQUENCIES.map((f) => <option key={f.n} value={f.n}>{f.label}</option>)}
          </select>
        </label>
      </div>
      <Plot
        height={230}
        data={[
          { x: series.xs, y: series.simple, type: 'scatter', mode: 'lines', name: 'No compounding', line: { color: '#6E7885', width: 1.5, dash: 'dot' }, hovertemplate: '%{y:,.0f}<extra>no compounding</extra>' },
          { x: series.xs, y: series.compound, type: 'scatter', mode: 'lines', name: 'Compounded', line: { color: '#C9A45C', width: 2.4 }, fill: 'tonexty', fillcolor: 'rgba(201,164,92,0.12)', hovertemplate: '%{y:,.0f}<extra>compounded</extra>' },
        ]}
        layout={{ xaxis: { title: { text: 'Years' } }, yaxis: { tickformat: '.3s' } }}
      />
      <dl className="mt-2 grid grid-cols-4 gap-3 border-t border-ink-600 pt-3">
        {[
          ['Final value', money(final)],
          ['Growth multiple', `${(final / start).toFixed(2)}x`],
          ['Growth on growth', money(final - linear)],
          ['Doubles every', Number.isFinite(doubling) ? `${doubling.toFixed(1)} years` : 'never'],
        ].map(([label, value]) => (
          <div key={label}>
            <dt className="label">{label}</dt>
            <dd className="mt-0.5 font-mono text-[15px] text-paper">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
