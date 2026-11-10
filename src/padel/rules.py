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
