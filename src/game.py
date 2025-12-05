import random
from src.elements import Card, Deck, Hand
from src.hand_evaluator import HandEvaluator
from itertools import combinations

class Player:
    def __init__(self, name, chips=0, is_human=False):
        self.name = name
        self.hand = Hand()
        self.chips = chips
        self.is_human = is_human
        self.is_dealer = False
        self.is_big_blind = False
        self.is_small_blind = False
        self.has_acted_this_round = False
        self.last_action = None # 'fold', 'check', 'call', 'bet', 'raise'
        self.current_bet_in_round = 0 # How much this player has put in the pot this betting round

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
    """
    Placeholder for the main game state.
    Will include information about players, pot, community cards, current bet, etc.
    """
    def __init__(self):
        self.players = []
        self.community_cards = Hand()
        self.pot = 0
        self.current_bet = 0
        self.active_player_index = 0
        self.dealer_position = 0
        self.small_blind_position = 0
        self.big_blind_position = 0
        self.round_name = "Pre-Flop" # e.g., Pre-Flop, Flop, Turn, River, Showdown
        self.min_raise = 0 # Minimum amount to raise

    def add_player(self, player):
        self.players.append(player)

    def reset_round(self):
        self.community_cards = Hand()
        self.pot = 0
        self.current_bet = 0
        self.min_raise = 0
        for player in self.players:
            player.clear_hand()
            player.has_acted_this_round = False
            player.last_action = None
            player.current_bet_in_round = 0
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

