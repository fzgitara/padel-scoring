# Padel Auto-Scoring: Plan A (Tahap 0, 1, 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fondasi proyek: rule engine skor padel, format anotasi ground truth, dan kalibrasi lapangan dari 4 klik sudut.

**Architecture:** Paket Python `padel` di `src/padel/`. Rule engine murni (tanpa CV) menghitung skor dengan memutar ulang riwayat pemenang poin, sehingga undo/koreksi trivial. Kalibrasi memakai homografi OpenCV antara pixel dan koordinat lapangan 10 m x 20 m.

**Tech Stack:** Python 3.12, numpy, opencv-python, pytest, uv. Jalankan dengan `env -u PYTHONPATH uv run --isolated ...` (PYTHONPATH venv Hermes rusak).

**Spec:** `docs/superpowers/specs/2026-11-10-padel-auto-scoring-design.md`

## Cakupan dan batas

Plan ini hanya mencakup yang bisa dikerjakan dan diverifikasi sekarang:
- Tahap 1 (rule engine) penuh.
- Tahap 2 (kalibrasi lapangan) penuh.
- Tahap 0: format anotasi, loader, dan protokol rekaman. **Perekaman video dilakukan Cecha**, tidak bisa diotomasi.

Tahap 3-5 (deteksi pemain/bola, event, poin otomatis) **sengaja tidak ada di plan ini**. Pemilihan model, ambang, dan target akurasi bergantung pada rekaman nyata dari Tahap 0. Menulisnya sekarang berarti menebak. Plan B ditulis setelah rekaman dan anotasi ada.

## Global Constraints

- Python >= 3.12.
- Kode sederhana; tanpa fallback atau backward compatibility kecuali diminta.
- Lapangan 10 m x 20 m; net di y = 10; garis servis 6.95 m dari net; y = 0 adalah baseline terdekat kamera.
- Urutan sudut kalibrasi: near-left, near-right, far-right, far-left.
- Tim diberi indeks 0 dan 1.
- Semua pengujian dengan pytest; tidak ada klaim tanpa test yang lulus.

## Review Focus

Kondisi yang diminta spec tapi mudah terlewat; tiap baris punya test di task pemiliknya:
1. Poin ditambahkan setelah match selesai: error jelas, state tidak berubah (Task 1).
2. Undo tanpa poin: error jelas, bukan crash tak jelas (Task 1).
3. Operator mengklik sudut dalam urutan salah atau 4 titik sama: ditolak dengan pesan jelas (Task 3).
4. Titik di luar lapangan (bola out) tidak dipotong ke batas lapangan (Task 3).
5. File anotasi kosong, waktu tidak naik, atau pemenang bukan 0/1 (Task 2).

Di luar plan ini dan perlu keputusan Cecha sebelum eksekusi: `golden_point`, `sets_to_win`, `deciding_set_super_tiebreak` adalah argumen **wajib** pada `Rules` (tanpa default) karena aturan klub belum dikonfirmasi (spec bagian 8). Test memakai tiga konfigurasi eksplisit.

## File Structure

- `pyproject.toml`: metadata, dependensi, konfigurasi pytest.
- `src/padel/__init__.py`: kosong.
- `src/padel/rules.py`: `Rules`, `Score`, `score_after`, `display_points`, `Match`.
- `src/padel/annotations.py`: `load_points`, `final_score`.
- `src/padel/calibration.py`: `Calibration`, `court_lines`, `draw_court`.
- `src/padel/pick_corners.py`: CLI klik 4 sudut pada frame video.
- `tests/test_rules.py`, `tests/test_annotations.py`, `tests/test_calibration.py`.
- `docs/recording-protocol.md`: cara merekam dan menganotasi.

---

### Task 1: Scaffold dan rule engine

**Files:**
- Create: `pyproject.toml`, `src/padel/__init__.py`, `src/padel/rules.py`
- Test: `tests/test_rules.py`

