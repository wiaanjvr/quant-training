import { useMemo, useState } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'
import { Button } from '../kit'
import { Plot } from '../Plot'

/** Small, fast, seeded generator: the same seed always gives the same draws. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** Standard normal draws by Box-Muller, two per pair of uniforms. */
function normalSource(rand: () => number): () => number {
  let spare: number | null = null
  return () => {
    if (spare !== null) {
      const s = spare
      spare = null
      return s
    }
    const r = Math.sqrt(-2 * Math.log(1 - rand())) // 1 - U is in (0, 1], so the log is finite
    const angle = 2 * Math.PI * rand()
    spare = r * Math.sin(angle)
    return r * Math.cos(angle)
  }
}

export type ParentName = 'uniform' | 'exponential' | 't' | 'bernoulli'

interface Parent {
  label: string
  caption: string
  mean: number
  variance: number
  support: [number, number]
  /** Sample means fall on the lattice k / n, so bins must follow it. */
  lattice?: boolean
  /** Values are daily returns, shown in per cent. */
  percent?: boolean
  draw: (rand: () => number, normal: () => number) => number
}

const T_SCALE = 0.01

export const PARENTS: Record<ParentName, Parent> = {
  uniform: {
    label: 'Uniform',
    caption: 'Flat between 0 and 1: no skew and thin tails. Its mean is 0.5 and its variance 1/12.',
    mean: 0.5,
    variance: 1 / 12,
    support: [0, 1],
    draw: (rand) => rand(),
  },
  exponential: {
    label: 'Exponential (skewed)',
    caption: 'Skewed, with a long right tail, like the waiting time between trades. Mean 1, variance 1.',
    mean: 1,
    variance: 1,
    support: [0, Infinity],
    draw: (rand) => -Math.log(1 - rand()),
  },
  t: {
    label: 'Student t, 3 df',
    caption: 'Fat-tailed daily returns: a Student t with 3 degrees of freedom and a 1% scale. The variance is finite, so the theorem applies, but the heavy tails slow it down.',
    mean: 0,
    variance: 3 * T_SCALE * T_SCALE,
    support: [-Infinity, Infinity],
    percent: true,
    draw: (_rand, normal) => {
      const z = normal()
      const chi2 = normal() ** 2 + normal() ** 2 + normal() ** 2
      return (T_SCALE * z) / Math.sqrt(chi2 / 3)
    },
  },
  bernoulli: {
    label: 'Bernoulli, p = 0.05',
    caption: 'A bond defaults (1) or does not (0), with a 5% chance of default. The mean of n bonds is the default rate of the basket. Rare events converge slowest.',
    mean: 0.05,
    variance: 0.05 * 0.95,
    support: [0, 1],
    lattice: true,
    draw: (rand) => (rand() < 0.05 ? 1 : 0),
  },
}

const PARENT_NAMES = Object.keys(PARENTS) as ParentName[]
const SIZES = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200]
/** Caps the run at 10,000 means: the slowest parent (t, four normals a draw) then takes about 150 ms at n = 200. */
const MAX_EXTRA = 5_000

/** `count` sample means, each of `n` draws. A longer run extends a shorter one with the same seed. */
export function simulateMeans(parent: Parent, n: number, count: number, seed: number): Float64Array {
  const rand = mulberry32(seed)
  const normal = normalSource(rand)
  const means = new Float64Array(count)
  for (let i = 0; i < count; i++) {
    let sum = 0
    for (let j = 0; j < n; j++) sum += parent.draw(rand, normal)
    means[i] = sum / n
  }
  return means
}

interface Histogram { x: number[]; y: number[]; width: number[]; outside: number; range: [number, number] }

/** A density histogram over μ ± 4.5 standard errors, clipped to what a mean can reach. */
export function histogram(means: Float64Array, parent: Parent, n: number): Histogram {
  const se = Math.sqrt(parent.variance / n)
  const lo = Math.max(parent.mean - 4.5 * se, parent.support[0])
  const hi = Math.min(parent.mean + 4.5 * se, parent.support[1])
  const total = means.length
  if (parent.lattice) {
    const kLo = Math.max(0, Math.floor(lo * n))
    const kHi = Math.min(n, Math.ceil(hi * n))
    const merge = Math.max(1, Math.ceil((kHi - kLo + 1) / 40))
    const first = Math.floor(kLo / merge)
    const last = Math.floor(kHi / merge)
    const counts = new Array(last - first + 1).fill(0)
    let outside = 0
    for (const m of means) {
      const b = Math.floor(Math.round(m * n) / merge)
      if (b < first || b > last) outside++
      else counts[b - first]++
    }
    const width = merge / n
    return {
      x: counts.map((_, i) => ((first + i) * merge + (merge - 1) / 2) / n),
      y: counts.map((c) => c / (total * width)),
      width: counts.map(() => width * 0.9),
      outside,
      range: [(first * merge - 0.5) / n, ((last + 1) * merge - 0.5) / n],
    }
  }
  const bins = 48
  const width = (hi - lo) / bins
  const counts = new Array(bins).fill(0)
  let outside = 0
  for (const m of means) {
    const b = Math.floor((m - lo) / width)
    if (b < 0 || b >= bins) {
      if (m === hi) counts[bins - 1]++
      else outside++
    } else counts[b]++
  }
  return {
    x: counts.map((_, i) => lo + (i + 0.5) * width),
    y: counts.map((c) => c / (total * width)),
    width: counts.map(() => width * 0.94),
    outside,
    range: [lo, hi],
  }
}

