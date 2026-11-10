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
