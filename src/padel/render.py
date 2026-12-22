"""Draw the tracked ball and its bounces on a clip, at half speed."""

import json
import sys

import cv2

from padel.ball import find_bounces, track_ball

TRACK_COLOR = (0, 255, 255)
BOUNCE_COLOR = (0, 0, 255)
TRAIL_FRAMES = 40
BOUNCE_FRAMES = 25


def draw(frame, index, tracks, bounces):
    size = max(frame.shape[:2]) // 400 + 1
    for track in tracks:
        trail = [(round(p.x), round(p.y)) for p in track if index - TRAIL_FRAMES <= p.frame <= index]
        for a, b in zip(trail, trail[1:]):
            cv2.line(frame, a, b, TRACK_COLOR, size)
    for p in bounces:
        if p.frame <= index < p.frame + BOUNCE_FRAMES:
            cv2.circle(frame, (round(p.x), round(p.y)), 5 * size, BOUNCE_COLOR, size)
    return frame


def main(video_path, clip_path, out_path):
    with open(clip_path) as f:
        clip = json.load(f)
    tracks = track_ball(clip["balls"], clip["people"])
    bounces = [p for track in tracks for p in find_bounces(track, clip["people"])]
    video = cv2.VideoCapture(video_path)
    video.set(cv2.CAP_PROP_POS_FRAMES, clip["start_frame"])
    fps = video.get(cv2.CAP_PROP_FPS)
    writer = None
    for index in range(len(clip["balls"])):
        ok, frame = video.read()
        if not ok:
            raise SystemExit(f"cannot read frame {index} of the clip from {video_path}")
        if writer is None:
            height, width = frame.shape[:2]
            writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"avc1"), fps / 2, (width, height))
        writer.write(draw(frame, index, tracks, bounces))
    writer.release()
    print(f"saved {out_path}, bounces at frames {[p.frame for p in bounces]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
