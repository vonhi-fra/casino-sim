from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Game, Player, RouletteGameModel


class BlackjackFlowTests(TestCase):
    def setUp(self):
        self.player = Player.objects.create(nickname="tester", balance=Decimal("10000"))
        self.url = reverse("play_game", args=[self.player.id])

    def test_round_completes_and_balance_matches_record(self):
        for _ in range(20):
            self.client.post(self.url, {"bet_amount": "100"})
            while "active_game" in self.client.session:
                self.client.post(self.url, {"action": "stand"})
        self.player.refresh_from_db()
        games = Game.objects.filter(player=self.player)
        self.assertEqual(games.count(), 20)
        net = sum(g.payout - g.bet_amount for g in games)
        self.assertEqual(self.player.balance, Decimal("10000") + net)

    def test_bet_above_balance_rejected(self):
        response = self.client.post(self.url, {"bet_amount": "20000"})
        self.assertContains(response, "Insufficient balance")
        self.assertEqual(Game.objects.count(), 0)

    def test_illegal_action_is_rejected(self):
        self.client.post(self.url, {"bet_amount": "100"})
        if "active_game" in self.client.session:
            response = self.client.post(self.url, {"action": "cheat"})
            self.assertContains(response, "not allowed")


class BotSessionTests(TestCase):
    def setUp(self):
        self.player = Player.objects.create(nickname="bot", balance=Decimal("100000"))

    def test_seeded_session_is_reproducible_and_consistent(self):
        url = reverse("bot_play", args=[self.player.id])
        self.client.post(url, {"num_games": "200", "bet_amount": "10", "seed": "42"})
        self.player.refresh_from_db()
        first_balance = self.player.balance
        games = Game.objects.filter(player=self.player)
        self.assertEqual(games.count(), 200)
        self.assertEqual(first_balance, Decimal("100000") + sum(g.payout - g.bet_amount for g in games))

        other = Player.objects.create(nickname="bot2", balance=Decimal("100000"))
        self.client.post(reverse("bot_play", args=[other.id]), {"num_games": "200", "bet_amount": "10", "seed": "42"})
        other.refresh_from_db()
        self.assertEqual(other.balance, first_balance)

    def test_invalid_game_count(self):
        response = self.client.post(reverse("bot_play", args=[self.player.id]), {"num_games": "5000", "bet_amount": "10"})
        self.assertContains(response, "between 1 and 1000")


class RouletteTests(TestCase):
    def test_spin_settles_balance(self):
        player = Player.objects.create(nickname="r", balance=Decimal("1000"))
        url = reverse("play_roulette", args=[player.id])
        self.client.post(url, {"add_bet": "1", "bet_type": "red", "bet_amount": "10"})
        self.client.post(url, {"add_bet": "1", "bet_type": "number", "bet_amount": "5", "bet_number": "17"})
        self.client.post(url, {"spin": "1"})
        player.refresh_from_db()
        game = RouletteGameModel.objects.get(player=player)
        self.assertEqual(game.total_bet, Decimal("15"))
        self.assertEqual(player.balance, Decimal("1000") - game.total_bet + game.total_payout)
        allowed = {Decimal("0"), Decimal("20"), Decimal("180"), Decimal("200")}
        self.assertIn(game.total_payout, allowed)
