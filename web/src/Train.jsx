import { useCallback, useEffect, useState } from 'react'
import { trainAnswer, trainNew } from './api.js'
import Card from './components/Card.jsx'
import NameField from './components/NameField.jsx'
import TrainTable from './components/TrainTable.jsx'

const LEVELS = [
  { level: 1, title: 'How strong is my hand?', blurb: 'Two hands are face up. Guess how often yours wins.' },
  { level: 2, title: 'Counting outs', blurb: 'You are chasing a draw. Count the cards that complete it.' },
  { level: 3, title: 'What does a call cost?', blurb: 'Work out your break-even percentage, then call or fold.' },
]

const STORE = 'nutQuadsTraining'
const loadProgress = () => {
  try {
    return JSON.parse(localStorage.getItem(STORE)) || {}
  } catch {
    return {}
  }
}

const f0 = (x) => Math.round(x)
const f1 = (x) => x.toFixed(1)

function Verdict({ reveal, goodText, closeText, badText }) {
  const kind = reveal.correct ? 'good' : reveal.close ? 'inaccuracy' : 'mistake'
  const text = reveal.correct ? goodText : reveal.close ? closeText : badText
  return <div className={`verdict-chip ${kind}`}>{text}</div>
}

function NextBar({ onNext, onBack }) {
  return (
    <div className="next-bar">
      <button className="primary" onClick={onNext}>Next question</button>
      <button className="ghost" onClick={onBack}>Back to levels</button>
    </div>
  )
}

// ------------------------------------------------------------------ level 1
function Level1({ s, name, reveal, onSubmit, busy }) {
  const [guess, setGuess] = useState(50)
  return (
    <>
      <p className="question">
        Both hands are face up. If every remaining card is dealt, how many times out of 100 will <strong>you</strong> win?
        (A tie counts as half a win.)
      </p>
      <TrainTable name={name} hero={s.hero} villain={s.villain} board={s.board} street={s.street} />
      {!reveal ? (
        <div className="answer-box">
          <div className="big-number">{guess}%</div>
          <input type="range" min="0" max="100" value={guess} onChange={(e) => setGuess(Number(e.target.value))} />
          <button className="primary" disabled={busy} onClick={() => onSubmit({ guess })}>Check my guess</button>
        </div>
      ) : (
        <div className="reveal">
          <Verdict
            reveal={reveal}
            goodText={`Great guess, off by only ${f1(reveal.error)} points`}
            closeText={`Close, off by ${f1(reveal.error)} points`}
            badText={`Off by ${f1(reveal.error)} points`}
          />
          <div className="reveal-number">
            You win about <strong>{f0(reveal.truePct)}</strong> times out of 100
          </div>
          <div className="meter">
            <div className="meter-track">
              <div className="meter-marker truth" style={{ left: `${reveal.truePct}%` }}><span>Real {f0(reveal.truePct)}%</span></div>
              <div className="meter-marker guess" style={{ left: `${reveal.guess}%` }}><span>You {f0(reveal.guess)}%</span></div>
            </div>
          </div>
          <div className="reveal-detail">
            Win {f1(reveal.winPct)}% · Tie {f1(reveal.tiePct)}% · Lose {f1(reveal.losePct)}%
          </div>
          <p className="lesson">{reveal.lesson}</p>
        </div>
      )}
    </>
  )
}

