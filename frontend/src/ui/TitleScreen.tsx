import { useEffect, useRef, useState } from 'react'
import { api, type ProfileSummary } from '../api'
import { formatDuration, useGame } from '../store'
import { Button, Crest, Spinner } from './kit'

function Skyline() {
  // A slow price path drawn behind the title: the one piece of motion on this screen.
  const points = [0, 6, 3, 12, 9, 20, 15, 13, 24, 31, 27, 39, 34, 30, 44, 52, 49, 61, 57, 70, 66, 62, 78, 88, 84, 96]
  const d = points.map((y, i) => `${i === 0 ? 'M' : 'L'}${(i / (points.length - 1)) * 1000},${300 - y * 2.7}`).join(' ')
  return (
    <svg viewBox="0 0 1000 320" preserveAspectRatio="none" className="pointer-events-none absolute inset-x-0 bottom-0 h-[58%] w-full opacity-[0.22]" aria-hidden>
      <defs>
        <linearGradient id="fade" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#C9A45C" stopOpacity="0.5" />
          <stop offset="1" stopColor="#C9A45C" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`${d} L1000,320 L0,320 Z`} fill="url(#fade)" />
      <path d={d} fill="none" stroke="#E6C680" strokeWidth="1.6" vectorEffect="non-scaling-stroke" pathLength={1} strokeDasharray="1" strokeDashoffset="1">
        <animate attributeName="stroke-dashoffset" from="1" to="0" dur="3.2s" fill="freeze" calcMode="spline" keySplines="0.22 0.8 0.24 1" keyTimes="0;1" />
      </path>
    </svg>
  )
}

