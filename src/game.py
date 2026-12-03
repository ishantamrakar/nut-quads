import random
from src.elements import Card, Deck, Hand
from src.ev import grade_decision
from src.equity import equity as estimate_equity
from src.fast_eval import best_five, card_to_int, category, category_name, evaluate, int_to_card

STREETS = ["Pre-Flop", "Flop", "Turn", "River"]


class Player:
    def __init__(self, name, chips=0, is_human=False):
        self.name = name
        self.hand = Hand()
        self.chips = chips
        self.is_human = is_human
        self.is_dealer = False
        self.is_big_blind = False
        self.is_small_blind = False
        self.reset_for_hand()

    def reset_for_hand(self):
        """Clears all per-hand state."""
        self.hand = Hand()
        self.folded = False
        self.all_in = False
        self.sitting_out = False        # busted: not dealt into this hand
        self.has_acted_this_round = False
        self.raise_locked = False       # a short all-in did not re-open the betting for this player
        self.last_action = None         # display only: 'fold', 'check', 'call', 'bet', 'raise'
        self.current_bet_in_round = 0   # chips put in during the current betting round
        self.total_bet_in_hand = 0      # chips put in during the whole hand (used for side pots)

    def add_chips(self, amount):
        self.chips += amount

    def remove_chips(self, amount):
        if self.chips < amount:
            raise ValueError("Not enough chips.")
        self.chips -= amount

    def receive_card(self, card):
        self.hand.add_card(card)

    def clear_hand(self):
        self.hand = Hand()

    def __str__(self):
        return f"Player(name='{self.name}', chips={self.chips}, human={self.is_human}, hand={self.hand})"

    def __repr__(self):
        return self.__str__()


class GameState:
    def __init__(self):
        self.players = []
        self.community_cards = Hand()
        self.pot = 0
        self.current_bet = 0
        self.active_player_index = 0
        self.dealer_position = 0
        self.small_blind_position = 0
        self.big_blind_position = 0
        self.round_name = "Pre-Flop"  # Pre-Flop, Flop, Turn, River, Showdown
        self.min_raise = 0            # size of the last raise increment (minimum next raise)

    def add_player(self, player):
        self.players.append(player)

    def reset_round(self):
        self.community_cards = Hand()
        self.pot = 0
        self.current_bet = 0
        self.min_raise = 0
        for player in self.players:
            player.reset_for_hand()
        self.round_name = "Pre-Flop"

    def get_active_player(self):
        return self.players[self.active_player_index]

    def __str__(self):
        return (
            f"--- Game State ---\n"
            f"Pot: {self.pot}\n"
            f"Community Cards: {self.community_cards}\n"
            f"Current Bet: {self.current_bet}\n"
            f"Min Raise: {self.min_raise}\n"
            f"Round: {self.round_name}\n"
            f"Players: {[str(p) for p in self.players]}"
        )

    def __repr__(self):
        return self.__str__()


SUIT_SYMBOLS = {"clubs": "♣", "diamonds": "♦", "hearts": "♥", "spades": "♠"}


def plain_cards(hand):
    """Cards as plain text (e.g. 'A♠ 10♥'): reads well in UIs, unlike the emoji suits."""
    return " ".join(f"{'10' if c.rank == 'T' else c.rank}{SUIT_SYMBOLS[c.suit]}" for c in hand.cards)


def card_to_dict(card):
    return {"rank": card.rank, "suit": card.suit}


