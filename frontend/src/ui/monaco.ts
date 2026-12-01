// Monaco, bundled locally (no CDN) with only what a Python workstation needs.

import 'monaco-editor/features/register.all'
import * as monaco from 'monaco-editor/editor/editor.api'
import 'monaco-editor/languages/definitions/python/register'
import 'monaco-editor/languages/definitions/sql/register'
import EditorWorker from 'monaco-editor/editor/editor.worker?worker'
import { loader } from '@monaco-editor/react'

self.MonacoEnvironment = { getWorker: () => new EditorWorker() }

// Tuned for long sessions: low-glare background, restrained token colours, no pure white.
monaco.editor.defineTheme('lamplight', {
  base: 'vs-dark',
  inherit: true,
  rules: [
    { token: '', foreground: 'D9D3C5' },
    { token: 'comment', foreground: '6E7885', fontStyle: 'italic' },
    { token: 'keyword', foreground: 'D9A66A' },
    { token: 'string', foreground: '8FBF9A' },
    { token: 'string.escape', foreground: 'B8D8A8' },
    { token: 'number', foreground: 'D98F7A' },
    { token: 'identifier', foreground: 'D9D3C5' },
    { token: 'type', foreground: 'C6A2E0' },
    { token: 'delimiter', foreground: '9AA3AE' },
    { token: 'tag', foreground: '8FB6E0' },
    { token: 'operator.sql', foreground: 'D9A66A' },
    { token: 'predefined.sql', foreground: '8FB6E0' },
    { token: 'string.sql', foreground: '8FBF9A' },
  ],
  colors: {
    'editor.background': '#0D1016',
    'editor.foreground': '#D9D3C5',
    'editorLineNumber.foreground': '#3D4959',
    'editorLineNumber.activeForeground': '#C9A45C',
    'editor.lineHighlightBackground': '#141922',
    'editor.lineHighlightBorder': '#00000000',
    'editorCursor.foreground': '#E6C680',
    'editor.selectionBackground': '#C9A45C3A',
    'editor.inactiveSelectionBackground': '#C9A45C1E',
    'editor.selectionHighlightBackground': '#C9A45C1E',
    'editorIndentGuide.background1': '#1B222C',
    'editorIndentGuide.activeBackground1': '#33404F',
    'editorBracketMatch.background': '#C9A45C22',
    'editorBracketMatch.border': '#C9A45C88',
    'editorWidget.background': '#11151C',
    'editorWidget.border': '#232D39',
    'editorSuggestWidget.background': '#11151C',
    'editorSuggestWidget.border': '#232D39',
    'editorSuggestWidget.selectedBackground': '#1C2530',
    'editorHoverWidget.background': '#11151C',
    'editorHoverWidget.border': '#232D39',
    'scrollbarSlider.background': '#33404F66',
    'scrollbarSlider.hoverBackground': '#33404FAA',
    'editorGutter.background': '#0D1016',
    'editorOverviewRuler.border': '#00000000',
    'editorError.foreground': '#C4574E',
    'editorInfo.foreground': '#C9A45C',
    'editorWarning.foreground': '#D9903D',
  },
})

// eslint-disable-next-line @typescript-eslint/no-explicit-any
loader.config({ monaco: monaco as any })

export { monaco }
