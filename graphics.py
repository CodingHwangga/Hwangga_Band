LANE_X = [45, 95, 145, 195]                  # 레인 4개의 가운데 x 좌표
LANE_NAMES = ["LEFT", "DOWN", "UP", "RIGHT"]  # 레인 순서 = 조이스틱 방향
COLORS = [(255, 80, 160), (0, 200, 255), (0, 230, 120), (255, 170, 0)]


# 위쪽 화살표 모양을 90도씩 돌려서 4방향을 만듦
ROT = {
    "UP":    lambda x, y: (x, y),
    "RIGHT": lambda x, y: (-y, x),
    "DOWN":  lambda x, y: (-x, -y),
    "LEFT":  lambda x, y: (y, -x),
}

def arrow(draw, lane, cy, fill=None, outline=None, size=18):
    s = size
    cx = LANE_X[lane]
    rot = ROT[LANE_NAMES[lane]]
    up_shape = [(0, -s), (s, 0), (s // 2, 0), (s // 2, s),
                (-s // 2, s), (-s // 2, 0), (-s, 0)]
    points = []
    for x, y in up_shape:
        rx, ry = rot(x, y)
        points.append((cx + rx, cy + ry))
    draw.polygon(points, fill=fill, outline=outline)