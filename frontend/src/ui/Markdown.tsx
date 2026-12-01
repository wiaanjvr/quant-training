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

export { Inline } from './Inline'