// ------------------------------------------------------------------ level 2
function Level2({ s, name, reveal, onSubmit, busy }) {
  const [outs, setOuts] = useState(0)
  return (
    <>
      <p className="question">
        An <strong>out</strong> is a card that would give you the hand you want. You see 5 cards and 47 are unseen.
        How many of the unseen cards complete your hand?
      </p>
      <div className="goal">Goal: {s.goal}</div>
      <TrainTable name={name} hero={s.hero} villain={null} board={s.board} street={s.street} />
      {!reveal ? (
        <div className="answer-box">
          <div className="stepper">
            <button onClick={() => setOuts(Math.max(0, outs - 1))}>−</button>
            <div className="big-number">{outs}</div>
            <button onClick={() => setOuts(Math.min(30, outs + 1))}>+</button>
          </div>
          <div className="small-note">outs</div>
          <button className="primary" disabled={busy} onClick={() => onSubmit({ outs })}>Check my count</button>
        </div>
      ) : (
        <div className="reveal">
          <Verdict
            reveal={reveal}
            goodText={`Correct: ${reveal.outs} outs`}
            closeText={`Close: you said ${reveal.guess}, the answer is ${reveal.outs}`}
            badText={`You said ${reveal.guess}, the answer is ${reveal.outs}`}
          />
          <div className="out-cards">
            {reveal.outCards.map((c, i) => <Card key={i} card={c} small highlight />)}
          </div>
          <div className="reveal-detail">
            Chance to hit on the next card: <strong>{f0(reveal.chanceNextCardPct)}%</strong>{' '}
            (rule of 2: {reveal.outs} × 2 = {reveal.rule2Pct}%)
          </div>
          <div className="reveal-detail">
            Chance to hit by the river: <strong>{f0(reveal.chanceByRiverPct)}%</strong>{' '}
            (rule of 4: {reveal.outs} × 4 = {reveal.rule4Pct}%)
          </div>
          <p className="lesson">{reveal.lesson}</p>
        </div>
      )}
    </>
  )
}

// ------------------------------------------------------------------ level 3
function Level3({ s, name, reveal, onSubmit, busy }) {
  const [step, setStep] = useState('needed')
  const [needed, setNeeded] = useState(30)
  return (
    <>
      <p className="question">
        The pot is <strong>{s.pot}</strong>. Your opponent bets <strong>{s.bet}</strong>. To stay in the hand you must call {s.bet}.
      </p>
      <TrainTable
        name={name}
        hero={s.hero}
        villain={s.villain}
        villainHidden={step === 'needed' && !reveal}
        board={s.board}
        street={s.street}
        pot={s.pot}
        bet={s.bet}
      />
      {step === 'needed' && !reveal && (
        <div className="answer-box">
          <p className="question">
            <strong>Step 1.</strong> What percentage of the time do you need to win for calling to break even?
          </p>
          <details className="hint">
            <summary>Hint</summary>
            Break-even % = what you pay ÷ the total pot after you call. If you call, the pot becomes the
            current pot + their bet + your call.
          </details>
          <div className="big-number">{needed}%</div>
          <input type="range" min="0" max="100" value={needed} onChange={(e) => setNeeded(Number(e.target.value))} />
          <button className="primary" onClick={() => setStep('decision')}>Lock in {needed}% and continue</button>
        </div>
      )}
      {step === 'decision' && !reveal && (
        <div className="answer-box">
          <p className="question">
            <strong>Step 2.</strong> Your opponent's cards are face up. Their hand and yours play out against the rest of the
            cards to come. Do you call or fold?
          </p>
          <div className="decision-row">
            <button className="primary" disabled={busy} onClick={() => onSubmit({ needed, decision: 'call' })}>Call {s.bet}</button>
            <button disabled={busy} onClick={() => onSubmit({ needed, decision: 'fold' })}>Fold</button>
          </div>
        </div>
      )}
      {reveal && (
        <div className="reveal">
          <Verdict
            reveal={reveal}
            goodText="Both parts right"
            closeText={reveal.neededCorrect ? 'Break-even was right, decision was off' : 'Decision was fine, break-even was off'}
            badText="Not this time, see the explanation below"
          />
          <div className="reveal-detail">
            <strong>Break-even:</strong> after you call, the pot is {reveal.pot} + {reveal.bet} + {reveal.bet} = {reveal.pot + 2 * reveal.bet},
            and you put in {reveal.bet} of it. You need {reveal.bet}/{reveal.pot + 2 * reveal.bet} = <strong>{f0(reveal.neededTruePct)}%</strong>.
            You said {f0(reveal.neededGuess)}%.
          </div>
          <div className="reveal-detail">
            <strong>Your real chance to win:</strong> {f0(reveal.equityPct)}% (win {f1(reveal.winPct)}%, tie {f1(reveal.tiePct)}%).
          </div>
          <div className="reveal-detail">
            {reveal.equityPct >= reveal.neededTruePct
              ? `${f0(reveal.equityPct)}% is more than the ${f0(reveal.neededTruePct)}% you need, so calling makes money.`
              : `${f0(reveal.equityPct)}% is less than the ${f0(reveal.neededTruePct)}% you need, so calling loses money.`}{' '}
            On average, calling is worth <strong>{reveal.evCall >= 0 ? '+' : ''}{f1(reveal.evCall)} chips</strong> and folding is worth 0.
          </div>
          <div className="reveal-detail">
            You chose to <strong>{reveal.decision}</strong>; the better choice was <strong>{reveal.bestAction}</strong>
            {reveal.closeCall ? ' (but it was very close, so either is fine)' : ''}.
            {reveal.evLoss > 0 && !reveal.closeCall ? ` That cost about ${f1(reveal.evLoss)} chips.` : ''}
          </div>
        </div>
      )}
    </>
  )
}

