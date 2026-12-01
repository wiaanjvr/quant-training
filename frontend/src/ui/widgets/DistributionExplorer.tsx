import { useMemo, useState } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'
import { Plot } from '../Plot'

// ------------------------------------------------------------------ special functions

const LANCZOS = [
  676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059,
  12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7,
]

/** log Γ(x) by the Lanczos approximation (g = 7), accurate to about 1e-15. */
export function lgamma(x: number): number {
  if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x)
  const z = x - 1
  let a = 0.99999999999980993
  const t = z + 7.5
  for (let i = 0; i < 8; i++) a += LANCZOS[i] / (z + i + 1)
  return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(t) - t + Math.log(a)
}

export const normPdf = (z: number) => Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI)

/** Standard normal cdf (Hart, as given by West 2005), accurate to double precision. */
export function normCdf(z: number): number {
  const x = Math.abs(z)
  let c = 0
  if (x <= 37) {
    const e = Math.exp(-0.5 * x * x)
    if (x < 7.07106781186547) {
      let b = 3.52624965998911e-2 * x + 0.700383064443688
      b = b * x + 6.37396220353165
      b = b * x + 33.912866078383
      b = b * x + 112.079291497871
      b = b * x + 221.213596169931
      b = b * x + 220.206867912376
      c = e * b
      b = 8.83883476483184e-2 * x + 1.75566716318264
      b = b * x + 16.064177579207
      b = b * x + 86.7807322029461
      b = b * x + 296.564248779674
      b = b * x + 637.333633378831
      b = b * x + 793.826512519948
      b = b * x + 440.413735824752
      c /= b
    } else {
      let b = x + 0.65
      b = x + 4 / b
      b = x + 3 / b
      b = x + 2 / b
      b = x + 1 / b
      c = e / b / 2.506628274631
    }
  }
  return z > 0 ? 1 - c : c
}

/** Continued fraction for the incomplete beta function (modified Lentz). */
function betaContinuedFraction(a: number, b: number, x: number): number {
  const tiny = 1e-300
  const qab = a + b
  const qap = a + 1
  const qam = a - 1
  let c = 1
  let d = 1 - (qab * x) / qap
  if (Math.abs(d) < tiny) d = tiny
  d = 1 / d
  let h = d
  for (let m = 1; m <= 400; m++) {
    const m2 = 2 * m
    let aa = (m * (b - m) * x) / ((qam + m2) * (a + m2))
    d = 1 + aa * d
    if (Math.abs(d) < tiny) d = tiny
    c = 1 + aa / c
    if (Math.abs(c) < tiny) c = tiny
    d = 1 / d
    h *= d * c
    aa = (-(a + m) * (qab + m) * x) / ((a + m2) * (qap + m2))
    d = 1 + aa * d
    if (Math.abs(d) < tiny) d = tiny
    c = 1 + aa / c
    if (Math.abs(c) < tiny) c = tiny
    d = 1 / d
    const delta = d * c
    h *= delta
    if (Math.abs(delta - 1) < 1e-15) break
  }
  return h
}

/** Regularised incomplete beta I_x(a, b). */
export function betaInc(a: number, b: number, x: number): number {
  if (x <= 0) return 0
  if (x >= 1) return 1
  const front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x))
  if (x < (a + 1) / (a + b + 2)) return (front * betaContinuedFraction(a, b, x)) / a
  return 1 - (front * betaContinuedFraction(b, a, 1 - x)) / b
}

/** Student t with ν degrees of freedom, standardised (location 0, scale 1). */
export function tPdf(z: number, nu: number): number {
  return Math.exp(lgamma((nu + 1) / 2) - lgamma(nu / 2) - 0.5 * Math.log(nu * Math.PI) - ((nu + 1) / 2) * Math.log1p((z * z) / nu))
}
export function tCdf(z: number, nu: number): number {
  const tail = 0.5 * betaInc(nu / 2, 0.5, nu / (nu + z * z))
  return z > 0 ? 1 - tail : tail
}

