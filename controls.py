import time
import gpiod
from gpiod.line import Edge, Bias, Value

# GPIO 번호(BCM). 2단계에서 맞춘 방향 그대로
PINS = {"UP": 22, "DOWN": 17, "LEFT": 23, "RIGHT": 27,
        "CENTER": 4, "A": 6, "B": 5}
DEBOUNCE = 0.04     # 신호가 이 시간(초) 이상 조용했다가 눌려야 진짜 누름

class Controls:
    def __init__(self):
        self.name_of = {pin: name for name, pin in PINS.items()}
        # 누를 때(하강)와 뗄 때(상승) 신호를 모두 받음
        settings = gpiod.LineSettings(edge_detection=Edge.BOTH, bias=Bias.PULL_UP)
        self.req = gpiod.request_lines(
            "/dev/gpiochip0", consumer="hwangga",
            config={tuple(PINS.values()): settings},
        )
        self.last_edge = {name: 0.0 for name in PINS}   # 버튼별 마지막 신호 변화 시각

    def just_pressed(self):
        """새로 눌린 버튼 [(이름, 눌린 시각), ...]
        시각은 time.monotonic()과 같은 기준의 초"""
        out = []
        while self.req.wait_edge_events(0):
            for ev in self.req.read_edge_events():
                name = self.name_of[ev.line_offset]
                t = ev.timestamp_ns / 1e9
                quiet = t - self.last_edge[name]         # 직전 신호 변화 뒤 조용했던 시간
                self.last_edge[name] = t
                pressed = ev.event_type == gpiod.EdgeEvent.Type.FALLING_EDGE
                if pressed and quiet > DEBOUNCE:          # 떨림이 아니라 진짜 누름
                    out.append((name, t))
        return out

    def pressed(self):
        """지금 누르고 있는 버튼들 (누르면 LOW = INACTIVE)"""
        names = list(PINS)
        values = self.req.get_values([PINS[n] for n in names])
        return {n for n, v in zip(names, values) if v == Value.INACTIVE}

    def wait_for(self, *names):
        """names 중 하나가 눌릴 때까지 기다렸다가 그 이름을 돌려줌"""
        self.just_pressed()                  # 이전 화면에서 남은 입력 버리기
        while True:
            for name, _ in self.just_pressed():
                if name in names:
                    return name
            time.sleep(0.01)

    def close(self):
        self.req.release()