import pytest
from padel.calibration import COURT_CORNERS, Calibration, court_lines

PIXELS = [(300, 900), (1620, 900), (1300, 200), (620, 200)]


def test_corners_map_to_pixels():
    cal = Calibration(PIXELS)
    for court, pixel in zip(COURT_CORNERS, PIXELS):
        x, y = cal.court_to_pixel(float(court[0]), float(court[1]))
        assert (x, y) == pytest.approx(pixel, abs=0.5)


def test_round_trip():
    cal = Calibration(PIXELS)
    for p in [(2.0, 3.0), (5.0, 10.0), (9.0, 17.5)]:
        assert cal.pixel_to_court(*cal.court_to_pixel(*p)) == pytest.approx(p, abs=1e-3)


def test_center_line_is_vertical_in_symmetric_view():
    cal = Calibration(PIXELS)
    x, _ = cal.court_to_pixel(5.0, 10.0)
    assert x == pytest.approx(960, abs=0.5)


def test_net_is_between_baselines_in_image():
    cal = Calibration(PIXELS)
    _, y = cal.court_to_pixel(5.0, 10.0)
    assert 200 < y < 900


def test_wrong_corner_count_raises():
    with pytest.raises(ValueError):
        Calibration(PIXELS[:3])


def test_save_load(tmp_path):
    path = tmp_path / "cal.json"
    Calibration(PIXELS).save(path)
    cal = Calibration.load(path)
    assert cal.pixel_to_court(960, 900) == pytest.approx((5.0, 0.0), abs=1e-3)


def test_court_lines_service_line_distance():
    lines = court_lines()
    ys = {a[1] for a, _ in lines}
    assert 10 - 6.95 in ys and 10 + 6.95 in ys


def test_corners_in_wrong_order_raise():
    with pytest.raises(ValueError):
        Calibration([PIXELS[0], PIXELS[2], PIXELS[1], PIXELS[3]])


def test_identical_corners_raise():
    with pytest.raises(ValueError):
        Calibration([(100, 100)] * 4)


def test_point_outside_court_is_not_clamped():
    cal = Calibration(PIXELS)
    x, y = cal.pixel_to_court(100, 950)
    assert x < 0 and y < 0


def test_reversed_corner_order_raises():
    near_left, near_right, far_right, far_left = PIXELS
    with pytest.raises(ValueError):
        Calibration([near_left, far_left, far_right, near_right])
    with pytest.raises(ValueError):
        Calibration([near_right, near_left, far_left, far_right])
