"""第 1 章「バス停と商店街」の素材：建物の正面、バス停、小物、地面のタイル。

描き方は Tools/Art/STYLE.md のとおり。
- 3/4 ビュー：屋根の上面（瓦・トタン）＋建物の正面。1 階建ての店は 幅 4〜5 タイル × 高さ 5 タイル（屋根 2＋壁 3）。
- 光は画面の左上から：屋根の瓦は筋の左が明るく右が暗い。軒の下の壁には 3 ドットの影のかたまり。
- 参考にしたもの：昭和の商店街（瓦屋根の木造の店、シャッター、オーニング、丸ポスト、電柱、カーブミラー）。
  夜なので、窓の明かりは「起きている人がいる」所だけにする（おばあさんの店の奥、二階の一部屋など）。
"""

import math

from PIL import Image, ImageDraw

from palette import RAMPS, hex_to_rgba

CLEAR = (0, 0, 0, 0)


def P(name):
    """'stone3' → RGBA。"""
    ramp = name.rstrip("0123456789")
    return hex_to_rgba(RAMPS[ramp][int(name[len(ramp):])])


OUT = "night1"  # 輪郭


class Canvas:
    def __init__(self, w, h):
        self.img = Image.new("RGBA", (w, h), CLEAR)
        self.d = ImageDraw.Draw(self.img)
        self.px = self.img.load()
        self.w, self.h = w, h

    def rect(self, x0, y0, x1, y1, c, outline=None):
        self.d.rectangle([x0, y0, x1, y1], fill=P(c), outline=P(outline) if outline else None)

    def line(self, x0, y0, x1, y1, c):
        self.d.line([x0, y0, x1, y1], fill=P(c))

    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = P(c)

    def dots(self, pts, c):
        for x, y in pts:
            self.dot(x, y, c)

    def stamp(self, rows, key, x0, y0):
        """ピクセルマップを (x0, y0) に置く（'.' は透明＝下を残す）。"""
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    self.dot(x0 + x, y0 + y, key[ch])

    def outline_silhouette(self, c=OUT):
        """不透明な部分のまわり（上下左右）に 1 ドットの輪郭を足す。"""
        src = self.img.copy().load()
        for y in range(self.h):
            for x in range(self.w):
                if src[x, y][3]:
                    continue
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < self.w and 0 <= ny < self.h and src[nx, ny][3]:
                        self.px[x, y] = P(c)
                        break


def from_map(rows, key):
    c = Canvas(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        assert len(row) == c.w, f"row {y}: {row!r} ({len(row)} != {c.w})"
    c.stamp(rows, key, 0, 0)
    return c.img


# ================================================================ 建物の部品

ROOFS = {
    # (暗, 基本, 明, 棟)：いぶし瓦（青みの灰）、トタン（さびた赤）
    "kawara": ("stone2", "stone3", "stone4", "stone1"),
    "tin": ("red0", "brown2", "red1", "brown1"),
}

WALLS = {
    # (基本, 目地・板の継ぎ目, 明るい縁)
    "wood": ("brown1", "brown0", "brown2"),
    "plaster": ("stone5", "stone4", "stone6"),
    "mortar": ("stone4", "stone3", "stone5"),
}

ROOF_H = 32  # 屋根（棟＋瓦＋軒先）
WALL_H = 48  # 壁（3 タイル）


def draw_roof(cv, kind, x0, x1, y0=0, h=ROOF_H):
    dark, base, light, ridge = ROOFS[kind]
    cv.rect(x0, y0, x1, y0 + h - 1, base)
    # 棟（いちばん上）：3 行
    cv.rect(x0, y0, x1, y0 + 2, ridge)
    cv.rect(x0, y0 + 3, x1, y0 + 4, dark)  # 棟の下の影（2 行）
    if kind == "kawara":
        # 丸瓦の筋：4 ドットごとに「明・基本・基本・暗」（左が明るい）。輪郭のすぐ内側（x0+1）は基本の色にする
        for x in range(x0, x1 + 1):
            k = (x - x0) % 4
            if k == 0:
                cv.line(x, y0 + 5, x, y0 + h - 5, light)
            elif k == 3:
                cv.line(x, y0 + 5, x, y0 + h - 5, dark)
        # 瓦の段の重なり（同じ色にはさまれた 1 本線）
        for y in range(y0 + 9, y0 + h - 5, 6):
            for x in range(x0, x1 + 1):
                if (x - x0) % 4 in (1, 2):
                    cv.dot(x, y, dark)
        # 軒先瓦：丸い瓦の先が並ぶ（明 2・基本 1・暗 1。暗い所は上の筋とまっすぐつなげる）
        for x in range(x0, x1 + 1):
            k = (x - x0) % 4
            cv.line(x, y0 + h - 4, x, y0 + h - 2, light if k in (1, 2) else (base if k == 0 else dark))
    else:
        # トタンの波板：6 ドットごとに明るい山と暗い谷
        for x in range(x0, x1 + 1):
            k = (x - x0 - 1) % 6
            if k in (0, 1):
                cv.line(x, y0 + 5, x, y0 + h - 4, light)
            elif k == 3:
                cv.line(x, y0 + 5, x, y0 + h - 4, dark)
        # さびのかたまり（右下寄り）
        for (sx, sy) in ((x1 - 9, y0 + h - 9), (x0 + 14, y0 + 12)):
            cv.rect(sx, sy, sx + 2, sy + 1, dark)
        cv.rect(x0, y0 + h - 3, x1, y0 + h - 2, dark)  # 軒先の影（2 行）
    cv.line(x0, y0 + h - 1, x1, y0 + h - 1, OUT)


def draw_wall(cv, kind, x0, x1, y0=ROOF_H, h=WALL_H):
    base, seam, light = WALLS[kind]
    y1 = y0 + h - 1
    cv.rect(x0, y0, x1, y1, base)
    if kind == "wood":
        for x in range(x0 + 4, x1, 6):  # 縦の板張り
            cv.line(x, y0, x, y1, seam)
    elif kind == "mortar":
        for (sx, sy) in ((x0 + 6, y0 + 20), (x1 - 12, y0 + 30)):  # 小さなひび
            cv.dots([(sx, sy), (sx + 1, sy + 1), (sx + 1, sy + 2), (sx + 2, sy + 3)], seam)
    # 軒の下の影（3 行のかたまり）
    cv.rect(x0, y0, x1, y0 + 2, "night3")
    # 基礎（コンクリート）
    cv.rect(x0, y1 - 4, x1, y1 - 3, "stone3")  # 基礎の上面（光が当たる、2 行）
    cv.rect(x0, y1 - 2, x1, y1, "stone2")


def frame_box(cv, x0, y0, x1, y1, fill, frame="brown2"):
    """窓や戸の枠：外側 1 ドットの輪郭＋ 2 ドットの木枠（左上が明るい）。中を fill で塗る。"""
    cv.rect(x0, y0, x1, y1, OUT)
    cv.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, frame)
    cv.rect(x0 + 3, y0 + 3, x1 - 3, y1 - 3, fill)