class GameEngine:
    """
    Step-based Texas Hold'em engine (no blocking input).

    Typical use:
        engine.start_new_round()
        while not engine.hand_over:
            player = engine.game_state.get_active_player()
            action, amount = ...   # human input or engine.decide_bot_action(player)
            engine.apply_action(player, action, amount)

    Bet/raise amounts are always "raise to" totals for the current betting round.
    """

    def __init__(self, players, small_blind_amount, big_blind_amount):
        self.deck = Deck()
        self.game_state = GameState()
        self.game_state.players = players
        self.game_state.dealer_position = len(players) - 1  # first rotation makes seat 0 the dealer
        self.small_blind_amount = small_blind_amount
        self.big_blind_amount = big_blind_amount
        self.hand_number = 0
        self.hand_over = True
        self.result = None
        self.log = []
        self._log_cursor = 0
        self.last_feedback = None      # EV grade of the human's most recent decision
        self.feedback_history = []     # every graded human decision this game
        self.feedback_iterations = 3000

    # ------------------------------------------------------------------ logging
    def _log(self, message):
        self.log.append(message)

    def drain_log(self):
        """Returns log lines added since the last call."""
        lines = self.log[self._log_cursor:]
        self._log_cursor = len(self.log)
        return lines

    # ------------------------------------------------------------------ helpers
    def _seat_after(self, start, predicate):
        players = self.game_state.players
        n = len(players)
        for k in range(1, n + 1):
            i = (start + k) % n
            if predicate(players[i]):
                return i
        return None

    @staticmethod
    def _can_act(player):
        return not player.folded and not player.all_in

    def _get_players_in_hand(self):
        return [p for p in self.game_state.players if not p.folded]

    def _commit(self, player, amount):
        """Moves chips from a player into the pot. Marks the player all-in if they empty their stack."""
        amount = min(amount, player.chips)
        player.remove_chips(amount)
        player.current_bet_in_round += amount
        player.total_bet_in_hand += amount
        self.game_state.pot += amount
        if player.chips == 0:
            player.all_in = True
        return amount

    # ------------------------------------------------------------------ hand setup
    def _rotate_positions(self):
        gs = self.game_state
        in_play = lambda p: not p.sitting_out
        gs.dealer_position = self._seat_after(gs.dealer_position, in_play)
        num_in_play = sum(1 for p in gs.players if in_play(p))
        if num_in_play == 2:
            # Heads-up: the dealer posts the small blind and acts first pre-flop.
            gs.small_blind_position = gs.dealer_position
            gs.big_blind_position = self._seat_after(gs.dealer_position, in_play)
        else:
            gs.small_blind_position = self._seat_after(gs.dealer_position, in_play)
            gs.big_blind_position = self._seat_after(gs.small_blind_position, in_play)
        for i, player in enumerate(gs.players):
            player.is_dealer = (i == gs.dealer_position)
            player.is_small_blind = (i == gs.small_blind_position)
            player.is_big_blind = (i == gs.big_blind_position)

    def start_new_round(self):
        gs = self.game_state
        if sum(1 for p in gs.players if p.chips > 0) < 2:
            raise ValueError("Need at least two players with chips to start a hand.")
        gs.reset_round()
        for p in gs.players:
            p.sitting_out = p.chips == 0
            p.folded = p.sitting_out
        self.hand_number += 1
        self.hand_over = False
        self.result = None
        self.deck = Deck()
        self._rotate_positions()
        self._log(f"=== Hand #{self.hand_number} ===")
        dealer = gs.players[gs.dealer_position]
        self._log(f"{dealer.name} {'are' if dealer.name == 'You' else 'is'} the dealer.")
        self._post_blinds()
        self._deal_hole_cards()
        gs.round_name = "Pre-Flop"
        # Even if the big blind is short-stacked, everyone else still has to match a full big blind.
        gs.current_bet = max(self.big_blind_amount, max(p.current_bet_in_round for p in gs.players))
        gs.min_raise = self.big_blind_amount
        first = self._seat_after(gs.big_blind_position, self._can_act)
        gs.active_player_index = first if first is not None else gs.big_blind_position
        if self._betting_complete():
            self._end_betting_round()

    def _post_blinds(self):
        gs = self.game_state
        sb = gs.players[gs.small_blind_position]
        bb = gs.players[gs.big_blind_position]
        paid = self._commit(sb, self.small_blind_amount)
        self._log(f"{sb.name} posts the small blind ({paid}).")
        paid = self._commit(bb, self.big_blind_amount)
        self._log(f"{bb.name} posts the big blind ({paid}).")

    def _deal_hole_cards(self):
        for _ in range(2):
            for player in self.game_state.players:
                if not player.sitting_out:
                    player.receive_card(self.deck.deal_card())

    def _deal_community_cards(self, num_cards):
        for _ in range(num_cards):
            self.game_state.community_cards.add_card(self.deck.deal_card())

    # ------------------------------------------------------------------ legal actions
    def get_legal_actions(self, player):
        """
        Returns {'actions': [...], 'toCall', 'callAmount', 'minRaiseTo', 'maxRaiseTo'}.
        'actions' contains some of: check, fold, call, bet, raise.
        minRaiseTo/maxRaiseTo are "raise to" totals for this betting round (None if not allowed).
        """
        gs = self.game_state
        legal = {"actions": [], "toCall": 0, "callAmount": 0, "minRaiseTo": None, "maxRaiseTo": None}
        if self.hand_over or player.folded or player.all_in:
            return legal

        to_call = max(0, gs.current_bet - player.current_bet_in_round)
        legal["toCall"] = to_call
        if to_call == 0:
            legal["actions"].append("check")
        else:
            legal["actions"].append("fold")
            legal["actions"].append("call")
            legal["callAmount"] = min(to_call, player.chips)

        all_in_total = player.current_bet_in_round + player.chips
        if all_in_total > gs.current_bet and not player.raise_locked:
            kind = "bet" if gs.current_bet == 0 else "raise"
            legal["actions"].append(kind)
            legal["minRaiseTo"] = min(gs.current_bet + max(gs.min_raise, 1), all_in_total)
            legal["maxRaiseTo"] = all_in_total
        return legal

    # ------------------------------------------------------------------ applying actions
    def apply_action(self, player, action, amount=None):
        if self.hand_over:
            raise ValueError("The hand is over.")
        if player is not self.game_state.get_active_player():
            raise ValueError(f"It is not {player.name}'s turn.")
        legal = self.get_legal_actions(player)
        if action not in legal["actions"]:
            raise ValueError(f"Illegal action '{action}'. Legal: {legal['actions']}")

        if player.is_human:
            self._record_feedback(player, action, amount, legal)

        if action == "fold":
            self._handle_fold(player)
        elif action == "check":
            self._handle_check(player)
        elif action == "call":
            self._handle_call(player)
        else:
            if amount is None:
                raise ValueError(f"'{action}' needs an amount.")
            amount = int(amount)
            if amount < legal["minRaiseTo"] or amount > legal["maxRaiseTo"]:
                raise ValueError(
                    f"Amount must be between {legal['minRaiseTo']} and {legal['maxRaiseTo']}."
                )
            if action == "bet":
                self._handle_bet(player, amount)
            else:
                self._handle_raise(player, amount)

        player.has_acted_this_round = True
        self._after_action()

    def _record_feedback(self, player, action, amount, legal):
        """Grades the human's decision (must run before the action changes the pot)."""
        gs = self.game_state
        opponents = len(self._get_players_in_hand()) - 1
        eq = estimate_equity(
            [card_to_int(c) for c in player.hand.cards],
            [card_to_int(c) for c in gs.community_cards.cards],
            opponents=max(1, opponents),
            iterations=self.feedback_iterations,
        )
        risk = None
        if action in ("bet", "raise") and amount is not None:
            risk = int(amount) - player.current_bet_in_round
        fb = grade_decision(
            action, eq, gs.pot, legal["toCall"], legal["callAmount"],
            self.big_blind_amount, raise_risk=risk, stack=player.chips,
        )
        fb["handNumber"] = self.hand_number
        fb["street"] = gs.round_name
        fb["opponents"] = max(1, opponents)
        self.last_feedback = fb
        self.feedback_history.append(fb)

    def _handle_fold(self, player):
        player.folded = True
        player.last_action = "fold"
        self._log(f"{player.name} folds.")

    def _handle_check(self, player):
        player.last_action = "check"
        self._log(f"{player.name} checks.")

    def _handle_call(self, player):
        paid = self._commit(player, self.game_state.current_bet - player.current_bet_in_round)
        player.last_action = "call"
        suffix = " (all-in)" if player.all_in else ""
        self._log(f"{player.name} calls {paid}{suffix}.")

    def _handle_bet(self, player, total):
        self._raise_to(player, total, "bet")

    def _handle_raise(self, player, total):
        self._raise_to(player, total, "raise")

    def _raise_to(self, player, total, label):
        gs = self.game_state
        self._commit(player, total - player.current_bet_in_round)
        increment = total - gs.current_bet
        is_full_raise = increment >= gs.min_raise
        gs.current_bet = total
        if is_full_raise:
            gs.min_raise = increment
            for p in gs.players:
                if p is not player and self._can_act(p):
                    p.has_acted_this_round = False
                    p.raise_locked = False
        else:
            # A short all-in does not re-open the betting for players who already acted.
            for p in gs.players:
                if p is not player and self._can_act(p) and p.has_acted_this_round:
                    p.raise_locked = True
        player.raise_locked = False
        player.last_action = label
        verb = "bets" if label == "bet" else "raises to"
        suffix = " (all-in)" if player.all_in else ""
        self._log(f"{player.name} {verb} {total}{suffix}.")

    # ------------------------------------------------------------------ round flow
    def _after_action(self):
        if len(self._get_players_in_hand()) == 1:
            self._award_uncontested()
            return
        if self._betting_complete():
            self._end_betting_round()
        else:
            self._advance_turn()

    def _betting_complete(self):
        gs = self.game_state
        can_act = [p for p in gs.players if self._can_act(p)]
        if not can_act:
            return True
        if all(p.has_acted_this_round and p.current_bet_in_round == gs.current_bet for p in can_act):
            return True
        # Everyone else is all-in and the lone remaining player has nothing left to call.
        if len(can_act) == 1 and can_act[0].current_bet_in_round >= gs.current_bet:
            return True
        return False

    def _needs_action(self, player):
        return self._can_act(player) and (
            not player.has_acted_this_round
            or player.current_bet_in_round < self.game_state.current_bet
        )

    def _advance_turn(self):
        gs = self.game_state
        nxt = self._seat_after(gs.active_player_index, self._needs_action)
        gs.active_player_index = nxt

    def _end_betting_round(self):
        gs = self.game_state
        while True:
            if gs.round_name == "River":
                self._showdown()
                return
            self._deal_next_street()
            if sum(1 for p in gs.players if self._can_act(p)) >= 2:
                first = self._seat_after(gs.dealer_position, self._can_act)
                gs.active_player_index = first
                return
            # Otherwise everyone left is all-in: just run the board out.

    def _deal_next_street(self):
        gs = self.game_state
        for p in gs.players:
            p.current_bet_in_round = 0
            p.has_acted_this_round = False
            p.raise_locked = False
            if not p.folded:
                p.last_action = None
        gs.current_bet = 0
        gs.min_raise = self.big_blind_amount
        idx = STREETS.index(gs.round_name) + 1
        self._deal_community_cards(3 if idx == 1 else 1)
        gs.round_name = STREETS[idx]
        self._log(f"--- {gs.round_name}: {plain_cards(gs.community_cards)} ---")

    # ------------------------------------------------------------------ payouts
    def _award_uncontested(self):
        gs = self.game_state
        winner = self._get_players_in_hand()[0]
        amount = gs.pot
        winner.add_chips(amount)
        gs.pot = 0
        gs.round_name = "Showdown"
        self.hand_over = True
        self._log(f"{winner.name} wins {amount} (everyone else folded).")
        self.result = {
            "showdown": False,
            "pots": [{"amount": amount, "winners": [winner.name], "handName": None, "bestFive": None}],
            "payouts": {winner.name: amount},
            "hands": {},
            "summary": f"{winner.name} wins {amount} — everyone else folded.",
        }

    def _build_pots(self):
        players = self.game_state.players
        contribs = {p: p.total_bet_in_hand for p in players if p.total_bet_in_hand > 0}
        pots = []
        prev = 0
        carry = 0
        for level in sorted(set(contribs.values())):
            amount = sum(min(c, level) - min(c, prev) for c in contribs.values()) + carry
            carry = 0
            eligible = [p for p in contribs if not p.folded and contribs[p] >= level]
            if not eligible:
                carry = amount
            elif pots and [id(p) for p in pots[-1]["eligible"]] == [id(p) for p in eligible]:
                pots[-1]["amount"] += amount
            else:
                pots.append({"amount": amount, "eligible": eligible})
            prev = level
        if carry and pots:
            pots[-1]["amount"] += carry
        return pots

    def _showdown(self):
        gs = self.game_state
        gs.round_name = "Showdown"
        self._log("--- Showdown ---")
        contenders = self._get_players_in_hand()
        evals = {}
        hands = {}
        for p in contenders:
            seven = [card_to_int(c) for c in p.hand.cards + gs.community_cards.cards]
            evals[p] = evaluate(seven)
            hands[p.name] = {
                "handName": category_name(evals[p]),
                "bestFive": [card_to_dict(int_to_card(n)) for n in best_five(seven)],
            }
        hand_name = category_name

        payouts = {}
        pot_results = []
        for pot in self._build_pots():
            eligible = pot["eligible"]
            if len(eligible) == 1:
                winners = eligible
                best = None
            else:
                best = max(evals[p] for p in eligible)
                winners = [p for p in eligible if evals[p] == best]
            # Odd chips go to the winners closest to the left of the dealer.
            n = len(gs.players)
            winners.sort(key=lambda p: (gs.players.index(p) - gs.dealer_position - 1) % n)
            share, remainder = divmod(pot["amount"], len(winners))
            for i, w in enumerate(winners):
                won = share + (1 if i < remainder else 0)
                w.add_chips(won)
                payouts[w.name] = payouts.get(w.name, 0) + won
            names = [w.name for w in winners]
            pot_results.append({
                "amount": pot["amount"],
                "winners": names,
                "handName": hand_name(best) if best else None,
                "bestFive": hands[names[0]]["bestFive"] if best else None,
            })
            if best:
                kind = "wins" if len(names) == 1 else "split"
                self._log(f"{' & '.join(names)} {kind} {pot['amount']} with {hand_name(best)}.")
            else:
                self._log(f"{names[0]} gets back {pot['amount']} (uncalled).")

        gs.pot = 0
        self.hand_over = True
        main = pot_results[0]
        self.result = {
            "showdown": True,
            "pots": pot_results,
            "payouts": payouts,
            "hands": hands,
            "summary": (
                f"{' & '.join(main['winners'])} win{'s' if len(main['winners']) == 1 else ''} "
                f"{main['amount']}" + (f" with {main['handName']}" if main["handName"] else "") + "."
            ),
        }

    # ------------------------------------------------------------------ bots
    def _hand_strength(self, player):
        board = self.game_state.community_cards.cards
        cards = player.hand.cards
        if not board:
            r1, r2 = sorted((Card.RANKS.index(c.rank) for c in cards), reverse=True)
            if r1 == r2:
                return 0.5 + r1 / 24
            strength = 0.05 + 0.25 * r1 / 12 + 0.15 * r2 / 12
            if cards[0].suit == cards[1].suit:
                strength += 0.05
            if r1 - r2 <= 2:
                strength += 0.04
            return strength
        score = evaluate([card_to_int(c) for c in cards + board])
        base = {0: 0.15, 1: 0.45, 2: 0.7, 3: 0.8, 4: 0.88, 5: 0.9, 6: 0.95, 7: 0.98, 8: 1.0}
        return base[category(score)]

    def decide_bot_action(self, player):
        """Simple heuristic bot. Always returns a legal (action, amount)."""
        gs = self.game_state
        legal = self.get_legal_actions(player)
        actions = legal["actions"]
        strength = self._hand_strength(player) + random.uniform(-0.1, 0.1)
        raise_kind = "bet" if "bet" in actions else "raise" if "raise" in actions else None

        def sized(fraction):
            lo, hi = legal["minRaiseTo"], legal["maxRaiseTo"]
            target = gs.current_bet + int(gs.pot * fraction)
            return max(lo, min(hi, target))

        if "check" in actions:
            if raise_kind and strength > 0.55 and random.random() < 0.6:
                return raise_kind, sized(random.choice([0.4, 0.6, 0.8]))
            if raise_kind and random.random() < 0.08:
                return raise_kind, sized(0.5)
            return "check", None

        to_call = legal["callAmount"]
        pot_odds = to_call / (gs.pot + to_call) if (gs.pot + to_call) > 0 else 0
        if raise_kind and strength > 0.8 and random.random() < 0.5:
            return raise_kind, sized(random.choice([0.6, 1.0]))
        if strength + 0.25 >= pot_odds:
            return "call", None
        return "fold", None

    def play_bots(self):
        """Plays bot turns until it's a human's turn or the hand ends."""
        while not self.hand_over:
            player = self.game_state.get_active_player()
            if player.is_human:
                break
            action, amount = self.decide_bot_action(player)
            self.apply_action(player, action, amount)

    # ------------------------------------------------------------------ public state (for UIs)
    def is_game_over(self):
        funded = [p for p in self.game_state.players if p.chips > 0]
        human_out = any(p.is_human and p.chips == 0 for p in self.game_state.players)
        return len(funded) < 2 or human_out

    def get_public_state(self, viewer=None, log_lines=80):
        gs = self.game_state
        if viewer is None:
            viewer = next((p for p in gs.players if p.is_human), None)
        reveal_all = bool(self.hand_over and self.result and self.result["showdown"])
        active = None if self.hand_over else gs.active_player_index

        players = []
        for i, p in enumerate(gs.players):
            # Your own folded hand stays visible (the UI greys it out); other players' folded hands stay hidden.
            has_cards = len(p.hand.cards) > 0 and (not p.folded or p is viewer)
            show = has_cards and (p is viewer or (reveal_all and not p.folded))
            players.append({
                "index": i,
                "name": p.name,
                "chips": p.chips,
                "isHuman": p.is_human,
                "isDealer": p.is_dealer,
                "isSmallBlind": p.is_small_blind,
                "isBigBlind": p.is_big_blind,
                "folded": p.folded and not p.sitting_out,
                "sittingOut": p.sitting_out,
                "allIn": p.all_in,
                "bet": p.current_bet_in_round,
                "totalBet": p.total_bet_in_hand,
                "lastAction": p.last_action,
                "hasCards": has_cards,
                "cards": [card_to_dict(c) for c in p.hand.cards] if show else None,
                "isActing": i == active,
            })

        human_turn = (
            not self.hand_over and viewer is not None and gs.get_active_player() is viewer
        )
        winner = None
        if self.hand_over and self.is_game_over():
            funded = [p for p in gs.players if p.chips > 0]
            winner = funded[0].name if len(funded) == 1 else None

        return {
            "handNumber": self.hand_number,
            "street": gs.round_name,
            "pot": gs.pot,
            "currentBet": gs.current_bet,
            "minRaise": gs.min_raise,
            "smallBlind": self.small_blind_amount,
            "bigBlind": self.big_blind_amount,
            "community": [card_to_dict(c) for c in gs.community_cards.cards],
            "players": players,
            "activeIndex": active,
            "handOver": self.hand_over,
            "humanTurn": human_turn,
            "legal": self.get_legal_actions(viewer) if human_turn else None,
            "result": self.result,
            "feedback": self.last_feedback,
            "evLossTotal": sum(f["evLoss"] for f in self.feedback_history),
            "gameOver": self.hand_over and self.is_game_over(),
            "gameWinner": winner,
            "log": self.log[-log_lines:],
        }


# Example usage: bots only, a few hands
if __name__ == "__main__":
    players = [Player(f"Bot {i + 1}", 1000) for i in range(4)]
    engine = GameEngine(players, small_blind_amount=5, big_blind_amount=10)
    for _ in range(3):
        engine.start_new_round()
        engine.play_bots()
        print("\n".join(engine.drain_log()))
        print([(p.name, p.chips) for p in players])
