"""海斗（第 2 章、16x35 px、4 方向）：待機・歩き × 帽子あり（cap）／帽子なし（nocap）。

試作 v8（Logs/ch2_work/chars/v8_kaito.py、口は smile。ユーザーが承認、2026-12-12）の歩く絵を、そのまま移したもの。
画素は v8 の PNG と同じ（変えるときはユーザーに見せてから）。顔グラフィック（48x48）は別に作る。

ユーザーと決めたこと
- 赤い野球帽を後ろ向きにかぶる（チャームポイント）。帽子が脱げる場面では、ツンツンの短い髪（nocap）。
- 目は琥珀色（palette の amber1）。えんじのジャージに白い T シャツ、紺のズボン、白いくつ。右ひじにサポーター、左手にボール。
- 描き方はルリと同じ（chara.py：輪郭線なし・左上の縁に月明かり・陰影は自動）。左向きは図を反転してから陰影を付ける。

大きさとコマ
- 1 コマは 16x35。体は幅 14・高さ 31（帽子ありで 33）。足元（くつの下の行）は y=33、いちばん下の行は空ける（ルリと同じ）。
- コマの考え方はルリ（ruri.FRAMES）と同じ。頭は胴といっしょに動く。
  idle：立ち・立ち・1 ドット持ち上げ・立ち。walk：下／上は 立ち・片足上げ（+1）・立ち・逆の足（+1）、横は 歩幅・立ち（+1）・逆の歩幅・立ち（+1）。
- 体の左右：下向き＝サポーター画面左・ボール画面右／上向き＝サポーター画面右・ボール画面左／
  右向き＝手前は右腕（サポーター）、ボールは奥の手（歩くと腕といっしょに前後にのぞく）／
  左向き＝手前は左腕（ボール）、サポーターは奥（見えない）。左向きの腕は専用の図（反転だけにしない）。
- 後ろ向きの帽子：つばは頭のうしろ。正面ではつばの端が右うしろにのぞく、後ろ姿ではつばが手前（下）、
  右向きでは左（うしろ）、左向きでは右（うしろ）に出る。
- 紺のズボン：基本 hair3、影 hair2、左上の縁（月明かり）coat0。暗い地面でも脚の形が読めるように（外側の白線は引かない）。

記号:
  .  透明
  H  髪        h 髪のつや   k 刈り上げ・もみあげ（暗い髪）
  S  肌        Z 顔の内側の平らな肌（口のまわりに影を付けない）   a 光の側（画面左）の腕   n 奥の手（暗い肌）
  E  まつげ    e 目のつや   I ひとみ（琥珀）   r ほお   m 口
  C  帽子（正面・後ろ）   V 帽子（横）   c 帽子のボタン   w 帽子のベルト   d 帽子のつば（奥）   D 後ろ姿のつば（上の面）
  J  ジャージ   L そで   l 奥のそで（暗い）   T T シャツ   K サポーター
  Q  ズボン    R 奥の脚    F くつ   f 奥のくつ（暗い）
  Y  ボール    y 縫い目（正面・後ろ）   x 縫い目（横）
"""

from chara import Mat, Style, render

STYLE = Style("none", rim=True)
W, H, FOOT = 16, 35, 33   # 絵の幅・高さ、くつの下の行
HATS = ("cap", "nocap")
DIRECTIONS = ("down", "up", "right", "left")
ANIMS = ("idle", "walk")

