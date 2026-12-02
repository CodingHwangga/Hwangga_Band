import os, math, wave, time, subprocess
from array import array

DEVICE = "plughw:CARD=Headphones"     # 3.5mm 이어폰 단자
_proc = None                          # 지금 재생 중인 aplay 프로그램

def play(path):
    """wav 재생 시작. 재생을 '시작시킨' 시각을 돌려줌"""
    global _proc
    stop()
    _proc = subprocess.Popen(["aplay", "-q", "-D", DEVICE, path])
    return time.monotonic()

def stop():
    """재생 중이면 멈춤"""
    global _proc
    if _proc and _proc.poll() is None:
        _proc.terminate()
        _proc.wait()
    _proc = None

def make_click(path, bpm, count, accent=0, first=0.5, sr=44100):
    """딸깍 소리 wav 만들기
    count: 딸깍 개수 / accent: 앞에서 몇 개를 높은 소리로(준비 박자) / first: 첫 딸깍 전 빈 시간"""
    beat = 60 / bpm
    n = int(sr * (first + beat * count + 0.5))
    buf = array("h", bytes(2 * n))            # 0(무음)으로 채운 16비트 소리
    click_len = int(0.03 * sr)                # 딸깍 하나 = 0.03초
    for i in range(count):
        freq = 1500 if i < accent else 1000
        s0 = int((first + i * beat) * sr)
        for k in range(click_len):
            fade = 1 - k / click_len          # 점점 작아지게
            buf[s0 + k] = int(20000 * fade * math.sin(2 * math.pi * freq * k / sr))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(buf.tobytes())