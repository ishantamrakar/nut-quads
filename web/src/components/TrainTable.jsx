import Card from './Card.jsx'

/**
 * A small poker table for the drills: opponent at the top, community cards in the middle,
 * you at the bottom. Pass villain=null for drills with no opponent. If villainHidden is true
 * the opponent's cards are shown face down.
 */
export default function TrainTable({ name, hero, villain, villainHidden = false, board, street, pot, bet }) {
  const label = (name || '').trim() || 'You'
  return (
    <div className="train-table">
      <div className="tt-seat">
        {villain ? (
          <>
            <div className="tt-cards">
              {villain.map((c, i) => <Card key={i} card={villainHidden ? null : c} />)}
            </div>
            <div className="tt-name">Opponent</div>
            {bet > 0 && <div className="tt-bet">Bet {bet}</div>}
          </>
        ) : null}
      </div>

      <div className="tt-center">
        <div className="tt-street">{street}{board.length === 0 ? ' · no community cards yet' : ''}</div>
        <div className="tt-board">
          {[0, 1, 2, 3, 4].map((i) => (board[i] ? <Card key={i} card={board[i]} /> : <div key={i} className="card empty" />))}
        </div>
        {pot != null && <div className="tt-pot">Pot: {pot}</div>}
      </div>

      <div className="tt-seat">
        <div className="tt-cards">
          {hero.map((c, i) => <Card key={i} card={c} />)}
        </div>
        <div className="tt-name you">{label}</div>
      </div>
    </div>
  )
}
