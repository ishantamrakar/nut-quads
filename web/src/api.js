async function request(path, options) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`)
  return data
}

export const getState = () => request('/api/state')
export const newGame = (settings) =>
  request('/api/new-game', { method: 'POST', body: JSON.stringify(settings) })
export const sendAction = (action, amount) =>
  request('/api/action', { method: 'POST', body: JSON.stringify({ action, amount }) })
export const nextHand = () => request('/api/next-hand', { method: 'POST' })
