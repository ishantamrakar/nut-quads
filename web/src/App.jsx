import { useState } from 'react'
import { newGame, nextHand, sendAction } from './api.js'
import Actions from './components/Actions.jsx'
import Board from './components/Board.jsx'
import Card from './components/Card.jsx'
import NameField from './components/NameField.jsx'
import Feedback from './components/Feedback.jsx'
import Log from './components/Log.jsx'
import Seat from './components/Seat.jsx'
import Train from './Train.jsx'

function Setup({ onStart, onTrain, name, onNameChange, busy }) {
  const [form, setForm] = useState({ bots: 4, startingChips: 1000, smallBlind: 5, bigBlind: 10 })
  const set = (key) => (e) => setForm({ ...form, [key]: Number(e.target.value) })
  return (
    <div className="setup">
      <h1>nut-quads</h1>
      <p>Texas Hold'em against bots</p>
      <NameField name={name} onChange={onNameChange} />
      <label>Bots <input type="number" min="1" max="8" value={form.bots} onChange={set('bots')} /></label>
      <label>Starting chips <input type="number" min="20" value={form.startingChips} onChange={set('startingChips')} /></label>
      <label>Small blind <input type="number" min="1" value={form.smallBlind} onChange={set('smallBlind')} /></label>
      <label>Big blind <input type="number" min="2" value={form.bigBlind} onChange={set('bigBlind')} /></label>
      <button className="primary" disabled={busy} onClick={() => onStart(form)}>Start game</button>
      <button className="menu-extra" onClick={onTrain}>Training drills (learn the basics)</button>
    </div>
  )
}

function ResultBanner({ state, busy, onNext, onNewGame }) {
  const { result } = state
  return (
    <div className="result">
      <div className="result-summary">{result.summary}</div>
      {result.pots.length > 1 && (
        <ul>
          {result.pots.map((p, i) => (
            <li key={i}>
              {i === 0 ? 'Main pot' : `Side pot ${i}`} ({p.amount}): {p.winners.join(' & ')}
              {p.handName ? ` — ${p.handName}` : ' — uncontested'}
            </li>
          ))}
        </ul>
      )}
      {result.showdown && (
        <div className="hands">
          {Object.entries(result.hands).map(([name, h]) => (
            <div key={name} className="hand-line">
              <strong>{name}</strong>: {h.handName}
              <span className="best-five">
                {h.bestFive.map((c, i) => <Card key={i} card={c} small />)}
              </span>
            </div>
          ))}
        </div>
      )}
      {state.gameOver ? (
        <div className="game-over">
          <strong>Game over.</strong>{' '}
          {state.gameWinner ? `${state.gameWinner} wins the game!` : 'You are out of chips.'}
          <button className="primary" onClick={onNewGame}>New game</button>
        </div>
      ) : (
        <button className="primary" disabled={busy} onClick={onNext}>Next hand</button>
      )}
    </div>
  )
}

export default function App() {
  const [state, setState] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [view, setView] = useState('menu')
  const [name, setName] = useState(() => localStorage.getItem('nutQuadsName') || '')

  const updateName = (value) => {
    setName(value)
    localStorage.setItem('nutQuadsName', value)
  }

  const run = async (fn) => {
    setBusy(true)
    setError(null)
    try {
      setState(await fn())
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (view === 'train') return <Train onExit={() => setView('menu')} name={name} onNameChange={updateName} />

  if (!state) {
    return (
      <>
        <Setup
          busy={busy}
          name={name}
          onNameChange={updateName}
          onStart={(form) => run(() => newGame({ ...form, playerName: name.trim() || 'You' }))}
          onTrain={() => setView('train')}
        />
        {error && <div className="error">{error}</div>}
      </>
    )
  }

  const n = state.players.length
  const winners = new Set(state.result ? Object.keys(state.result.payouts) : [])
  const seatStyle = (i) => {
    const angle = Math.PI / 2 + (i * 2 * Math.PI) / n // seat 0 (you) at the bottom, clockwise
    return { left: `${50 + 44 * Math.cos(angle)}%`, top: `${50 + 40 * Math.sin(angle)}%` }
  }

  return (
    <div className="layout">
      <div className="main">
        <div><button className="ghost" onClick={() => setState(null)}>← Menu</button></div>
        <div className="table">
          <Board state={state} />
          {state.players.map((p, i) => (
            <Seat key={p.name} player={p} style={seatStyle(i)} winner={state.handOver && winners.has(p.name)} />
          ))}
        </div>
        {error && <div className="error">{error}</div>}
        <Feedback feedback={state.feedback} evLossTotal={state.evLossTotal} />
        {state.humanTurn && (
          <Actions state={state} busy={busy} onAction={(a, amt) => run(() => sendAction(a, amt))} />
        )}
        {state.handOver && state.result && (
          <ResultBanner
            state={state}
            busy={busy}
            onNext={() => run(nextHand)}
            onNewGame={() => setState(null)}
          />
        )}
      </div>
      <Log lines={state.log} />
    </div>
  )
}