class GameEngine:
    def __init__(self, players, small_blind_amount, big_blind_amount):
        self.deck = Deck()
        self.game_state = GameState()
        self.game_state.players = players
        self.small_blind_amount = small_blind_amount
        self.big_blind_amount = big_blind_amount

    def _rotate_positions(self):
        """Rotates dealer, small blind, big blind positions."""
        num_players = len(self.game_state.players)
        self.game_state.dealer_position = (self.game_state.dealer_position + 1) % num_players
        self.game_state.small_blind_position = (self.game_state.dealer_position + 1) % num_players
        self.game_state.big_blind_position = (self.game_state.dealer_position + 2) % num_players if num_players > 2 else \
                                             (self.game_state.dealer_position + 1) % num_players # Heads-up
        
        for i, player in enumerate(self.game_state.players):
            player.is_dealer = (i == self.game_state.dealer_position)
            player.is_small_blind = (i == self.game_state.small_blind_position)
            player.is_big_blind = (i == self.game_state.big_blind_position)
            if player.is_small_blind:
                self.game_state.active_player_index = (i + 1) % num_players # Player after small blind acts first pre-flop
            

    def start_new_round(self):
        self.game_state.reset_round()
        self.deck = Deck() # New shuffled deck for each round
        self._rotate_positions()
        self._post_blinds()
        self._deal_hole_cards()
        self.game_state.round_name = "Pre-Flop"
        self.game_state.current_bet = self.big_blind_amount
        self.game_state.min_raise = self.big_blind_amount

    def _post_blinds(self):
        small_blind_player = self.game_state.players[self.game_state.small_blind_position]
        big_blind_player = self.game_state.players[self.game_state.big_blind_position]

        small_blind_player.remove_chips(self.small_blind_amount)
        small_blind_player.current_bet_in_round += self.small_blind_amount
        self.game_state.pot += self.small_blind_amount
        small_blind_player.last_action = "bet" # Blinds are forced bets

        big_blind_player.remove_chips(self.big_blind_amount)
        big_blind_player.current_bet_in_round += self.big_blind_amount
        self.game_state.pot += self.big_blind_amount
        big_blind_player.last_action = "bet" # Blinds are forced bets
        
        print(f"💰 {small_blind_player.name} posts Small Blind: {self.small_blind_amount} chips.")
        print(f"💰 {big_blind_player.name} posts Big Blind: {self.big_blind_amount} chips.")

    def _deal_hole_cards(self):
        for _ in range(2): # Deal 2 cards to each player
            for player in self.game_state.players:
                player.receive_card(self.deck.deal_card())
        print("🃏 Hole cards dealt to all players.")

    def _deal_community_cards(self, num_cards):
        for _ in range(num_cards):
            self.game_state.community_cards.add_card(self.deck.deal_card())

    def _reset_player_actions_for_new_betting_round(self):
        for player in self.game_state.players:
            player.has_acted_this_round = False
            player.current_bet_in_round = 0
        self.game_state.current_bet = 0
        self.game_state.min_raise = 0 # Reset for new round, will be set by first bet/raise

    def _get_players_in_hand(self):
        return [p for p in self.game_state.players if p.last_action != 'fold']

    def _all_bets_equal(self):
        """Checks if all active players have matched the current bet or are all-in/folded."""
        players_in_hand = self._get_players_in_hand()
        if not players_in_hand:
            return True # No players left

        # Filter out players who are all-in or folded and exclude them from bet checking
        players_still_to_act = [p for p in players_in_hand if p.chips > 0 and p.last_action != 'fold']

        if not players_still_to_act:
            return True # All remaining players are all-in or folded.

        # The highest bet made by any player still in the hand
        max_bet_in_round = max(p.current_bet_in_round for p in players_still_to_act)

        # Check if all players still to act have matched the max bet or are all-in
        for p in players_still_to_act:
            if p.current_bet_in_round < max_bet_in_round and p.chips > 0:
                return False
        return True


    def _all_players_acted(self):
        """Checks if all players who are not folded have acted this betting round and bets are equal."""
        players_in_hand = self._get_players_in_hand()
        # All players must have acted, and all active players must have matched the highest bet
        # Or everyone but one player has folded
        return all(p.has_acted_this_round for p in players_in_hand) and self._all_bets_equal()
            
    def play_betting_round(self):
        print(f"\n--- {self.game_state.round_name} Betting Round ---")
        self._reset_player_actions_for_new_betting_round()
        
        # Set initial active player for the round.
        # Pre-flop, action starts after BB. Post-flop, action starts from SB (or first active player after SB)
        if self.game_state.round_name == "Pre-Flop":
            self.game_state.active_player_index = (self.game_state.big_blind_position + 1) % len(self.game_state.players)
        else:
            self.game_state.active_player_index = self.game_state.small_blind_position
            # Find the first active player from the small blind position clockwise
            initial_player_index = self.game_state.active_player_index
            while self.game_state.players[self.game_state.active_player_index].last_action == 'fold':
                self.game_state.active_player_index = (self.game_state.active_player_index + 1) % len(self.game_state.players)
                if self.game_state.active_player_index == initial_player_index:
                    # Only one player left in hand, betting round over
                    return

        num_players = len(self.game_state.players)
        
        # Loop until betting round is complete
        while True:
            current_player = self.game_state.get_active_player()

            # Skip folded or all-in players
            if current_player.last_action == 'fold' or current_player.chips == 0:
                self.game_state.active_player_index = (self.game_state.active_player_index + 1) % num_players
                continue

            print(f"\n---  turno di {current_player.name} ({current_player.chips} chips) --- Pot: {self.game_state.pot} 💰 ---")
            
            if current_player.is_human:
                # --- Human Player Input ---
                while True:
                    action = input(f"Your turn. Your hand: {current_player.hand}. Actions: {possible_actions}: ").lower()
                    if action in possible_actions:
                        if action == 'fold':
                            self._handle_fold(current_player)
                            break
                        elif action == 'check':
                            self._handle_check(current_player)
                            break
                        elif action == 'call':
                            self._handle_call(current_player)
                            break
                        elif action == 'bet':
                            while True:
                                try:
                                    amount_str = input(f"Enter bet amount (min: {self.big_blind_amount}): ")
                                    amount = int(amount_str)
                                    if amount >= self.big_blind_amount and amount <= current_player.chips:
                                        self._handle_bet(current_player, amount)
                                        break
                                    else:
                                        print(f"Invalid bet amount. Must be between {self.big_blind_amount} and {current_player.chips}.")
                                except ValueError:
                                    print("Invalid number. Please enter an integer.")
                            break
                        elif action == 'raise':
                            while True:
                                try:
                                    amount_str = input(f"Enter total raise amount (min valid raise to: {self.game_state.current_bet + self.game_state.min_raise}): ")
                                    amount = int(amount_str)
                                    if amount >= (self.game_state.current_bet + self.game_state.min_raise) and amount <= current_player.chips:
                                        self._handle_raise(current_player, amount)
                                        break
                                    else:
                                        print(f"Invalid raise amount. Must be at least {self.game_state.current_bet + self.game_state.min_raise} and no more than your chips ({current_player.chips}).")
                                except ValueError:
                                    print("Invalid number. Please enter an integer.")
                            break
                    else:
                        print(f"Invalid action. Please choose one of: {possible_actions}")
            else:
                # --- AI Player Logic ---
                possible_actions = self._get_possible_actions(current_player)
                print(f"Possible actions: {possible_actions}")
                # For now, let's make players check/call/fold/bet/raise based on simple logic
                action_made = False
                # Prioritize call/raise if there's an active bet to match
                bet_to_match = self.game_state.current_bet - current_player.current_bet_in_round

                if 'raise' in possible_actions and current_player.chips > (bet_to_match + self.game_state.min_raise) and random.random() < 0.1: # 10% chance to raise
                    raise_amount = self.game_state.current_bet + self.game_state.min_raise + (random.randint(1, 5) * self.big_blind_amount)
                    if current_player.chips > raise_amount:
                        self._handle_raise(current_player, raise_amount)
                        action_made = True
                elif 'call' in possible_actions and bet_to_match > 0 and current_player.chips >= bet_to_match:
                    self._handle_call(current_player)
                    action_made = True
                elif 'bet' in possible_actions and self.game_state.current_bet == 0 and random.random() < 0.3: # 30% chance to bet if no bet
                    self._handle_bet(current_player, self.big_blind_amount) # Bet the big blind amount
                    action_made = True
                elif 'check' in possible_actions:
                    self._handle_check(current_player)
                    action_made = True
                elif 'fold' in possible_actions and not action_made: # If no other action possible/desirable
                    self._handle_fold(current_player)
                    action_made = True
            # --- End simple AI ---

            # Confirmation message after action
            if current_player.last_action == 'fold':
                print(f"➖ {current_player.name} folds. Pot: {self.game_state.pot} 💰")
            elif current_player.last_action == 'check':
                print(f"✅ {current_player.name} checks. Pot: {self.game_state.pot} 💰")
            elif current_player.last_action == 'call':
                # Re-calculate bet_to_match for accurate display if it changed
                bet_to_match_display = self.game_state.current_bet - (current_player.current_bet_in_round - (self.game_state.current_bet - current_player.current_bet_in_round))
                print(f"👍 {current_player.name} calls {bet_to_match_display} chips. Pot: {self.game_state.pot} 💰")
            elif current_player.last_action == 'bet':
                print(f"⬆️ {current_player.name} bets {current_player.current_bet_in_round} chips. Pot: {self.game_state.pot} 💰")
            elif current_player.last_action == 'raise':
                print(f"⤴️ {current_player.name} raises to {self.game_state.current_bet} chips. Pot: {self.game_state.pot} 💰")
            
            current_player.has_acted_this_round = True

            # Check if betting round is over
            players_in_hand = self._get_players_in_hand()
            if len(players_in_hand) <= 1:
                print("Betting round ended: only one player left or no active players.")
                return

            all_acted_and_matched = True
            max_player_bet = 0
            for p in players_in_hand:
                if p.chips > 0 and p.last_action != 'fold': # Players who can still act
                    if not p.has_acted_this_round:
                        all_acted_and_matched = False
                    if p.current_bet_in_round > max_player_bet:
                        max_player_bet = p.current_bet_in_round

            if all_acted_and_matched and self._all_bets_equal():
                # One edge case: If a player raised, all players *after* them must also have acted.
                # And everyone has to match the highest bet
                if self.game_state.current_bet == 0 and all(p.last_action == 'check' for p in players_in_hand):
                     print("Betting round ended: all players checked.")
                     return
                elif self.game_state.current_bet > 0 and self._all_bets_equal():
                    print("Betting round ended: all players called or folded to the highest bet.")
                    return

            self.game_state.active_player_index = (self.game_state.active_player_index + 1) % num_players
            
            # Additional check to prevent infinite loop if somehow all_acted_and_matched doesn't work out
            # Or if everyone calls/folds to an initial bet
            if all(p.has_acted_this_round or p.last_action == 'fold' for p in players_in_hand):
                if self._all_bets_equal() :
                    # Check if players that called/folded were forced to by the first bet
                    # If this is not the pre-flop round, then all players can check
                    if self.game_state.current_bet == 0 and all(p.last_action == 'check' for p in players_in_hand):
                        return # All checked
                    elif self.game_state.current_bet > 0:
                        # Everyone called or folded to the current bet
                        return

            # Special case for pre-flop when BB has not acted again after others call
            if self.game_state.round_name == "Pre-Flop" and \
               current_player.is_big_blind and \
               current_player.current_bet_in_round == self.big_blind_amount and \
               current_player.has_acted_this_round:
                # Big Blind has option to check or raise if no raises have happened after them
                # If everyone has called the BB, and it's BB's turn again, they can check or raise
                if all(p.current_bet_in_round == self.big_blind_amount or p.last_action == 'fold' for p in players_in_hand):
                    # If BB acts and everyone else called their bet (or folded), then betting round is over.
                    # Unless BB decided to raise.
                    if current_player.last_action != 'raise':
                        # Betting round ends if BB checks or calls, and no other player raised.
                        print("Pre-Flop betting round ended: Big Blind check/called and no further raises.")
                        return


    def _get_possible_actions(self, player):
        actions = []
        # If current_bet is 0, player can check or bet
        if self.game_state.current_bet == player.current_bet_in_round:
            actions.append('check')
            if player.chips > 0: # Can't bet if no chips
                actions.append('bet')
        # If current_bet is > 0, player can call, raise, or fold
        else:
            bet_to_match = self.game_state.current_bet - player.current_bet_in_round
            if player.chips >= bet_to_match:
                actions.append('call')
            
            # Can raise if chips > bet_to_match + min_raise (or big blind if first bet)
            min_raise_amount = max(self.game_state.min_raise, self.big_blind_amount)
            if player.chips > bet_to_match + min_raise_amount:
                actions.append('raise')
            
            actions.append('fold')
        return actions

    def _handle_fold(self, player):
        player.last_action = 'fold'
        player.has_acted_this_round = True
        print(f"{player.name} folds.")

    def _handle_check(self, player):
        player.last_action = 'check'
        player.has_acted_this_round = True
        print(f"{player.name} checks.")

    def _handle_call(self, player):
        bet_to_match = self.game_state.current_bet - player.current_bet_in_round
        if player.chips < bet_to_match: # All-in call
            actual_call = player.chips
        else:
            actual_call = bet_to_match

        player.remove_chips(actual_call)
        player.current_bet_in_round += actual_call
        self.game_state.pot += actual_call
        player.last_action = 'call'
        player.has_acted_this_round = True
        print(f"{player.name} calls {actual_call}.")

    def _handle_bet(self, player, amount):
        if amount <= 0:
            raise ValueError("Bet amount must be positive.")
        if player.chips < amount:
            raise ValueError("Player does not have enough chips to bet this amount.")

        player.remove_chips(amount)
        player.current_bet_in_round += amount
        self.game_state.pot += amount
        
        # Update current_bet only if it's the first bet or a raise
        if amount + player.current_bet_in_round > self.game_state.current_bet:
            self.game_state.min_raise = amount # The size of the bet is the new min_raise
            self.game_state.current_bet = player.current_bet_in_round # The total amount put in by player
            
        player.last_action = 'bet'
        player.has_acted_this_round = True
        print(f"{player.name} bets {amount}.")


    def _handle_raise(self, player, total_bet_amount):
        # total_bet_amount is the amount player wants their total contribution this round to be
        # (i.e., new_bet_amount = total_bet_amount - player.current_bet_in_round)
        if total_bet_amount <= self.game_state.current_bet:
            raise ValueError("Raise amount must be greater than current bet.")
        
        raise_amount = total_bet_amount - player.current_bet_in_round

        # Check if raise is valid (at least min_raise over current bet)
        min_valid_raise = self.game_state.current_bet + self.game_state.min_raise
        if total_bet_amount < min_valid_raise:
            raise ValueError(f"Raise must be at least {self.game_state.min_raise} over current bet ({min_valid_raise})")

        if player.chips < raise_amount:
            raise ValueError("Player does not have enough chips to raise this amount.")

        player.remove_chips(raise_amount)
        player.current_bet_in_round += raise_amount
        self.game_state.pot += raise_amount

        # Update min_raise for subsequent raises
        self.game_state.min_raise = total_bet_amount - self.game_state.current_bet
        self.game_state.current_bet = total_bet_amount

        player.last_action = 'raise'
        player.has_acted_this_round = True
        print(f"{player.name} raises to {total_bet_amount}.")


    def progress_to_next_round(self):
        # Check if only one player remains in hand, if so, that player wins
        players_in_hand = self._get_players_in_hand()
        if len(players_in_hand) == 1:
            winner = players_in_hand[0]
            winner.add_chips(self.game_state.pot)
            print(f"\n{winner.name} wins {self.game_state.pot} chips due to others folding! 🎉")
            return "round_over"

        if self.game_state.round_name == "Pre-Flop":
            self._deal_community_cards(3) # Flop
            self.game_state.round_name = "Flop"
            print(f"\n--- 🔥 FLOP ({self.game_state.community_cards}) 🔥 ---")
        elif self.game_state.round_name == "Flop":
            self._deal_community_cards(1) # Turn
            self.game_state.round_name = "Turn"
            print(f"\n--- 🌊 TURN ({self.game_state.community_cards}) 🌊 ---")
        elif self.game_state.round_name == "Turn":
            self._deal_community_cards(1) # River
            self.game_state.round_name = "River"
            print(f"\n--- 💧 RIVER ({self.game_state.community_cards}) 💧 ---")
        elif self.game_state.round_name == "River":
            self.game_state.round_name = "Showdown"
            print(f"\n--- 🏆 SHOWDOWN! 🏆 ---")
            self._determine_winner_and_payout()
            return "round_over"
        
        return "betting_round" # Continue with a new betting round

    def _determine_winner_and_payout(self):
        # Identify players still in the hand
        players_in_hand = [p for p in self.game_state.players if p.last_action != 'fold']

        if not players_in_hand:
            print("No players left in hand at showdown. Pot was already awarded or no active players.")
            return

        # Evaluate hands for all players still in the hand
        evaluated_hands = []
        for player in players_in_hand:
            # Need to combine player's hole cards and community cards
            # The HandEvaluator expects hole_cards and community_cards separately
            best_hand_rank, best_five_cards_combo = HandEvaluator.evaluate_hand(player.hand.cards, self.game_state.community_cards.cards)
            evaluated_hands.append((player, best_hand_rank, best_five_cards_combo))
        
        # Sort by hand rank to find the winner(s)
        # The hand_rank tuple is designed for direct comparison
        evaluated_hands.sort(key=lambda x: x[1], reverse=True)

        winning_hand_rank = evaluated_hands[0][1]
        winning_combo_display = evaluated_hands[0][2]
        winners = [evaluated_hands[0][0]] # Start with the first player

        # Check for ties
        for i in range(1, len(evaluated_hands)):
            if evaluated_hands[i][1] == winning_hand_rank:
                winners.append(evaluated_hands[i][0])
            else:
                break # No more ties

        print("\n--- Payout ---")
        if len(winners) == 1:
            winner = winners[0]
            winner.add_chips(self.game_state.pot)
            print(f"🎉 {winner.name} wins {self.game_state.pot} chips with a {HandEvaluator.HAND_RANKINGS[winning_hand_rank[0]]} of {winning_combo_display}! 🎉")
        else:
            # Split pot
            split_amount = self.game_state.pot // len(winners)
            winner_names = ", ".join([w.name for w in winners])
            print(f"🤝 Pot of {self.game_state.pot} is split among {winner_names} with a {HandEvaluator.HAND_RANKINGS[winning_hand_rank[0]]} of {winning_combo_display}! 🤝")
            for winner in winners:
                winner.add_chips(split_amount)


# Example Usage (for testing)
if __name__ == "__main__":
    player1 = Player("Alice", 1000)
    player2 = Player("Bob", 1000)
    player3 = Player("Charlie", 1000)
    players = [player1, player2, player3]

    game_engine = GameEngine(players, small_blind_amount=5, big_blind_amount=10)

    for i in range(2): # Play 2 rounds for demonstration
        print(f"\n======== Starting Round {i+1} ========")
        game_engine.start_new_round()
        print(game_engine.game_state)

        round_status = "betting_round"
        while round_status == "betting_round":
            game_engine.play_betting_round()
            round_status = game_engine.progress_to_next_round()
        
        # After a round is over, reset player hands for next round
        for p in players:
            p.clear_hand()