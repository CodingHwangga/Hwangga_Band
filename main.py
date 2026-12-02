import time
from PIL import Image, ImageDraw, ImageFont
from display import init_display, WIDTH, HEIGHT
from controls import Controls
from graphics import arrow, COLORS, LANE_NAMES
from chart import make_chart
from score import Score

disp, backlight = init_display()
controls = Controls()

img = Image.new("RGB", (WIDTH, HEIGHT))
draw = ImageDraw.Draw(img)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
small = ImageFont.truetype(FONT, 13)
mid = ImageFont.truetype(FONT, 18)
big = ImageFont.truetype(FONT, 26)
huge = ImageFont.truetype(FONT, 34)

BG = (10, 10, 30)
WHITE = (255, 255, 255)
YELLOW = (255, 230, 0)

# ========== 게임 설정 ==========
RECEPTOR_Y = 52
HOLD_GRACE = 0.25
CALL_CENTER = (120, 165)
CALL_R = 20
CALL_APPROACH = 1.0

WIN = {"PERFECT": 0.08, "GREAT": 0.13, "GOOD": 0.18}
JUDGE_COLOR = {"PERFECT": YELLOW, "GREAT": (0, 230, 120), "GOOD": (0, 200, 255),
               "MISS": (255, 60, 60), "HOLD OK": WHITE, "BREAK": (255, 60, 60)}

BPM = 100
SONG_LENGTH = 30

# 난이도별: 노트 속도(작을수록 빠름), 반 박 노트, 롱노트, 호응 노트 확률
DIFFS = {
    "EASY":   {"scroll": 1.8, "eighth": 0.0,  "hold": 0.10, "call": 0.0},
    "NORMAL": {"scroll": 1.4, "eighth": 0.2,  "hold": 0.12, "call": 0.06},
    "HARD":   {"scroll": 1.1, "eighth": 0.35, "hold": 0.15, "call": 0.08},
}
DIFF_NAMES = list(DIFFS)

# ========== 도우미 함수 ==========
def judge(err):
    e = abs(err)
    if e <= WIN["PERFECT"]: return "PERFECT"
    if e <= WIN["GREAT"]: return "GREAT"
    if e <= WIN["GOOD"]: return "GOOD"
    return None

def lighter(color):
    return tuple(min(255, c + 120) for c in color)

def darker(color, k=0.5):
    return tuple(int(c * k) for c in color)

