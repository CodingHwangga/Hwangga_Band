import json, os

# main.py와 같은 폴더에 저장
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hwangga_save.json")

def load():
    """저장 파일 읽기. 없거나 깨졌으면 처음 상태로"""
    try:
        with open(SAVE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"unlocked": 1, "fans": 0, "best": {}}

def save(data):
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f)