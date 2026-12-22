"""Ball tracking on a short clip (about 5 s).

Distances are pixels in a 4K frame at 30 fps. Rescale them for other footage.
"""

import math
from typing import NamedTuple

STATIC_RADIUS = 12
STATIC_FRAMES = 20
MAX_SPEED = 160
MAX_GAP = 5
MAX_JOIN_GAP = 10
MIN_TRACK_POINTS = 4
MIN_TRACK_SPAN = 40


class Point(NamedTuple):
    frame: int
    x: float
    y: float


def remove_static(balls):
    """Drop balls that stay in one spot. balls is a list of (x, y) lists, one per frame."""

    def frames_seen(point):
        return sum(any(math.dist(point, other) < STATIC_RADIUS for other in frame) for frame in balls)

    return [[p for p in frame if frames_seen(p) < STATIC_FRAMES] for frame in balls]


def _distance(a, b):
    return math.hypot(b.x - a.x, b.y - a.y)


def _next_point(track, frames, used):
    """Closest unused point to where constant velocity puts the ball."""
    a, b = track[-2], track[-1]
    dt = b.frame - a.frame
    vx, vy = (b.x - a.x) / dt, (b.y - a.y) / dt
    for frame in frames[b.frame + 1 : b.frame + 1 + MAX_GAP]:
        candidates = [p for p in frame if p not in used]
        if not candidates:
            continue
        gap = candidates[0].frame - b.frame
        expected = Point(b.frame + gap, b.x + vx * gap, b.y + vy * gap)
        nearest = min(candidates, key=lambda p: _distance(p, expected))
        if _distance(nearest, expected) <= 10 + 0.35 * math.hypot(vx, vy) * gap:
            return nearest
    return None


def _longest_track_from(start, frames, used):
    best = []
    for frame in frames[start.frame + 1 : start.frame + 3]:
        for second in frame:
            if second in used or _distance(start, second) > MAX_SPEED * (second.frame - start.frame):
                continue
            track = [start, second]
            while point := _next_point(track, frames, used):
                track.append(point)
            if len(track) > len(best):
                best = track
    return best


def link(balls):
    """Connect points that move consistently into tracks (lists of Point)."""
    frames = [[Point(i, x, y) for x, y in frame] for i, frame in enumerate(balls)]
    used, tracks = set(), []
    for frame in frames:
        for start in frame:
            if start in used:
                continue
            track = _longest_track_from(start, frames, used)
            if len(track) >= MIN_TRACK_POINTS and max(_distance(start, p) for p in track) >= MIN_TRACK_SPAN:
                used.update(track)
                tracks.append(track)
    return tracks


def _speed(track):
    return _distance(track[0], track[-1]) / (track[-1].frame - track[0].frame)


def join(tracks):
    """Merge tracks of one ball that were split by a bounce, a hit or missed detections."""
    joined = []
    for track in sorted(tracks, key=lambda t: t[0].frame):
        candidates = []
        for earlier in joined:
            gap = track[0].frame - earlier[-1].frame
            reach = 30 + 1.3 * gap * max(_speed(earlier[-4:]), _speed(track[:4]))
            if 0 < gap <= MAX_JOIN_GAP and _distance(earlier[-1], track[0]) <= reach:
                candidates.append(earlier)
        if candidates:
            min(candidates, key=lambda t: _distance(t[-1], track[0])).extend(track)
        else:
            joined.append(list(track))
    return joined


def _path_length(track):
    return sum(_distance(a, b) for a, b in zip(track, track[1:]))


def _is_on_player(track, people):
    """A slow track inside a person box is a pocket, shoe or logo."""
    inside = sum(
        any(x1 < p.x < x2 and y1 < p.y < y2 for x1, y1, x2, y2 in people[p.frame]) for p in track
    )
    mean_speed = _path_length(track) / (track[-1].frame - track[0].frame)
    return inside >= 0.8 * len(track) and mean_speed < 15


def track_ball(balls, people):
    """Tracks of the main ball, at most one at any time.

    balls: list of (x, y) per frame. people: list of (x1, y1, x2, y2) boxes per frame.
    """
    tracks = [t for t in join(link(remove_static(balls))) if not _is_on_player(t, people)]
    kept = []
    for track in sorted(tracks, key=_path_length, reverse=True):
        if all(track[-1].frame < k[0].frame or track[0].frame > k[-1].frame for k in kept):
            kept.append(track)
    return sorted(kept, key=lambda t: t[0].frame)


def _velocity(a, b):
    dt = b.frame - a.frame
    return (b.x - a.x) / dt, (b.y - a.y) / dt


def _in_racket_reach(point, boxes):
    """Around a player, except the lowest part of the box where the ball can bounce at the feet."""
    return any(
        x1 - 40 < point.x < x2 + 40 and y1 - 60 < point.y < y2 - 0.15 * (y2 - y1)
        for x1, y1, x2, y2 in boxes
    )


def find_bounces(track, people):
    """Points where the ball turns from falling to rising away from any player.

    A ball that drops off the net looks the same and is also returned.
    """
    turns = []
    for before, point, after in zip(track, track[2:], track[4:]):
        if after.frame - before.frame > 12:
            continue
        v1, v2 = _velocity(before, point), _velocity(point, after)
        change = math.dist(v1, v2)
        if change < max(8, 0.6 * math.hypot(*v1), 0.6 * math.hypot(*v2)):
            continue
        falls_then_rises = v1[1] > 3 and v2[1] < -1 and v1[0] * v2[0] >= -4
        turns.append((change, point, falls_then_rises and not _in_racket_reach(point, people[point.frame])))
    # Frames next to a turn look like weaker turns, so only the sharpest one nearby is judged.
    sharpest = []
    for _, point, is_bounce in sorted(turns, reverse=True):
        if all(abs(point.frame - other.frame) > 4 for other, _ in sharpest):
            sharpest.append((point, is_bounce))
    return sorted(point for point, is_bounce in sharpest if is_bounce)
