const SYMBOLS = { clubs: '♣', diamonds: '♦', hearts: '♥', spades: '♠' }

export function cardText(card) {
  return `${card.rank === 'T' ? '10' : card.rank}${SYMBOLS[card.suit]}`
}

export default function Card({ card, small = false, highlight = false }) {
  const size = small ? ' small' : ''
  if (!card) return <div className={`card back${size}`} />
  const red = card.suit === 'hearts' || card.suit === 'diamonds'
  return (
    <div className={`card${size}${red ? ' red' : ''}${highlight ? ' highlight' : ''}`}>
      <span className="rank">{card.rank === 'T' ? '10' : card.rank}</span>
      <span className="suit">{SYMBOLS[card.suit]}</span>
    </div>
  )
}
