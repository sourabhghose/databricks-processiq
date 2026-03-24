import { useState } from 'react'

interface Props {
  processName: string
  mermaidContent: string
}

export default function ProcessMapExportButton({ processName, mermaidContent }: Props) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)

  const downloadFile = (content: string, filename: string, mime: string) => {
    const blob = new Blob([content], { type: mime })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
    setOpen(false)
  }

  const copyToClipboard = () => {
    navigator.clipboard.writeText(mermaidContent)
    setCopied(true)
    setTimeout(() => { setCopied(false); setOpen(false) }, 2000)
  }

  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)}
        className="px-3 py-1.5 text-sm bg-surface border border-border rounded-lg hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition">
        Export
      </button>
      {open && (
        <div className="absolute right-0 mt-1 w-52 bg-surface border border-border rounded-lg shadow-xl shadow-black/30 z-10">
          <button onClick={() => downloadFile(mermaidContent, `${processName}_process_map.mmd`, 'text/plain')}
            className="w-full px-4 py-2.5 text-left text-sm text-text-secondary hover:bg-surface-elevated hover:text-text-primary transition first:rounded-t-lg">Download as .mmd</button>
          <button onClick={() => downloadFile(JSON.stringify({ mermaid: mermaidContent }, null, 2), `${processName}_process_map.json`, 'application/json')}
            className="w-full px-4 py-2.5 text-left text-sm text-text-secondary hover:bg-surface-elevated hover:text-text-primary transition border-t border-border">Download as JSON</button>
          <button onClick={copyToClipboard}
            className="w-full px-4 py-2.5 text-left text-sm text-text-secondary hover:bg-surface-elevated hover:text-text-primary transition border-t border-border last:rounded-b-lg">
            {copied ? 'Copied!' : 'Copy Mermaid to Clipboard'}
          </button>
        </div>
      )}
    </div>
  )
}
