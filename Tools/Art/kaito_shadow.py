"""第 2 章：海斗の影（逃げた影）。v3 の案B（帽子なし・炎のような髪・本人の大きさ）をもとにした本番の絵。

描き方は Tools/Art/STYLE.md と、ほかの逃げた影（m1_assets.silhouette・ch1_more.shadow_set）と同じ：
- 形を真っ黒（night0）に塗り、外側 1 ドットを水色のふちにする（上半分 moon0、下半分 moon1）。光る所（目・ボール）は moon2。
- 半透明なし。伸び縮みは行を足す／抜く・位置をずらすだけ（拡大・縮小しない）。
- 影には陰影が無いので、左向きは右向きの絵をスクリプトの中で左右反転して作る（Unity の flipX は使わない）。

体は部品（頭・胴・もも・すね・腕・こぶし）を組んで姿勢を作る。全部のコマを同じ 32x52 のキャンバスに描き、
足元の中心（取り込みのピボット＝下の中央）を全コマでそろえる（走っている時に左右にがたつかない）。

髪：毛先 5 本。根元の位置と本数はどの向き・姿でも同じ。止まっている時は上へ立ち、走る時は後ろへなびく（炎が風を受ける）。
正面・後ろ姿は、本人の髪のツンツン（左・まん中・右）を細く長くしたもの（v3 の髪②）。

コマ（shadow_kaito_*）：
- 0〜3：待機（正面）。髪がゆらぐ
- move_{down,up,left,right}_0〜5：走る（上＝後ろ姿、下＝正面）
- corner_{left,right}_0〜2、corner_{down,up}_0〜1：角で止まる（投げる前の間）。セット → 足を上げる
- surprised_0〜2：驚く（髪が逆立ち、背がのびて、跳ねる）
- caught_0〜5：捕まる（じたばた → ふっと光る）
"""

import math

from PIL import Image, ImageDraw

import kaito
from palette import RAMPS, hex_to_rgba

W, H = 32, 52                 # キャンバス（全コマ共通）
AX, GY = 64, 120              # 作業用の方眼での「足元の中心」（AX-1 と AX の間）と地面の行
SPLIT = GY - 17               # ここより上のふちは moon0、下は moon1（体のまん中の高さ。コマごとに動かさない）

BODY = hex_to_rgba(RAMPS["night"][0])
MOON = [hex_to_rgba(c) for c in RAMPS["moon"]]
RIM_COLORS = [RAMPS["moon"][0], RAMPS["moon"][1]]

FRONT = kaito.compose("down", "nocap")     # 16x35、足の下は 33 行目
BACK = kaito.compose("up", "nocap")
SIDE = kaito.compose("right", "nocap")


# ---------------------------------------------------------------- 方眼に形を描く道具
class Pose:
    def __init__(self):
        self.fill = set()
        self.glow = set()

    def add(self, x, y, glow=False):
        p = (round(x), round(y))
        self.fill.add(p)
        if glow:
            self.glow.add(p)

    def rows(self, rows, x0, y0, keep=None):
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != "." and (keep is None or keep(x, y)):
                    self.add(x0 + x, y0 + y)

    def stamp(self, x, y, w):
        for dy in range(w):
            for dx in range(w):
                if w >= 3 and dx in (0, w - 1) and dy in (0, w - 1):
                    continue                       # 太い線の角を丸める
                self.add(x + dx - w // 2, y + dy - w // 2)

    def line(self, p0, p1, w=2):
        (x0, y0), (x1, y1) = p0, p1
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.stamp(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), w)

    def limb(self, pts, widths):
        for (a, b), w in zip(zip(pts, pts[1:]), widths):
            self.line(a, b, w)

    def poly(self, pts):
        img = Image.new("L", (AX * 2, GY + 20), 0)
        ImageDraw.Draw(img).polygon([(x, y) for x, y in pts], fill=255)
        px = img.load()
        for y in range(img.height):
            for x in range(img.width):
                if px[x, y]:
                    self.fill.add((x, y))

    def disc(self, x0, y0, w, h, glow=False):
        for y in range(h):
            for x in range(w):
                if x in (0, w - 1) and y in (0, h - 1) and w > 2 and h > 2:
                    continue
                self.add(x0 + x, y0 + y, glow)

    def ball(self, x, y, behind=False):
        """光るボール（中心 x, y の十字 5 ドット）。behind：奥の手なので、体に重なった所は隠れる（光らない）。"""
        for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
            p = (x + dx, y + dy)
            if behind and p in self.fill and p not in self.glow:
                continue
            self.add(*p, glow=True)

    def shift(self, dx, dy):
        self.fill = {(x + dx, y + dy) for (x, y) in self.fill}
        self.glow = {(x + dx, y + dy) for (x, y) in self.glow}
        return self

    def stretch(self, at, n):
        """at 行より上を n 行持ち上げ、すき間は at 行をくり返して埋める（背がのびる）。"""
        row = {x for (x, y) in self.fill if y == at}
        grow = lambda s: {(x, y - n) if y < at else (x, y) for (x, y) in s}
        self.fill, self.glow = grow(self.fill), grow(self.glow)
        self.fill |= {(x, at - i) for x in row for i in range(1, n + 1)}
        return self

    def squash(self, at, n):
        """at 行の上の n 行を抜いて、上を下ろす（背が縮む）。"""
        drop = lambda s: {(x, y + n) if y < at - n else (x, y) for (x, y) in s if not (at - n <= y < at)}
        self.fill, self.glow = drop(self.fill), drop(self.glow)
        return self

    def mirror(self):
        """左右反転（足元の中心のまわりで）。影には陰影が無いので反転してよい。"""
        flip = lambda s: {(2 * AX - 1 - x, y) for (x, y) in s}
        self.fill, self.glow = flip(self.fill), flip(self.glow)
        return self


