"""第 2 章「雨の路地」の舞台：閉まったバッティングセンターの裏の路地（建物・地面・小物）。

描き方は Tools/Art/STYLE.md のとおり。第 1 章（ch1_assets.py）と同じ町なので、次をそろえる。
- 3/4 ビュー。1 タイル 16 ドット。1 ドット ≈ 5 cm（ルリの体 29 ドット ≈ 1.45 m）。
- 建物の裏の壁は第 1 章の店と同じ「屋根 32 ＋ 壁 48 ＝ 高さ 80」。横に並べるときは輪郭を 1 ドット重ねる。
- 光は左上（月明かり）。輪郭は 1 ドットの紺（night1）。色は street_night のパレットの中だけ。

見た写真（Wikimedia Commons のメディア検索。2026-12-13）：
- 「batting center japan」「バッティングセンター」：建物よりずっと高い鉄の支柱（細い鉄骨を組んだ塔、またはまっすぐな鉄の柱）と、
  そのあいだに張った緑の網。網の上のふちは柱から柱へ張ったワイヤで、網はその下にたれる。柱のてっぺんに照明。
  中は緑の人工芝、打席どうしを網で仕切り、奥に球の出る機械と的の板。横長の看板（赤い字に白地）を柱に掛ける。
- 「路地裏」：細いコンクリートの道、さびたトタンの壁、壁ぎわの植木鉢、木造の裏。
- 「室外機」：白っぽい箱、正面の左 2/3 が丸い羽根の格子、右に細い通気の切れ目。鉄の戸の横に積んだ室外機と波板のひさし。
- 「非常階段」：各階の踊り場をジグザグの階段がつなぐ。手すりは縦の棒。
- 「ごみ集積所」：金網の箱に、かたむいた屋根。中に白い袋。前に小さな貼り紙。
- 「wet cobblestone night」：ぬれた石畳は、石の上の面に細い光の筋（映った明かり）、目地は暗く水がたまる。
- 前の案（Logs/ch2_work/research/alley.md）の資料と、そこで分かったこと（丸い光は小石に見える、
  雨だれの点は道路の破線に見える、3x3 の的は窓に見える）も読んで避けた。
"""

from PIL import Image

from ch1_assets import (CLEAR, OUT, ROOF_H, WALL_H, Canvas, P, draw_roof, draw_wall, finish, frame_box, from_map)


def _stamp_cv(cv, rows, key, x0, y0):
    cv.stamp(rows, key, x0, y0)


# ================================================================ 地面（16x16 のタイル）
# 石畳：石は横 4〜5 ドット × 縦 4〜5 ドット（3/4 ビューで少しつぶれた形）。行ごとに目地をずらし、
# 1 つの行は隣のタイルへまたがる（縦の目地がタイルの境目でそろって、格子に見えないように）。
# ぬれた石：石は stone3、上の面の左に 2〜3 ドットの光の筋（stone5。映った明かり）、目地は水の暗い青（night2）。
# つやは「横の細い筋」にする（丸いかたまりは、ふくらんだ小石に見える。前の案で分かったこと）。

COBBLE_ROWS = [  # (行の上端, 行の下端（目地の行）, 縦の目地の x)
    (0, 7, (5, 15)),
    (8, 15, (1, 10)),
]


def _cobble_stones():
    """石ごとの (x0, x1, y0, y1)。x1 < x0 のものはタイルの右端から左端へまたがる石。"""
    stones = []
    for y0, yj, joints in COBBLE_ROWS:
        js = sorted(joints)
        for i, j in enumerate(js):
            a = j + 1
            b = js[(i + 1) % len(js)] - 1
            stones.append((a % 16, b % 16, y0, yj - 1))
    return stones


def _stone_cols(x0, x1):
    if x0 <= x1:
        return list(range(x0, x1 + 1))
    return list(range(x0, 16)) + list(range(0, x1 + 1))


