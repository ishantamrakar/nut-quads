"""
Fast 5-7 card hand evaluator for simulation / equity / CFR work.

Cards are ints 0..51: card = rank * 4 + suit, rank 0 (2) .. 12 (A), suit 0..3
(clubs, diamonds, hearts, spades; same order as Card.SUITS).

evaluate(cards) returns an int; a bigger int is a better hand and equal ints tie.
The category is in the top bits: score >> 20 -> 0 high card .. 8 straight flush
(a royal flush is just the ace-high straight flush).
"""
from src.elements import Card

RANK_INDEX = {r: i for i, r in enumerate(Card.RANKS)}
SUIT_INDEX = {s: i for i, s in enumerate(Card.SUITS)}
CATEGORY_NAMES = [
    "High Card", "Pair", "Two Pair", "Trips", "Straight",
    "Flush", "Full House", "Quads", "Straight Flush",
]

_WHEEL = 0b1000000001111  # A,5,4,3,2
_STRAIGHT_MASKS = [(0b11111 << (h - 4), h) for h in range(12, 3, -1)]


def card_to_int(card):
    return RANK_INDEX[card.rank] * 4 + SUIT_INDEX[card.suit]


def int_to_card(n):
    return Card(Card.RANKS[n // 4], Card.SUITS[n % 4])


def _straight_high(mask):
    """Highest card (rank index) of a straight inside the rank bitmask, or -1."""
    for m, h in _STRAIGHT_MASKS:
        if mask & m == m:
            return h
    if mask & _WHEEL == _WHEEL:
        return 3
    return -1


def _pack(category, ranks):
    score = category
    for i in range(5):
        score = (score << 4) | (ranks[i] if i < len(ranks) else 0)
    return score


def _top(mask, n):
    out = []
    for r in range(12, -1, -1):
        if mask >> r & 1:
            out.append(r)
            if len(out) == n:
                break
    return out


def evaluate(cards):
    rank_count = [0] * 13
    suit_mask = [0, 0, 0, 0]
    suit_count = [0, 0, 0, 0]
    mask = 0
    for c in cards:
        r = c >> 2
        s = c & 3
        rank_count[r] += 1
        suit_mask[s] |= 1 << r
        suit_count[s] += 1
        mask |= 1 << r

    for s in range(4):
        if suit_count[s] >= 5:
            fm = suit_mask[s]
            h = _straight_high(fm)
            if h >= 0:
                return _pack(8, [h])
            flush = _top(fm, 5)
            break
    else:
        flush = None

    quads, trips, pairs = [], [], []
    for r in range(12, -1, -1):
        n = rank_count[r]
        if n == 4:
            quads.append(r)
        elif n == 3:
            trips.append(r)
        elif n == 2:
            pairs.append(r)

    if quads:
        q = quads[0]
        kicker = _top(mask & ~(1 << q), 1)
        return _pack(7, [q] + kicker)
    if trips and (len(trips) > 1 or pairs):
        t = trips[0]
        p = max(trips[1:] + pairs)
        return _pack(6, [t, p])
    if flush:
        return _pack(5, flush)
    h = _straight_high(mask)
    if h >= 0:
        return _pack(4, [h])
    if trips:
        t = trips[0]
        return _pack(3, [t] + _top(mask & ~(1 << t), 2))
    if len(pairs) >= 2:
        hi, lo = pairs[0], pairs[1]
        return _pack(2, [hi, lo] + _top(mask & ~(1 << hi) & ~(1 << lo), 1))
    if pairs:
        p = pairs[0]
        return _pack(1, [p] + _top(mask & ~(1 << p), 3))
    return _pack(0, _top(mask, 5))


def category(score):
    return score >> 20


def category_name(score):
    if score >> 20 == 8 and (score >> 16) & 0xF == 12:
        return "Royal Flush"
    return CATEGORY_NAMES[score >> 20]


def best_five(cards):
    """The best 5-card hand (as card ints) out of 5-7 cards. Brute force: use only for display."""
    from itertools import combinations
    if len(cards) <= 5:
        return list(cards)
    return list(max(combinations(cards, 5), key=evaluate))
