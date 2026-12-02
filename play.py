"""게임 한 판(플레이 화면): 채보 불러오기, 판정, 롱노트, 놓친 노트, 그리기"""
import os, json, time
from display import WIDTH, HEIGHT
from graphics import arrow, COLORS, LANE_NAMES
from chart import make_chart
from score import Score
from stages import STAGES
from scenery import make_stage_bgs
import audio
from ui import (disp, controls, img, draw, small, mid, big,
                WHITE, YELLOW, GREEN, RED, lighter, darker, text_c)

from stages import STAGES, SECRET
ALL_STAGES = STAGES + [SECRET]        # 번호로 찾을 때: 0~4 보통 무대, 5 비밀 무대
SONG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "songs")

# ========== 게임 설정 ==========
RECEPTOR_Y = 52
HOLD_GRACE = 0.25
CALL_CENTER = (120, 165)
CALL_R = 20
CALL_APPROACH = 1.0
SONG_LENGTH = 30          # 곡 파일이 없을 때 랜덤 채보 길이

WIN = {"PERFECT": 0.08, "GREAT": 0.13, "GOOD": 0.18}
JUDGE_COLOR = {"PERFECT": YELLOW, "GREAT": GREEN, "GOOD": (0, 200, 255),
               "MISS": RED, "HOLD OK": WHITE, "BREAK": RED}

def judge(err):
    e = abs(err)
    if e <= WIN["PERFECT"]: return "PERFECT"
    if e <= WIN["GREAT"]: return "GREAT"
    if e <= WIN["GOOD"]: return "GOOD"
    return None

def load_chart(stage_idx):
    """songs/chart_테마.json 이 있으면 그 채보+곡, 없으면 예전처럼 랜덤 채보(소리 없음)"""
    stg = ALL_STAGES[stage_idx]
    path = os.path.join(SONG_DIR, f"chart_{stg['theme']}.json")
    if os.path.exists(path):
        with open(path) as f:
            c = json.load(f)
        for n in c["notes"]:
            n["hit"] = None                         # json에는 판정 칸이 없어서 추가
        song = os.path.join(SONG_DIR, c["song"])
        return {"notes": c["notes"], "song": song if os.path.exists(song) else None,
                "bpm": c["bpm"], "beat0": c["beat0"], "length": c["length"]}
    notes = make_chart(stg["bpm"], SONG_LENGTH, seed=stage_idx + 1,
                       eighth=stg["eighth"], hold=stg["hold"], call=stg["call"])
    return {"notes": notes, "song": None, "bpm": stg["bpm"], "beat0": 0.0, "length": 0}

