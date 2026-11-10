import pytest
from padel.annotations import final_score, load_points
from padel.rules import Rules

RULES = Rules(golden_point=True, sets_to_win=2, deciding_set_super_tiebreak=False)


def write(tmp_path, text):
    path = tmp_path / "points.csv"
    path.write_text(text)
    return path


def test_load_points(tmp_path):
    path = write(tmp_path, "time_s,winner\n12.5,0\n40.0,1\n")
    assert load_points(path) == [(12.5, 0), (40.0, 1)]


def test_rejects_bad_winner(tmp_path):
    with pytest.raises(ValueError):
        load_points(write(tmp_path, "time_s,winner\n1.0,2\n"))


def test_rejects_non_increasing_time(tmp_path):
    with pytest.raises(ValueError):
        load_points(write(tmp_path, "time_s,winner\n5.0,0\n5.0,1\n"))


def test_final_score_from_points(tmp_path):
    rows = "".join(f"{i + 1}.0,0\n" for i in range(4))
    path = write(tmp_path, "time_s,winner\n" + rows)
    assert final_score(RULES, load_points(path)).games == (1, 0)


def test_empty_file_gives_no_points(tmp_path):
    assert load_points(write(tmp_path, "time_s,winner\n")) == []