**Interfaces:**
- Produces: `Rules(golden_point: bool, sets_to_win: int, deciding_set_super_tiebreak: bool)`; `score_after(rules, winners: list[int]) -> Score`; `display_points(rules, score) -> tuple[str, str]`; `Match(rules)` dengan `point_won(team)`, `undo()`, `score()`, atribut `winners`.

- [ ] **Step 1: Scaffold**

`pyproject.toml`:
```toml
[project]
name = "padel"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["numpy", "opencv-python"]

[dependency-groups]
dev = ["pytest"]

[tool.pytest.ini_options]
pythonpath = ["src"]
```
Buat `src/padel/__init__.py` kosong dan `tests/` kosong.

- [ ] **Step 2: Tulis test**

`tests/test_rules.py`:
```python
import pytest
from padel.rules import Match, Rules, display_points, score_after

GOLDEN = Rules(golden_point=True, sets_to_win=2, deciding_set_super_tiebreak=False)
ADV = Rules(golden_point=False, sets_to_win=2, deciding_set_super_tiebreak=False)
SUPER = Rules(golden_point=True, sets_to_win=2, deciding_set_super_tiebreak=True)


def game(team):
    return [team] * 4


def games(a, b):
    out = []
    for _ in range(min(a, b)):
        out += game(0) + game(1)
    out += game(0) * (a - min(a, b)) + game(1) * (b - min(a, b))
    return out


def test_game_to_love():
    s = score_after(GOLDEN, game(0))
    assert s.games == (1, 0) and s.points == (0, 0)


def test_golden_point_decides_at_40_40():
    s = score_after(GOLDEN, [0, 1, 0, 1, 0, 1])
    assert display_points(GOLDEN, s) == ("40", "40")
    s = score_after(GOLDEN, [0, 1, 0, 1, 0, 1, 1])
    assert s.games == (0, 1)


def test_advantage_deuce_and_back():
    w = [0, 1, 0, 1, 0, 1]
    assert display_points(ADV, score_after(ADV, w)) == ("40", "40")
    assert display_points(ADV, score_after(ADV, w + [0])) == ("AD", "40")
    assert display_points(ADV, score_after(ADV, w + [0, 1])) == ("40", "40")
    assert score_after(ADV, w + [0, 0]).games == (1, 0)


def test_set_6_4():
    s = score_after(GOLDEN, games(6, 4))
    assert s.sets == ((6, 4),) and s.games == (0, 0)


def test_set_continues_at_6_5_then_7_5():
    assert score_after(GOLDEN, games(6, 5)).sets == ()
    assert score_after(GOLDEN, games(7, 5)).sets == ((7, 5),)


def test_tiebreak_at_6_6_wins_7_6():
    w = games(6, 6)
    assert score_after(GOLDEN, w).mode == "tiebreak"
    s = score_after(GOLDEN, w + [0] * 7)
    assert s.sets == ((7, 6),)


def test_tiebreak_needs_two_clear():
    w = games(6, 6) + [0] * 6 + [1] * 6
    assert score_after(GOLDEN, w).sets == ()
    s = score_after(GOLDEN, w + [0, 0])
    assert s.sets == ((7, 6),)


def test_match_won_in_two_sets():
    s = score_after(GOLDEN, games(6, 0) + games(6, 0))
    assert s.winner == 0 and s.sets == ((6, 0), (6, 0))


def test_match_goes_to_third_set():
    s = score_after(GOLDEN, games(6, 0) + games(0, 6))
    assert s.winner is None and s.sets == ((6, 0), (0, 6))


def test_super_tiebreak_replaces_third_set():
    w = games(6, 0) + games(0, 6)
    s = score_after(SUPER, w)
    assert s.mode == "super_tiebreak"
    s = score_after(SUPER, w + [1] * 10)
    assert s.winner == 1 and s.sets[-1] == (0, 10)


def test_super_tiebreak_needs_two_clear():
    w = games(6, 0) + games(0, 6) + [0] * 9 + [1] * 9
    assert score_after(SUPER, w + [0]).winner is None
    assert score_after(SUPER, w + [0, 0]).winner == 0


def test_point_after_match_over_raises():
    with pytest.raises(ValueError):
        score_after(GOLDEN, games(6, 0) + games(6, 0) + [0])


def test_match_undo_recomputes():
    m = Match(GOLDEN)
    for _ in range(4):
        m.point_won(0)
    assert m.score().games == (1, 0)
    m.undo()
    assert m.score().games == (0, 0) and m.score().points == (3, 0)


def test_match_rejects_point_after_end_without_changing_state():
    m = Match(GOLDEN)
    for t in games(6, 0) + games(6, 0):
        m.point_won(t)
    with pytest.raises(ValueError):
        m.point_won(1)
    assert len(m.winners) == 48


def test_undo_with_no_points_raises():
    with pytest.raises(ValueError):
        Match(GOLDEN).undo()
```

