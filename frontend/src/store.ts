import { create } from 'zustand'
import { api, ApiError, type Curriculum, type DialogLine, type GameState, type Notice } from './api'

export type Overlay =
  | { kind: 'workstation'; lessonId?: string; drillId?: string }
  | { kind: 'curriculum' }
  | { kind: 'firm' }
  | { kind: 'menu' }
  | null

export interface Toast { id: number; tone: 'info' | 'good' | 'warn' | 'bad'; title: string; body?: string }
export interface DialogState { lines: DialogLine[]; onDone?: () => void }

interface Store {
  screen: 'title' | 'world'
  curriculum: Curriculum | null
  state: GameState | null
  overlay: Overlay
  dialog: DialogState | null
  prompt: string | null
  toasts: Toast[]
  celebrations: Notice[]
  focus: { lessonId: string | null; challengeId: string | null }
  bootError: string | null

  boot: () => Promise<void>
  enter: (profileId: number) => Promise<void>
  begin: (name: string) => Promise<void>
  leave: () => void
  applyState: (state: GameState) => void
  refresh: () => Promise<void>
  open: (overlay: Overlay) => void
  close: () => void
  say: (lines: DialogLine[], onDone?: () => void) => void
  endDialog: () => void
  setPrompt: (prompt: string | null) => void
  toast: (tone: Toast['tone'], title: string, body?: string) => void
  dismissToast: (id: number) => void
  dismissCelebration: () => void
  setFocus: (lessonId: string | null, challengeId: string | null) => void
  fail: (error: unknown) => void
}

let toastId = 0

export const useGame = create<Store>((set, get) => ({
  screen: 'title',
  curriculum: null,
  state: null,
  overlay: null,
  dialog: null,
  prompt: null,
  toasts: [],
  celebrations: [],
  focus: { lessonId: null, challengeId: null },
  bootError: null,

  boot: async () => {
    try {
      set({ curriculum: await api.curriculum(), bootError: null })
    } catch (error) {
      set({ bootError: error instanceof Error ? error.message : String(error) })
    }
  },

  enter: async (profileId) => {
    const state = await api.state(profileId)
    set({ state, screen: 'world', overlay: null, dialog: null, celebrations: [] })
  },

  begin: async (name) => {
    const state = await api.createProfile(name)
    set({ state, screen: 'world', overlay: null, dialog: null, celebrations: [] })
  },

  leave: () => set({ screen: 'title', state: null, overlay: null, dialog: null, prompt: null, celebrations: [] }),

  applyState: (state) => {
    const stageLabels: Record<string, string> = { understand: 'Understand', explore: 'Explore' }
    const celebrations = [...get().celebrations]
    for (const notice of state.notices ?? []) {
      if (notice.kind === 'stage') {
        const label = stageLabels[notice.stage ?? ''] ?? notice.stage
        get().toast('good', `${label} complete`, notice.xp ? `+${notice.xp} XP` : 'No XP for a skipped stage')
      } else {
        celebrations.push(notice)
      }
    }
    set({ state, celebrations })
  },

  refresh: async () => {
    const id = get().state?.profile.id
    if (id != null) get().applyState(await api.state(id))
  },

  open: (overlay) => set({ overlay, prompt: null }),
  close: () => set({ overlay: null }),

  say: (lines, onDone) => set({ dialog: { lines, onDone }, prompt: null }),
  endDialog: () => {
    const done = get().dialog?.onDone
    set({ dialog: null })
    done?.()
  },

  setPrompt: (prompt) => {
    if (get().prompt !== prompt) set({ prompt })
  },

  toast: (tone, title, body) => {
    const id = ++toastId
    set({ toasts: [...get().toasts.slice(-3), { id, tone, title, body }] })
    window.setTimeout(() => get().dismissToast(id), tone === 'bad' ? 7000 : 4200)
  },
  dismissToast: (id) => set({ toasts: get().toasts.filter((t) => t.id !== id) }),
  dismissCelebration: () => set({ celebrations: get().celebrations.slice(1) }),
  setFocus: (lessonId, challengeId) => set({ focus: { lessonId, challengeId } }),

  fail: (error) => {
    const message = error instanceof ApiError || error instanceof Error ? error.message : String(error)
    get().toast('bad', 'Something went wrong', message)
  },
}))

/** Lookup helpers shared by the world and the interface. */
export function castName(curriculum: Curriculum | null, id: string | null | undefined, playerName = 'You'): string {
  if (!id) return ''
  if (id === 'player') return playerName
  return curriculum?.cast.find((c) => c.id === id)?.name ?? id
}

export function trackOf(curriculum: Curriculum | null, moduleId: string) {
  return curriculum?.tracks.find((t) => t.modules.some((m) => m.id === moduleId)) ?? null
}

export function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  return hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`
}

if (import.meta.env.DEV) {
  // Handy in the browser console while developing: __quantum.getState()
  ;(window as unknown as { __quantum: typeof useGame }).__quantum = useGame
}
