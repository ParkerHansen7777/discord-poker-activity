
import pytest

from poker_bot.game.player import PokerPlayer, PlayerStatus
from poker_bot.game.table import PokerTable, TableState


def make_player(user_id, stack=100, all_in=False):
    player = PokerPlayer(
        user_id=user_id,
        stack=stack,
        status=PlayerStatus.ACTIVE,
    )
    player.all_in = all_in
    return player


def make_table(small_blind=5, big_blind=10, players=None):
    return PokerTable(
        table_id="test-table",
        host_id=1,
        small_blind=small_blind,
        big_blind=big_blind,
        players=players or [],
        state=TableState.IN_PROGRESS,
    )


def test_post_blinds_deducts_normal_blinds():
    sb = make_player(1, 100)
    bb = make_player(2, 100)
    table = make_table(players=[sb, bb])

    table.post_blinds(sb, bb)

    assert sb.stack == 95
    assert bb.stack == 90
    assert sb.current_bet == 5
    assert bb.current_bet == 10
    assert sb.total_contribution == 5
    assert bb.total_contribution == 10
    assert table.pot == 15


def test_post_blinds_handles_small_blind_short_stack():
    sb = make_player(1, 3)
    bb = make_player(2, 100)
    table = make_table(players=[sb, bb])

    table.post_blinds(sb, bb)

    assert sb.stack == 0
    assert sb.current_bet == 3
    assert sb.total_contribution == 3
    assert sb.all_in is True
    assert bb.stack == 90
    assert table.pot == 13


def test_post_blinds_handles_big_blind_short_stack():
    sb = make_player(1, 100)
    bb = make_player(2, 7)
    table = make_table(players=[sb, bb])

    table.post_blinds(sb, bb)

    assert sb.stack == 95
    assert bb.stack == 0
    assert bb.current_bet == 7
    assert bb.total_contribution == 7
    assert bb.all_in is True
    assert table.pot == 12


def test_post_blinds_handles_both_players_short_stacked():
    sb = make_player(1, 3)
    bb = make_player(2, 7)
    table = make_table(players=[sb, bb])

    table.post_blinds(sb, bb)

    assert sb.stack == 0
    assert bb.stack == 0
    assert sb.all_in is True
    assert bb.all_in is True
    assert table.pot == 10


@pytest.mark.parametrize("stack", [5, 10])
def test_post_blinds_marks_exact_stack_as_all_in(stack):
    sb = make_player(1, stack)
    bb = make_player(2, 100)
    table = make_table(players=[sb, bb])

    table.post_blinds(sb, bb)

    assert sb.stack == stack - 5
    assert sb.all_in is (stack == 5)


def test_post_blinds_does_not_mark_player_all_in_with_remaining_chips():
    sb = make_player(1, 6)
    bb = make_player(2, 100)
    table = make_table(players=[sb, bb])

    table.post_blinds(sb, bb)

    assert sb.stack == 1
    assert sb.all_in is False


def test_post_blinds_preserves_previous_contributions():
    sb = make_player(1, 100)
    bb = make_player(2, 100)

    sb.current_bet = 2
    sb.total_contribution = 12
    bb.current_bet = 4
    bb.total_contribution = 24

    table = make_table(players=[sb, bb])
    table.pot = 36

    table.post_blinds(sb, bb)

    assert sb.current_bet == 7
    assert sb.total_contribution == 17
    assert bb.current_bet == 14
    assert bb.total_contribution == 34
    assert table.pot == 51


def test_post_blinds_rejects_table_not_in_progress():
    sb = make_player(1)
    bb = make_player(2)
    table = make_table(players=[sb, bb])
    table.state = TableState.WAITING

    with pytest.raises(ValueError, match="hand in progress"):
        table.post_blinds(sb, bb)


def test_post_blinds_rejects_non_player_arguments():
    sb = make_player(1)
    bb = make_player(2)
    table = make_table(players=[sb, bb])

    with pytest.raises(TypeError, match="PokerPlayer"):
        table.post_blinds("invalid", bb)


def test_post_blinds_rejects_same_player_for_both_blinds():
    player = make_player(1)
    table = make_table(players=[player])

    with pytest.raises(ValueError, match="two"):
        table.post_blinds(player, player)


def test_post_blinds_rejects_unseated_player():
    sb = make_player(1)
    bb = make_player(2)
    outsider = make_player(3)

    table = make_table(players=[sb, bb])

    with pytest.raises(ValueError, match="seated"):
        table.post_blinds(sb, outsider)


def test_post_blinds_rejects_inactive_small_blind_player():
    sb = make_player(1)
    bb = make_player(2)
    sb.status = PlayerStatus.SITTING_OUT

    table = make_table(players=[sb, bb])

    with pytest.raises(ValueError, match="active"):
        table.post_blinds(sb, bb)


def test_post_blinds_rejects_inactive_big_blind_player():
    sb = make_player(1)
    bb = make_player(2)
    bb.status = PlayerStatus.WAITING

    table = make_table(players=[sb, bb])

    with pytest.raises(ValueError, match="active"):
        table.post_blinds(sb, bb)


def test_post_blinds_rejects_player_already_all_in():
    sb = make_player(1, all_in=True)
    bb = make_player(2)
    table = make_table(players=[sb, bb])

    with pytest.raises(ValueError, match="all-in"):
        table.post_blinds(sb, bb)


def test_post_blinds_does_not_modify_state_when_validation_fails():
    sb = make_player(1, 100)
    bb = make_player(2, 100)
    bb.status = PlayerStatus.SITTING_OUT

    table = make_table(players=[sb, bb])

    with pytest.raises(ValueError):
        table.post_blinds(sb, bb)

    assert sb.stack == 100
    assert bb.stack == 100
    assert sb.current_bet == 0
    assert bb.current_bet == 0
    assert sb.total_contribution == 0
    assert bb.total_contribution == 0
    assert table.pot == 0
