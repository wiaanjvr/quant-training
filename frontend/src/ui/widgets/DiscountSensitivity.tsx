import { useMemo, useState } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'
import { Plot } from '../Plot'

export interface Valuation {
  cashFlows: number[]
  pvYears: number[]
  pvExplicit: number
  terminalValue: number
  pvTerminal: number
  total: number
  terminalShare: number
}

/**
 * Two-stage DCF with year-end cash flows. FCF_t = FCF_0 (1 + g)^t for t = 1..N, the terminal value at year N
 * is FCF_{N+1} / (r - g∞) with FCF_{N+1} = FCF_N (1 + g∞), and everything is discounted at r.
 * Returns null when r ≤ g∞, where the Gordon growth formula has no finite answer.
 */
export function valuation(fcf0: number, g: number, years: number, gInf: number, r: number): Valuation | null {
  // A tolerance, so that floating-point noise (0.025 - 0.01 vs 0.02 - 0.005) cannot pass r = g∞ as valid.
  if (!(r - gInf > 1e-9) || r <= -1) return null
  const cashFlows: number[] = []
  const pvYears: number[] = []
  let cf = fcf0
  for (let t = 1; t <= years; t++) {
    cf *= 1 + g
    cashFlows.push(cf)
    pvYears.push(cf / (1 + r) ** t)
  }
  const pvExplicit = pvYears.reduce((s, x) => s + x, 0)
  const terminalValue = (cf * (1 + gInf)) / (r - gInf)
  const pvTerminal = terminalValue / (1 + r) ** years
  const total = pvExplicit + pvTerminal
  return { cashFlows, pvYears, pvExplicit, terminalValue, pvTerminal, total, terminalShare: pvTerminal / total }
}

