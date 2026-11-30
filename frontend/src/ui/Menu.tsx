import { api } from '../api'
import { formatDuration, useGame } from '../store'
import { Button, Kbd, Sheet } from './kit'

export function Menu() {
  const state = useGame((s) => s.state)
  const close = useGame((s) => s.close)
  const leave = useGame((s) => s.leave)
  const fail = useGame((s) => s.fail)
  const toast = useGame((s) => s.toast)
  const applyState = useGame((s) => s.applyState)
  if (!state) return null
  const { profile } = state

  const exportSave = async () => {
    try {
      const save = await api.exportSave(profile.id)
      const blob = new Blob([JSON.stringify(save, null, 2)], { type: 'application/json' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `quantum-save-${profile.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.json`
      link.click()
      URL.revokeObjectURL(link.href)
      toast('good', 'Save exported', 'Keep the file somewhere safe. It can be imported from the title screen.')
    } catch (error) {
      fail(error)
    }
  }

  const advance = async (days: number) => {
    try {
      applyState(await api.advanceClock(profile.id, days))
      toast('info', `Clock advanced ${days} day${days === 1 ? '' : 's'}`, 'Reviews that have come due are waiting at your terminal.')
    } catch (error) {
      fail(error)
    }
  }

  const controls: [string, string][] = [
    ['W A S D / arrows', 'Move'], ['E', 'Talk, use, inspect'], ['T', 'Open your terminal'], ['K', 'Curriculum board'],
    ['F', 'Firm ledger'], ['Ctrl/Cmd + Enter', 'Run code'], ['Ctrl/Cmd + Shift + Enter', 'Submit for assessment'],
  ]

  return (
    <Sheet title="Paused" subtitle={`${profile.name} · ${profile.rank.name} · ${formatDuration(profile.seconds_played)} played`} onClose={close}>
      <div className="grid gap-8 p-6 md:grid-cols-2">
        <div className="flex flex-col gap-2.5">
          <Button variant="primary" size="lg" onClick={close}>Return to the office</Button>
          <Button size="lg" onClick={() => void exportSave()}>Export save to a file</Button>
          <Button size="lg" onClick={leave}>Save and return to title</Button>
          <p className="mt-2 text-[12.5px] leading-relaxed text-paper-faint">
            Progress is saved continuously: every submission, hint, draft and step you take in the office is written
            to the firm's records the moment it happens.
          </p>
          {profile.debug && (
            <div className="mt-4 rounded-md border border-amber/40 p-4">
              <div className="label !text-amber">Developer tools</div>
              <p className="mt-1 text-[12.5px] text-paper-dim">Move this save's clock forward to exercise spaced repetition. Offset: {profile.clock_offset_days} days.</p>
              <div className="mt-3 flex gap-2">
                <Button size="sm" onClick={() => void advance(1)}>+1 day</Button>
                <Button size="sm" onClick={() => void advance(3)}>+3 days</Button>
                <Button size="sm" onClick={() => void advance(7)}>+7 days</Button>
              </div>
            </div>
          )}
        </div>
        <div>
          <div className="label mb-3">Controls</div>
          <ul className="flex flex-col gap-2">
            {controls.map(([keys, action]) => (
              <li key={keys} className="flex items-center justify-between border-b border-ink-600 pb-2 text-[13.5px]">
                <span className="text-paper-dim">{action}</span>
                <Kbd>{keys}</Kbd>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </Sheet>
  )
}
