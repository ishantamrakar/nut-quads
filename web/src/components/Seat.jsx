import Card from './Card.jsx'

export default function Seat({ player, style, winner }) {
  const { name, chips, bet, cards, hasCards, folded, allIn, sittingOut } = player
  const classes = ['seat']
  if (player.isActing) classes.push('acting')
  if (folded || sittingOut) classes.push('out')
  if (winner) classes.push('winner')

  return (
    <div className={classes.join(' ')} style={style}>
      <div className="seat-cards">
        {hasCards && (cards ? cards.map((c, i) => <Card key={i} card={c} small />) : [0, 1].map((i) => <Card key={i} small />))}
      </div>
      <div className="seat-info">
        <div className="seat-name">
          {name}
          {player.isDealer && <span className="badge dealer">D</span>}
          {player.isSmallBlind && <span className="badge">SB</span>}
          {player.isBigBlind && <span className="badge">BB</span>}
        </div>
        <div className="seat-chips">{chips} chips</div>
        <div className="seat-status">
          {sittingOut ? 'busted' : folded ? 'folded' : allIn ? 'ALL-IN' : player.lastAction || ''}
        </div>
      </div>
      {bet > 0 && <div className="seat-bet">{bet}</div>}
    </div>
  )
}
