import { useEffect, useRef, useState } from 'react'

export default function Log({ lines }) {
  const [open, setOpen] = useState(() => localStorage.getItem('logOpen') !== 'false')
  const ref = useRef(null)

  useEffect(() => {
    localStorage.setItem('logOpen', String(open))
  }, [open])

  useEffect(() => {
    if (open && ref.current) ref.current.scrollTop = ref.current.scrollHeight
  }, [lines, open])

  if (!open) {
    return (
      <button className="log-toggle collapsed" onClick={() => setOpen(true)} title="Show history">
        ◀ History
      </button>
    )
  }

  return (
    <div className="log-panel">
      <div className="log-header">
        <span>History</span>
        <button className="ghost" onClick={() => setOpen(false)} title="Hide history">Hide ▶</button>
      </div>
      <div className="log" ref={ref}>
        {lines.map((line, i) => (
          <div key={i} className={line.startsWith('===') || line.startsWith('---') ? 'log-head' : ''}>
            {line}
          </div>
        ))}
      </div>
    </div>
  )
}
