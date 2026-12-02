import time
import gpiod
from gpiod.line import Edge, Bias, Value

PINS = {"UP": 22, "DOWN": 17, "LEFT": 23, "RIGHT": 27, "CENTER": 4, "A": 6, "B": 5}
DEBOUNCE = 0.04       # 이 시간 안에 생긴 신호 변화는 떨림으로 봄
MIN_GAP = 0.10        # ★ 같은 버튼은 0.1초 안에 두 번 눌릴 수 없다고 봄

class Controls:
    def __init__(self):
        self.name_of = {pin: name for name, pin in PINS.items()}
        settings = gpiod.LineSettings(edge_detection=Edge.BOTH, bias=Bias.PULL_UP)
        self.req = gpiod.request_lines("/dev/gpiochip0", consumer="hwangga",
                                       config={tuple(PINS.values()): settings})
        self.last_edge = {name: 0.0 for name in PINS}
        self.last_press = {name: 0.0 for name in PINS}      # ★ 마지막으로 인정한 누름 시각

    def just_pressed(self):
        out = []
        while self.req.wait_edge_events(0):
            for ev in self.req.read_edge_events():
                name = self.name_of[ev.line_offset]
                t = ev.timestamp_ns / 1e9
                quiet = t - self.last_edge[name]
                self.last_edge[name] = t
                pressed = ev.event_type == gpiod.EdgeEvent.Type.FALLING_EDGE
                if pressed and quiet > DEBOUNCE and t - self.last_press[name] > MIN_GAP:   # ★
                    self.last_press[name] = t
                    out.append((name, t))
        return out

    def pressed(self):
        names = list(PINS)
        values = self.req.get_values([PINS[n] for n in names])
        return {n for n, v in zip(names, values) if v == Value.INACTIVE}

    def wait_for(self, *names):
        """화면이 바뀐 뒤: 모든 버튼에서 손을 뗄 때까지 기다렸다가, 새로 누른 것만 받음"""
        while self.pressed():           # 앞 화면에서 누르던 버튼을 뗄 때까지
            time.sleep(0.01)
        time.sleep(0.05)                # 뗄 때 생기는 떨림이 끝날 때까지
        self.just_pressed()             # 그동안 생긴 신호는 버림
        while True:
            for name, _ in self.just_pressed():
                if name in names:
                    return name
            time.sleep(0.01)

    def close(self):
        self.req.release()