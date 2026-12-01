// What happens when the player presses E. The scene finds the target; this module decides the outcome.

import { api, type Curriculum, type DialogLine, type GameState } from '../api'
import { castName, useGame } from '../store'
import type { Interactable } from './layout'

const pick = <T,>(items: T[]): T => items[Math.floor(Math.random() * items.length)]

/** Which lesson, if any, a colleague currently has business with the player about. */
export function npcBusiness(curriculum: Curriculum, state: GameState, npcId: string) {
  const lessons = Object.values(curriculum.lessons).filter((l) => l.npc === npcId)
  const withStatus = lessons.map((l) => ({ lesson: l, status: state.lessons[l.id]?.status ?? 'planned' }))
  const debrief = withStatus.find(
    (e) => e.status === 'mastered' && e.lesson.debrief.length > 0 && !state.profile.flags[`debrief:${e.lesson.id}`],
  )
  if (debrief) return { kind: 'debrief' as const, lesson: debrief.lesson }
  const available = withStatus.find((e) => e.status === 'available')
  if (available) return { kind: 'ticket' as const, lesson: available.lesson }
  const active = withStatus.find((e) => e.status === 'active')
  if (active) return { kind: 'waiting' as const, lesson: active.lesson }
  return null
}

/** A firm stage whose work is complete and which the Managing Partner has not yet signed off. */
export function stageAwaitingSignOff(state: GameState) {
  return (state.stages ?? []).find((s) => s.complete && !s.signed_off) ?? null
}

function signOffLines(curriculum: Curriculum, stageId: number): DialogLine[] {
  const stage = curriculum.stages.find((s) => s.id === stageId)
  if (stage?.sign_off?.length) return stage.sign_off
  return [
    { who: 'eleanor', text: `${stage?.name ?? 'This stage'} is complete. I have read the work, and it stands up.` },
    { who: 'eleanor', text: 'Consider it signed off. The next stage is yours.' },
  ]
}

async function talkTo(npcId: string) {
  const game = useGame.getState()
  const { curriculum, state } = game
  if (!curriculum || !state) return
  const pid = state.profile.id

  const awaiting = npcId === 'eleanor' ? stageAwaitingSignOff(state) : null
  if (awaiting) {
    game.say(signOffLines(curriculum, awaiting.id), async () => {
      try {
        useGame.getState().applyState(await api.signOffStage(pid, awaiting.id))
      } catch (error) {
        useGame.getState().fail(error)
      }
    })
    return
  }

  const business = npcBusiness(curriculum, state, npcId)

  if (business?.kind === 'debrief') {
    const lesson = business.lesson
    game.say(lesson.debrief, async () => {
      try {
        useGame.getState().applyState(await api.setFlag(pid, `debrief:${lesson.id}`))
      } catch (error) {
        useGame.getState().fail(error)
      }
    })
    return
  }
  if (business?.kind === 'ticket') {
    const lesson = business.lesson
    game.say(lesson.dialog, async () => {
      try {
        const next = await api.accept(pid, lesson.id)
        const now = useGame.getState()
        now.applyState(next)
        now.toast('info', 'New ticket on your terminal', lesson.ticket.subject)
      } catch (error) {
        useGame.getState().fail(error)
      }
    })
    return
  }
  if (business?.kind === 'waiting') {
    game.say([
      { who: npcId, text: `"${business.lesson.ticket.subject}" is on your terminal. Come and find me when it is done.` },
    ])
    return
  }
  const member = curriculum.cast.find((c) => c.id === npcId)
  const line = member?.idle?.length ? pick(member.idle) : 'Good to see you.'
  game.say([{ who: npcId, text: line }])
}

export function interact(target: Interactable) {
  const game = useGame.getState()
  const { curriculum, state } = game
  if (!curriculum || !state) return
  switch (target.kind) {
    case 'npc':
      void talkTo(target.id)
      break
    case 'terminal':
      game.open({ kind: 'workstation' })
      break
    case 'whiteboard':
      game.open({ kind: 'curriculum' })
      break
    case 'ledger':
      game.open({ kind: 'firm' })
      break
    case 'capability': {
      const capability = state.capabilities.find((c) => c.id === target.capability)
      if (capability) game.toast('info', capability.name, capability.description)
      break
    }
    case 'door': {
      const location = curriculum.locations.find((l) => l.id === target.id)
      if (!location) break
      const stage = curriculum.stages.find((s) => s.id === location.opens_stage)
      const reached = state.profile.stage.id >= location.opens_stage
      game.toast(
        'info',
        location.name,
        reached
          ? 'Being fitted out. This room opens when the first work set here arrives.'
          : `Sealed. Opens at Stage ${location.opens_stage}: ${stage?.name ?? ''}.`,
      )
      break
    }
  }
}

/** The first time a save enters the office, Eleanor sets the terms. */
export function playIntroIfNeeded() {
  const game = useGame.getState()
  const { curriculum, state } = game
  if (!curriculum || !state || state.profile.flags.intro || !curriculum.intro?.length) return
  const pid = state.profile.id
  game.say(curriculum.intro, async () => {
    try {
      useGame.getState().applyState(await api.setFlag(pid, 'intro'))
    } catch (error) {
      useGame.getState().fail(error)
    }
  })
}

/** One line telling the player what to do next. Never more than one thing. */
export function objective(curriculum: Curriculum, state: GameState): { text: string; detail?: string } {
  const lessons = Object.values(curriculum.lessons)
  const statusOf = (id: string) => state.lessons[id]?.status
  const active = lessons.find((l) => statusOf(l.id) === 'active')
  if (active) {
    const stages = state.lessons[active.id].stages
    const next = active.stages.find((s) => !stages[s.id]?.done)
    return { text: `${active.id}  ${active.title}`, detail: next ? `Next: ${next.label}, at your terminal` : 'At your terminal' }
  }
  const debrief = lessons.find(
    (l) => statusOf(l.id) === 'mastered' && l.debrief.length > 0 && !state.profile.flags[`debrief:${l.id}`],
  )
  if (debrief) {
    return { text: `Report back to ${castName(curriculum, debrief.npc)}`, detail: `${debrief.title} is finished` }
  }
  const awaiting = stageAwaitingSignOff(state)
  if (awaiting) {
    return { text: `See ${castName(curriculum, 'eleanor')} in the Boardroom`, detail: `Stage ${awaiting.id} sign-off: ${awaiting.name}` }
  }
  const available = lessons.find((l) => statusOf(l.id) === 'available')
  if (available) {
    const location = curriculum.locations.find((l) => l.id === available.location)
    const where = available.npc === 'dev' ? 'the atrium, outside the Quant Corner' : location?.name ?? ''
    return { text: `Speak to ${castName(curriculum, available.npc)}`, detail: where }
  }
  if (state.reviews.length > 0) {
    return { text: `${state.reviews.length} review${state.reviews.length === 1 ? '' : 's'} waiting`, detail: 'At your terminal' }
  }
  return { text: 'All current work is complete', detail: 'New tickets arrive as the curriculum grows' }
}
