from padel.detect import split


def test_ball_becomes_its_centre_and_person_stays_a_box():
    boxes = [(32, 0.2, (10, 20, 30, 60)), (0, 0.9, (100, 100, 200, 400))]
    assert split(boxes) == ([(20, 40)], [(100, 100, 200, 400)])


def test_uncertain_person_is_dropped():
    assert split([(0, 0.3, (100, 100, 200, 400))]) == ([], [])
