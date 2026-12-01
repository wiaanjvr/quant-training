import { useMemo, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'
import { Button } from '../kit'
import { Plot } from '../Plot'

export type Vec = [number, number]
export type SurfaceName = 'round' | 'elongated' | 'line_fit'

/** Small, fast, seeded generator: the same seed always gives the same draws. */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// Twenty fixed points for the line fit: x evenly spaced on [0, 3], y = 1 + 0.8x + noise from a fixed seed.
export const FIT_X = Array.from({ length: 20 }, (_, i) => (3 * i) / 19)
export const FIT_Y = (() => {
  const rand = mulberry32(2024)
  return FIT_X.map((x) => {
    const z = Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand())
    return Number((1 + 0.8 * x + 0.35 * z).toFixed(3))
  })
})()
const mean = (xs: number[]) => xs.reduce((s, x) => s + x, 0) / xs.length
const X_BAR = mean(FIT_X)
const Y_BAR = mean(FIT_Y)
const B_STAR = FIT_X.reduce((s, x, i) => s + (x - X_BAR) * (FIT_Y[i] - Y_BAR), 0) / FIT_X.reduce((s, x) => s + (x - X_BAR) ** 2, 0)
const A_STAR = Y_BAR - B_STAR * X_BAR
const mse = ([a, b]: Vec) => mean(FIT_X.map((x, i) => (a + b * x - FIT_Y[i]) ** 2))

interface Surface {
  label: string
  caption: string
  axes: [string, string]
  x: [number, number]
  y: [number, number]
  start: Vec
  lr: number
  minimum: Vec
  f: (w: Vec) => number
  grad: (w: Vec) => Vec
}

export const SURFACES: Record<SurfaceName, Surface> = {
  round: {
    label: 'Round bowl',
    caption: 'f = w₁² + w₂². It curves equally in every direction, so the gradient points straight at the minimum.',
    axes: ['w₁', 'w₂'],
    x: [-3.6, 3.6],
    y: [-1.8, 1.8],
    start: [-3, 1.4],
    lr: 0.1,
    minimum: [0, 0],
    f: ([a, b]) => a * a + b * b,
    grad: ([a, b]) => [2 * a, 2 * b],
  },
  elongated: {
    label: 'Elongated bowl',
    caption: 'f = w₁² + 10·w₂². Ten times steeper across the valley than along it, so the gradient points mostly across: descent zigzags.',
    axes: ['w₁', 'w₂'],
    x: [-3.6, 3.6],
    y: [-1.8, 1.8],
    start: [-3, 1.2],
    lr: 0.085,
    minimum: [0, 0],
    f: ([a, b]) => a * a + 10 * b * b,
    grad: ([a, b]) => [2 * a, 20 * b],
  },
  line_fit: {
    label: 'Line fit',
    caption: 'Mean squared error of the line y = a + b·x through 20 fixed points. Intercept and slope trade off against each other, so the valley runs diagonally.',
    axes: ['a (intercept)', 'b (slope)'],
    x: [-2.5, 4.5],
    y: [-0.9, 2.6],
    start: [3.8, 2.1],
    lr: 0.1,
    minimum: [A_STAR, B_STAR],
    f: mse,
    grad: ([a, b]) => {
      let ga = 0
      let gb = 0
      FIT_X.forEach((x, i) => {
        const r = a + b * x - FIT_Y[i]
        ga += r
        gb += r * x
      })
      return [(2 * ga) / FIT_X.length, (2 * gb) / FIT_X.length]
    },
  },
}
const SURFACE_NAMES = Object.keys(SURFACES) as SurfaceName[]

export const BETA = 0.9
const MAX_STEPS = 1000

/** Gradient descent, optionally with heavy-ball momentum (v = βv + ∇f; w = w - ηv). Stops if the iterates blow up. */
export function descend(surface: Surface, start: Vec, lr: number, momentum: boolean, steps: number) {
  const path: Vec[] = [start]
  const losses = [surface.f(start)]
  let w = start
  let v: Vec = [0, 0]
  let blewUp = false
  for (let k = 0; k < steps; k++) {
    const g = surface.grad(w)
    v = momentum ? [BETA * v[0] + g[0], BETA * v[1] + g[1]] : g
    const next: Vec = [w[0] - lr * v[0], w[1] - lr * v[1]]
    const loss = surface.f(next)
    if (!Number.isFinite(loss) || loss > 1e15) {
      blewUp = true
      break
    }
    w = next
    path.push(w)
    losses.push(loss)
  }
  return { path, losses, blewUp }
}

