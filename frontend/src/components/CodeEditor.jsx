import Editor, { loader } from '@monaco-editor/react'
import * as monaco from 'monaco-editor'
import EditorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker'

// Bundle Monaco locally instead of loading it from a CDN.
self.MonacoEnvironment = { getWorker: () => new EditorWorker() }
loader.config({ monaco })

export default function CodeEditor({ language, value, onChange, theme }) {
  return (
    <Editor height="100%" language={language} value={value} theme={theme === 'dark' ? 'vs-dark' : 'light'}
      onChange={(v) => onChange(v ?? '')}
      options={{ minimap: { enabled: false }, fontSize: 14, wordWrap: 'on', automaticLayout: true, scrollBeyondLastLine: false, ariaLabel: 'Code editor' }} />
  )
}
