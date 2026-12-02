# 무대가 난이도를 정함: 뒤로 갈수록 빠르고 빽빽하게
STAGES = [
    {"name": "STREET BUSKING", "kr": "길거리 버스킹","theme": "street",
     "bpm": 99, "scroll": 1.8, "eighth": 0.00, "hold": 0.00, "call": 0.00, "fans": 100,
     "story": ["지나가던 사람들이", "하나둘 발걸음을 멈췄다.", "라이브 클럽에서 연락이 왔다!"]},
    {"name": "LIVE CLUB", "kr": "라이브 클럽","theme": "club",
     "bpm": 112, "scroll": 1.6, "eighth": 0.10, "hold": 0.12, "call": 0.00, "fans": 800,
     "story": ["작은 클럽이 꽉 찼다!", "대학 축제 무대에", "초대받았다."]},
    {"name": "CAMPUS FESTIVAL", "kr": "대학 축제","theme": "festival",
     "bpm": 129, "scroll": 1.4, "eighth": 0.20, "hold": 0.12, "call": 0.06, "fans": 5000,
     "story": ["떼창이 터졌다!", "대형 페스티벌에서", "헤드라이너 제안이 왔다."]},
    {"name": "MEGA FESTIVAL", "kr": "대형 페스티벌","theme": "mega",
     "bpm": 136, "scroll": 1.25, "eighth": 0.30, "hold": 0.15, "call": 0.08, "fans": 50000,
     "story": ["황가밴드, 세계로.", "그리고... 우주에서", "섭외가 왔다?!"]},
    {"name": "SPACE CONCERT", "kr": "우주 콘서트","theme": "space",
     "bpm": 144, "scroll": 1.1, "eighth": 0.35, "hold": 0.15, "call": 0.10, "fans": 1000000,
     "story": ["온 우주가 노래했다.", "황가밴드,", "우주 최고의 슈퍼스타가 되다."]},
     
]
# 비밀 무대 (무대 선택 화면에는 안 나옴, 타이틀에서 비밀 커맨드로만)
SECRET = {"name": "secret", "kr": "비밀 무대", "theme": "secret",
          "bpm": 144, "scroll": 1.25, "eighth": 0.3, "hold": 0.15, "call": 0.08,
          "fans": 20000, "story": []}