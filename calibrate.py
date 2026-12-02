"""싱크 조절: 딸깍 소리에 맞춰 A를 눌러서 소리가 늦게 나오는 만큼(OFFSET)을 재고 저장
게임 타이틀에서 B로 들어오거나, 따로 실행: python calibrate.py"""
import time, statistics
import audio, save
from ui import disp, controls, img, ksmall, kmid, WHITE, YELLOW, GREEN, text_c, clear

BPM = 100
COUNT_IN = 4          # 높은 소리 4번: 준비
TAPS = 16             # 낮은 소리 16번: 이때 A를 누름
FIRST = 0.5           # 첫 딸깍 전 빈 시간
CLICK_WAV = "/tmp/hwangga_click.wav"

def show(lines):
    """[(글자, 글꼴, 색), ...] 를 가운데 정렬로 위에서부터 그림"""
    clear()
    y = 60
    for text, font, color in lines:
        text_c(text, y, font, color)
        y += 30
    disp.image(img)

def measure():
    """딸깍을 틀고, 누른 시각과 딸깍 시각의 차이(초) 목록을 돌려줌. 중간에 B면 None"""
    beat = 60 / BPM
    audio.make_click(CLICK_WAV, BPM, COUNT_IN + TAPS, accent=COUNT_IN, first=FIRST)
    show([("잘 들어요...", kmid, WHITE),
          ("높은 소리 4번은 준비", ksmall, (180, 180, 180)),
          ("낮은 소리부터 A!", ksmall, YELLOW)])
    controls.just_pressed()                       # 전에 눌린 것 비우기
    start = audio.play(CLICK_WAV)
    end = start + FIRST + beat * (COUNT_IN + TAPS) + 0.5
    errors = []
    try:
        while time.monotonic() < end:
            for name, t in controls.just_pressed():
                if name == "B":
                    return None
                i = round((t - start - FIRST) / beat)       # 몇 번째 딸깍에 가까운지
                if COUNT_IN <= i < COUNT_IN + TAPS:
                    err = t - (start + FIRST + i * beat)    # +면 늦게 누름
                    if abs(err) < beat * 0.4:               # 너무 엉뚱한 건 버림
                        errors.append(err)
            time.sleep(0.005)
    finally:
        audio.stop()
    return errors

def run(data):
    """싱크 조절 화면. 저장하거나 B로 나가면 끝"""
    while True:
        old = data.get("offset", 0.0)
        show([("싱크 조절", kmid, WHITE),
              ("딸깍 소리에 맞춰 A", ksmall, (200, 200, 200)),
              (f"현재 값 {old * 1000:.0f} ms", ksmall, (0, 200, 255)),
              ("A: 시작   B: 나가기", ksmall, YELLOW)])
        if controls.wait_for("A", "B") == "B":
            return
        errors = measure()
        if errors is None:
            continue
        if len(errors) < TAPS // 2:
            show([("누른 횟수가 부족해요", kmid, (255, 120, 120)),
                  (f"{len(errors)} / {TAPS}", ksmall, (200, 200, 200)),
                  ("A: 다시", ksmall, YELLOW)])
            controls.wait_for("A", "B")
            continue
        offset = statistics.median(errors)              # 가운데 값 = 대표 지연
        spread = statistics.pstdev(errors)              # 들쭉날쭉한 정도
        show([("결과", kmid, WHITE),
              (f"지연 {offset * 1000:.0f} ms", kmid, GREEN),
              (f"흔들림 ±{spread * 1000:.0f} ms", ksmall, (180, 180, 180)),
              ("A: 저장   B: 다시", ksmall, YELLOW)])
        if controls.wait_for("A", "B") == "A":
            data["offset"] = round(offset, 3)
            save.save(data)
            show([("저장했어요!", kmid, WHITE),
                  (f"OFFSET = {offset * 1000:.0f} ms", ksmall, GREEN)])
            time.sleep(1.2)
            return

if __name__ == "__main__":          # python calibrate.py 로 따로 실행할 때만
    try:
        run(save.load())
    except KeyboardInterrupt:
        pass
    finally:
        audio.stop()
        controls.close()