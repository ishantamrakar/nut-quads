const PAST = { fold: 'folded', check: 'checked', call: 'called', bet: 'bet', raise: 'raised' }
const LABELS = { good: 'Good', inaccuracy: 'Inaccuracy', mistake: 'Mistake', info: 'Note' }

const pct = (x) => (x == null ? '–' : `${Math.round(x * 100)}%`)
const chips = (x) => `${x >= 0 ? '+' : ''}${x.toFixed(1)}`

// One plain-English sentence for the decision.
function summary(f) {
  if (f.evCall != null) {
    const wins = Math.round(f.equity * 100)
    const need = Math.round(f.requiredEquity * 100)
    const callWord = f.evCall > 0 ? `makes about ${f.evCall.toFixed(1)} chips` : `loses about ${(-f.evCall).toFixed(1)} chips`
    const base = `You win about ${wins} times out of 100 here, and you need ${need} to break even, so calling ${callWord} on average.`
    if (f.verdict === 'good') return `${base} Your ${f.action} was right.`
    return `${base} Your ${f.action} gave up about ${f.evLoss.toFixed(1)} chips.`
  }
  if (f.breakevenFold != null) {
    return `Your raise only breaks even on its own if the opponent folds ${pct(f.breakevenFold)} of the time. Raises are not graded yet.`
  }
  return `You win about ${Math.round(f.equity * 100)} times out of 100 against random hands. Checks are not graded.`
}

export default function Feedback({ feedback, evLossTotal }) {
  if (!feedback) return null
  const f = feedback
  return (
    <div className={`feedback ${f.verdict}`}>
      <div className="feedback-head">
        <span className="verdict">{LABELS[f.verdict]}</span>
        <span>Hand #{f.handNumber} · {f.street} · you {PAST[f.action]}</span>
        <span className="total">Chips given up this game: {evLossTotal.toFixed(1)}</span>
      </div>
      <div className="feedback-msg">{summary(f)}</div>
      <details className="feedback-why">
        <summary>Why? (the numbers)</summary>
        <div className="feedback-stats">
          <span>Chance to win <strong>{pct(f.equity)}</strong> (vs {f.opponents} random hand{f.opponents > 1 ? 's' : ''})</span>
          {f.requiredEquity != null && <span>Break-even <strong>{pct(f.requiredEquity)}</strong></span>}
          {f.evCall != null && <span>Calling is worth <strong>{chips(f.evCall)} chips</strong>, folding is worth <strong>0</strong></span>}
          {f.breakevenFold != null && <span>Bluff break-even <strong>{pct(f.breakevenFold)} folds</strong></span>}
          {f.spr != null && <span>Stack-to-pot ratio <strong>{f.spr.toFixed(1)}</strong></span>}
        </div>
        <div className="feedback-note">
          The chance to win is measured against random hands, so it overrates your hand when an opponent has shown
          strength. Try the Training drills from the menu to learn these ideas step by step.
        </div>
      </details>
    </div>
  )
}
