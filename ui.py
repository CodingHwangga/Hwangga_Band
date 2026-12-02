"""여러 화면이 같이 쓰는 것들: 화면, 버튼, 그림판, 글꼴, 색, 그리기 도우미"""
from PIL import Image, ImageDraw, ImageFont
from display import init_display, WIDTH, HEIGHT
from controls import Controls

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

# 한글용 글꼴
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

def lighter(color):
    return tuple(min(255, c + 120) for c in color)

def darker(color, k=0.5):
    return tuple(int(c * k) for c in color)

def text_c(text, y, font, fill=WHITE, stroke=0):
    """가운데 정렬 글자. stroke를 주면 검은 테두리 (배경 그림 위에서 잘 보이게)"""
    draw.text((WIDTH // 2, y), text, font=font, anchor="mm", fill=fill,
              stroke_width=stroke, stroke_fill=(0, 0, 0))

def clear():
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BG)