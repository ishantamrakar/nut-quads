import random

class Card:
    def __init__(self, rank, suit):
        if rank not in Card.RANKS:
            raise ValueError(f"Invalid rank: {rank}. Must be one of {Card.RANKS}")
        if suit not in Card.SUITS:
            raise ValueError(f"Invalid suit: {suit}. Must be one of {Card.SUITS}")
        self.rank = rank
        self.suit = suit

    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
    SUITS = ['clubs', 'diamonds', 'hearts', 'spades']

    SUIT_EMOJIS = {'clubs': '♣️', 'diamonds': '♦️', 'hearts': '♥️', 'spades': '♠️'}

    def __str__(self):
        return f"{self.rank}{Card.SUIT_EMOJIS[self.suit]}"

    def __repr__(self):
        return self.__str__()

    def __eq__(self, other):
        return self.rank == other.rank and self.suit == other.suit

    def __hash__(self):
        return hash((self.rank, self.suit))

class Deck:
    def __init__(self):
        self.cards = self._create_deck()
        self.shuffle()

    def _create_deck(self):
        return [Card(rank, suit) for suit in Card.SUITS for rank in Card.RANKS]

    def shuffle(self):
        random.shuffle(self.cards)

    def deal_card(self):
        if not self.cards:
            raise ValueError("No cards left in the deck.")
        return self.cards.pop()

    def __len__(self):
        return len(self.cards)

class Hand:
    def __init__(self, cards=None):
        self.cards = cards if cards is not None else []

    def add_card(self, card):
        self.cards.append(card)

    def remove_card(self, card):
        if card in self.cards:
            self.cards.remove(card)
        else:
            raise ValueError(f"Card {card} not in hand.")

    def __str__(self):
        return ", ".join(str(card) for card in self.cards)

    def __repr__(self):
        return f"Hand({self.cards})"

    def __len__(self):
        return len(self.cards)
