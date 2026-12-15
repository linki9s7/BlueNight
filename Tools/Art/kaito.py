"""海斗（第 2 章、16x35 px、4 方向）：待機・歩き × 帽子あり（cap）／帽子なし（nocap）。

試作 v8（Logs/ch2_work/chars/v8_kaito.py、口は smile。ユーザーが承認、2026-12-12）の歩く絵を、そのまま移したもの。
画素は v8 の PNG と同じ（変えるときはユーザーに見せてから）。
顔グラフィック（48x48、4 表情 × 帽子あり／なし）はファイルの後半（portrait）。portrait.py が書き出す。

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
  U  正面の耳（肌）
  E  まつげ    e 目のつや   I ひとみ（琥珀）   r ほお   m 口（こげ茶。今は使っていない）   M 口（赤みのある濃い色 rose1）
  o  横顔の口角（肌の影の色 skin0）
  C  帽子（正面・後ろ）   V 帽子（横）   c 帽子のボタン   w 帽子のベルト   d 帽子のつば（奥）   D 後ろ姿のつば（上の面）
  J  ジャージ   L そで   l 奥のそで（暗い）   T T シャツ   K サポーター
  Q  ズボン    R 奥の脚    F くつ   f 奥のくつ（暗い）
  Y  ボール    y 縫い目（正面・後ろ）   x 縫い目（横）
"""

from chara import Canvas, Mat, Style, render

STYLE = Style("none", rim=True)
W, H, FOOT = 16, 35, 33   # 絵の幅・高さ、くつの下の行
HATS = ("cap", "nocap")
DIRECTIONS = ("down", "up", "right", "left")
ANIMS = ("idle", "walk")

MATS = {
    "H": Mat("hair2", "hair1", "hair3", group="Hhkb", d=2),
    "S": Mat("skin1", "skin0", "skin2", group="SZEeIrmaUMo"),
    "U": Mat("skin1", "skin0", "skin2", group="SZEeIrmaUMo"),   # 正面の耳：顔と同じ部品（顔の右ふちに影の線を二重に出さない）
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
DIRECT = {"E": "hair0", "e": "moon3", "I": "amber1", "r": "blush0", "m": "brown2", "M": "rose1", "o": "skin0", "Z": "skin1", "a": "skin2",
          "n": "skin0", "h": "hair3", "k": "hair1", "c": "red2", "w": "tee3", "d": "red0", "l": "red0",
          "f": "tee1", "x": "red2", "y": "red1",
          "b": "hair2", "p": "hair2", "q": "hair1"}   # 帽子なし正面の生えぎわ用（HEAD_DOWN の nocap を参照）


def _mirror(rows):
    """左右反転（陰影は render で付くので、光は左上のまま）。"""
    return [r[::-1] for r in rows]


# ---------------------------------------------------------------- 頭（14 行：帽子 6＋額 1＋顔 7）
FACE_DOWN = [   # 試作 v5 の F8（ユーザーの「いいね」、2026-12-13）。丸いパンに見えないように：
    "..kSZEEZZEEZSk..",   # 顔の幅 10（両わきは刈り上げのもみあげ）。目は 1 ずつ内へ（間 2 ドット、ルリと同じ）
    "..USEeIZZeIESU..",   # 耳（U）が左右に 1 ドット出る（顔グラフィックと同じ、耳の上は暗い刈り上げ）
    "..USZIIZZIIZSU..",
    "...SrZZZZZZrS...",   # ほおの赤みは目じりの真下（顔のはしにしない）
    "....SZMZZMZS....",   # ほおから下を早めにすぼめる（10 → 8 → 6 → あご 4）。口は両方の口角を上げた笑い口（M：赤みのある濃い色）
    ".....SZMMZS.....",
    "......SSSS......",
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
    # 帽子なしの生えぎわ（案 C、ユーザーが選んだ、2026-12-14）。参考：Wikimedia Commons の短髪の写真 4 枚
    # （Crew Cut, Semi Short Taper／Marc Bartra 2014／Baozhong Junior High の男子／Colton Haynes 2012）。
    # 学び：生えぎわは切れ目のない 1 本の線で、こめかみで下がる。まんなかの房の両わきに肌の切れこみを作らない（はげて見えた）。
    # 前髪の先は 3 本（左・まんなか・右）、眉の上だけ肌を残す。6・7 行目と顔の 1 行目（FACE_DOWN_NOCAP）は色を直に指定
    # （b/p＝中間の髪、k/q＝暗い髪。b・k は上の髪と同じ部品、p・q は別の部品＝上の行の自動の影を今のまま保つため）。
    "nocap": [
        "................",
        "................",
        "...H...HH...H...",
        "...HH.HHHH.HH...",
        "..HHhHHHHHHHHH..",
        "..bkbqkbkkpkkk..",
        "..kqqSSkqSSqqk..",
    ],
}
FACE_DOWN_NOCAP = ["..kqZEEZZEEZqk.."] + FACE_DOWN[1:]   # こめかみの髪を 2 ドット幅で眉の高さまで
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
FACE_RIGHT = [   # 試作 v7（ユーザーが「入れる」、2026-12-13）。口は案 H の位置（あごのすぐ上の行、前のふちから後ろへ）
    "..kHHHHkSSSEES..",
    "...kHZZkSSSeIS..",
    "...kHZZZZZZIIS..",
    "....kkZZZZrZZZS.",   # 鼻を 1 ドット前へ（月明かりで明るい点）。ほおの赤みは口角の 1 つ後ろの上
    ".....SZZZZZoZZ..",   # 上くちびる（ふちを 1 前へ）。o：口角（肌の影の色）が後ろ上へ上がる
    "......SZZZZZMM..",   # 口は 2 ドット（rose1）。前のはしが輪郭に出て、くちびるの合わせ目に見える。口のまわりは平らな肌 Z（自動の影で口が読めなくならないように）
    ".......SZZZZZ...",   # あごの先も平らな肌（影の色だと口の前から暗い点が下へ続いて、への字・人相が悪く見えた）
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
        "..kHHHHHHHHSSS..",   # 正面の生えぎわ（案 C）に合わせる：こめかみの肌の切れこみを埋め、前髪は眉の上まで
    ],
}
# 帽子なしの横顔の 1 行目：もみあげを眉の高さだけ 2 ドット幅に（正面のこめかみ 2 ドットと同じ）。
# 生えぎわは前髪から耳の前のもみあげまで、ななめの 1 本の線（参考：Crew Cut, Semi Short Taper の横顔の写真）。
FACE_RIGHT_NOCAP = ["..kHHHHkkSSEES.."] + FACE_RIGHT[1:]


