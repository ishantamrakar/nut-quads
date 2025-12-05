from collections import Counter
from src.elements import Card

class HandEvaluator:
    # Poker hand rankings
    HAND_RANKINGS = [
        "High Card", "Pair", "Two Pair", "Trips", "Straight",
        "Flush", "Full House", "Quads", "Straight Flush", "Royal Flush"
    ]

    @staticmethod
    def evaluate_hand(hole_cards, community_cards):
        """
        Evaluates the best 5-card poker hand from 2 hole cards and 5 community cards.
        Returns a tuple: (hand_rank_index, kicker1, kicker2, ...)
        The higher the hand_rank_index, the better the hand. Kickers are used for tie-breaking.
        """
        all_cards = hole_cards + community_cards
        if len(all_cards) < 5:
            return (0, 0) # Not enough cards to form a hand

        # Generate all 5-card combinations
        from itertools import combinations
        best_hand_rank = (0, 0) # (hand_rank_index, *kickers)
        best_five_cards = []

        for combo in combinations(all_cards, 5):
            current_rank = HandEvaluator._get_hand_rank(list(combo))
            if current_rank > best_hand_rank:
                best_hand_rank = current_rank
                best_five_cards = list(combo)
        return best_hand_rank, best_five_cards

    @staticmethod
    def _get_hand_rank(five_cards):
        """
        Determines the rank of a 5-card poker hand.
        """
        ranks = sorted([Card.RANKS.index(card.rank) for card in five_cards], reverse=True)
        suits = [card.suit for card in five_cards]

        is_flush = len(set(suits)) == 1
        is_straight, high_straight_card_rank_index = HandEvaluator._check_straight(ranks)

        # Count occurrences of ranks
        rank_counts = Counter(ranks)
        counts = sorted(rank_counts.values(), reverse=True) # e.g., [4, 1] for quads
        unique_ranks_sorted = sorted(rank_counts.keys(), reverse=True) # Ranks in order of value

        if is_straight and is_flush:
            if high_straight_card_rank_index == Card.RANKS.index('A'):
                return (9, high_straight_card_rank_index) # Royal Flush
            return (8, high_straight_card_rank_index) # Straight Flush
        elif counts[0] == 4:
            quad_rank = unique_ranks_sorted[0] if rank_counts[unique_ranks_sorted[0]] == 4 else unique_ranks_sorted[1]
            kicker = [r for r in unique_ranks_sorted if r != quad_rank][0]
            return (7, quad_rank, kicker) # Quads
        elif counts[0] == 3 and counts[1] == 2:
            trips_rank = unique_ranks_sorted[0] if rank_counts[unique_ranks_sorted[0]] == 3 else unique_ranks_sorted[1]
            pair_rank = unique_ranks_sorted[0] if rank_counts[unique_ranks_sorted[0]] == 2 else unique_ranks_sorted[1]
            return (6, trips_rank, pair_rank) # Full House
        elif is_flush:
            return (5, *ranks) # Flush (highest card, then next, etc.)
        elif is_straight:
            return (4, high_straight_card_rank_index) # Straight
        elif counts[0] == 3:
            trips_rank = unique_ranks_sorted[0] if rank_counts[unique_ranks_sorted[0]] == 3 else \
                         (unique_ranks_sorted[1] if rank_counts[unique_ranks_sorted[1]] == 3 else unique_ranks_sorted[2])
            kickers = [r for r in unique_ranks_sorted if r != trips_rank]
            return (3, trips_rank, *kickers) # Trips
        elif counts[0] == 2 and counts[1] == 2:
            pair_ranks = [r for r in unique_ranks_sorted if rank_counts[r] == 2]
            kicker = [r for r in unique_ranks_sorted if rank_counts[r] == 1][0]
            return (2, pair_ranks[0], pair_ranks[1], kicker) # Two Pair (higher pair, lower pair, kicker)
        elif counts[0] == 2:
            pair_rank = [r for r in unique_ranks_sorted if rank_counts[r] == 2][0]
            kickers = [r for r in unique_ranks_sorted if r != pair_rank]
            return (1, pair_rank, *kickers) # Pair
        else:
            return (0, *ranks) # High Card

    @staticmethod
    def _check_straight(sorted_ranks_indices):
        """
        Checks if 5 sorted ranks (indices) form a straight.
        Handles Ace-low straight (A, 2, 3, 4, 5).
        Returns (is_straight, highest_card_rank_index)
        """
        unique_ranks = sorted(list(set(sorted_ranks_indices)), reverse=True)

        if len(unique_ranks) < 5:
            return False, 0

        # Check for regular straight
        for i in range(len(unique_ranks) - 4):
            if unique_ranks[i] == unique_ranks[i+1] + 1 and \
               unique_ranks[i+1] == unique_ranks[i+2] + 1 and \
               unique_ranks[i+2] == unique_ranks[i+3] + 1 and \
               unique_ranks[i+3] == unique_ranks[i+4] + 1:
                return True, unique_ranks[i]

        # Check for Ace-low straight (A, 2, 3, 4, 5)
        # Ranks are 0 (2) to 12 (A)
        # So it would be [12, 3, 2, 1, 0] in terms of indices for (A,5,4,3,2)
        if (Card.RANKS.index('A') in unique_ranks and
            Card.RANKS.index('5') in unique_ranks and
            Card.RANKS.index('4') in unique_ranks and
            Card.RANKS.index('3') in unique_ranks and
            Card.RANKS.index('2') in unique_ranks):
            # Special case, highest card is 5 (index 3) for comparison purposes
            return True, Card.RANKS.index('5')
            
        return False, 0

