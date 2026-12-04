"""노트북 전용: Suno 곡(m4a) → 게임용 wav + 채보 json
사용법: python make_charts.py <m4a 있는 폴더> <결과 폴더>
필요: ffmpeg, librosa  (Pi에서는 실행 안 함)
"""
import sys, os, json, subprocess, random
import numpy as np
import librosa

LEAD = 2.0      # 곡 시작 후 이 시간까지는 노트 없음 (준비 시간)
TAIL = 4.0      # 끝 페이드아웃 구간에는 노트 없음

# 무대별 설정: 길이(초), 정박 노트 비율, 반박(8분) 비율, 롱노트 비율, 호응 노트 간격(마디),
#              gap = 소리 위치로 옮기다 겹친 노트만 정리하는 최소 간격(초)
STAGES = {
    "street":   dict(length=60,  beat=0.80, half=0.05, hold=0.05, call=0, gap=0.1),
    "club":     dict(length=70,  beat=0.70, half=0.08, hold=0.10, call=0, gap=0.1),
    "festival": dict(length=80,  beat=0.80, half=0.15, hold=0.10, call=8, gap=0.1),
    "mega":     dict(length=90,  beat=0.85, half=0.18, hold=0.12, call=6, gap=0.1),
    "space":    dict(length=100, beat=0.90, half=0.25, hold=0.12, call=5, gap=0.1),
}
SNAP = 0.05     # 박자 칸 근처(±0.05초)에 실제 '탁' 소리가 있으면 그 시각으로 노트를 옮김
SR = 22050

def find_section(path, length):
    """곡 전체에서 가장 신나는(소리가 큰) 구간의 시작 시간을 찾음"""
    y, sr = librosa.load(path, sr=SR, mono=True)
    _, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
    rms = librosa.feature.rms(y=y)[0]
    rt = librosa.times_like(rms, sr=sr)
    total = len(y) / sr
    best, best_t = -1, 0.0
    for b in beats[::4]:                       # 마디 시작 쯤에서만 후보
        if b + length > total - 8:             # 곡 마지막 아웃트로는 피함
            break
        e = rms[(rt >= b) & (rt < b + length)].mean()
        if e > best:
            best, best_t = e, b
    return max(0.0, best_t - 0.5)              # 박자 직전에서 시작

def cut(src, dst, start, length):
    """ffmpeg로 자르기 + 앞뒤 페이드"""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", str(length),
                    "-i", src, "-af", f"afade=t=in:d=0.5,afade=t=out:st={length - TAIL}:d={TAIL}",
                    "-ar", "44100", "-ac", "2", "-sample_fmt", "s16", dst], check=True)

def fill_beats(beats, beat, length):
    """박자 인식이 중간에 끊기거나 일찍 멈추면 일정 간격으로 채워 넣음"""
    out = [beats[0]]
    for b in beats[1:] + [length]:
        while b - out[-1] > beat * 1.5:
            out.append(out[-1] + beat)
        if b < length:
            out.append(b)
    return np.array(out)

def make_chart(wav, cfg, seed):
    rng = random.Random(seed)
    y, sr = librosa.load(wav, sr=SR, mono=True)
    length = len(y) / sr
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    beat = 60 / tempo
    beats = fill_beats(list(beats), beat, length)          # 박자 인식이 끊긴 곳 메우기

    env = librosa.onset.onset_strength(y=y, sr=sr)          # 순간마다 '탁' 치는 세기
    et = librosa.times_like(env, sr=sr)
    env = env / (env.max() + 1e-9)
    chroma = librosa.feature.chroma_stft(y=y, sr=sr)        # 음 높이 → 레인 고르기에 사용
    ct = librosa.times_like(chroma, sr=sr)

    def strength(t, w=0.05):
        m = (et >= t - w) & (et <= t + w)
        return float(env[m].max()) if m.any() else 0.0

    ok = lambda t: LEAD <= t <= length - TAIL
    on = [b for b in beats if ok(b)]
    off = [(a + b) / 2 for a, b in zip(beats, beats[1:]) if ok((a + b) / 2)]

    def strongest(ts, ratio):                               # 센 것부터 ratio만큼 고름
        if ratio <= 0 or not ts:
            return []
        s = sorted(ts, key=strength, reverse=True)
        return s[:int(len(ts) * ratio)]

    times = sorted(strongest(on, cfg["beat"]) + strongest(off, cfg["half"]))

    # 실제 소리 위치로 살짝 옮기기 (박자 인식 오차 보정)
    onsets = librosa.onset.onset_detect(onset_envelope=env, sr=sr, units="time")
    def snap(t):
        if len(onsets) == 0:
            return t
        o = onsets[np.argmin(abs(onsets - t))]
        return float(o) if abs(o - t) <= SNAP else t
    times = sorted(snap(t) for t in times)

    # 옮기다가 같은 소리에 두 개가 붙은 경우만 하나로
    kept = []
    for t in times:
        if not kept or t - kept[-1] >= cfg["gap"]:
            kept.append(t)
    times = kept

    # 호응 노트: 몇 마디마다 한 번, 앞뒤를 비움
    calls = []
    if cfg["call"]:
        step = cfg["call"] * 4
        for i in range(step, len(on) - 4, step):
            ct_ = on[i]
            calls.append(ct_)
            times = [t for t in times if not (ct_ - 1.0 - beat * 0.5 < t < ct_ + beat * 2)]

    # 롱노트: 뒤 2박이 조용한 노트를 골라 길게
    notes, skip_until = [], -1
    quiet = sorted(times, key=lambda t: np.mean([strength(t + beat * k) for k in (0.5, 1, 1.5, 2)]))
    hold_set = set(quiet[:int(len(times) * cfg["hold"])])
    prev = -1
    for t in times:
        if t < skip_until:
            continue
        c = chroma[:, np.argmin(abs(ct - t))]
        lane = int(np.argmax(c)) % 4
        if lane == prev:
            lane = (lane + rng.choice([1, 2, 3])) % 4
        prev = lane
        if t in hold_set and t + beat * 2 < length - TAIL:
            end = t + beat * rng.choice([1.5, 2])
            notes.append({"type": "hold", "t": round(t, 3), "end": round(end, 3), "lane": lane})
            skip_until = end + beat * 0.5
        else:
            notes.append({"type": "tap", "t": round(t, 3), "lane": lane})
    notes += [{"type": "call", "t": round(t, 3), "lane": None} for t in calls]
    notes.sort(key=lambda n: n["t"])
    return {"bpm": round(tempo, 1), "beat0": round(float(beats[0]), 3),
            "length": round(length, 2), "notes": notes}

if __name__ == "__main__":
    src_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for i, (theme, cfg) in enumerate(STAGES.items()):
        src = os.path.join(src_dir, f"song_{theme}.m4a")
        wav = os.path.join(out_dir, f"song_{theme}.wav")
        start = find_section(src, cfg["length"])
        cut(src, wav, start, cfg["length"])
        chart = make_chart(wav, cfg, seed=i + 1)
        chart["song"] = f"song_{theme}.wav"
        chart["source_start"] = round(start, 2)
        with open(os.path.join(out_dir, f"chart_{theme}.json"), "w") as f:
            json.dump(chart, f, indent=1)
        kinds = {k: sum(n["type"] == k for n in chart["notes"]) for k in ("tap", "hold", "call")}
        print(f"{theme:9s} 시작 {start:6.1f}s  BPM {chart['bpm']:6.1f}  노트 {kinds}")
