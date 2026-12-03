"""Tiny Flask API that exposes one in-memory poker game to the browser UI."""
import re
from collections import OrderedDict

from flask import Flask, jsonify, request

from src import training
from src.game import GameEngine, Player

app = Flask(__name__)

_game = {"engine": None, "human": None}
_scenarios = OrderedDict()  # training scenario id -> private (answer) data
_MAX_SCENARIOS = 300


def _state():
    engine = _game["engine"]
    return jsonify(engine.get_public_state(_game["human"]))


def _error(message, status=400):
    return jsonify({"error": message}), status


def _int_field(data, key, default, lo, hi):
    try:
        value = int(data.get(key, default))
    except (TypeError, ValueError):
        raise ValueError(f"'{key}' must be a whole number.")
    if not lo <= value <= hi:
        raise ValueError(f"'{key}' must be between {lo} and {hi}.")
    return value


@app.post("/api/new-game")
def new_game():
    data = request.get_json(silent=True) or {}
    try:
        bots = _int_field(data, "bots", 4, 1, 8)
        chips = _int_field(data, "startingChips", 1000, 20, 1_000_000)
        small_blind = _int_field(data, "smallBlind", 5, 1, 10_000)
        big_blind = _int_field(data, "bigBlind", 10, 2, 20_000)
    except ValueError as e:
        return _error(str(e))
    if big_blind <= small_blind:
        return _error("bigBlind must be larger than smallBlind.")
    if chips < big_blind * 2:
        return _error("startingChips must be at least two big blinds.")

    name = " ".join(str(data.get("playerName") or "").split())[:20] or "You"
    if re.fullmatch(r"bot \d+", name, re.IGNORECASE):
        return _error("That name is reserved for the bots. Please pick another.")

    human = Player(name, chips, is_human=True)
    players = [human] + [Player(f"Bot {i + 1}", chips) for i in range(bots)]
    engine = GameEngine(players, small_blind_amount=small_blind, big_blind_amount=big_blind)
    _game.update(engine=engine, human=human)
    engine.start_new_round()
    engine.play_bots()
    return _state()


@app.get("/api/state")
def state():
    if _game["engine"] is None:
        return _error("No game in progress.", 404)
    return _state()


@app.post("/api/action")
def action():
    engine = _game["engine"]
    if engine is None:
        return _error("No game in progress.", 404)
    data = request.get_json(silent=True) or {}
    try:
        engine.apply_action(_game["human"], data.get("action"), data.get("amount"))
    except ValueError as e:
        return _error(str(e))
    engine.play_bots()
    return _state()


@app.post("/api/next-hand")
def next_hand():
    engine = _game["engine"]
    if engine is None:
        return _error("No game in progress.", 404)
    if not engine.hand_over:
        return _error("The current hand is not over yet.")
    if engine.is_game_over():
        return _error("The game is over. Start a new game.")
    engine.start_new_round()
    engine.play_bots()
    return _state()


@app.post("/api/train/new")
def train_new():
    data = request.get_json(silent=True) or {}
    try:
        public, private = training.new_scenario(int(data.get("level", 0)))
    except (TypeError, ValueError) as e:
        return _error(str(e))
    _scenarios[public["id"]] = private
    while len(_scenarios) > _MAX_SCENARIOS:
        _scenarios.popitem(last=False)
    return jsonify(public)


@app.post("/api/train/answer")
def train_answer():
    data = request.get_json(silent=True) or {}
    private = _scenarios.pop(data.get("id"), None)
    if private is None:
        return _error("Unknown or already answered scenario.", 404)
    try:
        return jsonify(training.grade(private, data))
    except (TypeError, ValueError) as e:
        _scenarios[private["id"]] = private  # let the player fix the answer and retry
        return _error(str(e))


if __name__ == "__main__":
    app.run(port=5001, debug=False)
