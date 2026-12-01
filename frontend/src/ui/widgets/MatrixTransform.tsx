import { useMemo, useState } from 'react'

/** A 2x2 matrix [[a, b], [c, d]], stored row by row. */
export type Matrix = [number, number, number, number]

export interface Eigen {
  det: number
  trace: number
  /** distinct: two real eigenvalues; repeated: one, with one direction; scalar: one, every direction; complex: none real. */
  kind: 'distinct' | 'repeated' | 'scalar' | 'complex'
  values: number[]
  vectors: [number, number][]
  re: number
  im: number
}

/** A unit vector spanning the null space of A - λI, sign fixed so the first non-zero entry is positive. */
function eigenvector([a, b, c, d]: Matrix, lambda: number): [number, number] {
  const r1: [number, number] = [a - lambda, b]
  const r2: [number, number] = [c, d - lambda]
  const row = Math.hypot(...r1) >= Math.hypot(...r2) ? r1 : r2
  const length = Math.hypot(...row)
  if (length < 1e-12) return [1, 0]
  let v: [number, number] = [-row[1] / length, row[0] / length]
  if (v[0] < -1e-12 || (Math.abs(v[0]) <= 1e-12 && v[1] < 0)) v = [-v[0], -v[1]]
  return v
}

/** Determinant, trace, and the eigen-structure of a 2x2 matrix, from λ² - tr·λ + det = 0. */
export function analyse(m: Matrix): Eigen {
  const [a, b, c, d] = m
  const trace = a + d
  const det = a * d - b * c
  const half = trace / 2
  const disc = half * half - det
  const scale = Math.max(1, Math.abs(a), Math.abs(b), Math.abs(c), Math.abs(d))
  const eps = 1e-10 * scale * scale
  const base = { det, trace, re: half, im: 0 }
  if (disc < -eps) return { ...base, kind: 'complex', values: [], vectors: [], im: Math.sqrt(-disc) }
  if (disc <= eps) {
    if (Math.abs(b) < 1e-9 * scale && Math.abs(c) < 1e-9 * scale) return { ...base, kind: 'scalar', values: [half], vectors: [] }
    return { ...base, kind: 'repeated', values: [half], vectors: [eigenvector(m, half)] }
  }
  const root = Math.sqrt(disc)
  const values = [half + root, half - root]
  return { ...base, kind: 'distinct', values, vectors: values.map((l) => eigenvector(m, l)) }
}

export function covariance(sigma1: number, sigma2: number, rho: number): Matrix {
  const cov = rho * sigma1 * sigma2
  return [sigma1 * sigma1, cov, cov, sigma2 * sigma2]
}

type PresetName = 'identity' | 'rotation' | 'shear' | 'scaling' | 'reflection' | 'singular' | 'covariance'
const COS30 = Math.cos(Math.PI / 6)
const PRESETS: Record<PresetName, { label: string; matrix?: Matrix }> = {
  identity: { label: 'Identity', matrix: [1, 0, 0, 1] },
  rotation: { label: 'Rotate 30°', matrix: [COS30, -0.5, 0.5, COS30] },
  shear: { label: 'Shear', matrix: [1, 1, 0, 1] },
  scaling: { label: 'Scale', matrix: [2, 0, 0, 0.5] },
  reflection: { label: 'Reflect', matrix: [1, 0, 0, -1] },
  singular: { label: 'Singular (rank 1)', matrix: [1, 2, 0.5, 1] },
  covariance: { label: 'Covariance of two assets' },
}
const PRESET_NAMES = Object.keys(PRESETS) as PresetName[]

const short = (v: number) => String(Number(v.toFixed(4)))
const num = (v: number, digits = 3) => (Math.abs(v) < 5e-13 ? '0' : String(Number(v.toFixed(digits))))

const COLOURS = { e1: '#E6C680', e2: '#6C9BD2', eigen: '#B58BD6', circle: '#4FA89A', square: '#C9A45C' }

const apply = ([a, b, c, d]: Matrix, x: number, y: number): [number, number] => [a * x + b * y, c * x + d * y]
/** SVG y runs downwards; the plane's runs upwards. */
const pt = ([x, y]: [number, number]) => `${x},${-y}`

