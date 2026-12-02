import time
from PIL import Image, ImageDraw, ImageFont
from display import init_display, WIDTH, HEIGHT
from controls import Controls
from graphics import arrow, COLORS, LANE_NAMES
from chart import make_chart
from score import Score
from stages import STAGES
from scenery import make_stage_bgs
import save

disp, backlight = init_display()
controls = Controls()

img = Image.new("RGB", (WIDTH, HEIGHT))
draw = ImageDraw.Draw(img)

# 영어용 글꼴
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
small = ImageFont.truetype(FONT, 13)
mid = ImageFont.truetype(FONT, 18)
big = ImageFont.truetype(FONT, 26)
huge = ImageFont.truetype(FONT, 34)

# ★ 한글용 글꼴
KFONT = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
try:
    ksmall = ImageFont.truetype(KFONT, 14)
    kmid = ImageFont.truetype(KFONT, 17)
except OSError:
    print("한글 글꼴이 없어요. 먼저 실행하세요: sudo apt install -y fonts-nanum")
    raise

BG = (10, 10, 30)
WHITE = (255, 255, 255)
YELLOW = (255, 230, 0)
GREEN = (0, 230, 120)
RED = (255, 60, 60)

# ========== 게임 설정 ==========
RECEPTOR_Y = 52
HOLD_GRACE = 0.25
CALL_CENTER = (120, 165)
CALL_R = 20
CALL_APPROACH = 1.0
SONG_LENGTH = 30

