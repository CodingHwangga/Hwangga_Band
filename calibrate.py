"""싱크 조절: 딸깍 소리에 맞춰 A를 눌러서 소리가 늦게 나오는 만큼(OFFSET)을 재고 저장"""
import time, statistics
from PIL import Image, ImageDraw, ImageFont
from display import init_display, WIDTH, HEIGHT
from controls import Controls
import audio, save

BPM = 100
COUNT_IN = 4          # 높은 소리 4번: 준비
TAPS = 16             # 낮은 소리 16번: 이때 A를 누름
FIRST = 0.5           # 첫 딸깍 전 빈 시간
CLICK_WAV = "/tmp/hwangga_click.wav"

KFONT = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
kmid = ImageFont.truetype(KFONT, 17)
ksmall = ImageFont.truetype(KFONT, 14)

disp, backlight = init_display()
controls = Controls()

def show(lines):
    """[(글자, 글꼴, 색), ...] 를 가운데 정렬로 위에서부터 그림"""
    img = Image.new("RGB", (WIDTH, HEIGHT), (10, 10, 30))
    d = ImageDraw.Draw(img)
    y = 40
    for text, font, color in lines:
        w = d.textlength(text, font=font)
        d.text(((WIDTH - w) / 2, y), text, font=font, fill=color)
        y += 30
    disp.image(img)

def measure():
    """딸깍을 틀고, 누른 시각과 딸깍 시각의 차이(초) 목록을 돌려줌"""
    beat = 60 / BPM
    audio.make_click(CLICK_WAV, BPM, COUNT_IN + TAPS, accent=COUNT_IN, first=FIRST)
    show([("잘 들어요...", kmid, (255, 255, 255)),
          ("높은 소리 4번은 준비", ksmall, (180, 180, 180)),
          ("낮은 소리부터 A!", ksmall, (255, 220, 0))])
    controls.just_pressed()                       # 전에 눌린 것 비우기
    start = audio.play(CLICK_WAV)
    end = start + FIRST + beat * (COUNT_IN + TAPS) + 0.5
    errors = []
    while time.monotonic() < end:
        for name, t in controls.just_pressed():
            if name == "B":
                audio.stop()
                return None
            i = round((t - start - FIRST) / beat)       # 몇 번째 딸깍에 가까운지
            if COUNT_IN <= i < COUNT_IN + TAPS:
                err = t - (start + FIRST + i * beat)    # +면 늦게 누름
                if abs(err) < beat * 0.4:               # 너무 엉뚱한 건 버림
                    errors.append(err)
        time.sleep(0.005)
    audio.stop()
    return errors

def main():
    data = save.load()
    while True:
        old = data.get("offset", 0.0)
        show([("싱크 조절", kmid, (255, 255, 255)),
              ("딸깍 소리에 맞춰 A", ksmall, (200, 200, 200)),
              (f"현재 값 {old * 1000:.0f} ms", ksmall, (0, 200, 255)),
              ("A: 시작   B: 나가기", ksmall, (255, 220, 0))])
        if controls.wait_for("A", "B") == "B":
            return
        errors = measure()
        if errors is None:
            continue
        if len(errors) < TAPS // 2:
            show([("누른 횟수가 부족해요", kmid, (255, 120, 120)),
                  (f"{len(errors)} / {TAPS}", ksmall, (200, 200, 200)),
                  ("A: 다시", ksmall, (255, 220, 0))])
            controls.wait_for("A", "B")
            continue
        offset = statistics.median(errors)              # 가운데 값 = 대표 지연
        spread = statistics.pstdev(errors)              # 들쭉날쭉한 정도
        show([("결과", kmid, (255, 255, 255)),
              (f"지연 {offset * 1000:.0f} ms", kmid, (0, 230, 120)),
              (f"흔들림 ±{spread * 1000:.0f} ms", ksmall, (180, 180, 180)),
              ("A: 저장   B: 다시", ksmall, (255, 220, 0))])
        if controls.wait_for("A", "B") == "A":
            data["offset"] = round(offset, 3)
            save.save(data)
            show([("저장했어요!", kmid, (255, 255, 255)),
                  (f"OFFSET = {offset * 1000:.0f} ms", ksmall, (0, 230, 120))])
            time.sleep(1.5)
            return

try:
    main()
except KeyboardInterrupt:
    pass
finally:
    audio.stop()
    controls.close()
    disp.image(Image.new("RGB", (WIDTH, HEIGHT)))