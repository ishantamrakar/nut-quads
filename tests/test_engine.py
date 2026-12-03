import random

import pytest

from src.elements import Card
from src.game import GameEngine, Player


def make_engine(stacks, sb=5, bb=10):
    players = [Player(f"P{i}", s) for i, s in enumerate(stacks)]
    return GameEngine(players, sb, bb), players


def total_chips(engine):
    return sum(p.chips for p in engine.game_state.players) + engine.game_state.pot


def rig(engine, hands, board):
    """Overrides dealt cards: hands = {player_index: 'As Kd'}, board = 'Qh Jh Th 2c 3d'."""
    suits = {"c": "clubs", "d": "diamonds", "h": "hearts", "s": "spades"}
    mk = lambda s: Card(s[0], suits[s[1]])
    for i, h in hands.items():
        engine.game_state.players[i].hand.cards = [mk(x) for x in h.split()]
    # Next streets are dealt from the top of the deck (pop from the end).
    cards = [mk(x) for x in board.split()]
    for c in cards:
        engine.deck.cards = [d for d in engine.deck.cards if d != c]
    engine.deck.cards.extend(reversed(cards))


def act(engine, action, amount=None):
    engine.apply_action(engine.game_state.get_active_player(), action, amount)


def test_blinds_posted_and_kept_preflop():
    engine, players = make_engine([1000] * 4)
    engine.start_new_round()
    gs = engine.game_state
    assert gs.pot == 15
    assert gs.current_bet == 10
    assert players[gs.small_blind_position].current_bet_in_round == 5
    assert players[gs.big_blind_position].current_bet_in_round == 10
    # UTG (left of BB) acts first and must pay 10 to call
    assert gs.active_player_index == (gs.big_blind_position + 1) % 4
    legal = engine.get_legal_actions(gs.get_active_player())
    assert legal["callAmount"] == 10
    assert set(legal["actions"]) == {"fold", "call", "raise"}
    assert legal["minRaiseTo"] == 20


def test_heads_up_dealer_posts_small_blind_and_acts_first():
    engine, players = make_engine([1000, 1000])
    engine.start_new_round()
    gs = engine.game_state
    assert gs.small_blind_position == gs.dealer_position
    assert gs.active_player_index == gs.dealer_position
    act(engine, "call")
    # BB gets the option
    assert gs.get_active_player().is_big_blind
    assert "check" in engine.get_legal_actions(gs.get_active_player())["actions"]
    act(engine, "check")
    assert gs.round_name == "Flop"
    # post-flop the non-dealer acts first heads-up
    assert not gs.get_active_player().is_dealer


def test_everyone_folds_to_big_blind():
    engine, players = make_engine([1000] * 3)
    engine.start_new_round()
    act(engine, "fold")
    act(engine, "fold")
    assert engine.hand_over
    assert engine.result["showdown"] is False
    bb = next(p for p in players if p.is_big_blind)
    assert bb.chips == 1005
    assert total_chips(engine) == 3000


def test_bb_option_check_ends_preflop():
    engine, players = make_engine([1000] * 3)
    engine.start_new_round()
    act(engine, "call")
    act(engine, "call")  # SB completes
    assert engine.game_state.round_name == "Pre-Flop"
    assert engine.game_state.get_active_player().is_big_blind
    act(engine, "check")
    assert engine.game_state.round_name == "Flop"
    assert len(engine.game_state.community_cards) == 3


def test_raise_reopens_action_and_min_raise_enforced():
    engine, players = make_engine([1000] * 3)
    engine.start_new_round()
    with pytest.raises(ValueError):
        act(engine, "raise", 15)  # below min raise-to (20)
    act(engine, "raise", 40)
    legal = engine.get_legal_actions(engine.game_state.get_active_player())
    assert legal["minRaiseTo"] == 70  # 40 + increment of 30
    act(engine, "call")
    act(engine, "call")
    assert engine.game_state.round_name == "Flop"
    assert engine.game_state.pot == 120


def test_cannot_act_out_of_turn():
    engine, players = make_engine([1000] * 3)
    engine.start_new_round()
    other = players[(engine.game_state.active_player_index + 1) % 3]
    with pytest.raises(ValueError):
        engine.apply_action(other, "call")


def test_all_in_side_pots():
    # P0 short (100), P1 medium (300), P2 big (1000). Everyone all-in pre-flop.
    engine, players = make_engine([100, 300, 1000])
    engine.start_new_round()
    rig(engine, {0: "As Ad", 1: "Ks Kd", 2: "Qs Qd"}, "2c 5d 8h Jc 3s")
    gs = engine.game_state
    while not engine.hand_over:
        p = gs.get_active_player()
        legal = engine.get_legal_actions(p)
        if "raise" in legal["actions"]:
            engine.apply_action(p, "raise", legal["maxRaiseTo"])
        else:
            engine.apply_action(p, "call")
    # P0 wins the main pot (3*100), P1 wins the side pot (2*200), P2 gets 700 uncalled back
    assert players[0].chips == 300
    assert players[1].chips == 400
    assert players[2].chips == 700  # uncalled part of the big stack comes back
    assert sum(p.chips for p in players) == 1400
    assert len(engine.result["pots"]) == 3
    assert gs.pot == 0


