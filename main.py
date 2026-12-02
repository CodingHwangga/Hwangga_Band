"""황가밴드: 화면 흐름 (타이틀 → 무대 선택 → 플레이 → 결과 → 스토리 → 엔딩)"""
import os, sys, time, signal
from PIL import Image, ImageEnhance
from display import WIDTH, HEIGHT
from graphics import arrow, COLORS
from stages import STAGES, SECRET
from play import Play
import save, audio, calibrate
from ui import (disp, backlight, controls, img, draw, small, mid, big, huge, ksmall, kmid,
                WHITE, YELLOW, GREEN, RED, text_c, clear)

# 서비스가 멈출 때(SIGTERM)도 finally가 실행되게: 신호를 받으면 정상 종료로 바꿈
signal.signal(signal.SIGTERM, lambda *args: sys.exit(0))

SECRET_CODE = ["UP", "UP", "DOWN", "DOWN", "LEFT", "RIGHT", "LEFT", "RIGHT"]   # 비밀 커맨드
SECRET_IDX = len(STAGES)              # 비밀 무대 번호 (보통 무대 다음)

# ========== 화면: 타이틀 ==========
def load_title_bg():
    """assets/title.png 가 있으면 배경으로, 없으면 None"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "title.png")
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGB").resize((WIDTH, HEIGHT), Image.LANCZOS)
    return ImageEnhance.Brightness(im).enhance(1.0)

TITLE_BG = load_title_bg()            # 시작할 때 한 번만 읽어 둠

def title_screen():
    """A면 'start', B면 'sync', 비밀 커맨드면 'secret'"""
    if TITLE_BG:
        img.paste(TITLE_BG)
    else:
        clear()
        for lane in range(4):
            arrow(draw, lane, 178, fill=COLORS[lane])
    text_c("HWANGGA", 62, huge, YELLOW, stroke=3)
    text_c("BAND", 97, huge, YELLOW, stroke=3)
    text_c("황가밴드의 슈퍼스타 성장기", 130, ksmall, stroke=2)
    text_c("PRESS A", 205, mid, WHITE, stroke=2)
    text_c("B: 싱크 조절", 226, ksmall, (200, 200, 200), stroke=2)
    disp.image(img)
    history = []                                    # 최근에 누른 방향키들
    while True:
        name = controls.wait_for("A", "B", "UP", "DOWN", "LEFT", "RIGHT")
        if name == "A":
            return "start"
        if name == "B":
            return "sync"
        history = (history + [name])[-len(SECRET_CODE):]   # 최근 8개만 기억
        if history == SECRET_CODE:
            return "secret"

# ========== 비밀 무대 ==========
def secret_stage(data):
    clear()
    text_c("SECRET STAGE", 100, big, (255, 80, 160), stroke=2)
    text_c(SECRET["kr"], 135, kmid)
    disp.image(img)
    time.sleep(1.5)
    while True:
        sc = Play(SECRET_IDX, data.get("offset", 0.0)).run()
        if sc is None:                                  # 플레이 중 B → 타이틀
            return
        if result_screen(sc, SECRET_IDX, data) != "retry":
            return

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
            label = f"{i + 1}. " + ("잠김" if locked else stg["kr"])
            if on:
                color = (0, 0, 0)
            elif locked:
                color = (110, 110, 130)
            else:
                color = (220, 220, 240)
            draw.text((24, y), label, font=ksmall, anchor="lm", fill=color)
            if not locked:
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

# ========== 화면: 결과 ==========
def result_screen(sc, stage_idx, data):
    secret = stage_idx == SECRET_IDX
    stg = SECRET if secret else STAGES[stage_idx]
    cleared = not sc.failed()
    gained = 0
    if cleared:
        gained = int(stg["fans"] * sc.accuracy())
        data["fans"] += gained
        key = str(stage_idx)
        data["best"][key] = max(data["best"].get(key, 0), sc.score)
        if not secret:                                  # 비밀 무대는 해금에 영향 없음
            data["unlocked"] = max(data["unlocked"], min(len(STAGES), stage_idx + 2))
        save.save(data)

    clear()
    if cleared:
        text_c("STAGE CLEAR!", 22, mid, YELLOW)
        text_c(sc.rank(), 55, huge, YELLOW)
        text_c(f"+{gained:,} FANS", 88, mid, GREEN)
    else:
        text_c("관객이 모두 떠났다...", 30, kmid, RED)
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
        text_c(line, 85 + i * 28, kmid)
    text_c("PRESS A", 222, small, YELLOW)
    disp.image(img)
    controls.wait_for("A")

# ========== 화면: 엔딩 ==========
def ending_screen(data):
    clear()
    text_c("SUPERSTAR", 75, huge, YELLOW)
    text_c("우주 최고의 슈퍼스타, 황가밴드", 115, kmid)
    text_c(f"TOTAL FANS {data['fans']:,}", 155, small, GREEN)
    text_c("THANK YOU FOR PLAYING", 200, small)
    disp.image(img)
    controls.wait_for("A")

# ========== 전체 흐름 ==========
try:
    data = save.load()
    sel = 0
    while True:
        action = title_screen()
        if action == "sync":                       # B → 싱크 조절
            calibrate.run(data)
            continue
        if action == "secret":                     # 비밀 커맨드 → 비밀 무대
            secret_stage(data)
            continue
        while True:
            s = stage_screen(data, sel)
            if s is None:                          # B → 타이틀
                break
            sel = s
            while True:
                sc = Play(s, data.get("offset", 0.0)).run()     # 싱크 값 넘겨주기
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
    print("종료")
finally:
    audio.stop()
    clear()
    disp.image(img)
    backlight.value = False
    controls.close()