export function TitleScreen() {
  const curriculum = useGame((s) => s.curriculum)
  const bootError = useGame((s) => s.bootError)
  const boot = useGame((s) => s.boot)
  const enter = useGame((s) => s.enter)
  const begin = useGame((s) => s.begin)
  const fail = useGame((s) => s.fail)
  const toast = useGame((s) => s.toast)
  const [profiles, setProfiles] = useState<ProfileSummary[] | null>(null)
  const [health, setHealth] = useState<{ sandbox: string; libraries: string[] } | null>(null)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  const load = () => {
    api.profiles().then(setProfiles).catch(() => setProfiles([]))
    api.health().then(setHealth).catch(() => setHealth(null))
  }
  useEffect(load, [curriculum])

  const start = async () => {
    if (!name.trim() || busy) return
    setBusy(true)
    try {
      await begin(name.trim())
    } catch (error) {
      fail(error)
    } finally {
      setBusy(false)
    }
  }

  const importSave = async (file: File) => {
    try {
      const state = await api.importSave(JSON.parse(await file.text()))
      toast('good', 'Save imported', state.profile.name)
      load()
    } catch (error) {
      fail(error)
    }
  }

  return (
    <div className="ledger-bg absolute inset-0 overflow-y-auto">
      <Skyline />
      <div className="relative mx-auto grid min-h-full max-w-[1240px] grid-cols-1 items-center gap-12 px-10 py-12 lg:grid-cols-[1.15fr_0.85fr]">
        <section className="animate-rise">
          <div className="mb-8 flex items-center gap-3">
            <Crest size={40} />
            <div>
              <div className="font-display text-[19px] leading-none">{curriculum?.firm.name ?? 'Vale & Harrow Private Wealth'}</div>
              <div className="label mt-1.5">Level 3 · After hours</div>
            </div>
          </div>
          <h1 className="font-display text-[104px] leading-[0.92] font-medium tracking-[-0.03em] text-paper">
            QUANTUM
          </h1>
          <div className="hairline my-6 max-w-[520px]" />
          <p className="font-display text-[26px] leading-snug text-brass-bright">The Quantitative Investment Lab</p>
          <p className="mt-5 max-w-[540px] text-[16px] leading-relaxed text-paper-dim">
            You are the firm's first quantitative technology specialist. You have a converted storeroom, a computer,
            and a managing partner who needs convincing. Everything you build, you build in real Python, and the
            firm keeps what works.
          </p>
          {curriculum && (
            <dl className="mt-9 flex gap-9">
              {[
                [curriculum.tracks.length, 'tracks'],
                [curriculum.totals.modules, 'modules'],
                [curriculum.totals.lessons, 'lessons mapped'],
                [curriculum.totals.authored_challenges, 'challenges playable'],
              ].map(([value, label]) => (
                <div key={label}>
                  <dt className="font-mono text-[26px] font-medium text-paper">{value}</dt>
                  <dd className="label mt-1">{label}</dd>
                </div>
              ))}
            </dl>
          )}
        </section>

        <section className="panel ticks animate-rise p-6 [animation-delay:120ms]">
          {bootError ? (
            <div>
              <h2 className="font-display text-[20px] text-claret">The game server is not answering</h2>
              <p className="mt-2 text-[14px] text-paper-dim">{bootError}</p>
              <p className="mt-3 text-[13px] text-paper-faint">Start it from the project folder with <code className="font-mono text-brass-bright">./dev.sh</code> (macOS and Linux) or <code className="font-mono text-brass-bright">dev.cmd</code> (Windows), then try again.</p>
              <Button className="mt-5" variant="primary" onClick={() => void boot()}>Try again</Button>
            </div>
          ) : (
            <>
              <h2 className="label mb-3">Continue</h2>
              {profiles === null ? (
                <Spinner label="Reading saves" />
              ) : profiles.length === 0 ? (
                <p className="text-[14px] text-paper-faint">No saves yet. Sign the register below to begin.</p>
              ) : (
                <ul className="flex max-h-[260px] flex-col gap-2 overflow-y-auto pr-1">
                  {profiles.map((profile) => (
                    <li key={profile.id} className="group flex items-center gap-3 rounded-md border border-ink-600 bg-ink-700/50 px-4 py-3 transition-colors hover:border-brass-deep">
                      <button className="min-w-0 flex-1 text-left" onClick={() => void enter(profile.id).catch(fail)}>
                        <div className="truncate font-display text-[18px] leading-tight">{profile.name}</div>
                        <div className="mt-1 flex flex-wrap gap-x-3 font-mono text-[11.5px] text-paper-dim">
                          <span className="text-brass-bright">{profile.rank}</span>
                          <span>{profile.xp.toLocaleString()} XP</span>
                          <span>{profile.lessons_mastered} mastered</span>
                          <span>{formatDuration(profile.seconds_played)}</span>
                        </div>
                      </button>
                      {confirmDelete === profile.id ? (
                        <span className="flex items-center gap-1.5">
                          <Button size="sm" variant="danger" onClick={() => void api.deleteProfile(profile.id).then(() => { setConfirmDelete(null); load() }).catch(fail)}>Delete</Button>
                          <Button size="sm" variant="quiet" onClick={() => setConfirmDelete(null)}>Keep</Button>
                        </span>
                      ) : (
                        <>
                          <Button size="sm" variant="quiet" className="opacity-0 group-hover:opacity-100 focus-visible:opacity-100" onClick={() => setConfirmDelete(profile.id)} aria-label={`Delete save ${profile.name}`}>Delete</Button>
                          <Button size="sm" variant="primary" onClick={() => void enter(profile.id).catch(fail)}>Continue</Button>
                        </>
                      )}
                    </li>
                  ))}
                </ul>
              )}

              <div className="hairline my-6" />
              <h2 className="label mb-3">New game</h2>
              <form className="flex gap-2" onSubmit={(event) => { event.preventDefault(); void start() }}>
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  maxLength={60}
                  placeholder="Your name, as it will appear on the door"
                  aria-label="Your name"
                  className="h-11 min-w-0 flex-1 rounded-[5px] border border-ink-500 bg-ink-900 px-3 text-[14px] text-paper placeholder:text-paper-faint focus:border-brass focus:outline-none"
                />
                <Button type="submit" variant="primary" size="lg" disabled={!name.trim() || busy}>Begin</Button>
              </form>
              <div className="mt-4 flex items-center justify-between">
                <Button size="sm" variant="quiet" onClick={() => fileInput.current?.click()}>Import a save file</Button>
                <input ref={fileInput} type="file" accept="application/json,.json" className="hidden" onChange={(event) => { const file = event.target.files?.[0]; if (file) void importSave(file); event.target.value = '' }} />
                {health && (
                  <span className="font-mono text-[10.5px] text-paper-faint" title={`Sandbox: ${health.sandbox}`}>
                    Python sandbox ready · {health.libraries.join(' ')}
                  </span>
                )}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
