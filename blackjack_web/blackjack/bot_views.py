from decimal import Decimal, InvalidOperation

from django.shortcuts import get_object_or_404, render

from casino_quant.blackjack import Action, BlackjackRound
from casino_quant.cards import Shoe, card_label
from casino_quant.strategy import basic_strategy
from core.blackjack.game import DEFAULT_RULES, RESULT_NAMES

from .models import Game, Player

MAX_GAMES = 1000
FIXED_FRACTION = Decimal("0.02")


def fixed_fraction_bet(balance, min_bet=100, max_bet=1000):
    bet = max(Decimal(min_bet), min(Decimal(max_bet), (Decimal(balance) * FIXED_FRACTION).quantize(Decimal("1"))))
    return min(bet, Decimal(balance))


def bot_play(request, player_id):
    player = get_object_or_404(Player, id=player_id)
    if request.method == 'POST':
        return _play_session(request, player)
    return _setup(request, player)


def _setup(request, player, error=None):
    return render(request, 'blackjack/bot_setup.html', {
        'player': player,
        'error': error,
        'suggested_bet': fixed_fraction_bet(player.balance),
    })


def _affordable(legal, game, bankroll):
    extra = Decimal(str(game.current_hand.bet))
    committed = Decimal(str(game.committed()))
    if committed + extra <= bankroll:
        return legal
    return [a for a in legal if a not in (Action.DOUBLE, Action.SPLIT)]


def _play_session(request, player):
    try:
        num_games = int(request.POST.get('num_games', 10))
        bet_amount = Decimal(request.POST.get('bet_amount', 100))
        seed_text = request.POST.get('seed', '').strip()
        seed = int(seed_text) if seed_text else None
    except (ValueError, InvalidOperation):
        return _setup(request, player, 'Invalid input!')

    if not 1 <= num_games <= MAX_GAMES:
        return _setup(request, player, f'Number of games must be between 1 and {MAX_GAMES}!')
    if bet_amount <= 0:
        return _setup(request, player, 'Bet must be positive!')
    if bet_amount > player.balance:
        return _setup(request, player, f'Not enough balance for a ${bet_amount} bet!')

    rules = DEFAULT_RULES
    shoe = Shoe(num_decks=rules.num_decks, penetration=rules.penetration, seed=seed)
    starting_balance = player.balance
    stats = {key: 0 for key in ('games_played', 'wins', 'losses', 'draws', 'blackjacks')}
    total_bet = Decimal('0')
    net_total = Decimal('0')
    net_per_unit = []
    game_results = []
    records = []

    for game_num in range(1, num_games + 1):
        if player.balance < bet_amount:
            break
        if shoe.needs_shuffle():
            shoe.shuffle()
        game = BlackjackRound(shoe, rules, float(bet_amount))
        while not game.is_over:
            legal = _affordable(game.legal_actions(), game, player.balance)
            game.act(basic_strategy(game.current_hand, game.upcard, legal, rules))
        result = game.result

        net = Decimal(str(result.net))
        bet = Decimal(str(result.total_bet))
        payout = bet + net
        name = RESULT_NAMES[result.outcome]
        player.balance += net
        total_bet += bet
        net_total += net
        net_per_unit.append(result.net / float(bet_amount))
        stats['games_played'] += 1
        stats[{'win': 'wins', 'lose': 'losses', 'draw': 'draws', 'blackjack': 'blackjacks'}[name]] += 1

        player_cards = [h.labels for h in result.hands]
        if len(player_cards) == 1:
            player_cards = player_cards[0]
        dealer_cards = [card_label(c) for c in result.dealer_cards]
        game_results.append({
            'game_num': game_num,
            'result': name,
            'bet': bet,
            'payout': payout,
            'moves': [a.value for a in result.actions],
            'player_cards': player_cards,
            'dealer_cards': dealer_cards,
            'player_total': ', '.join(str(h.total) for h in result.hands),
            'dealer_total': result.dealer_total,
        })
        records.append(Game(
            player=player,
            bet_amount=bet,
            player_cards=player_cards,
            dealer_cards=dealer_cards,
            result=name,
            payout=payout,
        ))

    player.save()
    Game.objects.bulk_create(records)

    n = stats['games_played']
    mean = sum(net_per_unit) / n if n else 0.0
    if n > 1:
        variance = sum((x - mean) ** 2 for x in net_per_unit) / (n - 1)
        half_width = 1.96 * (variance / n) ** 0.5
    else:
        half_width = 0.0

    session_stats = dict(stats)
    session_stats.update({
        'total_bet': total_bet,
        'total_payout': total_bet + net_total,
        'net_result': net_total,
        'game_results': game_results,
        'win_rate': (stats['wins'] + stats['blackjacks']) / n * 100 if n else 0,
        'balance_change': player.balance - starting_balance,
        'ev_per_unit': mean,
        'ci_low': mean - half_width,
        'ci_high': mean + half_width,
    })

    return render(request, 'blackjack/bot_multi_result.html', {
        'player': player,
        'session_stats': session_stats,
        'requested_games': num_games,
        'bet_per_game': bet_amount,
        'starting_balance': starting_balance,
    })


def bot_statistics(request, player_id):
    player = get_object_or_404(Player, id=player_id)
    games = Game.objects.filter(player=player).order_by('-created_at')

    stats = None
    if games.exists():
        total_games = games.count()
        wins = games.filter(result='win').count()
        losses = games.filter(result='lose').count()
        draws = games.filter(result='draw').count()
        blackjacks = games.filter(result='blackjack').count()
        total_bet = sum(game.bet_amount for game in games)
        total_payout = sum(game.payout for game in games)
        stats = {
            'total_games': total_games,
            'wins': wins,
            'losses': losses,
            'draws': draws,
            'blackjacks': blackjacks,
            'win_rate': round((wins + blackjacks) / total_games * 100, 1),
            'total_bet': total_bet,
            'total_payout': total_payout,
            'net_result': total_payout - total_bet,
            'avg_bet': round(total_bet / total_games, 2),
        }

    return render(request, 'blackjack/bot_statistics.html', {
        'player': player,
        'games': games[:20],
        'stats': stats,
    })
