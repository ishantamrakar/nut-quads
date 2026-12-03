"""
Training drills: generate poker scenarios whose answers are known exactly, and grade guesses.

Level 1  hand vs hand: guess your chance to win (opponent's cards are face up).
Level 2  outs: count the cards that complete a draw.
Level 3  pot odds: work out the break-even percentage, then call or fold (opponent's cards face up).

new_scenario(level) -> (public, private). `public` is safe to send to the player; `private`
holds the answer. grade(private, answer) -> reveal dict.
"""
import itertools
import random
import uuid

from src.elements import Card
from src.fast_eval import _straight_high, category, category_name, evaluate

PREFLOP_ITERATIONS = 20000  # Monte Carlo samples for level 1 pre-flop spots (flop/turn spots are exact)
LEVELS = (1, 2, 3)


def cd(n):
    return {"rank": Card.RANKS[n // 4], "suit": Card.SUITS[n % 4]}


def cds(cards):
    return [cd(c) for c in cards]


def _pick(rng, rank, used, suit=None):
    """A random not-yet-used card of the given rank (and suit, if given)."""
    suits = [suit] if suit is not None else range(4)
    options = [rank * 4 + s for s in suits if rank * 4 + s not in used]
    card = rng.choice(options)
    used.add(card)
    return card


def _street(board):
    return {0: "Pre-Flop", 3: "Flop", 4: "Turn", 5: "River"}[len(board)]


# --------------------------------------------------------------------------- equity (hand vs hand)
def hand_vs_hand(hero, villain, board, rng=random):
    """
    Exact win/tie/lose probabilities for `hero` against a known `villain` hand.
    Flop, turn and river are enumerated exactly; pre-flop uses Monte Carlo.
    Returns {'equity', 'win', 'tie', 'lose'} (equity counts half of ties).
    """
    known = set(hero) | set(villain) | set(board)
    deck = [c for c in range(52) if c not in known]
    need = 5 - len(board)
    win = tie = total = 0
    if len(board) >= 3:
        runouts = itertools.combinations(deck, need)
    else:
        runouts = (rng.sample(deck, 5) for _ in range(PREFLOP_ITERATIONS))
    for extra in runouts:
        full = list(board) + list(extra)
        h = evaluate(hero + full)
        v = evaluate(villain + full)
        total += 1
        if h > v:
            win += 1
        elif h == v:
            tie += 1
    lose = total - win - tie
    return {
        "equity": (win + tie / 2) / total,
        "win": win / total,
        "tie": tie / total,
        "lose": lose / total,
    }


# --------------------------------------------------------------------------- level 1
def _l1_pair_vs_overcards(rng):
    used = set()
    p = rng.randint(0, 9)  # 2..J
    hero = [_pick(rng, p, used), _pick(rng, p, used)]
    villain = [_pick(rng, r, used) for r in rng.sample(range(p + 1, 13), 2)]
    return hero, villain, [], (
        "A pocket pair against two higher cards is only a small favorite. "
        "This matchup is the classic \"coin flip\"."
    )


def _l1_dominated(rng):
    used = set()
    top = rng.randint(9, 12)  # J..A shared by both hands
    better, worse = sorted(rng.sample(range(0, top), 2), reverse=True)
    hero_k, villain_k = (better, worse) if rng.random() < 0.5 else (worse, better)
    hero = [_pick(rng, top, used), _pick(rng, hero_k, used)]
    villain = [_pick(rng, top, used), _pick(rng, villain_k, used)]
    return hero, villain, [], (
        "When two hands share a card, the one with the better second card (the kicker) wins "
        "most of the time. The weaker hand is called \"dominated\"."
    )


def _l1_pair_vs_pair(rng):
    used = set()
    a, b = rng.sample(range(13), 2)
    hero = [_pick(rng, a, used), _pick(rng, a, used)]
    villain = [_pick(rng, b, used), _pick(rng, b, used)]
    return hero, villain, [], (
        "A higher pocket pair is a big favorite over a lower one: the lower pair needs to hit "
        "one of its two remaining cards."
    )


def _l1_suited_connectors(rng):
    used = set()
    r = rng.randint(2, 9)
    s = rng.randrange(4)
    hero = [_pick(rng, r, used, s), _pick(rng, r + 1, used, s)]
    q = rng.choice([x for x in range(13) if x not in (r, r + 1)])
    villain = [_pick(rng, q, used), _pick(rng, q, used)]
    return hero, villain, [], (
        "Suited, connected cards can make flushes and straights, so they hold up better against "
        "a pair than their high cards suggest."
    )


def _l1_random(rng, nboard):
    cards = rng.sample(range(52), 4 + nboard)
    hero, villain, board = cards[:2], cards[2:4], cards[4:]
    lesson = (
        "With no special pattern, compare high cards, pairs, suits and how connected the cards are."
        if nboard == 0
        else None
    )
    if nboard:
        h = category_name(evaluate(hero + board))
        v = category_name(evaluate(villain + board))
        lesson = (
            f"Right now you have {h} and your opponent has {v}, but there are still cards to come. "
            "Hands that can still improve (draws) are worth more than their current strength."
        )
    return hero, villain, board, lesson


def gen_level1(rng):
    kind = rng.choices(
        ["pair_vs_overcards", "dominated", "pair_vs_pair", "suited", "random", "flop", "turn"],
        weights=[2, 2, 2, 1, 1, 2, 1],
    )[0]
    if kind == "pair_vs_overcards":
        hero, villain, board, lesson = _l1_pair_vs_overcards(rng)
    elif kind == "dominated":
        hero, villain, board, lesson = _l1_dominated(rng)
    elif kind == "pair_vs_pair":
        hero, villain, board, lesson = _l1_pair_vs_pair(rng)
    elif kind == "suited":
        hero, villain, board, lesson = _l1_suited_connectors(rng)
    elif kind == "random":
        hero, villain, board, lesson = _l1_random(rng, 0)
    else:
        hero, villain, board, lesson = _l1_random(rng, 3 if kind == "flop" else 4)
    truth = hand_vs_hand(hero, villain, board, rng)
    sid = uuid.uuid4().hex[:12]
    public = {
        "id": sid, "level": 1, "street": _street(board),
        "hero": cds(hero), "villain": cds(villain), "board": cds(board),
    }
    private = {"id": sid, "level": 1, "truth": truth, "lesson": lesson}
    return public, private


def grade_level1(private, answer):
    guess = float(answer["guess"])
    if not 0 <= guess <= 100:
        raise ValueError("guess must be between 0 and 100.")
    t = private["truth"]
    true_pct = t["equity"] * 100
    error = abs(guess - true_pct)
    return {
        "level": 1,
        "guess": guess,
        "truePct": true_pct,
        "winPct": t["win"] * 100,
        "tiePct": t["tie"] * 100,
        "losePct": t["lose"] * 100,
        "error": error,
        "correct": error <= 5,
        "close": error <= 10,
        "lesson": private["lesson"],
    }


# --------------------------------------------------------------------------- level 2
def _flush_hit(cards):
    counts = [0, 0, 0, 0]
    for c in cards:
        counts[c & 3] += 1
    return max(counts) >= 5


def _straight_hit(cards):
    mask = 0
    for c in cards:
        mask |= 1 << (c >> 2)
    return _straight_high(mask) >= 0


def _max_suit(cards):
    counts = [0, 0, 0, 0]
    for c in cards:
        counts[c & 3] += 1
    return max(counts)


def _with_random_suits(rng, ranks):
    return [r * 4 + rng.randrange(4) for r in ranks]


def _t_flush(rng):
    s = rng.randrange(4)
    ranks = rng.sample(range(13), 5)
    other = rng.choice([x for x in range(4) if x != s])
    hero = [ranks[0] * 4 + s, ranks[1] * 4 + s]
    board = [ranks[2] * 4 + s, ranks[3] * 4 + s, ranks[4] * 4 + other]
    if _straight_hit(hero + board):
        return None
    return dict(
        hero=hero, board=board, hit=_flush_hit, expected=9,
        goal="Make a flush (five cards of the same suit)",
        lesson=(
            "There are 13 cards in each suit. You can see 4 of yours (2 in your hand, 2 on the board), "
            "so 9 are left. Each one completes the flush."
        ),
    )


def _t_oesd(rng):
    b = rng.randint(1, 8)
    four = [b, b + 1, b + 2, b + 3]
    rng.shuffle(four)
    forbidden = {b - 1, b + 4, *four}
    third = rng.choice([r for r in range(13) if r not in forbidden])
    cards = _with_random_suits(rng, four[:2]), _with_random_suits(rng, four[2:] + [third])
    hero, board = cards
    if _max_suit(hero + board) >= 4:
        return None
    return dict(
        hero=hero, board=board, hit=_straight_hit, expected=8,
        goal="Make a straight (five cards in a row)",
        lesson=(
            "You hold four cards in a row with both ends open. Either card at the top or the bottom "
            "completes the straight: 4 + 4 = 8 outs."
        ),
    )


def _t_gutshot(rng):
    b = rng.randint(0, 8)
    five = [b, b + 1, b + 2, b + 3, b + 4]
    missing = rng.choice([b + 1, b + 2, b + 3])
    held = [r for r in five if r != missing]
    rng.shuffle(held)
    third = rng.choice([r for r in range(13) if r not in five])
    hero = _with_random_suits(rng, held[:2])
    board = _with_random_suits(rng, held[2:] + [third])
    if _max_suit(hero + board) >= 4:
        return None
    return dict(
        hero=hero, board=board, hit=_straight_hit, expected=4,
        goal="Make a straight (five cards in a row)",
        lesson=(
            "You are missing one specific rank in the middle of your straight (a \"gutshot\"). "
            "Only 4 cards of that rank exist, so you have just 4 outs."
        ),
    )


def _t_overcards(rng):
    hr = rng.sample(range(8, 13), 2)
    board_ranks = rng.sample(range(0, min(hr)), 3)
    hero = _with_random_suits(rng, hr)
    if hero[0] == hero[1]:
        return None
    board = _with_random_suits(rng, board_ranks)
    return dict(
        hero=hero, board=board,
        hit=lambda cards, hr=tuple(hr): any(sum(1 for c in cards if c >> 2 == r) >= 2 for r in hr),
        expected=6,
        goal="Pair one of your hole cards",
        lesson=(
            "Each of your two high cards has 3 matching cards left in the deck. "
            "Pairing either one gives you 3 + 3 = 6 outs."
        ),
    )


def _t_set(rng):
    p = rng.randrange(13)
    s1, s2 = rng.sample(range(4), 2)
    hero = [p * 4 + s1, p * 4 + s2]
    board = _with_random_suits(rng, rng.sample([r for r in range(13) if r != p], 3))
    return dict(
        hero=hero, board=board,
        hit=lambda cards, p=p: sum(1 for c in cards if c >> 2 == p) >= 3,
        expected=2,
        goal="Make three of a kind with your pocket pair",
        lesson=(
            "A pocket pair has only 2 cards of its rank left in the deck, so you have just 2 outs "
            "to make three of a kind."
        ),
    )


_L2_TEMPLATES = [_t_flush, _t_flush, _t_oesd, _t_oesd, _t_gutshot, _t_overcards, _t_set]


def count_outs(hero, board, hit):
    """Exact outs on the next card, and the exact chance to hit by the river."""
    known = set(hero) | set(board)
    deck = [c for c in range(52) if c not in known]
    outs = [c for c in deck if hit(hero + board + [c])]
    total = hits = 0
    for a, b in itertools.combinations(deck, 2):
        total += 1
        if hit(hero + board + [a, b]):
            hits += 1
    return outs, hits / total


def gen_level2(rng):
    while True:
        t = rng.choice(_L2_TEMPLATES)(rng)
        if t is None:
            continue
        outs, by_river = count_outs(t["hero"], t["board"], t["hit"])
        if len(outs) != t["expected"]:
            continue  # the board accidentally created extra outs: try again
        break
    sid = uuid.uuid4().hex[:12]
    public = {
        "id": sid, "level": 2, "street": "Flop",
        "hero": cds(t["hero"]), "board": cds(t["board"]), "goal": t["goal"],
    }
    private = {
        "id": sid, "level": 2, "outs": outs, "byRiver": by_river,
        "unseen": 52 - 5, "lesson": t["lesson"],
    }
    return public, private


def grade_level2(private, answer):
    guess = int(answer["outs"])
    if not 0 <= guess <= 47:
        raise ValueError("outs must be between 0 and 47.")
    n = len(private["outs"])
    return {
        "level": 2,
        "guess": guess,
        "outs": n,
        "outCards": cds(private["outs"]),
        "chanceNextCardPct": n / private["unseen"] * 100,
        "chanceByRiverPct": private["byRiver"] * 100,
        "rule4Pct": n * 4,
        "rule2Pct": n * 2,
        "error": abs(guess - n),
        "correct": guess == n,
        "close": abs(guess - n) <= 1,
        "lesson": private["lesson"],
    }


# --------------------------------------------------------------------------- level 3
_POTS = [60, 120, 180, 240]
_BET_FRACTIONS = [(1, 4), (1, 3), (1, 2), (2, 3), (3, 4), (1, 1), (3, 2)]


def gen_level3(rng):
    pot = rng.choice(_POTS)
    num, den = rng.choice(_BET_FRACTIONS)
    bet = pot * num // den
    required = bet / (pot + 2 * bet)
    nboard = rng.choice([3, 4])
    best = None
    for _ in range(80):
        cards = rng.sample(range(52), 4 + nboard)
        hero, villain, board = cards[:2], cards[2:4], cards[4:]
        truth = hand_vs_hand(hero, villain, board, rng)
        gap = abs(truth["equity"] - required)
        if best is None or gap < best[0]:
            best = (gap, hero, villain, board, truth)
        if gap <= 0.12 and 0.08 <= truth["equity"] <= 0.92:
            best = (gap, hero, villain, board, truth)
            break
    _, hero, villain, board, truth = best
    sid = uuid.uuid4().hex[:12]
    public = {
        "id": sid, "level": 3, "street": _street(board), "pot": pot, "bet": bet,
        "hero": cds(hero), "villain": cds(villain), "board": cds(board),
    }
    private = {"id": sid, "level": 3, "pot": pot, "bet": bet, "truth": truth}
    return public, private


def grade_level3(private, answer):
    needed = float(answer["needed"])
    decision = answer["decision"]
    if not 0 <= needed <= 100:
        raise ValueError("needed must be between 0 and 100.")
    if decision not in ("call", "fold"):
        raise ValueError("decision must be 'call' or 'fold'.")
    pot, bet, eq = private["pot"], private["bet"], private["truth"]["equity"]
    required = bet / (pot + 2 * bet)
    ev_call = eq * (pot + bet) - (1 - eq) * bet
    best = "call" if ev_call > 0 else "fold"
    close_call = abs(ev_call) <= 0.03 * (pot + bet)
    decision_ok = decision == best or close_call
    if decision == best:
        ev_loss = 0.0
    else:
        ev_loss = abs(ev_call)
    needed_ok = abs(needed - required * 100) <= 3
    return {
        "level": 3,
        "neededGuess": needed,
        "neededTruePct": required * 100,
        "neededCorrect": needed_ok,
        "decision": decision,
        "bestAction": best,
        "decisionCorrect": decision_ok,
        "closeCall": close_call,
        "equityPct": eq * 100,
        "winPct": private["truth"]["win"] * 100,
        "tiePct": private["truth"]["tie"] * 100,
        "evCall": ev_call,
        "evLoss": ev_loss,
        "pot": pot,
        "bet": bet,
        "correct": needed_ok and decision_ok,
        "close": needed_ok or decision_ok,
        "error": abs(needed - required * 100),
    }


# --------------------------------------------------------------------------- entry points
_GENERATORS = {1: gen_level1, 2: gen_level2, 3: gen_level3}
_GRADERS = {1: grade_level1, 2: grade_level2, 3: grade_level3}


def new_scenario(level, rng=None):
    if level not in _GENERATORS:
        raise ValueError(f"level must be one of {LEVELS}.")
    return _GENERATORS[level](rng or random.Random())


def grade(private, answer):
    try:
        return _GRADERS[private["level"]](private, answer)
    except (KeyError, TypeError) as e:
        raise ValueError(f"Missing or invalid answer field: {e}") from e
