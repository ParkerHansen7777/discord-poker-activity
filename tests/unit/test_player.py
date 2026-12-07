
import pytest

from poker_bot.game.player import PokerPlayer, PlayerStatus


def test_player_initializes_with_valid_values():
    player = PokerPlayer(user_id=123, stack=1000)

    assert player.user_id == 123
    assert player.stack == 1000
    assert player.status == PlayerStatus.WAITING
    assert player.hole_cards == []
    assert player.current_bet == 0
    assert player.total_contribution == 0
    assert player.folded is False
    assert player.all_in is False


def test_player_accepts_zero_stack():
    player = PokerPlayer(user_id=123, stack=0)

    assert player.stack == 0


@pytest.mark.parametrize("user_id", [0, -1])
def test_player_rejects_non_positive_user_id(user_id):
    with pytest.raises(ValueError, match="user_id must be a positive integer"):
        PokerPlayer(user_id=user_id, stack=1000)


@pytest.mark.parametrize("user_id", ["123", 1.5, None, True, False])
def test_player_rejects_invalid_user_id_type(user_id):
    with pytest.raises(TypeError, match="user_id must be a positive integer"):
        PokerPlayer(user_id=user_id, stack=1000)


@pytest.mark.parametrize("stack", [-1, -100])
def test_player_rejects_negative_stack(stack):
    with pytest.raises(ValueError, match="stack must be a non-negative integer"):
        PokerPlayer(user_id=123, stack=stack)


@pytest.mark.parametrize("stack", ["1000", 1.5, None, True, False])
def test_player_rejects_invalid_stack_type(stack):
    with pytest.raises(TypeError, match="stack must be a non-negative integer"):
        PokerPlayer(user_id=123, stack=stack)


@pytest.mark.parametrize("status", list(PlayerStatus))
def test_player_accepts_all_valid_statuses(status):
    player = PokerPlayer(user_id=123, stack=1000, status=status)

    assert player.status == status


@pytest.mark.parametrize("status", ["waiting", "active", "sitting_out", None, 1])
def test_player_rejects_invalid_status(status):
    with pytest.raises(TypeError, match="status must be a PlayerStatus"):
        PokerPlayer(user_id=123, stack=1000, status=status)


def test_players_have_independent_hole_card_lists():
    player_one = PokerPlayer(user_id=123, stack=1000)
    player_two = PokerPlayer(user_id=456, stack=1000)

    player_one.hole_cards.append("test")

    assert player_one.hole_cards == ["test"]
    assert player_two.hole_cards == []
