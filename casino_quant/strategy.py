from __future__ import annotations

from collections.abc import Sequence

from casino_quant.blackjack import Action
from casino_quant.cards import card_value
from casino_quant.hand import Hand
from casino_quant.rules import Rules

UPCARDS = (2, 3, 4, 5, 6, 7, 8, 9, 10, 1)

HARD = {
    9: "HDDDDHHHHH",
    10: "DDDDDDDDHH",
    11: "DDDDDDDDDH",
    12: "HHSSSHHHHH",
    13: "SSSSSHHHHH",
    14: "SSSSSHHHHH",
    15: "SSSSSHHHHH",
    16: "SSSSSHHHHH",
}

SOFT = {
    12: "HHHHHHHHHH",
    13: "HHHDDHHHHH",
    14: "HHHDDHHHHH",
    15: "HHDDDHHHHH",
    16: "HHDDDHHHHH",
    17: "HDDDDHHHHH",
    18: "SXXXXSSHHH",
    19: "SSSSSSSSSS",
    20: "SSSSSSSSSS",
    21: "SSSSSSSSSS",
}

PAIRS_DAS = {
    1: "PPPPPPPPPP",
    2: "PPPPPPHHHH",
    3: "PPPPPPHHHH",
    4: "HHHPPHHHHH",
    6: "PPPPPHHHHH",
    7: "PPPPPPHHHH",
    8: "PPPPPPPPPP",
    9: "PPPPPSPPSS",
    10: "SSSSSSSSSS",
}

PAIRS_NO_DAS = {
    1: "PPPPPPPPPP",
    2: "HHPPPPHHHH",
    3: "HHPPPPHHHH",
    4: "HHHHHHHHHH",
    6: "HPPPPHHHHH",
    7: "PPPPPPHHHH",
    8: "PPPPPPPPPP",
    9: "PPPPPSPPSS",
    10: "SSSSSSSSSS",
}

H17_OVERRIDES = {
    ("hard", 11, 1): "D",
    ("soft", 18, 2): "X",
    ("soft", 19, 6): "X",
}


def chart_code(hand: Hand, upcard: int, rules: Rules, split_allowed: bool) -> str:
    column = UPCARDS.index(upcard)
    if split_allowed and hand.is_pair:
        pairs = PAIRS_DAS if rules.double_after_split else PAIRS_NO_DAS
        row = pairs.get(card_value(hand.cards[0]))
        if row is not None and row[column] == "P":
            return "P"
    total, soft = hand.total, hand.is_soft
    kind = "soft" if soft else "hard"
    if rules.dealer_hits_soft_17 and (kind, total, upcard) in H17_OVERRIDES:
        return H17_OVERRIDES[(kind, total, upcard)]
    if soft:
        return SOFT[total][column]
    if total <= 8:
        return "H"
    if total >= 17:
        return "S"
    return HARD[total][column]


def basic_strategy(hand: Hand, upcard: int, legal: Sequence[Action], rules: Rules) -> Action:
    code = chart_code(hand, upcard, rules, Action.SPLIT in legal)
    if code == "P":
        choice = Action.SPLIT
    elif code == "D":
        choice = Action.DOUBLE if Action.DOUBLE in legal else Action.HIT
    elif code == "X":
        choice = Action.DOUBLE if Action.DOUBLE in legal else Action.STAND
    elif code == "H":
        choice = Action.HIT
    else:
        choice = Action.STAND
    if choice not in legal:
        choice = Action.STAND
    return choice
