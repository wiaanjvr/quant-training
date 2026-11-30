import { useMemo, useState } from 'react'
import type { ModuleInfo } from '../api'
import { useGame } from '../store'
import { Button, Meter, Sheet, Tag } from './kit'

const NODE_W = 150
const NODE_H = 48
const COL_GAP = 18
const ROW_GAP = 30
const SLOT = NODE_H + 8
const HEADER = 44

interface Placed { module: ModuleInfo; track: string; colour: string; x: number; y: number; depth: number }

/** Modules laid out as a dependency graph: tracks across, prerequisite depth downwards. */
function useLayout() {
  const curriculum = useGame((s) => s.curriculum)!
  return useMemo(() => {
    const modules = new Map<string, { module: ModuleInfo; track: string; colour: string }>()
    curriculum.tracks.forEach((track) => track.modules.forEach((module) => modules.set(module.id, { module, track: track.id, colour: track.colour })))
    const depthOf = new Map<string, number>()
    const depth = (id: string): number => {
      if (depthOf.has(id)) return depthOf.get(id)!
      const entry = modules.get(id)
      const value = entry && entry.module.requires.length > 0 ? 1 + Math.max(...entry.module.requires.map(depth)) : 0
      depthOf.set(id, value)
      return value
    }
    modules.forEach((_, id) => depth(id))
    const maxDepth = Math.max(0, ...depthOf.values())
    const trackIds = curriculum.tracks.map((t) => t.id)
    // how many modules share each (depth, track) cell decides the height of each row
    const rowSlots = Array.from({ length: maxDepth + 1 }, (_, d) =>
      Math.max(1, ...trackIds.map((t) => [...modules.values()].filter((m) => m.track === t && depthOf.get(m.module.id) === d).length)))
    const rowTop: number[] = []
    let y = HEADER
    rowSlots.forEach((slots) => {
      rowTop.push(y)
      y += slots * SLOT + ROW_GAP
    })
    const placed = new Map<string, Placed>()
    trackIds.forEach((trackId, column) => {
      for (let d = 0; d <= maxDepth; d++) {
        const cell = [...modules.values()].filter((m) => m.track === trackId && depthOf.get(m.module.id) === d)
        const offset = ((rowSlots[d] - cell.length) * SLOT) / 2
        cell.forEach((entry, index) => {
          placed.set(entry.module.id, {
            ...entry, depth: d, x: column * (NODE_W + COL_GAP), y: rowTop[d] + offset + index * SLOT,
          })
        })
      }
    })
    const edges: { from: string; to: string }[] = []
    modules.forEach(({ module }) => module.requires.forEach((required) => edges.push({ from: required, to: module.id })))
    return { placed, edges, width: trackIds.length * (NODE_W + COL_GAP) - COL_GAP, height: y }
  }, [curriculum])
}

