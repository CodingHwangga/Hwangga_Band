import os, math, random
from PIL import Image, ImageDraw, ImageEnhance
from display import WIDTH as W, HEIGHT as H
from graphics import arrow, COLORS

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

BG_BRIGHTNESS = 0.75                  # 배경 밝기 (낮을수록 어둡고 노트가 잘 보임)
THEME_BRIGHTNESS = {"space": 0.95}    # 무대별로 밝기를 따로 정할 때

# ================= 배경 =================
# 그림 파일이 없을 때 코드로 그릴 하늘 색 (위쪽 색, 아래쪽 색)
THEME_SKY = {
    "street":   ((25, 30, 60), (70, 50, 80)),
    "club":     ((20, 5, 35), (60, 10, 60)),
    "festival": ((10, 20, 60), (90, 40, 90)),
    "mega":     ((5, 5, 30), (120, 30, 60)),
    "space":    ((0, 0, 10), (20, 10, 50)),
    "secret":   ((40, 0, 40), (120, 20, 90)),
}

def scenery(theme):
    """무대 배경 한 장 (관객 없이). assets/bg_테마.png가 있으면 그걸 씀"""
    path = os.path.join(ASSET_DIR, f"bg_{theme}.png")
    if os.path.exists(path):
        return Image.open(path).convert("RGBA").resize((W, H), Image.LANCZOS)
    return drawn_scenery(theme)

def drawn_scenery(theme):
    """그림 파일이 없을 때: 코드로 그린 배경"""
    top, bottom = THEME_SKY[theme]
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):                          # 위에서 아래로 색이 바뀌는 하늘
        k = y / (H - 1)
        d.line((0, y, W, y), fill=tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3)))

    rng = random.Random(theme)                  # 이 배경 전용 랜덤 (항상 같은 모양)
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    if theme == "street":
        d.ellipse((185, 22, 210, 47), fill=(255, 250, 220, 230))
        x = 0
        while x < W:
            w, h = rng.randint(25, 45), rng.randint(60, 140)
            d.rectangle((x, H - h, x + w, H), fill=(15, 15, 30, 255))
            x += w + 2
    elif theme == "club":
        for cx, col in ((40, (255, 0, 180, 70)), (120, (0, 200, 255, 70)), (200, (255, 200, 0, 70))):
            d.polygon([(cx - 6, 0), (cx + 6, 0), (cx + 45, H), (cx - 45, H)], fill=col)
    elif theme == "festival":
        for i in range(24):
            x, y = 12 + i * 9, 58 + int(8 * math.sin(i * 0.6))
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 220, 120, 255))
    elif theme == "mega":
        for cx in range(20, 240, 40):
            d.polygon([(cx - 4, 85), (cx + 4, 85), (cx + 30, H), (cx - 30, H)], fill=(150, 100, 255, 60))
    elif theme == "space":
        for _ in range(90):
            x, y = rng.randrange(W), rng.randrange(H)
            d.ellipse((x, y, x + 1, y + 1), fill=(255, 255, 255, rng.randint(120, 255)))
        d.ellipse((150, 20, 230, 100), fill=(200, 90, 60, 255))
    im.alpha_composite(over)
    return im

# ================= 관객 =================
SHIRTS = [(200, 60, 70), (60, 110, 200), (230, 200, 80), (90, 170, 110),
          (170, 90, 190), (230, 230, 235), (40, 40, 50)]          # 티셔츠 색
HAIRS = [(25, 20, 20), (70, 45, 30), (140, 100, 60), (210, 180, 110), (200, 90, 140)]
SKIN = (220, 170, 140)

def tone(color, k):
    """색 밝기를 k배로"""
    return tuple(int(v * k) for v in color)

def draw_human(d, x, base, bob, raise_arm, frame, level, rng, shade=1.0):
    """사람 관객 한 명 (무대를 보고 있어서 뒷모습)"""
    k = 0.6 * shade                       # 어두운 공연장이라 전체 톤을 낮춤 (뒷줄은 더)
    shirt = tone(rng.choice(SHIRTS), k)
    hair = tone(rng.choice(HAIRS), k)
    skin = tone(SKIN, k)
    style = rng.randrange(4)              # 0 짧은 머리 / 1 긴 머리 / 2 모자 / 3 묶은 머리
    hy = base - 30 + bob                  # 머리 중심

    if raise_arm:                         # 팔 + 손
        ay = hy - 10 if frame == 1 else hy + 2
        for s in (-1, 1):
            d.line((x + s * 6, hy + 12, x + s * 10, ay), fill=shirt, width=3)
            d.ellipse((x + s * 10 - 2, ay - 2, x + s * 10 + 2, ay + 2), fill=skin)
        if level == 2 and frame == 1 and rng.random() < 0.35:          # 응원봉
            d.line((x + 10, ay - 2, x + 12, ay - 10), fill=rng.choice(COLORS), width=3)

    d.rounded_rectangle((x - 7, hy + 8, x + 7, base + 10), radius=5, fill=shirt)   # 몸통
    if style == 1:                        # 긴 머리: 어깨까지
        d.rectangle((x - 5, hy, x + 5, hy + 11), fill=hair)
    d.ellipse((x - 5, hy - 5, x + 5, hy + 5), fill=hair)                          # 뒤통수
    if style == 2:                        # 모자 (윗부분만 다른 색)
        d.chord((x - 6, hy - 7, x + 6, hy + 3), 180, 360, fill=tone(rng.choice(SHIRTS), k))
    elif style == 3:                      # 묶은 머리
        d.ellipse((x - 2, hy - 9, x + 2, hy - 5), fill=hair)