def tile_cobble(variant, dry=False):
    """ぬれた石畳 4 種（variant 0〜3）と、軒下の乾いた石畳（dry=True）。
    石は 1 タイルに 2 段、横 5〜9 ドット（敷石の板）。段ごとに目地をずらす。
    ぬれた石：上のふちが少し明るく（stone4）、何枚かに横の光の筋（stone5、映った明かり）、
    暗くぬれた石（stone2）を混ぜて、並べてもくり返しが目立たないようにする。目地の一部に水（night2）。
    乾いた石（軒下）：明るく（stone4）、つやも水も無い。"""
    cv = Canvas(16, 16)
    joint = "stone2" if not dry else "stone3"
    cv.rect(0, 0, 15, 15, joint)
    stones = _cobble_stones()
    # 石 4 枚（0:上左 1:上右 2:下左 3:下右（右端から左端へまたがる））ごとの (地の色, 光の筋)
    looks = {
        0: (("stone3", True), ("stone3", False), ("stone3", False), ("stone2", False)),
        1: (("stone2", False), ("stone3", True), ("stone3", False), ("stone3", False)),
        2: (("stone3", False), ("stone3", False), ("stone2", False), ("stone3", True)),
        3: (("stone3", False), ("stone2", False), ("stone3", True), ("stone3", False)),
    }[variant]
    water = {0: [(8, 7, 11)], 1: [(1, 15, 5)], 2: [(10, 7, 14)], 3: [(3, 15, 7)]}[variant]  # 横の目地にたまった水 (y, x0, x1)
    for k, (x0, x1, y0, y1) in enumerate(stones):
        cols = _stone_cols(x0, x1)
        base, gloss = looks[k]
        if dry:
            base, gloss = "stone4", False
        for x in cols:
            cv.line(x, y0, x, y1, base)
        top = "stone5" if dry else ("stone4" if base == "stone3" else "stone3")
        # 上のふち（光が当たる）：左から 2/3 まで
        for x in cols[: max(2, (len(cols) * 2) // 3)]:
            cv.dot(x, y0, top)
        if gloss:
            # ぬれたつや：石の上の左寄りに、横の細い光の筋（4 ドット）
            a = cols[1]
            for x in range(a, a + 4):
                cv.dot(x % 16, y0 + 2, "stone5")
    if not dry:
        for y, xa, xb in water:
            cv.line(xa, y, xb, y, "night2")
    return cv.img


def tile_gutter():
    """路地の真ん中の細い排水のみぞ（コンクリートの U 字溝）。横に並べる。上下は石畳と同じ石。"""
    cv = Canvas(16, 16)
    cv.img.paste(tile_cobble(1), (0, 0))
    cv.rect(0, 5, 15, 10, "stone4")     # みぞのふちのコンクリート（上の面）
    cv.rect(0, 5, 15, 5, "night2")
    cv.rect(0, 10, 15, 10, "night2")
    cv.rect(0, 7, 15, 8, "night3")       # みぞの水
    cv.rect(0, 6, 15, 6, "stone2")       # みぞの奥の壁（影）
    cv.rect(2, 7, 4, 7, "night5")        # 水に映る空の筋
    cv.rect(10, 8, 11, 8, "night5")
    return cv.img


def tile_roof_tin():
    """路地の両側の低い屋根を上から見たトタン（横に並べる波板）。路地の縦の向きで、建物の上に敷く。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "stone3")
    for x in range(16):
        k = x % 4
        if k == 0:
            cv.line(x, 0, x, 15, "stone4")
        elif k == 3:
            cv.line(x, 0, x, 15, "stone2")
    cv.rect(5, 9, 6, 11, "brown1")       # さびのかたまり
    return cv.img


# ================================================================ 水たまり（路地に合わせた形。地面に置く）
# 雨の夜なので月は映さない。青い水（night4。石より青く、黒い穴に見えないように）に、映った空の横の筋（night5）と
# 小さな光（stone5）。ふちは目地と同じ暗い青。
# 映る「逆さの影」と波紋は別の作業。

PUDDLE_KEY = {"O": "night2", "w": "night4", "s": "night5", "m": "stone5"}
PUDDLE_1 = [  # 1 マスに収まる 16x10
    "....OOOOOO......",
    "..OOwwwwwwOOO...",
    ".OwwsswwwwwwwO..",
    "OwwwwwwwwwwwwwO.",
    "OwwwwwwwwwsswwO.",
    ".OwwwwwwwwwwwwO.",
    "..OOwwwwwwwwOO..",
    "....OOOwwwOO....",
    ".......OOO......",
    "................",
]
PUDDLE_2 = [  # 2 マス 32x12（石畳の目地にそって横に長い）
    ".......OOOOOOOO.................",
    "....OOOwwwwwwwwOOOOO......OOO...",
    "..OOwwwmsswwwwwwwwwwOOOOOOwwwO..",
    ".OwwwwwwwwwwwwwwwwwwwwwwwwwwwwO.",
    "OwwwwwwwwwwwwwwwwwsswwwwwwwwwwO.",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwO..",
    ".OwwwwwwwwwwssswwwwwwwwwwwwwO...",
    "..OOOwwwwwwwwwwwwwwwwwwwOOOO....",
    ".....OOOOwwwwwwwwwwwOOOO........",
    ".........OOOOOOOOOOO............",
    "................................",
    "................................",
]

PUDDLE_3 = [  # 40x16（ひと回り大きい。海斗の帽子が落ちる水たまり。帽子・しぶき・雨の輪が水の中に収まる広さ。kaito_cap.py）
    "..........OOOOOOOOO.....................",
    "......OOOOwwwwwwwwwOOOOO........OOOO....",
    "....OOwwwwmsswwwwwwwwwwwOOOOOOOOwwwwOO..",
    "..OOwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO.",
    ".OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO.",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwsswwwwO",
    ".OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO.",
    ".OwwwwwwwwwwwsssswwwwwwwwwwwwwwwwwwwwwO.",
    "..OOwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwOO..",
    "....OOOwwwwwwwwwwwwwwwwwwwwwwwwwwwOOO...",
    ".......OOOOwwwwwwwwwwwwwwwwwwwOOOO......",
    "...........OOOOOOOOOOOOOOOOOOOO.........",
    "........................................",
    "........................................",
]


# ================================================================ バッティングセンター
# 裏の路地から見上げる形：手前に低い壁（海斗が投げる壁）、その上に高い支柱と緑の網、網ごしに中の打席と機械。
# 色：網は green（暗い緑）。ワイヤと柱は stone。

BC_WALL_H = 48        # 壁（第 1 章の店の壁と同じ 3 タイル）
NET_H = 96            # 網の部品の高さ（壁の上のふちから上）
NET_W = 32            # 網の部品の幅（支柱から支柱まで）


def bc_wall(kind):
    """バッティングセンターの裏の壁 32x48（緑に塗ったコンクリートの板。上に笠木、下に基礎）。
    kind: "plain"（しみだけ）／"marks"（ボールの当たった跡）／"target"（白いペンキの的の四角＋跡がかたまる）。
    横に並べるときは輪郭を 1 ドット重ねる（重なった輪郭は板の継ぎ目に見える）。"""
    W, H = NET_W + 1, BC_WALL_H
    cv = Canvas(W, H)
    cv.rect(0, 0, W - 1, H - 1, "green1")
    # 笠木（上のふち）：上の面 2 行（光が当たる）＋正面 2 行
    cv.rect(0, 0, W - 1, 1, "stone5")
    cv.rect(0, 2, W - 1, 3, "stone4")
    cv.line(0, 4, W - 1, 4, OUT)
    cv.rect(0, 5, W - 1, 7, "green0")             # 笠木の下の影（3 行のかたまり）
    # ペンキの明るい所（左上の光）：板の左上のかたまり
    cv.rect(2, 8, 9, 10, "green2")
    cv.rect(2, 11, 4, 13, "green2")
    # 雨のしみの筋（笠木から下へ。2 ドット幅）
    for sx, ln in ((13, 12), (26, 8)):
        cv.rect(sx, 8, sx + 1, 8 + ln, "green0")
    # 基礎（コンクリート、ぬれて暗い）
    cv.rect(0, H - 5, W - 1, H - 4, "stone3")
    cv.rect(0, H - 3, W - 1, H - 1, "stone2")
    # 当たった跡：ペンキがはげて下の灰色のコンクリートが出た丸いかたまり（3x3 の角を落とした形）
    mark = ["OO.", "OOO", ".OO"]
    if kind == "target":
        # 白いペンキの四角（ストライクの的）。中に 3x3 の線は引かない（格子の窓に見えるため）。
        # 四すみのペンキがはげて、線がとぎれる（窓の枠に見えないように）
        x0, y0, x1, y1 = 9, 14, 23, 32
        cv.line(x0 + 2, y0, x1 - 1, y0, "stone6")
        cv.line(x0, y0 + 2, x0, y1, "stone6")
        cv.line(x1, y0, x1, y1 - 3, "stone6")
        cv.line(x0, y1, x1 - 2, y1, "stone6")
        # 的の中に当たった跡がかたまる（何百球も同じ所へ投げた）
        for (mx, my) in ((13, 20), (16, 23), (12, 25), (17, 18), (18, 27)):
            _stamp_cv(cv, mark, {"O": "stone4"}, mx, my)
        cv.dot(14, 20, "stone5")   # いちばん新しい跡（左上の光）
        cv.dot(17, 23, "stone5")
        # 的の外の、はずれた跡
        for (mx, my) in ((4, 35), (26, 17), (25, 37)):
            _stamp_cv(cv, mark, {"O": "stone4"}, mx, my)
    elif kind == "marks":
        for (mx, my) in ((6, 20), (11, 28), (19, 23), (24, 32), (8, 36), (22, 15)):
            _stamp_cv(cv, mark, {"O": "stone4"}, mx, my)
    # 板の継ぎ目（左右の輪郭。並べると 1 本の線になる）
    cv.line(0, 5, 0, H - 1, OUT)
    cv.line(W - 1, 5, W - 1, H - 1, OUT)
    cv.line(0, 0, 0, 4, OUT)
    cv.line(W - 1, 0, W - 1, 4, OUT)
    cv.line(0, 0, W - 1, 0, OUT)
    cv.line(0, H - 1, W - 1, H - 1, OUT)
    return cv.img


def _truss(cv, x0, y_top, y_bot):
    """鉄骨を組んだ支柱（幅 6：輪郭・明るい柱・中の斜めの材・暗い柱・輪郭）。"""
    cv.rect(x0, y_top, x0 + 5, y_bot, OUT)
    cv.line(x0 + 1, y_top, x0 + 1, y_bot, "stone6")   # 左の柱（光が当たる）
    cv.line(x0 + 4, y_top, x0 + 4, y_bot, "stone4")   # 右の柱（影）
    # 中の斜めの材：4 ドットごとに左上 → 右下（2 ドットの段）
    for y in range(y_top + 1, y_bot - 1, 6):
        cv.dot(x0 + 2, y, "stone5")
        cv.dot(x0 + 2, y + 1, "stone5")
        cv.dot(x0 + 3, y + 2, "stone5")
        cv.dot(x0 + 3, y + 3, "stone5")
        cv.line(x0 + 2, y + 5, x0 + 3, y + 5, "stone5")   # 横の材


def bc_net(end=False):
    """高い支柱と緑の網 32x96（end=True なら右の端の支柱だけ 6x96）。下の端は壁の笠木の上に置く（壁の上に重ねる）。
    網：柱から柱へ張ったワイヤ（上）から、すこしたるんで下がる。網の目は 4 ドットのひし形の線（緑）で、すき間は透ける。
    網の上 1/3 は目が細かく見える（遠い）ので、うすい緑のかすみ（半透明）を重ねる。"""
    H = NET_H
    if end:
        cv = Canvas(6, H)
        _truss(cv, 0, 2, H - 1)
        cv.rect(0, 0, 5, 2, OUT)
        cv.rect(1, 1, 4, 1, "stone5")
        return cv.img
    W = NET_W + 6
    cv = Canvas(W, H)
    # 網のかすみ（向こうが少し緑がかって見える）
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hp = haze.load()
    g0 = P("green0")
    wire_y = 6
    for x in range(6, NET_W):
        sag = 0 if x in (6, NET_W - 1) else (1 if x < 10 or x > NET_W - 5 else 2)
        for y in range(wire_y + 1 + sag, H):
            hp[x, y] = (g0[0], g0[1], g0[2], 110)
    cv.img.alpha_composite(haze)
    # 網の目：ひし形（x+y と x−y が 6 の倍数の線）。左上の光：網の左上寄りの線は明るい緑
    for x in range(6, NET_W):
        sag = 0 if x in (6, NET_W - 1) else (1 if x < 10 or x > NET_W - 5 else 2)
        for y in range(wire_y + 1 + sag, H):
            if (x + y) % 6 == 0 or (x - y) % 6 == 0:
                cv.dot(x, y, "green2" if (x + y < 52) else "green1")
    # 上のワイヤ（柱から柱へ）
    cv.line(6, wire_y, NET_W - 1, wire_y, "stone5")
    # 網のたるみのふち（ワイヤから 1〜2 ドット下がった所の網のふち）
    for x in range(6, NET_W):
        sag = 0 if x in (6, NET_W - 1) else (1 if x < 10 or x > NET_W - 5 else 2)
        cv.dot(x, wire_y + 1 + sag, "green2")
    # 中ほどの横のロープ（網を押さえる。たるみ 1）
    for x in range(6, NET_W):
        cv.dot(x, 48 + (1 if 10 <= x <= NET_W - 6 else 0), "stone4")
    # 支柱（左）
    _truss(cv, 0, 2, H - 1)
    cv.rect(0, 0, 5, 2, OUT)
    cv.rect(1, 1, 4, 1, "stone5")
    # 右の支柱のぶん（次の部品の支柱が重なる所）は空けておく：幅を NET_W にそろえるため切る
    return cv.img.crop((0, 0, NET_W, H))


def bc_light_tower():
    """消えた照明塔 26x136：鉄骨の支柱の上に、6 つの投光器を並べた枠（下向き）。消えているのでガラスは灰色。"""
    W, H = 26, 136
    cv = Canvas(W, H)
    px = 10
    _truss(cv, px, 18, H - 1)
    # 投光器：横の腕に、丸い笠の灯り 3 つ × 2 段（少し下を向く）。消えているので笠の中は灰色
    # 枠（暗い鉄）の中に丸い灯り 3 x 2。枠の上のふちに月明かり
    cv.rect(0, 1, 25, 17, OUT)
    cv.rect(1, 2, 24, 16, "stone2")
    cv.line(1, 2, 24, 2, "stone4")
    lamp = [
        ".OOOO.",
        "OGGggO",
        "OGgggO",
        "OgggkO",
        ".OOOO.",
    ]
    key = {"O": OUT, "g": "stone4", "G": "stone5", "k": "stone3"}
    for j in range(2):
        for i in range(3):
            cv.stamp(lamp, key, 2 + i * 8, 4 + j * 6)
    return cv.img


# 看板の字：「バッティングセンター」（カタカナ 10 字、1 字 5x7。赤い字は消えているので暗い赤）
KANA = {
    "バ": ["...x.x", "..x...", ".x..x.", ".x..x.", "x....x", "x....x", "......"],
    "ッ": ["......", "......", "x.x.x.", "x.x.x.", "....x.", "...x..", ".xx..."],
    "テ": [".xxxx.", "......", "xxxxxx", "...x..", "...x..", "..x...", ".x...."],
    "ィ": ["......", "......", "....x.", "...x..", "..xx..", ".x.x..", "...x.."],
    "ン": ["x.....", ".x...x", ".....x", "....x.", "...x..", "..x...", "xx...."],
    "グ": [".x..xx", ".xxxx.", "x...x.", "....x.", "...x..", "..x...", "xx...."],
    "セ": [".x....", ".x...x", "xxxxx.", ".x..x.", ".x....", ".x....", "..xxxx"],
    "タ": ["..x...", ".xxxxx", "x...x.", ".x.x..", "..x...", ".x....", "x....."],
    "ー": ["......", "......", "......", "xxxxxx", "......", "......", "......"],
}


def bc_sign():
    """消えた看板 96x34：横長の板（白地に赤いカタカナ「バッティングセンター」、左に野球のボールの絵）、
    ふちに豆電球（消えて灰色）、下に 2 本の脚（網の支柱の上や壁の上に立てる）。"""
    W, H = 96, 34
    cv = Canvas(W, H)
    cv.rect(0, 0, W - 1, 23, OUT)
    cv.rect(1, 1, W - 2, 22, "stone3")             # 枠（鉄）
    cv.rect(3, 3, W - 4, 20, "stone5")             # 白い板（消えているので灰色がかった白）
    cv.rect(3, 3, W - 4, 4, "stone6")              # 上のふちの光（2 行）
    # 豆電球（消えた）：枠の上下に 6 ドットおき
    for x in range(4, W - 4, 6):
        cv.dot(x, 1, "stone5")
        cv.dot(x, 22, "stone5")
    # ボールの絵（左）：白い丸に赤い縫い目
    ball = [
        "...OOOO...",
        "..OwwwwO..",
        ".OwWrwrwO.",
        "OwWwrwwrwO",
        "OwwrwwwwrO",
        "OwwrwwwwrO",
        "OwwwrwwrwO",
        ".OwwrwrwO.",
        "..OwwwwO..",
        "...OOOO...",
    ]
    cv.stamp(ball, {"O": "stone3", "w": "stone6", "W": "stone7", "r": "red1"}, 5, 7)
    x = 18
    for ch in "バッティングセンター":
        cv.stamp(KANA[ch], {"x": "red0"}, x, 8)
        x += 7
    # 脚（2 本）
    for lx in (14, 78):
        cv.rect(lx, 24, lx + 3, H - 1, OUT)
        cv.line(lx + 1, 24, lx + 1, H - 1, "stone5")
        cv.line(lx + 2, 24, lx + 2, H - 1, "stone3")
    return cv.img


def bc_inside():
    """網ごしにのぞく中 96x40（網の部品の後ろ、壁の上に置く）。
    手前（下）に球の出る機械 2 台（背中から見た形：鉄の台に車輪 2 つ、上に球を入れるかご）、
    打席へ向かう緑の人工芝の通路、奥（上）に打席の屋根と的の板（丸い的）。中は消灯しているので暗い。"""
    W, H = 96, 40
    cv = Canvas(W, H)
    cv.rect(0, 0, W - 1, H - 1, "green0")          # 人工芝（暗い）
    # 打席の通路の仕切り（網の柱：細い縦の線）
    for x in (0, 31, 63, 95):
        cv.line(x, 0, x, H - 1, "stone2")
    # 奥の打席の屋根（緑の波板の小屋根が横に続く）
    cv.rect(0, 0, W - 1, 6, "green1")
    for x in range(0, W, 4):
        cv.line(x, 0, x, 6, "green2")
    cv.line(0, 7, W - 1, 7, OUT)
    cv.rect(0, 8, W - 1, 9, "night1")              # 屋根の下の暗がり
    # 打席の白いマット（奥。小さな白い板が並ぶ）
    for x0 in (11, 43, 75):
        cv.rect(x0, 11, x0 + 8, 12, "stone4")
    # 的の板（2 番目の通路の奥の網に吊るす）
    cv.rect(52, 10, 59, 17, OUT)
    cv.rect(53, 11, 58, 16, "stone5")
    cv.rect(55, 13, 56, 14, "red0")
    # 球の出る機械（背中から）：横長の鉄の箱と、右上から箱へ下りる球のレール（白い球が並ぶ）。
    # 縦長にすると人に見えたので、横に長い形にした。
    machine = [
        "................OOO.",
        "..............OOwwO.",
        "............OOwOOO..",
        "..........OOwOO.....",
        "OOOOOOOOOOwOO.......",
        "OMMMMMMMMMOO........",
        "OMMMMMMMMMmO........",
        "OmmmmmmmmmmO........",
        "OmmkkkkkmmmO........",   # 球の出る口のふた（暗い）
        "OmmmmmmmmmmO........",
        "OOOOOOOOOOOO........",
        ".OmO....OmO.........",
        ".OOO....OOO.........",
    ]
    key = {"O": OUT, "k": "night2", "w": "stone6", "m": "stone3", "M": "stone4"}
    for mx in (6, 70):
        cv.stamp(machine, key, mx, 25)
    # 2 番目の通路：手前に球を集めるかご（低い鉄の箱に白い球）
    cv.rect(41, 32, 54, 37, OUT)
    cv.rect(42, 33, 53, 36, "stone3")
    for bx in (43, 46, 49, 52):
        cv.dot(bx, 33, "stone6")
    return cv.img


# ================================================================ 路地の両側の建物の裏（屋根 32 ＋ 壁 48 ＝ 第 1 章の店と同じ高さ）
# 店の表（第 1 章）と同じ屋根・壁の描き方で、裏らしい物（小さな格子の窓、換気扇、鉄の戸、配管）を置く。
# 夜中なので窓の明かりは無し（町にルリとネムしかいないような感じ）。

def barred_window(cv, x0, y0, w=14, h=12):
    """裏の小窓：アルミの枠にくもりガラス、前に縦の面格子（2 ドットおき）。"""
    frame_box(cv, x0, y0, x0 + w - 1, y0 + h - 1, "night3", frame="stone5")
    cv.dots([(x0 + 3, y0 + 3), (x0 + 4, y0 + 3), (x0 + 3, y0 + 4)], "night5")   # ガラスに映る月明かり（左上）
    for x in range(x0 + 2, x0 + w - 2, 3):
        cv.line(x, y0 - 1, x, y0 + h, "stone4")
    cv.line(x0 - 1, y0 - 1, x0 + w, y0 - 1, OUT)
    cv.line(x0 - 1, y0 + h, x0 + w, y0 + h, OUT)


def vent_fan(cv, x0, y0):
    """台所の換気扇（12x12）：銀色の四角い枠、横の格子（羽根よけ）、奥は暗い。"""
    cv.rect(x0, y0, x0 + 11, y0 + 11, OUT)
    cv.rect(x0 + 1, y0 + 1, x0 + 10, y0 + 10, "stone5")
    cv.rect(x0 + 3, y0 + 3, x0 + 8, y0 + 8, "night2")
    for y in (y0 + 4, y0 + 7):
        cv.line(x0 + 3, y, x0 + 8, y, "stone4")
    cv.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, "stone6")   # 左上のつや


def rust_streaks(cv, pts, c="brown1"):
    for x, y, ln in pts:
        cv.rect(x, y, x + 1, y + ln, c)


def back_wall(kind):
    """建物の裏 48x80（第 1 章の店と同じ高さ。並べるときは輪郭を 1 ドット重ねる）。
    kind:
      "mortar"：いぶし瓦＋モルタルの壁。格子の小窓と換気扇。
      "tin"：さびたトタン屋根＋さびたトタンの壁（縦の波、上から下へさびの筋）。格子の小窓。
      "door"：いぶし瓦＋モルタル。鉄の裏口の戸、上に小さなひさし、横に消えた小さな灯り、下に段。"""
    W = 48
    cv = Canvas(W, ROOF_H + WALL_H)
    if kind == "tin":
        draw_roof(cv, "tin", 0, W - 1)
        y0, y1 = ROOF_H, ROOF_H + WALL_H - 1
        cv.rect(0, y0, W - 1, y1, "brown1")
        for x in range(1, W - 1):       # トタンの縦の波：4 ドットごとに明るい山（2）と暗い谷（1）
            k = x % 4
            if k in (0, 1):
                cv.line(x, y0, x, y1, "brown2")
            elif k == 3:
                cv.line(x, y0, x, y1, "brown0")
        rust_streaks(cv, ((8, y0 + 3, 8), (33, y0 + 3, 13), (41, y0 + 24, 6)), "warm1")
        cv.rect(0, y0, W - 1, y0 + 2, "night3")          # 軒の下の影
        cv.rect(0, y1 - 4, W - 1, y1 - 3, "stone3")
        cv.rect(0, y1 - 2, W - 1, y1, "stone2")
        barred_window(cv, 25, 46, 14, 11)
    else:
        draw_roof(cv, "kawara", 0, W - 1)
        draw_wall(cv, "mortar", 0, W - 1)
        # 雨のしみ（軒の下から 2 ドット幅で下りる）
        for sx, ln in ((5, 9), (39, 14)):
            cv.rect(sx, ROOF_H + 3, sx + 1, ROOF_H + 3 + ln, "stone3")
        if kind == "mortar":
            barred_window(cv, 6, 42, 16, 13)
            vent_fan(cv, 30, 42)
        else:  # door
            # 小さなひさし（戸の上。コンクリートの板）
            cv.rect(7, 38, 32, 41, OUT)
            cv.rect(8, 38, 31, 39, "stone5")
            cv.rect(8, 40, 31, 40, "stone4")
            cv.rect(8, 42, 31, 43, "night3")             # ひさしの下の影
            # 鉄の戸（灰色に塗った鉄。上に網入りガラスの小窓、レバーの取っ手）
            cv.rect(11, 44, 28, 75, OUT)
            cv.rect(12, 45, 27, 75, "stone4")
            cv.rect(12, 45, 13, 75, "stone5")            # 左の縁の光（2 列）
            cv.rect(16, 48, 23, 55, OUT)
            cv.rect(17, 49, 22, 54, "night3")
            cv.dots([(17, 49), (18, 49), (17, 50)], "night5")
            cv.rect(23, 61, 26, 62, "stone6")            # レバーの取っ手
            cv.dot(23, 63, OUT)
            # 段（コンクリートの踏み段。光る上の面 2 行）
            cv.rect(9, 76, 30, 77, "stone5")
            cv.rect(9, 78, 30, 79, "stone3")
            # 戸の横の小さな灯り（消えている。点け消しできる町の灯りに使える）
            cv.rect(35, 48, 40, 53, OUT)
            cv.rect(36, 49, 39, 52, "stone5")
            cv.rect(36, 49, 37, 50, "stone6")
            cv.dot(37, 54, OUT)
    return finish(cv)


def back_wall_eave():
    """軒下（雨やどりできる所）64x80：トタン屋根の家の裏に、深い波板のひさし。ひさしの下は暗い（乾いている）。
    ひさしの下の地面には、乾いた石畳のタイル（ch2_cobble_dry）を敷く。ひさしの柱 2 本。"""
    W = 64
    cv = Canvas(W, ROOF_H + WALL_H)
    draw_roof(cv, "tin", 0, W - 1)
    draw_wall(cv, "wood", 0, W - 1)
    # 深いひさし（波板）：壁の上から前へ出る。上の面 8 行（4 ドットごとの山と谷）
    y0 = ROOF_H + 4
    cv.rect(0, y0, W - 1, y0 + 9, "stone4")
    for x in range(W):
        k = x % 4
        if k == 0:
            cv.line(x, y0, x, y0 + 7, "stone5")
        elif k == 3:
            cv.line(x, y0, x, y0 + 7, "stone3")
    cv.rect(0, y0 + 8, W - 1, y0 + 9, "stone3")         # 前のふち
    cv.line(0, y0 - 1, W - 1, y0 - 1, OUT)
    cv.line(0, y0 + 10, W - 1, y0 + 10, OUT)
    cv.rect(0, y0 + 11, W - 1, ROOF_H + WALL_H - 6, "night3")   # ひさしの下の暗がり
    cv.rect(0, y0 + 11, W - 1, y0 + 13, "night2")               # ひさしのすぐ下はいちばん暗い（3 行）
    # 暗がりの中に見える物：板の壁の継ぎ目と、壁ぎわの古い木の長いす
    for x in range(8, W - 4, 8):
        cv.line(x, y0 + 14, x, ROOF_H + WALL_H - 7, "night2")
    cv.rect(10, 64, 45, 66, OUT)
    cv.rect(11, 64, 44, 65, "brown1")
    cv.line(11, 64, 44, 64, "brown2")
    for x in (13, 41):
        cv.rect(x, 67, x + 1, ROOF_H + WALL_H - 6, "brown0")
    # 柱（2 ドット。左が明るい）
    for x in (2, W - 4):
        cv.rect(x, y0 + 11, x, ROOF_H + WALL_H - 1, "stone5")
        cv.rect(x + 1, y0 + 11, x + 1, ROOF_H + WALL_H - 1, "stone3")
    # 基礎（乾いている）
    cv.rect(4, ROOF_H + WALL_H - 5, W - 5, ROOF_H + WALL_H - 4, "stone3")
    cv.rect(4, ROOF_H + WALL_H - 3, W - 5, ROOF_H + WALL_H - 1, "stone2")
    return finish(cv)


def back_wall_2f():
    """二階建ての雑居ビルの裏 64x112（第 1 章の二階建ての家と同じ高さ）。平らな屋上のふち、
    モルタルの壁、各階に小窓。右の半分に非常階段（ch2_fire_escape）を重ねる。"""
    W, H = 64, ROOF_H + 80
    cv = Canvas(W, H)
    # 屋上のふち（パラペット）：上の面＋正面
    cv.rect(0, 0, W - 1, H - 1, "stone4")
    cv.rect(0, 20, W - 1, 23, "stone5")                  # パラペットの上の面
    cv.rect(0, 24, W - 1, 29, "stone4")
    cv.line(0, 30, W - 1, 30, OUT)
    cv.d.rectangle([0, 0, W - 1, 19], fill=CLEAR)        # 上は空（透明）
    cv.rect(0, 31, W - 1, 33, "night3")                  # ふちの下の影
    cv.rect(0, 34, W - 1, H - 1, "stone4")
    # 階の境目の帯
    cv.rect(0, 70, W - 1, 71, "stone5")
    cv.line(0, 72, W - 1, 72, OUT)
    cv.rect(0, 73, W - 1, 74, "stone3")
    # 雨のしみ
    for sx, ln in ((3, 16), (28, 10)):
        cv.rect(sx, 34, sx + 1, 34 + ln, "stone3")
    barred_window(cv, 7, 44, 14, 13)
    barred_window(cv, 7, 82, 14, 13)
    # 基礎
    cv.rect(0, H - 5, W - 1, H - 4, "stone3")
    cv.rect(0, H - 3, W - 1, H - 1, "stone2")
    img = cv.img
    # 外の輪郭（空の部分を除く）
    c2 = Canvas(W, H)
    c2.img.alpha_composite(img)
    c2.d.rectangle([0, 20, W - 1, H - 1], outline=P(OUT))
    return c2.img


FIRE_ESCAPE_KEY = {"O": OUT, "R": "stone4", "r": "stone3", "s": "stone5", "d": "night2"}


def fire_escape():
    """鉄の非常階段 36x78（二階建ての裏の右半分に重ねる）。二階の踊り場（手すりは縦の棒）から、
    一階へ斜めの階段が下りる。灰色に塗った鉄。段は 3 ドットおきの明るい線（段の上の面）。"""
    W, H = 36, 78
    cv = Canvas(W, H)
    # 二階の踊り場（床の高さ y=38。手すり y=28〜37）
    deck_y = 38
    cv.rect(0, deck_y, W - 1, deck_y + 3, OUT)
    cv.rect(1, deck_y + 1, W - 2, deck_y + 1, "stone5")   # 床の上の面
    cv.rect(1, deck_y + 2, W - 2, deck_y + 2, "stone3")   # 床の正面
    cv.line(0, 28, W - 1, 28, OUT)                         # 手すりの上の棒
    cv.line(1, 29, W - 2, 29, "stone5")
    cv.line(0, 30, W - 1, 30, OUT)
    for x in range(0, W, 4):                               # 縦の棒
        cv.line(x, 31, x, deck_y - 1, OUT)
    # 二階の戸（踊り場の奥。鉄の戸の上半分が手すりの向こうに見える）
    cv.rect(20, 6, 33, 27, OUT)
    cv.rect(21, 7, 32, 27, "stone5")
    cv.rect(21, 7, 22, 27, "stone6")
    cv.rect(24, 10, 29, 15, OUT)
    cv.rect(25, 11, 28, 14, "night3")
    # 踊り場を支える柱（右）
    cv.rect(W - 3, deck_y + 4, W - 1, H - 1, OUT)
    cv.line(W - 2, deck_y + 4, W - 2, H - 1, "stone4")
    # 斜めの階段（踊り場の左から右下へ下りる。幅 7）：段の上の面（明）と、けこみ（暗）
    for i in range(0, 34):
        y = deck_y + 4 + i
        x = 2 + (i * 22) // 34
        if y >= H:
            break
        cv.line(x, y, x + 8, y, OUT)
        cv.line(x + 1, y, x + 7, y, "stone5" if i % 3 == 0 else "stone3")
    # 階段の手すり（斜めの線。段より上に）
    for i in range(0, 34):
        y = deck_y - 6 + i
        x = 2 + (i * 22) // 34
        cv.dot(x, y, OUT)
        cv.dot(x + 1, y, "stone5")
    return cv.img


# ================================================================ 壁に重ねる物（雨どい・配管）

def downpipe():
    """雨どい 10x80：上に軒どいの端（横の箱）、縦のパイプ（3 ドット。左が明るい）、16 ドットごとの留め金、
    下は地面の近くで前へ曲がる口。壁（高さ 80）にそのまま重ねる。"""
    W, H = 10, 80
    cv = Canvas(W, H)
    cv.rect(0, 26, W - 1, 31, OUT)                      # 軒どい（屋根のふちの横の箱）
    cv.rect(1, 27, W - 2, 28, "stone6")
    cv.rect(1, 29, W - 2, 30, "stone4")
    cv.rect(4, 32, 8, 73, OUT)                          # 縦のパイプ
    cv.line(5, 32, 5, 73, "stone6")
    cv.line(6, 32, 6, 73, "stone5")
    cv.line(7, 32, 7, 73, "stone4")
    for y in range(40, 72, 14):                         # 留め金
        cv.rect(3, y, 9, y + 1, OUT)
        cv.line(4, y, 8, y, "stone3")
    cv.rect(2, 73, 8, 77, OUT)                          # 下の曲がり口（前へ向く。口は暗い）
    cv.rect(3, 74, 7, 75, "stone5")
    cv.rect(3, 76, 7, 76, "night2")
    return cv.img


def gas_pipes():
    """ガスのメーターと配管 16x30：壁に重ねる（足元をそろえる）。白い箱のメーター（丸い窓）から、
    2 本の管が地面へ下りる。"""
    W, H = 16, 30
    cv = Canvas(W, H)
    for x in (3, 10):                                   # 縦の管（2 ドット＋輪郭）
        cv.rect(x - 1, 14, x + 2, H - 1, OUT)
        cv.line(x, 14, x, H - 1, "stone5")
        cv.line(x + 1, 14, x + 1, H - 1, "stone3")
    cv.rect(0, 22, 15, 23, OUT)                         # 横につなぐ管
    cv.rect(1, 2, 14, 15, OUT)                          # メーター
    cv.rect(2, 3, 13, 14, "stone6")
    cv.rect(2, 3, 13, 4, "stone7")
    cv.rect(10, 3, 13, 14, "stone5")                    # 右の側面（影）
    cv.rect(4, 7, 8, 10, OUT)
    cv.rect(5, 8, 7, 9, "night3")
    return cv.img


# ================================================================ 路地の小物（地面に置く。足元がピボット）

def ac_unit():
    """室外機 20x18（マップでは通れない・光をさえぎって影を落とす。高さ 1）。
    白っぽい箱を上の面＋正面で見せる。正面の左 2/3 に丸い羽根の格子（暗い穴に十字の格子と真ん中の軸）、
    右に縦の通気の切れ目、下に 2 本の脚。右の 2 列は影の側面。"""
    W, H = 20, 18
    cv = Canvas(W, H)
    cv.rect(0, 0, W - 1, 15, OUT)
    cv.rect(1, 1, W - 2, 2, "stone7")                   # 上の面（光が当たる）
    cv.line(0, 3, W - 1, 3, OUT)
    cv.rect(1, 4, W - 2, 14, "stone6")                  # 正面
    cv.rect(W - 3, 4, W - 2, 14, "stone5")              # 右の側面の影（2 列）
    cv.d.ellipse([2, 5, 12, 14], fill=P(OUT))           # 羽根の丸い穴
    cv.d.ellipse([3, 6, 11, 13], fill=P("night2"))
    cv.line(7, 6, 7, 13, "stone4")                      # 十字の格子
    cv.line(3, 9, 11, 9, "stone4")
    cv.rect(6, 9, 7, 10, "stone5")                      # 真ん中の軸
    for x in (14, 16):                                  # 通気の切れ目
        cv.line(x, 6, x, 12, "stone4")
    cv.rect(1, 4, 2, 5, "stone7")                       # 左上のつや
    for x0 in (2, W - 5):                               # 脚
        cv.rect(x0, 15, x0 + 2, 17, OUT)
        cv.line(x0 + 1, 15, x0 + 1, 16, "stone3")
    return cv.img


def ac_unit_stack():
    """2 段に積んだ室外機 22x34（鉄の台に 2 台）。マップでは通れない・影が長い。"""
    W, H = 22, 34
    cv = Canvas(W, H)
    one = ac_unit()
    cv.img.alpha_composite(one.crop((0, 0, 20, 16)), (1, 0))
    cv.img.alpha_composite(one.crop((0, 0, 20, 16)), (1, 16))
    # 鉄の台（L 字の脚）
    cv.rect(0, 31, W - 1, 33, OUT)
    cv.line(1, 32, W - 2, 32, "stone4")
    for x in (0, W - 2):
        cv.rect(x, 14, x + 1, 33, OUT)
    return cv.img


TRASH_STATION_KEY = {"O": OUT, "T": "stone5", "t": "stone4", "F": "stone5", "f": "stone3",
                     "k": "night2", "W": "stone7", "w": "stone6", "v": "stone5", "m": "stone4",
                     "p": "stone7", "q": "stone4"}


def trash_station():
    """ごみ置き場 34x30（金網の箱、かたむいた屋根、中に白い袋。前の柱に小さな貼り紙）。
    マップでは通れない・影を落とす。"""
    W, H = 34, 30
    cv = Canvas(W, H)
    # 屋根（前へかたむいた鉄の板）：上の面 4 行＋前のふち 2 行
    cv.rect(0, 0, W - 1, 7, OUT)
    cv.rect(1, 1, W - 2, 4, "stone5")
    cv.rect(1, 1, W - 2, 1, "stone6")
    cv.rect(1, 5, W - 2, 6, "stone3")
    # 箱の中（暗い）
    cv.rect(0, 8, W - 1, H - 1, OUT)
    cv.rect(1, 8, W - 2, H - 3, "night2")
    # 白い袋（横に広い丸いかたまり 3 つ。結び目が上、左上が明るい）。縦長にすると人の形に見えたので低く広く
    bag = [
        "....OO......",
        "...OWWO.....",
        ".OOOwwOOOO..",
        "OWWWwwwwwvO.",
        "OWwwwwwwvvvO",
        "OwwwwwwvvvvO",
        "OwwwwwvvvvvO",
        ".OOOOOOOOOO.",
    ]
    key = {"O": OUT, "W": "stone7", "w": "stone6", "v": "stone5"}
    for bx, by in ((2, 19), (20, 19), (11, 15)):
        cv.stamp(bag, key, bx, by)
    # 金網：縦の針金を 4 ドットおきに重ね、上に横の桟（細かいひし形の網は、1 倍だと砂あらしに見えた）
    for x in range(4, W - 2, 4):
        cv.line(x, 8, x, H - 4, "stone4")
    cv.line(1, 12, W - 2, 12, "stone4")
    # 柱（左右と真ん中）。左の柱は明るい
    for x, c in ((1, "stone6"), (16, "stone5"), (W - 2, "stone4")):
        cv.rect(x, 8, x, H - 2, c)
    # 下の枠
    cv.rect(1, H - 3, W - 2, H - 2, "stone3")
    # 貼り紙（ごみの日）
    cv.rect(17, 10, 23, 16, OUT)
    cv.rect(18, 11, 22, 15, "stone7")
    cv.line(19, 12, 21, 12, "stone4")
    cv.line(19, 14, 20, 14, "stone4")
    return cv.img


UMBRELLA_LOST = [  # 忘れ傘 9x20：壁に立てかけた閉じたビニール傘（白い持ち手、すける白いビニール、先は細い）。長さ約 90 cm
    "..OOOO...",
    ".OWWWWO..",
    "OWO..OWO.",
    ".O...OWO.",
    ".....OwO.",
    "....OOwOO",
    "...OwWmvO",
    "...OwWmvO",
    "...OwwmvO",
    "...OwwmvO",
    "...OwwmvO",
    "...OOwmvO",
    "....OwmvO",
    "....OwmO.",
    "....OOvO.",
    ".....OmO.",
    ".....OmO.",
    ".....OmO.",
    ".....OOO.",
    ".........",
]
UMBRELLA_KEY = {"O": OUT, "W": "stone7", "w": "stone6", "v": "stone5", "m": "stone4"}

BALL = [  # 軟式のボール 5x5（壁の下に落ちている。海斗のボール）
    ".OOO.",
    "OWwwO",
    "OwwrO",
    "OwrwO",
    ".OOO.",
]
BALL_KEY = {"O": OUT, "W": "stone7", "w": "stone6", "r": "red1"}

PUSH_PLANTER = [  # 押して動かせる植木鉢 20x24：四角い大きなプランターを、車輪つきの木の台にのせた形（車輪が「動かせる」しるし）
    "......OOOOOO........",
    "....OOGGGgggOO......",
    "...OGGGggggggdO.....",
    "..OGGgggGggggddO....",
    "..OGgggggggdgddO....",
    ".OGgggggGgggdddO....",
    ".OggggggggggddddO...",
    "..OgggggggddddddO...",
    "..OOOggdgddddOOO....",
    ".OOOOOOOOOOOOOOOOO..",
    ".OTTTTTTTTTTTTTTtO..",
    ".OOOOOOOOOOOOOOOOO..",
    "..OTTTTTTTTTTTttO...",
    "..OTTTTTTTTTTttO....",
    "..OTTTTTTTTTTttO....",
    "..OTTTTTTTTTTttO....",
    "..OTTTTTTTTTTttO....",
    "..OOOOOOOOOOOOOO....",
    "OOOOOOOOOOOOOOOOOOO.",
    "ObbbbbbbbbbbbbbbbbO.",
    "OOOOOOOOOOOOOOOOOOO.",
    ".OkkO........OkkO...",
    ".OkkO........OkkO...",
    "..OO..........OO....",
]
PUSH_PLANTER_KEY = {"O": OUT, "G": "green2", "g": "green1", "d": "green0",
                    "T": "warm2", "t": "warm1", "b": "brown1", "k": "stone3"}

PUSH_SIGN = [  # 押して動かせるスタンド看板 14x28：電気の消えた縦長の看板（白地に赤い字 3 つ）、下に重しの台と車輪
    "OOOOOOOOOOOO..",
    "OsssssssssqO..",
    "OsWWWWWWWWqO..",
    "OsWWrrrrWWqO..",
    "OsWWrWWrWWqO..",
    "OsWWrrrrWWqO..",
    "OsWWWWWWWWqO..",
    "OsWWWrWWWWqO..",
    "OsWWrrrrWWqO..",
    "OsWWWrWrWWqO..",
    "OsWWWWWWWWqO..",
    "OsWWrrrrWWqO..",
    "OsWWWWrWWWqO..",
    "OsWWWrWrWWqO..",
    "OsWWWWWWWWqO..",
    "OsssssssssqO..",
    "OOOOOOOOOOOO..",
    "....OsqO......",
    "....OsqO......",
    "..OOOOOOOO....",
    ".OssssssqqO...",
    ".OqqqqqqqqO...",
    ".OOOOOOOOOO...",
    "..OkO..OkO....",
    "..OOO..OOO....",
    "..............",
    "..............",
    "..............",
]
PUSH_SIGN_KEY = {"O": OUT, "s": "stone4", "q": "stone3", "W": "stone5", "r": "red0", "k": "stone2"}


def fence_tin(gap=False):
    """さびたトタンの塀 32x32（路地の端。並べるときは輪郭を 1 ドット重ねる）。
    gap=True：下の角がめくれて、すき間が暗く口を開けている（暗いと通れる抜け道）。"""
    W, H = 33, 32
    cv = Canvas(W, H)
    cv.rect(0, 0, W - 1, H - 1, "brown1")
    for x in range(1, W - 1):
        k = x % 4
        if k in (0, 1):
            cv.line(x, 2, x, H - 4, "brown2")
        elif k == 3:
            cv.line(x, 2, x, H - 4, "brown0")
    cv.rect(0, 0, W - 1, 1, "stone4")                   # 上のふちの押さえ
    rust_streaks(cv, ((6, 2, 6), (21, 2, 10)), "warm1")
    cv.rect(0, H - 3, W - 1, H - 1, "stone2")           # 足元のコンクリート
    if gap:
        # めくれた角（右下）と、その奥の暗いすき間
        hole = [
            "......OOOO...",
            "....OOkkkkO..",
            "...OkkkkkkkO.",
            "..OkkkkkkkkkO",
            ".OkkkkkkkkkkO",
            ".OkkkkkkkkkkO",
            "OkkkkkkkkkkkO",
            "OkkkkkkkkkkkO",
            "OkkkkkkkkkkkO",
            "OkkkkkkkkkkkO",
            "OkkkkkkkkkkkO",
        ]
        cv.stamp(hole, {"O": OUT, "k": "night0"}, 12, H - 11)
        # めくれた板（手前へ曲がった波板のかけら。左上が明るい）
        flap = [
            "OOOOO",
            "OCCcO",
            "OCccO",
            "OCcO.",
            "OcO..",
            "OO...",
        ]
        cv.stamp(flap, {"O": OUT, "C": "brown2", "c": "brown1"}, 25, H - 10)
    cv.d.rectangle([0, 0, W - 1, H - 1], outline=P(OUT))
    return cv.img


# ================================================================ 書き出し

def make_all():
    """名前 → (書き出し先のフォルダ, 絵)。名前はすべて ch2_ で始める。"""
    items = {}
    for i in range(4):
        items[f"ch2_cobble_{i}"] = ("Tiles", tile_cobble(i))
    items["ch2_cobble_dry"] = ("Tiles", tile_cobble(0, dry=True))
    items["ch2_gutter"] = ("Tiles", tile_gutter())
    items["ch2_roof_tin"] = ("Tiles", tile_roof_tin())
    items["ch2_puddle_0"] = ("Props", from_map(PUDDLE_1, PUDDLE_KEY))
    items["ch2_puddle_1"] = ("Props", from_map(PUDDLE_2, PUDDLE_KEY))
    items["ch2_puddle_2"] = ("Props", from_map(PUDDLE_3, PUDDLE_KEY))
    # バッティングセンター
    items["ch2_bc_wall_0"] = ("Buildings", bc_wall("plain"))
    items["ch2_bc_wall_1"] = ("Buildings", bc_wall("marks"))
    items["ch2_bc_wall_target"] = ("Buildings", bc_wall("target"))
    items["ch2_bc_net"] = ("Buildings", bc_net())
    items["ch2_bc_net_end"] = ("Buildings", bc_net(end=True))
    items["ch2_bc_inside"] = ("Buildings", bc_inside())
    items["ch2_bc_sign_off"] = ("Props", bc_sign())
    items["ch2_bc_light_off"] = ("Props", bc_light_tower())
    # 路地の両側の建物の裏
    items["ch2_back_wall_mortar"] = ("Buildings", back_wall("mortar"))
    items["ch2_back_wall_tin"] = ("Buildings", back_wall("tin"))
    items["ch2_back_wall_door"] = ("Buildings", back_wall("door"))
    items["ch2_back_wall_eave"] = ("Buildings", back_wall_eave())
    items["ch2_back_wall_2f"] = ("Buildings", back_wall_2f())
    items["ch2_fire_escape"] = ("Buildings", fire_escape())
    items["ch2_downpipe"] = ("Props", downpipe())
    items["ch2_gas_pipes"] = ("Props", gas_pipes())
    # 小物
    items["ch2_ac_unit"] = ("Props", ac_unit())
    items["ch2_ac_unit_stack"] = ("Props", ac_unit_stack())
    items["ch2_trash_station"] = ("Props", trash_station())
    items["ch2_umbrella_lost"] = ("Props", from_map(UMBRELLA_LOST, UMBRELLA_KEY))
    items["ch2_ball"] = ("Props", from_map(BALL, BALL_KEY))
    items["ch2_push_planter"] = ("Props", from_map(PUSH_PLANTER, PUSH_PLANTER_KEY))
    items["ch2_push_sign"] = ("Props", from_map(PUSH_SIGN, PUSH_SIGN_KEY))
    items["ch2_fence_tin"] = ("Buildings", fence_tin())
    items["ch2_fence_tin_gap"] = ("Buildings", fence_tin(gap=True))
    return items


# タイルは clean_corners をかけない（輪郭線が無い。第 1 章の build_tiles と同じ）。網は輪郭線の色を使わないのでかけても変わらない。
NO_CLEAN = ("Tiles",)


def build(save):
    out = {}
    for name, (folder, img) in make_all().items():
        out[name] = save(img, folder, f"{name}.png", clean=folder not in NO_CLEAN)
    return out


# ================================================================ 見本の画像（Logs/shots/ch2/ と Tools/Art/preview/）

import os  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "Assets", "005_Textures")


def _tex(rel):
    return Image.open(os.path.join(TEX, rel)).convert("RGBA")


def _up(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def _glow(img, cx, cy, radius, rgb, strength):
    """灯りのまわりを明るくする（見本の画像だけ。ゲームでは Light 2D）。"""
    px = img.load()
    for y in range(max(0, cy - radius), min(img.height, cy + radius)):
        for x in range(max(0, cx - radius), min(img.width, cx + radius)):
            d = ((x - cx) ** 2 + ((y - cy) * 1.4) ** 2) ** 0.5
            if d >= radius:
                continue
            k = strength * (1 - d / radius) ** 2
            r, g, b, a = px[x, y]
            px[x, y] = (min(255, int(r + (rgb[0] - r * 0.3) * k)), min(255, int(g + (rgb[1] - g * 0.3) * k)),
                        min(255, int(b + (rgb[2] - b * 0.3) * k)), a)


def night_tint(scene):
    """ゲームに近い夜の色：青い月明かりで沈める（第 1 章の見本 light_ch1_street と同じ重ね方）。"""
    return Image.alpha_composite(scene, Image.new("RGBA", scene.size, (30, 45, 110, 100)))


GROUND_Y = 144   # 場面の見本で、壁の足元の高さ（タイルの境目）


def alley_scene(items, with_people=True):
    """バッティングセンターの裏の路地の 1 画面（480x270）。左にバッティングセンター、右に店の裏。"""
    W, H = 480, 270
    G = GROUND_Y
    im = {k: v for k, (_, v) in items.items()}
    scene = Image.new("RGBA", (W, H), P("night1"))
    # 地面：ぬれた石畳。軒下の前だけ乾いた石。下の 2 行はトタンの塀（南の端）
    pattern = [0, 1, 0, 2, 3, 1, 0, 3, 1, 2, 0, 1, 3]
    for ty in range(G // 16, (H + 15) // 16):
        for tx in range(W // 16):
            name = f"ch2_cobble_{pattern[(tx * 5 + ty * 7) % len(pattern)]}"
            if ty == G // 16 and 25 <= tx <= 28:
                name = "ch2_cobble_dry"          # 軒下（乾いている）
            if ty == G // 16 + 4:
                name = "ch2_gutter"              # 路地の真ん中の排水のみぞ
            scene.alpha_composite(im[name], (tx * 16, ty * 16))

    def put(img, x, foot_y):
        scene.alpha_composite(img, (x - img.width // 2, foot_y - img.height))

    def put_tl(img, x, y):
        scene.alpha_composite(img, (x, y))

    # ---- バッティングセンター（x 0〜288）
    wall_top = G - BC_WALL_H
    put_tl(im["ch2_bc_inside"], 0, wall_top - 40)
    put_tl(im["ch2_bc_inside"], 96, wall_top - 40)
    put_tl(im["ch2_bc_inside"], 192, wall_top - 40)
    for x in range(0, 288, NET_W):
        put_tl(im["ch2_bc_net"], x, wall_top - NET_H + 2)
    put_tl(im["ch2_bc_net_end"], 288, wall_top - NET_H + 2)
    put_tl(im["ch2_bc_sign_off"], 40, wall_top - NET_H + 10)
    kinds = ["ch2_bc_wall_0", "ch2_bc_wall_1", "ch2_bc_wall_0", "ch2_bc_wall_1", "ch2_bc_wall_target",
             "ch2_bc_wall_1", "ch2_bc_wall_0", "ch2_bc_wall_1", "ch2_bc_wall_0"]
    for i, k in enumerate(kinds):
        put_tl(im[k], i * NET_W, wall_top)
    # ---- 店の裏（x 288〜）：裏口・二階建て（非常階段）・軒下・モルタルの裏
    # 消えた照明塔は、店の屋根の向こうに立つ（灯りの枠が空に見える）
    put(im["ch2_bc_light_off"], 300, G)
    x = 288
    for k in ("ch2_back_wall_door", "ch2_back_wall_2f", "ch2_back_wall_eave", "ch2_back_wall_mortar"):
        img = im[k]
        put_tl(img, x, G - img.height)
        if k == "ch2_back_wall_2f":
            put_tl(im["ch2_fire_escape"], x + img.width - 37, G - im["ch2_fire_escape"].height)
            put_tl(im["ch2_gas_pipes"], x + 26, G - 30)
        x += img.width - 1
    put_tl(im["ch2_downpipe"], 288 + 40, G - 80)
    # 小物
    put(im["ch2_ac_unit_stack"], 470, G + 6)
    put(im["ch2_ac_unit"], 330, G + 6)   # 室外機は壁ぎわに（道の真ん中に出さない。ユーザーの指摘）
    put(im["ch2_trash_station"], 248, G + 10)
    put(im["ch2_umbrella_lost"], 420, G + 2)
    put(im["ch2_ball"], 128, G + 6)
    put(im["ch2_push_planter"], 92, G + 58)
    put(im["ch2_push_sign"], 360, G + 74)
    put(im["ch2_puddle_1"], 196, G + 46)
    put(im["ch2_puddle_0"], 420, G + 90)
    # 南の端：トタンの塀（1 か所だけ、めくれたすき間＝抜け道）
    fy = H - 30
    for i, xx in enumerate(range(0, W, 32)):
        put_tl(im["ch2_fence_tin_gap" if i == 9 else "ch2_fence_tin"], xx, fy)
    # 第 1 章の家の前の防犯灯（点いている）：ぬれた地面の光り方を見るため
    lamp = _tex("Props/lamp_house.png")
    put(lamp, 448, G + 22)
    if with_people:
        kaito = _tex("Characters/Kaito/kaito_idle_up_0.png")
        ruri = _tex("Characters/Ruri/ruri_idle_left_0.png")
        lantern = _tex("Props/lantern.png")
        put(kaito, 152, G + 30)
        put(ruri, 236, G + 52)
        put(lantern, 229, G + 44)
    lit = night_tint(scene)
    _glow(lit, 458, G - 20, 80, (200, 215, 255), 0.35)     # 防犯灯（白っぽい）
    _glow(lit, 229, G + 38, 46, (255, 190, 110), 0.45)     # ランタン
    return lit


# 見本の一覧に書く説明：名前 → (日本語の名前, マップでの役割)
LABELS = {
    "ch2_cobble_0": ("ぬれた石畳 0", "地面・通れる"),
    "ch2_cobble_1": ("ぬれた石畳 1", "地面・通れる"),
    "ch2_cobble_2": ("ぬれた石畳 2", "地面・通れる"),
    "ch2_cobble_3": ("ぬれた石畳 3", "地面・通れる"),
    "ch2_cobble_dry": ("軒下の乾いた石畳", "地面・通れる（雨やどり）"),
    "ch2_gutter": ("排水のみぞ", "地面・通れる"),
    "ch2_roof_tin": ("上から見たトタン屋根", "建物の上・通れない"),
    "ch2_puddle_0": ("水たまり（1 マス）", "地面・通れる（逆さの影の場所）"),
    "ch2_puddle_1": ("水たまり（2 マス）", "地面・通れる（逆さの影の場所）"),
    "ch2_puddle_2": ("水たまり（大きめ 40x16）", "地面・通れる（海斗の帽子が落ちる所）"),
    "ch2_bc_wall_0": ("バッティングセンターの裏の壁", "壁・通れない（並べる）"),
    "ch2_bc_wall_1": ("同じ壁（ボールの跡）", "壁・通れない（並べる）"),
    "ch2_bc_wall_target": ("同じ壁（的の四角）", "壁・通れない（海斗が投げる壁）"),
    "ch2_bc_net": ("高い支柱と緑の網", "飾り（壁の上に並べる）"),
    "ch2_bc_net_end": ("網の右はしの支柱", "飾り"),
    "ch2_bc_inside": ("網ごしの中（機械・打席）", "飾り（網の後ろ）"),
    "ch2_bc_sign_off": ("消えた看板", "飾り（頭の上）"),
    "ch2_bc_light_off": ("消えた照明塔", "飾り（建物の向こう）"),
    "ch2_back_wall_mortar": ("店の裏（モルタル）", "壁・通れない（並べる）"),
    "ch2_back_wall_tin": ("店の裏（トタン）", "壁・通れない（並べる）"),
    "ch2_back_wall_door": ("店の裏口（鉄の戸・灯り）", "壁・通れない（灯りは点け消し用）"),
    "ch2_back_wall_eave": ("軒下（深いひさし）", "壁・通れない（前は雨やどり）"),
    "ch2_back_wall_2f": ("二階建ての裏", "壁・通れない"),
    "ch2_fire_escape": ("非常階段", "飾り（二階建てに重ねる）"),
    "ch2_downpipe": ("雨どい", "飾り（壁に重ねる）"),
    "ch2_gas_pipes": ("ガスのメーターと配管", "飾り（壁に重ねる）"),
    "ch2_ac_unit": ("室外機", "影を落とす・通れない"),
    "ch2_ac_unit_stack": ("積んだ室外機", "影を落とす・通れない"),
    "ch2_trash_station": ("ごみ置き場", "影を落とす・通れない"),
    "ch2_umbrella_lost": ("忘れ傘", "飾り（調べる）"),
    "ch2_ball": ("ボール", "飾り"),
    "ch2_push_planter": ("車輪つきの植木鉢", "押せる・影を落とす"),
    "ch2_push_sign": ("車輪つきのスタンド看板", "押せる・影を落とす"),
    "ch2_fence_tin": ("トタンの塀", "通れない（並べる）"),
    "ch2_fence_tin_gap": ("めくれた塀のすき間", "抜け道（暗いと通れる）"),
}


def _font(size):
    from PIL import ImageFont
    for path in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc",
                 os.path.join(ROOT, "Assets", "008_Fonts", "DotGothic16-Regular.ttf")):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def assets_sheet(items):
    """作った物の一覧：名前・ファイル名・大きさ・役割、等倍と 4 倍。終わりにルリと海斗を並べた大きさの比べ。"""
    from PIL import ImageDraw
    bg = P("night2")
    f1, f2 = _font(15), _font(12)
    cards = []
    for name, (folder, img) in items.items():
        jp, role = LABELS[name]
        big = _up(img, 4)
        w = max(img.width + 12 + big.width, 250)
        h = 62 + max(big.height, img.height)
        card = Image.new("RGBA", (w, h), bg)
        d = ImageDraw.Draw(card)
        d.text((0, 0), jp, font=f1, fill=(235, 238, 250))
        d.text((0, 20), f"{folder}/{name}.png  {img.width}x{img.height}", font=f2, fill=(170, 180, 215))
        d.text((0, 38), f"役割：{role}", font=f2, fill=(240, 200, 140))
        card.alpha_composite(img, (0, 62))
        card.alpha_composite(big, (img.width + 12, 62))
        cards.append(card)
    # 大きさの比べ：ルリと海斗を、壁・小物と同じ地面に立たせる（等倍と 4 倍）
    ruri = _tex("Characters/Ruri/ruri_idle_down_0.png")
    kaito = _tex("Characters/Kaito/kaito_idle_down_0.png")
    row = [items[k][1] for k in ("ch2_bc_wall_target", "ch2_back_wall_door", "ch2_ac_unit", "ch2_trash_station",
                                 "ch2_push_planter", "ch2_push_sign", "ch2_umbrella_lost", "ch2_fence_tin_gap")]
    row = [ruri, kaito] + row
    rw = sum(i.width + 4 for i in row) + 4
    rh = max(i.height for i in row) + 4
    line = Image.new("RGBA", (rw, rh), bg)
    x = 4
    for i in row:
        line.alpha_composite(i, (x, rh - 2 - i.height))
        x += i.width + 4
    scale_card = Image.new("RGBA", (rw * 5 + 12, rh * 4 + 44), bg)
    d = ImageDraw.Draw(scale_card)
    d.text((0, 0), "大きさの比べ：ルリ（体 29 ドット）・海斗（33 ドット）と並べる", font=f1, fill=(235, 238, 250))
    d.text((0, 20), "左：等倍　右：4 倍（足元をそろえた）", font=f2, fill=(170, 180, 215))
    scale_card.alpha_composite(line, (0, 44 + rh * 3))
    scale_card.alpha_composite(_up(line, 4), (rw + 12, 44))
    cards.append(scale_card)
    # 並べる（横 1900 で折り返す）
    W, pad = 1900, 16
    x = y = pad
    rowh = 0
    pos = []
    for c in cards:
        if x + c.width > W - pad and x > pad:
            x, y, rowh = pad, y + rowh + pad, 0
        pos.append((x, y))
        x += c.width + pad
        rowh = max(rowh, c.height)
    sheet = Image.new("RGBA", (W, y + rowh + pad), bg)
    for c, p in zip(cards, pos):
        sheet.alpha_composite(c, p)
    return sheet


def compare_ch1(items):
    """第 1 章と並べた比べ：上に第 1 章の店の表と第 2 章の店の裏・バッティングセンターの壁を同じ地面に（3 倍）、
    下に第 1 章の商店街の見本と第 2 章の路地の見本（どちらも同じ夜の色、2 倍で縦に並べる）。"""
    from PIL import ImageDraw
    bg = P("night2")
    f1 = _font(18)
    names1 = ["Buildings/lamp_shop.png", "Buildings/shutter_shop_1.png", "Buildings/house.png"]
    row = [_tex(n) for n in names1]
    row += [items[k][1] for k in ("ch2_back_wall_door", "ch2_back_wall_2f", "ch2_back_wall_tin", "ch2_bc_wall_target")]
    rw = sum(i.width for i in row) + 8 * len(row) + 8 + 24
    rh = max(i.height for i in row) + 24
    top = Image.new("RGBA", (rw, rh), bg)
    x = 8
    ground = rh - 16
    for k in range(rw // 16 + 1):
        top.alpha_composite(items[f"ch2_cobble_{k % 4}"][1], (k * 16, ground))
    for i in row:
        top.alpha_composite(i, (x, ground - i.height))
        x += i.width + 8
    top.alpha_composite(_tex("Characters/Ruri/ruri_idle_down_0.png"), (x, ground - 30))
    top = _up(night_tint(top), 3)
    ch1 = Image.open(os.path.join(ROOT, "Tools", "Art", "preview", "ch1_street.png")).convert("RGBA")
    ch2 = _up(alley_scene(items), 2)
    W = max(top.width, ch1.width) + 40
    H = 50 + top.height + 50 + ch1.height + 50 + ch2.height + 20
    out = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(out)
    y = 10
    d.text((20, y), "左 3 つ：第 1 章の店の表と家　右 4 つ：第 2 章の店の裏・二階建て・トタン・バッティングセンターの壁（3 倍）",
           font=f1, fill=(235, 238, 250))
    out.alpha_composite(top, (20, y + 36))
    y += 36 + top.height + 14
    d.text((20, y), "第 1 章：夜の商店街（今の見本、2 倍）", font=f1, fill=(235, 238, 250))
    out.alpha_composite(ch1, (20, y + 36))
    y += 36 + ch1.height + 14
    d.text((20, y), "第 2 章：バッティングセンターの裏の雨の路地（今回の部品で組んだ見本、2 倍）", font=f1, fill=(235, 238, 250))
    out.alpha_composite(ch2, (20, y + 36))
    return out


def write_shots(items, folder):
    os.makedirs(folder, exist_ok=True)
    assets_sheet(items).save(os.path.join(folder, "alley_assets_v1.png"))
    _up(alley_scene(items), 3).save(os.path.join(folder, "alley_scene_v1.png"))
    compare_ch1(items).save(os.path.join(folder, "alley_compare_ch1_v1.png"))


def build_preview(out):
    """build.py から：Tools/Art/preview/ に、路地の見本（2 倍）を書く。"""
    items = {k: (f, out[k]) for k, (f, _) in make_all().items()}
    _up(alley_scene(items), 2).save(os.path.join(ROOT, "Tools", "Art", "preview", "ch2_alley.png"))


if __name__ == "__main__":
    # python Tools/Art/ch2_alley.py：見本の画像だけを Logs/shots/ch2/ に書く（Assets には書かない）
    # 絵は Assets に書き出したもの（clean_corners のあと）を使う。まだ無ければ、ここで描いたもの
    items = {}
    for k, (folder, img) in make_all().items():
        path = os.path.join(TEX, folder, f"{k}.png")
        items[k] = (folder, Image.open(path).convert("RGBA") if os.path.exists(path) else img)
    write_shots(items, os.path.join(ROOT, "Logs", "shots", "ch2"))
    print("shots written")