def lattice_door(cv, x0, y0, x1, y1, glass="night3", bar="brown1", lit=False):
    """格子戸（引き戸 2 枚）。"""
    frame_box(cv, x0, y0, x1, y1, glass)
    mid = (x0 + x1) // 2
    cv.line(mid, y0 + 1, mid, y1 - 1, OUT)
    # 格子：それぞれの戸のガラスの中に、両端に 2 ドット以上のすき間を残して 3 ドットおき
    for a, b in ((x0 + 3, mid - 1), (mid + 1, x1 - 3)):
        x = a + 2
        while x <= b - 2:
            cv.line(x, y0 + 3, x, y1 - 3, bar)
            x += 3
    for y in range(y0 + 10, y1 - 3, 9):
        cv.line(x0 + 3, y, x1 - 3, y, bar)
    cv.rect(x0 + 3, y1 - 8, x1 - 3, y1 - 3, "brown1")  # 腰板
    cv.line(mid, y1 - 8, mid, y1 - 3, OUT)
    if lit:  # 奥の明かりが格子ごしにもれる（左上に寄せたかたまり）
        for y in range(y0 + 3, y0 + 10):
            for x in range(x0 + 3, mid - 1):
                if cv.px[x, y] == P(glass):
                    cv.dot(x, y, "warm3")


def shutter(cv, x0, y0, x1, y1, base="stone5", ridge="stone6", groove="stone4"):
    """シャッター：上にシャッターボックス、下に 3 ドットごとの波（明るい山 1 本、それ以外は同じ色）。"""
    cv.rect(x0, y0, x1, y1, OUT)
    cv.rect(x0 + 1, y0 + 1, x1 - 1, y0 + 5, groove)  # ボックス
    cv.line(x0, y0 + 6, x1, y0 + 6, OUT)
    cv.rect(x0 + 1, y0 + 7, x1 - 1, y1 - 1, base)
    for y in range(y0 + 9, y1 - 3, 3):  # 輪郭の隣に 1 行だけの色を作らない
        cv.line(x0 + 1, y, x1 - 1, y, ridge)
    cv.rect(x0 + 1, y1 - 2, x1 - 1, y1 - 1, groove)  # 下の座板
    # 取っ手と鍵穴
    mx = (x0 + x1) // 2
    cv.rect(mx - 2, y1 - 2, mx + 1, y1 - 1, "stone2")


def hanging_sign(cv, x0, y0, w, h, board="brown2", text="stone7", kind="dash"):
    """看板（板）。文字は読めない大きさなので、太い短い線で「文字らしさ」だけ出す。"""
    cv.rect(x0, y0, x0 + w - 1, y0 + h - 1, OUT)
    cv.rect(x0 + 1, y0 + 1, x0 + w - 2, y0 + h - 2, board)
    if kind == "dash":
        x = x0 + 3
        while x + 3 < x0 + w - 3:
            cv.rect(x, y0 + 3, x + 2, y0 + h - 4, text)
            x += 5


def outline_box(cv, x0, y0, x1, y1):
    cv.d.rectangle([x0, y0, x1, y1], outline=P(OUT))


# ================================================================ 建物

def finish(cv):
    """建物のまわりに 1 ドットの輪郭。建物を横に並べるときは 1 ドット重ねる（輪郭が 2 本にならない）。"""
    outline_box(cv, 0, 0, cv.w - 1, cv.h - 1)
    return cv.img


