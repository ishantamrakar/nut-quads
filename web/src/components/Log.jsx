import { useEffect, useRef } from 'react'

export default function Log({ lines }) {
  const ref = useRef(null)
  useEffect(() => {
    if (ref.current) ref.current.scrollTop = ref.current.scrollHeight
  }, [lines])
  return (
    <div className="log" ref={ref}>
      {lines.map((line, i) => (
        <div key={i} className={line.startsWith('===') || line.startsWith('---') ? 'log-head' : ''}>
          {line}
        </div>
      ))}
    </div>
  )
}
