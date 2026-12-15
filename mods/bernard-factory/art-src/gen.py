# 코딩공장 픽셀아트 생성기 (네온 디스토피아)
# 실행: python3 gen.py  →  ../art/*.png 생성
# 아트 1픽셀 = 화면 2pt = 레티나 4px. 모드에서는 (아트 크기 × 2)pt로 그려서 리샘플링이 없게 한다.
from PIL import Image
import math, os

PH = 4          # 아트 1픽셀당 물리 픽셀
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art")
H = 84          # 장면 높이(아트 px) → 168pt
FLOOR = 64      # 바닥 시작 행
BELT = 50       # 컨베이어 윗면 행
TILE = 48       # 가운데 라인 타일 폭
LEFT_W = 168    # 휴게실 폭 (간판 "코딩공장"이 들어가는 폭)
RIGHT_W = 168   # 하역장 + 사장실 폭
WAIN_TOP = 44   # 아래쪽 판넬 벽 시작

def C(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def mix(a, b, t):
    a = C(a) if isinstance(a, str) else a
    b = C(b) if isinstance(b, str) else b
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def noise(x, y, k=0):
    v = (x * 374761393 + y * 668265263 + k * 2147483647) & 0xFFFFFFFF
    v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF
    return (v ^ (v >> 16)) / 0xFFFFFFFF

# ── 팔레트 ──
O = "#07080f"                                                    # 외곽선
M = ["#12141f", "#1e2232", "#2e3448", "#465068", "#6a7896", "#9aa8c8"]   # 어두운 금속
PINK, CYAN, LIME, AMBER, RED, PURPLE = "#ff3df0", "#38e8ff", "#c8ff3a", "#ffb347", "#ff2a6d", "#9b5cff"
CARD = ["#5a3a1e", "#8a5a2e", "#a8743f", "#c8955a"]


class Canvas:
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.px = [[(C(bg) + (255,)) if bg else (0, 0, 0, 0) for _ in range(w)] for _ in range(h)]
        self.lights = []

    def s(self, x, y, c, a=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            c = C(c) if isinstance(c, str) else c
            self.px[y][x] = tuple(c[:3]) + (a,)

    def get(self, x, y):
        return self.px[y][x][:3]

    def clear(self, x, y, w, h):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < self.w and 0 <= yy < self.h:
                    self.px[yy][xx] = (0, 0, 0, 0)

    def r(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.s(xx, yy, c)

    def box(self, x, y, w, h, fill, edge=O):
        self.r(x, y, w, h, edge)
        self.r(x + 1, y + 1, w - 2, h - 2, fill)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.s(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def spr(self, x, y, rows, pal):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in pal:
                    self.s(x + dx, y + dy, pal[ch])

    def light(self, x, y, col, rad, k=0.4, squash=1.6):
        self.lights.append((x, y, C(col), rad, k, squash))

    def bake_lights(self):
        for (lx, ly, col, rad, k, sq) in self.lights:
            for y in range(max(0, int(ly - rad)), min(self.h, int(ly + rad + 1))):
                for x in range(max(0, int(lx - rad * sq)), min(self.w, int(lx + rad * sq + 1))):
                    d = math.hypot((x - lx) / sq, y - ly)
                    if d < rad:
                        p = self.px[y][x]
                        if p[3] == 0:
                            continue
                        t = (1 - d / rad) ** 2 * k
                        self.px[y][x] = tuple(min(255, int(p[i] + col[i] * t)) for i in range(3)) + (p[3],)

    def save(self, name, scale=PH):
        self.bake_lights()
        img = Image.new("RGBA", (self.w, self.h))
        img.putdata([c for row in self.px for c in row])
        img.resize((self.w * scale, self.h * scale), Image.NEAREST).save(os.path.join(OUT, name))
        print(f"{name}: {self.w}x{self.h} art → {self.w * 2}x{self.h * 2}pt")


# ───────────── 배경 공통 ─────────────
def wall(cv, x0, x1, ox=0):
    for y in range(FLOOR):
        for x in range(x0, x1):
            gx = x + ox
            if y < WAIN_TOP:
                # 그을린 콘크리트 + 녹물 자국
                c = mix("#161a2a", "#222842", y / WAIN_TOP)
                n = noise(gx // 2, y // 2, 1)
                if n > 0.88:
                    c = mix(c, "#0c0e18", 0.5)
                elif n < 0.08:
                    c = mix(c, "#323a5a", 0.5)
                if noise(gx, 0, 7) > 0.93 and y > 10:   # 세로로 흘러내린 얼룩
                    c = mix(c, "#3a2a2a", 0.35)
                if gx % 24 == 0 or y % 15 == 0:
                    c = mix(c, "#0a0c16", 0.6)
            else:
                c = C("#1c2236") if (gx // 12) % 2 == 0 else C("#171c2e")
                if gx % 12 == 0:
                    c = C("#0c0f1c")
                elif gx % 12 == 1:
                    c = C("#2c3550")
            cv.s(x, y, c)
    for x in range(x0, x1):
        gx = x + ox
        cv.s(x, WAIN_TOP - 2, O)
        cv.s(x, WAIN_TOP - 1, "#ff9a2a" if (gx // 3) % 2 else "#141414")   # 경고 줄무늬
        cv.s(x, WAIN_TOP, O)
        cv.s(x, FLOOR - 1, O)
        cv.s(x, 0, O)
        cv.s(x, 1, M[1])
        cv.s(x, 2, M[0])
    hpipe(cv, x0, x1, 5, ox)
    for x in range(x0, x1):   # 천장 네온 띠
        cv.s(x, 13, PINK if (x + ox) % 48 < 46 else "#3a1040")
    cv.light((x0 + x1) / 2, 13, PINK, 9, 0.18, squash=(x1 - x0) / 14)
    # 늘어진 케이블
    for k in range(x0 // 32, x1 // 32 + 1):
        cx_ = k * 32 + 10 - ox % 32
        for i in range(22):
            yy = 12 + int(4 * math.sin(math.pi * i / 21))
            cv.s(cx_ + i, yy, "#05060c")

def hpipe(cv, x0, x1, y, ox=0, joint=24):
    shades = [O, CYAN, M[4], None, M[2], M[1], O]   # 위쪽 시안 림라이트
    for x in range(x0, x1):
        gx = x + ox
        for i, c in enumerate(shades):
            cv.s(x, y + i, (M[3] if (gx + i) % 2 else M[2]) if c is None else c)
        if i and gx % joint in (0, 1, 2):
            for i in range(1, 6):
                cv.s(x, y + i, M[4] if gx % joint == 0 else (M[1] if gx % joint == 2 else M[3]))
            cv.s(x, y - 1, O)
            cv.s(x, y + 7, O)

def vpipe(cv, x, y0, y1):
    shades = [O, CYAN, M[3], M[2], M[1], O]
    for y in range(y0, y1):
        for i, c in enumerate(shades):
            cv.s(x + i, y, c)
        if (y - y0) % 14 in (0, 1):
            for i in range(1, 5):
                cv.s(x + i, y, M[4] if (y - y0) % 14 == 0 else M[0])

def vent(cv, x, y, w, h):
    cv.box(x, y, w, h, M[1])
    for yy in range(y + 2, y + h - 1, 2):
        cv.r(x + 2, yy, w - 4, 1, O)
        cv.r(x + 2, yy + 1, w - 4, 1, M[3])

def floor(cv, x0, x1, ox=0):
    # 젖은 금속 바닥: 체크 + 네온 반사 + 물웅덩이
    rows = [(FLOOR, 4), (FLOOR + 4, 5), (FLOOR + 9, 5), (FLOOR + 14, 6)]
    for ri, (y0, h) in enumerate(rows):
        tw = 12 + ri * 4
        off = (tw // 2) * (ri % 2)
        for y in range(y0, min(H, y0 + h)):
            for x in range(x0, x1):
                gx = x + ox + off
                k = (gx // tw + ri) % 2
                c = C("#1e2236") if k else C("#14172a")
                if y == y0 or gx % tw == 0:
                    c = C("#0a0c16")
                elif y == y0 + 1 and k:
                    c = mix(c, "#4a5478", 0.35)
                cv.s(x, y, c)
    for x in range(x0, x1):
        gx = x + ox
        cv.s(x, FLOOR, O)
        # 벽 네온 반사 (흔들리는 세로 줄)
        if gx % 6 == 0:
            for y in range(FLOOR + 2, FLOOR + 9, 2):
                cv.s(x, y, mix(cv.get(x, y), PINK, 0.35))
        # 물웅덩이
        if noise(gx // 20, 3, 11) > 0.55 and gx % 20 < 13:
            y = FLOOR + 12 + int(noise(gx // 20, 4, 12) * 4)
            cv.s(x, y, mix(cv.get(x, y), CYAN, 0.45))
            cv.s(x, y + 1, mix(cv.get(x, y + 1), "#0a0c16", 0.5))

# 한글 픽셀 글자 (9x11, 직접 그림)
HANGUL = {
    "버": ["1..1..1..", "1..1..1..", "1..1..1..", "1111..1..", "1..1111..", "1..1..1..", "1111..1..", "......1..", "......1..", "......1.."],
    "나": ["1.....1..", "1.....1..", "1.....1..", "1.....1..", "1.....111", "1.....1..", "1.....1..", "11111.1..", "......1..", "......1.."],
    "드": [".1111111.", ".1.......", ".1.......", ".1.......", ".1111111.", ".........", ".........", "111111111", ".........", "........."],
    "공": ["1111111..", "......1..", "......1..", "....1....", "111111111", ".........", "..11111..", ".1.....1.", ".1.....1.", "..11111.."],
    "장": ["11111.1..", "..1...1..", "..1...111", ".1.1..1..", "1...1.1..", ".........", "..11111..", ".1.....1.", ".1.....1.", "..11111.."],
    "출": ["....1....", "..11111..", "...1.1...", ".11...11.", "111111111", "....1....", ".1111111.", ".......1.", ".1111111.", ".1.......", ".1111111."],
    "코": [".1111111.", ".......1.", ".1111111.", ".......1.", ".......1.", "....1....", "....1....", "111111111", ".........", "........."],
    "딩": ["11111.1..", "1.....1..", "1.....1..", "11111.1..", "......1..", ".........", "..11111..", ".1.....1.", ".1.....1.", "..11111.."],
    "고": [".1111111.", ".......1.", ".......1.", ".......1.", ".......1.", "....1....", "....1....", "111111111", ".........", "........."],
}

# 영문 픽셀 글자 (4x7, 가는 글자는 더 좁게). 한글(10줄) 높이에 맞춰 가운데에 놓는다
LATIN = {
    "A": [".11.", "1..1", "1..1", "1111", "1..1", "1..1", "1..1"],
    "C": [".111", "1...", "1...", "1...", "1...", "1...", ".111"],
    "D": ["111.", "1..1", "1..1", "1..1", "1..1", "1..1", "111."],
    "F": ["1111", "1...", "1...", "111.", "1...", "1...", "1..."],
    "G": [".111", "1...", "1...", "1.11", "1..1", "1..1", ".111"],
    "H": ["1..1", "1..1", "1..1", "1111", "1..1", "1..1", "1..1"],
    "I": ["111", ".1.", ".1.", ".1.", ".1.", ".1.", "111"],
    "N": ["1..1", "11.1", "11.1", "1.11", "1.11", "1..1", "1..1"],
    "O": [".11.", "1..1", "1..1", "1..1", "1..1", "1..1", ".11."],
    "P": ["111.", "1..1", "1..1", "111.", "1...", "1...", "1..."],
    "R": ["111.", "1..1", "1..1", "111.", "1.1.", "1..1", "1..1"],
    "S": [".111", "1...", "1...", ".11.", "...1", "...1", "111."],
    "T": ["111", ".1.", ".1.", ".1.", ".1.", ".1.", ".1."],
    "Y": ["1.1", "1.1", "1.1", ".1.", ".1.", ".1.", ".1."],
    " ": ["..", "..", "..", "..", "..", "..", ".."],
}

def glyph(ch):
    """(그림, 다음 글자까지 폭, 세로 여백)"""
    if ch in HANGUL:
        return HANGUL[ch], 10, 0
    g = LATIN[ch]
    return g, len(g[0]) + 1, 1

def text_width(txt, scale=2):
    return sum(glyph(ch)[1] for ch in txt) * scale - scale

def neon_hangul(cv, x, y, txt, col, scale=2):
    """네온관 글씨: 색 외곽 + 밝은 심지 (한글·영문 모두)"""
    core = mix(col, (255, 255, 255), 0.6)
    for ch in txt:
        g, adv, top = glyph(ch)
        y0, y = y, y + top * scale
        for dy, row in enumerate(g):
            for dx, b in enumerate(row):
                if b == "1":
                    cv.r(x + dx * scale, y + dy * scale, scale, scale, col)
        if scale >= 2:
            for dy, row in enumerate(g):
                for dx, b in enumerate(row):
                    if b == "1":
                        cv.s(x + dx * scale, y + dy * scale, core)
        y = y0
        x += adv * scale
    return x


# ───────────── 1. 휴게실 (왼쪽) ─────────────
# 언어별 그림 속 글자: 간판 두 단어(분홍, 시안)와 출고장 간판
ART_TEXT = {
    "ko": {"sign": ("코딩", "공장"), "dock": "출고"},
    "en": {"sign": ("CODING ", "FACTORY"), "dock": "SHIP"},
}

def bg_left(lang="ko"):
    W = LEFT_W
    cv = Canvas(W, H, "#000000")
    wall(cv, 0, W)
    floor(cv, 0, W)
    # 네온 간판
    cv.r(34, 2, 1, 8, M[2])
    cv.r(130, 2, 1, 8, M[2])
    cv.box(3, 10, 160, 29, "#0b0716")
    cv.r(4, 11, 158, 1, "#1e1430")
    # "코딩"(분홍) + "공장"(시안)을 간판 가운데에 둔다
    a, b = ART_TEXT[lang]["sign"]
    x0 = 3 + (160 - text_width(a + b)) // 2
    x = neon_hangul(cv, x0, 15, a, PINK)
    neon_hangul(cv, x, 15, b, CYAN)
    cv.light(x0 + (x - x0) / 2, 25, PINK, 18, 0.32, squash=2.2)
    cv.light(x + (x - x0) / 2, 25, CYAN, 20, 0.28, squash=2.4)
    # 자판기 (네온 분홍)
    VX, VY = 6, FLOOR - 32
    cv.box(VX, VY, 20, 32, "#7a1a74")
    cv.r(VX + 1, VY + 1, 18, 2, PINK)
    cv.box(VX + 3, VY + 4, 14, 14, "#0c1830")
    for i, col in enumerate([CYAN, AMBER, PINK, LIME, CYAN, RED]):
        cx_, cy_ = VX + 5 + (i % 3) * 4, VY + 6 + (i // 3) * 6
        cv.r(cx_, cy_, 2, 4, col)
        cv.s(cx_, cy_, "#ffffff")
    cv.r(VX + 4, VY + 11, 12, 1, M[3])
    cv.r(VX + 4, VY + 17, 12, 1, M[3])
    cv.box(VX + 3, VY + 20, 9, 4, M[0])
    cv.r(VX + 4, VY + 21, 4, 1, CYAN)
    cv.r(VX + 14, VY + 20, 2, 2, LIME)
    cv.box(VX + 3, VY + 26, 14, 4, O)
    cv.r(VX + 1, VY + 3, 1, 28, PINK)
    cv.light(VX + 10, VY + 14, PINK, 14, 0.35)
    cv.light(VX + 10, VY + 10, CYAN, 7, 0.25)
    # 벤치 (녹슨 금속)
    cv.box(36, FLOOR - 9, 40, 4, M[2])
    cv.r(37, FLOOR - 8, 38, 1, M[4])
    cv.r(39, FLOOR - 5, 2, 6, O)
    cv.r(71, FLOOR - 5, 2, 6, O)
    cv.box(36, FLOOR - 20, 40, 3, M[2])
    cv.r(37, FLOOR - 19, 38, 1, M[4])
    cv.r(40, FLOOR - 17, 2, 8, O)
    cv.r(70, FLOOR - 17, 2, 8, O)
    # 시든 화분
    PLANT = ["....g.....", "...gG..g..", "..g.Gg.G..", "...gGgg...", "....gG....",
             "...ooooo..", "..oPPPPPo.", "..oPpPPPo.", "..oPPPPPo.", "...ooooo.."]
    cv.spr(96, FLOOR - 10, PLANT, {"g": "#4a5a2a", "G": "#7a8a3a", "o": O, "P": "#3a2a3a", "p": "#5a4058"})
    # 디지털 시계 (깜빡이는 시간)
    cv.box(104, 44, 18, 8, O)
    for i, col in enumerate([RED, RED, None, RED, RED]):
        if col:
            cv.r(106 + i * 3, 46, 2, 4, col)
        else:
            cv.s(106 + i * 3, 47, RED)
            cv.s(106 + i * 3, 49, RED)
    cv.light(113, 48, RED, 6, 0.3)
    # 경계 기둥
    cv.r(W - 5, 0, 1, FLOOR, O)
    cv.r(W - 4, 0, 1, FLOOR, CYAN)
    cv.r(W - 3, 0, 1, FLOOR, M[3])
    cv.r(W - 2, 0, 1, FLOOR, M[2])
    cv.r(W - 1, 0, 1, FLOOR, O)
    cv.light(W - 4, 30, CYAN, 10, 0.18, squash=0.6)
    cv.save(f"bg-left-{lang}.png")


# ───────────── 2. 생산 라인 벽 타일 (4종) ─────────────
def boss_poster(cv, x, y):
    """감시 포스터: 선글라스 낀 버나드 얼굴 + 분홍 테"""
    cv.box(x, y, 16, 20, "#1a0a22")
    cv.r(x + 1, y + 1, 14, 1, PINK)
    cv.r(x + 1, y + 18, 14, 1, PINK)
    FACE = ["...kkkkkk...", "..kkkkkkkk..", ".kkSSSSSSkk.", ".kSSSSSSSSk.", ".GGGGSSGGGG.",
            ".GccGSSGccG.", "..SSSSSSSS..", "..SSSmmSSS..", "...SSSSSS...", "..nnwppwnn..", ".nnnwppwnnn."]
    cv.spr(x + 2, y + 3, FACE, {"k": "#0a0a12", "S": "#e8b890", "G": "#05050a", "c": CYAN, "m": "#8a3a3a",
                                "n": "#14141e", "w": "#d8d8e8", "p": PINK})
    cv.r(x + 2, y + 15, 12, 2, "#2a0a30")
    for i in range(4):
        cv.r(x + 3 + i * 3, y + 15, 2, 1, PINK)   # 글자 자리(점선)
    cv.light(x + 8, y + 10, PINK, 9, 0.18)

def camera(cv, x, y):
    cv.r(x + 6, y, 1, 4, M[3])
    cv.box(x, y + 3, 9, 5, M[2])
    cv.r(x + 1, y + 4, 7, 1, M[4])
    cv.r(x - 2, y + 4, 2, 3, O)
    cv.s(x - 1, y + 5, RED)
    cv.light(x - 1, y + 5, RED, 4, 0.5)

def city_window(cv, x0, y0, w, h, seed):
    cv.box(x0 - 1, y0 - 1, w + 2, h + 2, M[2])
    for y in range(h):
        cv.r(x0, y0 + y, w, 1, mix("#2a0e46", "#0c1636", y / h))
    for i in range(w // 4 + 1):
        bh = 4 + int(noise(i, seed, 3) * (h - 4))
        bx = x0 + i * 4
        for yy in range(y0 + h - bh, y0 + h):
            for xx in range(bx, min(bx + 3, x0 + w)):
                cv.s(xx, yy, "#080a18")
        for wy in range(y0 + h - bh + 1, y0 + h, 2):
            for wx in (bx, bx + 2):
                if wx < x0 + w and noise(wx, wy, 5 + seed) > 0.55:
                    cv.s(wx, wy, [AMBER, CYAN, PINK][int(noise(wx, wy, 6) * 3)])
    # 거대 홀로그램 광고판
    cv.r(x0 + 3, y0 + 3, 8, 5, "#3a1450")
    cv.r(x0 + 4, y0 + 4, 6, 3, PINK)
    cv.r(x0 + 5, y0 + 5, 4, 1, "#ffd0fb")
    # 빗줄기 + 스모그
    for y in range(h):
        for x in range(w):
            if noise(x + x0, y // 3, 21) > 0.9:
                cv.s(x0 + x, y0 + y, mix(cv.get(x0 + x, y0 + y), "#8aa0d0", 0.5))
    for x in range(w):
        for y in range(h - 4, h):
            cv.s(x0 + x, y0 + y, mix(cv.get(x0 + x, y0 + y), "#3a2a5a", 0.35))
    cv.r(x0 + w // 2, y0, 1, h, M[2])
    cv.r(x0, y0 + h // 2, w, 1, M[2])

def bg_mid(variant):
    cv = Canvas(TILE, H, "#000000")
    wall(cv, 0, TILE)
    floor(cv, 0, TILE)
    if variant == 0:
        vent(cv, 6, 18, 18, 14)
        vpipe(cv, 32, 14, WAIN_TOP - 2)
        cv.box(29, 26, 12, 8, M[2])
        cv.r(31, 28, 3, 3, RED)
        cv.r(36, 28, 3, 3, LIME)
        camera(cv, 12, 15)
    elif variant == 1:
        boss_poster(cv, 6, 17)
        cv.box(30, 18, 14, 11, M[1])     # 계기판
        cv.r(32, 20, 3, 2, RED)
        cv.r(36, 20, 3, 2, AMBER)
        cv.r(32, 24, 10, 2, "#0a1a14")
        for i in range(10):
            cv.s(32 + i, 25 - (i * 7 % 3 == 0), LIME)
        cv.light(37, 24, LIME, 6, 0.25)
    elif variant == 2:
        # 용광로 창 (붉은 열기)
        cv.box(8, 16, 32, 24, M[1])
        cv.r(9, 17, 30, 1, M[3])
        for y in range(19, 38):
            for x in range(11, 37):
                t = abs(x - 24) / 13 + abs(y - 31) / 13
                c = "#ffe08a" if t < 0.4 else ("#ff9a2a" if t < 0.75 else ("#e8452a" if t < 1.05 else "#7a1a2a"))
                if 0.7 < t < 0.8 and (x + y) % 2:
                    c = "#ff9a2a"
                if 1.0 < t < 1.1 and (x + y) % 2:
                    c = "#e8452a"
                cv.s(x, y, c)
        for x in range(11, 37, 6):
            cv.r(x, 19, 1, 19, M[0])
        cv.light(24, 30, "#ff6a2a", 22, 0.35, squash=1.4)
    else:
        city_window(cv, 8, 16, 32, 22, 3)
        cv.light(24, 26, PURPLE, 18, 0.18)
    cv.save(f"bg-mid-{variant}.png")


BELT_H = FLOOR - BELT + 3

def belt_row(cv, x, y):
    roll = x % 4
    cv.s(x, y, O)
    cv.s(x, y + 1, M[4] if roll == 0 else (M[3] if roll == 1 else M[0]))
    cv.s(x, y + 2, M[2] if roll < 2 else O)
    cv.s(x, y + 3, O)
    cv.s(x, y + 4, M[3])
    cv.s(x, y + 5, M[2])
    cv.s(x, y + 6, CYAN)                                   # 네온 띠
    cv.s(x, y + 7, mix(M[2], CYAN, 0.35))
    cv.s(x, y + 8, "#ff9a2a" if (x // 3) % 2 else "#141414")   # 경고 줄무늬
    cv.s(x, y + 9, M[1])
    cv.s(x, y + 10, M[1])
    cv.s(x, y + 11, O)

def belt():
    cv = Canvas(TILE, BELT_H)
    for x in range(TILE):
        belt_row(cv, x, 0)
    for lx in (8, 32):
        for y in range(12, BELT_H - 1):
            cv.s(lx, y, O)
            cv.s(lx + 1, y, M[3])
            cv.s(lx + 2, y, M[1])
            cv.s(lx + 3, y, O)
        cv.r(lx - 1, BELT_H - 2, 6, 2, O)
        cv.r(lx, BELT_H - 2, 4, 1, M[2])
    cv.save("belt.png")


# ───────────── 3. 하역장 + 사장실 (오른쪽) ─────────────
def crate(cv, x, y):
    cv.box(x, y, 12, 10, CARD[1])
    cv.r(x + 1, y + 1, 10, 3, CARD[2])
    cv.r(x + 1, y + 4, 10, 1, CARD[0])
    cv.r(x + 5, y + 1, 2, 3, CARD[3])
    cv.r(x + 8, y + 6, 2, 2, CYAN)   # 바코드 라벨 빛

def bg_right(lang="ko"):
    W = RIGHT_W
    cv = Canvas(W, H, "#000000")
    wall(cv, 0, W)
    floor(cv, 0, W)
    for x in range(0, 14):
        belt_row(cv, x, BELT)
    cv.box(13, BELT - 1, 4, 13, M[3])
    cv.r(14, BELT + 1, 2, 9, M[4])
    crate(cv, 22, FLOOR + 4)
    crate(cv, 34, FLOOR + 4)
    crate(cv, 28, FLOOR - 5)
    # 하역장 문
    DX, DY, DW = 52, 28, 68
    cv.r(DX - 3, DY - 3, DW + 6, FLOOR - DY + 3, O)
    for y in range(DY, FLOOR):
        cv.r(DX, y, DW, 1, mix("#06070e", "#141830", (y - DY) / (FLOOR - DY)))
    for y in range(DY, DY + 9):
        cv.r(DX, y, DW, 1, M[3] if y % 3 else M[1])
    cv.r(DX, DY + 9, DW, 1, O)
    cv.r(DX, DY + 10, DW, 1, LIME)
    cv.light(DX + DW / 2, DY + 10, LIME, 10, 0.18, squash=4)
    for px_ in (DX - 6, DX + DW + 3):
        for y in range(DY - 3, FLOOR):
            for k in range(3):
                cv.s(px_ + k, y, "#ff9a2a" if ((y + k) // 3) % 2 else O)
    # 출고 네온 간판
    SX = DX + DW // 2 - 14
    cv.box(SX, DY - 19, 28, 15, "#07120c")
    dock = ART_TEXT[lang]["dock"]
    neon_hangul(cv, SX + (28 - text_width(dock, 1)) // 2, DY - 17, dock, LIME, 1)
    cv.light(SX + 14, DY - 11, LIME, 12, 0.32, squash=2)
    cv.r(DX, FLOOR, DW, 3, M[1])
    cv.r(DX, FLOOR, DW, 1, M[3])
    for x in range(DX, DX + DW, 5):
        cv.r(x, FLOOR + 1, 2, 1, "#ff9a2a")
    # 사장실 메자닌: 보랏빛 네온 펜트하우스
    OX = 124
    cv.r(OX, 0, W - OX, 30, O)
    cv.box(OX + 2, 3, 26, 22, M[2])
    for y in range(4, 24):
        cv.r(OX + 3, y, 24, 1, mix("#4a1a6a", "#1a0a30", (y - 4) / 20))
    cv.r(OX + 3, 4, 24, 1, PINK)
    for y in range(5, 24):   # 창 밖 빗줄기
        for x in range(OX + 3, OX + 27):
            if noise(x, y // 2, 31) > 0.92:
                cv.s(x, y, mix(cv.get(x, y), "#b0a0ff", 0.4))
    cv.r(OX + 30, 3, W - OX - 30, 25, "#120a1e")
    # 금고 + 트로피(성공한 사장님)
    cv.box(OX + 32, 13, 11, 12, M[3])
    cv.r(OX + 36, 17, 3, 3, M[1])
    cv.s(OX + 37, 18, AMBER)
    cv.r(OX + 35, 6, 5, 3, "#ffd23f")
    cv.r(OX + 37, 9, 1, 2, "#ffd23f")
    cv.r(OX + 35, 11, 5, 1, "#ffd23f")
    cv.light(OX + 37, 8, "#ffd23f", 5, 0.35)
    cv.r(OX + 30, 26, W - OX - 30, 2, PURPLE)
    cv.light(OX + 15, 14, PURPLE, 18, 0.35)
    cv.light(OX + 15, 4, PINK, 10, 0.3, squash=2.4)
    cv.r(OX - 10, 28, W - OX + 10, 3, M[1])
    cv.r(OX - 10, 28, W - OX + 10, 1, PINK)
    cv.r(OX - 10, 31, W - OX + 10, 1, O)
    for x in range(OX - 10, W, 5):
        cv.r(x, 32, 1, 6, M[2])
    cv.r(OX - 10, 37, W - OX + 10, 2, M[3])
    cv.r(OX - 10, 39, W - OX + 10, 1, O)
    cv.light(OX + 20, 29, PINK, 10, 0.2, squash=3)
    for i in range(8):
        cv.r(OX - 14 - i * 3, 32 + i * 4, 6, 2, M[3])
        cv.r(OX - 14 - i * 3, 34 + i * 4, 6, 1, O)
    camera(cv, OX - 20, 15)
    cv.save(f"bg-right-{lang}.png")


# ───────────── 4. 스프라이트 ─────────────
HELMET = {"working": CYAN, "blocked": RED, "done": "#7dff8a", "idle": "#6a7090"}

def pal(hel):
    hc = C(hel)
    return {"o": O, "H": hc, "h": mix(hc, (255, 255, 255), 0.55), "d": mix(hc, (0, 0, 0), 0.45),
            "S": "#e8b890", "s": "#b88a6a", "e": "#0a0a12", "k": "#0a0a12", "m": "#8a4a4a",
            "V": "#2c3350", "v": LIME, "W": "#5a6488", "w": "#424a6a", "B": "#14141e",
            "r": "#ff3df0", "R": "#a01a90"}

# 14x24 작업자: 남색 작업복 + 형광 반사띠
HEAD = ["....oooooo....", "...oHHhhHHo...", "..oHHhHHHHHo..", "..oHhHHHHHdo..",
        ".oddddddddddo.", "oddddddddddddo", "..okSSSSSSko..", "..okSSSSSSko..",
        "..oSSeSSeSSo..", "..oSsSSSSsSo..", "...oSSmmSSo...", "....oSSSSo...."]
LEGS = ["...oVVVVVVo...", "...oVVooVVo...", "...oVVooVVo...", "...oBBooBBo...", "..oBBBooBBBo.."]
BODY = ["..ooWWVVWWoo..", ".oWWWVVVVWWWo.", ".oWwVVVVVVwWo.", "oWWovvvvvvoWWo",
        "oWwoVVVVVVowWo", "oSSoVVVVVVoSSo", ".oooVVVVVVooo."] + LEGS
WK = HEAD + BODY
WK_UP = ["oSo.oooooo.oSo", "oSooHHhhHHooSo", "oWoHHhHHHHHoWo", "oWoHhHHHHHdoWo",
         "oWddddddddddWo", "oWddddddddddWo", "..okSSSSSSko..", "..okSSSSSSko..",
         "..oSSeSSeSSo..", "..oSsSSSSsSo..", "...oSSooSSo...", "....oSSSSo....",
         "..ooVVVVVVoo..", "..oWVVVVVVWo..", "..oWvvvvvvWo..", "...oVVVVVVo...",
         "...oVVVVVVo...", "...oVVVVVVo...", "...oVVVVVVo..."] + LEGS
WK_SIT = HEAD + ["..ooWWVVWWoo..", ".oWWWVVVVWWWo.", ".oWwVVVVVVwWo.", "oWWovvvvvvoWWo",
                 "oWwoVVVVVVowWo", "oSSoVVVVVVoSro", ".oooVVVVVVooRo", "..oVVVVVVVVo..",
                 "..oVVVVVVVVo..", "...oVVooVVo...", "...oBBooBBo...", ".............."]
WK_CAN = HEAD + ["..ooWWVVWWoo..", ".oWWWVVVVWWWo.", ".oWwVVVVVVwWo.", "oWWovvvvvvorro",
                 "oWwoVVVVVVorRo", "oSSoVVVVVVoSSo", ".oooVVVVVVooo."] + LEGS

def worker_canvas(rows, p, w=None):
    w = w or max(len(r) for r in rows)
    cv = Canvas(w, len(rows))
    cv.spr(0, 0, rows, p)
    return cv

def arm(cv, pts, p):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                cv.line(x0 + dx, y0 + dy, x1 + dx, y1 + dy, O)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.line(x0, y0, x1, y1, p["W"])
    cv.s(*pts[-1], p["S"])

def hammer_frames():
    p = pal(HELMET["working"])
    a = worker_canvas(WK, p, 20)
    a.clear(10, 15, 4, 4)
    for y in (15, 16, 17):
        a.s(10, y, O)
    arm(a, [(11, 14), (14, 11), (15, 7)], p)
    a.line(15, 6, 16, 1, "#3a2a20")
    a.line(16, 6, 17, 1, "#5a4030")
    a.box(13, 0, 7, 3, M[4])
    a.r(14, 0, 5, 1, M[5])
    a.save("wk-hammer-a.png")
    b = worker_canvas(WK, p, 20)
    b.clear(10, 15, 4, 4)
    for y in (15, 16, 17):
        b.s(10, y, O)
    arm(b, [(11, 14), (14, 16), (16, 17)], p)
    b.line(16, 18, 18, 17, "#3a2a20")
    b.line(17, 18, 19, 17, "#5a4030")
    b.box(16, 18, 4, 6, M[4])
    b.r(17, 19, 1, 4, M[5])
    b.save("wk-hammer-b.png")

def drill_frames():
    p = pal(HELMET["working"])
    for name, dy in (("wk-drill-a.png", 0), ("wk-drill-b.png", 1)):
        c = worker_canvas(WK, p, 16)
        c.clear(0, 15, 14, 3)
        for x in (0, 13):
            c.s(x, 15, O)
            c.s(x, 16, O)
        c.r(1, 15, 2, 1, p["W"])
        c.r(11, 15, 2, 1, p["W"])
        c.r(4, 15 + dy, 6, 2, p["V"])
        c.box(4, 11 + dy, 7, 6, "#f2c94c")
        c.r(5, 12 + dy, 5, 1, "#ffe48a")
        c.r(5, 15 + dy, 5, 1, "#c89a20")
        c.s(9, 13 + dy, CYAN)                  # 드릴 LED
        c.r(3, 14 + dy, 2, 2, p["S"])
        c.r(10, 14 + dy, 2, 2, p["S"])
        c.r(6, 17 + dy, 3, 2, O)
        c.r(7, 19 + dy, 1, 4, M[5])
        c.save(name)
    sp = Canvas(9, 6)
    for (x, y, col) in ((0, 1, "#ffe48a"), (1, 3, AMBER), (2, 0, "#fff6c0"), (6, 0, "#fff6c0"),
                        (7, 2, "#ffe48a"), (8, 4, AMBER), (3, 4, "#ffe48a"), (5, 5, AMBER)):
        sp.s(x, y, col)
    sp.save("sparks.png")

def carry_box(cv):
    cv.box(2, 13, 10, 8, CARD[1])
    cv.r(3, 14, 8, 2, CARD[2])
    cv.r(3, 16, 8, 1, CARD[0])
    cv.r(6, 14, 2, 2, CARD[3])
    cv.r(8, 18, 2, 1, CYAN)
    cv.r(1, 16, 1, 3, "#e8b890")
    cv.r(12, 16, 1, 3, "#e8b890")
    cv.s(0, 16, O)
    cv.s(13, 16, O)

# 라인 동작 추가: 용접 / 단말기 타이핑 / 상자 나르기 / 클립보드 점검 (각 2프레임)
def visor(cv):
    # 용접 마스크: 얼굴을 어두운 차광판으로 덮는다
    cv.r(3, 6, 8, 4, "#16222a")
    cv.r(3, 6, 8, 1, O)
    cv.r(4, 7, 6, 1, CYAN)
    cv.r(3, 10, 8, 1, O)

def weld_frames():
    p = pal(HELMET["working"])
    for name, big in (("wk-weld-a.png", True), ("wk-weld-b.png", False)):
        c = worker_canvas(WK, p, 20)
        visor(c)
        c.clear(10, 15, 4, 4)
        for y in (15, 16, 17):
            c.s(10, y, O)
        arm(c, [(11, 14), (14, 15), (15, 16)], p)
        c.line(15, 17, 18, 20, O)
        c.line(16, 17, 18, 19, M[4])
        if big:
            for (x, y, col) in ((19, 21, "#ffffff"), (18, 21, "#bff6ff"), (19, 20, "#bff6ff"),
                                (19, 22, CYAN), (17, 22, CYAN), (16, 23, "#ffe48a")):
                c.s(x, y, col)
        else:
            c.s(19, 21, "#bff6ff")
            c.s(18, 22, CYAN)
        c.save(name)

def type_frames():
    p = pal(HELMET["working"])
    for name, k in (("wk-type-a.png", 0), ("wk-type-b.png", 1)):
        c = worker_canvas(WK, p, 22)
        # 작은 단말기 (오른쪽)
        c.box(13, 7, 9, 8, M[2])
        c.r(14, 8, 7, 6, "#04140e")
        for i, w in enumerate((5, 3, 4) if k == 0 else (3, 5, 2)):
            c.r(15, 9 + i * 2, w, 1, LIME)
        c.s(15 + (4 if k == 0 else 2), 13, "#ffffff")       # 커서
        c.r(17, 15, 1, 3, M[3])
        c.box(12, 17, 10, 2, M[3])
        c.r(13, 17, 8, 1, M[5])
        c.light(17, 11, LIME, 6, 0.25)
        # 두 손을 자판 위로
        c.clear(10, 15, 4, 4)
        for y in (15, 16, 17):
            c.s(10, y, O)
        arm(c, [(11, 14), (13, 16 - k)], p)
        c.save(name)

def carry_frames():
    p = pal(HELMET["working"])
    strides = (["...oVVVVVVo...", "...oVVooVVo...", "..oVVo..oVVo..", "..oBBo..oBBo..", ".oBBBo..oBBBo."],
               LEGS)
    for name, legs in zip(("wk-carry-a.png", "wk-carry-b.png"), strides):
        c = worker_canvas(HEAD + BODY[:7] + legs, p, 14)
        carry_box(c)
        c.save(name)

def clip_frames():
    p = pal(HELMET["working"])
    for name, k in (("wk-clip-a.png", 0), ("wk-clip-b.png", 1)):
        c = worker_canvas(WK, p, 16)
        # 클립보드를 가슴 앞에 든다
        c.box(7, 12, 8, 9, CARD[1])
        c.r(8, 14, 6, 6, "#e8ecf4")
        c.r(9, 11, 4, 2, M[4])
        for i in range(3):
            c.r(9, 15 + i * 2, 3, 1, "#8a94b0")
        c.s(12, 15, LIME)
        c.s(13, 14, LIME)
        if k:
            c.s(12, 17, LIME)
            c.s(13, 16, LIME)
        # 연필 든 손
        c.r(11 + k, 17 + k, 2, 2, p["S"])
        c.line(13 + k, 16 + k, 14 + k, 14 + k, AMBER)
        c.save(name)

def sprites():
    hammer_frames()
    drill_frames()
    weld_frames()
    type_frames()
    carry_frames()
    clip_frames()
    worker_canvas(WK_UP, pal(HELMET["blocked"])).save("wk-blocked.png")
    d = worker_canvas(WK, pal(HELMET["done"]))
    carry_box(d)
    d.save("wk-done.png")
    worker_canvas(WK_SIT, pal(HELMET["idle"])).save("wk-idle-sit.png")
    worker_canvas(WK_CAN, pal(HELMET["idle"])).save("wk-idle-can.png")
    # 조립 중인 부품: 금속 케이스 + 회로 + 전선
    g = Canvas(14, 10)
    g.box(0, 2, 14, 8, M[3])
    g.r(1, 3, 12, 1, M[5])
    g.r(1, 8, 12, 1, M[1])
    g.r(2, 4, 5, 4, "#0a1a14")
    g.r(3, 5, 3, 1, LIME)
    g.s(4, 6, LIME)
    g.r(8, 4, 4, 3, O)
    g.s(9, 5, RED)
    g.s(11, 5, CYAN)
    g.line(10, 2, 12, 0, RED)
    g.line(11, 2, 13, 0, CYAN)
    g.save("part.png")
    b = Canvas(12, 10)
    crate(b, 0, 0)
    b.save("box.png")
    # 버나드 (사장님): 올백 머리, 시안 반사 선글라스, 검은 수트, 네온 분홍 넥타이, 금 체인, 와인잔
    BOSS = ["....kkkkkkkk......", "...kkhkkkkkkk.....", "..kkkhhkkkkkkk....", "..kkSSSSSSSSkk....",
            "..kSSSSSSSSSSk....", "..GGGGGSSGGGGG....", "..GccGGSSGccGG....", "..SGGGGSSGGGGS....",
            "...SSSSssSSSS.....", "...SSSmmmmSSS..wgw", "....SSSSSSSS...wrw", "......SSSS......w.",
            "..nnnwwppwwnnn..w.", ".nnnnnwppwnnnnnnn.", "nnnnnnwppwnnnnnSS.", "nnnnnyyppyynnnnn..",
            "nnnNnnnppnnnnNnn..", "nnnNnnnnnnnnnNnn.."]
    bc = Canvas(18, len(BOSS))
    bc.spr(0, 0, BOSS, {"k": "#0a0a12", "h": "#3a3a5a", "S": "#e8b890", "s": "#b88a6a", "G": "#05050a",
                        "c": CYAN, "m": "#8a3a3a", "n": "#101018", "N": "#2a2a40", "w": "#d8d8f0",
                        "p": PINK, "y": "#ffd23f", "g": "#d8d8f0", "r": "#a0102a"})
    bc.save("boss.png")
    # 트럭 (뒷모습, 검정 + 네온)
    T = Canvas(40, 24)
    T.box(0, 0, 40, 18, "#1e2232")
    T.r(1, 1, 38, 1, CYAN)
    T.r(19, 1, 2, 16, O)
    for x in (1, 21):
        T.r(x + 1, 3, 16, 1, M[3])
        T.r(x + 1, 14, 16, 1, M[3])
    T.r(15, 7, 2, 4, M[4])
    T.r(23, 7, 2, 4, M[4])
    T.r(4, 6, 10, 4, "#2a0a30")
    T.r(5, 7, 8, 2, PINK)
    T.r(0, 17, 40, 3, O)
    T.r(1, 18, 38, 1, "#ff9a2a")
    T.r(1, 18, 4, 1, RED)
    T.r(35, 18, 4, 1, RED)
    for wx in (3, 31):
        T.box(wx, 20, 6, 4, "#0a0a12")
        T.r(wx + 1, 21, 4, 1, M[2])
    T.save("truck.png")
    worker_canvas([".ooooo.", "oRRhRRo", "oRhRRRo", "oRRRRRo", "ooooooo", "oMMMMMo", "ooooooo"],
                  {"o": O, "R": RED, "h": "#ffd0e0", "M": M[3]}).save("beacon.png")
    worker_canvas([".ooooooo.", "oWWWWWWWo", "oWWWrWWWo", "oWWWrWWWo", "oWWWrWWWo", "oWWWWWWWo",
                   "oWWWrWWWo", ".ooooooo.", "..oWo....", "..oo....."],
                  {"o": O, "W": "#ffffff", "r": RED}).save("bubble.png")
    worker_canvas(["oooo", "..o.", ".o..", "oooo"], {"o": "#9aa8ff"}).save("zzz.png")
    worker_canvas(["...ww.....", "..wWWw....", ".wWWWWw...", "..wWWWww..", "...wwWWWw.", "....wWWw..",
                   "...wWWw...", "..wWw.....", "...w......"], {"w": "#5a6488", "W": "#8a96c0"}).save("steam.png")

def glows():
    for name, col, (W, Hh), k in (("glow-red.png", RED, (40, 24), 140), ("glow-tail.png", RED, (16, 10), 140)):
        cv = Canvas(W, Hh)
        c = C(col)
        for y in range(Hh):
            for x in range(W):
                d = math.hypot((x - W / 2 + 0.5) / 1.6, y - Hh / 2 + 0.5)
                if d < Hh / 2:
                    a = int(((1 - d / (Hh / 2)) ** 2) * k)
                    if a > 0:
                        cv.s(x, y, c, a)
        cv.save(name)

def helmets():
    HM = ["..oooo..", ".oHhhHo.", "oHhHHHdo", "oHHHHHdo", "oddddddo", "dddddddd", "........"]
    for st, col in HELMET.items():
        worker_canvas(HM, pal(col)).save(f"helmet-{st}.png")


# 천장 구조물 (48x6 타일) — 공장 높이를 180pt로 늘리면서 위에 얹는다
CEIL_H = 6

def ceiling():
    cv = Canvas(TILE, CEIL_H, "#06070d")
    for x in range(TILE):
        cv.s(x, 4, M[1])
        cv.s(x, 5, M[0])
        if x % 8 in (0, 1):   # 트러스 사선
            pass
    for x in range(TILE):
        d = x % 12
        if d < 6:
            cv.s(x, 1 + d // 2, M[2])
        else:
            cv.s(x, 3 - (d - 6) // 2, M[2])
    cv.r(0, 0, TILE, 1, M[1])
    # 매달린 청록 형광등
    cv.r(14, 1, 1, 1, M[3])
    cv.r(10, 2, 9, 2, O)
    cv.r(11, 2, 7, 1, CYAN)
    cv.r(11, 3, 7, 1, mix(CYAN, (0, 0, 0), 0.4))
    cv.light(14, 3, CYAN, 6, 0.35, squash=2.5)
    cv.s(36, 2, RED)                     # 경고등 점
    cv.light(36, 2, RED, 3, 0.4)
    cv.save("ceiling.png")


# 상태줄 아이콘 (7x7 아트 → 14x14pt)
def status_icons():
    icons = {
        "rocket": (["...w...", "..wcw..", "..wcw..", "..www..", ".rwwwr.", ".r.a.r.", "...a..."],
                   {"w": "#dfe8ff", "c": CYAN, "r": RED, "a": AMBER}),
        "model": (["...a...", ".ooooo.", "oCoCoCo", "occccco", "oCCCCCo", "oCaaaCo", ".ooooo."],
                  {"a": RED, "o": O, "c": CYAN, "C": "#9aa8c8"}),
        "branch": (["g....g.", "g...g..", "g..g...", "gg.....", "g......", "g......", "g......"],
                   {"g": "#7dff8a"}),
        "cost": (["..ooo..", "...o...", ".ooooo.", "oyyYyyo", "oyYyyyo", "oyyYyyo", ".ooooo."],
                 {"o": "#8a6a1a", "y": "#ffd23f", "Y": "#fff2a0"}),
        "ctx": (["......c", "....c.c", "....c.c", "..c.c.c", "..c.c.c", "c.c.c.c", "ooooooo"],
                {"c": PINK, "o": "#6a7896"}),
    }
    for name, (rows, p) in icons.items():
        cv = Canvas(7, 7)
        cv.spr(0, 0, rows, p)
        cv.save(f"icon-{name}.png")


# 조수 인부 (12x16): 하위 에이전트. 주황 안전모 견습생이 렌치를 들고 서 있다 (움직이지 않는 그림)
HELPER = ["..oooooo....", ".oHHhhHHo...", "oHHhHHHHdo..", "oddddddddo..",
          ".okSSSSko...", ".oSeSSeSo...", ".oSSmmSSo...", "..oSSSSo....",
          ".oWVVVVWo...", "oWWvvvvWWoo.", "oSoVVVVoSSo.", ".ooVVVVoo...",
          "..oVVVVo....", "..oVooVo....", "..oBooBo....", ".oBBooBBo..."]

def helper_sprite():
    cv = worker_canvas(HELPER, pal(AMBER), 12)
    # 렌치
    cv.r(10, 6, 1, 4, M[4])
    cv.r(9, 5, 3, 1, M[5])
    cv.s(10, 5, O)
    cv.save("wk-helper.png")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    for lang in ART_TEXT:
        bg_left(lang)
        bg_right(lang)
    for v in range(4):
        bg_mid(v)
    belt()
    sprites()
    glows()
    helmets()
    ceiling()
    status_icons()
    helper_sprite()