def glass_door(cv, x0, y0, x1, y1):
    """木の枠のガラスの引き戸 2 枚。ガラスは 2 列 x 3 段、下に腰板、合わせ目は紺の線。"""
    frame_box(cv, x0, y0, x1, y1, "night3")
    mid = (x0 + x1) // 2
    gy0, gy1 = y0 + 3, y1 - 11          # ガラスの範囲
    cv.rect(x0 + 3, y1 - 10, x1 - 3, y1 - 9, "brown2")   # 腰板の上の桟（2 行）
    cv.rect(x0 + 3, y1 - 8, x1 - 3, y1 - 3, "brown1")    # 腰板
    h = gy1 - gy0 + 1
    bars = [gy0 + h // 3, gy0 + (2 * h) // 3]
    for a, b in ((x0 + 3, mid - 1), (mid + 1, x1 - 3)):
        cv.line((a + b) // 2, gy0, (a + b) // 2, gy1, "brown2")
        for y in bars:
            cv.line(a, y, b, y, "brown2")
        cv.dots([(a, gy0), (a + 1, gy0), (a, gy0 + 1)], "night5")   # 月明かりの映り込み（左上）
    cv.line(mid, y0 + 1, mid, y1 - 1, OUT)


def lamp_window(cv, x0, y0, x1, y1):
    """ショーウィンドウ：棚に消えたランプ 3 つと、かすかに残り火のついたランプ 1 つ（物語のランタンの仲間）。"""
    frame_box(cv, x0, y0, x1, y1, "night3")
    cv.rect(x0 + 3, y1 - 9, x1 - 3, y1 - 8, "brown1")   # 棚板（2 行）
    unlit = [  # つやは左上
        "..O..",
        ".OOO.",
        "OSssO",
        "OsssO",
        ".OOO.",
    ]
    ly = y1 - 14
    for x in (x0 + 3, x0 + 10, x0 + 17):
        cv.stamp(unlit, {"O": "night1", "s": "stone3", "S": "stone4"}, x, ly)
    cv.stamp(unlit, {"O": "night1", "s": "warm1", "S": "warm2"}, x0 + 24, ly)
    cv.dots([(x0 + 4, y0 + 3), (x0 + 5, y0 + 3), (x0 + 4, y0 + 4)], "night5")   # ガラスに映る月明かり


LAMP_SHOP_GLYPHS = [  # 看板の文字：漢字・かなっぽい 3x3 の形（読めない大きさ。ユーザーの言葉「このままでいい」、2026-12-12）
    ["xxx", "x.x", "xxx"], ["x.x", "xxx", "..x"], [".x.", "xxx", "x.x"], ["xxx", ".x.", "xxx"],
    ["x..", "xxx", "x.x"], ["xx.", ".xx", "x.x"],
]


def building_lamp_shop():
    """ランプ屋（閉店後）。木造・いぶし瓦。80x80。案 A2（ユーザーが選んだ案、2026-12-12）。
    暗い木の看板に金色の文字（物語では「闇を嘆くより　灯をひとつ」。6 字＋5 字のかたまり）、その下に小さな瓦の庇、
    ショーウィンドウに古いランプ、木の枠のガラスの引き戸（腰板つき）、戸の横にランタンを掛ける腕木。
    庇のぶん、戸の上端は 44 → 46（戸の高さ 31 → 29）。資料：Logs/redraw_work/research/lamp_shop_building.md"""
    W = 80
    cv = Canvas(W, ROOF_H + WALL_H)
    draw_roof(cv, "kawara", 0, W - 1)
    draw_wall(cv, "wood", 0, W - 1)
    # 暗い木の看板に金色の文字
    cv.rect(6, 33, 73, 39, OUT)
    cv.rect(7, 34, 72, 38, "brown0")
    cv.line(7, 34, 72, 34, "brown1")            # 板の上の縁に月明かり
    x = 12
    for i in range(11):
        cv.stamp(LAMP_SHOP_GLYPHS[(i * 5 + 2) % len(LAMP_SHOP_GLYPHS)], {"x": "warm3"}, x, 35)
        x += 5 + (3 if i == 5 else 0)
    # 小さな瓦の庇（看板の下）：4 ドットごとに「明・基本・基本・暗」
    for xx in range(0, W):
        k = xx % 4
        cv.line(xx, 40, xx, 41, "stone4" if k == 0 else ("stone2" if k == 3 else "stone3"))
        cv.line(xx, 42, xx, 43, "stone4" if k in (1, 2) else ("stone3" if k == 0 else "stone2"))
    cv.line(0, 44, W - 1, 44, OUT)
    cv.rect(0, 45, W - 1, 47, "night3")          # 庇の下の影（3 行）
    lamp_window(cv, 4, 47, 37, 70)
    glass_door(cv, 44, 46, 71, 74)
    # ランタン掛けの腕木（戸の右）
    cv.rect(73, 46, 78, 47, "brown0")
    cv.dot(77, 48, "stone5")
    cv.dot(77, 49, "stone5")
    return finish(cv)


def tobacco_window(cv):
    """右の小窓を、たばこの窓口に（前の小窓 63-76 x 50-64 とほぼ同じ所。明かりもここ）。"""
    # 赤い「たばこ」の板（白い 3 文字）
    cv.rect(61, 43, 78, 48, OUT)
    cv.rect(62, 44, 77, 47, "red1")
    for x in (64, 69, 74):
        cv.rect(x, 45, x + 2, 46, "stone7")
    # アルミの枠のガラス窓（中は明るい）
    frame_box(cv, 62, 50, 77, 66, "warm4", frame="stone6")
    cv.rect(65, 53, 67, 54, "warm5")                    # 左上のつや
    cv.line(69, 53, 69, 63, "stone6")                   # 引き違いの合わせ目
    cv.line(65, 59, 74, 59, "stone5")                   # 棚板
    for x, c in ((66, "red1"), (71, "moon1")):          # たばこの箱
        cv.rect(x, 57, x + 1, 58, c)
    for x, c in ((65, "stone7"), (72, "red1")):
        cv.rect(x, 62, x + 1, 63, c)
    # 窓の下の台（小銭を置く所）
    cv.rect(61, 67, 78, 68, "stone5")
    cv.line(61, 69, 78, 69, OUT)


def building_grandma_shop():
    """おばあさんの店（小さな商店）。トタン屋根、しま模様の日よけ、半分下ろしたシャッター、奥の明かり。80x80。
    案 G1（ユーザーが選んだ案、2026-12-12）：右の小窓を「たばこ」の窓口に。夜中（午前 3 時 12 分）なのでシャッターは半分のまま。
    資料：Logs/redraw_work/research/grandma_shop.md"""
    W = 80
    cv = Canvas(W, ROOF_H + WALL_H)
    draw_roof(cv, "tin", 0, W - 1)
    draw_wall(cv, "mortar", 0, W - 1)
    # 看板（横長、文字らしい線）
    hanging_sign(cv, 6, 34, 52, 9, board="moon2", text="red1")
    # 日よけ（しま模様：赤と白を 4 ドットずつ。下のふちは波形）
    y0, y1 = 44, 50
    cv.rect(2, y0, 59, y1, OUT)
    for x in range(3, 59):
        c = "red1" if ((x - 3) // 4) % 2 == 0 else "stone7"
        cv.line(x, y0 + 1, x, y1 - 1, c)
    cv.rect(3, y0 + 1, 58, y0 + 2, "red2")  # 上の面（光が当たる、2 行）
    for x in range(3, 59):
        if ((x - 3) // 4) % 2 == 0:
            cv.dot(x, y1, "red0")
        if (x - 3) % 4 == 1:
            cv.dot(x, y1 + 1, OUT)
    # 半分下ろしたシャッター（下に奥の明かりがもれる）
    shutter(cv, 4, 52, 57, 66)
    cv.rect(4, 67, 57, 74, OUT)
    cv.rect(5, 67, 56, 74, "warm3")
    cv.rect(5, 67, 56, 68, "warm2")  # シャッターの下の影
    # 店先の商品棚（明かりの中のシルエット）
    for x in (9, 21, 33, 45):
        cv.rect(x, 71, x + 6, 74, "warm1")
        cv.rect(x, 71, x + 6, 71, "warm2")
    # 右の「たばこ」の窓口（起きている人がいる）
    tobacco_window(cv)
    # 植木鉢（店先）
    cv.stamp([".gg.", "gGgg", "OrrO", ".rr."], {"g": "green1", "G": "green2", "O": OUT, "r": "brown1"}, 62, 72)
    return finish(cv)


def building_shutter_shop(variant):
    """シャッターの閉まった店。variant 0：灰色のシャッター＋青い看板、1：さびたシャッター＋赤い看板。64x80。"""
    W = 64
    cv = Canvas(W, ROOF_H + WALL_H)
    draw_roof(cv, "kawara" if variant == 0 else "tin", 0, W - 1)
    draw_wall(cv, "plaster" if variant == 0 else "mortar", 0, W - 1)
    if variant == 0:
        hanging_sign(cv, 4, 34, 56, 9, board="night5", text="moon2")
        shutter(cv, 4, 45, 59, 74)
    else:
        hanging_sign(cv, 4, 34, 56, 9, board="red0", text="warm4")
        shutter(cv, 4, 45, 59, 74, base="stone4", ridge="stone5", groove="stone3")
        # さびのかたまり（右下）
        for (sx, sy) in ((48, 66), (50, 64), (12, 70)):
            cv.rect(sx, sy, sx + 2, sy + 1, "brown1")
        # 貼り紙
        cv.rect(20, 57, 27, 66, OUT)  # シャッターの山の行にそろえる（すき間に 1 行だけの帯を作らない）
        cv.rect(21, 58, 26, 65, "stone7")
        cv.line(22, 60, 25, 60, "stone5")
        cv.line(22, 62, 24, 62, "stone5")
    return finish(cv)


def building_house():
    """二階建ての家（商店街の裏）。二階の一部屋だけ明かり。64x112。"""
    W, H = 64, ROOF_H + 80
    cv = Canvas(W, H)
    draw_roof(cv, "kawara", 0, W - 1)
    draw_wall(cv, "plaster", 0, W - 1, h=80)
    # 一階と二階の境目（小さなひさし）
    cv.rect(0, 70, W - 1, 72, "stone3")
    cv.line(0, 70, W - 1, 70, "stone4")
    cv.line(0, 73, W - 1, 73, OUT)
    cv.rect(0, 74, W - 1, 75, "night3")
    # 二階の窓：左は暗い（カーテン）、右は明かり
    frame_box(cv, 6, 42, 25, 62, "night3", frame="stone6")
    cv.rect(9, 45, 14, 59, "night4")  # カーテン
    frame_box(cv, 38, 42, 57, 62, "warm4", frame="stone6")
    cv.rect(41, 45, 44, 48, "warm5")
    cv.line(47, 43, 47, 61, "stone6")
    # 一階：玄関と小窓
    lattice_door(cv, 34, 80, 57, 106, glass="night3", bar="stone4")
    frame_box(cv, 6, 82, 23, 96, "night3", frame="stone6")
    cv.line(14, 83, 14, 95, "stone6")
    # 表札・郵便受け
    cv.rect(27, 86, 30, 91, OUT)
    cv.rect(28, 87, 29, 90, "brown2")
    return finish(cv)


def bus_shelter():
    """バス停の待合所 48x48。案 S1（ユーザーが選んだ案、2026-12-12）：灰色の波板の屋根、前のふちは木の板、
    奥の壁はこげ茶の板張り、木の柱 2 本、ベンチ、時刻表。資料：Logs/redraw_work/research/bus_shelter.md"""
    cv = Canvas(48, 48)
    # 屋根（灰色の波板）：4 ドットごとに明るい山と暗い谷
    light, base, dark = "stone5", "stone4", "stone3"
    cv.rect(0, 2, 47, 9, base)
    for x in range(48):
        k = x % 4
        if k == 0:
            cv.line(x, 2, x, 9, light)
        elif k == 3:
            cv.line(x, 2, x, 9, dark)
    cv.rect(0, 10, 47, 11, "brown1")                     # 前のふちの板
    cv.line(0, 10, 47, 10, "brown2")
    # 奥の壁（こげ茶の板張り。板の継ぎ目は左の縁が明るい）
    cv.rect(5, 12, 42, 32, "brown0")
    for x in range(9, 41, 6):
        cv.line(x, 12, x, 32, "brown1")
    cv.rect(5, 12, 42, 14, "night2")                     # ひさしの下の影（3 行）
    # 柱（2 ドット。左の列が明るい）
    for x in (3, 43):
        cv.rect(x, 12, x, 45, "brown2")
        cv.rect(x + 1, 12, x + 1, 45, "brown1")
    # 時刻表
    cv.rect(30, 15, 38, 25, OUT)
    cv.rect(31, 16, 37, 24, "stone7")
    for y in (18, 20, 22):
        cv.line(32, y, 36, y, "stone5")
    # ベンチ：座面の上（明るい 3 行）＋正面（暗い 2 行）
    cv.rect(8, 31, 39, 33, "brown2")
    cv.rect(8, 34, 39, 35, "brown0")
    for x in (10, 36):
        cv.rect(x, 36, x + 1, 43, "stone3")
    cv.outline_silhouette()
    return cv.img


# ================================================================ 小物（ピクセルマップ）

BUS_SIGN = [  # バス停の標識（丸い板＋ポール＋重りの台）。案 Q1（ユーザーが選んだ案、2026-12-12）：白い丸い板に青い横の帯（昔の標識）
    "....OOOOOOO.....",
    "...OwwwwwwwO....",
    "..OwwwwwwwwMO...",
    "..ObbbbbbbbBO...",
    "..OkkkkkkkkKO...",
    "..OwwwrrwwwMO...",
    "...OwwwwwwMO....",
    "....OOOOOOO.....",
    "......OsO.......",
    "......OsO.......",
    ".....OOsOO......",
    ".....OwwwO......",
    ".....OwYwO......",
    ".....OwwwO......",
    ".....OwYwO......",
    ".....OwwwO......",
    ".....OOsOO......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "......OsO.......",
    "....OOOsOOO.....",
    "....OcccccO.....",
    "....OcccCCO.....",
    "....OOOOOOO.....",
]
BUS_SIGN_KEY = {"O": "night1", "M": "stone6", "r": "red1", "s": "stone5", "w": "stone7",
                "Y": "stone5", "c": "stone4", "C": "stone3",
                "b": "moon0", "B": "night5", "k": "night5", "K": "night4"}  # 青い帯：上の行が明るい

MAILBOX = [  # 丸ポスト（郵便差出箱 1 号丸型）12x22。案 R2（ユーザーが選んだ案、2026-12-11）
    # 笠（ひさし）・投入口・取り出し口の戸（輪郭を付けず暗い赤の継ぎ目だけ。輪郭を付けると口に見えた）・足元のつば・コンクリートの台。
    # 光は左上：左の列が明るく、右 2 列が影。資料：Logs/redraw_work/research/mailbox.md
    "...OOOOOO...",
    "..OccccccO..",
    ".OccccccccO.",
    ".OOOOOOOOOO.",
    "..OLrrrddO..",
    "..OLccccdO..",
    "..OLckkcdO..",
    "..OLrrrddO..",
    "..OLrrrddO..",
    "..OLrrrddO..",
    "..OLrrrddO..",
    "..OLrrrddO..",
    "..OLdddddO..",
    "..OLdrrddO..",
    "..OLdrrddO..",
    "..OLdddddO..",
    "..OLrrrddO..",
    ".OOOOOOOOOO.",
    ".OLrrrrrddO.",
    "OOOOOOOOOOOO",
    "OsssssssssSO",
    "OOOOOOOOOOOO",
]
MAILBOX_KEY = {"O": "night1", "c": "red2", "L": "red2", "r": "red1", "d": "red0", "k": "stone1",
               "s": "stone4", "S": "stone3"}


BENCH = [  # 木のベンチ（3/4 ビュー：座面の上 2 枚の板＋正面）
    "................................",
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
    "OhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhO",
    "OhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhO",
    "OwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwO",
    "OhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhO",
    "OhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhO",
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
    "OddddddddddddddddddddddddddddddO",
    "OddddddddddddddddddddddddddddddO",
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
    "..OmmO..................OmmO....",
    "..OmmO..................OmmO....",
    "..OOOO..................OOOO....",
]
BENCH_KEY = {"O": "night1", "h": "brown2", "w": "brown1", "d": "brown0", "m": "stone5", "M": "stone3"}

POLE_KEY = {"O": "night1", "L": "stone6", "M": "stone5", "D": "stone4", "A": "stone4", "w": "stone7",
            "t": "stone6", "T": "stone5", "u": "stone4", "U": "stone3",
            "g": "green2", "G": "green1", "Y": "warm4", "y": "warm3", "k": "night2"}


def power_pole():
    """電柱 22x96。案 P1（ユーザーが選んだ案、2026-12-11）：コンクリートの柱 4 ドット（上の 40 行は 3 ドット）、
    長い腕木の上に立つ白いがいし、右下に短い腕木、左に吊った変圧器、足場のボルト（左右交互）、緑の広告の板、
    黒と黄の縦じま（大人のひざから肩の高さ）。資料：Logs/redraw_work/research/power_pole.md"""
    W, H = 22, 96
    c = {}

    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            c[(x, y)] = ch

    def pole_cols(y):
        return (10, 11, 12) if y < 40 else (9, 10, 11, 12)

    # 柱（左の列が明るく、右の列が影）
    for y in range(1, H - 1):
        cols = pole_cols(y)
        for i, x in enumerate(cols):
            put(x, y, "L" if i == 0 else ("D" if i == len(cols) - 1 and len(cols) > 2 else "M"))
        put(cols[0] - 1, y, "O")
        put(cols[-1] + 1, y, "O")
    top = pole_cols(0)
    for x in range(top[0] - 1, top[-1] + 2):
        put(x, 0, "O")
    for x in range(pole_cols(H - 1)[0] - 1, pole_cols(H - 1)[-1] + 2):
        put(x, H - 1, "O")
    # 長い腕木（金属の棒）と、その上に立つがいし
    for x in range(0, W):
        put(x, 5, "O")
        put(x, 7, "O")
        put(x, 6, "A")
    put(0, 6, "O")
    put(W - 1, 6, "O")
    for x0 in (1, 6, 14, 19):          # 白い小さながいし（幅 2・高さ 1）
        put(x0, 4, "w")
        put(x0 + 1, 4, "w")
        put(x0, 3, "O")
        put(x0 + 1, 3, "O")
        put(x0 - 1, 4, "O")
        put(x0 + 2, 4, "O")
    # 右の短い腕木（少し下）
    for x in range(pole_cols(12)[-1] + 1, 20):
        put(x, 12, "O")
        put(x, 14, "O")
        put(x, 13, "A")
    put(20, 13, "O")
    put(17, 11, "w")
    put(18, 11, "w")
    put(17, 10, "O")
    put(18, 10, "O")
    put(16, 11, "O")
    put(19, 11, "O")
    # 変圧器（左に吊るし、帯で柱に留める）
    tx0, tx1, ty0, ty1 = 3, 8, 19, 30
    for y in range(ty0, ty1 + 1):
        for x in range(tx0, tx1 + 1):
            edge = y in (ty0, ty1) or x in (tx0, tx1)
            put(x, y, "O" if edge else ("t" if y == ty0 + 1 else ("T" if x == tx0 + 1 else ("U" if x == tx1 - 1 else "u"))))
    for y in (ty0 - 2, ty0 - 1):   # ふたの上のがいし
        put(4, y, "w" if y == ty0 - 1 else "O")
        put(7, y, "w" if y == ty0 - 1 else "O")
    for y in (22, 27):             # 留め金
        for x in range(tx1 + 1, pole_cols(y)[0] - 1):
            put(x, y, "O")
    # 足場のボルト（左右交互）
    for i, y in enumerate(range(34, 62, 4)):
        cols = pole_cols(y)
        if i % 2 == 0:
            put(cols[0] - 2, y, "O")
        else:
            put(cols[-1] + 2, y, "O")
    # 柱の前の広告の板（緑、白い文字のかたまり）
    px0, px1, py0, py1 = 8, 13, 64, 79
    for y in range(py0, py1 + 1):
        for x in range(px0, px1 + 1):
            edge = y in (py0, py1) or x in (px0, px1)
            put(x, y, "O" if edge else ("g" if x == px0 + 1 else "G"))
    for y in range(py0 + 2, py1 - 1, 3):
        put(10, y, "w")
        put(11, y, "w")
    # 黒と黄の縦じま（大人のひざから肩の高さ）
    for y in range(82, 93):
        cols = pole_cols(y)
        for i, x in enumerate(cols):
            put(x, y, ("Y" if i == 0 else "y") if i % 2 == 0 else "k")
    rows = ["".join(c.get((x, y), ".") for x in range(W)) for y in range(H)]
    return from_map(rows, POLE_KEY)


CURVE_MIRROR_KEY = {
    "O": "night1",
    "i": "warm3", "g": "warm2", "G": "warm1",   # 縁：明・中・暗。柱は g
    "s": "night3", "b": "stone2", "a": "warm1", "L": "warm5",  # 映った空・家並み・照らされた壁・街灯
    "d": "stone4", "l": "stone7",                # 道・白い線
    "W": "stone7", "r": "red1", "F": "stone4",   # 注意の板・赤い印・足元
}
# 鏡に映る 3 つの帯：列 x ごとに（家並みの始まる行, 白い線の行）。上は空、線の下は道。
# 凸面鏡なので、家並みの上は真ん中で上へふくらみ、白い線は真ん中で下へたわむ（2 ドットずつの段）。
MIRROR_BANDS = {x: (8, 9) for x in (0, 1, 2, 3, 12, 13, 14, 15)}
MIRROR_BANDS.update({x: (7, 10) for x in (4, 5, 10, 11)})
MIRROR_BANDS.update({x: (6, 11) for x in (6, 7, 8, 9)})


def curve_mirror():
    """カーブミラー 16x48。案 M1（ユーザーが選んだ案、2026-12-11）：丸い鏡にオレンジの縁（上はフードで 1 ドット厚い。
    左上が明るく右下が暗い）、鏡には夜空・家並み（街灯 1 つ）・道と白い線。柱は 2 ドット（輪郭を入れて 4 ドット）で
    下まで同じ太さ、白い縦長の注意の板に赤い印 3 つ（縦書きの「注意」の代わり）。資料：Logs/redraw_work/research/mirror.md"""
    W, H = 16, 48
    c = {}
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d >= 8.0:
                continue
            if d >= 7.0:
                c[(x, y)] = "O"
                continue
            hood = d >= 5.0 and y <= 4          # 上の縁は 1 ドット厚い（フード）
            if d >= 6.0 or hood:
                s = (x - cx) + (y - cy)
                c[(x, y)] = "i" if s < -5 else ("G" if s > 4 else "g")
                continue
            roof, line = MIRROR_BANDS[x]
            c[(x, y)] = "s" if y < roof else ("b" if y < line else ("l" if y == line else "d"))
    # 左に映った街灯：暖かい点と、その下の照らされた壁
    c[(4, 7)] = "L"
    for p in ((3, 8), (4, 8), (5, 8)):
        c[p] = "a"
    px, plate = (7, 8), (6, 9)
    # 柱（1 色、下まで同じ太さ）
    for y in range(16, 46):
        for x in px:
            c[(x, y)] = "g"
        c[(px[0] - 1, y)] = "O"
        c[(px[-1] + 1, y)] = "O"
    # 注意の板：白い縦長、赤い印 3 つ（2 行ずつ、2 行あける。輪郭と印のあいだに白を 2 行残す）
    x0, x1 = plate
    for y in range(19, 35):
        for x in range(x0 - 1, x1 + 2):
            edge = y in (19, 34) or x in (x0 - 1, x1 + 1)
            c[(x, y)] = "O" if edge else "W"
    for y0 in (22, 26, 30):
        for y in (y0, y0 + 1):
            for x in px:
                c[(x, y)] = "r"
    # 足元
    for x in range(px[0] - 1, px[-1] + 2):
        c[(x, 46)] = "F"
    c[(px[0] - 2, 46)] = "O"
    c[(px[-1] + 2, 46)] = "O"
    for x in range(px[0] - 1, px[-1] + 2):
        c[(x, 47)] = "O"
    rows = ["".join(c.get((x, y), ".") for x in range(W)) for y in range(H)]
    return from_map(rows, CURVE_MIRROR_KEY)


TRASH_BIN = [  # 金網のごみかご（公園型）に白い袋。16x16。案 T1（ユーザーが選んだ案、2026-12-11）
    # 丸くて上が広い。口は 3/4 ビュー（奥の縁・暗い口・袋を縁にかぶせた手前）。網はひし形（穴 5 ドット）で、
    # 袋より暗い色にして網が見えるように。下に 2 行の輪。資料：Logs/redraw_work/research/trash_bin.md
    "....OOOOOOOO....",
    "...OWWWWWWWwO...",
    "..OWKKKKKKKKvO..",
    "..OWWKKKKKKwvO..",
    "..OWWWWWWWwwvO..",
    "..OWwWWWwWwvvO..",
    "..OwwwwvmvvvvO..",
    "..OMwwwMvmvvvO..",
    "..OwMwMvvvmvmO..",
    "..OwwMwvvvvmvO..",
    "...OMwMvvvmvO...",
    "...OwwwMvmvvO...",
    "...OwwwvmvvvO...",
    "...OMMMMMMmmO...",
    "...OMMMMMMmmO...",
    "...OOOOOOOOOO...",
]
TRASH_BIN_KEY = {"O": "night1", "W": "stone7", "w": "stone6", "v": "stone5",  # 白い袋：明・中・影
                 "M": "stone4", "m": "stone3", "K": "night2"}                 # 金網：明・影／口の中

POT_PLANT = [  # 植木鉢（ゼラニウム）16x18。案 P1（ユーザーが選んだ案、2026-12-11）
    # 花の玉は葉の上に茎で立つ（高さ違いの 2 つ）。素焼きの鉢（縁は胴より 1 ドット広い）と受け皿。
    # 資料：Logs/redraw_work/research/pot_plant.md
    ".......OOO......",
    "......ORRrO.....",
    "..OOO.ORrrO.....",
    ".ORRrO.OgO......",
    ".ORrrO.OgO......",
    "..OgO..OgO......",
    "..OOgOOOgOOO....",
    ".OGGGGggggggdO..",
    ".OGGgggGggggdO..",
    ".OGgggggggdddO..",
    "..OggdggddddO...",
    "...OTTTTTTtO....",
    "....OTTTttO.....",
    "....OTTTttO.....",
    "....OTTtttO.....",
    "...OOOOOOOOO....",
    "...OTttttttO....",
    "....OOOOOOO.....",
]
POT_PLANT_KEY = {"O": "night1", "G": "green2", "g": "green1", "d": "green0",  # 葉
                 "R": "red2", "r": "red1",                                # 花の玉
                 "T": "warm2", "t": "warm1"}                              # 素焼き：明・影

BEER_CRATES = [  # ビールケース（大びん用）25x18。案 N3（ユーザーが選んだ案、2026-12-11）：地面に 2 箱、上に 1 箱（真ん中）
    # ゲームのほかの絵と同じく上から斜めに見て、上の面（びんの王冠が並ぶ）を主に見せる。
    # 正面は上の窓からのぞくびんと、ロゴの赤い文字のかたまり 1 列。資料：Logs/redraw_work/research/beer_crates.md
    "......OOOOOOOOOOOOO......",
    "......OccccccccccyO......",
    "......OcRkRkRkRkReO......",
    "......OckkkkkkkkkeO......",
    "......OcRkRkRkRkReO......",
    "......OccccccccccyO......",
    "OOOOOOOyhkhkyhkhkeOOOOOOO",
    "OcccccOyhkhkyhkhkeOccccyO",
    "OcRkRkOyyyyyyyyyyeOkRkReO",
    "OckkkkOyrryrryrryeOkkkkeO",
    "OcRkRkOeeeeeeeeeeUOkRkReO",
    "OcccccOOOOOOOOOOOOOccccyO",
    "OyhkhkyhkhkeOyhkhkyhkhkeO",
    "OyhkhkyhkhkeOyhkhkyhkhkeO",
    "OyyyyyyyyyyeOyyyyyyyyyyeO",
    "OyrryrryrryeOyrryrryrryeO",
    "OeeeeeeeeeeUOeeeeeeeeeeUO",
    "OOOOOOOOOOOOOOOOOOOOOOOOO",
]
BEER_CRATES_KEY = {"O": "night1", "c": "warm5", "y": "warm4", "e": "warm3", "U": "warm2",  # 黄色のケース：縁・胴・影
                   "r": "red1", "R": "red2",                                          # ロゴの文字／王冠
                   "k": "brown0", "h": "brown2"}                                      # びん（暗いガラス）／つや

AC_UNIT_TEMP = [  # 室外機の仮の絵（第 1 章の "AC Unit (仮)"）。ビールケースを N3 に替える前の、積んだケースの絵をそのまま残したもの
    "OOOOOOOOOOOOOO..",
    "OyyyyyyyyyyyyO..",
    "OYOYOYOYOYOYdO..",
    "OYYYYYYYYYYYdO..",
    "OOOOOOOOOOOOOO..",
    "OyyyyyyyyyyyyO..",
    "OYOYOYOYOYOYdO..",
    "OYYYYYYYYYYYdO..",
    "OOOOOOOOOOOOOO..",
]
AC_UNIT_TEMP_KEY = {"O": "night1", "y": "warm4", "Y": "warm3", "d": "warm2"}

SIGN_OVERHEAD_TEMP = [  # 第 2 章の試作の「頭の上の看板」の仮の絵。A 型看板を A1 に替える前の、黒板の看板の絵をそのまま残したもの
    "..OOOOOOOOOO....",
    "..ObbbbbbbbO....",
    "..ObwwbbbbbO....",
    "..ObbbwwwbbO....",
    "..ObwwwbbbbO....",
    "..ObbbbwwbbO....",
    "..ObbbbbbbbO....",
    "..OOOOOOOOOO....",
    "..OfO....OfO....",
    "..OfO....OfO....",
    "..OOO....OOO....",
]
SIGN_OVERHEAD_TEMP_KEY = {"O": "night1", "b": "green0", "w": "stone6", "f": "brown1"}

A_SIGN = [  # 立て看板（黒板の A 型看板）16x22。案 A1（ユーザーが選んだ案、2026-12-11）
    # 実物どおり高さ約 1 m（ルリの体 29 ドット＝約 1.4 m として約 21 ドット）。縦長の黒板、チョークの字は縦の列、
    # 板の下に脚。木の枠は左上が明るい。資料：Logs/redraw_work/research/a_sign.md
    "..OOOOOOOOOOOO..",
    "..OFFFFFFFFFFO..",
    "..OFbbbbbbbbfO..",
    "..OFbyyyyyybfO..",
    "..OFbbbbbbbbfO..",
    "..OFbbbbbbbbfO..",
    "..OFbbwwbwwbfO..",
    "..OFbbbbbbwbfO..",
    "..OFbbwbbbbbfO..",
    "..OFbbwbbwwbfO..",
    "..OFbbbbbbbbfO..",
    "..OFbbwwbbwbfO..",
    "..OFbbbbbbwbfO..",
    "..OFbbbbbbbbfO..",
    "..OFbbyyyybbfO..",
    "..OFbbbbbbbbfO..",
    "..OFfffffffffO..",
    "..OOOOOOOOOOOO..",
    "..OFfO....OFfO..",
    "..OFfO....OFfO..",
    "..OFfO....OFfO..",
    "..OOOO....OOOO..",
]
A_SIGN_KEY = {"O": "night1", "F": "brown2", "f": "brown1",  # 木の枠：明・影
              "b": "stone1",                              # 黒板
              "w": "stone6", "y": "warm4"}                # チョーク：白・黄

BICYCLE = [  # 止めてある自転車（ママチャリ・銀、横から。B1、ユーザーが選んだ案、2026-11-18）
    # 写真：Commons「Japanese CityCycle LadiesType.jpg」「Japanese CityCycle BasicType.jpg」。
    # 車輪 13 ドット（26 インチ）・軸間 21 ドット、低いまたぎのパイプ、前かご、後ろの荷台、チェーンケース、スタンドを下ろした形
    "......................OO..............",
    "...................OOOkkO.OOOOOOOO....",
    "..................OgggOOkOwwwwwwwwO...",
    "...................OOO.OkOwwgwgwgwO...",
    ".......................OkOwwgwgwgwO...",
    ".........OOOOOO........OkOwwgwgwgwO...",
    "........OrrrrrrO.......OkOwwgwgwgwO...",
    "..OOOOOOOOqqqqO.......OkkOwwgwgwgwO...",
    ".OkkkkkkkkkkOkO.......OkkOwwwwwwwwO...",
    ".OwOOOOOOOOOOkO.......OkkOOOOOOOOO....",
    "..O.OOkkkkkOOkkO.....OkwkOOkkkkkOO....",
    "...OkkwwwwwkkOkO.....OkOkkkwwwwwkkO...",
    "..OkkwOOOOOwkkkkOOOOOkwOkkwwOOOOwkkO..",
    "..OkwO.....OwkOkkkkkkwOOkwkO....OwkO..",
    ".OkwO....OOOOwOkkkwwwO.OwwOkO....OwkO.",
    ".OkwO...OkkkkkkkwwwOO..OwO.OkO...OwkO.",
    ".OkwO..OSOOOwwOkwwO....OwO..OSO..OwO..",
    ".OkwO...OSO.OwOOOO.....OwO...O...OwO..",
    "..OwO...OSO.OwO.OO.....OwO.......OwO..",
    "...OwO..OSSOwO.OhhO.....OwO.....OwO...",
    "....OwOOOOSwwO..OO.......OwOOOOOwwO...",
    ".....OwwwwSSO.............OwwwwwOO....",
    "......OOOOSO...............OOOOO......",
]
BICYCLE_KEY = {
    "O": "night1", "k": "stone6", "w": "stone5", "S": "stone4", "h": "stone3",  # 輪郭とタイヤ／車体・泥よけ／縁・影／スタンド／ペダル
    "g": "night2", "r": "brown1", "q": "brown0",  # グリップとかごの網目／サドル
}

EXTINGUISHER_BOX = [  # 消火器の箱（地面に置く赤い箱）8x16。案 E2（ユーザーが選んだ案、2026-12-11）
    # 屋根は箱と同じ幅、右の 2 列が暗い側面、白い 2x2 のかたまり 3 つ（縦書きの「消火器」の代わり）、下に 2 行の通気口。
    # 資料：Logs/redraw_work/research/extinguisher.md
    "OOOOOOOO",
    "ORRRRRRO",
    "OOOOOOOO",
    "OrwwrddO",
    "OrwwrddO",
    "OrrrrddO",
    "OrwwrddO",
    "OrwwrddO",
    "OrrrrddO",
    "OrwwrddO",
    "OrwwrddO",
    "OrrrrddO",
    "OrrrrddO",
    "OddddddO",
    "OddddddO",
    "OOOOOOOO",
]
EXTINGUISHER_BOX_KEY = {"O": "night1", "R": "red2", "r": "red1", "d": "red0", "w": "stone7"}


# ================================================================ 自動販売機・街灯
# 前は build.py の build_props で作っていた。描き直した絵はここで作り、同じ名前（Props/vending.png・lamp*.png）で書き出す。

VENDING = [  # 自動販売機 20x40。案 V2（ユーザーが選んだ案、2026-12-11。ルリと並べて実物の比率）
    # 上面＋正面の 3/4 ビュー。明るい見本の窓に 3 段の棚（2 ドットの商品、棚の下にボタンの列）、
    # 窓の下の右に硬貨・お札の口、下に広い取り出し口。光は左上：左の列が明るく、右の列が影。
    # 資料：Logs/redraw_work/research/vending.md
    "OOOOOOOOOOOOOOOOOOOO",
    "OccccccccccccccccccO",
    "OccccccccccccccccccO",
    "OOOOOOOOOOOOOOOOOOOO",
    "OwwwwwwwwwwwwwwwwwdO",
    "OwwhhhhhwwwwwwwwwwdO",
    "OwwwwwwwwwwwwwwwwwdO",
    "OLOOOOOOOOOOOOOOOOdO",
    "OLOggggggggggggggOdO",
    "OLOaagbbgeegffgmmOdO",
    "OLOaagbbgeegffgmmOdO",
    "OLOaagbbgeegffgmmOdO",
    "OLOyssyssyssyssysOdO",
    "OLOmmgaagffgbbgeeOdO",
    "OLOmmgaagffgbbgeeOdO",
    "OLOmmgaagffgbbgeeOdO",
    "OLOyssyssyssyssysOdO",
    "OLOeegffgaagmmgbbOdO",
    "OLOeegffgaagmmgbbOdO",
    "OLOeegffgaagmmgbbOdO",
    "OLOyssyssyssyssysOdO",
    "OLOggggggggggggggOdO",
    "OLOOOOOOOOOOOOOOOOdO",
    "OLRRRRRRRRRRRRRRRRdO",
    "OLRRRRRRRRRRRRRRRRdO",
    "OLRRRRRRRRRROOOOORdO",
    "OLRRRRRRRRRROpppORdO",
    "OLRRRRRRRRRROkkpORdO",
    "OLRRRRRRRRRROpppORdO",
    "OLRRRRRRRRRROpppORdO",
    "OLRRRRRRRRRROpppORdO",
    "OLRRRRRRRRRROOOOORdO",
    "OLRRRRRRRRRRRRRRRRdO",
    "OLROOOOOOOOOOOOORRdO",
    "OLROPPPPPPPPPPPORRdO",
    "OLROKKKKKKKKKKKORRdO",
    "OLROKKKKKKKKKKKORRdO",
    "OLROOOOOOOOOOOOORRdO",
    "OLRRRRRRRRRRRRRRRRdO",
    "OOOOOOOOOOOOOOOOOOOO",
]
VENDING_KEY = {
    "O": "night1", "c": "red2", "L": "red2", "R": "red1", "d": "red0",
    "w": "stone7", "h": "red1",                       # 上の看板・ロゴ
    "g": "moon3", "s": "stone3", "y": "warm5",        # 明るい見本の窓・棚の前・光るボタン
    "a": "red2", "b": "warm4", "e": "green2", "f": "stone6", "m": "moon1",  # 商品
    "p": "stone5", "k": "stone1", "P": "stone3", "K": "stone1",             # 硬貨の口・取り出し口
}

LAMP_STATE = {  # 光る所の (明, 中, 暗)。dim は明滅でふっと暗くなったとき、off は消えたとき
    "on": ("warm6", "warm5", "warm4"),
    "dim": ("warm4", "warm3", "warm2"),
    "off": ("stone5", "stone4", "stone3"),
}

LAMP_HOUSE_TOP = [  # 家の前の防犯灯（案 L1）：細い柱、短い腕、右へ突き出た蛍光灯の箱（灯りは柱より右に出る）
    "................",
    "................",
    "...OO...........",
    "...OPOOOOOOOOOO.",
    "...OPpOOhhhhhhhO",
    "...OPppphhhhhhhO",
    "...OPpOOGTTTTTtO",   # 箱の下の蛍光灯
    "...OPpO.OOOOOOO.",
]
LAMP_STREET_TOP = [  # 商店街の街灯（案 L2）：左右に腕、腕の先に白い玉を 1 つずつ吊るす（柱は真ん中）
    ".......OO.......",
    "......OPpO......",   # 頭の飾り
    "...OOOOPpOOOO...",
    "..OaaaaPpaaaaO..",   # 左右の腕
    "..OaOOOPpOOOaO..",
    "..OaO.OPpO.OaO..",   # 吊り金具
    ".OOOO.OPpO.OOOO.",
    "OGGgtOOPpOOGGgtO",   # 白い玉
    "OGgggOOPpOOGgggO",
    "OgggtOOPpOOgggtO",
    "OggttOOPpOOggttO",
    ".OOOO.OPpO.OOOO.",
]


def street_lamp(top, pole_x, state, collar=False):
    """街灯 16x48。足元がピボット。top の下に柱（左が明るい）を伸ばし、下に台座。collar=True なら柱の 1/3 の高さに帯。
    案 L1・L2（ユーザーが選んだ案、2026-12-11：商店街に L2、家の前に L1）。資料：Logs/redraw_work/research/streetlight.md"""
    W, H = 16, 48
    rows = [list(r) for r in top]
    pole = ["."] * W
    pole[pole_x - 1], pole[pole_x], pole[pole_x + 1], pole[pole_x + 2] = "O", "P", "p", "O"
    while len(rows) < H - 4:
        rows.append(list(pole))
    for seg in ("OOOOOO", "OBbbdO", "OBbbdO", "OOOOOO"):   # 台座
        r = ["."] * W
        for i, ch in enumerate(seg):
            r[pole_x - 2 + i] = ch
        rows.append(r)
    if collar:
        for y in (30, 31):
            rows[y][pole_x - 2:pole_x + 4] = list("OBbbdO")
    G, g, t = LAMP_STATE[state]
    key = {"O": "night1", "P": "stone6", "p": "stone5", "h": "stone4", "a": "stone5",
           "d": "stone3", "B": "stone5", "b": "stone4",
           "G": G, "g": g, "t": t, "T": g}
    return from_map(["".join(r) for r in rows], key)


# ================================================================ 地面のタイル（16x16）

def tile_crosswalk(variant=0):
    """横断歩道：道路と同じ向きの白い太線（8 ドット）が 8 ドットおきに並ぶ。横に並べると線がつながる。すり減ったかたまりつき。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "stone2")
    cv.rect(0, 4, 15, 11, "stone6")
    if variant == 0:
        cv.rect(5, 7, 6, 8, "stone4")
        cv.dot(7, 8, "stone4")
    else:
        cv.rect(11, 9, 13, 10, "stone4")
    return cv.img


def tile_manhole():
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "stone2")
    cv.d.ellipse([2, 2, 13, 13], fill=P("night1"))
    cv.d.ellipse([3, 3, 12, 12], fill=P("stone3"))
    for v in (6, 9):  # 格子模様
        cv.line(4, v, 11, v, "stone2")
        cv.line(v, 4, v, 11, "stone2")
    cv.rect(4, 4, 5, 5, "stone4")  # 左上のつや
    return cv.img


def tile_drain(variant=0):
    """側溝のふた（コンクリート）。variant 0：穴が 2 つ、1：穴なし。交互に並べる。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "stone3")
    cv.rect(0, 0, 15, 1, "stone4")
    cv.rect(0, 14, 15, 15, "stone2")
    cv.line(15, 0, 15, 15, "stone1")
    if variant == 0:
        for x in (5, 9):
            cv.rect(x, 5, x + 1, 10, "night1")
    return cv.img


def tile_block_wall():
    """ブロック塀の正面（16x16）：ブロック 8x4、目地は暗い 1 本線、上のふちに笠木。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "stone4")
    for y in (3, 7, 11, 15):
        cv.line(0, y, 15, y, "stone3")
    for i, y in enumerate((0, 4, 8, 12)):
        off = 0 if i % 2 == 0 else 4
        cv.line(off + 3, y, off + 3, y + 2, "stone3")
        cv.line(off + 11, y, off + 11, y + 2, "stone3")
    # 透かしブロックの穴
    cv.line(6, 5, 8, 5, "night2")
    return cv.img


def tile_block_wall_top():
    """ブロック塀の上面（笠木）。"""
    cv = Canvas(16, 16)
    cv.rect(0, 10, 15, 12, "stone5")
    cv.rect(0, 13, 15, 15, "stone4")
    cv.line(0, 9, 15, 9, OUT)
    for x in (7, 15):
        cv.line(x, 10, x, 12, "stone4")
    return cv.img


def tile_weeds():
    """歩道のすき間の草（敷石の上に重ねるタイル。透明の上に草のかたまりだけ）。葉先の左上が明るい。"""
    cv = Canvas(16, 16)
    tuft = [
        ".G..G.",
        ".Gg.gg",
        "GggGgg",
        "ggggdd",
        ".gddd.",
    ]
    key = {"g": "green1", "G": "green2", "d": "green0"}
    cv.stamp(tuft, key, 1, 10)
    cv.stamp(tuft[1:], key, 10, 2)
    return cv.img


# ================================================================ 書き出し

def build(save):
    out = {}
    buildings = {
        "lamp_shop": building_lamp_shop(),
        "grandma_shop": building_grandma_shop(),
        "shutter_shop_0": building_shutter_shop(0),
        "shutter_shop_1": building_shutter_shop(1),
        "house": building_house(),
        "bus_shelter": bus_shelter(),
    }
    for name, img in buildings.items():
        out[name] = save(img, "Buildings", f"{name}.png", clean=True)

    props = {
        "bus_sign": from_map(BUS_SIGN, BUS_SIGN_KEY),
        "mailbox": from_map(MAILBOX, MAILBOX_KEY),
        "bench": from_map(BENCH, BENCH_KEY),
        "power_pole": power_pole(),
        "curve_mirror": curve_mirror(),
        "trash_bin": from_map(TRASH_BIN, TRASH_BIN_KEY),
        "pot_plant": from_map(POT_PLANT, POT_PLANT_KEY),
        "beer_crates": from_map(BEER_CRATES, BEER_CRATES_KEY),
        "ac_unit_temp": from_map(AC_UNIT_TEMP, AC_UNIT_TEMP_KEY),  # 室外機の仮の絵（前のビールケースの絵）
        "a_sign": from_map(A_SIGN, A_SIGN_KEY),
        "sign_overhead_temp": from_map(SIGN_OVERHEAD_TEMP, SIGN_OVERHEAD_TEMP_KEY),  # 第 2 章の試作の頭の上の看板（前の A 型看板の絵）
        "bicycle": from_map(BICYCLE, BICYCLE_KEY),
        "extinguisher_box": from_map(EXTINGUISHER_BOX, EXTINGUISHER_BOX_KEY),
        # 自動販売機と街灯はここで作る（build.py の build_props からは外した）
        "vending": from_map(VENDING, VENDING_KEY),
    }
    for state, suffix in (("on", ""), ("dim", "_dim"), ("off", "_off")):
        props[f"lamp{suffix}"] = street_lamp(LAMP_STREET_TOP, 7, state, collar=True)   # 商店街（L2）
        props[f"lamp_house{suffix}"] = street_lamp(LAMP_HOUSE_TOP, 4, state)           # 家の前（L1）
    for name, img in props.items():
        out[name] = save(img, "Props", f"{name}.png", clean=True)

    tiles = {
        "crosswalk_0": tile_crosswalk(0),
        "crosswalk_1": tile_crosswalk(1),
        "manhole": tile_manhole(),
        "drain_0": tile_drain(0),
        "drain_1": tile_drain(1),
        "block_wall": tile_block_wall(),
        "block_wall_top": tile_block_wall_top(),
        "weeds": tile_weeds(),
    }
    for name, img in tiles.items():
        out[name] = save(img, "Tiles", f"{name}.png", clean=True)
    return out