const finite = (v: unknown, fallback: number) => (typeof v === 'number' && Number.isFinite(v) ? v : fallback)
const pct = (v: number, digits = 1) => `${(v * 100).toFixed(digits)}%`
const amount = (v: number) => v.toLocaleString('en-GB', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

/** Value a growing stream of cash flows, and see how hard the answer leans on r and g∞. */
export function DiscountSensitivity({ params }: { params: Record<string, unknown> }) {
  const p = params ?? {}
  const currency = typeof p.currency === 'string' && p.currency.trim() ? p.currency.trim().toUpperCase() : 'GBP'
  const units = typeof p.units === 'string' ? p.units : 'm'
  const startFcf = Math.max(1, finite(p.cash_flow, 100))
  const fcfMax = Math.max(500, Math.ceil((startFcf * 2) / 50) * 50)

  const [fcf, setFcf] = useState(startFcf)
  const [g, setG] = useState(() => finite(p.growth, 0.05))
  const [years, setYears] = useState(() => Math.round(Math.min(30, Math.max(1, finite(p.years, 5)))))
  const [gInf, setGInf] = useState(() => finite(p.terminal_growth, 0.02))
  const [r, setR] = useState(() => finite(p.rate, 0.08))

  const money = (v: number) => `${currency} ${amount(v)}${units}`
  const result = valuation(fcf, g, years, gInf, r)
  const rTop = Math.max(0.15, r)

  const curve = useMemo(() => {
    // Dense near g∞, where the value runs away.
    const rLo = Math.min(gInf + 0.005, r > gInf ? r : Infinity)
    const xs: number[] = []
    const ys: number[] = []
    for (let i = 0; i <= 200; i++) {
      const rate = rLo + (rTop - rLo) * (i / 200) ** 2
      const v = valuation(fcf, g, years, gInf, rate)
      if (v) {
        xs.push(rate)
        ys.push(v.total)
      }
    }
    return { xs, ys }
  }, [fcf, g, years, gInf, r, rTop])

  const curveData: Data[] = [
    { type: 'scatter', mode: 'lines', x: curve.xs, y: curve.ys, line: { color: '#C9A45C', width: 2.2 }, hovertemplate: `r = %{x:.2%}<br>value %{y:,.1f}<extra>${currency} ${units}</extra>` },
  ]
  if (result) {
    curveData.push({ type: 'scatter', mode: 'markers', x: [r], y: [result.total], marker: { size: 11, color: '#E6C680', line: { color: '#0B0E13', width: 2 } }, hoverinfo: 'skip' })
  }
  const curveLayout: Partial<Layout> = {
    hovermode: 'closest',
    margin: { l: 64, r: 14, t: 10, b: 40 },
    xaxis: { range: [gInf - 0.004, rTop + 0.004], tickformat: '.0%', title: { text: 'Discount rate r' } },
    yaxis: { rangemode: 'tozero', tickformat: ',.0f' },
    shapes: [{ type: 'line', x0: gInf, x1: gInf, y0: 0, y1: 1, yref: 'paper', line: { color: '#C4574E', width: 1.2, dash: 'dot' } }],
    annotations: [{ x: gInf, y: 1, yref: 'paper', text: 'r = g∞', showarrow: false, xanchor: 'left', yanchor: 'top', xshift: 4, font: { color: '#C4574E', size: 11, family: 'JetBrains Mono Variable, monospace' } }],
  }

  const bridge = useMemo(() => {
    if (!result) return null
    const labels = [...result.pvYears.map((_, i) => `Y${i + 1}`), 'Terminal', 'Total']
    const bases: number[] = []
    let running = 0
    for (const pv of result.pvYears) {
      bases.push(running)
      running += pv
    }
    bases.push(result.pvExplicit, 0)
    const heights = [...result.pvYears, result.pvTerminal, result.total]
    const colours = [...result.pvYears.map(() => '#4FA89A'), '#C9A45C', '#A5ADB8']
    const data: Data[] = [{
      type: 'bar', x: labels, y: heights, base: bases, marker: { color: colours }, width: 0.7,
      hovertemplate: `%{x}: %{y:,.1f}<extra>${currency} ${units}, present value</extra>`,
    }]
    const layout: Partial<Layout> = {
      hovermode: 'closest',
      margin: { l: 64, r: 14, t: 24, b: 30 },
      xaxis: { type: 'category', tickfont: { size: result.pvYears.length > 10 ? 9 : 11 } },
      yaxis: { rangemode: 'tozero', tickformat: ',.0f' },
      annotations: [{
        x: 'Terminal', y: result.total, text: `${pct(result.terminalShare)} of value`, showarrow: false, yanchor: 'bottom', yshift: 2,
        font: { color: '#E6C680', size: 11.5, family: 'JetBrains Mono Variable, monospace' },
      }],
    }
    return { data, layout }
  }, [result, currency, units])

  const bp = (x: number) => Number(x.toFixed(6))
  const rows = [bp(r - 0.01), r, bp(r + 0.01)]
  const cols = [bp(gInf - 0.005), gInf, bp(gInf + 0.005)]

  const sliders: { label: string; display: string; value: number; set: (v: number) => void; min: number; max: number; step: number; span: string }[] = [
    { label: 'Cash flow, year 0', display: `${currency} ${fcf.toLocaleString('en-GB', { maximumFractionDigits: 1 })}${units}`, value: fcf, set: setFcf, min: 10, max: fcfMax, step: 5, span: '' },
    { label: 'Explicit years', display: `N = ${years}`, value: years, set: (v) => setYears(Math.round(v)), min: 1, max: Math.max(15, years), step: 1, span: '' },
    { label: 'Growth to year N', display: `g = ${pct(g, 2)}`, value: g, set: setG, min: -0.1, max: 0.25, step: 0.0025, span: '' },
    { label: 'Terminal growth', display: `g∞ = ${pct(gInf, 2)}`, value: gInf, set: setGInf, min: -0.02, max: 0.05, step: 0.001, span: '' },
    { label: 'Discount rate', display: `r = ${pct(r, 2)}`, value: r, set: setR, min: 0.01, max: rTop, step: 0.001, span: 'col-span-2' },
  ]

  return (
    <div>
      <div className="grid grid-cols-2 gap-x-5 gap-y-3">
        {sliders.map((s) => (
          <label key={s.label} className={`block min-w-0 ${s.span}`}>
            <span className="label">{s.label}</span>
            <span className={`ml-2 font-mono text-[13px] ${s.label === 'Discount rate' && !result ? 'text-claret' : 'text-paper'}`}>{s.display}</span>
            <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={(e) => s.set(Number(e.target.value))} className="mt-1.5 w-full accent-[var(--accent)]" />
          </label>
        ))}
      </div>
      <p className="mt-2 font-mono text-[11px] leading-relaxed text-paper-faint">
        FCF₁ = FCF₀(1 + g), …, FCF_N. TV at year N = FCF_N(1 + g∞) / (r − g∞). All cash flows at year ends, discounted at r.
      </p>

      <div className="label mt-3">Total value against the discount rate, {currency} {units}</div>
      <Plot height={200} data={curveData} layout={curveLayout} />

      {result && bridge ? (
        <>
          <div className="label mt-2">Where the value comes from: present values, {currency} {units}</div>
          <Plot height={190} data={bridge.data} layout={bridge.layout} />
          <div className="flex flex-wrap gap-x-4 text-[12px] text-paper-faint">
            <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-[2px] bg-verdigris align-[-1px]" />explicit years</span>
            <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-[2px] bg-brass align-[-1px]" />terminal value</span>
            <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-[2px] bg-paper-dim align-[-1px]" />total</span>
          </div>
          <dl className="mt-3 grid grid-cols-4 gap-3 border-t border-ink-600 pt-3">
            {[
              ['PV, explicit years', money(result.pvExplicit)],
              [`TV at year ${years}`, money(result.terminalValue)],
              ['PV of TV', money(result.pvTerminal)],
              ['Total value', money(result.total)],
            ].map(([label, value]) => (
              <div key={label} className="min-w-0">
                <dt className="label">{label}</dt>
                <dd className={`mt-0.5 font-mono text-[14px] ${label === 'Total value' ? 'text-brass-bright' : 'text-paper'}`}>{value}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-1.5 text-[12.5px] text-paper-dim">
            The terminal value is <span className="font-mono text-brass-bright">{pct(result.terminalShare)}</span> of the total: most of the answer rests on what happens after year {years}.
          </p>
        </>
      ) : (
        <div className="mt-3 rounded-md border border-claret/50 bg-claret/[0.07] px-4 py-3 text-[13px] leading-snug text-paper">
          <span className="font-semibold text-claret">No value.</span> The discount rate ({pct(r, 2)}) must be above terminal growth ({pct(gInf, 2)}).
          At r ≤ g∞ the cash flows grow at least as fast as they are discounted, the sum never converges, and the Gordon growth formula divides by zero or a negative number.
        </div>
      )}

      <div className="label mt-4 mb-1.5">Total value, {currency} {units}: discount rate against terminal growth</div>
      <table className="w-full border-collapse font-mono text-[12.5px]">
        <thead>
          <tr>
            <th className="py-1 pr-2 text-left text-[10.5px] font-semibold tracking-[0.1em] text-paper-faint">r \ g∞</th>
            {cols.map((c, j) => (
              <th key={j} className={`py-1 text-right font-normal ${j === 1 ? 'text-paper' : 'text-paper-dim'}`}>{pct(c, 2)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((rate, i) => (
            <tr key={i} className="border-t border-ink-600">
              <td className={`py-1.5 pr-2 ${i === 1 ? 'text-paper' : 'text-paper-dim'}`}>{pct(rate, 2)}</td>
              {cols.map((growth, j) => {
                const cell = valuation(fcf, g, years, growth, rate)
                const centre = i === 1 && j === 1
                const change = cell && result ? cell.total / result.total - 1 : null
                return (
                  <td key={j} className={`py-1.5 pl-2 text-right ${centre ? 'bg-[color-mix(in_srgb,var(--accent)_10%,transparent)] outline outline-1 outline-[color-mix(in_srgb,var(--accent)_45%,transparent)]' : ''}`}>
                    {cell ? (
                      <>
                        <span className={centre ? 'text-brass-bright' : 'text-paper'}>{amount(cell.total)}</span>
                        {change !== null && !centre && <span className={`ml-1.5 text-[11px] ${change >= 0 ? 'text-verdigris' : 'text-claret'}`}>{change >= 0 ? '+' : ''}{pct(change, 0)}</span>}
                      </>
                    ) : (
                      <span className="text-paper-faint" title="r ≤ g∞: no finite value">n/a</span>
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