/** Inverse of an increasing cdf by bisection. */
function quantile(cdf: (x: number) => number, p: number, lo: number, hi: number): number {
  for (let i = 0; i < 200; i++) {
    const mid = (lo + hi) / 2
    if (cdf(mid) < p) lo = mid
    else hi = mid
  }
  return (lo + hi) / 2
}

const logChoose = (n: number, k: number) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1)

// ------------------------------------------------------------------ distributions

export type DistName = 'normal' | 't' | 'lognormal' | 'uniform' | 'binomial' | 'poisson'
type Values = Record<string, number>
/** NaN means undefined; Infinity means infinite. */
export interface Moments { mean: number; variance: number; skew: number; kurt: number }

interface ParamSpec {
  key: string
  label: string
  symbol: string
  min: number
  max: number
  step: number
  value: number
  percent?: boolean
}

interface Dist {
  label: string
  discrete: boolean
  /** Continuous and centred near zero: shown as daily returns, in per cent. */
  returns: boolean
  caption: string
  params: ParamSpec[]
  threshold: number
  pdf: (x: number, p: Values) => number
  cdf: (x: number, p: Values) => number
  moments: (p: Values) => Moments
  range: (p: Values) => [number, number]
  scipy: (p: Values) => string
  /** Repairs inconsistent parameters after a slider moves (only the uniform needs it). */
  fix?: (p: Values, changed: string) => Values
}

const short = (v: number) => String(Number(v.toPrecision(4)))

