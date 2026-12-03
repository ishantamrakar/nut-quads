import Card from './Card.jsx'

export default function Board({ state }) {
  const slots = [0, 1, 2, 3, 4]
  return (
    <div className="board">
      <div className="street">
        Hand #{state.handNumber} · {state.street}
      </div>
      <div className="community">
        {slots.map((i) =>
          state.community[i] ? <Card key={i} card={state.community[i]} /> : <div key={i} className="card empty" />,
        )}
      </div>
      <div className="pot">Pot: {state.pot}</div>
    </div>
  )
}
