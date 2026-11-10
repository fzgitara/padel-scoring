import json

import cv2
import numpy as np

COURT_WIDTH_M = 10.0
COURT_LENGTH_M = 20.0
SERVICE_LINE_FROM_NET_M = 6.95

# near-left, near-right, far-right, far-left; y=0 is the baseline closest to the camera
COURT_CORNERS = np.array(
    [[0, 0], [COURT_WIDTH_M, 0], [COURT_WIDTH_M, COURT_LENGTH_M], [0, COURT_LENGTH_M]],
    dtype=np.float32,
)


def _is_convex_quad_in_order(pixels):
    # image y points down, so near-left -> near-right -> far-right -> far-left turns the same way at every corner
    for i in range(4):
        a, b, c = pixels[i], pixels[(i + 1) % 4], pixels[(i + 2) % 4]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cross >= 0:
            return False
    return True


class Calibration:
    def __init__(self, pixel_corners):
        pixels = np.array(pixel_corners, dtype=np.float32)
        if pixels.shape != (4, 2):
            raise ValueError("need exactly 4 corner points (x, y)")
        if not _is_convex_quad_in_order(pixels):
            raise ValueError("corners must form a convex quadrilateral, in order near-left, near-right, far-right, far-left")
        self.pixel_corners = pixels
        self._to_court = cv2.getPerspectiveTransform(pixels, COURT_CORNERS)
        self._to_pixel = cv2.getPerspectiveTransform(COURT_CORNERS, pixels)

    def pixel_to_court(self, x, y):
        out = cv2.perspectiveTransform(np.array([[[x, y]]], dtype=np.float32), self._to_court)
        return float(out[0, 0, 0]), float(out[0, 0, 1])

    def court_to_pixel(self, x, y):
        out = cv2.perspectiveTransform(np.array([[[x, y]]], dtype=np.float32), self._to_pixel)
        return float(out[0, 0, 0]), float(out[0, 0, 1])

    def save(self, path):
        with open(path, "w") as f:
            json.dump({"pixel_corners": self.pixel_corners.tolist()}, f)

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls(json.load(f)["pixel_corners"])


def court_lines():
    net = COURT_LENGTH_M / 2
    near_service = net - SERVICE_LINE_FROM_NET_M
    far_service = net + SERVICE_LINE_FROM_NET_M
    w = COURT_WIDTH_M
    return [
        ((0, 0), (w, 0)), ((w, 0), (w, COURT_LENGTH_M)),
        ((w, COURT_LENGTH_M), (0, COURT_LENGTH_M)), ((0, COURT_LENGTH_M), (0, 0)),
        ((0, net), (w, net)),
        ((0, near_service), (w, near_service)), ((0, far_service), (w, far_service)),
        ((w / 2, near_service), (w / 2, far_service)),
    ]


def draw_court(frame, calibration):
    for a, b in court_lines():
        pa = tuple(int(v) for v in calibration.court_to_pixel(*a))
        pb = tuple(int(v) for v in calibration.court_to_pixel(*b))
        cv2.line(frame, pa, pb, (0, 255, 0), 2)
    return frame
