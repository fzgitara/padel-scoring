import pytest
from padel.rules import Match, Rules, display_points, score_after

GOLDEN = Rules(golden_point=True, sets_to_win=2, deciding_set_super_tiebreak=False)
ADV = Rules(golden_point=False, sets_to_win=2, deciding_set_super_tiebreak=False)
SUPER = Rules(golden_point=True, sets_to_win=2, deciding_set_super_tiebreak=True)


def game(team):
    return [team] * 4


def games(a, b):
    out = []
    for _ in range(min(a, b)):
        out += game(0) + game(1)
    out += game(0) * (a - min(a, b)) + game(1) * (b - min(a, b))
    return out


def test_game_to_love():
    s = score_after(GOLDEN, game(0))
    assert s.games == (1, 0) and s.points == (0, 0)


def test_golden_point_decides_at_40_40():
    s = score_after(GOLDEN, [0, 1, 0, 1, 0, 1])
    assert display_points(GOLDEN, s) == ("40", "40")
    s = score_after(GOLDEN, [0, 1, 0, 1, 0, 1, 1])
    assert s.games == (0, 1)


def test_advantage_deuce_and_back():
    w = [0, 1, 0, 1, 0, 1]
    assert display_points(ADV, score_after(ADV, w)) == ("40", "40")
    assert display_points(ADV, score_after(ADV, w + [0])) == ("AD", "40")
    assert display_points(ADV, score_after(ADV, w + [0, 1])) == ("40", "40")
    assert score_after(ADV, w + [0, 0]).games == (1, 0)


def test_set_6_4():
    s = score_after(GOLDEN, games(6, 4))
    assert s.sets == ((6, 4),) and s.games == (0, 0)


def test_set_continues_at_6_5_then_7_5():
    assert score_after(GOLDEN, games(6, 5)).sets == ()
    assert score_after(GOLDEN, games(7, 5)).sets == ((7, 5),)


def test_tiebreak_at_6_6_wins_7_6():
    w = games(6, 6)
    assert score_after(GOLDEN, w).mode == "tiebreak"
    s = score_after(GOLDEN, w + [0] * 7)
    assert s.sets == ((7, 6),)


def test_tiebreak_needs_two_clear():
    w = games(6, 6) + [0] * 6 + [1] * 6
    assert score_after(GOLDEN, w).sets == ()
    s = score_after(GOLDEN, w + [0, 0])
    assert s.sets == ((7, 6),)


def test_match_won_in_two_sets():
    s = score_after(GOLDEN, games(6, 0) + games(6, 0))
    assert s.winner == 0 and s.sets == ((6, 0), (6, 0))


def test_match_goes_to_third_set():
    s = score_after(GOLDEN, games(6, 0) + games(0, 6))
    assert s.winner is None and s.sets == ((6, 0), (0, 6))


def test_super_tiebreak_replaces_third_set():
    w = games(6, 0) + games(0, 6)
    s = score_after(SUPER, w)
    assert s.mode == "super_tiebreak"
    s = score_after(SUPER, w + [1] * 10)
    assert s.winner == 1 and s.sets[-1] == (0, 10)


def test_super_tiebreak_needs_two_clear():
    w = games(6, 0) + games(0, 6) + [0] * 9 + [1] * 9
    assert score_after(SUPER, w + [0]).winner is None
    assert score_after(SUPER, w + [0, 0]).winner == 0


def test_point_after_match_over_raises():
    with pytest.raises(ValueError):
        score_after(GOLDEN, games(6, 0) + games(6, 0) + [0])


def test_match_undo_recomputes():
    m = Match(GOLDEN)
    for _ in range(4):
        m.point_won(0)
    assert m.score().games == (1, 0)
    m.undo()
    assert m.score().games == (0, 0) and m.score().points == (3, 0)


def test_match_rejects_point_after_end_without_changing_state():
    m = Match(GOLDEN)
    for t in games(6, 0) + games(6, 0):
        m.point_won(t)
    with pytest.raises(ValueError):
        m.point_won(1)
    assert len(m.winners) == 48


def test_undo_with_no_points_raises():
    with pytest.raises(ValueError):
        Match(GOLDEN).undo()