def head(view, hat):
    if view == "down":
        return HEAD_DOWN[hat] + (FACE_DOWN_NOCAP if hat == "nocap" else FACE_DOWN)
    if view == "up":
        return HEAD_UP[hat]
    rows = HEAD_RIGHT[hat] + (FACE_RIGHT_NOCAP if hat == "nocap" else FACE_RIGHT)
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


# ================================================================ 走る（6 コマ、ルリの run と同じコマ数）
# 終章の朝のジョギング（父と並んで、気持ちよく走る）と第 2 章で使う。全力疾走ではない。
# 写真（Muybridge の走る男の連続写真・塁間を走る野球選手。監督が見た所見）から：
# - 胴の前への傾きは小さく、頭は肩の上：横向きは頭だけ 1 ドット前へ（倒しすぎると頭と胴がつながって生き物に見えた＝影の学び）。
# - ひじは 90 度に曲げ、こぶしが胸と腰の間を前後に行き来する。腕は 2 本とも見える（奥の腕は暗い色）。
# - 足は「開く形」（前のももが前、後ろの足はすねが上がる）と「閉じる形」（片足が体の下、もう片方のひざが前へ上がる）が交互。
# - 正面・後ろからは、ひじを曲げた腕が前後し、上げた足のひざ（正面）や足の裏（後ろ）が見える。体は左右にゆれない。
# 大きさは歩く絵と同じ（頭〜足の高さを変えない）。上下の動きは 1 ドットまで（浮くコマで全身が 1 ドット上がる）。
# ボールは歩く絵と同じく左手に持つ（正面は画面右、後ろは画面左、右向きは奥の手、左向きは手前の手）。
# ジャージの前を開けているので、横向きではすそがうしろへ 1〜2 ドットなびく。

