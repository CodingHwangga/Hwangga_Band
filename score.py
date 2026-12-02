POINTS = {"PERFECT": 300, "GREAT": 200, "GOOD": 100, "HOLD OK": 200}
HYPE_GAIN = {"PERFECT": 3, "GREAT": 2, "GOOD": 1, "HOLD OK": 2}
HYPE_LOSS = 8
HYPE_START = 50
EMPTY_LOSS = 2        # 헛누름(노트가 없는데 누름) 감점

class Score:
    def __init__(self, notes):
        # 전부 PERFECT + 롱노트 전부 성공했을 때의 점수
        self.best = POINTS["PERFECT"] * len(notes)
        self.best += POINTS["HOLD OK"] * sum(1 for n in notes if n["type"] == "hold")
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.hype = HYPE_START
        self.counts = {"PERFECT": 0, "GREAT": 0, "GOOD": 0, "MISS": 0, "HOLD OK": 0}

    def add(self, j):
        if j in ("MISS", "BREAK"):            # BREAK도 MISS로 셈
            self.counts["MISS"] += 1
            self.combo = 0
            self.hype = max(0, self.hype - HYPE_LOSS)
            return
        self.counts[j] += 1
        self.score += POINTS[j]
        self.combo += 1
        self.max_combo = max(self.max_combo, self.combo)
        self.hype = min(100, self.hype + HYPE_GAIN[j])

    def failed(self):
        return self.hype <= 0

    def accuracy(self):
        return self.score / self.best if self.best else 0

    def rank(self):
        a = self.accuracy()
        if a >= 0.95: return "S"
        if a >= 0.85: return "A"
        if a >= 0.70: return "B"
        return "C"

    def empty(self):
        """헛누름: 점수·콤보는 그대로, HYPE만 조금 깎음"""
        self.hype = max(0, self.hype - EMPTY_LOSS)