MATS = {
    "H": Mat("hair2", "hair1", "hair3", group="Hhk", d=2),
    "S": Mat("skin1", "skin0", "skin2", group="SZEeIrma"),
    "C": Mat("red1", "red0", "red2", group="CcwD", d=2),      # 帽子（つば d は別の部品。後ろ姿のつば D の上は影にしない＝帯に見えないように）
    "V": Mat("red1", "red0", "red2", group="Vd"),             # 横向きの帽子：影は下の縁 1 行だけ
    "D": Mat("red2", "red1", "red2", group="D"),              # 後ろ姿のつば（上の面）：月明かりを受けて帽子の山より明るい
    "J": Mat("red1", "red0", "red2", group="JT", d=2),
    "T": Mat("tee2", "tee1", "tee3", group="TJ", d=2),
    "L": Mat("red1", "red0", "red2", group="L"),
    "K": Mat("hair1", "hair0", "hair2", group="K"),
    "Q": Mat("hair3", "hair2", "coat0", group="QR", d=2),     # 紺のズボン：縁に月明かり
    "R": Mat("hair2", "hair1", "hair3", group="RQ", d=2),     # 奥の脚
    "F": Mat("tee2", "tee1", "tee3", group="F"),
    "Y": Mat("tee2", "tee1", "tee3", group="Yyx"),            # ボール：左上が白く光り、右下が影
}
DIRECT = {"E": "hair0", "e": "moon3", "I": "amber1", "r": "blush0", "m": "brown2", "Z": "skin1", "a": "skin2",
          "n": "skin0", "h": "hair3", "k": "hair1", "c": "red2", "w": "tee3", "d": "red0", "l": "red0",
          "f": "tee1", "x": "red2", "y": "red1"}


def _mirror(rows):
    """左右反転（陰影は render で付くので、光は左上のまま）。"""
    return [r[::-1] for r in rows]


# ---------------------------------------------------------------- 頭（14 行：帽子 6＋額 1＋顔 7）
FACE_DOWN = [
    "..SZEEZZZZEEZS..",
    "..SEeIZZZZeIES..",
    "..SZIIZZZZIIZS..",
    "..SrZZZZZZZZrS..",
    "...SZZmZZmZZS...",   # 両方の口角を上げた笑い口
    "...SZZZmmZZZS...",
    "....SZZZZZZS....",
]
HEAD_DOWN = {
    "cap": [
        ".......cc.......",
        ".....CCCCCC.....",
        "....CCCCCCCC....",
        "...CCCCCCCCCC...",
        "...CCCHHHHCCCdd.",   # アジャスターの穴から髪。つばの端が右うしろにのぞく
        "..kCCCwwwwCCCkdd",
        "..kSSSSHSSSSSk..",
    ],
    "nocap": [
        "................",
        "................",
        "...H...HH...H...",
        "...HH.HHHH.HH...",
        "..HHhHHHHHHHHH..",
        "..kHHSHHHHSHHk..",
        "..kSSSSHSSSSSk..",
    ],
}
HEAD_UP = {
    "cap": [
        ".......cc.......",
        ".....CCCCCC.....",
        "....CCCCCCCC....",
        "...CCCCCCCCCC...",
        "...CCCCCCCCCC...",
        "..kCCCCCCCCCCk..",
        "..kHDDDDDDDDHk..",   # つば（上の面）が手前に出る
        "..SHHDDDDDDHHS..",   # 耳
        "..SHHHHHHHHHHS..",
        "..HHHHHHHHHHHH..",
        "..HHHHHHHHHHHH..",
        "...HHHHHHHHHH...",
        "...kHHHHHHHHk...",
        "....kkkkkkkk....",   # 刈り上げのえり足
    ],
    "nocap": [
        "................",
        "................",
        "...H...HH...H...",
        "...HH.HHHH.HH...",
        "..HHhHHHHHHHHH..",
        "..kHHHHHHHHHHk..",
        "..kHHHHHHHHHHk..",
        "..SHHHHHHHHHHS..",
        "..SHHHHHHHHHHS..",
        "..HHHHHHHHHHHH..",
        "..HHHHHHHHHHHH..",
        "...HHHHHHHHHH...",
        "...kHHHHHHHHk...",
        "....kkkkkkkk....",
    ],
}
# 右向き：頭のうしろの髪は帽子の下の 3 行だけ（短い髪）。耳は平らな肌、耳の前に細いもみあげ
FACE_RIGHT = [
    "..kHHHHkSSSEES..",
    "...kHZZkSSSeIS..",
    "...kHZZZZZZIIS..",
    "....kkZZZZZZrS..",
    ".....SZZZZZmS...",   # 口角（前）が上がる
    "......SZZmmZS...",
    ".......SZZZS....",
]
HEAD_RIGHT = {
    "cap": [
        ".....VVVV.......",   # 頭の丸みにそった丸い山。後ろ向きなので少しうしろへずらしてかぶる
        "...VVVVVVVV.....",   # 高さは正面と同じ 33 にそろえる
        "..VVVVVVVVVV....",
        "..VVVVVVVVVVH...",   # 前（右）は帽子のふちが額で終わり、前髪がのぞく
        ".dVVVVVVVVVVHH..",   # つばはうしろ（左）にだけ、少し下向きに出る
        "ddkVVVVVVVVHHH..",   # 横からは白いベルトを見せない（はちまきに見えた）
        "..kHHHHHSSSHHS..",
    ],
    "nocap": [
        "................",
        "................",
        "....H..HH..H....",
        "....HHHHHHHHH...",
        "...HHhHHHHHHHH..",
        "..HHHHHHHHHHHH..",
        "..kHHHHHSSHSSS..",
    ],
}


