// Renders Markdown exactly as the client does (remark-gfm, remark-math, rehype-katex) and reports
// maths that fails to typeset, and inline maths that looks like prose (usually money written as $100).
// Input on stdin: JSON [{"where": "...", "text": "..."}]. Used by tools/check_maths.py.
import { unified } from 'unified'
import remarkParse from 'remark-parse'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'
import remarkRehype from 'remark-rehype'
import rehypeKatex from 'rehype-katex'

const chunks = []
for await (const chunk of process.stdin) chunks.push(chunk)
const items = JSON.parse(Buffer.concat(chunks).toString('utf8'))
const processor = unified().use(remarkParse).use(remarkGfm).use(remarkMath).use(remarkRehype).use(rehypeKatex, { throwOnError: false, strict: 'ignore' })
const PROSE = /\b(and|the|of|to|for|in|is|was|with|per|million|or)\b/i
const problems = []
let blocks = 0
for (const item of items) {
  const mdast = processor.parse(item.text)
  const visitMd = (node) => {
    if (node.type === 'inlineMath') {
      const tex = node.value
      const words = tex.replace(/\\[a-zA-Z]+(\{[^}]*\})?/g, ' ')
      if (PROSE.test(words) && !/\\text\{/.test(tex)) problems.push({ where: item.where, kind: 'prose in maths (money written with $?)', tex })
    }
    ;(node.children || []).forEach(visitMd)
  }
  visitMd(mdast)
  const tree = await processor.run(mdast)
  const visit = (node) => {
    const cls = (node.properties && node.properties.className) || []
    if (cls.includes('katex')) blocks++
    if (cls.includes('katex-error')) problems.push({ where: item.where, kind: 'KaTeX error', tex: node.properties.title || '' })
    ;(node.children || []).forEach(visit)
  }
  visit(tree)
}
console.log(JSON.stringify({ items: items.length, maths: blocks, problems }))
