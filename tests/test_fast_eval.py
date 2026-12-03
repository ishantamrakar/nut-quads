import random

from src.equity import equity, parse_cards
from src.fast_eval import best_five, category, category_name, evaluate


def ev(text):
    return evaluate(parse_cards(text))


def test_categories():
    assert category_name(ev("Ah Kh Qh Jh Th 2d 3c")) == "Royal Flush"
    assert category_name(ev("9s Ts Js Qs Ks 2d 3c")) == "Straight Flush"
    assert category_name(ev("As Ad Ah Ac Ks 2d 3c")) == "Quads"
    assert category_name(ev("Ks Kd Kh Qs Qc 2d 3c")) == "Full House"
    assert category_name(ev("Ah Th 7h Jh 2h 5d 3c")) == "Flush"
    assert category_name(ev("6s 7d 8h 9c Ts 2d 3c")) == "Straight"
    assert category_name(ev("Js Jd Jh Ac Ks 2d 3c")) == "Trips"
    assert category_name(ev("Ks Kd Qh Qc As 2d 3c")) == "Two Pair"
    assert category_name(ev("As Kd Ah Qc Js 2d 3c")) == "Pair"
    assert category_name(ev("As Kd Qh Jc 9s 2d 3c")) == "High Card"


def test_full_house_picks_best_pair_with_two_trips_or_pairs():
    assert ev("Ks Kd Kh Qs Qc Qd 2c") == ev("Ks Kd Kh Qs Qc 2d 3c")  # two trips: the lower trips act as the pair
    assert ev("Ks Kd Kh Qs Qc Jd Jc") == ev("Ks Kd Kh Qs Qc 2d 3c")  # QQ beats JJ, same full house


def test_wheel_is_lowest_straight_and_straight_flush_beats_quads():
    wheel = ev("As 2d 3h 4c 5s Kd Qc")
    assert category(wheel) == 4 and ev("6s 2d 3h 4c 5s Kd Qc") > wheel
    assert ev("5h 4h 3h 2h Ah Kd Kc") > ev("As Ad Ah Ac Ks 2d 3c")


def test_kickers_and_ties():
    assert ev("As Kd Ah 7c 5s 2d 3c") > ev("As Qd Ah 7c 5s 2d 3c")
    assert ev("2c 3d Ah Kh Qh Jh Th") == ev("4c 5d Ah Kh Qh Jh Th")  # board plays


def test_flush_beats_straight_and_higher_flush_wins():
    assert ev("Ah 9h 7h 3h 2h Kd Kc") > ev("6s 7d 8h 9c Ts 2d 3c")
    assert ev("Ah 9h 7h 3h 2h Kd Kc") > ev("Kh 9h 7h 3h 2h Ad Ac")


def test_best_five_scores_the_same_as_seven():
    random.seed(5)
    for _ in range(300):
        seven = random.sample(range(52), 7)
        five = best_five(seven)
        assert len(five) == 5 and set(five) <= set(seven)
        assert evaluate(five) == evaluate(seven)


def test_equity_known_matchups():
    rng = random.Random(1)
    aa_vs_kk = equity(parse_cards("As Ad"), opponents=1, iterations=30000, rng=rng,
                      opponent_hands=[parse_cards("Ks Kd")])
    assert abs(aa_vs_kk - 0.82) < 0.02
    aks_vs_qq = equity(parse_cards("As Ks"), opponents=1, iterations=30000, rng=rng,
                       opponent_hands=[parse_cards("Qh Qd")])
    assert abs(aks_vs_qq - 0.46) < 0.02
    assert equity(parse_cards("Ah Kh"), parse_cards("Qh 2h 9h 3c 4d"), opponents=2, iterations=2000, rng=rng) > 0.9
