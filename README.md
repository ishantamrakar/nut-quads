# nut-quads

A hobbyist project to see whether an AI agent can model a poker player's behavior and win most of the hands it plays. It currently contains a Texas Hold'em engine (Python), a browser UI to play against bots (React), and tests.

## Layout

- `src/` — game engine: `elements.py` (cards, deck), `fast_eval.py` (hand evaluator), `equity.py`, `ev.py` (pot odds / EV math), `training.py` (drill generator and grading), `game.py` (step-based `GameEngine`, side pots, simple heuristic bots), `main.py` (terminal game)
- `server/app.py` — small Flask API exposing one in-memory game
- `web/` — Vite + React UI
- `tests/` — pytest suite (hand evaluator, engine rules, API)

## Run the browser game

```bash
npm run setup   # one time: installs npm + pip dependencies
npm run dev     # starts the API (port 5001) and the UI (http://localhost:5173)
```

## Training drills

From the menu, **Training drills** teaches poker math step by step. Each question asks for your guess first, then reveals the exact answer and why.

1. **How strong is my hand?** Two hands face up; guess your chance to win.
2. **Counting outs:** count the cards that complete a draw (flush draw, open-ended and inside straight draws, overcards, set draws).
3. **What does a call cost?** Work out the break-even percentage from the pot and bet, then call or fold against a known hand.

Progress is stored in your browser.

## Run in the terminal

```bash
python3 -m src.main
```

## Tests

```bash
npm test        # or: python3 -m pytest -q
```

## Roadmap

The goal is a poker trainer: bots with realistic, varied play, and feedback on your decisions measured in EV. Supervised learning on hand histories was dropped as a main path.

1. **Fast evaluator + equity calculator** (done): `src/fast_eval.py` (replaced the original slow `HandEvaluator`; about 20x faster) and `src/equity.py` (Monte Carlo equity).
2. **EV-based feedback on simple spots** (training levels 1-3 and in-game feedback done; next: ranges, push/fold, more levels): pot odds, EV of a call, minimum defense frequency, SPR, bluff-to-value ratios, blockers. Then push/fold, where Nash charts are exactly solvable and can be checked.
3. **Archetype bots:** nit, TAG, LAG, calling station and maniac, each defined by stats such as VPIP, PFR and aggression frequency.
4. **CFR:** Kuhn poker, then Leduc, then abstracted hold'em (CFR+, MCCFR, Deep CFR). Feedback should handle mixed strategies ("both are fine", "frequency mistake") and compare GTO with exploitative play against the archetypes.
5. **Reference tools:** OpenSpiel (CFR and poker games) and RLCard before writing things from scratch.
