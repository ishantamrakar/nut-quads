"""
Closed-form poker math for decision feedback. All amounts are chips.

Conventions:
  pot      chips currently in the middle, including any bet you are facing
  to_call  chips you must add to call
  equity   your chance to win the pot at showdown (ties count as a fractional win), 0..1
"""

# Verdict thresholds, in big blinds of EV lost versus the best action.
GOOD_LOSS_BB = 0.25
MISTAKE_LOSS_BB = 1.0


def pot_odds(to_call, pot):
    """Equity needed for a call to break even: to_call / (pot + to_call)."""
    total = pot + to_call
    return to_call / total if total > 0 else 0.0


def ev_call(equity, pot, to_call):
    """EV of calling and then checking it down (no further betting), relative to folding (0)."""
    return equity * pot - (1.0 - equity) * to_call


def min_defense_frequency(bet, pot_before_bet):
    """How often a defender must continue so a pure bluff can't auto-profit: pot / (pot + bet)."""
    return pot_before_bet / (pot_before_bet + bet)


def spr(stack, pot):
    """Stack-to-pot ratio."""
    return stack / pot if pot > 0 else float("inf")


def bluff_fraction(bet, pot_before_bet):
    """Share of a GTO betting range that should be bluffs: bet / (pot + 2*bet)."""
    return bet / (pot_before_bet + 2.0 * bet)


def bluff_to_value_ratio(bet, pot_before_bet):
    """Bluffs per value bet in a balanced range, e.g. a pot-sized bet -> 0.5."""
    f = bluff_fraction(bet, pot_before_bet)
    return f / (1.0 - f)


def breakeven_fold_frequency(risk, pot):
    """How often the opponent must fold for a pure bluff risking `risk` into `pot` to break even."""
    return risk / (pot + risk)


def ev_pure_bluff(risk, pot, fold_freq):
    """EV of a bet that wins `pot` when it folds out and loses `risk` otherwise (zero equity when called)."""
    return fold_freq * pot - (1.0 - fold_freq) * risk


def verdict_for_loss(loss, big_blind):
    if loss <= GOOD_LOSS_BB * big_blind:
        return "good"
    if loss <= MISTAKE_LOSS_BB * big_blind:
        return "inaccuracy"
    return "mistake"


def grade_decision(action, equity, pot, to_call, call_amount, big_blind, raise_risk=None, stack=None):
    """
    Grades one decision and explains it. Returns a JSON-safe dict.

    Fold/call when facing a bet are graded: EV(call) is compared with EV(fold) = 0 and
    `evLoss` is the EV given up by the chosen action. Checks and raises are not graded
    (their EV depends on how the opponent responds) so verdict is 'info'; for a raise we
    report how often it must fold out opponents to break even as a pure bluff.

    The equity is against *random* opposing hands, so it overrates your hand when an
    opponent has shown strength. Treat the verdict as a baseline, not a solver answer.
    """
    out = {
        "action": action,
        "equity": equity,
        "pot": pot,
        "toCall": to_call,
        "requiredEquity": None,
        "evCall": None,
        "evFold": 0.0 if to_call > 0 else None,
        "bestAction": None,
        "evLoss": 0.0,
        "verdict": "info",
        "breakevenFold": None,
        "spr": spr(stack, pot) if stack is not None and pot > 0 else None,
        "message": "",
    }
    if to_call > 0 and action in ("fold", "call"):
        out["requiredEquity"] = pot_odds(call_amount, pot)
        out["evCall"] = ev_call(equity, pot, call_amount)
        best = "call" if out["evCall"] > 0 else "fold"
        out["bestAction"] = best
        chosen_ev = out["evCall"] if action == "call" else 0.0
        out["evLoss"] = max(0.0, max(out["evCall"], 0.0) - chosen_ev)
        out["verdict"] = verdict_for_loss(out["evLoss"], big_blind)
        out["message"] = (
            f"Equity {equity:.0%} vs {out['requiredEquity']:.0%} needed (pot odds). "
            f"Calling is {out['evCall']:+.1f} chips, folding is 0. "
            + (
                "Good decision."
                if out["verdict"] == "good"
                else f"{'Calling' if action == 'call' else 'Folding'} gave up about {out['evLoss']:.1f} chips; "
                     f"{best} was better."
            )
        )
    elif action in ("bet", "raise") and raise_risk:
        out["breakevenFold"] = breakeven_fold_frequency(raise_risk, pot)
        out["message"] = (
            f"Equity {equity:.0%}. Putting in {raise_risk} to win {pot}: as a pure bluff this needs "
            f"{out['breakevenFold']:.0%} folds to break even; your equity when called adds to that."
        )
    elif action == "check":
        out["message"] = f"Check. Your equity is {equity:.0%} against random hands."
    return out
