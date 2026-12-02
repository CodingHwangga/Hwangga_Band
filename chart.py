import random

LEAD = 2.0

def pick_lane(prev):
    return random.choice([l for l in range(4) if l != prev])

def make_chart(bpm, length, seed=10, eighth=0.3, hold=0.15, call=0.08):
    """call: 호응 노트 확률"""
    random.seed(seed)
    beat = 60 / bpm
    notes = []
    prev = -1
    t = LEAD
    while t < length:
        r = random.random()

        # 호응 노트: 앞뒤로 한 박씩 비워서 혼자 나오게
        if r < call and t > LEAD + 4 * beat and t + 3 * beat < length:
            t += beat
            notes.append({"type": "call", "t": t, "lane": None, "hit": None})
            t += 2 * beat
            continue

        # 롱노트
        if r < call + hold and t + 3 * beat < length:
            hold_len = random.choice([2, 3]) * beat
            prev = pick_lane(prev)
            notes.append({"type": "hold", "t": t, "end": t + hold_len,
                          "lane": prev, "hit": None})
            t += hold_len + beat
            continue

        # 일반 노트
        prev = pick_lane(prev)
        notes.append({"type": "tap", "t": t, "lane": prev, "hit": None})
        if random.random() < eighth:
            prev = pick_lane(prev)
            notes.append({"type": "tap", "t": t + beat / 2, "lane": prev, "hit": None})
        t += beat
    return notes