def head(view, hat):
    if view == "down":
        return HEAD_DOWN[hat] + FACE_DOWN
    if view == "up":
        return HEAD_UP[hat]
    rows = HEAD_RIGHT[hat] + FACE_RIGHT
    return rows if view == "right" else _mirror(rows)


# ---------------------------------------------------------------- 胴（9 行）。横向きの腕と手は別に重ねる
TORSO_DOWN = [
    ".....JTSSTJ.....",
    "..LLJJTTTTJJLL..",
    ".LLLJJTTTTJJLLL.",
    ".LL.JJTTTTJJ.LL.",
    ".KK.JJTTTTJJ.LL.",   # 右ひじ（画面の左）にサポーター
    ".aS.JJTTTTJJ.SS.",
    ".aS.JJTTTTJJ.SS.",
    ".SS.QQQQQQQQ.SS.",   # 手。ボールは画面右の手の下
    "....QQQQQQQQ....",
]
TORSO_UP = [
    ".....JJSSJJ.....",
    "..LLJJJJJJJJLL..",
    ".LLLJJJJJJJJLLL.",
    ".LL.JJJJJJJJ.LL.",
    ".LL.JJJJJJJJ.KK.",   # 右ひじは、後ろからだと画面の右
    ".aS.JJJJJJJJ.SS.",
    ".aS.JJJJJJJJ.SS.",
    ".SS.QQQQQQQQ.SS.",   # ボールは画面左の手の下
    "....QQQQQQQQ....",
]
# 右向きの胴（腕なし）。前（右）に開いたジャージから白い T シャツ
TORSO_SIDE = [
    ".......SSS......",
    ".....JJJJJJT....",
    "....JJJJJJJT....",
    "....JJJJJJJT....",
    "....JJJJJJJT....",
    "....JJJJJJJT....",
    "....JJJJJJJT....",
    "....QQQQQQQQ....",
    ".....QQQQQQ.....",
]
# 手前の腕：(x, y, 記号)、y は胴の一番上から。右向き＝右腕（サポーター付き）
ARM_RIGHT = {
    "mid": [(6, 1, "L"), (7, 1, "L"), (6, 2, "L"), (7, 2, "L"), (6, 3, "L"), (7, 3, "L"),
            (6, 4, "K"), (7, 4, "K"), (6, 5, "a"), (7, 5, "S"), (6, 6, "a"), (7, 6, "S"), (6, 7, "a"), (7, 7, "S")],
    "back": [(6, 1, "L"), (7, 1, "L"), (6, 2, "L"), (7, 2, "L"), (5, 3, "L"), (6, 3, "L"),
             (4, 4, "K"), (5, 4, "K"), (3, 5, "a"), (4, 5, "S"), (3, 6, "a"), (4, 6, "S")],
    "fwd": [(6, 1, "L"), (7, 1, "L"), (6, 2, "L"), (7, 2, "L"), (7, 3, "L"), (8, 3, "L"),
            (8, 4, "K"), (9, 4, "K"), (9, 5, "a"), (10, 5, "S"), (10, 6, "a"), (11, 6, "S")],
}
# 左向き＝左腕（サポーターなし）。手は体の前（画面の左）へ少し出して、球を脚に重ねない
ARM_LEFT = {
    "mid": [(9, 1, "L"), (8, 1, "L"), (9, 2, "L"), (8, 2, "L"), (9, 3, "L"), (8, 3, "L"),
            (9, 4, "L"), (8, 4, "L"), (8, 5, "S"), (7, 5, "a"), (7, 6, "S"), (6, 6, "a"), (6, 7, "S"), (5, 7, "a")],
    "back": [(9, 1, "L"), (8, 1, "L"), (9, 2, "L"), (8, 2, "L"), (10, 3, "L"), (9, 3, "L"),
             (11, 4, "L"), (10, 4, "L"), (12, 5, "S"), (11, 5, "a"), (12, 6, "S"), (11, 6, "a")],
    "fwd": [(9, 1, "L"), (8, 1, "L"), (9, 2, "L"), (8, 2, "L"), (8, 3, "L"), (7, 3, "L"),
            (7, 4, "L"), (6, 4, "L"), (6, 5, "S"), (5, 5, "a"), (5, 6, "S"), (4, 6, "a")],
}
BALL = [".YY.", "YyYY", "YYyY", ".YY."]
BALL_SIDE = [".YY.", "YYxY", "YxYY", ".YY."]   # 横向き：縫い目をつながった 1 本の弧に（離れた 2 点はサイコロの目に見えた）