const VIEWS = { 1: Level1, 2: Level2, 3: Level3 }

function Drill({ level, name, onBack, onResult }) {
  const [scenario, setScenario] = useState(null)
  const [reveal, setReveal] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setScenario(null)
    setReveal(null)
    setError(null)
    try {
      setScenario(await trainNew(level))
    } catch (e) {
      setError(e.message)
    }
  }, [level])

  useEffect(() => {
    load()
  }, [load])

  const submit = async (answer) => {
    setBusy(true)
    setError(null)
    try {
      const r = await trainAnswer(scenario.id, answer)
      setReveal(r)
      onResult(level, r)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const View = VIEWS[level]
  const meta = LEVELS[level - 1]
  return (
    <div className="drill">
      <div className="drill-head">
        <button className="ghost" onClick={onBack}>← Levels</button>
        <h2>Level {level}: {meta.title}</h2>
      </div>
      {error && <div className="error">{error}</div>}
      {!scenario && !error && <div className="loading">Dealing…</div>}
      {scenario && <View key={scenario.id} s={scenario} name={name} reveal={reveal} onSubmit={submit} busy={busy} />}
      {reveal && <NextBar onNext={load} onBack={onBack} />}
    </div>
  )
}

export default function Train({ onExit, name, onNameChange }) {
  const [level, setLevel] = useState(null)
  const [progress, setProgress] = useState(loadProgress)

  const record = (lvl, reveal) => {
    setProgress((prev) => {
      const p = prev[lvl] || { attempts: 0, correct: 0, streak: 0, bestStreak: 0 }
      const streak = reveal.correct ? p.streak + 1 : 0
      const next = {
        ...prev,
        [lvl]: {
          attempts: p.attempts + 1,
          correct: p.correct + (reveal.correct ? 1 : 0),
          streak,
          bestStreak: Math.max(p.bestStreak, streak),
        },
      }
      localStorage.setItem(STORE, JSON.stringify(next))
      return next
    })
  }

  if (level) return <Drill level={level} name={name} onBack={() => setLevel(null)} onResult={record} />

  return (
    <div className="train-home">
      <div className="drill-head">
        <button className="ghost" onClick={onExit}>← Menu</button>
        <h2>Training</h2>
      </div>
      <NameField name={name} onChange={onNameChange} />
      <p className="question">
        Short drills that build poker intuition one idea at a time. You guess first, then see the real answer and why.
        Go in order if you are new.
      </p>
      <div className="level-grid">
        {LEVELS.map(({ level: n, title, blurb }) => {
          const p = progress[n]
          return (
            <button key={n} className="level-card" onClick={() => setLevel(n)}>
              <div className="level-num">Level {n}</div>
              <div className="level-title">{title}</div>
              <div className="level-blurb">{blurb}</div>
              <div className="level-stats">
                {p ? `${p.correct}/${p.attempts} correct · best streak ${p.bestStreak}` : 'Not started'}
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}