const LR_MIN = 0.001
const LR_MAX = 1.2
const toLr = (s: number) => Math.min(LR_MAX, Math.max(LR_MIN, Number((10 ** s).toPrecision(3))))
const fmt = (v: number) => (Math.abs(v) < 1e4 ? v.toFixed(3) : v.toExponential(2))
const fmtLoss = (v: number) => (v === 0 ? '0' : Math.abs(v) >= 1e-3 && Math.abs(v) < 1e5 ? String(Number(v.toPrecision(4))) : v.toExponential(2))

interface PlotAxis { _offset: number; _length: number; range: [number, number] }
type GraphDiv = HTMLDivElement & { _fullLayout?: { xaxis?: PlotAxis; yaxis?: PlotAxis } }

function parseStart(value: unknown): Vec | null {
  return Array.isArray(value) && value.length === 2 && value.every((x) => typeof x === 'number' && Number.isFinite(x)) ? [value[0], value[1]] : null
}

/** Roll a ball down a loss surface, one gradient step at a time. */
export function GradientDescent({ params }: { params: Record<string, unknown> }) {
  const p = params ?? {}
  const firstName: SurfaceName = typeof p.surface === 'string' && p.surface in SURFACES ? (p.surface as SurfaceName) : 'round'
  const [name, setName] = useState<SurfaceName>(firstName)
  const [start, setStart] = useState<Vec>(() => parseStart(p.start) ?? SURFACES[firstName].start)
  const [lr, setLr] = useState(() => (typeof p.learning_rate === 'number' && Number.isFinite(p.learning_rate) ? Math.min(LR_MAX, Math.max(LR_MIN, p.learning_rate)) : SURFACES[firstName].lr))
  const [momentum, setMomentum] = useState(p.momentum === true)
  const [steps, setSteps] = useState(0)
  const wrap = useRef<HTMLDivElement>(null)

  const surface = SURFACES[name]
  const run = useMemo(() => descend(surface, start, lr, momentum, steps), [surface, start, lr, momentum, steps])
  const k = run.path.length - 1
  const here = run.path[k]
  const loss = run.losses[k]
  const g = surface.grad(here)
  const gradNorm = Math.hypot(g[0], g[1])

  let status: { text: string; tone: string }
  const previous = run.losses[k - 1]
  if (run.blewUp) status = { text: 'diverged: the values blew up', tone: 'text-claret' }
  else if (k === 0) status = { text: 'ready', tone: 'text-paper-faint' }
  else if (gradNorm < 1e-6) status = { text: 'converged', tone: 'text-verdigris' }
  else if (loss > previous * (1 + 1e-12)) {
    status = !momentum || loss > run.losses[0]
      ? { text: 'diverging', tone: 'text-claret' }
      : { text: 'overshooting: momentum carries it uphill', tone: 'text-amber' }
  } else if (Math.abs(loss - previous) <= 1e-12 * loss) status = { text: 'bouncing, not converging', tone: 'text-amber' }
  else status = { text: 'descending', tone: 'text-paper' }

  const contour = useMemo<Data>(() => {
    // The grid covers twice the nominal view, because equal scaling may widen either axis.
    const [x0, x1] = surface.x
    const [y0, y1] = surface.y
    const cx = (x0 + x1) / 2
    const cy = (y0 + y1) / 2
    const w = x1 - x0
    const h = y1 - y0
    const xs = Array.from({ length: 121 }, (_, i) => cx - w + (2 * w * i) / 120)
    const ys = Array.from({ length: 81 }, (_, j) => cy - h + (2 * h * j) / 80)
    const fMin = surface.f(surface.minimum)
    // Square-root of the excess loss: a quadratic's level sets come out evenly spaced.
    const z = ys.map((y) => xs.map((x) => Math.sqrt(Math.max(0, surface.f([x, y]) - fMin))))
    return {
      type: 'contour', x: xs, y: ys, z, ncontours: 18, showscale: false, hoverinfo: 'skip',
      contours: { coloring: 'fill', showlines: true },
      line: { color: 'rgba(201,164,92,0.28)', width: 1, smoothing: 0.6 },
      colorscale: [[0, '#3D3320'], [0.18, '#2A2619'], [0.5, '#161A1F'], [1, '#0B0E13']],
    }
  }, [surface])

  const mainData: Data[] = [
    contour,
    { type: 'scatter', mode: 'markers', x: [surface.minimum[0]], y: [surface.minimum[1]], marker: { symbol: 'x-thin', size: 11, color: '#4FA89A', line: { color: '#4FA89A', width: 2 } }, hovertemplate: 'minimum<extra></extra>' },
    {
      type: 'scatter', mode: 'lines+markers', x: run.path.map((q) => q[0]), y: run.path.map((q) => q[1]),
      line: { color: '#E6C680', width: 1.5 }, marker: { size: 5, color: '#C9A45C' },
      customdata: run.path.map((_, i) => [i, run.losses[i]]),
      hovertemplate: 'step %{customdata[0]}<br>loss %{customdata[1]:.4g}<extra></extra>',
    },
    { type: 'scatter', mode: 'markers', x: [start[0]], y: [start[1]], marker: { size: 12, color: 'rgba(0,0,0,0)', line: { color: '#E6C680', width: 1.6 } }, hoverinfo: 'skip' },
    { type: 'scatter', mode: 'markers', x: [here[0]], y: [here[1]], marker: { size: 11, color: '#E6C680', line: { color: '#0B0E13', width: 2 } }, hoverinfo: 'skip' },
  ]
  const mainLayout: Partial<Layout> = {
    hovermode: 'closest',
    dragmode: false,
    margin: { l: 46, r: 12, t: 8, b: 40 },
    xaxis: { range: [...surface.x], fixedrange: true, showgrid: false, zeroline: false, title: { text: surface.axes[0] } },
    yaxis: { range: [...surface.y], fixedrange: true, showgrid: false, zeroline: false, scaleanchor: 'x', scaleratio: 1, title: { text: surface.axes[1] } },
  }

  const lossData: Data[] = [{
    type: 'scatter', mode: k > 60 ? 'lines' : 'lines+markers', x: run.losses.map((_, i) => i), y: run.losses.map((l) => Math.max(l, 1e-16)),
    line: { color: '#C9A45C', width: 1.8 }, marker: { size: 4 }, hovertemplate: 'step %{x}<br>loss %{y:.4g}<extra></extra>',
  }]
  const lossLayout: Partial<Layout> = {
    hovermode: 'closest',
    margin: { l: 46, r: 10, t: 8, b: 24 },
    xaxis: { range: [0, Math.max(10, k)] },
    yaxis: { type: 'log', exponentformat: 'power' },
  }

  const fitData: Data[] = [
    { type: 'scatter', mode: 'markers', x: FIT_X, y: FIT_Y, marker: { size: 5, color: '#A5ADB8' }, hoverinfo: 'skip' },
    { type: 'scatter', mode: 'lines', x: [-0.2, 3.2], y: [A_STAR - 0.2 * B_STAR, A_STAR + 3.2 * B_STAR], line: { color: '#4FA89A', width: 1.4, dash: 'dot' }, hoverinfo: 'skip' },
    { type: 'scatter', mode: 'lines', x: [-0.2, 3.2], y: [here[0] - 0.2 * here[1], here[0] + 3.2 * here[1]], line: { color: '#E6C680', width: 2 }, hoverinfo: 'skip' },
  ]
  const fitLayout: Partial<Layout> = {
    hovermode: false,
    margin: { l: 34, r: 10, t: 8, b: 24 },
    xaxis: { range: [-0.2, 3.2] },
    yaxis: { range: [-0.5, 5.5] },
  }

  /** Map a click on the plot area to a start point, using Plotly's own axis geometry. */
  const pick = (event: MouseEvent<HTMLDivElement>) => {
    const gd = wrap.current?.firstElementChild as GraphDiv | null
    const xa = gd?._fullLayout?.xaxis
    const ya = gd?._fullLayout?.yaxis
    if (!gd || !xa || !ya) return
    const rect = gd.getBoundingClientRect()
    const px = event.clientX - rect.left - xa._offset
    const py = event.clientY - rect.top - ya._offset
    if (px < 0 || py < 0 || px > xa._length || py > ya._length) return
    const x = xa.range[0] + (px / xa._length) * (xa.range[1] - xa.range[0])
    const y = ya.range[1] - (py / ya._length) * (ya.range[1] - ya.range[0])
    setStart([Number(x.toFixed(3)), Number(y.toFixed(3))])
    setSteps(0)
  }

  const choose = (next: SurfaceName) => {
    setName(next)
    setStart(SURFACES[next].start)
    setLr(SURFACES[next].lr)
    setSteps(0)
  }

  const finished = run.blewUp || steps >= MAX_STEPS

  return (
    <div>
      <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label="Loss surface">
        {SURFACE_NAMES.map((key) => (
          <button
            key={key}
            role="radio"
            aria-checked={key === name}
            onClick={() => choose(key)}
            className={`rounded-[4px] border px-2.5 py-1 text-[12.5px] transition-colors ${key === name ? 'border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_12%,transparent)] text-paper' : 'border-ink-500 text-paper-dim hover:text-paper'}`}
          >
            {SURFACES[key].label}
          </button>
        ))}
      </div>
      <p className="mt-2 text-[12.5px] leading-snug text-paper-dim">{surface.caption}</p>

      <div className="mt-3 grid grid-cols-[minmax(0,1fr)_auto] items-end gap-5">
        <label className="block min-w-0">
          <span className="label">Learning rate</span>
          <span className="ml-2 font-mono text-[13px] text-paper">η = {lr}</span>
          <input type="range" min={-3} max={0.08} step={0.005} value={Math.log10(lr)} onChange={(e) => setLr(toLr(Number(e.target.value)))} className="mt-1.5 w-full accent-[var(--accent)]" aria-label="Learning rate, logarithmic scale" />
        </label>
        <label className="flex items-center gap-2 pb-1 text-[12.5px] text-paper-dim">
          <input type="checkbox" checked={momentum} onChange={(e) => setMomentum(e.target.checked)} className="accent-[var(--accent)]" />
          Momentum, β = 0.9
        </label>
      </div>

      <div ref={wrap} onClickCapture={pick} className="mt-2 cursor-crosshair">
        <Plot height={290} data={mainData} layout={mainLayout} />
      </div>
      <p className="text-[11.5px] text-paper-faint">Click the surface to start from there. The cross marks the minimum.</p>

      <div className={`mt-2 grid gap-3 ${name === 'line_fit' ? 'grid-cols-[3fr_2fr]' : 'grid-cols-1'}`}>
        <div className="min-w-0">
          <div className="label">Loss against step, log scale</div>
          <Plot height={140} data={lossData} layout={lossLayout} />
        </div>
        {name === 'line_fit' && (
          <div className="min-w-0">
            <div className="label">The line at this point</div>
            <Plot height={140} data={fitData} layout={fitLayout} />
          </div>
        )}
      </div>

      <dl className="mt-3 grid grid-cols-[auto_minmax(0,1.6fr)_1fr_1fr] gap-x-4 gap-y-1 border-t border-ink-600 pt-3">
        {[
          ['Step', String(k)],
          ['Point', `(${fmt(here[0])}, ${fmt(here[1])})`],
          ['Loss', fmtLoss(loss)],
          ['Gradient norm', fmtLoss(gradNorm)],
        ].map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="label">{label}</dt>
            <dd className="mt-0.5 truncate font-mono text-[14px] text-paper">{value}</dd>
          </div>
        ))}
      </dl>
      <p className={`mt-1.5 font-mono text-[13px] ${status.tone}`}>{status.text}</p>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button size="sm" variant="primary" onClick={() => setSteps(Math.min(MAX_STEPS, k + 1))} disabled={finished}>Step</Button>
        <Button size="sm" onClick={() => setSteps(Math.min(MAX_STEPS, k + 20))} disabled={finished}>Run 20 steps</Button>
        <Button size="sm" variant="quiet" onClick={() => setSteps(0)}>Reset</Button>
        <span className="ml-auto font-mono text-[11.5px] text-paper-faint">start ({fmt(start[0])}, {fmt(start[1])})</span>
      </div>
    </div>
  )
}