# 横向き（右向き）の脚 10 行。Q 手前の脚（明るい）、R 奥の脚（暗い）
RUN_LEGS_RIGHT = {
    "open_a": [            # 手前の脚が前で着地、奥の脚はうしろでひざを曲げ、すねが上がる
        ".....RQQQ.......",
        "....RRQQQQ......",
        "...RRR..QQQ.....",
        "ffRRR....QQQ....",
        "ffRR.....QQQ....",
        "..........QQQ...",
        "..........QQQ...",
        "..........QQQ...",
        "..........FFF...",
        "..........FFFFF.",
    ],
    "open_b": [            # 奥の脚が前で着地、手前の脚がうしろ
        ".....QQQR.......",
        "....QQQRRR......",
        "...QQQ..RRR.....",
        "FQQQ.....RRR....",
        "FFQQ.....RRR....",
        "..........RRR...",
        "..........RRR...",
        "..........RRR...",
        "..........fff...",
        "..........fffff.",
    ],
    "close_a": [           # 手前の脚が体の下で地面につき、奥の脚のひざが前へ上がる
        ".....QQQRR......",
        ".....QQQRRRR....",
        ".....QQQ.RRRR...",
        ".....QQQ..RRR...",
        ".....QQQ..RRR...",
        ".....QQQ..fff...",
        ".....QQQ..ffff..",
        ".....QQQ........",
        ".....FFF........",
        ".....FFFFF......",
    ],
    "close_b": [           # 奥の脚が体の下、手前の脚のひざが前へ上がる
        ".....RRQQQ......",
        ".....RRRQQQQ....",
        ".....RRR.QQQQ...",
        ".....RRR..QQQ...",
        ".....RRR..QQQ...",
        ".....RRR..FFF...",
        ".....RRR..FFFF..",
        ".....RRR........",
        ".....fff........",
        ".....fffff......",
    ],
}
# 手前の腕（右向き＝右腕、サポーター付き）。ひじを 90 度に曲げる
RUN_ARM_RIGHT = {
    "fwd": [(6, 1, "L"), (7, 1, "L"), (6, 2, "L"), (7, 2, "L"), (7, 3, "L"), (8, 3, "L"),
            (8, 4, "K"), (9, 4, "K"), (10, 3, "a"), (11, 3, "S"), (10, 4, "a"), (11, 4, "S")],   # こぶしは胸の前
    "mid": [(6, 1, "L"), (7, 1, "L"), (6, 2, "L"), (7, 2, "L"), (6, 3, "L"), (7, 3, "L"),
            (6, 4, "K"), (7, 4, "K"), (8, 5, "a"), (9, 5, "S"), (8, 4, "a"), (9, 4, "S")],     # ひじは体の横、こぶしは腰の前
    "back": [(6, 1, "L"), (7, 1, "L"), (5, 2, "L"), (6, 2, "L"), (4, 3, "L"), (5, 3, "L"),
             (2, 4, "K"), (3, 4, "K"), (2, 5, "a"), (3, 5, "S"), (3, 6, "a"), (4, 6, "S")],    # ひじは背中のうしろ
}


def _left_arm(coords):
    """右向きの腕の図を左向きへ写す：x を反転し、光の側（画面左）の肌を a、ほかを S にする。サポーターは付けない。"""
    out = [(15 - x, y, "L" if ch == "K" else ch) for (x, y, ch) in coords]
    skin_rows = {}
    for (x, y, ch) in out:
        if ch in "Sa":
            skin_rows.setdefault(y, []).append(x)
    return [(x, y, ("a" if x == min(skin_rows[y]) else "S") if ch in "Sa" else ch) for (x, y, ch) in out]


RUN_ARM_LEFT = {k: _left_arm(v) for k, v in RUN_ARM_RIGHT.items()}
# 奥の腕（暗いそで l・暗い手 n）。右向きでは左手＝ボールを持つ。手前の腕と逆に振れる。(図, 左上の x, 胴からの y)
RUN_FAR_RIGHT = {
    "fwd": [(["ll.", ".nn"], 10, 3), (BALL_SIDE, 11, 5)],      # 体の前へ：胸の前のこぶしと球
    "back": [(["ll", "nn"], 2, 3), (BALL_SIDE, 0, 5)],          # 背中のうしろ
    "mid": [],                                                  # 体にかくれる
}
RUN_FAR_LEFT = {        # 左向きの奥の腕は右腕（サポーター付き、ボールなし）
    "fwd": [(["..l", "nn."], 3, 3)],
    "back": [(["ll", "nn"], 12, 3)],
    "mid": [],
}
# 横向きのコマ：(脚, 全身を上げる, 手前の腕, 奥の腕, すそのなびき)
RUN_SIDE = [
    ("open_a", 0, "back", "fwd", 1),
    ("close_a", 0, "mid", "mid", 1),
    ("open_b", 1, "fwd", "back", 2),    # 浮く
    ("open_b", 0, "fwd", "back", 1),
    ("close_b", 0, "mid", "mid", 1),
    ("open_a", 1, "back", "fwd", 2),    # 浮く
]

# 正面・後ろ：脚 10 行。上げた足はひざが前へ出るぶん短く見える（high は 3 行、low は 2 行上がる）
_SHOE_D = ("FFF", "FFFF")