- [ ] **Step 3: Jalankan, pastikan gagal**

Run: `env -u PYTHONPATH uv run --isolated pytest tests/test_rules.py -q`
Expected: FAIL/ERROR, `ModuleNotFoundError: padel.rules`.

- [ ] **Step 4: Implementasi**

`src/padel/rules.py`:
```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    golden_point: bool
    sets_to_win: int
    deciding_set_super_tiebreak: bool


@dataclass(frozen=True)
class Score:
    sets: tuple[tuple[int, int], ...]
    games: tuple[int, int]
    points: tuple[int, int]
    mode: str  # "game", "tiebreak", "super_tiebreak"
    winner: int | None


def _mode(rules, set_wins, games):
    if set_wins[0] == rules.sets_to_win - 1 and set_wins[1] == rules.sets_to_win - 1:
        if rules.deciding_set_super_tiebreak:
            return "super_tiebreak"
    if games == [6, 6]:
        return "tiebreak"
    return "game"


def _game_won(rules, mode, points, team):
    mine, theirs = points[team], points[1 - team]
    if mode == "super_tiebreak":
        return mine >= 10 and mine - theirs >= 2
    if mode == "tiebreak":
        return mine >= 7 and mine - theirs >= 2
    if rules.golden_point:
        return mine >= 4
    return mine >= 4 and mine - theirs >= 2


def score_after(rules, winners):
    sets, set_wins = [], [0, 0]
    games, points = [0, 0], [0, 0]
    winner = None
    for team in winners:
        if winner is not None:
            raise ValueError("match already over")
        mode = _mode(rules, set_wins, games)
        points[team] += 1
        if not _game_won(rules, mode, points, team):
            continue
        if mode == "super_tiebreak":
            sets.append((points[0], points[1]))
            set_wins[team] += 1
            games = [0, 0]
        else:
            games[team] += 1
            mine, theirs = games[team], games[1 - team]
            if mine == 7 or (mine >= 6 and mine - theirs >= 2):
                sets.append((games[0], games[1]))
                set_wins[team] += 1
                games = [0, 0]
        points = [0, 0]
        if set_wins[team] == rules.sets_to_win:
            winner = team
    return Score(
        sets=tuple(sets),
        games=tuple(games),
        points=tuple(points),
        mode=_mode(rules, set_wins, games),
        winner=winner,
    )


def display_points(rules, score):
    if score.mode != "game":
        return (str(score.points[0]), str(score.points[1]))
    a, b = score.points
    labels = ["0", "15", "30", "40"]
    if a < 3 or b < 3 or rules.golden_point:
        return (labels[min(a, 3)], labels[min(b, 3)])
    if a == b:
        return ("40", "40")
    return ("AD", "40") if a > b else ("40", "AD")


class Match:
    def __init__(self, rules):
        self.rules = rules
        self.winners = []

    def point_won(self, team):
        score_after(self.rules, self.winners + [team])
        self.winners.append(team)

    def undo(self):
        if not self.winners:
            raise ValueError("no points to undo")
        self.winners.pop()

    def score(self):
        return score_after(self.rules, self.winners)
```