def render(pose, wobble=0, bright=False):
    """32x52 のキャンバスに：黒い体・光る所・水色のふち。wobble は下半分を 3 行ごとに左右へずらす（影のゆらぎ）。"""
    fill, glow = set(), set()
    for (x, y) in pose.fill:
        dx = wobble if y > SPLIT and ((GY - y) // 3) % 2 == 0 else 0
        fill.add((x + dx, y))
        if (x, y) in pose.glow:
            glow.add((x + dx, y))
    left, top = AX - W // 2, GY + 2 - H
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for (x, y) in fill:
        cx, cy = x - left, y - top
        assert 1 <= cx < W - 1 and 1 <= cy < H - 1, f"キャンバスからはみ出す: {(cx, cy)}"
        px[cx, cy] = MOON[2] if (x, y) in glow else BODY
    up, down = (MOON[2], MOON[3]) if bright else (MOON[0], MOON[1])
    for (x, y) in fill:
        for (nx, ny) in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in fill:
                px[nx - left, ny - top] = up if ny <= SPLIT else down
    return img


# ---------------------------------------------------------------- 髪
# 横向きの毛先 5 本：根元（頭の絵の中の位置）と、止まっている時／走る時の向き（度。0＝右、-90＝上）と長さ
SIDE_SPIKES = [  # (根元 x, y,  立つ向き, 立つ長さ,  なびく向き, なびく長さ)
    # 立つ時は上向きにまとめる（横へ大きく開くと、開いた手のひらに見えた）。なびく時は 1 本ずつ向きをずらして先を離す
    (11, 4, -78, 4, -112, 4),     # 前
    (8, 3, -92, 6, -138, 7),      # まん中：いちばん長い
    (5, 4, -108, 5, -160, 8),
    (3, 6, -128, 3, -178, 6),
    (2, 9, -160, 2, -200, 4),     # えりあし
]


def spike(p, root, angle, length, base=3):
    """根元の広い三角（根元 base ドット → 先 1 ドット）。"""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    px_, py_ = -uy, ux
    rx, ry = root
    half = base / 2
    tip = (rx + ux * length, ry + uy * length)
    p.poly([(rx + px_ * half, ry + py_ * half), (rx - px_ * half, ry - py_ * half), tip])
    p.add(*tip)


def side_head(p, x0, y0, blow=0.0, grow=0, eye=True):
    """横向き（右）の頭。blow 0＝髪が立つ、1＝後ろへなびく。grow で毛先をのばす（ため・驚き）。"""
    p.rows(SIDE[:16], x0, y0, keep=lambda x, y: y <= 15 and not (y == 3))   # 本人の小さいツンツン（3 行目）は毛先に置きかえる
    for (rx, ry, a0, l0, a1, l1) in SIDE_SPIKES:
        angle = a0 + (a1 - a0) * blow
        length = l0 + (l1 - l0) * blow + grow
        spike(p, (x0 + rx, y0 + ry), angle, length)
    if eye:
        p.add(x0 + 11, y0 + 8, glow=True)
        p.add(x0 + 12, y0 + 8, glow=True)


# 正面・後ろ姿の毛先：本人の 3 本（左・まん中・右）を細く長く＋間に 2 本（v3 の髪②）
def front_hair(p, x0, y0, sway=0, grow=0):
    g = grow
    for (bx, by), (mx, my), (tx, ty), w in [
        ((3, 3), (1, -1), (0 + sway, -3 - g), 1),
        ((12, 3), (14, -1), (15 + sway, -3 - g), 1),
        ((7, 2), (7, -2), (8 + sway, -5 - g), 2),
        ((5, 4), (4, 0), (4 + sway, 0 - g), 1),
        ((10, 4), (11, 0), (11 + sway, 0 - g), 1),
    ]:
        p.line((x0 + bx, y0 + by), (x0 + mx, y0 + my - (g if w == 2 else 0)), w)
        p.line((x0 + mx, y0 + my - (g if w == 2 else 0)), (x0 + tx, y0 + ty), 1)


# ---------------------------------------------------------------- 正面・後ろ姿
FX, FY = AX - 8, GY - 33       # 本人の 16x35 の絵を置く位置（足元の中心をそろえる）


def front_body(p, view, legs=(0, 0), arms=("mid", "mid"), dy=0, hair_sway=0, hair_grow=0, eyes=True, ball=True,
               hands_together=False):
    """正面（view="down"）・後ろ姿（"up"）。legs＝左右の足を上げる量（画面の左・右）。arms＝"fwd"/"mid"/"back"。"""
    rows = FRONT if view == "down" else BACK
    x0, y0 = FX, FY + dy
    p.rows(rows[:16], x0, y0, keep=lambda x, y: y >= 4 or rows[y][x] not in "H")   # 頭（3 行目の小さいツンツンは毛先へ）
    front_hair(p, x0, y0, hair_sway, hair_grow)
    for y in range(16, 24):                                                    # 胴
        for x in range(4, 12):
            p.add(x0 + x, y0 + y)
    for x in range(2, 14):
        p.add(x0 + x, y0 + 16)
    for x in range(1, 15):
        p.add(x0 + x, y0 + 17)
    # 脚（画面の左＝x 4〜6、右＝9〜11）。上げた足は短く、ひざの所を太く
    fy = FY + min(dy, 0)                  # 沈む（dy > 0）時も足は地面のまま。浮く（dy < 0）時は足も浮く
    for cx, lift in ((5, legs[0]), (10, legs[1])):
        foot = 31 - lift
        p.line((x0 + cx, y0 + 24), (x0 + cx, fy + foot), 3)
        if lift >= 3:
            p.stamp(x0 + cx, fy + foot - 1, 4)                                 # 前へ上げたひざ
        p.line((x0 + cx - 1, fy + foot + 1), (x0 + cx + 1, fy + foot + 1), 1)
        p.line((x0 + cx - (2 if cx < 8 else 1), fy + foot + 2), (x0 + cx + (1 if cx < 8 else 2), fy + foot + 2), 1)
    # 腕（画面の左＝x 1〜2、右＝13〜14）とこぶし。ボールは本人の左手（正面では画面の右、後ろ姿では画面の左）
    ball_side = 1 if view == "down" else 0
    hands = []
    for side, (sx, arm) in enumerate(((2, arms[0]), (14, arms[1]))):
        out = -1 if side == 0 else 1
        if hands_together:    # 両手を胸の前で合わせる（ひじを張る）
            elbow, hand = (sx - out, 20), ((7 if side == 0 else 10), 19)
            p.line((x0 + sx, y0 + 18), (x0 + elbow[0], y0 + elbow[1]), 2)
            p.line((x0 + elbow[0], y0 + elbow[1]), (x0 + hand[0], y0 + hand[1]), 2)
            continue
        if arm == "fwd":      # 前へ振った腕：手が胸の前へ来て、腕が短く見える
            hand = (sx - out * 2, 19)
        elif arm == "back":   # 後ろへ振った腕：手が下がり、外へ
            hand = (sx + out * 1, 24)
        else:
            hand = (sx, 22)
        p.line((x0 + sx, y0 + 18), (x0 + hand[0], y0 + hand[1]), 2)
        hands.append((side, hand))
    for side, hand in hands:
        if ball and side == ball_side:
            p.ball(x0 + hand[0] - (1 if side == 0 else 0), y0 + hand[1] + 2)
        else:
            p.disc(x0 + hand[0] - 2, y0 + hand[1], 3, 2)
    if hands_together and view == "down" and ball:
        p.add(x0 + 7, y0 + 19, glow=True)
        p.add(x0 + 8, y0 + 19, glow=True)
    if eyes and view == "down":
        for x in (4, 5, 10, 11):
            p.add(x0 + x, y0 + 9, glow=True)
    return p


def idle_frames():
    """待機 4 コマ：髪がゆらぎ、下半分がほかの影と同じようにゆれる。"""
    out = []
    for sway, wob in zip([0, 1, 0, -1], [0, 1, 0, -1]):
        p = front_body(Pose(), "down", hair_sway=sway)
        out.append(render(p, wob))
    return out


# 正面・後ろ姿の走り 6 コマ：(足を上げる量 左, 右, 腕 左, 右, 上下)
RUN_FRONT = [
    ((4, 0), ("back", "fwd"), 0),
    ((2, 0), ("mid", "mid"), 1),
    ((0, 1), ("fwd", "back"), -1),
    ((0, 4), ("fwd", "back"), 0),
    ((0, 2), ("mid", "mid"), 1),
    ((1, 0), ("back", "fwd"), -1),
]


def run_front_frames(view):
    out = []
    for i, (legs, arms, dy) in enumerate(RUN_FRONT):
        p = front_body(Pose(), view, legs=legs, arms=arms, dy=dy, hair_sway=[0, 1, 1, 0, -1, -1][i])
        out.append(render(p))
    return out


def corner_front_frames(view):
    """正面・後ろ姿の投げる前の間：セット → 本人の左足（正面では画面の右）を上げる。"""
    lift_side = (0, 5) if view == "down" else (5, 0)
    return [render(front_body(Pose(), view, hands_together=True, hair_grow=1)),
            render(front_body(Pose(), view, legs=lift_side, hands_together=True, hair_grow=2))]


# ---------------------------------------------------------------- 横向き（右）。左向きは反転
def side_torso(p, shoulder_dx, top=-18, hip=-9):
    """胴：肩の幅 8・腰の幅 8。shoulder_dx だけ肩を前（右）へ出す（前へ倒れる）。"""
    p.poly([(AX - 4 + shoulder_dx, GY + top), (AX + 3 + shoulder_dx, GY + top),
            (AX + 3, GY + hip), (AX - 4, GY + hip)])


def P(x, y, dy=0):
    return (AX + x, GY + y + dy)


def leg(p, hip, knee, ankle, toe, dy=0):
    p.limb([P(*hip, dy), P(*knee, dy), P(*ankle, dy)], [4, 3])
    p.line(P(*ankle, dy), P(*toe, dy), 2)


def arm(p, shoulder, elbow, hand, dy=0, ball=False):
    if ball:                      # ボールは奥の手：体より先に手の位置を決め、体に重なる所は隠す
        p.ball(*P(*hand, dy), behind=True)
    p.limb([P(*shoulder, dy), P(*elbow, dy), P(*hand, dy)], [3, 2])
    if not ball:
        hx, hy = P(*hand, dy)
        p.disc(hx - 1, hy - 1, 3, 3)


# 走り：上体を大きく前へ（肩が腰より 6 ドット前）。脚 3 姿（着地・沈む・浮く）× 2（腕が入れかわる。ボールは奥の手）
RUN_LEGS = {
    "contact": (0, [((1, -10), (6, -5), (8, -1), (10, 0)), ((-3, -10), (-7, -5), (-11, -1), (-12, 0))]),
    "down": (1, [((0, -10), (3, -6), (1, -2), (4, -1)),   # 沈む：体は 1 下がるが、足は地面のまま
                   ((-3, -10), (-7, -4), (-12, -6), (-13, -4))]),
    "pass": (-1, [((-2, -10), (-4, -5), (-8, -1), (-9, 0)), ((1, -10), (7, -8), (6, -2), (7, -1))]),   # 浮く（頭の上下は 1 ドットまで）
}
RUN_ARMS = {   # 前へ振った腕・後ろへ振った腕（肩・ひじ・手）
    "contact": (((5, -16), (8, -12), (11, -14)), ((3, -16), (-3, -16), (-5, -13))),
    "down": (((5, -16), (8, -12), (10, -15)), ((3, -16), (-2, -15), (-4, -12))),
    "pass": (((5, -16), (6, -12), (9, -11)), ((3, -16), (0, -13), (-1, -10))),
}


def run_side_pose(phase, ball_forward, i):
    dy, legs = RUN_LEGS[phase]
    p = Pose()
    side_head(p, AX - 3, GY - 33 + dy, blow=1.0, grow=i % 2)    # 毛先が 1 コマおきに 1 ドットゆらぐ
    side_torso(p, 6, -18 + dy, -9 + dy)
    for hip, knee, ankle, toe in legs:
        leg(p, hip, knee, ankle, toe, dy)
    fwd, back = RUN_ARMS[phase]
    arm(p, *fwd, dy=dy, ball=ball_forward)
    arm(p, *back, dy=dy, ball=not ball_forward)
    return p


def run_side_frames():
    order = [("contact", False), ("down", False), ("pass", False), ("contact", True), ("down", True), ("pass", True)]
    return [run_side_pose(phase, ball, i) for i, (phase, ball) in enumerate(order)]


def corner_side_poses():
    """右向きの投げる前の間 3 コマ：セット（止まる）→ ももを上げる途中 → 足を上げきる（髪が逆立つ）。
    軸足が足元の中心。ひざは体の前 10 ドットまで突き出し、軸足との間を大きくあける（等倍で片足立ちと読めるように）。"""
    poses = []
    # 0：セット。まっすぐ立ち、足は肩幅、両手は胸の前（胴の中。すき間からボールが少し光る）
    p = Pose()
    side_head(p, AX - 7, GY - 34, blow=0.0, grow=0)
    side_torso(p, 0)
    leg(p, (-2, -9), (-2, -5), (-2, -1), (0, 0))
    leg(p, (2, -9), (3, -5), (3, -1), (5, 0))
    p.line(P(1, -16), P(3, -15), 3)
    p.add(*P(4, -15), glow=True)
    poses.append(p)
    # 1：ももを上げる途中（ひざは腰の高さ、前へ）
    p = Pose()
    side_head(p, AX - 8, GY - 34, blow=0.0, grow=1)
    side_torso(p, -1)
    leg(p, (-1, -9), (-1, -5), (-1, -1), (2, 0))
    p.limb([P(2, -11), P(7, -11), P(6, -4)], [4, 3])
    p.line(P(6, -4), P(6, -3), 2)
    p.line(P(0, -16), P(2, -15), 3)
    p.add(*P(3, -15), glow=True)
    poses.append(p)
    # 2：足を上げきる（v3 の形）。上体を後ろへ反らし、ももを前上へ、すねは下へたらす
    p = Pose()
    side_head(p, AX - 9, GY - 34, blow=0.0, grow=2)
    side_torso(p, -2)
    leg(p, (-1, -9), (-1, -5), (-1, -1), (2, 0))
    p.limb([P(2, -12), P(10, -16), P(10, -8)], [4, 3])
    p.line(P(9, -7), P(10, -7), 2)
    p.line(P(-1, -16), P(1, -16), 3)
    p.add(*P(2, -17), glow=True)
    p.add(*P(2, -16), glow=True)
    poses.append(p)
    return poses


# ---------------------------------------------------------------- 驚く・捕まる（正面）
def surprised_frames():
    base = lambda grow=0: front_body(Pose(), "down", hair_grow=grow)
    return [render(base()),
            render(base(3).stretch(GY - 18, 3)),          # びくっと背がのび、髪が逆立つ
            render(base(3).shift(0, -4))]                 # 跳び上がる


def caught_frames():
    base = lambda: front_body(Pose(), "down")
    return [render(base().squash(GY - 18, 3), 1),          # じたばた：縮む
            render(base().stretch(GY - 18, 2), -1),        # のびる
            render(base().squash(GY - 18, 2), 1),
            render(base(), bright=True),                   # ふっと光って、おとなしくなる
            render(base(), bright=True),
            render(base())]


# ---------------------------------------------------------------- 書き出し
def frames():
    """{名前の頭: [画像]}。名前は shadow_kaito_{頭}{番号}.png。"""
    right_run = run_side_frames()
    right_corner = corner_side_poses()

    def mirrored(poses):
        out = []
        for p in poses:
            q = Pose()
            q.fill, q.glow = set(p.fill), set(p.glow)
            out.append(render(q.mirror()))
        return out

    return {
        "": idle_frames(),
        "move_down_": run_front_frames("down"),
        "move_up_": run_front_frames("up"),
        "move_right_": [render(p) for p in right_run],
        "move_left_": mirrored(right_run),
        "corner_down_": corner_front_frames("down"),
        "corner_up_": corner_front_frames("up"),
        "corner_right_": [render(p) for p in right_corner],
        "corner_left_": mirrored(right_corner),
        "surprised_": surprised_frames(),
        "caught_": caught_frames(),
    }


def build(save):
    """Characters/Shadows/shadow_kaito_*.png に書き出す。{名前の頭: [画像]} を返す。"""
    out = {}
    for head, imgs in frames().items():
        out[head] = [save(img, "Characters", "Shadows", f"shadow_kaito_{head}{i}.png", clean=True, outline=RIM_COLORS)
                     for i, img in enumerate(imgs)]
    return out