def _front_legs(raised, rows_up, back=False):
    """raised：上げる脚（"l" 画面左／"r" 画面右）。正面はつま先が外へ出たくつ、後ろはかかとのくつ（足の裏）。"""
    lx, rx = 4, 9
    g = [["."] * W for _ in range(10)]
    for side, x in (("l", lx), ("r", rx)):
        up = rows_up if side == raised else 0
        leg_end = 8 - up
        for y in range(leg_end):
            for i in range(3):
                g[y][x + i] = "Q"
        if back:
            shoe = ["FFF", "FFF"]
            sx = [x, x]
        else:
            shoe = ["FFF", "FFFF"]
            sx = [x, x - 1] if side == "l" else [x, x]
        for j in range(2):
            for i, ch in enumerate(shoe[j]):
                g[leg_end + j][sx[j] + i] = ch
    return ["".join(r) for r in g]


# 正面の腕（胴からの座標）。画面左＝右腕（サポーター）、画面右＝左腕（ボール）
_ARM_L_CLEAR = [(x, y, ".") for x in (1, 2, 3) for y in range(1, 8)]
_ARM_R_CLEAR = [(x, y, ".") for x in (12, 13, 14) for y in range(1, 8)]
RUN_ARM_FRONT_L = {
    # 前へ：こぶしが手前に来て、体の前（内側）の腰の高さに見える
    "fwd": _ARM_L_CLEAR + [(2, 1, "L"), (3, 1, "L"), (1, 2, "L"), (2, 2, "L"), (3, 2, "L"), (1, 3, "L"), (2, 3, "L"),
                           (1, 4, "K"), (2, 4, "K"), (2, 5, "a"), (3, 5, "S"), (3, 6, "S")],
    # 体の横：ひじを曲げ、手は腰の上
    "mid": _ARM_L_CLEAR + [(2, 1, "L"), (3, 1, "L"), (1, 2, "L"), (2, 2, "L"), (3, 2, "L"), (1, 3, "L"), (2, 3, "L"),
                           (1, 4, "K"), (2, 4, "K"), (1, 5, "a"), (2, 5, "S"), (1, 6, "a"), (2, 6, "S")],
    # うしろへ：ひじが外へ張り、手は体のうしろにかくれる
    "back": _ARM_L_CLEAR + [(2, 1, "L"), (3, 1, "L"), (1, 2, "L"), (2, 2, "L"), (3, 2, "L"), (0, 3, "L"), (1, 3, "L"),
                            (0, 4, "K"), (1, 4, "K")],
}


def _mirror_front(changes, support_to_sleeve=True):
    out = []
    for (x, y, ch) in changes:
        if ch == "K" and support_to_sleeve:
            ch = "L"
        if ch == "a":
            ch = "S"
        out.append((15 - x, y, ch))
    return out


RUN_ARM_FRONT_R = {k: _mirror_front(v) for k, v in RUN_ARM_FRONT_L.items()}
# 正面のボール（画面右の手）：(左上の x, 胴からの y)。None はかくれる
RUN_BALL_FRONT = {"fwd": (10, 6), "mid": (12, 7), "back": None}
# 正面のコマ：(上げる脚, 何行上げる, 上半身の持ち上げ, 画面左の腕, 画面右の腕, 浮く)
# 両足が地面につく「立ち」のコマは作らない（歩く絵との違い）。3・6 コマ目は全身が 1 ドット浮き、次の脚が上がりはじめる
RUN_DOWN = [
    ("l", 3, 1, "back", "fwd", 0),     # 画面左の脚（右足）のひざが上がる → 左腕（画面右）が前
    ("l", 2, 0, "back", "fwd", 0),     # 着地へ
    ("r", 1, 0, "mid", "mid", 1),      # 浮く
    ("r", 3, 1, "fwd", "back", 0),
    ("r", 2, 0, "fwd", "back", 0),
    ("l", 1, 0, "mid", "mid", 1),      # 浮く
]
# 後ろ姿：画面左＝左腕（ボール）、画面右＝右腕（サポーター）。前へ振った腕は手がかくれ、うしろへ振った腕はこぶしが見える
RUN_UP = [
    ("r", 3, 1, "fwd", "back", 0),     # 画面右の脚（右足）が上がる → 左腕（画面左）が前、右腕（画面右）がうしろ
    ("r", 2, 0, "fwd", "back", 0),
    ("l", 1, 0, "mid", "mid", 1),      # 浮く
    ("l", 3, 1, "back", "fwd", 0),
    ("l", 2, 0, "back", "fwd", 0),
    ("r", 1, 0, "mid", "mid", 1),      # 浮く
]