def text_c(text, y, font, fill=WHITE):
    """가운데 정렬 글자"""
    draw.text((WIDTH // 2, y), text, font=font, anchor="mm", fill=fill)

def clear():
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BG)

# ========== 화면 1: 타이틀 ==========
def title_screen():
    clear()
    text_c("HWANGGA", 70, huge, YELLOW)
    text_c("BAND", 105, huge, YELLOW)
    text_c("ROAD TO SUPERSTAR", 140, small)
    for lane in range(4):
        arrow(draw, lane, 185, fill=COLORS[lane])
    text_c("PRESS A", 222, mid)
    disp.image(img)
    controls.wait_for("A")

# ========== 화면 2: 난이도 선택 ==========
def diff_screen(sel):
    """고른 난이도 번호를 돌려줌. B면 None"""
    while True:
        clear()
        text_c("SELECT LEVEL", 35, mid, YELLOW)
        for i, name in enumerate(DIFF_NAMES):
            y = 95 + i * 38
            on = (i == sel)
            draw.rounded_rectangle((60, y - 15, 180, y + 15), radius=6,
                                   fill=(255, 170, 0) if on else (35, 35, 65))
            text_c(name, y, mid, (0, 0, 0) if on else (200, 200, 220))
        text_c("A: START   B: BACK", 222, small, YELLOW)
        disp.image(img)

        name = controls.wait_for("UP", "DOWN", "A", "B")
        if name == "A":
            return sel
        if name == "B":
            return None
        if name == "DOWN":
            sel = (sel + 1) % len(DIFF_NAMES)
        if name == "UP":
            sel = (sel - 1) % len(DIFF_NAMES)

# ========== 화면 3: 플레이 ==========
def play(diff):
    """끝나면 점수판(Score)을 돌려줌. 중간에 B로 그만두면 None"""
    cfg = DIFFS[diff]
    scroll = cfg["scroll"]
    px_per_sec = (HEIGHT + 20 - RECEPTOR_Y) / scroll
    notes = make_chart(BPM, SONG_LENGTH, seed=DIFF_NAMES.index(diff) + 1,
                       eighth=cfg["eighth"], hold=cfg["hold"], call=cfg["call"])
    end_time = max(n.get("end", n["t"]) for n in notes) + 1.0

    sc = Score(notes)
    last_judge, last_judge_t = "", -9
    flash = [-9.0] * 4
    holding = []

    def show(j, t):
        nonlocal last_judge, last_judge_t
        last_judge, last_judge_t = j, t

    def y_of(note_t, t):
        return RECEPTOR_Y + (note_t - t) * px_per_sec

    controls.just_pressed()          # 메뉴에서 눌렀던 입력 비우기
    start = time.monotonic()

    while True:
        t = time.monotonic() - start

        # ① 눌린 순간 판정
        for name, press_t in controls.just_pressed():
            pt = press_t - start
            if name == "B":                         # 그만두기
                return None
            if name == "A":                         # 호응 노트
                for n in notes:
                    if n["hit"] is None and n["type"] == "call":
                        j = judge(pt - n["t"])
                        if j:
                            n["hit"] = j
                            sc.add(j)
                            show(j, t)
                            break
                continue
            if name not in LANE_NAMES:
                continue
            lane = LANE_NAMES.index(name)
            flash[lane] = t
            for n in notes:
                if n["hit"] is None and n["lane"] == lane:
                    j = judge(pt - n["t"])
                    if j:
                        n["hit"] = j
                        sc.add(j)
                        show(j, t)
                        if n["type"] == "hold":
                            n["last_on"] = t
                            holding.append(n)
                        break

        # ② 롱노트 유지 확인
        held = controls.pressed()
        for n in holding[:]:
            if LANE_NAMES[n["lane"]] in held:
                n["last_on"] = t
            if t >= n["end"]:
                sc.add("HOLD OK")
                show("HOLD OK", t)
                holding.remove(n)
            elif t - n["last_on"] > HOLD_GRACE:
                sc.add("BREAK")
                show("BREAK", t)
                holding.remove(n)

        # ③ 놓친 노트
        for n in notes:
            if n["hit"] is None and t - n["t"] > WIN["GOOD"]:
                n["hit"] = "MISS"
                sc.add("MISS")
                show("MISS", t)

        if t > end_time or sc.failed():
            return sc

        # ④ 그리기
        clear()
        for x in (20, 70, 120, 170, 220):
            draw.line((x, 30, x, HEIGHT), fill=(40, 40, 70))
        for lane in range(4):
            if t - flash[lane] < 0.08 or LANE_NAMES[lane] in held:
                arrow(draw, lane, RECEPTOR_Y, fill=lighter(COLORS[lane]))
            else:
                arrow(draw, lane, RECEPTOR_Y, outline=(200, 200, 200))

        for n in notes:                              # 롱노트 몸통
            is_holding = n in holding
            coming = n["type"] == "hold" and n["hit"] is None and n["t"] - t < scroll + 0.1
            if not (is_holding or coming):
                continue
            x = 45 + 50 * n["lane"]
            top = RECEPTOR_Y if is_holding else y_of(n["t"], t)
            bottom = min(HEIGHT + 10, y_of(n["end"], t))
            if bottom > top:
                body = darker(COLORS[n["lane"]], 0.9 if is_holding else 0.5)
                draw.rectangle((x - 9, top, x + 9, bottom), fill=body)
                draw.rectangle((x - 14, bottom - 4, x + 14, bottom), fill=COLORS[n["lane"]])

        for n in notes:                              # 노트 머리
            dt = n["t"] - t
            if n["hit"] is None and n["type"] != "call" and -0.2 < dt < scroll + 0.1:
                arrow(draw, n["lane"], y_of(n["t"], t), fill=COLORS[n["lane"]])

        for n in notes:                              # 호응 노트
            dt = n["t"] - t
            if n["hit"] is None and n["type"] == "call" and dt <= CALL_APPROACH:
                cx, cy = CALL_CENTER
                draw.ellipse((cx - CALL_R, cy - CALL_R, cx + CALL_R, cy + CALL_R),
                             fill=(60, 50, 0), outline=WHITE, width=3)
                draw.text((cx, cy), "A", font=mid, anchor="mm", fill=YELLOW)
                r = CALL_R + max(dt, 0) / CALL_APPROACH * 70
                draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=YELLOW, width=3)

        if t - last_judge_t < 0.4:
            text_c(last_judge, 110, big, JUDGE_COLOR[last_judge])
        if sc.combo >= 2:
            text_c(f"{sc.combo} COMBO", 138, small)

        draw.text((6, 6), f"{sc.score:06d}", font=small, fill=WHITE)
        draw.text((70, 6), diff, font=small, fill=(255, 170, 0))
        draw.text((132, 6), "HYPE", font=small, fill=YELLOW)
        draw.rectangle((172, 8, 234, 18), outline=WHITE)
        bar = (255, 60, 60) if sc.hype < 30 else (255, 170, 0) if sc.hype < 70 else (0, 230, 120)
        draw.rectangle((174, 10, 174 + int(58 * sc.hype / 100), 16), fill=bar)
        disp.image(img)

# ========== 화면 4: 결과 ==========
def result_screen(sc):
    """A면 True(다시 하기), B면 False(메뉴로)"""
    clear()
    if sc.failed():
        text_c("AUDIENCE LEFT...", 35, mid, (255, 60, 60))
        text_c("FAILED", 70, big, (255, 60, 60))
    else:
        text_c("STAGE CLEAR!", 35, mid, YELLOW)
        text_c(sc.rank(), 70, huge, YELLOW)
    c = sc.counts
    lines = [f"SCORE {sc.score:06d}",
             f"ACC {sc.accuracy() * 100:.1f}%   MAX COMBO {sc.max_combo}",
             f"PERFECT {c['PERFECT']}  GREAT {c['GREAT']}",
             f"GOOD {c['GOOD']}  MISS {c['MISS']}  HOLD {c['HOLD OK']}"]
    for i, line in enumerate(lines):
        draw.text((14, 105 + i * 24), line, font=small, fill=(220, 220, 220))
    text_c("A: RETRY   B: MENU", 225, small, YELLOW)
    disp.image(img)
    return controls.wait_for("A", "B") == "A"

# ========== 전체 흐름 ==========
try:
    sel = 1                                  # 처음엔 NORMAL에 커서
    while True:
        title_screen()
        while True:
            s = diff_screen(sel)
            if s is None:                    # B → 타이틀로
                break
            sel = s
            while True:
                sc = play(DIFF_NAMES[sel])
                if sc is None:               # 플레이 중 B → 난이도 선택으로
                    break
                if not result_screen(sc):    # 결과에서 B → 난이도 선택으로
                    break
except KeyboardInterrupt:
    backlight.value = False
    print("종료")
finally:
    controls.close()