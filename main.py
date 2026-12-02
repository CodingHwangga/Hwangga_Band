"""황가밴드: 화면 흐름 (타이틀 → 무대 선택 → 플레이 → 결과 → 스토리 → 엔딩)"""
from graphics import arrow, COLORS
from stages import STAGES
from play import Play
import save, audio
from ui import (disp, backlight, controls, img, draw, small, mid, big, huge, ksmall, kmid,
                YELLOW, GREEN, RED, text_c, clear)

# ========== 화면: 타이틀 ==========
def title_screen():
    clear()
    text_c("HWANGGA", 70, huge, YELLOW)
    text_c("BAND", 105, huge, YELLOW)
    text_c("황가밴드의 슈퍼스타 성장기", 140, ksmall)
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
    cleared = not sc.failed()
    gained = 0
    if cleared:
        gained = int(STAGES[stage_idx]["fans"] * sc.accuracy())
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
        title_screen()
        while True:
            s = stage_screen(data, sel)
            if s is None:                          # B → 타이틀
                break
            sel = s
            while True:
                sc = Play(s, data.get("offset", 0.0)).run()     # ★ 싱크 값 넘겨주기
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
    audio.stop()
    controls.close()