WIN = {"PERFECT": 0.08, "GREAT": 0.13, "GOOD": 0.18}
JUDGE_COLOR = {"PERFECT": YELLOW, "GREAT": GREEN, "GOOD": (0, 200, 255),
               "MISS": RED, "HOLD OK": WHITE, "BREAK": RED}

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
    draw.text((WIDTH // 2, y), text, font=font, anchor="mm", fill=fill)

def clear():
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BG)

# ========== 화면: 타이틀 ==========
def title_screen():
    clear()
    text_c("HWANGGA", 70, huge, YELLOW)
    text_c("BAND", 105, huge, YELLOW)
    text_c("황가밴드의 슈퍼스타 성장기", 140, ksmall)               # ★
    for lane in range(4):
        arrow(draw, lane, 185, fill=COLORS[lane])
    text_c("PRESS A", 222, mid)
    disp.image(img)
    controls.wait_for("A")

# ========== 화면: 무대 선택 ==========
def stage_screen(data, sel):
    while True:
        clear()
        text_c("SELECT STAGE", 18, mid, YELLOW)
        text_c(f"FANS {data['fans']:,}", 40, small)
        for i, stg in enumerate(STAGES):
            y = 70 + i * 30
            locked = i >= data["unlocked"]
            on = (i == sel)
            draw.rounded_rectangle((14, y - 12, 226, y + 12), radius=6,
                                   fill=(255, 170, 0) if on else (35, 35, 65))
            label = f"{i + 1}. " + ("잠김" if locked else stg["kr"])      # ★ 한글 이름
            if on:
                color = (0, 0, 0)
            elif locked:
                color = (110, 110, 130)
            else:
                color = (220, 220, 240)
            draw.text((24, y), label, font=ksmall, anchor="lm", fill=color)
            if not locked:                                               # ★ BPM 표시
                draw.text((216, y), f"BPM {stg['bpm']}", font=small, anchor="rm", fill=color)
        best = data["best"].get(str(sel))
        if best:
            text_c(f"BEST {best:,}", 226, small, YELLOW)
        disp.image(img)

        name = controls.wait_for("UP", "DOWN", "A", "B")
        if name == "B":
            return None
        if name == "A" and sel < data["unlocked"]:
            return sel
        if name == "DOWN":
            sel = (sel + 1) % len(STAGES)
        if name == "UP":
            sel = (sel - 1) % len(STAGES)

# ========== 화면: 플레이 ==========
def play(stage_idx):                                           # ★ 난이도 인자 없음
    stg = STAGES[stage_idx]
    scroll = stg["scroll"]                                     # ★ 무대가 속도를 정함
    px_per_sec = (HEIGHT + 20 - RECEPTOR_Y) / scroll
    notes = make_chart(stg["bpm"], SONG_LENGTH, seed=stage_idx + 1,
                       eighth=stg["eighth"], hold=stg["hold"], call=stg["call"])   # ★
    end_time = max(n.get("end", n["t"]) for n in notes) + 1.0

    bgs = make_stage_bgs(stage_idx, stg["theme"], RECEPTOR_Y)   # 배경 6장 미리 만들기
    sc = Score(notes)
    last_judge, last_judge_t = "", -9
    flash = [-9.0] * 4
    holding = []

    def show(j, t):
        nonlocal last_judge, last_judge_t
        last_judge, last_judge_t = j, t

    def y_of(note_t, t):
        return RECEPTOR_Y + (note_t - t) * px_per_sec

    controls.just_pressed()
    start = time.monotonic()

    while True:
        t = time.monotonic() - start

        # ① 눌린 순간 판정
        for name, press_t in controls.just_pressed():
            pt = press_t - start
            if name == "B":
                return None
            if name == "A":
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
        # 미리 만든 배경 중 지금 상황에 맞는 한 장 붙이기
        level = 0 if sc.hype < 30 else 1 if sc.hype < 70 else 2       # 관객 단계
        beat_frame = int(max(t, 0) * stg["bpm"] / 60) % 2             # 박자마다 0, 1 번갈아
        img.paste(bgs[level][beat_frame])

        # 누른 레인만 판정선을 밝게 (빈 판정선은 배경에 이미 그려져 있음)
        for lane in range(4):
            if t - flash[lane] < 0.08 or LANE_NAMES[lane] in held:
                arrow(draw, lane, RECEPTOR_Y, fill=lighter(COLORS[lane]))

        # 롱노트 몸통
        for n in notes:
            is_holding = n in holding
            coming = n["type"] == "hold" and n["hit"] is None and n["t"] - t < scroll + 0.1
            if not (is_holding or coming):
                continue
            x = 45 + 50 * n["lane"]
            top = RECEPTOR_Y if is_holding else y_of(n["t"], t)
            bottom = min(HEIGHT + 10, y_of(n["end"], t))
            if bottom > top:
                body = darker(COLORS[n["lane"]], 0.9 if is_holding else 0.5)
                draw.rectangle((x - 9, top, x + 9, bottom), fill=body, outline=WHITE)
                draw.rectangle((x - 14, bottom - 4, x + 14, bottom), fill=COLORS[n["lane"]])

        # 노트 머리 (흰 테두리로 배경 위에서도 잘 보이게)
        for n in notes:
            dt = n["t"] - t
            if n["hit"] is None and n["type"] != "call" and -0.2 < dt < scroll + 0.1:
                arrow(draw, n["lane"], y_of(n["t"], t), fill=COLORS[n["lane"]], outline=WHITE)

        # 호응 노트
        for n in notes:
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
        draw.text((70, 6), f"STAGE {stage_idx + 1}", font=small, fill=(255, 170, 0))
        draw.text((132, 6), "HYPE", font=small, fill=YELLOW)
        draw.rectangle((172, 8, 234, 18), outline=WHITE)
        bar = RED if sc.hype < 30 else (255, 170, 0) if sc.hype < 70 else GREEN
        draw.rectangle((174, 10, 174 + int(58 * sc.hype / 100), 16), fill=bar)
        disp.image(img)            

# ========== 화면: 결과 ==========
def result_screen(sc, stage_idx, data):                        # ★ 난이도 인자 없음
    cleared = not sc.failed()
    gained = 0
    if cleared:
        gained = int(STAGES[stage_idx]["fans"] * sc.accuracy())   # ★ 무대 팬 × 정확도
        data["fans"] += gained
        key = str(stage_idx)
        data["best"][key] = max(data["best"].get(key, 0), sc.score)
        data["unlocked"] = max(data["unlocked"], min(len(STAGES), stage_idx + 2))
        save.save(data)

    clear()
    if cleared:
        text_c("STAGE CLEAR!", 22, mid, YELLOW)
        text_c(sc.rank(), 55, huge, YELLOW)
        text_c(f"+{gained:,} FANS", 88, mid, GREEN)
    else:
        text_c("관객이 모두 떠났다...", 30, kmid, RED)                  # ★
        text_c("FAILED", 68, big, RED)
    c = sc.counts
    lines = [f"SCORE {sc.score:06d}   ACC {sc.accuracy() * 100:.1f}%",
             f"MAX COMBO {sc.max_combo}",
             f"PERFECT {c['PERFECT']}  GREAT {c['GREAT']}",
             f"GOOD {c['GOOD']}  MISS {c['MISS']}  HOLD {c['HOLD OK']}"]
    for i, line in enumerate(lines):
        draw.text((14, 112 + i * 20), line, font=small, fill=(220, 220, 220))
    text_c("A: NEXT   B: MENU" if cleared else "A: RETRY   B: MENU", 225, small, YELLOW)
    disp.image(img)

    name = controls.wait_for("A", "B")
    if name == "B":
        return "menu"
    return "next" if cleared else "retry"

# ========== 화면: 스토리 ==========
def story_screen(stage_idx):
    clear()
    for i, line in enumerate(STAGES[stage_idx]["story"]):
        text_c(line, 85 + i * 28, kmid)                                # ★ 한글
    text_c("PRESS A", 222, small, YELLOW)
    disp.image(img)
    controls.wait_for("A")

# ========== 화면: 엔딩 ==========
def ending_screen(data):
    clear()
    text_c("SUPERSTAR", 75, huge, YELLOW)
    text_c("우주 최고의 슈퍼스타, 황가밴드", 115, kmid)                # ★
    text_c(f"TOTAL FANS {data['fans']:,}", 155, small, GREEN)
    text_c("THANK YOU FOR PLAYING", 200, small)
    disp.image(img)
    controls.wait_for("A")

# ========== ★ 전체 흐름 (난이도 선택 없이) ==========
try:
    data = save.load()
    sel = 0
    while True:
        title_screen()
        while True:
            s = stage_screen(data, sel)
            if s is None:                          # B → 타이틀
                break
            sel = s
            while True:
                sc = play(s)
                if sc is None:                     # 플레이 중 B → 무대 선택
                    break
                action = result_screen(sc, s, data)
                if action == "retry":
                    continue
                if action == "next":
                    story_screen(s)
                    if s == len(STAGES) - 1:
                        ending_screen(data)
                    sel = min(s + 1, len(STAGES) - 1)
                break
except KeyboardInterrupt:
    backlight.value = False
    print("종료")
finally:
    controls.close()