# ---------------------------------------------------------------- 脚（10 行：脚 8＋くつ 2）
LEG = "....QQQ..QQQ...."
LEGS_DOWN = {
    "stand": [LEG] * 8 + ["....FFF..FFF....", "...FFFF..FFFF..."],
    "left_up": [LEG] * 7 + ["....FFF..QQQ....", "...FFFF..FFF....", ".........FFFF..."],
    "right_up": [LEG] * 7 + ["....QQQ..FFF....", "....FFF..FFFF...", "...FFFF........."],
}
LEGS_UP = {
    "stand": [LEG] * 8 + ["....FFF..FFF....", "....FFF..FFF...."],
    "left_up": [LEG] * 7 + ["....FFF..QQQ....", "....FFF..FFF....", ".........FFF...."],
    "right_up": [LEG] * 7 + ["....QQQ..FFF....", "....FFF..FFF....", "....FFF........."],
}
# 右向き。歩幅はルリの stride と同じく足先の幅 12 ほど、脚の太さは 3。前の脚はひざから下をまっすぐ、うしろの脚はかかとを上げる
LEGS_RIGHT = {
    "stand": [".....RQQQ......."] * 8 + [".....FFFF.......", ".....FFFFFF....."],
    "stride": [
        ".....RQQQ.......",
        "....RRQQQ.......",
        "....RR.QQQ......",
        "...RRR.QQQ......",
        "...RR...QQQ.....",
        "..RRR...QQQ.....",
        "..RR....QQQ.....",
        "..RR....QQQ.....",
        ".fff....FFF.....",
        ".ff.....FFFFF...",
    ],
    "stride_alt": [
        ".....QQQR.......",
        "....QQQRR.......",
        "....QQQ.RR......",
        "...QQQ..RRR.....",
        "...QQQ...RR.....",
        "..QQQ....RRR....",
        "..QQ.....RRR....",
        "..QQ.....RRR....",
        ".FFF.....fff....",
        ".FF......fffff..",
    ],
}
LEGS = {"down": LEGS_DOWN, "up": LEGS_UP, "right": LEGS_RIGHT,
        "left": {k: _mirror(v) for k, v in LEGS_RIGHT.items()}}