function summarise(means: Float64Array, mu: number, se: number) {
  const count = means.length
  let sum = 0
  for (const m of means) sum += m
  const mean = sum / count
  let s2 = 0
  let s3 = 0
  let inside = 0
  for (const m of means) {
    const d = m - mean
    s2 += d * d
    s3 += d * d * d
    if (Math.abs(m - mu) <= 1.96 * se) inside++
  }
  const variance = s2 / (count - 1)
  const pop = s2 / count
  return { mean, sd: Math.sqrt(variance), skew: pop > 0 ? s3 / count / pop ** 1.5 : NaN, inside: inside / count }
}

const normalDensity = (x: number, mu: number, sd: number) => Math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI))

function parentShape(name: ParentName): { data: Data[]; layout: Partial<Layout> } {
  const fill = { type: 'scatter' as const, mode: 'lines' as const, fill: 'tozeroy' as const, fillcolor: 'rgba(201,164,92,0.18)', line: { color: '#C9A45C', width: 1.6 }, hoverinfo: 'skip' as const }
  if (name === 'uniform') return { data: [{ ...fill, x: [-0.3, 0, 0, 1, 1, 1.3], y: [0, 0, 1, 1, 0, 0] }], layout: { yaxis: { range: [0, 1.3] } } }
  if (name === 'exponential') {
    const xs = Array.from({ length: 121 }, (_, i) => (i * 5) / 120)
    return { data: [{ ...fill, x: [-0.4, 0, ...xs], y: [0, 0, ...xs.map((x) => Math.exp(-x))] }], layout: { yaxis: { range: [0, 1.1] } } }
  }
  if (name === 't') {
    const xs = Array.from({ length: 161 }, (_, i) => -0.08 + (i * 0.16) / 160)
    const density = (x: number) => 2 / (Math.PI * Math.sqrt(3) * (1 + (x / T_SCALE) ** 2 / 3) ** 2) / T_SCALE
    return { data: [{ ...fill, x: xs, y: xs.map(density) }], layout: { xaxis: { tickformat: '.0%', nticks: 5 } } }
  }
  return {
    data: [{ type: 'bar', x: [0, 1], y: [0.95, 0.05], width: [0.5, 0.5], marker: { color: '#C9A45C' }, hoverinfo: 'skip' }],
    layout: { xaxis: { range: [-0.6, 1.6], tickvals: [0, 1] }, yaxis: { range: [0, 1.05] } },
  }
}

const sizeIndex = (n: number) => SIZES.reduce((best, s, i) => (Math.abs(s - n) < Math.abs(SIZES[best] - n) ? i : best), 0)