export const DISTRIBUTIONS: Record<DistName, Dist> = {
  normal: {
    label: 'Normal',
    discrete: false,
    returns: true,
    caption: 'The textbook model for daily returns: symmetric, with thin tails. A move beyond four standard deviations should almost never happen.',
    params: [
      { key: 'mu', label: 'Mean', symbol: 'μ', min: -0.005, max: 0.005, step: 0.0001, value: 0, percent: true },
      { key: 'sigma', label: 'Standard deviation', symbol: 'σ', min: 0.002, max: 0.04, step: 0.0005, value: 0.01, percent: true },
    ],
    threshold: -0.02,
    pdf: (x, p) => normPdf((x - p.mu) / p.sigma) / p.sigma,
    cdf: (x, p) => normCdf((x - p.mu) / p.sigma),
    moments: (p) => ({ mean: p.mu, variance: p.sigma ** 2, skew: 0, kurt: 0 }),
    range: (p) => [p.mu - 4.5 * p.sigma, p.mu + 4.5 * p.sigma],
    scipy: (p) => `stats.norm(loc=${short(p.mu)}, scale=${short(p.sigma)})`,
  },
  t: {
    label: 'Student t',
    discrete: false,
    returns: true,
    caption: 'A better fit for daily returns. Fewer degrees of freedom mean fatter tails: extreme days become far more likely than the normal admits.',
    params: [
      { key: 'df', label: 'df', symbol: 'ν', min: 1, max: 30, step: 1, value: 4 },
      { key: 'loc', label: 'Location', symbol: 'μ', min: -0.005, max: 0.005, step: 0.0001, value: 0, percent: true },
      { key: 'scale', label: 'Scale', symbol: 's', min: 0.002, max: 0.04, step: 0.0005, value: 0.007, percent: true },
    ],
    threshold: -0.03,
    pdf: (x, p) => tPdf((x - p.loc) / p.scale, p.df) / p.scale,
    cdf: (x, p) => tCdf((x - p.loc) / p.scale, p.df),
    moments: ({ df, loc, scale }) => ({
      mean: df > 1 ? loc : NaN,
      variance: df > 2 ? (scale * scale * df) / (df - 2) : df > 1 ? Infinity : NaN,
      skew: df > 3 ? 0 : NaN,
      kurt: df > 4 ? 6 / (df - 4) : df > 2 ? Infinity : NaN,
    }),
    range: ({ df, loc, scale }) => {
      const q = quantile((z) => tCdf(z, df), 0.999, 0, 1e4)
      const halfWidth = Math.max(Math.min(Math.max(q, 4.5), 12), df > 2 ? 4.5 * Math.sqrt(df / (df - 2)) : 0)
      return [loc - halfWidth * scale, loc + halfWidth * scale]
    },
    scipy: (p) => `stats.t(df=${p.df}, loc=${short(p.loc)}, scale=${short(p.scale)})`,
  },
  lognormal: {
    label: 'Lognormal',
    discrete: false,
    returns: false,
    caption: 'A price relative, next price over this price, when log returns are normal. It cannot fall below zero, and its right tail is long.',
    params: [
      { key: 'mu', label: 'Mean of the log', symbol: 'μ', min: -1, max: 1, step: 0.05, value: 0 },
      { key: 'sigma', label: 'Sd of the log', symbol: 'σ', min: 0.05, max: 1.5, step: 0.05, value: 0.5 },
    ],
    threshold: 1,
    pdf: (x, p) => (x > 0 ? normPdf((Math.log(x) - p.mu) / p.sigma) / (x * p.sigma) : 0),
    cdf: (x, p) => (x > 0 ? normCdf((Math.log(x) - p.mu) / p.sigma) : 0),
    moments: ({ mu, sigma }) => {
      const w = Math.exp(sigma * sigma)
      return {
        mean: Math.exp(mu + (sigma * sigma) / 2),
        variance: (w - 1) * Math.exp(2 * mu + sigma * sigma),
        skew: (w + 2) * Math.sqrt(w - 1),
        kurt: w ** 4 + 2 * w ** 3 + 3 * w ** 2 - 6,
      }
    },
    range: ({ mu, sigma }) => {
      const hi = Math.exp(mu + 2.326 * sigma)
      return [-0.08 * hi, hi]
    },
    scipy: (p) => `stats.lognorm(s=${short(p.sigma)}, scale=np.exp(${short(p.mu)}))`,
  },
  uniform: {
    label: 'Uniform',
    discrete: false,
    returns: false,
    caption: 'Every value between a and b is equally likely. A baseline, and the raw material of simulation.',
    params: [
      { key: 'a', label: 'Lower bound', symbol: 'a', min: -5, max: 5, step: 0.1, value: 0 },
      { key: 'b', label: 'Upper bound', symbol: 'b', min: -5, max: 5, step: 0.1, value: 1 },
    ],
    threshold: 0.5,
    pdf: (x, p) => (x >= p.a && x <= p.b ? 1 / (p.b - p.a) : 0),
    cdf: (x, p) => Math.min(1, Math.max(0, (x - p.a) / (p.b - p.a))),
    moments: ({ a, b }) => ({ mean: (a + b) / 2, variance: (b - a) ** 2 / 12, skew: 0, kurt: -1.2 }),
    range: ({ a, b }) => [a - 0.3 * (b - a), b + 0.3 * (b - a)],
    scipy: (p) => `stats.uniform(loc=${short(p.a)}, scale=${short(p.b - p.a)})`,
    fix: (p, changed) => {
      const gap = 0.1
      if (p.b - p.a >= gap - 1e-9) return p
      if (changed === 'a') return p.a + gap <= 5 ? { ...p, b: Number((p.a + gap).toFixed(1)) } : { a: 5 - gap, b: 5 }
      return p.b - gap >= -5 ? { ...p, a: Number((p.b - gap).toFixed(1)) } : { a: -5, b: -5 + gap }
    },
  },
  binomial: {
    label: 'Binomial',
    discrete: true,
    returns: false,
    caption: 'The number of up days in n trading days, if each day is up with probability p, independently of the others.',
    params: [
      { key: 'n', label: 'Trials', symbol: 'n', min: 1, max: 100, step: 1, value: 20 },
      { key: 'p', label: 'Probability', symbol: 'p', min: 0.01, max: 0.99, step: 0.01, value: 0.5 },
    ],
    threshold: 7,
    pdf: (k, { n, p }) => (Number.isInteger(k) && k >= 0 && k <= n ? Math.exp(logChoose(n, k) + k * Math.log(p) + (n - k) * Math.log1p(-p)) : 0),
    cdf: (x, prm) => {
      let total = 0
      for (let k = 0; k <= Math.min(Math.floor(x), prm.n); k++) total += DISTRIBUTIONS.binomial.pdf(k, prm)
      return Math.min(1, total)
    },
    moments: ({ n, p }) => {
      const v = n * p * (1 - p)
      return { mean: n * p, variance: v, skew: (1 - 2 * p) / Math.sqrt(v), kurt: (1 - 6 * p * (1 - p)) / v }
    },
    range: ({ n, p }) => {
      const sd = Math.sqrt(n * p * (1 - p))
      return [Math.max(0, Math.floor(n * p - 4.5 * sd)), Math.min(n, Math.ceil(n * p + 4.5 * sd))]
    },
    scipy: (p) => `stats.binom(n=${p.n}, p=${short(p.p)})`,
  },
  poisson: {
    label: 'Poisson',
    discrete: true,
    returns: false,
    caption: 'Counts of rare events in a period, such as defaults in a loan book in a year, when they arrive independently at an average rate λ.',
    params: [{ key: 'lam', label: 'Average rate', symbol: 'λ', min: 0.2, max: 30, step: 0.1, value: 3 }],
    threshold: 5,
    pdf: (k, { lam }) => (Number.isInteger(k) && k >= 0 ? Math.exp(k * Math.log(lam) - lam - lgamma(k + 1)) : 0),
    cdf: (x, prm) => {
      let total = 0
      for (let k = 0; k <= Math.floor(x); k++) total += DISTRIBUTIONS.poisson.pdf(k, prm)
      return Math.min(1, total)
    },
    moments: ({ lam }) => ({ mean: lam, variance: lam, skew: 1 / Math.sqrt(lam), kurt: 1 / lam }),
    range: ({ lam }) => [Math.max(0, Math.floor(lam - 4.5 * Math.sqrt(lam))), Math.ceil(lam + 4.5 * Math.sqrt(lam) + 1)],
    scipy: (p) => `stats.poisson(mu=${short(p.lam)})`,
  },
}

