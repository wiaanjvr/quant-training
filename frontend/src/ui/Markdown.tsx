import ReactMarkdown from 'react-markdown'
import rehypeHighlight from 'rehype-highlight'
import rehypeKatex from 'rehype-katex'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'

/** Lesson and brief text: GitHub-flavoured Markdown, KaTeX maths, highlighted Python. */
export function Markdown({ children, compact, className = '' }: { children: string; compact?: boolean; className?: string }) {
  return (
    <div className={`prose-ledger ${compact ? 'prose-compact' : ''} ${className}`}>
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex, [rehypeHighlight, { detect: false, ignoreMissing: true }]]}>
        {children}
      </ReactMarkdown>
    </div>
  )
}

/** One line of text that may contain `code` spans (check messages, acceptance criteria). */
export function Inline({ children }: { children: string }) {
  const parts = children.split(/(`[^`]+`)/g)
  return (
    <>
      {parts.map((part, index) =>
        part.startsWith('`') && part.endsWith('`') && part.length > 2 ? (
          <code key={index} className="rounded-[3px] border border-ink-600 bg-ink-900 px-1 py-px font-mono text-[0.88em] text-brass-bright">{part.slice(1, -1)}</code>
        ) : (
          <span key={index}>{part}</span>
        ),
      )}
    </>
  )
}
