import { useEffect, useState } from 'react'

export default function Actions({ state, busy, onAction }) {
  const legal = state.legal
  const canRaise = legal.minRaiseTo != null
  const kind = legal.actions.includes('bet') ? 'bet' : 'raise'
  const [amount, setAmount] = useState(legal.minRaiseTo ?? 0)

  // Reset the raise amount whenever the decision changes.
  useEffect(() => {
    if (canRaise) setAmount(legal.minRaiseTo)
  }, [state.handNumber, state.street, legal.minRaiseTo, legal.maxRaiseTo, canRaise])

  const clamp = (v) => Math.max(legal.minRaiseTo, Math.min(legal.maxRaiseTo, Math.round(v) || legal.minRaiseTo))
  const preset = (v) => setAmount(clamp(v))

  return (
    <div className="actions">
      <div className="action-row">
        {legal.actions.includes('fold') && (
          <button disabled={busy} onClick={() => onAction('fold')}>Fold</button>
        )}
        {legal.actions.includes('check') && (
          <button disabled={busy} onClick={() => onAction('check')}>Check</button>
        )}
        {legal.actions.includes('call') && (
          <button disabled={busy} onClick={() => onAction('call')}>Call {legal.callAmount}</button>
        )}
      </div>
      {canRaise && (
        <div className="action-row raise-row">
          <div className="presets">
            <button className="ghost" onClick={() => preset(legal.minRaiseTo)}>Min</button>
            <button className="ghost" onClick={() => preset(state.currentBet + state.pot / 2)}>½ pot</button>
            <button className="ghost" onClick={() => preset(state.currentBet + state.pot)}>Pot</button>
            <button className="ghost" onClick={() => preset(legal.maxRaiseTo)}>Max</button>
          </div>
          <input
            type="range"
            min={legal.minRaiseTo}
            max={legal.maxRaiseTo}
            value={amount}
            onChange={(e) => setAmount(Number(e.target.value))}
          />
          <input
            type="number"
            min={legal.minRaiseTo}
            max={legal.maxRaiseTo}
            value={amount}
            onChange={(e) => setAmount(Number(e.target.value))}
          />
          <button className="primary" disabled={busy} onClick={() => onAction(kind, clamp(amount))}>
            {amount >= legal.maxRaiseTo
              ? `All-in ${legal.maxRaiseTo}`
              : kind === 'bet'
                ? `Bet ${clamp(amount)}`
                : `Raise to ${clamp(amount)}`}
          </button>
        </div>
      )}
    </div>
  )
}