# Example Usage
if __name__ == "__main__":
    # Test cases (Rank indices: 2=0, 3=1, ..., A=12)
    
    # Royal Flush (rank 9)
    # Royal Flush (rank 9)
    player_hole = [Card('A', 'hearts'), Card('K', 'hearts')]
    community = [Card('Q', 'hearts'), Card('J', 'hearts'), Card('T', 'hearts'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Royal Flush: {rank} Expected: (9, 12)") # 12 is index of A
    assert rank == (9, 12), f"Failed Royal Flush test. Got {rank}"

    # Straight Flush (rank 8)
    player_hole = [Card('9', 'spades'), Card('T', 'spades')]
    community = [Card('J', 'spades'), Card('Q', 'spades'), Card('K', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Straight Flush: {rank} Expected: (8, 11)") # 11 is index of K
    assert rank == (8, 11), f"Failed Straight Flush test. Got {rank}"

    # Quads (rank 7)
    player_hole = [Card('A', 'spades'), Card('A', 'diamonds')]
    community = [Card('A', 'hearts'), Card('A', 'clubs'), Card('K', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Quads: {rank} Expected: (7, 12, 11)") # AAAA + K
    assert rank == (7, 12, 11), f"Failed Quads test. Got {rank}"
    
    # Full House (rank 6)
    player_hole = [Card('K', 'spades'), Card('K', 'diamonds')]
    community = [Card('K', 'hearts'), Card('Q', 'spades'), Card('Q', 'clubs'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Full House: {rank} Expected: (6, 11, 10)") # KKK + QQ
    assert rank == (6, 11, 10), f"Failed Full House test. Got {rank}"

    # Flush (rank 5)
    player_hole = [Card('A', 'hearts'), Card('T', 'hearts')]
    community = [Card('7', 'hearts'), Card('J', 'hearts'), Card('2', 'hearts'), Card('5', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Flush: {rank} Expected: (5, 12, 9, 8, 5, 0)") # A J T 7 2 (indices)
    assert rank == (5, 12, 9, 8, 5, 0), f"Failed Flush test. Got {rank}"

    # Straight (rank 4)
    player_hole = [Card('6', 'spades'), Card('7', 'diamonds')]
    community = [Card('8', 'hearts'), Card('9', 'clubs'), Card('T', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Straight: {rank} Expected: (4, 8)") # T high straight
    assert rank == (4, 8), f"Failed Straight test. Got {rank}"

    # Ace-low Straight (A, 2, 3, 4, 5)
    player_hole = [Card('A', 'spades'), Card('2', 'diamonds')]
    community = [Card('3', 'hearts'), Card('4', 'clubs'), Card('5', 'spades'), Card('K', 'diamonds'), Card('Q', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Ace-low Straight: {rank} Expected: (4, 3)") # 5 high straight
    assert rank == (4, 3), f"Failed Ace-low Straight test. Got {rank}"

    # Trips (rank 3)
    player_hole = [Card('J', 'spades'), Card('J', 'diamonds')]
    community = [Card('J', 'hearts'), Card('A', 'clubs'), Card('K', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Trips: {rank} Expected: (3, 9, 12, 11)") # JJJ A K
    assert rank == (3, 9, 12, 11), f"Failed Trips test. Got {rank}"
    
    # Two Pair (rank 2)
    player_hole = [Card('K', 'spades'), Card('K', 'diamonds')]
    community = [Card('Q', 'hearts'), Card('Q', 'clubs'), Card('A', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Two Pair: {rank} Expected: (2, 11, 10, 12)") # KK QQ A
    assert rank == (2, 11, 10, 12), f"Failed Two Pair test. Got {rank}"

    # Pair (rank 1)
    player_hole = [Card('A', 'spades'), Card('K', 'diamonds')]
    community = [Card('A', 'hearts'), Card('Q', 'clubs'), Card('J', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"Pair: {rank} Expected: (1, 12, 11, 10, 9)") # AA K Q J
    assert rank == (1, 12, 11, 10, 9), f"Failed Pair test. Got {rank}"

    # High Card (rank 0)
    player_hole = [Card('A', 'spades'), Card('K', 'diamonds')]
    community = [Card('Q', 'hearts'), Card('J', 'clubs'), Card('9', 'spades'), Card('2', 'diamonds'), Card('3', 'clubs')]
    rank = HandEvaluator.evaluate_hand(player_hole, community)
    print(f"High Card: {rank} Expected: (0, 12, 11, 10, 9, 7)") # A K Q J 9
    assert rank == (0, 12, 11, 10, 9, 7), f"Failed High Card test. Got {rank}"

    print("\nAll HandEvaluator tests passed!")