def _apply(g, changes, top):
    for (x, y, ch) in changes:
        if 0 <= top + y < H and 0 <= x < W:
            g[top + y][x] = ch


def compose_run(view, hat, i):
    """走る i コマ目（0〜5）の記号の図（16x35）。"""
    g = [["."] * W for _ in range(H)]
    if view in ("right", "left"):
        legs_name, rise, near, far, flutter = RUN_SIDE[i]
        legs = RUN_LEGS_RIGHT[legs_name]
        if view == "left":
            legs = _mirror(legs)
        legs_top = FOOT + 1 - len(legs)
        body_top = legs_top - 9
        torso = TORSO_SIDE if view == "right" else _mirror(TORSO_SIDE)
        lean = 1 if view == "right" else -1
        # 奥の腕（体のうしろに描く）→ 脚 → 胴 → すそ → 頭 → 手前の腕
        far_parts = (RUN_FAR_RIGHT if view == "right" else RUN_FAR_LEFT)[far]
        for rows, x0, y0 in far_parts:
            if rows is BALL_SIDE:
                continue
            _put(g, rows, x0, body_top + y0)
        _put(g, legs, 0, legs_top)
        _put(g, torso, 0, body_top)
        back_x = 3 if view == "right" else 12          # 背中の外側の列
        for y in range(7 - flutter, 7):
            g[body_top + y][back_x] = "J"
        _put(g, _shift(head(view, hat), lean), 0, body_top - 14)
        _apply(g, (RUN_ARM_RIGHT if view == "right" else RUN_ARM_LEFT)[near], body_top)
        # ボール（左手）：右向きは奥の手、左向きは手前の手（こぶしの下）
        if view == "right":
            for rows, x0, y0 in far_parts:
                if rows is BALL_SIDE:
                    _put(g, rows, x0, body_top + y0)
        else:
            arm = RUN_ARM_LEFT[near]
            hy = max(y for (x, y, ch) in arm if ch in "Sa")
            hx = min(x for (x, y, ch) in arm if y == hy and ch in "Sa")
            _put(g, BALL_SIDE, hx - 1, body_top + hy + 1)
    else:
        raised, up, lift, arm_l, arm_r, floating = (RUN_DOWN if view == "down" else RUN_UP)[i]
        legs = _front_legs(raised, up, back=(view == "up"))
        legs_top = FOOT + 1 - len(legs)
        body_top = legs_top - 9 - lift
        for k in range(lift):
            _put(g, [legs[0]], 0, legs_top - lift + k)
        _put(g, legs, 0, legs_top)
        _put(g, TORSO_DOWN if view == "down" else TORSO_UP, 0, body_top)
        _put(g, head(view, hat), 0, body_top - 14)
        if view == "down":
            _apply(g, RUN_ARM_FRONT_L[arm_l], body_top)
            _apply(g, RUN_ARM_FRONT_R[arm_r], body_top)
            pos = RUN_BALL_FRONT[arm_r]
            if pos:
                _put(g, BALL, pos[0], body_top + pos[1])
        else:
            # 後ろ姿：前へ振った腕は手が体の向こうにかくれ（正面の back の形）、うしろへ振った腕はこぶしが見える（正面の fwd の形）
            seen = {"fwd": "back", "mid": "mid", "back": "fwd"}
            left = [(x, y, "L" if ch == "K" else ch) for (x, y, ch) in RUN_ARM_FRONT_L[seen[arm_l]]]   # 左腕：サポーターなし
            right = [(15 - x, y, "S" if ch == "a" else ch) for (x, y, ch) in RUN_ARM_FRONT_L[seen[arm_r]]]
            _apply(g, left, body_top)
            _apply(g, right, body_top)
            pos = {"back": (1, 7), "mid": (0, 7), "fwd": None}[arm_l]   # ボール（画面左の手）
            if pos:
                _put(g, BALL, pos[0], body_top + pos[1])
    if (RUN_SIDE[i][1] if view in ("right", "left") else (RUN_DOWN if view == "down" else RUN_UP)[i][5]):
        g = g[1:] + [["."] * W]                     # 浮く：全身を 1 ドット上げる
    rows = ["".join(r) for r in g]
    assert all(len(r) == W for r in rows)
    return rows


def _shift(rows, dx):
    if dx > 0:
        return ["." * dx + r[:-dx] for r in rows]
    if dx < 0:
        return [r[-dx:] + "." * (-dx) for r in rows]
    return rows


