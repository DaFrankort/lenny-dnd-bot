import random
from dataclasses import dataclass
from enum import Enum

import discord

SpecialCardValues = {1: "Ace", 11: "Jack", 12: "Queen", 13: "King"}


class CardSuit(Enum):
    HEARTS = "❤️"
    DIAMONDS = "♦️"
    SPADES = "♠️"
    CLUBS = "♣️"


@dataclass
class Card:
    suit: CardSuit
    value: int

    def __str__(self) -> str:
        return f"{self.str_value}{self.suit.value}"

    @property
    def str_value(self) -> str:
        value = SpecialCardValues.get(self.value, None)
        if value is None:
            return str(self.value)
        return value[0]

    @property
    def str_value_full(self) -> str:
        return SpecialCardValues.get(self.value, str(self.value))

    @property
    def str_full(self) -> str:
        return f"{self.str_value_full} of {self.suit.name.title()}"


class CardGameManager:
    deck: list[Card]
    field: list[Card]
    hands: dict[int, list[Card]]

    def initialise_game(self):
        """Resets the game to a starting state where all cards are randomly shuffled in the deck."""
        self.deck = [Card(suit=suit, value=value) for value in range(1, 14) for suit in CardSuit]
        self.hands = {}
        self.field = []
        self.shuffle_deck()

    def shuffle_deck(self):
        random.shuffle(self.deck)

    def __init__(self) -> None:
        self.initialise_game()

    def _pop_from_deck(self) -> Card:
        """Draw a card, reshuffling the field if needed."""
        if len(self.deck) == 0:
            self.deck = self.field
            self.field = []
            self.shuffle_deck()

        try:
            card = self.deck.pop()
        except IndexError:
            raise IndexError("There are no cards to draw, since all cards are in the hands of players!")
        return card

    def draw_card(self, user_id: int, amount_to_draw: int = 1) -> list[Card]:
        if user_id not in self.hands:
            self.hands[user_id] = []

        for _ in range(amount_to_draw):
            card = self._pop_from_deck()
            self.hands[user_id].append(card)
        return self.hands[user_id]

    def _get_hand(self, user_id: int) -> list[Card]:
        hand = self.hands.get(user_id, None)
        if hand is None:
            raise KeyError("Your hand is empty!")
        return hand

    def _remove_card_from_hand(self, user_id: int, card_name: str) -> Card:
        """Remove a named card from a user's hand."""
        hand = self._get_hand(user_id)
        for index, card in enumerate(hand):
            if str(card) == card_name:
                return hand.pop(index)

        raise LookupError("That card is not in your hand!")

    def play_card(self, user_id: int, card_to_play: str) -> Card:
        """Play a card from a user's hand."""
        card = self._remove_card_from_hand(user_id, card_to_play)
        self.field.append(card)
        return card

    def void_card(self, user_id: int, card_to_void: str) -> Card:
        """Return a card to a random position in the deck."""
        card = self._remove_card_from_hand(user_id, card_to_void)
        index = random.randint(0, max(0, len(self.deck) - 1))  # -1 to avoid it being placed on top of the deck
        self.deck.insert(index, card)
        return card

    def clear_hand(self, user_id: int):
        hand = self._get_hand(user_id)
        for card in hand:
            self.deck.insert(0, card)
        del self.hands[user_id]


class GlobalCardGameManager:
    _games: dict[int, CardGameManager]

    def __init__(self) -> None:
        self._games = {}

    def get(self, itr: discord.Interaction):
        if not itr.guild_id:
            raise KeyError("You can only use this command in servers.")
        if itr.guild_id not in self._games:
            self._games[itr.guild_id] = CardGameManager()

        return self._games[itr.guild_id]


CardGame = GlobalCardGameManager()