class Play:
    def __init__(self, stage_idx, offset=0.0):
        self.idx = stage_idx
        self.stg = ALL_STAGES[stage_idx]
        self.scroll = self.stg["scroll"]                       # 무대가 속도를 정함
        self.px_per_sec = (HEIGHT + 20 - RECEPTOR_Y) / self.scroll
        self.offset = offset                                  # 소리 지연 (싱크 조절 값)
        self.bad = [-9.0] * 4                                  # 헛누름한 시각 (판정선을 빨갛게)

        c = load_chart(stage_idx)
        self.notes, self.song = c["notes"], c["song"]
        self.bpm, self.beat0 = c["bpm"], c["beat0"]
        last = max(n.get("end", n["t"]) for n in self.notes) + 1.0
        self.end_time = max(last, c["length"]) if self.song else last   # 곡이 있으면 곡 끝까지

        self.bgs = make_stage_bgs(stage_idx, self.stg["theme"], RECEPTOR_Y)
        self.sc = Score(self.notes)
        self.last_judge, self.last_judge_t = "", -9
        self.flash = [-9.0] * 4
        self.holding = []

    # ---------- 한 판 진행 ----------
    def run(self):
        """끝까지 하면 Score, 중간에 B를 누르면 None"""
        controls.just_pressed()                                # 전에 눌린 것 비우기
        start = audio.play(self.song) if self.song else time.monotonic()
        try:
            while True:
                t = time.monotonic() - start - self.offset     # 음악 기준 시간
                for name, press_t in controls.just_pressed():
                    if name == "B":
                        return None
                    self.on_press(name, press_t - start - self.offset, t)
                held = controls.pressed()
                self.update_holds(held, t)
                self.check_misses(t)
                if t > self.end_time or self.sc.failed():
                    return self.sc
                self.draw_frame(t, held)
        finally:
            audio.stop()                                       # 어떻게 끝나든 음악 끄기

    def show(self, j, t):
        self.last_judge, self.last_judge_t = j, t

    def y_of(self, note_t, t):
        return RECEPTOR_Y + (note_t - t) * self.px_per_sec

    # ---------- ① 눌린 순간 판정 ----------
    # ---------- ① 눌린 순간 판정 ----------
    def on_press(self, name, pt, t):
        if name == "A":                                        # 호응 노트
            for n in self.notes:
                if n["hit"] is None and n["type"] == "call":
                    j = judge(pt - n["t"])
                    if j:
                        n["hit"] = j
                        self.sc.add(j)
                        self.show(j, t)
                        return
            self.sc.empty()                                    # 맞힌 호응 노트가 없으면 헛누름
            return
        if name not in LANE_NAMES:
            return
        lane = LANE_NAMES.index(name)
        self.flash[lane] = t
        for n in self.notes:
            if n["hit"] is None and n["lane"] == lane:
                j = judge(pt - n["t"])
                if j:
                    n["hit"] = j
                    self.sc.add(j)
                    self.show(j, t)
                    if n["type"] == "hold":
                        n["last_on"] = t
                        self.holding.append(n)
                    return
        self.sc.empty()                                        # 맞힌 노트가 없으면 헛누름
        self.bad[lane] = t

    # ---------- ② 롱노트 유지 확인 ----------
    def update_holds(self, held, t):
        for n in self.holding[:]:
            if LANE_NAMES[n["lane"]] in held:
                n["last_on"] = t
            if t >= n["end"]:
                self.sc.add("HOLD OK")
                self.show("HOLD OK", t)
                self.holding.remove(n)
            elif t - n["last_on"] > HOLD_GRACE:
                self.sc.add("BREAK")
                self.show("BREAK", t)
                self.holding.remove(n)

    # ---------- ③ 놓친 노트 ----------
    def check_misses(self, t):
        for n in self.notes:
            if n["hit"] is None and t - n["t"] > WIN["GOOD"]:
                n["hit"] = "MISS"
                self.sc.add("MISS")
                self.show("MISS", t)

    # ---------- ④ 그리기 ----------
    def draw_frame(self, t, held):
        sc = self.sc
        level = 0 if sc.hype < 30 else 1 if sc.hype < 70 else 2           # 관객 단계
        beat_frame = int(max(t - self.beat0, 0) * self.bpm / 60) % 2      # 곡 박자에 맞춰
        img.paste(self.bgs[level][beat_frame])

        for lane in range(4):                                             # 누른 판정선 밝게
            if t - self.bad[lane] < 0.1:                                  # 헛누름은 빨갛게
                arrow(draw, lane, RECEPTOR_Y, fill=(150, 20, 20))
            elif t - self.flash[lane] < 0.08 or LANE_NAMES[lane] in held:
                arrow(draw, lane, RECEPTOR_Y, fill=lighter(COLORS[lane]))

        for n in self.notes:                                              # 롱노트 몸통
            is_holding = n in self.holding
            coming = n["type"] == "hold" and n["hit"] is None and n["t"] - t < self.scroll + 0.1
            if not (is_holding or coming):
                continue
            x = 45 + 50 * n["lane"]
            top = RECEPTOR_Y if is_holding else self.y_of(n["t"], t)
            bottom = min(HEIGHT + 10, self.y_of(n["end"], t))
            if bottom > top:
                body = darker(COLORS[n["lane"]], 0.9 if is_holding else 0.5)
                draw.rectangle((x - 9, top, x + 9, bottom), fill=body, outline=WHITE)
                draw.rectangle((x - 14, bottom - 4, x + 14, bottom), fill=COLORS[n["lane"]])

        for n in self.notes:                                              # 노트 머리
            dt = n["t"] - t
            if n["hit"] is None and n["type"] != "call" and -0.2 < dt < self.scroll + 0.1:
                color = COLORS[n["lane"]]
                if n.get("beep"):                                         # 삡 노트: 경광등처럼 빨강/파랑 깜빡
                    color = (255, 40, 40) if int(t * 8) % 2 else (40, 120, 255)
                arrow(draw, n["lane"], self.y_of(n["t"], t), fill=color, outline=WHITE)

        for n in self.notes:                                              # 호응 노트
            dt = n["t"] - t
            if n["hit"] is None and n["type"] == "call" and dt <= CALL_APPROACH:
                cx, cy = CALL_CENTER
                draw.ellipse((cx - CALL_R, cy - CALL_R, cx + CALL_R, cy + CALL_R),
                             fill=(60, 50, 0), outline=WHITE, width=3)
                draw.text((cx, cy), "A", font=mid, anchor="mm", fill=YELLOW)
                r = CALL_R + max(dt, 0) / CALL_APPROACH * 70
                draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=YELLOW, width=3)

        if t - self.last_judge_t < 0.4:
            text_c(self.last_judge, 110, big, JUDGE_COLOR[self.last_judge])
        if sc.combo >= 2:
            text_c(f"{sc.combo} COMBO", 138, small)

        draw.text((6, 6), f"{sc.score:06d}", font=small, fill=WHITE)
        label = "SECRET" if self.stg is SECRET else f"STAGE {self.idx + 1}"
        draw.text((70, 6), label, font=small, fill=(255, 170, 0))
        draw.text((132, 6), "HYPE", font=small, fill=YELLOW)
        draw.rectangle((172, 8, 234, 18), outline=WHITE)
        bar = RED if sc.hype < 30 else (255, 170, 0) if sc.hype < 70 else GREEN
        draw.rectangle((174, 10, 174 + int(58 * sc.hype / 100), 16), fill=bar)
        disp.image(img)