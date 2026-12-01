import { useEffect } from 'react'
import { useGame } from '../store'
import { Button, Crest, Kbd } from './kit'

/** The moments that matter: a lesson mastered, a capability the firm now has, a promotion. */
export function Celebrations() {
  const notice = useGame((s) => s.celebrations[0])
  const remaining = useGame((s) => s.celebrations.length)
  const dismiss = useGame((s) => s.dismissCelebration)

  useEffect(() => {
    if (!notice) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Enter' || event.key === ' ' || event.key === 'Escape') {
        event.preventDefault()
        event.stopPropagation()
        dismiss()
      }
    }
    window.addEventListener('keydown', onKey, true)
    return () => window.removeEventListener('keydown', onKey, true)
  }, [notice, dismiss])

  if (!notice) return null
  const content = {
    lesson_mastered: {
      label: 'Lesson mastered',
      title: notice.title ?? '',
      body: 'These concepts are now on your review schedule. They will come back, in new contexts, until they stay.',
    },
    capability: {
      label: 'The firm can now do something it could not',
      title: notice.name ?? '',
      body: notice.description ?? '',
    },
    promotion: {
      label: 'Promotion',
      title: notice.rank ?? '',
      body: 'Earned through mastery, not points. The briefs you receive from here assume more of you.',
    },
    stage_complete: {
      label: `Stage ${notice.stage} complete`,
      title: notice.name ?? '',
      body: 'Every module and capstone in this stage is mastered. Eleanor Vale would like a word in the Boardroom.',
    },
    stage_signed_off: {
      label: `Stage ${notice.stage} signed off`,
      title: notice.name ?? '',
      body: `Signed by Eleanor Vale, Managing Partner.${notice.xp ? ` +${notice.xp} XP.` : ''} The firm's next stage is open to you.`,
    },
    stage: { label: '', title: '', body: '' },
  }[notice.kind]

  return (
    <div className="absolute inset-0 z-[60] flex animate-fade items-center justify-center bg-ink-950/75 backdrop-blur-[2px]" key={`${notice.kind}-${notice.title ?? notice.name ?? notice.rank}`}>
      <div className="panel ticks w-[520px] animate-rise px-9 py-8 text-center shadow-[0_30px_80px_-20px_rgba(0,0,0,0.9)]" style={{ '--accent': '#E6C680' } as React.CSSProperties}>
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full border border-brass-deep bg-ink-900 animate-glow">
          <Crest size={30} />
        </div>
        <div className="label !text-brass">{content.label}</div>
        <h2 className="mt-2 font-display text-[30px] leading-tight font-medium">{content.title}</h2>
        <div className="hairline mx-auto my-4 w-48" />
        <p className="text-[14.5px] leading-relaxed text-paper-dim">{content.body}</p>
        {notice.kind === 'lesson_mastered' && notice.concepts && notice.concepts.length > 0 && (
          <div className="mt-4 flex flex-wrap justify-center gap-1.5">
            {notice.concepts.map((name) => (
              <span key={name} className="rounded-[4px] border border-verdigris/40 px-2 py-0.5 text-[11.5px] text-verdigris">{name}</span>
            ))}
          </div>
        )}
        <Button variant="primary" size="lg" className="mt-6" onClick={dismiss} autoFocus>
          {remaining > 1 ? 'Next' : 'Continue'} <Kbd>Enter</Kbd>
        </Button>
      </div>
    </div>
  )
}