export function SkillTree() {
  const curriculum = useGame((s) => s.curriculum)!
  const state = useGame((s) => s.state)!
  const close = useGame((s) => s.close)
  const open = useGame((s) => s.open)
  const { placed, edges, width, height } = useLayout()
  const firstOpen = [...placed.values()].find((p) => state.modules[p.module.id]?.lessons_authored > 0)?.module.id ?? 'A1'
  const [selected, setSelected] = useState<string>(firstOpen)
  const [hovered, setHovered] = useState<string | null>(null)
  const focus = hovered ?? selected
  const current = placed.get(selected)
  const ranks = Object.fromEntries(curriculum.ranks.map((r) => [r.tier, r.name]))

  const status = (id: string) => {
    const info = state.modules[id]
    if (!info) return 'locked'
    if (info.mastered) return 'mastered'
    if (!info.available) return 'locked'
    return info.lessons_authored > 0 ? 'open' : 'planned'
  }

  return (
    <Sheet
      wide
      title="Curriculum board"
      subtitle={`${curriculum.totals.modules} modules · ${curriculum.totals.lessons} lessons · ${curriculum.totals.concepts.toLocaleString()} concepts. Modules open when their prerequisites are mastered.`}
      onClose={close}
    >
      <div className="grid h-full min-h-0 grid-cols-[minmax(0,1fr)_390px]">
        <div className="min-h-0 overflow-auto p-5">
          <div className="relative mx-auto" style={{ width, height }}>
            {curriculum.tracks.map((track, column) => (
              <div key={track.id} className="absolute top-0 flex items-center gap-2" style={{ left: column * (NODE_W + COL_GAP), width: NODE_W }}>
                <span className="h-2 w-2 rounded-full" style={{ background: track.colour }} />
                <span className="label !text-paper-dim">{track.short}</span>
              </div>
            ))}
            <svg className="pointer-events-none absolute inset-0" width={width} height={height} aria-hidden>
              {edges.map(({ from, to }) => {
                const a = placed.get(from)
                const b = placed.get(to)
                if (!a || !b) return null
                const x1 = a.x + NODE_W / 2
                const y1 = a.y + NODE_H
                const x2 = b.x + NODE_W / 2
                const y2 = b.y
                const mid = (y1 + y2) / 2
                const incoming = to === focus
                const outgoing = from === focus
                return (
                  <path
                    key={`${from}-${to}`}
                    d={`M${x1},${y1} C${x1},${mid} ${x2},${mid} ${x2},${y2}`}
                    fill="none"
                    stroke={incoming ? '#E6C680' : outgoing ? '#4FA89A' : '#33404F'}
                    strokeWidth={incoming || outgoing ? 1.8 : 1}
                    opacity={incoming || outgoing ? 0.95 : 0.34}
                  />
                )
              })}
            </svg>
            {[...placed.values()].map((node) => {
              const info = state.modules[node.module.id]
              const kind = status(node.module.id)
              const active = selected === node.module.id
              const progress = info && info.lessons_total > 0 ? info.lessons_mastered / info.lessons_total : 0
              return (
                <button
                  key={node.module.id}
                  onClick={() => setSelected(node.module.id)}
                  onMouseEnter={() => setHovered(node.module.id)}
                  onMouseLeave={() => setHovered(null)}
                  className={`absolute overflow-hidden rounded-[6px] border px-2.5 py-1.5 text-left transition-[border-color,background-color,opacity] duration-150 ${
                    kind === 'locked' ? 'border-ink-600 bg-ink-800 opacity-80 hover:opacity-100'
                    : kind === 'planned' ? 'border-dashed border-ink-500 bg-ink-800'
                    : 'bg-ink-700'
                  } ${active ? 'ring-1 ring-brass-bright' : ''}`}
                  style={{
                    left: node.x, top: node.y, width: NODE_W, height: NODE_H,
                    borderColor: kind === 'mastered' ? '#C9A45C' : kind === 'open' ? node.colour : undefined,
                  }}
                >
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-[10.5px] font-semibold" style={{ color: node.colour }}>{node.module.id}</span>
                    {kind === 'mastered' && <span className="text-[10px] text-brass-bright">✓</span>}
                    {kind === 'open' && <span className="h-1.5 w-1.5 animate-glow rounded-full" style={{ background: node.colour }} />}
                    <span className="ml-auto font-mono text-[9.5px] text-paper-faint">{info ? `${info.lessons_mastered}/${info.lessons_total}` : ''}</span>
                  </div>
                  <div className="mt-0.5 truncate text-[11.5px] leading-tight font-medium text-paper">{node.module.name}</div>
                  <div className="absolute inset-x-0 bottom-0 h-[3px] bg-ink-600">
                    <div className="h-full" style={{ width: `${progress * 100}%`, background: node.colour }} />
                  </div>
                </button>
              )
            })}
          </div>
        </div>

        {current && (
          <aside className="min-h-0 overflow-y-auto border-l border-ink-600 bg-ink-900/60 p-5" style={{ '--accent': current.colour } as React.CSSProperties}>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[13px] font-semibold" style={{ color: current.colour }}>{current.module.id}</span>
              <Tag>{ranks[current.module.tier] ?? `Tier ${current.module.tier}`}</Tag>
              <Tag>Stage {current.module.stage}</Tag>
            </div>
            <h3 className="mt-2 font-display text-[23px] leading-tight font-medium">{current.module.name}</h3>
            <p className="mt-2 text-[13.5px] leading-relaxed text-paper-dim">{current.module.summary}</p>
            {current.module.outcome && (
              <p className="mt-3 border-l-2 border-[var(--accent)] pl-3 text-[13px] leading-relaxed text-paper">{current.module.outcome}</p>
            )}
            <div className="mt-4 flex flex-wrap items-center gap-1.5 text-[12px] text-paper-faint">
              <span className="label mr-1">Requires</span>
              {current.module.requires.length === 0 ? <span>nothing: start here</span> : current.module.requires.map((id) => (
                <button key={id} onClick={() => setSelected(id)} className={`rounded-[4px] border px-1.5 py-px font-mono text-[11px] ${state.modules[id]?.mastered ? 'border-verdigris/50 text-verdigris' : 'border-ink-500 text-paper-dim hover:text-paper'}`}>
                  {id}{state.modules[id]?.mastered ? ' ✓' : ''}
                </button>
              ))}
            </div>
            <div className="mt-1.5 text-[12px] text-paper-faint">
              <span className="label mr-2">Briefs</span>
              {current.module.independence}: {curriculum.independence[current.module.independence]}
            </div>
            <Meter className="mt-4" value={state.modules[current.module.id] ? state.modules[current.module.id].lessons_mastered / Math.max(1, state.modules[current.module.id].lessons_total) : 0} />

            <div className="label mt-5 mb-2">Lessons</div>
            <ol className="flex flex-col gap-1.5">
              {current.module.lessons.map((lesson) => {
                const progress = state.lessons[lesson.id]
                const lessonStatus = progress?.status ?? 'planned'
                const playable = lessonStatus === 'active' || lessonStatus === 'mastered'
                return (
                  <li key={lesson.id} className={`rounded-[5px] border px-3 py-2 ${lessonStatus === 'mastered' ? 'border-verdigris/40' : lessonStatus === 'active' || lessonStatus === 'available' ? 'border-[var(--accent)]' : 'border-ink-600'}`}>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[10.5px] text-paper-faint">{lesson.id}</span>
                      {lesson.kind !== 'lesson' && <Tag tone={lesson.kind === 'boss' ? 'warn' : 'accent'}>{lesson.kind}</Tag>}
                      <span className="ml-auto text-[10.5px] tracking-wide text-paper-faint uppercase">
                        {lessonStatus === 'planned' ? `Milestone ${lesson.milestone}` : lessonStatus}
                      </span>
                    </div>
                    <div className={`mt-0.5 text-[13px] leading-snug font-medium ${lessonStatus === 'planned' || lessonStatus === 'locked' ? 'text-paper-dim' : 'text-paper'}`}>{lesson.name}</div>
                    {lesson.context && <p className="mt-1 text-[12px] leading-snug text-paper-faint">{lesson.context}</p>}
                    {lesson.concepts.length > 0 && (
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {lesson.concepts.map((concept) => {
                          const mastery = state.concepts[concept.id]
                          return (
                            <span key={concept.id} title={mastery ? `${mastery.state}${mastery.weak ? ', flagged weak' : ''}` : 'not yet met'}
                              className={`rounded-[3px] border px-1.5 py-px text-[10.5px] ${mastery?.weak ? 'border-amber/50 text-amber' : mastery?.state === 'mastered' ? 'border-verdigris/50 text-verdigris' : mastery ? 'border-ink-500 text-paper-dim' : 'border-ink-600 text-paper-faint'}`}>
                              {concept.name}
                            </span>
                          )
                        })}
                      </div>
                    )}
                    {playable && (
                      <Button size="sm" className="mt-2" onClick={() => open({ kind: 'workstation', lessonId: lesson.id })}>{lessonStatus === 'mastered' ? 'Revisit' : 'Open at the terminal'}</Button>
                    )}
                  </li>
                )
              })}
            </ol>
          </aside>
        )}
      </div>
    </Sheet>
  )
}
