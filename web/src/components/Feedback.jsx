const LABELS = { good: 'Good', inaccuracy: 'Inaccuracy', mistake: 'Mistake', info: 'Info' }

const PAST = { fold: 'folded', check: 'checked', call: 'called', bet: 'bet', raise: 'raised' }

const pct = (x) => (x == null ? '–' : `${Math.round(x * 100)}%`)
const chips = (x) => (x == null ? '–' : `${x >= 0 ? '+' : ''}${x.toFixed(1)}`)

export default function Feedback({ feedback, evLossTotal }) {
  if (!feedback) return null
  const f = feedback
  return (
    <div className={`feedback ${f.verdict}`}>
      <div className="feedback-head">
        <span className="verdict">{LABELS[f.verdict]}</span>
        <span>
          Hand #{f.handNumber} · {f.street} · you {PAST[f.action]} vs {f.opponents} opponent{f.opponents > 1 ? 's' : ''}
        </span>
        <span className="total">EV lost this game: {evLossTotal.toFixed(1)} chips</span>
      </div>
      <div className="feedback-stats">
        <span>Equity <strong>{pct(f.equity)}</strong></span>
        {f.requiredEquity != null && <span>Needed <strong>{pct(f.requiredEquity)}</strong></span>}
        {f.evCall != null && <span>EV call <strong>{chips(f.evCall)}</strong></span>}
        {f.evFold != null && <span>EV fold <strong>0</strong></span>}
        {f.breakevenFold != null && <span>Bluff break-even <strong>{pct(f.breakevenFold)} folds</strong></span>}
        {f.spr != null && <span>SPR <strong>{f.spr.toFixed(1)}</strong></span>}
      </div>
      <div className="feedback-msg">{f.message}</div>
      <div className="feedback-note">Equity is measured against random hands, so treat this as a baseline.</div>
    </div>
  )
}
