import { lazy, Suspense, useEffect } from 'react'
import { api } from './api'
import { useGame } from './store'
import { Celebrations } from './ui/Celebrations'
import { Dialog } from './ui/Dialog'
import { FirmPanel } from './ui/FirmPanel'
import { Hud } from './ui/Hud'
import { Menu } from './ui/Menu'
import { SkillTree } from './ui/SkillTree'
import { TitleScreen } from './ui/TitleScreen'
import { Toasts } from './ui/Toasts'

// The world (Phaser) and the workstation (Monaco) are the two heavy parts. Loading them on demand
// keeps the title screen instant.
const PhaserGame = lazy(() => import('./game/PhaserGame').then((m) => ({ default: m.PhaserGame })))
const Workstation = lazy(() => import('./ui/Workstation').then((m) => ({ default: m.Workstation })))

function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null
  if (!element) return false
  return element.tagName === 'INPUT' || element.tagName === 'TEXTAREA' || element.isContentEditable || !!element.closest?.('.monaco-editor')
}

export function App() {
  const screen = useGame((s) => s.screen)
  const overlay = useGame((s) => s.overlay)
  const boot = useGame((s) => s.boot)

  useEffect(() => {
    void boot()
  }, [boot])

  // Global shortcuts. They never fire while the player is typing or in conversation.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const game = useGame.getState()
      if (game.screen !== 'world' || game.dialog || game.celebrations.length > 0) return
      if (event.metaKey || event.ctrlKey || event.altKey) return
      if (event.key === 'Escape') {
        if (game.overlay === null) game.open({ kind: 'menu' })
        else if (game.overlay.kind !== 'workstation' || !isTyping(event.target)) game.close()
        event.preventDefault()
        return
      }
      if (game.overlay !== null || isTyping(event.target)) return
      const key = event.key.toLowerCase()
      if (key === 't' || key === 'tab') {
        event.preventDefault()
        game.open({ kind: 'workstation' })
      } else if (key === 'k') game.open({ kind: 'curriculum' })
      else if (key === 'f') game.open({ kind: 'firm' })
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // Time on task: a heartbeat every 30 seconds while the game is visible.
  useEffect(() => {
    if (screen !== 'world') return
    const timer = window.setInterval(() => {
      const game = useGame.getState()
      const id = game.state?.profile.id
      if (id == null || document.hidden) return
      void api.heartbeat(id, 30, game.focus.lessonId, game.focus.challengeId).catch(() => undefined)
    }, 30_000)
    return () => window.clearInterval(timer)
  }, [screen])

  if (screen === 'title') {
    return (
      <div className="relative h-full w-full overflow-hidden">
        <TitleScreen />
        <Toasts />
      </div>
    )
  }

  return (
    <div className="relative h-full w-full overflow-hidden bg-ink-950">
      <Suspense fallback={null}>
        <PhaserGame />
      </Suspense>
      <Hud />
      <Dialog />
      <Suspense fallback={<div className="absolute inset-0 z-40 flex items-center justify-center bg-ink-900 text-[13px] text-paper-dim">Starting your terminal</div>}>
        {overlay?.kind === 'workstation' && <Workstation />}
      </Suspense>
      {overlay?.kind === 'curriculum' && <SkillTree />}
      {overlay?.kind === 'firm' && <FirmPanel />}
      {overlay?.kind === 'menu' && <Menu />}
      <Celebrations />
      <Toasts />
    </div>
  )
}
