import { useEffect, useRef } from 'react'
import Editor, { type OnMount } from '@monaco-editor/react'
import { monaco } from './monaco'
import type { ReviewNote } from '../api'

type MonacoEditor = Parameters<OnMount>[0]

interface Props {
  value: string
  onChange?: (value: string) => void
  onRun?: (code: string) => void
  onSubmit?: (code: string) => void
  errorLine?: number | null
  notes?: ReviewNote[]
  readOnly?: boolean
  path?: string
  language?: 'python' | 'sql'
}

/** The Python editor. Ctrl/Cmd+Enter runs; Ctrl/Cmd+Shift+Enter submits. */
export function CodeEditor({ value, onChange, onRun, onSubmit, errorLine, notes, readOnly, path, language = 'python' }: Props) {
  const editorRef = useRef<MonacoEditor | null>(null)
  const decorations = useRef<ReturnType<MonacoEditor['createDecorationsCollection']> | null>(null)
  const handlers = useRef({ onRun, onSubmit })
  handlers.current = { onRun, onSubmit }

  const onMount: OnMount = (editor) => {
    editorRef.current = editor
    decorations.current = editor.createDecorationsCollection([])
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => handlers.current.onRun?.(editor.getValue()))
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => handlers.current.onSubmit?.(editor.getValue()))
    if (!readOnly) editor.focus()
    if (import.meta.env.DEV) (window as unknown as { __editor: MonacoEditor }).__editor = editor
  }

  useEffect(() => {
    const editor = editorRef.current
    if (!editor || !decorations.current) return
    decorations.current.set(
      errorLine
        ? [{
            range: new monaco.Range(errorLine, 1, errorLine, 1),
            options: { isWholeLine: true, className: 'q-error-line', linesDecorationsClassName: 'q-error-gutter' },
          }]
        : [],
    )
    if (errorLine) editor.revealLineInCenterIfOutsideViewport(errorLine)
  }, [errorLine])

  useEffect(() => {
    const model = editorRef.current?.getModel()
    if (!model) return
    monaco.editor.setModelMarkers(
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      model as any,
      'review',
      (notes ?? []).map((note) => ({
        startLineNumber: Math.max(1, note.line),
        endLineNumber: Math.max(1, note.line),
        startColumn: 1,
        endColumn: 200,
        severity: monaco.MarkerSeverity.Info,
        message: `${note.message}\n${note.why}`,
        source: 'Code review',
      })),
    )
  }, [notes])

  return (
    <Editor
      path={path}
      language={language}
      theme="lamplight"
      value={value}
      onChange={(next) => onChange?.(next ?? '')}
      onMount={onMount}
      loading={<div className="p-4 font-mono text-[12px] text-paper-faint">Starting the editor</div>}
      options={{
        readOnly,
        fontFamily: '"JetBrains Mono Variable", "SF Mono", Menlo, monospace',
        fontSize: 14,
        lineHeight: 23,
        fontLigatures: false,
        letterSpacing: 0.2,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        padding: { top: 14, bottom: 14 },
        tabSize: language === 'sql' ? 2 : 4,
        insertSpaces: true,
        automaticLayout: true,
        renderLineHighlight: 'line',
        cursorBlinking: 'smooth',
        cursorSmoothCaretAnimation: 'on',
        smoothScrolling: true,
        guides: { indentation: true, bracketPairs: false },
        bracketPairColorization: { enabled: false },
        stickyScroll: { enabled: false },
        overviewRulerLanes: 0,
        hideCursorInOverviewRuler: true,
        lineNumbersMinChars: 3,
        glyphMargin: false,
        folding: true,
        wordBasedSuggestions: 'currentDocument',
        suggest: { showWords: true },
        contextmenu: false,
        scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10, useShadows: false },
        unicodeHighlight: { ambiguousCharacters: false },
      }}
    />
  )
}
