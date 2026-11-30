import { useState } from 'react'
import { PLOT_COLOURS } from '../Plot'

/** Change any position's value: every weight moves, and they always sum to one. */
export function WeightsBar({ params }: { params: Record<string, unknown> }) {
  const initial = (params.holdings as Record<string, number> | undefined) ?? { HLX: 420000, ORB: 310000, VEX: 150000 }
  const [holdings, setHoldings] = useState(initial)
  const tickers = Object.keys(holdings)
  const total = tickers.reduce((sum, t) => sum + holdings[t], 0)
  const ceiling = Math.max(...Object.values(initial)) * 2
  const largest = tickers.reduce((a, b) => (holdings[a] >= holdings[b] ? a : b))

  return (
    <div>
      <div className="flex h-7 overflow-hidden rounded-[5px] border border-ink-600" role="img" aria-label="Portfolio weights">
        {tickers.map((ticker, i) => {
          const weight = total > 0 ? holdings[ticker] / total : 0
          return (
            <div key={ticker} title={`${ticker} ${(weight * 100).toFixed(1)}%`} className="flex items-center justify-center overflow-hidden font-mono text-[10.5px] font-semibold text-ink-950 transition-[width] duration-300" style={{ width: `${weight * 100}%`, background: PLOT_COLOURS[i % PLOT_COLOURS.length] }}>
              {weight > 0.07 ? ticker : ''}
            </div>
          )
        })}
      </div>
      <table className="mt-3 w-full border-collapse text-[13px]">
        <thead>
          <tr className="label">
            <th className="py-1 text-left">Position</th>
            <th className="py-1 text-left">Market value</th>
            <th className="py-1 text-right">Value</th>
            <th className="py-1 text-right">Weight</th>
          </tr>
        </thead>
        <tbody className="font-mono">
          {tickers.map((ticker, i) => {
            const weight = total > 0 ? holdings[ticker] / total : 0
            return (
              <tr key={ticker} className="border-t border-ink-600">
                <td className="py-1.5 font-semibold" style={{ color: PLOT_COLOURS[i % PLOT_COLOURS.length] }}>{ticker}</td>
                <td className="w-[46%] py-1.5 pr-4">
                  <input type="range" aria-label={`${ticker} market value`} min={0} max={ceiling} step={ceiling / 200} value={holdings[ticker]} onChange={(e) => setHoldings({ ...holdings, [ticker]: Number(e.target.value) })} className="w-full accent-[var(--accent)]" />
                </td>
                <td className="py-1.5 text-right text-paper-dim">{holdings[ticker].toLocaleString('en-GB', { maximumFractionDigits: 0 })}</td>
                <td className={`py-1.5 text-right ${ticker === largest ? 'text-paper' : 'text-paper-dim'}`}>{weight.toFixed(4)}</td>
              </tr>
            )
          })}
          <tr className="border-t border-brass-deep">
            <td className="py-1.5 text-paper-faint">Total</td>
            <td />
            <td className="py-1.5 text-right text-paper">{total.toLocaleString('en-GB', { maximumFractionDigits: 0 })}</td>
            <td className="py-1.5 text-right text-paper">{total > 0 ? '1.0000' : 'undefined'}</td>
          </tr>
        </tbody>
      </table>
      <p className="mt-2 text-[12.5px] text-paper-dim">
        Largest position: <span className="font-mono text-paper">{largest}</span> at <span className="font-mono text-paper">{total > 0 ? ((holdings[largest] / total) * 100).toFixed(1) : '0.0'}%</span>.
        Nothing was bought or sold in the other positions, yet their weights changed. A weight is a share of the whole.
      </p>
    </div>
  )
}