- [ ] **Step 5: Jalankan, pastikan lulus**

Run: `env -u PYTHONPATH uv run --isolated pytest tests/test_rules.py -q`
Expected: semua lulus (15 test).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src tests
git commit -m "feat: padel rule engine"
```

---

### Task 2: Format anotasi ground truth (Tahap 0)

**Files:**
- Create: `src/padel/annotations.py`, `docs/recording-protocol.md`
- Test: `tests/test_annotations.py`

**Interfaces:**
- Consumes: `Rules`, `score_after` dari Task 1.
- Produces: `load_points(path) -> list[tuple[float, int]]` (waktu detik dari awal video, tim pemenang); `final_score(rules, points) -> Score`.

- [ ] **Step 1: Tulis test**

`tests/test_annotations.py`:
```python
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
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `env -u PYTHONPATH uv run --isolated pytest tests/test_annotations.py -q`
Expected: ERROR, `ModuleNotFoundError: padel.annotations`.

- [ ] **Step 3: Implementasi**

`src/padel/annotations.py`:
```python
import csv

from padel.rules import score_after


def load_points(path):
    """CSV with header time_s,winner. winner is 0 or 1. Returns [(time_s, team)]."""
    points = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            time_s, team = float(row["time_s"]), int(row["winner"])
            if team not in (0, 1):
                raise ValueError(f"winner must be 0 or 1, got {team}")
            if points and time_s <= points[-1][0]:
                raise ValueError(f"time_s must increase, got {time_s} after {points[-1][0]}")
            points.append((time_s, team))
    return points


def final_score(rules, points):
    return score_after(rules, [team for _, team in points])
```

- [ ] **Step 4: Jalankan, pastikan lulus**

Run: `env -u PYTHONPATH uv run --isolated pytest tests/test_annotations.py -q`
Expected: 5 lulus.

- [ ] **Step 5: Tulis protokol rekaman**

`docs/recording-protocol.md`:
```markdown
# Protokol rekaman dan anotasi

## Merekam
- HP di tripod, **tidak digeser** selama satu rekaman. Tinggi dan posisi dicatat (foto setup).
- Di belakang salah satu baseline, setinggi mungkin, seluruh lapangan termasuk 4 sudut dan net terlihat.
- 1080p, 60 fps, orientasi landscape, kunci eksposur dan fokus jika bisa.
- Rekam 2-3 pertandingan (atau sesi 30+ menit) di cahaya berbeda jika memungkinkan. Simpan rekaman asli, jangan dikompres ulang.

## Menganotasi
- Satu file CSV per video, nama sama dengan video (`match1.mp4` -> `match1.csv`).
- Header: `time_s,winner`.
- `time_s`: detik sejak awal video saat poin berakhir. `winner`: 0 atau 1.
- Tim 0 adalah tim di sisi dekat kamera pada poin pertama (catat jika ganti sisi).
- Satu baris per poin, urut waktu.
```

- [ ] **Step 6: Commit**

```bash
git add src/padel/annotations.py tests/test_annotations.py docs/recording-protocol.md
git commit -m "feat: ground-truth point annotations and recording protocol"
```

---

### Task 3: Kalibrasi lapangan (math)

**Files:**
- Create: `src/padel/calibration.py`
- Test: `tests/test_calibration.py`

**Interfaces:**
- Produces: `Calibration(pixel_corners)` dengan `pixel_to_court(x, y) -> (float, float)`, `court_to_pixel(x, y)`, `save(path)`, `Calibration.load(path)`; `court_lines()`; `draw_court(frame, calibration) -> frame`; konstanta `COURT_CORNERS`, `COURT_WIDTH_M`, `COURT_LENGTH_M`.

