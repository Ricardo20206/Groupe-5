"""État par partie (concurrence-safe via game_id)."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from dopynion.data_model import CardName, Cards, Game, Player

from engine.config import CAPS

# Einstein (test) : "groupe 5 test" — Ricardo (officiel) doit garder PLAYER_NAME=Groupe 5
PLAYER_NAME = __import__("os").environ.get("PLAYER_NAME", "groupe 5 test")


@dataclass
class TurnState:
    actions_left: int = 1
    purchases_left: int = 1
    money_spent: int = 0
    money_bonus: int = 0
    buy_phase: bool = False


@dataclass
class GameMemory:
    bought: dict[CardName, int] = field(default_factory=dict)
    turn: TurnState = field(default_factory=TurnState)
    n_players: int = 2
    provinces_left: int = 40
    colonies_left: int = 40
    curses_left: int = 50
    initial_provinces: int = 0
    initial_colonies: int = 0
    initial_curses: int = 0
    has_colony: bool = False
    has_platinum: bool = False
    attack_board: bool = False
    gardens_board: bool = False
    buys_log: list[str] = field(default_factory=list)


_games: dict[str, GameMemory] = {}
_lock = threading.Lock()


def memory(game_id: str) -> GameMemory:
    with _lock:
        if game_id not in _games:
            _games[game_id] = GameMemory()
        return _games[game_id]


def init_game(game_id: str) -> None:
    with _lock:
        _games[game_id] = GameMemory()


def reset_turn(game_id: str) -> None:
    mem = memory(game_id)
    with _lock:
        mem.turn = TurnState()


def end_game_state(game_id: str) -> None:
    with _lock:
        _games.pop(game_id, None)


def find_our_player(game: Game) -> Player | None:
    for player in game.players:
        if player.hand is not None:
            return player
    for player in game.players:
        if player.name == PLAYER_NAME:
            return player
    return None


def stock_qty(stock: Cards, card: CardName) -> int:
    return stock.quantities.get(card, 0)


def in_kingdom(game: Game, card: CardName) -> bool:
    return card in game.stock.quantities


def bought(mem: GameMemory, card: CardName) -> int:
    return mem.bought.get(card, 0)


def under_cap(mem: GameMemory, card: CardName) -> bool:
    cap = CAPS.get(card)
    if cap is None:
        return True
    return bought(mem, card) < cap


def approx_deck_size(mem: GameMemory) -> int:
    # Départ Dopynion : 3 Estates + 6 Coppers + 1 CursedGold = 10.
    return 10 + sum(mem.bought.values())


def can_buy(game: Game, card: CardName) -> bool:
    return stock_qty(game.stock, card) > 0


def sync_from_game(mem: GameMemory, game: Game) -> None:
    mem.n_players = max(2, len(game.players))
    mem.provinces_left = stock_qty(game.stock, CardName.PROVINCE)
    mem.colonies_left = stock_qty(game.stock, CardName.COLONY)
    mem.curses_left = stock_qty(game.stock, CardName.CURSE)
    mem.has_colony = in_kingdom(game, CardName.COLONY)
    mem.has_platinum = in_kingdom(game, CardName.PLATINUM)
    mem.attack_board = (
        in_kingdom(game, CardName.WITCH)
        or in_kingdom(game, CardName.MILITIA)
        or in_kingdom(game, CardName.BANDIT)
    )
    mem.gardens_board = in_kingdom(game, CardName.GARDENS)
    if mem.initial_provinces == 0 and mem.provinces_left > 0:
        mem.initial_provinces = mem.provinces_left
    if mem.initial_colonies == 0 and mem.colonies_left > 0:
        mem.initial_colonies = mem.colonies_left
    if mem.initial_curses == 0 and mem.curses_left > 0:
        mem.initial_curses = mem.curses_left
    # Si Colonie absente, initial_colonies reste 0.


def province_frac(mem: GameMemory) -> float:
    if mem.initial_provinces <= 0:
        return 1.0
    return mem.provinces_left / mem.initial_provinces


def colony_frac(mem: GameMemory) -> float:
    if not mem.has_colony or mem.initial_colonies <= 0:
        return 1.0
    return mem.colonies_left / mem.initial_colonies


def phase_name(mem: GameMemory) -> str:
    from engine.config import PHASE_EARLY, PHASE_MID

    frac = min(province_frac(mem), colony_frac(mem) if mem.has_colony else 1.0)
    if frac > PHASE_EARLY:
        return "early"
    if frac > PHASE_MID:
        return "mid"
    return "late"


def register_buy(mem: GameMemory, card: CardName) -> None:
    # Port : le moteur donne 2 exemplaires pour 1 achat.
    extra = 1 if card == CardName.PORT else 0
    mem.bought[card] = bought(mem, card) + 1 + extra
    mem.buys_log.append(card.value)
