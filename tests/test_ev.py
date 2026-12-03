import pytest

from src import ev
from src.elements import Card
from src.game import GameEngine, Player


def test_pot_odds_and_ev_call():
    # facing a 50 bet into 100: pot is 150, call 50 -> need 25%
    assert ev.pot_odds(50, 150) == pytest.approx(0.25)
    assert ev.ev_call(0.25, 150, 50) == pytest.approx(0.0)
    assert ev.ev_call(0.5, 150, 50) == pytest.approx(50.0)
    assert ev.ev_call(0.1, 150, 50) < 0


def test_mdf_bluff_ratio_and_breakeven_fold():
    assert ev.min_defense_frequency(100, 100) == pytest.approx(0.5)     # pot-size bet
    assert ev.min_defense_frequency(50, 100) == pytest.approx(2 / 3)    # half-pot bet
    assert ev.bluff_fraction(100, 100) == pytest.approx(1 / 3)          # pot bet: 1/3 of range bluffs
    assert ev.bluff_to_value_ratio(100, 100) == pytest.approx(0.5)      # 2 value : 1 bluff
    assert ev.breakeven_fold_frequency(100, 100) == pytest.approx(0.5)
    assert ev.ev_pure_bluff(100, 100, 0.5) == pytest.approx(0.0)
    assert ev.spr(900, 100) == pytest.approx(9.0)


def test_grade_call_and_fold_decisions():
    good_call = ev.grade_decision("call", 0.40, 150, 50, 50, 10)
    assert good_call["bestAction"] == "call" and good_call["verdict"] == "good" and good_call["evLoss"] == 0

    bad_fold = ev.grade_decision("fold", 0.40, 150, 50, 50, 10)
    assert bad_fold["verdict"] == "mistake" and bad_fold["evLoss"] == pytest.approx(ev.ev_call(0.40, 150, 50))

    bad_call = ev.grade_decision("call", 0.10, 150, 50, 50, 10)
    assert bad_call["bestAction"] == "fold" and bad_call["verdict"] == "mistake"
    assert bad_call["evLoss"] == pytest.approx(-ev.ev_call(0.10, 150, 50))

    good_fold = ev.grade_decision("fold", 0.10, 150, 50, 50, 10)
    assert good_fold["verdict"] == "good" and good_fold["evLoss"] == 0

    # a near-break-even decision either way is not an error
    assert ev.grade_decision("fold", 0.26, 150, 50, 50, 10)["verdict"] == "good"


def test_grade_raise_and_check_are_info_only():
    r = ev.grade_decision("raise", 0.3, 100, 20, 20, 10, raise_risk=60)
    assert r["verdict"] == "info" and r["breakevenFold"] == pytest.approx(60 / 160)
    assert ev.grade_decision("check", 0.5, 30, 0, 0, 10)["verdict"] == "info"


def _rig_hand(player, text):
    suits = {"c": "clubs", "d": "diamonds", "h": "hearts", "s": "spades"}
    player.hand.cards = [Card(t[0], suits[t[1]]) for t in text.split()]


def test_engine_grades_human_decisions():
    human = Player("You", 1000, is_human=True)
    engine = GameEngine([human, Player("B1", 1000), Player("B2", 1000)], 5, 10)
    engine.feedback_iterations = 2000
    engine.start_new_round()
    for _ in range(20):  # play bots until it is the human's turn
        if engine.game_state.get_active_player() is human:
            break
        engine.apply_action(engine.game_state.get_active_player(), *engine.decide_bot_action(engine.game_state.get_active_player()))
    assert engine.game_state.get_active_player() is human
    _rig_hand(human, "As Ad")
    engine.apply_action(human, "fold")
    fb = engine.last_feedback
    assert fb["action"] == "fold" and fb["verdict"] in ("inaccuracy", "mistake")  # folding aces for 10 is wrong
    assert fb["equity"] > 0.6 and fb["evLoss"] > 0
    state = engine.get_public_state()
    assert state["feedback"]["action"] == "fold"
    assert state["evLossTotal"] == pytest.approx(fb["evLoss"])
