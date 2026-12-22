import numpy as np

from padel.ball import Point
from padel.render import BOUNCE_COLOR, TRACK_COLOR, draw

TRACK = [Point(0, 20, 50), Point(1, 100, 50), Point(2, 180, 50)]


def drawn(frame_index, bounces=()):
    return draw(np.zeros((100, 200, 3), np.uint8), frame_index, [TRACK], list(bounces))


def has_color(image, color):
    return bool((image == color).all(axis=-1).any())


def test_track_is_drawn_only_up_to_the_current_frame():
    image = drawn(1)
    assert has_color(image[:, 40:80], TRACK_COLOR)
    assert not has_color(image[:, 130:], TRACK_COLOR)


def test_bounce_appears_when_it_happens():
    assert not has_color(drawn(0, [TRACK[1]]), BOUNCE_COLOR)
    assert has_color(drawn(1, [TRACK[1]]), BOUNCE_COLOR)