def run_frames(direction, hat="cap"):
    return [to_image(compose_run(direction, hat, i)) for i in range(6)]


def build(save):
    """Characters/Kaito/ に書き出す。帽子ありが基本（kaito_*）、帽子なしは kaito_nocap_*。{(hat, anim, direction): [画像]} を返す。
    走る（run、6 コマ）も書き出す（ANIMS は 4 コマの待機・歩きだけ。build.py のプレビューは ANIMS を並べる）。"""
    out = {}
    for hat in HATS:
        prefix = "kaito" if hat == "cap" else "kaito_nocap"
        for anim in ANIMS:
            for d in DIRECTIONS:
                out[(hat, anim, d)] = [save(img, "Characters", "Kaito", f"{prefix}_{anim}_{d}_{i}.png")
                                       for i, img in enumerate(frames(anim, d, hat))]
        for d in DIRECTIONS:
            out[(hat, "run", d)] = [save(img, "Characters", "Kaito", f"{prefix}_run_{d}_{i}.png")
                                    for i, img in enumerate(run_frames(d, hat))]
    return out


# ================================================================ 顔グラフィック（48x48、会話ウィンドウ）
# 試作 v10 の E2（目を大きくした案。ユーザーが選んだ、2026-12-13）。鼻のばんそうこうは描かない（ユーザーの決定、2026-12-12）。
# 画素は Logs/ch2_work/chars/v10_face_kaito_E2_*.png と同じ。表情の差は「眉・目・口」の 3 か所だけで付ける。
#   normal   ：口を閉じた、口角の上がった小さな笑い（歩く絵と同じ口）。眉はゆるい弧
#   smile    ：眉を上げ、下まぶたが上がった目、口を大きく開けて八重歯
#   wince    ：右ひじが痛んだ一瞬。向かって左の目を「>」につぶり、右の目は細く。食いしばった歯、こめかみに汗、眉間のしわ、
#              つぶった目の下に力の入った線（「>」がウインクに見えないように。試作では wince_c）
#   downcast ：笑顔が消えた顔。まぶたが重く下りた伏し目、眉間が上がる。口は閉じた平らな線（泣き顔にしない）
# 記号（顔）：H 髪  h 髪のつや  k 刈り上げ（暗い髪）  S 肌  n・m 影の肌（鼻・まぶた・口の線）  q 眉  r ほお
#   E まつげ・まぶた  e 目のつや・汗  g 汗の影  i・I・o ひとみ（こはく、暗 → 明）  M 口の中  W 歯
#   C 帽子  c 帽子のボタン・つや  d 帽子のぬい目・つば  w 帽子の白いベルト  x 留め金  J ジャージ  T T シャツ
FACE_EXPRESSIONS = ("normal", "smile", "wince", "downcast")
FACE_MATS = {
    "H": Mat("hair2", "hair1", "hair3", group="Hhkg", d=3),
    "S": Mat("skin1", "skin0", "skin2", group="SEeiIomnqrWM", d=2),
    "C": Mat("red1", "red0", "red2", group="Ccdwx", d=3),
    "J": Mat("red1", "red0", "red2", group="JT", d=3),
    "T": Mat("tee2", "tee1", "tee3", group="TJO", d=2),
    "W": Mat("tee3", "tee2", "tee3", group="Wo", d=2),
}
FACE_DIRECT = {"E": "hair0", "e": "moon3", "g": "hair0", "i": "amber0", "I": "amber1", "o": "amber2", "q": "hair1",
               "k": "hair1", "h": "hair3", "c": "red2", "d": "red0", "n": "skin0", "m": "skin0", "r": "blush0",
               "M": "brown0", "w": "tee3", "x": "stone4"}
SHOULDERS = [(1, 47), (5, 41), (15, 37), (33, 37), (43, 41), (47, 47)]

