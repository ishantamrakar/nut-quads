import random

import pytest

from server.app import app
from src import training
from src.equity import parse_cards
from src.fast_eval import evaluate


@pytest.fixture(autouse=True)
def fast_preflop(monkeypatch):
    monkeypatch.setattr(training, "PREFLOP_ITERATIONS", 2000)


def ints(cards):
    return [c["rank"] for c in cards]


def card_ids(public, *keys):
    ranks = "23456789TJQKA"
    suits = ["clubs", "diamonds", "hearts", "spades"]
    return [ranks.index(c["rank"]) * 4 + suits.index(c["suit"]) for k in keys for c in public[k]]


def test_hand_vs_hand_exact_enumeration():
    r = training.hand_vs_hand(parse_cards("As Ad"), parse_cards("Ks Kd"), parse_cards("2c 7h 9d"))
    assert r["win"] + r["tie"] + r["lose"] == pytest.approx(1.0)
    assert r["equity"] > 0.9
    # on the river there is nothing left to come
    r = training.hand_vs_hand(parse_cards("As Ad"), parse_cards("Ks Kd"), parse_cards("2c 7h 9d Jc 3s"))
    assert r["equity"] == 1.0
    tie = training.hand_vs_hand(parse_cards("2c 3d"), parse_cards("4c 5d"), parse_cards("Ah Kh Qh Jh Th"))
    assert tie["tie"] == 1.0 and tie["equity"] == 0.5


def test_preflop_known_matchups():
    rng = random.Random(3)
    training.PREFLOP_ITERATIONS = 30000
    try:
        aa_kk = training.hand_vs_hand(parse_cards("As Ad"), parse_cards("Ks Kd"), [], rng)
    finally:
        training.PREFLOP_ITERATIONS = 2000
    assert abs(aa_kk["equity"] - 0.82) < 0.02


def test_level1_scenarios_are_valid():
    rng = random.Random(11)
    for _ in range(40):
        public, private = training.new_scenario(1, rng)
        cards = card_ids(public, "hero", "villain", "board")
        assert len(cards) == len(set(cards)) and len(public["hero"]) == 2 and len(public["villain"]) == 2
        assert len(public["board"]) in (0, 3, 4)
        assert "truth" not in public and "lesson" not in public
        reveal = training.grade(private, {"guess": private["truth"]["equity"] * 100})
        assert reveal["correct"] and reveal["error"] == pytest.approx(0)


def test_level1_grading_bands():
    _, private = training.new_scenario(1, random.Random(1))
    true = private["truth"]["equity"] * 100
    off = lambda d: training.grade(private, {"guess": min(100, max(0, true + d))})
    assert off(4)["correct"] and not off(7)["correct"] and off(7)["close"] and not off(15)["close"]
    with pytest.raises(ValueError):
        training.grade(private, {"guess": 120})


def test_level2_outs_are_exact_and_match_templates():
    rng = random.Random(5)
    seen = set()
    for _ in range(60):
        public, private = training.new_scenario(2, rng)
        cards = card_ids(public, "hero", "board")
        assert len(cards) == 5 == len(set(cards))
        n = len(private["outs"])
        seen.add(n)
        assert not set(private["outs"]) & set(cards)
        reveal = training.grade(private, {"outs": n})
        assert reveal["correct"] and reveal["outs"] == n
        assert 0 < reveal["chanceByRiverPct"] < 100
        # the rule of 4 is a decent approximation for these small draws
        assert abs(reveal["rule4Pct"] - reveal["chanceByRiverPct"]) < 6
    assert seen >= {2, 4, 6, 8, 9}


def test_level2_flush_draw_chance_known_value():
    hero = parse_cards("Ah 7h")
    board = parse_cards("Kh 2h 9c")
    outs, by_river = training.count_outs(hero, board, training._flush_hit)
    assert len(outs) == 9
    # 9 outs on the flop: 1 - C(38,2)/C(47,2) = 0.3497
    assert by_river == pytest.approx(0.3497, abs=0.001)


def test_level3_scenarios_and_grading():
    rng = random.Random(21)
    for _ in range(25):
        public, private = training.new_scenario(3, rng)
        assert public["pot"] in (60, 120, 180, 240) and public["bet"] > 0
        cards = card_ids(public, "hero", "villain", "board")
        assert len(cards) == len(set(cards))
        required = public["bet"] / (public["pot"] + 2 * public["bet"]) * 100
        eq = private["truth"]["equity"] * 100
        best = "call" if eq / 100 * (public["pot"] + public["bet"]) - (1 - eq / 100) * public["bet"] > 0 else "fold"
        good = training.grade(private, {"needed": required, "decision": best})
        assert good["neededCorrect"] and good["decisionCorrect"] and good["correct"] and good["evLoss"] == 0
        worse = "fold" if best == "call" else "call"
        bad = training.grade(private, {"needed": required + 20, "decision": worse})
        assert not bad["neededCorrect"] and bad["evLoss"] >= 0 and not bad["correct"] or bad["closeCall"]


def test_level3_pot_odds_formula():
    # pot 120, bet 60: you pay 60 to win 180 -> need 60 / 240 = 25%
    private = {"id": "x", "level": 3, "pot": 120, "bet": 60,
               "truth": {"equity": 0.40, "win": 0.40, "tie": 0.0, "lose": 0.6}}
    r = training.grade(private, {"needed": 25, "decision": "call"})
    assert r["neededTruePct"] == pytest.approx(25.0)
    assert r["evCall"] == pytest.approx(0.40 * 180 - 0.60 * 60)
    assert r["bestAction"] == "call" and r["correct"]
    folded = training.grade(private, {"needed": 25, "decision": "fold"})
    assert not folded["decisionCorrect"] and folded["evLoss"] == pytest.approx(r["evCall"])


def test_invalid_level_and_fields():
    with pytest.raises(ValueError):
        training.new_scenario(9)
    _, private = training.new_scenario(3, random.Random(2))
    with pytest.raises(ValueError):
        training.grade(private, {"needed": 10})
    with pytest.raises(ValueError):
        training.grade(private, {"needed": 10, "decision": "raise"})


def test_training_api_round_trip():
    client = app.test_client()
    for level, answer in [(1, {"guess": 50}), (2, {"outs": 9}), (3, {"needed": 25, "decision": "call"})]:
        r = client.post("/api/train/new", json={"level": level})
        assert r.status_code == 200
        public = r.get_json()
        assert public["level"] == level and "truth" not in public and "outs" not in public
        ans = client.post("/api/train/answer", json={"id": public["id"], **answer})
        assert ans.status_code == 200 and ans.get_json()["level"] == level
        # a scenario can only be answered once
        assert client.post("/api/train/answer", json={"id": public["id"], **answer}).status_code == 404
    assert client.post("/api/train/new", json={"level": 7}).status_code == 400
    public = client.post("/api/train/new", json={"level": 1}).get_json()
    assert client.post("/api/train/answer", json={"id": public["id"], "guess": "abc"}).status_code == 400
    # a rejected answer keeps the scenario, so the player can retry
    assert client.post("/api/train/answer", json={"id": public["id"], "guess": 40}).status_code == 200