# idle・walk：(脚のポーズ, 持ち上げ, 腕)。横の歩きは、手前の脚が前のときは手前の腕がうしろ（逆も）
_IDLE = [("stand", 0, "mid"), ("stand", 0, "mid"), ("stand", 1, "mid"), ("stand", 0, "mid")]
_WALK_SIDE = [("stride", 0, "back"), ("stand", 1, "mid"), ("stride_alt", 0, "fwd"), ("stand", 1, "mid")]
FRAMES = {
    ("idle", "down"): _IDLE, ("idle", "up"): _IDLE, ("idle", "right"): _IDLE, ("idle", "left"): _IDLE,
    ("walk", "down"): [("stand", 0, "mid"), ("left_up", 1, "mid"), ("stand", 0, "mid"), ("right_up", 1, "mid")],
    ("walk", "up"): [("stand", 0, "mid"), ("right_up", 1, "mid"), ("stand", 0, "mid"), ("left_up", 1, "mid")],
    ("walk", "right"): _WALK_SIDE,
    ("walk", "left"): _WALK_SIDE,
}


def _put(g, rows, x0, y0):
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != "." and 0 <= y0 + y < len(g) and 0 <= x0 + x < len(g[0]):
                g[y0 + y][x0 + x] = ch


def compose(view, hat, pose="stand", lift=0, arm="mid"):
    """頭・胴・脚・腕・ボールを 16x35 の記号の図に組み立てる。lift > 0 は上半身の持ち上げ（すき間は脚の一番上の行で埋める）。"""
    legs = LEGS[view][pose]
    g = [["."] * W for _ in range(H)]
    legs_top = FOOT + 1 - len(legs)
    body_top = legs_top - 9 - lift
    if view in ("down", "up"):
        torso = TORSO_DOWN if view == "down" else TORSO_UP
    else:
        torso = TORSO_SIDE if view == "right" else _mirror(TORSO_SIDE)
    # 脚 → 持ち上げのすき間 → 胴 → 頭
    for i in range(lift):
        _put(g, [legs[0]], 0, legs_top - lift + i)
    _put(g, legs, 0, legs_top)
    _put(g, torso, 0, body_top)
    _put(g, head(view, hat), 0, body_top - 14)
    # 腕とボール
    if view == "down":
        _put(g, BALL, 12, body_top + 8)
    elif view == "up":
        _put(g, BALL, 0, body_top + 8)
    elif view == "right":
        for (x, y, ch) in ARM_RIGHT[arm]:
            g[body_top + y][x] = ch
        # 奥の手（ボール）：手前の腕と逆に振れて、前かうしろにのぞく。奥なので袖と手は暗い色。球は体の外に置く
        if arm == "back":
            _put(g, ["ll", ".n"], 11, body_top + 5)
            _put(g, BALL_SIDE, 10, body_top + 7)
        elif arm == "fwd":
            _put(g, ["ll", "n."], 3, body_top + 5)
            _put(g, BALL_SIDE, 1, body_top + 7)
    else:
        side = ARM_LEFT[arm]
        for (x, y, ch) in side:
            g[body_top + y][x] = ch
        hy = max(y for (x, y, ch) in side if ch in "Sa")
        hx = min(x for (x, y, ch) in side if y == hy and ch in "Sa")
        _put(g, BALL_SIDE, hx - 2, body_top + hy + 1)   # 球は脚に重ねない（重なると右の列がズボンにとけて四角に見えた）
    rows = ["".join(r) for r in g]
    assert all(len(r) == W for r in rows), f"{view} {hat} {pose}"
    return rows


def to_image(rows):
    return render(rows, MATS, DIRECT, STYLE)


def frames(anim, direction, hat="cap"):
    return [to_image(compose(direction, hat, p, lift, a)) for (p, lift, a) in FRAMES[(anim, direction)]]


def build(save):
    """Characters/Kaito/ に書き出す。帽子ありが基本（kaito_*）、帽子なしは kaito_nocap_*。{(hat, anim, direction): [画像]} を返す。"""
    out = {}
    for hat in HATS:
        prefix = "kaito" if hat == "cap" else "kaito_nocap"
        for anim in ANIMS:
            for d in DIRECTIONS:
                out[(hat, anim, d)] = [save(img, "Characters", "Kaito", f"{prefix}_{anim}_{d}_{i}.png")
                                       for i, img in enumerate(frames(anim, d, hat))]
    return out


if __name__ == "__main__":
    for v in DIRECTIONS:
        print(v)
        print("\n".join(compose(v, "cap")))