/** Draw many samples, average each one, and watch the averages become normal. */
export function CltSampler({ params }: { params: Record<string, unknown> }) {
  const p = params ?? {}
  const offered = useMemo(() => {
    const listed = Array.isArray(p.parents) ? (p.parents as unknown[]).filter((x): x is ParentName => typeof x === 'string' && x in PARENTS) : []
    return listed.length > 0 ? listed : PARENT_NAMES
  }, [p.parents])
  const [name, setName] = useState<ParentName>(offered[0])
  const [sizeAt, setSizeAt] = useState(() => sizeIndex(typeof p.n === 'number' && p.n >= 1 ? p.n : 5))
  const [samples, setSamples] = useState(() => (typeof p.samples === 'number' ? Math.min(5000, Math.max(200, Math.round(p.samples / 100) * 100)) : 1000))
  const [seed, setSeed] = useState(() => (typeof p.seed === 'number' && Number.isFinite(p.seed) ? Math.floor(p.seed) : 1))
  const [extra, setExtra] = useState(0)

  const parent = PARENTS[name]
  const n = SIZES[sizeAt]
  const total = samples + extra
  const se = Math.sqrt(parent.variance / n)

  const means = useMemo(() => simulateMeans(parent, n, total, seed), [parent, n, total, seed])
  const hist = useMemo(() => histogram(means, parent, n), [means, parent, n])
  const stats = useMemo(() => summarise(means, parent.mean, se), [means, parent.mean, se])
  const shape = useMemo(() => parentShape(name), [name])

  const fmt = (v: number) => (parent.percent ? `${(v * 100).toFixed(3)}%` : String(Number(v.toPrecision(4))))

  const main = useMemo(() => {
    const [lo, hi] = hist.range
    const xs = Array.from({ length: 241 }, (_, i) => lo + ((hi - lo) * i) / 240)
    const data: Data[] = [
      {
        type: 'bar', x: hist.x, y: hist.y, width: hist.width, marker: { color: 'rgba(201,164,92,0.72)' },
        hovertemplate: parent.percent ? 'mean ≈ %{x:.3%}<br>density %{y:.3g}<extra></extra>' : 'mean ≈ %{x:.4g}<br>density %{y:.3g}<extra></extra>',
      },
      {
        type: 'scatter', mode: 'lines', x: xs, y: xs.map((x) => normalDensity(x, parent.mean, se)), line: { color: '#4FA89A', width: 2.2 },
        hovertemplate: 'normal density %{y:.3g}<extra></extra>',
      },
    ]
    const layout: Partial<Layout> = {
      hovermode: 'closest',
      margin: { l: 52, r: 14, t: 10, b: 40 },
      xaxis: { range: [lo, hi], tickformat: parent.percent ? '.1%' : undefined, title: { text: `Mean of each sample of n = ${n}` } },
      yaxis: { rangemode: 'tozero', title: { text: 'Density' } },
      shapes: [{ type: 'line', x0: parent.mean, x1: parent.mean, y0: 0, y1: 1, yref: 'paper', line: { color: '#6E7885', width: 1, dash: 'dot' } }],
    }
    return { data, layout }
  }, [hist, parent, se, n])

  const parentLayout: Partial<Layout> = {
    hovermode: false,
    margin: { l: 30, r: 8, t: 6, b: 22 },
    ...shape.layout,
    xaxis: { tickfont: { size: 10 }, ...(shape.layout.xaxis ?? {}) },
    yaxis: { tickfont: { size: 10 }, nticks: 3, ...(shape.layout.yaxis ?? {}) },
  }

  const redraw = () => {
    setSeed((s) => s + 1)
    setExtra(0)
  }

  return (
    <div>
      <div className="grid grid-cols-[minmax(0,1fr)_minmax(150px,190px)] gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label="Parent distribution">
            {offered.map((key) => (
              <button
                key={key}
                role="radio"
                aria-checked={key === name}
                onClick={() => { setName(key); setExtra(0) }}
                className={`rounded-[4px] border px-2.5 py-1 text-[12.5px] transition-colors ${key === name ? 'border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_12%,transparent)] text-paper' : 'border-ink-500 text-paper-dim hover:text-paper'}`}
              >
                {PARENTS[key].label}
              </button>
            ))}
          </div>
          <p className="mt-2 text-[12.5px] leading-snug text-paper-dim">{parent.caption}</p>
          <div className="mt-3 grid grid-cols-2 gap-4">
            <label className="block min-w-0">
              <span className="label">Sample size</span>
              <span className="ml-2 font-mono text-[13px] text-paper">n = {n}</span>
              <input type="range" min={0} max={SIZES.length - 1} step={1} value={sizeAt} onChange={(e) => setSizeAt(Number(e.target.value))} className="mt-1.5 w-full accent-[var(--accent)]" />
            </label>
            <label className="block min-w-0">
              <span className="label">Samples</span>
              <span className="ml-2 font-mono text-[13px] text-paper">{samples.toLocaleString('en-GB')}</span>
              <input type="range" min={200} max={5000} step={100} value={samples} onChange={(e) => setSamples(Number(e.target.value))} className="mt-1.5 w-full accent-[var(--accent)]" />
            </label>
          </div>
        </div>
        <div className="min-w-0">
          <div className="label">Parent distribution</div>
          <Plot height={112} data={shape.data} layout={parentLayout} />
        </div>
      </div>

      <Plot height={240} data={main.data} layout={main.layout} />
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-paper-faint">
        <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-[2px] bg-brass/70 align-[-1px]" />sample means</span>
        <span><span className="mr-1.5 inline-block h-[2px] w-3.5 bg-verdigris align-middle" />normal N(μ, σ²/n), the theorem's prediction</span>
        {hist.outside > 0 && <span className="text-amber">{hist.outside.toLocaleString('en-GB')} means fell outside the chart</span>}
      </div>

      <dl className="mt-3 grid grid-cols-5 gap-3 border-t border-ink-600 pt-3">
        {[
          ['Std error', fmt(se), 'theory, σ/√n'],
          ['Sd of means', fmt(stats.sd), 'observed'],
          ['Mean of means', fmt(stats.mean), `μ = ${fmt(parent.mean)}`],
          ['Skewness', Number.isFinite(stats.skew) ? stats.skew.toFixed(2) : 'undefined', 'normal: 0'],
          ['Within 1.96 SE', `${(stats.inside * 100).toFixed(1)}%`, 'normal: 95.0%'],
        ].map(([label, value, note]) => (
          <div key={label} className="min-w-0">
            <dt className="label">{label}</dt>
            <dd className="mt-0.5 font-mono text-[14px] text-paper">{value}</dd>
            <dd className="font-mono text-[11px] text-paper-faint">{note}</dd>
          </div>
        ))}
      </dl>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button size="sm" variant="primary" onClick={redraw}>Draw again</Button>
        <Button size="sm" onClick={() => setExtra((x) => x + 500)} disabled={extra >= MAX_EXTRA}>Add 500 more</Button>
        <span className="ml-auto font-mono text-[11.5px] text-paper-faint">seed {seed} · {total.toLocaleString('en-GB')} means of {n} draw{n === 1 ? '' : 's'}</span>
      </div>
    </div>
  )
}