function Arrow({ to, colour, extent, width = 2, opacity = 1, label }: { to: [number, number]; colour: string; extent: number; width?: number; opacity?: number; label?: string }) {
  const [x, y] = to
  const length = Math.hypot(x, y)
  const font = 0.075 * extent
  if (length < 1e-9) return <circle cx={0} cy={0} r={0.025 * extent} fill={colour} opacity={opacity} />
  const ux = x / length
  const uy = y / length
  const head = Math.min(0.075 * extent, length * 0.6)
  const bx = x - ux * head
  const by = y - uy * head
  const half = head * 0.42
  return (
    <g opacity={opacity}>
      <line x1={0} y1={0} x2={bx} y2={-by} stroke={colour} strokeWidth={width} vectorEffect="non-scaling-stroke" strokeLinecap="round" />
      <polygon points={`${pt([x, y])} ${pt([bx - uy * half, by + ux * half])} ${pt([bx + uy * half, by - ux * half])}`} fill={colour} />
      {label && (
        <text x={x + ux * font * 0.9} y={-(y + uy * font * 0.9)} fill={colour} fontSize={font} fontFamily="JetBrains Mono Variable, monospace" textAnchor="middle" dominantBaseline="middle">
          {label}
        </text>
      )}
    </g>
  )
}

function parseMatrix(value: unknown): Matrix | null {
  if (!Array.isArray(value) || value.length !== 2) return null
  const flat = value.flatMap((row) => (Array.isArray(row) && row.length === 2 ? row : [NaN, NaN, NaN]))
  return flat.length === 4 && flat.every((x) => typeof x === 'number' && Number.isFinite(x)) ? (flat as Matrix) : null
}

