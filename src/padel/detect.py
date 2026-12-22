"""Detect balls and people in a short clip of a video and save them as JSON.

Needs ultralytics, which is not a project dependency (see README).
"""

import json
import sys

import cv2

PERSON, BALL = 0, 32  # COCO classes
MIN_BALL_CONFIDENCE = 0.1  # low on purpose, padel.ball filters false detections
MIN_PERSON_CONFIDENCE = 0.4


def split(boxes):
    """(class, confidence, (x1, y1, x2, y2)) boxes -> ball centres and person boxes."""
    balls = [((x1 + x2) / 2, (y1 + y2) / 2) for c, _, (x1, y1, x2, y2) in boxes if c == BALL]
    people = [box for c, confidence, box in boxes if c == PERSON and confidence >= MIN_PERSON_CONFIDENCE]
    return balls, people


def main(video_path, start_s, seconds, out_path):
    from ultralytics import YOLO

    model = YOLO("yolo11m.pt")
    video = cv2.VideoCapture(video_path)
    fps = video.get(cv2.CAP_PROP_FPS)
    start_frame = int(start_s * fps)
    video.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    balls, people = [], []
    for _ in range(int(seconds * fps)):
        ok, frame = video.read()
        if not ok:
            break
        found = model.predict(
            frame, imgsz=1920, conf=MIN_BALL_CONFIDENCE, classes=[PERSON, BALL], verbose=False
        )[0].boxes
        frame_balls, frame_people = split(zip(found.cls.tolist(), found.conf.tolist(), found.xyxy.tolist()))
        balls.append(frame_balls)
        people.append(frame_people)
    if not balls:
        raise SystemExit(f"cannot read frames from {video_path} at {start_s} s")
    with open(out_path, "w") as f:
        json.dump({"start_frame": start_frame, "balls": balls, "people": people}, f)
    print(f"saved {len(balls)} frames to {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