def draw_alien(d, x, base, bob, raise_arm, frame, level, rng, shade=1.0):
    """외계인 관객 한 명 (우주 무대)"""
    col = (rng.randint(70, 100), rng.randint(160, 200), rng.randint(90, 120))
    col = tone(col, shade)
    dark = (15, 10, 25)
    hy = base - 28 + bob                  # 머리 중심

    if raise_arm:                         # 팔 (몸보다 먼저 그려서 뒤에 보이게)
        ay = hy - 8 if frame == 1 else hy + 6
        d.line((x - 4, hy + 13, x - 11, ay), fill=col, width=2)
        d.line((x + 4, hy + 13, x + 11, ay), fill=col, width=2)
        if level == 2 and frame == 1 and rng.random() < 0.35:          # 응원봉
            d.line((x + 11, ay, x + 13, ay - 8), fill=rng.choice(COLORS), width=3)
    d.rounded_rectangle((x - 5, hy + 9, x + 5, base + 10), radius=4, fill=col)     # 몸
    tip = rng.choice([(255, 230, 0), (255, 80, 160), (0, 220, 255)])
    sway = 2 if frame == 1 else -1        # 박자에 맞춰 더듬이가 살짝 흔들림
    for s in (-1, 1):
        tx, ty = x + s * 7 + sway, hy - 15
        d.line((x + s * 3, hy - 7, tx, ty), fill=col, width=2)
        d.ellipse((tx - 2, ty - 2, tx + 2, ty + 2), fill=tip)
    d.ellipse((x - 9, hy - 9, x + 9, hy + 5), fill=col)                           # 머리
    d.polygon([(x - 7, hy + 1), (x + 7, hy + 1), (x, hy + 9)], fill=col)          # 턱
    if rng.random() < 0.3:                # 외눈박이
        d.ellipse((x - 4, hy - 4, x + 4, hy + 3), fill=(240, 240, 255))
        d.ellipse((x - 2, hy - 2, x + 2, hy + 2), fill=dark)
    else:                                 # 기울어진 큰 눈 2개
        d.polygon([(x - 8, hy - 3), (x - 2, hy - 1), (x - 3, hy + 3), (x - 7, hy + 1)], fill=dark)
        d.polygon([(x + 8, hy - 3), (x + 2, hy - 1), (x + 3, hy + 3), (x + 7, hy + 1)], fill=dark)
        d.point((x - 6, hy - 1), fill=(255, 255, 255))
        d.point((x + 6, hy - 1), fill=(255, 255, 255))

def draw_crowd(d, level, frame, seed, alien=False):
    """관객 전체. level 0: 한 줄 7명 / 1: 두 줄 13명 / 2: 두 줄 19명"""
    rng = random.Random(seed)
    draw_one = draw_alien if alien else draw_human
    rows = [[7], [6, 7], [9, 10]][level]          # 뒷줄부터 그려야 앞줄이 위에 보임
    for r, count in enumerate(rows):
        back = (len(rows) == 2 and r == 0)
        for i in range(count):
            x = int((i + 0.5) * W / count) + rng.randint(-3, 3)
            base = H - rng.randint(0, 4) - (12 if back else 0)       # 뒷줄은 조금 위
            bob = -4 if (frame == 1 and level >= 1) else 0
            raise_arm = level == 2 or (level == 1 and rng.random() < 0.3)
            draw_one(d, x, base, bob, raise_arm, frame, level, rng,
                     shade=0.6 if back else 1.0)                      # 뒷줄은 어둡게

# ================= 공연용 배경 만들기 =================
def make_stage_bgs(stage_idx, theme, receptor_y):
    """[관객 단계 3][박자 프레임 2] = 6장을 미리 만들어 돌려줌"""
    brightness = THEME_BRIGHTNESS.get(theme, BG_BRIGHTNESS)
    base = ImageEnhance.Brightness(scenery(theme)).enhance(brightness)
    bgs = []
    for level in range(3):
        frames = []
        for frame in range(2):
            im = base.copy().convert("RGBA")
            # 노트가 지나가는 레인 영역을 한 번 더 어둡게
            im.alpha_composite(Image.new("RGBA", (200, H), (0, 0, 0, 110)), (20, 0))
            d = ImageDraw.Draw(im)
            draw_crowd(d, level, frame, seed=stage_idx * 10 + level, alien=(theme == "space"))
            for x in (20, 70, 120, 170, 220):
                d.line((x, 30, x, H), fill=(70, 70, 100))
            for lane in range(4):
                arrow(d, lane, receptor_y, outline=(220, 220, 220))   # 판정선
            frames.append(im.convert("RGB"))
        bgs.append(frames)
    return bgs