/** Watch a matrix move the plane: grid, unit square, unit circle and basis vectors, before and after. */
export function MatrixTransform({ params }: { params: Record<string, unknown> }) {
  const p = params ?? {}
  const offered = useMemo(() => {
    const listed = Array.isArray(p.presets) ? (p.presets as unknown[]).filter((x): x is PresetName => typeof x === 'string' && x in PRESETS) : []
    return listed.length > 0 ? listed : PRESET_NAMES
  }, [p.presets])
  const [text, setText] = useState<string[]>(() => (parseMatrix(p.matrix) ?? [1, 0, 0, 1]).map(short))
  const [covMode, setCovMode] = useState(p.covariance === true)
  const [sigma1, setSigma1] = useState(1.5)
  const [sigma2, setSigma2] = useState(0.8)
  const [rho, setRho] = useState(0.6)

  const typed = text.map((t) => Number(t))
  const invalid = text.map((t, i) => t.trim() === '' || !Number.isFinite(typed[i]))
  const matrix: Matrix = covMode ? covariance(sigma1, sigma2, rho) : (typed.map((x, i) => (invalid[i] ? 0 : x)) as Matrix)
  const eig = analyse(matrix)
  const [a, b, c, d] = matrix

  // Fit the view to whatever the matrix produces, in half-unit steps so it does not jitter.
  const e1 = apply(matrix, 1, 0)
  const e2 = apply(matrix, 0, 1)
  const ata = [a * a + c * c, a * b + c * d, b * b + d * d]
  const sMax = Math.sqrt((ata[0] + ata[2]) / 2 + Math.sqrt(((ata[0] - ata[2]) / 2) ** 2 + ata[1] ** 2))
  const reach = Math.max(1.6, Math.hypot(...e1), Math.hypot(...e2), Math.hypot(a + b, c + d), sMax)
  const extent = Math.min(7, Math.max(2, Math.ceil(reach * 1.22 * 2) / 2))
  const K = Math.ceil(extent) + 1

  const circle = Array.from({ length: 97 }, (_, i) => [Math.cos((i / 96) * 2 * Math.PI), Math.sin((i / 96) * 2 * Math.PI)] as [number, number])
  const square: [number, number][] = [[0, 0], [1, 0], [1, 1], [0, 1]]
  const lines: number[] = []
  for (let k = -K; k <= K; k++) lines.push(k)

  const choose = (name: PresetName) => {
    const preset = PRESETS[name]
    if (!preset.matrix) {
      setCovMode(true)
      return
    }
    setCovMode(false)
    setText(preset.matrix.map(short))
  }
  const activePreset = covMode ? 'covariance' : PRESET_NAMES.find((n) => PRESETS[n].matrix?.every((x, i) => Math.abs(Number(short(x)) - matrix[i]) < 1e-9))

  /** Editing an entry in covariance mode leaves it, starting from the covariance matrix. */
  const edit = (i: number, value: string) => {
    const from = covMode ? matrix.map((x) => num(x, 4)) : text
    setCovMode(false)
    setText(from.map((t, j) => (j === i ? value : t)))
  }

  const sliders: { label: string; symbol: string; value: number; set: (v: number) => void; min: number; max: number; step: number }[] = [
    { label: 'Volatility, asset 1', symbol: 'σ₁', value: sigma1, set: setSigma1, min: 0.5, max: 1.8, step: 0.05 },
    { label: 'Volatility, asset 2', symbol: 'σ₂', value: sigma2, set: setSigma2, min: 0.5, max: 1.8, step: 0.05 },
    { label: 'Correlation', symbol: 'ρ', value: rho, set: setRho, min: -0.95, max: 0.95, step: 0.05 },
  ]

  let verdict: string
  if (eig.kind === 'complex') {
    const angle = (Math.atan2(eig.im, eig.re) * 180) / Math.PI
    verdict = `Complex eigenvalues ${num(eig.re)} ± ${num(eig.im)}i: no real direction stays on its own line, so the matrix rotates the plane (argument ${angle.toFixed(1)}°, modulus ${num(Math.sqrt(eig.det))}).`
  } else if (eig.kind === 'scalar') {
    verdict = Math.abs(eig.values[0]) < 1e-12
      ? 'Every vector is sent to the origin.'
      : `Every direction is an eigenvector: the whole plane is scaled by ${num(eig.values[0])}${eig.values[0] < 0 ? ', and flipped through the origin' : ''}.`
  } else if (eig.kind === 'repeated') {
    verdict = `One repeated eigenvalue, λ = ${num(eig.values[0])}, with a single eigenvector direction. That direction only stretches; every other direction is sheared towards it.`
  } else {
    const notes = eig.values.map((l, i) => {
      const name = i === 0 ? 'λ₁' : 'λ₂'
      if (Math.abs(l) < 1e-9) return `${name} = 0 collapses its direction onto the origin`
      if (l < 0) return `${name} < 0 flips its direction as well`
      return null
    }).filter(Boolean)
    verdict = `Real eigenvalues, so the dashed directions only stretch: each vector on them stays on its own line.${notes.length ? ` ${notes.join('; ')}.` : ''}`
  }

  return (
    <div>
      <div className="flex flex-wrap gap-1.5">
        {offered.map((name) => (
          <button
            key={name}
            onClick={() => choose(name)}
            className={`rounded-[4px] border px-2.5 py-1 text-[12.5px] transition-colors ${name === activePreset ? 'border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_12%,transparent)] text-paper' : 'border-ink-500 text-paper-dim hover:text-paper'}`}
          >
            {PRESETS[name].label}
          </button>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap gap-5">
        <svg viewBox={`${-extent} ${-extent} ${2 * extent} ${2 * extent}`} className="aspect-square w-full max-w-[300px] shrink-0 self-start overflow-hidden rounded-md border border-ink-600 bg-ink-950" role="img" aria-label="The plane before and after the transformation">
          {lines.map((k) => (
            <g key={`g${k}`} stroke={k === 0 ? '#33404F' : '#1A222C'} strokeWidth={k === 0 ? 1.2 : 1} vectorEffect="non-scaling-stroke">
              <line x1={k} y1={-K} x2={k} y2={K} vectorEffect="non-scaling-stroke" />
              <line x1={-K} y1={-k} x2={K} y2={-k} vectorEffect="non-scaling-stroke" />
            </g>
          ))}
          {lines.map((k) => (
            <g key={`t${k}`} stroke={COLOURS.square} strokeOpacity={k === 0 ? 0.45 : 0.16} strokeWidth={1}>
              <line x1={apply(matrix, k, -K)[0]} y1={-apply(matrix, k, -K)[1]} x2={apply(matrix, k, K)[0]} y2={-apply(matrix, k, K)[1]} vectorEffect="non-scaling-stroke" />
              <line x1={apply(matrix, -K, k)[0]} y1={-apply(matrix, -K, k)[1]} x2={apply(matrix, K, k)[0]} y2={-apply(matrix, K, k)[1]} vectorEffect="non-scaling-stroke" />
            </g>
          ))}

          <polygon points={square.map(pt).join(' ')} fill="none" stroke="#6E7885" strokeWidth={1} strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />
          <polyline points={circle.map(pt).join(' ')} fill="none" stroke="#6E7885" strokeWidth={1} strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />

          {eig.vectors.map(([vx, vy], i) => (
            <line key={`e${i}`} x1={-3 * extent * vx} y1={3 * extent * vy} x2={3 * extent * vx} y2={-3 * extent * vy} stroke={COLOURS.eigen} strokeWidth={1.4} strokeDasharray="6 4" vectorEffect="non-scaling-stroke" />
          ))}

          <polygon points={square.map(([x, y]) => pt(apply(matrix, x, y))).join(' ')} fill="rgba(201,164,92,0.16)" stroke={COLOURS.square} strokeWidth={1.6} vectorEffect="non-scaling-stroke" />
          <polyline points={circle.map(([x, y]) => pt(apply(matrix, x, y))).join(' ')} fill="rgba(79,168,154,0.07)" stroke={COLOURS.circle} strokeWidth={2} vectorEffect="non-scaling-stroke" />

          {covMode && eig.kind === 'distinct' && eig.vectors.map(([vx, vy], i) => (
            <line key={`axis${i}`} x1={0} y1={0} x2={eig.values[i] * vx} y2={-eig.values[i] * vy} stroke={COLOURS.eigen} strokeWidth={2.4} vectorEffect="non-scaling-stroke" />
          ))}
          {eig.vectors.map(([vx, vy], i) => {
            const l = eig.values[i]
            const at = 0.8 * extent
            return (
              <g key={`m${i}`}>
                <circle cx={vx} cy={-vy} r={0.028 * extent} fill="none" stroke={COLOURS.eigen} strokeWidth={1.2} vectorEffect="non-scaling-stroke" />
                <circle cx={l * vx} cy={-l * vy} r={0.034 * extent} fill={COLOURS.eigen} />
                <text x={at * vx + 0.07 * extent * vy} y={-(at * vy - 0.07 * extent * vx)} fill={COLOURS.eigen} fontSize={0.07 * extent} fontFamily="JetBrains Mono Variable, monospace" textAnchor="middle" dominantBaseline="middle">
                  {eig.vectors.length === 1 ? 'λ' : i === 0 ? 'λ₁' : 'λ₂'}
                </text>
              </g>
            )
          })}

          <Arrow to={[1, 0]} colour={COLOURS.e1} extent={extent} width={1.4} opacity={0.35} />
          <Arrow to={[0, 1]} colour={COLOURS.e2} extent={extent} width={1.4} opacity={0.35} />
          <Arrow to={e1} colour={COLOURS.e1} extent={extent} width={2.4} label="Ae₁" />
          <Arrow to={e2} colour={COLOURS.e2} extent={extent} width={2.4} label="Ae₂" />
        </svg>

        <div className="min-w-[230px] flex-1">
          <div className="label mb-2">Matrix A</div>
          <div className="inline-grid grid-cols-2 gap-x-2.5 gap-y-2 rounded-[4px] border-x-2 border-paper-faint/50 px-2.5 py-2">
            {matrix.map((value, i) => (
              <div key={i} className="flex flex-col items-stretch">
                <input
                  type="text"
                  inputMode="decimal"
                  spellCheck={false}
                  aria-label={['a', 'b', 'c', 'd'][i]}
                  value={covMode ? num(value, 4) : text[i]}
                  onChange={(e) => edit(i, e.target.value)}
                  className={`h-8 w-[78px] rounded-[4px] border bg-ink-950 px-2 text-right font-mono text-[13px] focus:outline-none ${invalid[i] && !covMode ? 'border-claret text-claret' : 'border-ink-500 text-paper focus:border-[var(--accent)]'}`}
                />
                {!covMode && (
                  <input type="range" min={-3} max={3} step={0.05} value={Math.max(-3, Math.min(3, value))} onChange={(e) => edit(i, e.target.value)} aria-label={`${['a', 'b', 'c', 'd'][i]} slider`} className="mt-1 w-[78px] accent-[var(--accent)]" />
                )}
              </div>
            ))}
          </div>
          <p className="mt-1.5 text-[11.5px] leading-snug text-paper-faint">
            Column one is where e₁ lands (<span style={{ color: COLOURS.e1 }}>Ae₁</span>); column two is where e₂ lands (<span style={{ color: COLOURS.e2 }}>Ae₂</span>).
          </p>

          {covMode && (
            <div className="mt-3 flex flex-col gap-2">
              {sliders.map((s) => (
                <label key={s.label} className="block">
                  <span className="label">{s.label}</span>
                  <span className="ml-2 font-mono text-[13px] text-paper">{s.symbol} = {s.value.toFixed(2)}</span>
                  <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={(e) => s.set(Number(e.target.value))} className="mt-1 w-full accent-[var(--accent)]" />
                </label>
              ))}
              <p className="text-[11.5px] leading-snug text-paper-faint">Σ = [[σ₁², ρσ₁σ₂], [ρσ₁σ₂, σ₂²]], with volatilities in any consistent unit.</p>
            </div>
          )}

          <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2.5 border-t border-ink-600 pt-3">
            <div>
              <dt className="label">Area scales by</dt>
              <dd className={`mt-0.5 font-mono text-[15px] ${eig.det < -1e-12 ? 'text-amber' : 'text-paper'}`}>{num(eig.det)}</dd>
            </div>
            <div>
              <dt className="label">Trace</dt>
              <dd className="mt-0.5 font-mono text-[15px] text-paper">{num(eig.trace)}</dd>
            </div>
            <div className="col-span-2">
              <dt className="label">Eigenvalues</dt>
              <dd className="mt-0.5 font-mono text-[15px]" style={{ color: eig.kind === 'complex' ? '#D9903D' : COLOURS.eigen }}>
                {eig.kind === 'complex'
                  ? `${num(eig.re)} ± ${num(eig.im)}i`
                  : eig.kind === 'distinct'
                    ? `λ₁ = ${num(eig.values[0])}, λ₂ = ${num(eig.values[1])}`
                    : `λ = ${num(eig.values[0])} (twice)`}
              </dd>
            </div>
          </dl>
          {Math.abs(eig.det) < 1e-9 && <p className="mt-1.5 text-[12px] text-amber">Determinant zero: the plane collapses onto {Math.max(Math.abs(a), Math.abs(b), Math.abs(c), Math.abs(d)) < 1e-12 ? 'a point' : 'a line'}, and the matrix has no inverse.</p>}
          {eig.det < -1e-9 && <p className="mt-1.5 text-[12px] text-amber">Negative determinant: areas scale by {num(Math.abs(eig.det))} and the plane is flipped over.</p>}
        </div>
      </div>

      <p className="mt-3 text-[12.5px] leading-snug text-paper-dim">{verdict}</p>
      {covMode && eig.kind === 'distinct' && (
        <p className="mt-1.5 text-[12.5px] leading-snug text-paper-dim">
          The circle becomes an ellipse whose axes lie along the eigenvectors. The long axis is the direction in which the two assets move together most: its variance is <span className="font-mono text-paper">λ₁ = {num(eig.values[0])}</span>, which is <span className="font-mono text-paper">{((eig.values[0] / (eig.values[0] + eig.values[1])) * 100).toFixed(1)}%</span> of the total variance.
        </p>
      )}
    </div>
  )
}
