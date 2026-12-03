"""Monte Carlo equity calculator built on the fast evaluator."""
import random

from src.fast_eval import evaluate


def parse_cards(text):
    """'As Kh' -> [51, 34]. Ranks 23456789TJQKA, suits cdhs."""
    ranks = "23456789TJQKA"
    suits = "cdhs"
    return [ranks.index(t[0]) * 4 + suits.index(t[1]) for t in text.split()]


def equity(hole, board=(), opponents=1, iterations=20000, rng=random, opponent_hands=None):
    """
    Estimated equity (win probability + half of ties, split properly among tied players)
    of `hole` against random hands (or the exact `opponent_hands` if given).

    hole / board / opponent_hands entries are lists of card ints. Returns a float in [0, 1].
    """
    hole = list(hole)
    board = list(board)
    fixed = [list(h) for h in (opponent_hands or [])]
    n_random = opponents - len(fixed) if opponent_hands else opponents
    known = set(hole) | set(board) | {c for h in fixed for c in h}
    deck = [c for c in range(52) if c not in known]
    need_board = 5 - len(board)
    draw = need_board + 2 * n_random

    total = 0.0
    for _ in range(iterations):
        sample = rng.sample(deck, draw)
        full_board = board + sample[:need_board]
        mine = evaluate(hole + full_board)
        best_other = -1
        tie_count = 0
        for h in fixed:
            s = evaluate(h + full_board)
            if s > best_other:
                best_other = s
                tie_count = 1
            elif s == best_other:
                tie_count += 1
        idx = need_board
        for _ in range(n_random):
            s = evaluate(sample[idx:idx + 2] + full_board)
            idx += 2
            if s > best_other:
                best_other = s
                tie_count = 1
            elif s == best_other:
                tie_count += 1
        if mine > best_other:
            total += 1.0
        elif mine == best_other:
            total += 1.0 / (tie_count + 1)
    return total / iterations
