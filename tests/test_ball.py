from padel import ball


def flight(start, end, x0=500, y0=500, vx=20, vy=5):
    """Points of a ball moving in a straight line, keyed by frame."""
    return {f: (x0 + vx * (f - start), y0 + vy * (f - start)) for f in range(start, end)}


def clip(length, *paths):
    return [[path[f] for path in paths if f in path] for f in range(length)]


def test_static_ball_is_removed_and_moving_ball_kept():
    lying = {f: (900, 900) for f in range(30)}
    moving = flight(0, 30)
    assert ball.remove_static(clip(30, lying, moving)) == clip(30, moving)


def test_link_follows_ball_across_missing_frames():
    moving = flight(0, 20)
    for f in (8, 9, 10):
        del moving[f]
    tracks = ball.link(clip(20, moving))
    assert [[p.frame for p in t] for t in tracks] == [sorted(moving)]


def test_link_ignores_scattered_false_detections():
    noise = {0: (100, 100), 3: (3000, 200), 6: (700, 1900), 9: (2000, 1000)}
    assert ball.link(clip(10, noise)) == []


def test_link_ignores_two_false_detections_close_in_time():
    assert ball.link(clip(10, {0: (100, 100), 1: (200, 100)})) == []


def test_link_ignores_jitter_that_goes_nowhere():
    jitter = {f: (500 + 5 * (f % 2), 500) for f in range(10)}
    assert ball.link(clip(10, jitter)) == []


def test_link_keeps_two_balls_apart():
    a, b = flight(0, 10), flight(0, 10, x0=2000, y0=1500, vx=-20)
    tracks = ball.link(clip(10, a, b))
    assert sorted([(p.x, p.y) for p in t] for t in tracks) == sorted([list(a.values()), list(b.values())])


def points(path):
    return [ball.Point(f, x, y) for f, (x, y) in path.items()]


def test_join_connects_tracks_around_a_change_of_direction():
    down = points(flight(0, 10, vy=20))
    up = points(flight(12, 22, x0=740, y0=700, vy=-20))
    assert ball.join([down, up]) == [down + up]


def test_join_keeps_tracks_with_a_long_gap_apart():
    first, later = points(flight(0, 10)), points(flight(40, 50))
    assert ball.join([first, later]) == [first, later]


def test_join_keeps_tracks_that_are_too_far_away_apart():
    first, far = points(flight(0, 10)), points(flight(12, 22, x0=3000))
    assert ball.join([first, far]) == [first, far]


PLAYER = (400, 400, 700, 1000)


def test_slow_object_on_a_player_is_not_tracked():
    shoe = flight(0, 15, x0=450, y0=900, vx=5, vy=0)
    assert ball.track_ball(clip(15, shoe), [[PLAYER]] * 15) == []


def test_fast_ball_in_front_of_a_player_is_tracked():
    smash = flight(0, 6, x0=420, y0=450, vx=40, vy=40)
    assert ball.track_ball(clip(6, smash), [[PLAYER]] * 6) == [points(smash)]


def test_only_the_ball_that_travels_furthest_is_kept_at_a_time():
    rally, rolling = flight(0, 20, vx=60), flight(5, 15, x0=2000, y0=1800, vx=8, vy=0)
    assert ball.track_ball(clip(20, rally, rolling), [[]] * 20) == [points(rally)]


def test_balls_at_different_times_are_all_kept_in_order():
    first, second = flight(0, 10), flight(30, 45, x0=2000)
    assert ball.track_ball(clip(45, first, second), [[]] * 45) == [points(first), points(second)]


def turn(vx_before=20, vx_after=20, vy_before=30, vy_after=-20):
    """Ball that changes velocity at frame 10. Positive vy is down."""
    down = flight(0, 11, vx=vx_before, vy=vy_before)
    x, y = down[10]
    return points(down | flight(11, 21, x0=x + vx_after, y0=y + vy_after, vx=vx_after, vy=vy_after))


NOBODY = [[]] * 21


def test_bounce_is_found_at_the_lowest_point():
    track = turn()
    assert ball.find_bounces(track, NOBODY) == [track[10]]


def test_small_wobble_is_not_a_bounce():
    assert ball.find_bounces(turn(vx_before=0, vx_after=0, vy_before=4, vy_after=-2), NOBODY) == []


def test_slight_deflection_of_a_fast_ball_is_not_a_bounce():
    track = turn(vx_before=60, vx_after=60, vy_before=5, vy_after=-5)
    assert ball.find_bounces(track, NOBODY) == []


def test_rising_ball_sent_down_is_not_a_bounce():
    assert ball.find_bounces(turn(vy_before=-30, vy_after=20), NOBODY) == []


def test_turn_with_most_frames_missing_is_not_judged():
    track = [p for p in turn() if p.frame in (0, 1, 2, 10, 18, 19, 20)]
    assert ball.find_bounces(track, NOBODY) == []


def test_ball_sent_back_horizontally_is_not_a_bounce():
    assert ball.find_bounces(turn(vx_after=-20), NOBODY) == []


def test_lob_over_its_top_is_not_a_bounce():
    lob = [ball.Point(f, 500 + 20 * f, 500 + 3 * (f - 10) ** 2) for f in range(21)]
    assert ball.find_bounces(lob, NOBODY) == []


def test_turn_next_to_a_player_is_not_a_bounce():
    x, y = turn()[10][1:]
    player = (x - 100, y - 200, x + 100, y + 400)
    assert ball.find_bounces(turn(), [[player]] * 21) == []


def test_bounce_at_a_players_feet_is_kept():
    track = turn()
    x, y = track[10][1:]
    player = (x - 100, y - 600, x + 100, y + 10)
    assert ball.find_bounces(track, [[player]] * 21) == [track[10]]
