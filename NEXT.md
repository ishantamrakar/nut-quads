# NEXT: where we are and where we're going

Handoff notes for the next session. Read this first, then `README.md`.

## The goal

nut-quads is a **poker trainer**: it teaches a complete beginner to build poker intuition step by step, with bots that play realistically and feedback on decisions measured in EV (expected chips won or lost).

Decisions already made (don't relitigate):
- **Supervised learning on hand histories is dropped.** The Premier League pivot from the Gemini era is dead too. `GEMINI.md` describes that old direction and is stale; delete it or rewrite it.
- **Teach with drills, not only free play.** The user found the in-game EV feedback hard to follow, so the main teaching path is the Training mode: one concept per level, **guess first, then reveal** the exact answer and a one-line plain-English reason. Scenarios must be realistic with exactly known answers (not fake situations).
- **Plain language, no jargon without a definition.** The user is treated as a complete beginner.
- Planned order after the basics: range-aware feedback, push/fold, archetype bots, then CFR (Kuhn, Leduc, abstracted hold'em). Look at OpenSpiel and RLCard before writing CFR from scratch.

## Where we are (everything below is committed; check `git log origin/main..` to see what is not pushed yet)

Run it: `npm run setup` once, then `npm run dev` (API on :5001, UI on http://localhost:5173). Tests: `npm test` (39 tests, about 10 s). The Flask server has no auto-reload: **restart `npm run dev` after any Python change.**

**Engine (`src/game.py`)**: step-based `GameEngine` (no blocking input). Legal actions, `apply_action`, bots via `decide_bot_action` and `play_bots`, side pots, all-ins, short all-ins that don't re-open raising, heads-up blinds, busted players skipped, odd chips in split pots. `get_public_state(viewer)` is what the UI consumes. Bots are simple heuristics (hand strength plus pot odds plus randomness).

**Evaluation and math**
- `src/fast_eval.py`: 5-7 card evaluator (about 450k evals/s). Cards are ints `rank*4+suit`. The old `HandEvaluator` is deleted.
- `src/equity.py`: Monte Carlo equity vs random hands or known hands.
- `src/ev.py`: pot odds, EV of a call, MDF, SPR, bluff ratios, break-even fold rate, `grade_decision`. Note: `min_defense_frequency`, `bluff_fraction`, `bluff_to_value_ratio` and `ev_pure_bluff` are implemented and tested but **not used anywhere in the UI yet**.

**In-game feedback**: each human fold/call is graded (EV of call vs fold, using equity against random hands). Raises show the bluff break-even fold rate. Checks are info only. The panel shows one plain sentence plus a "Why?" toggle, and a running "chips given up" total.

**Training mode (`src/training.py`, `web/src/Train.jsx`)**: three levels, played on a small poker table (opponent top, board middle, you bottom).
1. *How strong is my hand?* hand vs hand, guess the win %. Flop/turn exact, pre-flop Monte Carlo (20k samples, about +/-0.4 pts).
2. *Counting outs*: flush, open-ended, gutshot, overcards, set draws. Each scenario's out count is verified by enumeration.
3. *What does a call cost?* break-even % then call/fold against a known hand.

**UI**: setup screen with a customizable player name (shared with training), game table, collapsible history log, folded hand stays visible greyed out, Training menu with per-level progress (stored in browser localStorage).

## Known limitations and sharp edges

- **Equity is against random hands.** When a bot raises, its real range is stronger, so in-game feedback can call a bad call "good". This is the biggest correctness gap and the reason for the range work below.
- Call EV assumes a check-down (no future betting or implied odds). Raises and checks are not graded.
- Training scenarios live in an in-memory dict on the server. **If the server restarts mid-question, answering gives "Unknown or already answered scenario"**; the UI shows the error but has no "reload question" button.
- Training progress is only in localStorage (no accounts); levels are not gated.
- One in-memory game on the server, no auth, dev server only.
- API tests take about 9 s because every human action in `test_api.py` runs 3000 equity samples (`engine.feedback_iterations`). Lower it in tests to speed up.
- `web/src/App.css` still contains a few unused old `.scenario`/`.hand-*` rules from before the table layout.

## Suggested next steps (in order)

1. **Delete or rewrite `GEMINI.md`** (stale), and push if the commits aren't on GitHub yet.
2. **Ranges, then Level 4 "hidden hand".**
   - Add a range representation (hand combos with weights, plus named categories like "sets, two pair and draws") in a new `src/ranges.py`, and `equity vs range` (enumerate combos or sample from the range).
   - Level 4: the opponent's hand is hidden; you are told what kinds of hands they bet with; guess your equity, then decide call or fold. This fixes the random-hands weakness.
   - Then feed ranges into the in-game feedback so it grades against a plausible range, not random hands.
3. **Level 5: bluffing math** using the existing `ev.py` functions: how often must they fold, MDF, bluff-to-value ratio. Add a UI.
4. **Push/fold module**: short-stack all-in-or-fold with Nash charts that are exactly solvable and checkable. Good first "verifiable GTO" feature.
5. **Archetype bots** (nit, TAG, LAG, calling station, maniac) defined by VPIP/PFR/aggression, replacing `decide_bot_action`. These are also the natural opponents for teaching exploitation.
6. **CFR** on Kuhn, then Leduc, then abstracted hold'em. Feedback must handle mixed strategies ("both are fine" vs "frequency mistake") and show GTO vs exploitative play.
7. Smaller polish: level gating or spaced repetition, a "reload question" button, grade raises once there's an opponent model.

## Practical notes

- The user wants plain explanations and tests; they asked for commits and pushes explicitly each time (the Training work and this file were committed but not pushed; check `git log origin/main..`).
- Verify UI changes in the browser (Chrome tools); the dev servers must be running.
