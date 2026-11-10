import sys

import cv2

from padel.calibration import Calibration, draw_court

LABELS = ["near-left", "near-right", "far-right", "far-left"]


def main(video_path, out_path):
    ok, frame = cv2.VideoCapture(video_path).read()
    if not ok:
        raise SystemExit(f"cannot read a frame from {video_path}")
    points = []

    def on_click(event, x, y, *_):
        if event == cv2.EVENT_LBUTTONDOWN and len(points) < 4:
            points.append((x, y))

    cv2.namedWindow("calibrate")
    cv2.setMouseCallback("calibrate", on_click)
    while True:
        view = frame.copy()
        for p in points:
            cv2.circle(view, p, 6, (0, 0, 255), -1)
        if len(points) < 4:
            text = f"click {LABELS[len(points)]}   (r = reset, q = quit)"
        else:
            try:
                draw_court(view, Calibration(points))
                text = "s = save, r = reset, q = quit"
            except ValueError as e:
                text = f"{e}  (press r)"
        cv2.putText(view, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.imshow("calibrate", view)
        key = cv2.waitKey(30) & 0xFF
        if key == ord("q"):
            break
        if key == ord("r"):
            points.clear()
        if key == ord("s") and len(points) == 4:
            Calibration(points).save(out_path)
            print(f"saved {out_path}")
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
