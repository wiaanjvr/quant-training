import { useGame } from '../store'

const TONES = {
  info: 'border-ink-500',
  good: 'border-verdigris/60',
  warn: 'border-amber/60',
  bad: 'border-claret/70',
}
const DOTS = { info: 'bg-brass', good: 'bg-verdigris', warn: 'bg-amber', bad: 'bg-claret' }

export function Toasts() {
  const toasts = useGame((s) => s.toasts)
  const dismiss = useGame((s) => s.dismissToast)
  return (
    <div className="pointer-events-none absolute top-20 right-5 z-[70] flex w-[340px] flex-col gap-2" aria-live="polite">
      {toasts.map((toast) => (
        <button
          key={toast.id}
          onClick={() => dismiss(toast.id)}
          className={`pointer-events-auto animate-rise rounded-md border bg-ink-800/95 px-4 py-3 text-left shadow-xl backdrop-blur ${TONES[toast.tone]}`}
        >
          <div className="flex items-start gap-3">
            <span className={`mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full ${DOTS[toast.tone]}`} />
            <div className="min-w-0">
              <div className="text-[13.5px] font-semibold text-paper">{toast.title}</div>
              {toast.body && <div className="mt-0.5 text-[12.5px] leading-snug text-paper-dim">{toast.body}</div>}
            </div>
          </div>
        </button>
      ))}
    </div>
  )
}