const NAMES = Object.keys(DISTRIBUTIONS) as DistName[]

// ------------------------------------------------------------------ formatting

/** A number for the stats row: words for undefined and infinite moments. */
function num(v: number): string {
  if (Number.isNaN(v)) return 'undefined'
  if (!Number.isFinite(v)) return 'infinite'
  if (v === 0) return '0'
  const a = Math.abs(v)
  if (a >= 1e-3 && a < 1e5) return String(Number(v.toPrecision(4)))
  return v.toExponential(2)
}
function pct(v: number, digits = 2): string {
  if (Number.isNaN(v)) return 'undefined'
  if (!Number.isFinite(v)) return 'infinite'
  return `${(v * 100).toFixed(digits)}%`
}
/** A probability as a percentage, keeping two significant figures in the far tail. */
function prob(p: number): string {
  if (p <= 0) return '0%'
  if (p >= 0.001) return `${(p * 100).toFixed(2)}%`
  return `${Number((p * 100).toPrecision(2))}%`
}

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v))

// ------------------------------------------------------------------ component

const BRASS = '#C9A45C'
const BRASS_BRIGHT = '#E6C680'
const NORMAL_LINE = { color: '#A5ADB8', width: 1.5, dash: 'dash' as const }

/** Pick a distribution, move its parameters, and read off probabilities and moments. */
export function DistributionExplorer({ params }: { params: Record<string, unknown> }) {
  const p = params ?? {}
  const offered = useMemo(() => {
    const listed = Array.isArray(p.distributions) ? (p.distributions as unknown[]).filter((d): d is DistName => typeof d === 'string' && d in DISTRIBUTIONS) : []
    return listed.length > 0 ? listed : NAMES
  }, [p.distributions])
  const firstName = typeof p.initial === 'string' && offered.includes(p.initial as DistName) ? (p.initial as DistName) : offered[0]

  const [name, setName] = useState<DistName>(firstName)
  const [values, setValues] = useState<Record<DistName, Values>>(() => {
    const out = {} as Record<DistName, Values>
    for (const n of NAMES) out[n] = Object.fromEntries(DISTRIBUTIONS[n].params.map((s) => [s.key, s.value]))
    return out
  })
  const [thresholds, setThresholds] = useState<Record<DistName, number>>(() => {
    const out = {} as Record<DistName, number>
    for (const n of NAMES) out[n] = DISTRIBUTIONS[n].threshold
    if (typeof p.threshold === 'number' && Number.isFinite(p.threshold)) out[firstName] = p.threshold
    return out
  })
  const [overlay, setOverlay] = useState(false)
  const [logScale, setLogScale] = useState(false)

  const dist = DISTRIBUTIONS[name]
  const v = values[name]
  const m = dist.moments(v)
  const sd = Math.sqrt(m.variance)
  const [lo, hi] = useMemo(() => dist.range(v), [dist, v])
  const threshold = dist.discrete ? clamp(Math.round(thresholds[name]), lo, hi) : clamp(thresholds[name], lo, hi)
  const probability = dist.cdf(threshold, v)
  const canOverlay = Number.isFinite(m.mean) && Number.isFinite(m.variance) && m.variance > 0
  const showNormal = overlay && canOverlay
  // For a count, the normal approximation to P(X ≤ k) reads the normal up to k + 0.5 (continuity correction).
  const normalProbability = showNormal ? normCdf((threshold + (dist.discrete ? 0.5 : 0) - m.mean) / sd) : NaN

  const setParam = (key: string, value: number) => {
    let next = { ...v, [key]: value }
    if (dist.fix) next = dist.fix(next, key)
    setValues({ ...values, [name]: next })
  }

  const fmtX = (x: number) => (dist.returns ? pct(x) : dist.discrete ? String(x) : num(x))
  const xTitle = dist.returns ? 'Daily return' : 'Value'

  const plots = useMemo(() => {
    const xs: number[] = []
    if (dist.discrete) for (let k = lo; k <= hi; k++) xs.push(k)
    else for (let i = 0; i <= 400; i++) xs.push(lo + ((hi - lo) * i) / 400)
    const densities = xs.map((x) => dist.pdf(x, v))
    const peak = Math.max(...densities.filter(Number.isFinite), 1e-300)
    const floor = logScale ? peak * 1e-7 : 0
    const lift = (y: number) => (logScale ? Math.max(y, floor) : y)

    const fine: number[] = []
    for (let i = 0; i <= 300; i++) fine.push((dist.discrete ? lo - 0.5 : lo) + ((hi - lo + (dist.discrete ? 1 : 0)) * i) / 300)
    const normalYs = showNormal ? fine.map((x) => normPdf((x - m.mean) / sd) / sd) : []

    const main: Data[] = []
    if (dist.discrete) {
      main.push({
        x: xs, y: densities.map(lift), type: 'bar', width: 0.78,
        marker: { color: xs.map((k) => (k <= threshold ? BRASS : '#33404F')) },
        hovertemplate: 'P(X = %{x}) = %{customdata:.4f}<extra></extra>', customdata: densities,
      })
    } else {
      const shadeX = xs.filter((x) => x <= threshold)
      shadeX.push(threshold)
      const shadeY = shadeX.map((x) => lift(dist.pdf(x, v)))
      main.push({
        x: [shadeX[0], ...shadeX, threshold], y: [floor, ...shadeY, floor], type: 'scatter', mode: 'lines', fill: 'toself',
        fillcolor: 'rgba(201,164,92,0.22)', line: { width: 0 }, hoverinfo: 'skip',
      })
      main.push({
        x: xs, y: densities.map(lift), type: 'scatter', mode: 'lines', line: { color: BRASS, width: 2.2 },
        hovertemplate: dist.returns ? 'x = %{x:.2%}<br>density %{y:.4g}<extra></extra>' : 'x = %{x:.3f}<br>density %{y:.4g}<extra></extra>',
      })
    }
    if (showNormal) {
      main.push({ x: fine, y: normalYs.map(lift), type: 'scatter', mode: 'lines', line: NORMAL_LINE, hovertemplate: 'normal density %{y:.4g}<extra></extra>' })
    }

    const cumulative: Data[] = []
    if (dist.discrete) {
      const stepX = [lo - 0.5, ...xs, hi + 0.5]
      const stepY = [0, ...xs.map((k) => dist.cdf(k, v)), 1]
      cumulative.push({ x: stepX, y: stepY, type: 'scatter', mode: 'lines', line: { color: BRASS, width: 1.8, shape: 'hv' }, hovertemplate: 'P(X ≤ %{x}) = %{y:.4f}<extra></extra>' })
    } else {
      cumulative.push({
        x: xs, y: xs.map((x) => dist.cdf(x, v)), type: 'scatter', mode: 'lines', line: { color: BRASS, width: 1.8 },
        hovertemplate: dist.returns ? 'P(X ≤ %{x:.2%}) = %{y:.4f}<extra></extra>' : 'P(X ≤ %{x:.3f}) = %{y:.4f}<extra></extra>',
      })
    }
    if (showNormal) {
      cumulative.push({ x: fine, y: fine.map((x) => normCdf((x - m.mean) / sd)), type: 'scatter', mode: 'lines', line: NORMAL_LINE, hoverinfo: 'skip' })
    }
    cumulative.push({
      x: [threshold], y: [probability], type: 'scatter', mode: 'markers',
      marker: { size: 9, color: BRASS_BRIGHT, line: { color: '#0B0E13', width: 2 } }, hoverinfo: 'skip',
    })

    const xRange: [number, number] = dist.discrete ? [lo - 0.6, hi + 0.6] : [lo, hi]
    const xaxis = { range: xRange, tickformat: dist.returns ? '.1%' : undefined, title: { text: xTitle } }
    const mainLayout: Partial<Layout> = {
      hovermode: 'closest',
      bargap: 0.1,
      margin: { l: 58, r: 16, t: 10, b: 40 },
      xaxis,
      yaxis: logScale
        ? { type: 'log', range: [Math.log10(peak) - 7, Math.log10(peak) + 0.2], exponentformat: 'power', title: { text: dist.discrete ? 'Probability' : 'Density' } }
        : { rangemode: 'tozero', title: { text: dist.discrete ? 'Probability' : 'Density' } },
      shapes: [{ type: 'line', x0: threshold, x1: threshold, y0: 0, y1: 1, yref: 'paper', line: { color: BRASS_BRIGHT, width: 1.2, dash: 'dot' } }],
    }
    const cdfLayout: Partial<Layout> = {
      hovermode: 'closest',
      margin: { l: 58, r: 16, t: 6, b: 26 },
      xaxis: { range: xRange, tickformat: dist.returns ? '.1%' : undefined },
      yaxis: { range: [-0.03, 1.05], dtick: 0.5, title: { text: 'P(X ≤ x)' } },
      shapes: [
        { type: 'line', x0: xRange[0], x1: threshold, y0: probability, y1: probability, line: { color: BRASS_BRIGHT, width: 1, dash: 'dot' } },
        { type: 'line', x0: threshold, x1: threshold, y0: 0, y1: probability, line: { color: BRASS_BRIGHT, width: 1, dash: 'dot' } },
      ],
    }
    return { main, cumulative, mainLayout, cdfLayout }
  }, [dist, v, lo, hi, threshold, probability, showNormal, m.mean, sd, logScale, xTitle])

  const step = dist.discrete ? 1 : (hi - lo) / 500

  return (
    <div>
      <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label="Distribution">
        {offered.map((n) => (
          <button
            key={n}
            role="radio"
            aria-checked={n === name}
            onClick={() => setName(n)}
            className={`rounded-[4px] border px-2.5 py-1 text-[12.5px] transition-colors ${n === name ? 'border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_12%,transparent)] text-paper' : 'border-ink-500 text-paper-dim hover:text-paper'}`}
          >
            {DISTRIBUTIONS[n].label}
          </button>
        ))}
      </div>
      <p className="mt-2 text-[12.5px] leading-snug text-paper-dim">{dist.caption}</p>

      <div className={`mt-3 grid gap-4 ${dist.params.length === 3 ? 'grid-cols-3' : 'grid-cols-2'}`}>
        {dist.params.map((s) => (
          <label key={`${name}-${s.key}`} className="block min-w-0">
            <span className="label">{s.label}</span>
            <span className="ml-2 font-mono text-[13px] text-paper">{s.symbol} = {s.percent ? pct(v[s.key]) : short(v[s.key])}</span>
            <input type="range" min={s.min} max={s.max} step={s.step} value={v[s.key]} onChange={(e) => setParam(s.key, Number(e.target.value))} className="mt-1.5 w-full accent-[var(--accent)]" />
          </label>
        ))}
      </div>

      <Plot height={220} data={plots.main} layout={plots.mainLayout} />
      <Plot height={112} data={plots.cumulative} layout={plots.cdfLayout} />

      <label className="mt-2 block">
        <span className="label">Threshold</span>
        <span className="ml-2 font-mono text-[13px] text-paper">x = {fmtX(threshold)}</span>
        <input type="range" min={lo} max={hi} step={step} value={threshold} onChange={(e) => setThresholds({ ...thresholds, [name]: Number(e.target.value) })} className="mt-1.5 w-full accent-[var(--accent)]" aria-label="Threshold" />
      </label>
      <div className="mt-1.5 flex flex-wrap items-baseline gap-x-5 gap-y-1 font-mono text-[13px]">
        <span className="text-paper-dim">P(X ≤ {fmtX(threshold)}) = <span className="text-[15px] text-brass-bright">{prob(probability)}</span></span>
        {showNormal && (
          <span className="text-paper-dim">
            {dist.discrete ? `normal approximation, up to ${threshold} + 0.5` : 'normal, same mean and variance'}: <span className="text-paper">{prob(normalProbability)}</span>
          </span>
        )}
      </div>

      <div className="mt-2.5 flex flex-wrap gap-x-5 gap-y-1.5 text-[12.5px] text-paper-dim">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={overlay} onChange={(e) => setOverlay(e.target.checked)} className="accent-[var(--accent)]" />
          Overlay a normal with the same mean and variance
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={logScale} onChange={(e) => setLogScale(e.target.checked)} className="accent-[var(--accent)]" />
          Logarithmic density axis (shows the tails)
        </label>
      </div>
      {overlay && !canOverlay && (
        <p className="mt-1.5 text-[12.5px] text-amber">
          {Number.isNaN(m.mean) ? 'The mean is undefined' : 'The variance is infinite'} at ν = {v.df}, so no normal distribution can match it.
        </p>
      )}

      <dl className="mt-3 grid grid-cols-5 gap-3 border-t border-ink-600 pt-3">
        {[
          ['Mean', dist.returns ? pct(m.mean, 3) : num(m.mean)],
          ['Variance', num(m.variance)],
          ['Std dev', dist.returns ? pct(sd, 3) : num(sd)],
          ['Skewness', num(m.skew)],
          ['Excess kurtosis', num(m.kurt)],
        ].map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="label">{label}</dt>
            <dd className={`mt-0.5 font-mono text-[14px] ${value === 'infinite' || value === 'undefined' ? 'text-amber' : 'text-paper'}`}>{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-2 font-mono text-[11.5px] text-paper-faint">{dist.scipy(v)}</p>
    </div>
  )
}