# 目（7 幅）：(向かって左, 向かって右)。左の目は x=15、右の目は x=26、上の行は y=21。上まぶたは濃い 1 本の線
FACE_EYES = {
    "normal": ([   # つや（e）3 ドット、明るいこはく（o）4 ドット
        "..EEEEE",
        ".EeeiiE",
        "E.eiIIE",
        "E.iIooE",
        "..iIoo.",
        "...II..",
    ], [
        "EEEEE..",
        "EeeiiE.",
        "EeiII.E",
        "EiIoo.E",
        ".iIoo..",
        "..II...",
    ]),
    "smile": ([   # 下まぶた（n）が上がる
        "..EEEEE",
        ".EeeiiE",
        "E.eiIoE",
        "E.iIoo.",
        "..nnnn.",
        ".......",
    ], [
        "EEEEE..",
        "EeeiiE.",
        "EeiIo.E",
        ".iIoo.E",
        ".nnnn..",
        ".......",
    ]),
    "downcast": ([   # まぶたが重く下りる：上の線が 1 行下がって 2 行の太さ、つやは 1 ドット
        ".......",
        "..EEEEE",
        ".EEEEEE",
        "E.eiIIE",
        "..iIoo.",
        "...II..",
    ], [
        ".......",
        "EEEEE..",
        "EEEEEE.",
        "EeiII.E",
        ".iIoo..",
        "..II...",
    ]),
    "wince": ([   # 向かって左：「>」にぎゅっとつぶる
        "EE.....",
        "..EEE..",
        "....EEE",
        "..EEE..",
        "EE.....",
        ".......",
    ], [          # 向かって右：まぶたが下りて細い。ひとみは右ひじ（向かって左）へ
        ".......",
        ".......",
        "EEEEEE.",
        "EiIoo.E",
        ".iIoo..",
        ".nnn...",
    ]),
}
# 眉（6 幅）：(向かって左, 向かって右, 上の行の y)
FACE_BROWS = {
    "normal": ([".qqqq.", "q....."], [".qqqq.", ".....q"], 18),        # ゆるい弧、目じり側へ少し下がる
    "smile": ([".qqqq.", "q....q"], [".qqqq.", "q....q"], 17),
    "wince": (["qqqq..", "...qqq", "......"], ["......", "qq....", "..qqqq"], 17),   # 左はつぶった目の上へ下がる。右は困り眉
    "downcast": (["....qq", "qqqq.."], ["qq....", "..qqqq"], 18),      # 眉間が上がる
}
# 口：(記号の図, 左上の x, y)
FACE_MOUTHS = {
    "normal": (["m.....m",
                ".mmmmm."], 21, 31),           # 閉じた口、両方の口角が 1 ドット上がる
    "smile": (["m........m",
               ".mWWWWWWm.",
               "..MWMMMM..",
               "...MrrM...",
               "....nn...."], 19, 30),         # 大きく開けて八重歯
    "wince": ([".MMMMMMM.",
               "MWWWWWWWM",
               "mMMMMMMMm"], 20, 30),          # 食いしばった歯「イーッ」
    "downcast": ([".mmmm."], 21, 32),          # 平らな閉じた口。口のまわりに点を置かない
}
SWEAT = [".e", "ee", "eg"]             # こめかみの汗（つやは左上）
SWEAT_BIG = [".e", "ee", "ee", "eg"]   # しかめ顔で 1 ドット大きく、肌の上（こめかみ）へ


def _face_base(c):
    c.rect((21, 30, 27, 40), "S")                               # 首
    c.ellipse((9, 20, 14, 29), "S")                             # 耳
    c.ellipse((34, 20, 39, 29), "S")
    c.ellipse((13, 8, 35, 32), "S")                             # 顔（幅 22。ルリと同じ）
    c.poly([(13, 24), (35, 24), (32, 32), (28, 36), (20, 36), (16, 32)], "S")   # あごを締める


def _clothes(c):
    """前を開けたえんじのジャージ、白い T シャツ。"""
    c.poly(SHOULDERS, "J")
    c.poly([(18, 37), (30, 37), (31, 47), (17, 47)], "T")
    c.rect((20, 36, 28, 38), "T")
    c.poly([(14, 39), (18, 35), (20, 39), (19, 47), (16, 47)], "J")     # 立ちえり（開いている）
    c.poly([(34, 39), (30, 35), (28, 39), (29, 47), (32, 47)], "J")


