import random

from server.app import app


def test_play_full_game_through_api():
    random.seed(7)
    client = app.test_client()
    assert client.get("/api/state").status_code in (200, 404)

    r = client.post("/api/new-game", json={"bots": 3, "startingChips": 200, "smallBlind": 5, "bigBlind": 10})
    assert r.status_code == 200
    state = r.get_json()
    assert len(state["players"]) == 4

    hands = 0
    while hands < 200:
        # Bot hole cards must stay hidden until showdown.
        for p in state["players"]:
            if not p["isHuman"] and not state["handOver"]:
                assert p["cards"] is None
        if state["gameOver"]:
            break
        if state["handOver"]:
            state = client.post("/api/next-hand").get_json()
            hands += 1
            continue
        assert state["humanTurn"]
        legal = state["legal"]
        action = "call" if "call" in legal["actions"] else "check"
        state = client.post("/api/action", json={"action": action}).get_json()
    assert sum(p["chips"] for p in state["players"]) == 800


def test_rejects_illegal_actions():
    client = app.test_client()
    client.post("/api/new-game", json={"bots": 2})
    r = client.post("/api/action", json={"action": "raise", "amount": 1})
    assert r.status_code == 400 and "error" in r.get_json()
    r = client.post("/api/new-game", json={"bots": 0})
    assert r.status_code == 400
