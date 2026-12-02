import gpiod
from gpiod.line import Edge, Bias, Value
import time

# GPIO 번호(BCM). 2단계에서 맞춘 방향 그대로
PINS = {"UP": 22, "DOWN": 17, "LEFT": 23, "RIGHT": 27,
        "CENTER": 4, "A": 6, "B": 5}
DEBOUNCE = 0.04     # 이 시간(초) 안에 같은 버튼이 또 눌리면 떨림으로 보고 무시

class Controls:
    def __init__(self):
        self.name_of = {pin: name for name, pin in PINS.items()}
        settings = gpiod.LineSettings(edge_detection=Edge.FALLING, bias=Bias.PULL_UP)
        self.req = gpiod.request_lines(
            "/dev/gpiochip0", consumer="hwangga",
            config={tuple(PINS.values()): settings},
        )
        self.last = {name: 0.0 for name in PINS}

    def just_pressed(self):
        """새로 눌린 버튼 [(이름, 눌린 시각), ...]
        시각은 time.monotonic()과 같은 기준의 초"""
        out = []
        while self.req.wait_edge_events(0):          # 쌓인 기록이 있으면
            for ev in self.req.read_edge_events():   # 하나씩 꺼내기
                name = self.name_of[ev.line_offset]
                t = ev.timestamp_ns / 1e9            # 나노초 → 초
                if t - self.last[name] > DEBOUNCE:
                    self.last[name] = t
                    out.append((name, t))
        return out

    def pressed(self):
        """지금 누르고 있는 버튼들 (누르면 LOW = INACTIVE)"""
        names = list(PINS)
        values = self.req.get_values([PINS[n] for n in names])
        return {n for n, v in zip(names, values) if v == Value.INACTIVE}

    def close(self):
        self.req.release()



    def wait_for(self, *names):
        """names 중 하나가 눌릴 때까지 기다렸다가 그 이름을 돌려줌"""
        while True:
            for name, _ in self.just_pressed():
                if name in names:
                    return name
            time.sleep(0.01)