def _cap_back(c):
    """後ろ向きの赤い帽子。"""
    c.ellipse((11, 4, 37, 28), "H")
    c.ellipse((14, 9, 35, 36), "S", only="H")
    c.rect((12, 15, 14, 21), "H")                               # 帽子の下の短い髪（耳の上）
    c.rect((34, 15, 36, 21), "H")
    c.line([(12, 16), (12, 20)], "k", only="H")
    c.line([(36, 16), (36, 20)], "k", only="H")
    c.poly([(36, 8), (41, 7), (41, 9), (37, 11)], "d")          # つばの先が右うしろにのぞく
    keep = [row[:] for row in c.g]
    c.ellipse((10, 1, 38, 30), "C", only=".HSd")
    for y in range(16, 48):
        c.g[y] = keep[y]
    c.rect((10, 14, 38, 15), "C", only=".HS")
    c.line([(24, 2), (17, 14)], "d", only="C")                  # 帽子のぬい目
    c.line([(24, 2), (31, 14)], "d", only="C")
    c.poly([(19, 16), (19, 12), (21, 10), (24, 9), (27, 10), (29, 12), (29, 16)], "H")   # アジャスターの穴
    c.line([(20, 11), (23, 10)], "h", only="H")
    c.rect((19, 13, 29, 13), "w")                               # 白いベルト
    c.rect((26, 13, 27, 13), "x")                               # 留め金
    c.poly([(20, 14), (29, 14), (28, 18), (26, 16), (24, 20), (22, 16), (20, 18)], "H")  # はみ出す前髪の房
    c.line([(23, 15), (22, 17)], "k", only="H")
    c.line([(26, 15), (27, 16)], "k", only="H")
    c.rect((23, 1, 25, 2), "c")                                 # ボタン
    c.line([(13, 9), (16, 6), (20, 4)], "c", only="C")          # つや（左上）


def _spiky(c):
    """帽子が脱げたときのツンツンの短い髪。
    顔 P1（ユーザーが選んだ、2026-12-15。歩く絵の案 C に合わせる）：前は頭のてっぺんに肌色の弓形の帯（11〜12 行）が出て、
    はげて見えた。生えぎわは切れ目のない 1 本の線で、こめかみで耳の上まで下がる。前髪は短い 3 房（左右の先は 15 行＝
    笑う顔の眉 17 行の 1 行上をあける、まんなかは眉と眉のあいだで 17 行まで）。房のあいだは下へ開いた V（肌の穴にしない）。"""
    c.ellipse((12, 5, 36, 26), "H")
    for pts in ([(14, 10), (12, 0), (20, 7)], [(18, 7), (21, -2), (25, 6)], [(24, 6), (30, -1), (31, 8)],
                [(30, 8), (38, 3), (35, 12)]):
        c.poly(pts, "H")
    c.ellipse((14, 11, 34, 36), "S", only="H")
    c.poly([(13, 8), (35, 8), (36, 20), (34, 20), (33, 15), (31, 13), (29, 15), (27, 13), (25, 15), (24, 17), (23, 17),
            (22, 15), (20, 13), (18, 15), (16, 13), (15, 15), (14, 20), (12, 20)], "H", only="S")   # 生えぎわと前髪
    c.rect((12, 15, 14, 23), "k")                               # 刈り上げのもみあげ
    c.rect((34, 15, 36, 23), "k")
    for pts in ([(20, 12), (20, 11)], [(27, 12), (27, 11)]):    # 前髪の房の分かれ目の暗い筋
        c.line(pts, "k", only="H")
    for pts in ([(20, 7), (22, 12)], [(25, 6), (26, 12)], [(31, 8), (31, 12)]):   # 房の間の暗い筋
        c.line(pts, "k", only="H")
    c.line([(14, 10), (14, 6)], "h", only="H")
    c.line([(19, 6), (21, 2)], "h", only="H")
    c.line([(25, 5), (28, 1)], "h", only="H")


def _face_features(c, expr):
    bl, br, by = FACE_BROWS[expr]
    c.stamp(bl, 16, by)
    c.stamp(br, 26, by)
    el, er = FACE_EYES[expr]
    c.stamp(el, 15, 21)
    c.stamp(er, 26, 21)
    c.stamp(["n"], 25, 28)                                      # 鼻の横の短い影
    c.stamp(["rr"], 16, 29)
    c.stamp(["rr"], 31, 29)
    m, x, y = FACE_MOUTHS[expr]
    c.stamp(m, x, y)
    if expr == "wince":
        c.stamp(SWEAT, 32, 17)
        c.stamp(["n", "n"], 23, 18)                             # 眉間のしわ
        c.stamp(["nnnn"], 15, 26)                               # つぶった目の下の、力の入った線（ほおが押し上がる）
        c.stamp(SWEAT_BIG, 33, 17)


def portrait_rows(expression="normal", hat="cap"):
    c = Canvas(48, 48)
    _clothes(c)
    _face_base(c)
    if hat == "cap":
        _cap_back(c)
    else:
        _spiky(c)
    _face_features(c, expression)
    return c.rows()


def portrait(expression="normal", hat="cap"):
    return render(portrait_rows(expression, hat), FACE_MATS, FACE_DIRECT, STYLE)


if __name__ == "__main__":
    for v in DIRECTIONS:
        print(v)
        print("\n".join(compose(v, "cap")))