- [ ] **Step 1: Tulis test**

`tests/test_calibration.py`:
```python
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
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `env -u PYTHONPATH uv run --isolated pytest tests/test_calibration.py -q`
Expected: ERROR, `ModuleNotFoundError: padel.calibration`.

- [ ] **Step 3: Implementasi**

`src/padel/calibration.py`:
```python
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


def _is_convex_quad(pixels):
    signs = []
    for i in range(4):
        a, b, c = pixels[i], pixels[(i + 1) % 4], pixels[(i + 2) % 4]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        signs.append(cross > 0)
        if cross == 0:
            return False
    return all(signs) or not any(signs)


class Calibration:
    def __init__(self, pixel_corners):
        pixels = np.array(pixel_corners, dtype=np.float32)
        if pixels.shape != (4, 2):
            raise ValueError("need exactly 4 corner points (x, y)")
        if not _is_convex_quad(pixels):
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
```

- [ ] **Step 4: Jalankan, pastikan lulus**

Run: `env -u PYTHONPATH uv run --isolated pytest -q`
Expected: semua test (rules, annotations, calibration) lulus, 30 test.

- [ ] **Step 5: Commit**

```bash
git add src/padel/calibration.py tests/test_calibration.py
git commit -m "feat: court calibration via homography"
```

---

### Task 4: CLI klik sudut lapangan

**Files:**
- Create: `src/padel/pick_corners.py`

**Interfaces:**
- Consumes: `Calibration`, `draw_court` dari Task 3.
- Produces: `python -m padel.pick_corners VIDEO OUT.json` menyimpan file JSON yang bisa dimuat `Calibration.load`.

GUI tidak dites otomatis; verifikasinya manual (Step 2).

- [ ] **Step 1: Implementasi**

`src/padel/pick_corners.py`:
```python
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
```

- [ ] **Step 2: Verifikasi manual**

Pakai rekaman Tahap 0 (atau video apa pun dengan lapangan terlihat).
Run: `env -u PYTHONPATH PYTHONPATH=src uv run --isolated python -m padel.pick_corners match1.mp4 calibration.json`
Expected: jendela menampilkan frame pertama; klik 4 sudut sesuai urutan; garis hijau (batas, net, garis servis) menempel pada garis asli lapangan; tekan `s`, file `calibration.json` tercipta. Klik urutan salah menampilkan pesan error, bukan crash.
Impor modul sudah dicek di scratch (`import ok`); jendela GUI belum pernah dijalankan.
Jika garis tidak menempel pada garis asli, laporkan; jangan lanjut ke Tahap 3.

- [ ] **Step 3: Commit**

```bash
git add src/padel/pick_corners.py
git commit -m "feat: CLI to click court corners and preview overlay"
```

---

## Self-Review

1. **Spec coverage:** Tahap 1 (Task 1), Tahap 2 (Task 3-4), Tahap 0 format dan protokol (Task 2). Perekaman video bukan tugas kode. Tahap 3-5 ditunda ke Plan B dengan alasan di bagian Cakupan. Penanganan kesalahan spec bagian 5 yang mencakup koreksi manual dan undo: ada di `Match.undo`; peringatan kamera bergeser dan klip keputusan AI belum ada, masuk Plan B.
2. **Placeholder scan:** tidak ada TBD; semua langkah punya kode atau perintah.
3. **Type consistency:** `Rules`, `score_after`, `Match`, `Calibration` konsisten di semua task. Kode dan test sudah dijalankan di direktori scratch sebelum dimasukkan ke plan: 30 test lulus.
4. **Review Focus:** tiap butir punya test (undo kosong, poin setelah selesai, urutan sudut salah, titik luar lapangan, anotasi buruk).
5. **Catatan jujur:** Task 4 Step 2 memakai GUI yang tidak dites otomatis; hanya impor modul yang sudah dicek.