def test_split_pot_gives_odd_chip_to_first_winner():
    engine, players = make_engine([1000] * 3, sb=5, bb=10)
    engine.start_new_round()
    # Seats: P0 dealer/UTG, P1 SB, P2 BB. P0 and P2 tie on the board; the SB folds 5 dead -> pot 25.
    rig(engine, {0: "2c 3d", 1: "4c 5d", 2: "6c 7d"}, "Ah Kh Qh Jh Th")
    act(engine, "call")   # P0
    act(engine, "fold")   # P1 (SB)
    act(engine, "check")  # P2 (BB option)
    while not engine.hand_over:
        act(engine, "check")
    assert sorted(engine.result["payouts"].values()) == [12, 13]
    assert sum(p.chips for p in players) == 3000
    # the odd chip goes to the winner closest to the left of the dealer: P2 (BB)
    assert engine.result["payouts"]["P2"] == 13


def test_busted_players_are_skipped():
    engine, players = make_engine([1000, 0, 1000, 1000])
    engine.start_new_round()
    assert players[1].sitting_out
    assert len(players[1].hand) == 0
    assert not players[1].is_small_blind and not players[1].is_big_blind
    assert engine.game_state.pot == 15


def test_short_blind_goes_all_in():
    engine, players = make_engine([1000, 1000, 7])
    engine.start_new_round()
    short = players[2]  # P2 is the big blind (dealer P0, SB P1)
    assert short.is_big_blind
    assert short.all_in and short.current_bet_in_round == 7 and short.chips == 0
    assert engine.game_state.current_bet == 10  # the others still face a full big blind


def test_short_all_in_raise_does_not_reopen_raising():
    engine, players = make_engine([1000, 1000, 75])
    engine.start_new_round()
    gs = engine.game_state
    act(engine, "call")    # P0 (dealer/UTG)
    act(engine, "call")    # P1 (SB)
    act(engine, "check")   # P2 (BB)
    assert gs.round_name == "Flop"
    act(engine, "bet", 50)             # P1 acts first post-flop
    p2 = gs.get_active_player()
    assert p2 is players[2]
    legal = engine.get_legal_actions(p2)
    assert legal["maxRaiseTo"] == 65   # all-in is only +15 over the bet: a short raise
    act(engine, "raise", 65)
    assert p2.all_in
    # P0 has not acted yet, so P0 may still re-raise
    assert "raise" in engine.get_legal_actions(players[0])["actions"]
    act(engine, "call")
    # P1 already acted and faces the short all-in: may only call or fold
    legal = engine.get_legal_actions(players[1])
    assert "raise" not in legal["actions"]
    assert legal["callAmount"] == 15


def test_chip_conservation_fuzz():
    random.seed(1234)
    for game in range(40):
        n = random.randint(2, 6)
        stacks = [random.choice([20, 50, 200, 1000]) for _ in range(n)]
        engine, players = make_engine(stacks)
        expected = sum(stacks)
        for _ in range(25):
            if sum(1 for p in players if p.chips > 0) < 2:
                break
            engine.start_new_round()
            steps = 0
            while not engine.hand_over:
                p = engine.game_state.get_active_player()
                action, amount = engine.decide_bot_action(p)
                engine.apply_action(p, action, amount)
                assert total_chips(engine) == expected
                steps += 1
                assert steps < 500
            assert engine.game_state.pot == 0
            assert sum(p.chips for p in players) == expected
            assert all(p.chips >= 0 for p in players)
            assert sum(engine.result["payouts"].values()) == sum(pt["amount"] for pt in engine.result["pots"])


def test_random_legal_actions_fuzz():
    """Players choose uniformly random legal actions (incl. min/max raises)."""
    random.seed(99)
    for game in range(60):
        n = random.randint(2, 6)
        stacks = [random.randint(1, 400) for _ in range(n)]
        engine, players = make_engine(stacks)
        expected = sum(stacks)
        for _ in range(15):
            if sum(1 for p in players if p.chips > 0) < 2:
                break
            engine.start_new_round()
            while not engine.hand_over:
                p = engine.game_state.get_active_player()
                legal = engine.get_legal_actions(p)
                assert legal["actions"], "active player must have a legal action"
                action = random.choice(legal["actions"])
                amount = None
                if action in ("bet", "raise"):
                    amount = random.choice([legal["minRaiseTo"], legal["maxRaiseTo"],
                                            random.randint(legal["minRaiseTo"], legal["maxRaiseTo"])])
                engine.apply_action(p, action, amount)
            assert sum(p.chips for p in players) == expected


def test_folded_human_still_sees_own_hand_but_not_other_folded_hands():
    human = Player("You", 1000, is_human=True)
    engine = GameEngine([human, Player("B1", 1000), Player("B2", 1000)], 5, 10)
    engine.feedback_iterations = 200
    engine.start_new_round()
    while engine.game_state.get_active_player() is not human:
        bot = engine.game_state.get_active_player()
        engine.apply_action(bot, "fold")
        if engine.hand_over:
            return  # everyone folded before the human acted; nothing to check
    engine.apply_action(human, "fold")
    state = engine.get_public_state()
    me = state["players"][0]
    assert me["folded"] and me["cards"] is not None and len(me["cards"]) == 2
    for other in state["players"][1:]:
        if other["folded"]:
            assert other["cards"] is None and not other["hasCards"]
