import discord

from embeds.components import TitleTextDisplay
from embeds.embed import UserActionEmbed
from logic.cards import Card, CardGameManager
from logic.color import UserColor


class CardGameEmbed(UserActionEmbed):
    def __init__(self, itr: discord.Interaction, game: CardGameManager, title: str, description: str):
        super().__init__(itr=itr, title=title, description=description)
        self.set_footer(text=f"Deck: {len(game.deck)} cards | Field: {len(game.field)} cards")

        hand_counts = [f"<@{user_id}>: {len(hand)}" for user_id, hand in game.hands.items() if hand]
        if not hand_counts:
            hand_counts = ["No cards held."]

        for index in range(0, len(hand_counts), 30):
            field_name = "Cards held" if index == 0 else "Cards held (continued)"
            self.add_field(name=field_name, value="\n".join(hand_counts[index : index + 30]), inline=False)


class CardHandActionView(discord.ui.LayoutView):
    PAGE_SIZE = 15

    def __init__(self, itr: discord.Interaction, game: CardGameManager, page: int = 0):
        self.user_id = itr.user.id
        self.game = game
        self.page = page
        self.color = UserColor.get(itr)
        self.user_name = itr.user.display_name
        super().__init__(timeout=15 * 60)
        self.build()

    def build(self):
        hand = sorted(self.game.hands.get(self.user_id, []), key=lambda card: card.value)
        page_count = max(1, (len(hand) + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self.page = min(self.page, page_count - 1)

        container: discord.ui.Container[discord.ui.LayoutView] = discord.ui.Container(accent_color=self.color)
        container.add_item(TitleTextDisplay("Your hand"))

        start = self.page * self.PAGE_SIZE
        page_cards = hand[start : start + self.PAGE_SIZE]
        for index in range(0, len(page_cards), 5):
            row: discord.ui.ActionRow[discord.ui.LayoutView] = discord.ui.ActionRow()
            for card in page_cards[index : index + 5]:
                row.add_item(CardHandCardButton(card, self))
            container.add_item(row)

        action_row: discord.ui.ActionRow[discord.ui.LayoutView] = discord.ui.ActionRow()
        draw_button: discord.ui.Button[discord.ui.LayoutView] = discord.ui.Button(
            label="Draw", style=discord.ButtonStyle.success
        )
        draw_button.callback = self.draw_card
        action_row.add_item(draw_button)

        if page_count > 1:
            previous_button: discord.ui.Button[discord.ui.LayoutView] = discord.ui.Button(
                label="Previous", style=discord.ButtonStyle.secondary, disabled=self.page == 0
            )
            previous_button.callback = self.previous_page
            action_row.add_item(previous_button)
            next_button: discord.ui.Button[discord.ui.LayoutView] = discord.ui.Button(
                label="Next", style=discord.ButtonStyle.secondary, disabled=self.page >= page_count - 1
            )
            next_button.callback = self.next_page
            action_row.add_item(next_button)
        container.add_item(action_row)

        self.clear_items()
        self.add_item(container)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This hand belongs to someone else.", ephemeral=True)
            return False
        return True

    async def draw_card(self, interaction: discord.Interaction):
        try:
            self.game.draw_card(self.user_id)
        except IndexError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
            return

        self.page = (len(self.game.hands[self.user_id]) - 1) // self.PAGE_SIZE
        self.build()
        await interaction.response.edit_message(view=self)
        announcement = CardGameEmbed(
            itr=interaction,
            game=self.game,
            title=f"{interaction.user.display_name} drew a card.",
            description="Their card is private.",
        )
        await interaction.followup.send(embed=announcement)

    async def previous_page(self, interaction: discord.Interaction):
        self.page -= 1
        self.build()
        await interaction.response.edit_message(view=self)

    async def next_page(self, interaction: discord.Interaction):
        self.page += 1
        self.build()
        await interaction.response.edit_message(view=self)

    async def handle_card(self, interaction: discord.Interaction, card: Card):
        if card not in self.game.hands.get(self.user_id, []):
            await interaction.response.send_message("That card is no longer in your hand.", ephemeral=True)
            return

        played = self.game.play_card(self.user_id, str(card))
        title = f"{interaction.user.display_name} played a card."
        description = str(played)

        self.page = min(self.page, max(0, (len(self.game.hands.get(self.user_id, [])) - 1) // self.PAGE_SIZE))
        self.build()
        await interaction.response.edit_message(view=self)
        announcement = CardGameEmbed(itr=interaction, game=self.game, title=title, description=description)
        await interaction.followup.send(embed=announcement)


class CardHandCardButton(discord.ui.Button[CardHandActionView]):
    def __init__(self, card: Card, view: CardHandActionView):
        self.card = card
        self.hand_view = view
        super().__init__(label=self.card.str_value, style=discord.ButtonStyle.primary, emoji=self.card.suit.value)

    async def callback(self, interaction: discord.Interaction):
        await self.hand_view.handle_card(interaction, self.card)
