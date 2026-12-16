import discord
from discord.app_commands import autocomplete, describe

from commands.command import BaseCommand, BaseCommandGroup
from embeds.cards import CardGameEmbed, CardHandActionView
from logic.cards import CardGame


async def hand_card_autocomplete(itr: discord.Interaction, current: str) -> list[discord.app_commands.Choice[str]]:
    if itr.guild_id is None:
        return []

    hand = CardGame.get(itr).hands.get(itr.user.id, [])
    matching_cards = sorted(
        (card for card in hand if current.casefold() in str(card).casefold()),
        key=lambda card: card.value,
    )
    return [discord.app_commands.Choice(name=f"{str(card)} - {card.str_full}", value=str(card)) for card in matching_cards[:25]]


class CardGroupCommands(BaseCommandGroup):
    name = "card"
    desc = "Play a game of cards!"

    def __init__(self):
        super().__init__()
        self.add_command(CardDeckGroupCommands())
        self.add_command(CardHandGroupCommands())


class CardDeckGroupCommands(BaseCommandGroup):
    name = "deck"
    desc = "Interact with the card deck."

    def __init__(self):
        super().__init__()
        self.add_command(CardDeckResetCommand())
        self.add_command(CardDeckReshuffleCommand())


class CardHandGroupCommands(BaseCommandGroup):
    name = "hand"
    desc = "Interact with cards in your hand."

    def __init__(self):
        super().__init__()
        self.add_command(CardHandDrawCommand())
        self.add_command(CardHandPlayCommand())
        self.add_command(CardHandVoidCommand())
        self.add_command(CardHandClearCommand())
        self.add_command(CardHandViewCommand())


class CardDeckResetCommand(BaseCommand):
    name = "reset"
    desc = "Reset the deck and all players' hands."
    help = "Start a new game by restoring and shuffling the full deck, and clearing the field and all hands."

    async def handle(self, itr: discord.Interaction):
        game = CardGame.get(itr)
        game.initialise_game()
        embed = CardGameEmbed(
            itr=itr,
            game=game,
            title=f"{itr.user.name} reset the card game.",
            description="The deck was restored and all hands were cleared.",
        )
        await itr.response.send_message(embed=embed)


class CardDeckReshuffleCommand(BaseCommand):
    name = "reshuffle"
    desc = "Shuffle the remaining deck."
    help = "Randomize the order of the cards currently in the deck."

    async def handle(self, itr: discord.Interaction):
        game = CardGame.get(itr)
        game.shuffle_deck()
        embed = CardGameEmbed(
            itr=itr,
            game=game,
            title=f"{itr.user.name} shuffled the deck.",
            description="The remaining cards in the deck were shuffled.",
        )
        await itr.response.send_message(embed=embed)


class CardHandDrawCommand(BaseCommand):
    name = "draw"
    desc = "Draw cards into your hand."
    help = "Draw between one and 48 cards. Your hand is shown privately."

    @describe(amount="The number of cards to draw.")
    async def handle(self, itr: discord.Interaction, amount: discord.app_commands.Range[int, 1, 48] = 1):
        game = CardGame.get(itr)
        game.draw_card(itr.user.id, amount)
        card_label = "card" if amount == 1 else "cards"
        announcement = CardGameEmbed(
            itr=itr,
            game=game,
            title=f"{itr.user.name} drew {amount} {card_label}.",
            description="Their cards are private.",
        )
        await itr.response.send_message(embed=announcement)

        private_hand = CardHandActionView(itr=itr, game=game)
        await itr.followup.send(view=private_hand, ephemeral=True)


class CardHandPlayCommand(BaseCommand):
    name = "play"
    desc = "Play a card from your hand."
    help = "Move one of your cards from your hand to the field."

    @autocomplete(card=hand_card_autocomplete)
    @describe(card="The card to play, as shown by /card hand view.")
    async def handle(self, itr: discord.Interaction, card: str):
        game = CardGame.get(itr)
        played = game.play_card(itr.user.id, card)
        embed = CardGameEmbed(
            itr=itr,
            game=game,
            title=f"{itr.user.name} played a card.",
            description=f"# {played}",
        )
        await itr.response.send_message(embed=embed)


class CardHandVoidCommand(BaseCommand):
    name = "void"
    desc = "Return a card from your hand to the deck."
    help = "Remove one of your cards from your hand and return it to a random position in the deck."

    @autocomplete(card=hand_card_autocomplete)
    @describe(card="The card to return, as shown by /card hand view.")
    async def handle(self, itr: discord.Interaction, card: str):
        game = CardGame.get(itr)
        voided = game.void_card(itr.user.id, card)
        embed = CardGameEmbed(
            itr=itr,
            game=game,
            title=f"{itr.user.name} returned a card to the deck.",
            description=f"# {voided}",
        )
        await itr.response.send_message(embed=embed)


class CardHandClearCommand(BaseCommand):
    name = "clear"
    desc = "Return all of your cards to the deck."
    help = "Return every card in your hand to the deck."

    async def handle(self, itr: discord.Interaction):
        game = CardGame.get(itr)
        game.clear_hand(itr.user.id)
        embed = CardGameEmbed(
            itr=itr,
            game=game,
            title=f"{itr.user.name} cleared their hand.",
            description="All cards from their hand were returned to the deck.",
        )
        await itr.response.send_message(embed=embed)


class CardHandViewCommand(BaseCommand):
    name = "view"
    desc = "View your hand privately."
    help = "Show the cards currently in your hand."

    async def handle(self, itr: discord.Interaction):
        game = CardGame.get(itr)
        view = CardHandActionView(itr=itr, game=game)
        await itr.response.send_message(view=view, ephemeral=True)
