"""ランプ屋の中（第 1 章：ルリがネムと古いランタンに出会う場所）。

描き方は Tools/Art/STYLE.md のとおり。
- 3/4 ビュー：家具は「上の面（明るい）＋正面（暗い）」。右の 2 列は影のかたまり。
- 床は板張り、壁は上が土壁（しっくい）、下が板の腰壁。壁は 3 タイル（48 px）の高さ。
- 店は閉まっていて暗い。棚のランプはほとんど消えていて、いくつかだけ残り火のように灯る。
  カウンターの上の古いランタン（ネムの住みか）だけが、ぼんやり明るい。
- 参考にしたもの：古い道具屋・時計屋の店内（板の間、ガラスの引き戸、壁一面の棚、作業台、柱時計）。
"""

from ch1_assets import OUT, Canvas, frame_box, lattice_door

# ================================================================ 床と壁（16x16 のタイル）


def floor_wood(variant):
    """板張りの床：板は 4 ドット幅で横向き。継ぎ目は暗い 1 本線（同じ色にはさまれる）、板の端は互い違い。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "brown1")
    for y in (3, 7, 11, 15):
        cv.line(0, y, 15, y, "brown0")
    joints = [(5, 0), (12, 4), (2, 8), (9, 12)] if variant == 0 else [(10, 0), (3, 4), (13, 8), (6, 12)]
    for (x, y) in joints:
        cv.line(x, y, x, y + 2, "brown0")
    if variant == 1:  # 節（2x1 のかたまり）
        cv.rect(7, 9, 8, 9, "brown0")
    return cv.img


def wall_plaster(variant):
    """土壁（しっくい）：平らな塗りに、小さなひび（variant 1）。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "stone5")
    if variant == 1:
        cv.dots([(4, 5), (5, 6), (5, 7), (6, 8)], "stone4")
    return cv.img


def wall_wainscot():
    """腰壁（壁の下の板張り）：上に 2 ドットの見切り（明るい上面＋暗い正面）、縦の板の継ぎ目。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "brown1")
    cv.rect(0, 0, 15, 1, "brown2")       # 見切りの上面
    cv.rect(0, 2, 15, 3, "brown0")       # 見切りの正面（影）
    for x in (3, 9, 15):
        cv.line(x, 4, x, 15, "brown0")
    return cv.img


def wall_top_inner():
    """部屋のまわりの壁の上面（天井の高さの切り口）。暗い梁。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "night2")
    cv.rect(0, 12, 15, 15, "brown0")
    cv.line(0, 11, 15, 11, OUT)
    return cv.img


# ================================================================ 家具・小物

# 棚の品物はすべてランタン（上に取っ手、かさ、ガラス、台）。ルリのランタン（Props/lantern.png）と同じ仲間。
# 見たもの：カナロコ「本田蘭灯商店」の写真 https://www.kanaloco.jp/news/culture/bunka/article-1097096.html
# （棚に大きさの違うランタンが並ぶ。色は使いこんだ暗い鉄・くすんだ鉄・真ちゅうに抑える）、
# ハリケーンランタンの写真（Wikimedia Commons：つる、上のふた、両わきの管、ほや、油つぼ）。
# 記号：O 輪郭、G/g ガラス（明/暗、灯っていれば暖色）、B/b・M/m・T/t 金属（明/暗）、F/f 油つぼ。
LANTERN_RURI = [  # ルリのランタンと同じ形（8x12、Props/lantern.png と同じ図）
    "..OOOO..",
    ".O....O.",
    "..OOOO..",
    ".OBBBBO.",
    "OOOOOOOO",
    "OGGggggO",
    "OGgggggO",
    "OggggggO",
    "OggggggO",
    "OOOOOOOO",
    ".OBBBBO.",
    "..OOOO..",
]
LANTERN_SMALL = [  # 同じ仲間の小さいランタン（6x11）：輪の取っ手、細いかさ、4 ドットのガラス、台
    "..OO..",
    ".O..O.",
    "..OO..",
    ".OBBO.",
    "OOOOOO",
    "OGgggO",
    "OGgggO",
    "OggggO",
    "OOOOOO",
    ".OBBO.",
    "..OO..",
]
LANTERN_TALL = [  # 背の高い角型ランタン（7x12）：針金のつる、幅いっぱいのかさ、5 ドットのガラス、台
    "..OOO..",
    ".O...O.",
    "OOOOOOO",
    "OBBBbbO",
    "OOOOOOO",
    "OGGgggO",
    "OGggggO",
    "OgggggO",
    "OgggggO",
    "OOOOOOO",
    "OBBbbbO",
    ".OOOOO.",
]
LANTERN_HURRICANE = [  # ハリケーンランタン（7x10）：つる、上のふた、両わきの管、ほや、油つぼ（ほやの針金は入らない）
    "..OOO..",
    ".O...O.",
    "O.OOO.O",
    "OOMMmOO",
    "OTOOOtO",
    "OTGGgtO",
    "OTGggtO",
    "OTOOOtO",
    "OFFffFO",
    "OOOOOOO",
]
LANTERN_RAILROAD = [  # 鉄道ランタン（9x12）：大きなつる、穴のあいた丸いかさとつば、針金の囲いの中の丸いほや
    "..OOOOO..",          # （ほやがふくらむ所で囲いの棒がほやに触れる）、平たい丸い台
    ".O.....O.",
    "O.OMMmO.O",
    "OOMMMmmOO",
    "O.OOOOO.O",
    "O.OGggO.O",
    "OOGGgggOO",
    "OOgggggOO",
    "O.OgggO.O",
    "OOOOOOOOO",
    "OMMMmmmmO",
    ".OOOOOOO.",
]
LANTERN_METAL = {"dark": ("night4", "night4"), "worn": ("stone4", "night4"), "brass": ("warm3", "warm3"),
                 "stone": ("stone6", "stone4"), "red": ("red1", "red0")}


def lantern_key(metal, on, font=None):
    M, m = LANTERN_METAL[metal]
    F, f = LANTERN_METAL[font or metal]
    return {"O": OUT, "G": "warm6" if on else "stone6", "g": "warm5" if on else "stone5",
            "B": M, "b": m, "M": M, "m": m, "T": M, "t": m, "F": F, "f": f}


def shelf_lamps():
    """壁一面の棚（32x40）：3 段の棚にランタンを 3 つずつ（小・中・大を混ぜる）。灯っているのは棚全体で 3 つ。
    品物が何種類も並ぶので 12 色（小物の目安 10 色を超える。ユーザーが 3 回目の案を承認、2026-11-18）。"""
    cv = Canvas(32, 40)
    cv.rect(0, 0, 31, 39, OUT)
    cv.rect(1, 1, 30, 38, "brown1")            # 棚の奥（brown1：暗い針金の取っ手が見えるように）
    cv.rect(1, 1, 2, 38, "brown2")             # 左右の側板
    cv.rect(29, 1, 30, 38, "brown2")
    for y in (12, 25):                         # 棚板：上面 2 行（明るい）＋下に輪郭の線
        cv.rect(1, y - 2, 30, y - 1, "brown2")
        cv.line(1, y, 30, y, OUT)
    cv.rect(1, 36, 30, 37, "brown2")           # いちばん下の棚板
    cv.line(1, 38, 30, 38, OUT)
    # 段ごとに（図, x, 金属, 灯っているか, 油つぼの色）。足元の y は棚板の上面のすぐ上
    shelves = {
        11: [(LANTERN_SMALL, 3, "dark", False, None), (LANTERN_HURRICANE, 12, "stone", True, "red"),
             (LANTERN_HURRICANE, 22, "worn", False, None)],
        24: [(LANTERN_RAILROAD, 3, "worn", False, None), (LANTERN_RURI, 13, "dark", True, None),
             (LANTERN_TALL, 22, "brass", False, "dark")],
        37: [(LANTERN_RURI, 3, "dark", False, None), (LANTERN_HURRICANE, 12, "dark", False, None),
             (LANTERN_SMALL, 23, "dark", True, None)],
    }
    for foot, items in shelves.items():
        for rows, x, metal, on, font in items:
            cv.stamp(rows, lantern_key(metal, on, font), x, foot - len(rows) + 1)
    return cv.img


def counter():
    """カウンター（48x26）：上面（明るい板）＋正面（板張り）。上に古いランタン、呼び鈴、開いた帳面。"""
    cv = Canvas(48, 26)
    cv.rect(0, 8, 47, 25, OUT)
    cv.rect(1, 9, 46, 13, "brown2")            # 上面
    cv.line(0, 14, 47, 14, OUT)
    cv.rect(1, 15, 46, 24, "brown1")           # 正面
    for x in (12, 24, 36):
        cv.line(x, 15, x, 24, "brown0")
    cv.rect(44, 15, 46, 24, "brown0")          # 右のふちの影（3 列）
    # 帳面（白い紙、文字は短い線）
    cv.rect(4, 8, 15, 12, OUT)
    cv.rect(5, 9, 14, 11, "stone7")
    cv.line(9, 9, 9, 11, "stone5")
    cv.line(6, 10, 8, 10, "stone5")
    cv.line(11, 10, 13, 10, "stone5")
    # 呼び鈴
    cv.stamp([".OO.", "OYyO", "OOOO"], {"O": OUT, "Y": "warm4", "y": "warm3"}, 19, 8)
    # 古いランタン（ネムの住みか）：ぼんやり灯る
    lantern = [
        "..OOOO..",
        ".O....O.",
        "..OOOO..",
        ".OwwwwO.",
        "OOOOOOOO",
        "OyyYYYYO",
        "OyYYYYYO",
        "OYYYYYYO",
        "OOOOOOOO",
        ".OwwwwO.",
    ]
    cv.stamp(lantern, {"O": OUT, "w": "night4", "Y": "warm4", "y": "warm5"}, 32, 0)
    return cv.img


def workbench():
    """作業台（32x24）：分解したランプの部品と道具。"""
    cv = Canvas(32, 24)
    cv.rect(0, 6, 31, 17, OUT)
    cv.rect(1, 7, 30, 12, "brown2")            # 上面
    cv.line(0, 13, 31, 13, OUT)
    cv.rect(1, 14, 30, 16, "brown1")           # 正面
    cv.rect(28, 14, 30, 16, "brown0")
    for x in (2, 27):                          # 脚
        cv.rect(x - 1, 17, x + 2, 23, OUT)
        cv.rect(x, 17, x + 1, 22, "brown1")
    # 部品：ガラスのほや、ねじ回し、ねじ
    cv.stamp([".OO.", "OSsO", "OssO", ".OO."], {"O": OUT, "S": "moon2", "s": "night5"}, 4, 4)
    cv.line(12, 9, 18, 9, "stone6")
    cv.rect(19, 9, 20, 9, "red1")
    cv.dots([(23, 10), (25, 9)], "stone6")
    return cv.img


def grandfather_clock():
    """柱時計（16x40）：木の箱、白い文字盤、振り子の窓。"""
    cv = Canvas(16, 40)
    cv.rect(1, 0, 14, 39, OUT)
    cv.rect(2, 1, 13, 38, "brown1")
    cv.rect(11, 1, 13, 38, "brown0")           # 右の影
    cv.rect(2, 1, 13, 2, "brown2")             # 上の面
    cv.stamp([
        "..OOOOO..",
        ".OWWWWWO.",
        "OWWWOWWWO",
        "OWWWOWWWO",
        "OWWWOOOWO",
        "OWWWWWWWO",
        ".OWWWWWO.",
        "..OOOOO..",
    ], {"O": OUT, "W": "stone7"}, 3, 4)
    frame_box(cv, 4, 16, 10, 34, "night2", frame="brown2")
    cv.line(7, 19, 7, 28, "warm3")             # 振り子
    cv.rect(6, 29, 8, 30, "warm4")
    return cv.img


def hanging_lamp(on):
    """天井から下がるランプ（8x16）。"""
    cv = Canvas(8, 16)
    cv.line(3, 0, 3, 5, OUT)
    cv.stamp([
        "..OOO...",
        ".OSSSO..",
        "OSSSSSO.",
        "OOOOOOO.",
        ".OGGGO..",
        ".OgGGO..",
        "..OOO...",
    ], {"O": OUT, "S": "brown2", "G": "warm5" if on else "night4", "g": "warm6" if on else "night5"}, 0, 6)
    return cv.img


def crate():
    """木箱（16x14）：上面は明るく、正面の板の継ぎ目、右の影。"""
    cv = Canvas(16, 14)
    cv.rect(0, 0, 15, 13, OUT)
    cv.rect(1, 1, 14, 4, "brown2")
    cv.line(0, 5, 15, 5, OUT)
    cv.rect(1, 6, 14, 12, "brown1")
    cv.line(1, 9, 14, 9, "brown0")
    cv.rect(13, 6, 14, 12, "brown0")
    return cv.img


# 丸椅子（案 S1、ユーザーが承認、2026-11-18）。見たもの：昭和の木の丸椅子（ヤフオク j1143146383、径 26・高さ 44.5 cm、
# 少し上から）。丸い座面を上から見た楕円＋厚み、外へ開いた 3 本脚（手前の 1 本は 2 ドット）、細い貫が 1 本。
# 記号：S 座面（明）、s 座面の右の影、E 側面（座面の厚み。2 行にして帯を避ける）、L/l 脚（明/暗）。
# 色（案 (c)、ユーザーが承認、2026-11-19）：上の面 brown3・影 brown2、側面 brown1。brown3 は lamp_shop に足した。
STOOL = [
    "....OOOOOO....",
    "..OOSSSSSSOO..",
    ".OSSSSSSSSSSO.",
    "OSSSSSSSSSsssO",
    "OSSSSSSSSSsssO",
    ".OSSSSSSSSssO.",
    ".OEEEEEEEEEEO.",
    ".OEEEEEEEEEEO.",
    "..OOOOOOOOOO..",
    ".OLO.OllO.OlO.",
    ".OLO.OllO.OlO.",
    "OLO..OllO..OlO",
    "OLOOOOllOOOOlO",
    "OLO..OllO..OlO",
    "OLO..OllO..OlO",
    ".O....OO....O.",
]


def stool():
    """丸椅子（14x16）：木の 3 本脚。座面の上は明るく、右は影、側面（厚み）は 1 段暗く。"""
    cv = Canvas(14, 16)
    cv.stamp(STOOL, {"O": OUT, "S": "brown3", "s": "brown2", "E": "brown1", "L": "brown2", "l": "brown1"}, 0, 0)
    return cv.img


def rug():
    """床の敷物（48x24）：赤い地に、2 ドット幅の縁取りと、まん中の模様。"""
    cv = Canvas(48, 24)
    cv.rect(2, 1, 45, 22, "red0")
    cv.rect(4, 3, 43, 20, "red1")
    cv.rect(8, 7, 39, 16, "red0")
    cv.rect(10, 9, 37, 14, "red1")
    for x in range(14, 36, 6):                 # 菱形の小さな模様
        cv.stamp([".Y.", "YYY", ".Y."], {"Y": "warm3"}, x, 10)
    for x in range(2, 46, 3):                  # 房（上下のふち）
        cv.dot(x, 0, "stone6")
        cv.dot(x, 23, "stone6")
    return cv.img


def window_inner():
    """店の奥の窓（32x20）：外は夜。ガラスに月明かりの照り返し。"""
    cv = Canvas(32, 20)
    frame_box(cv, 0, 0, 31, 19, "night3", frame="brown2")
    cv.line(15, 3, 15, 16, "brown2")
    cv.line(16, 3, 16, 16, "brown1")
    cv.dots([(5, 5), (6, 5), (5, 6)], "night5")
    cv.dots([(20, 5), (21, 5), (20, 6)], "night5")
    return cv.img


def door_inner():
    """出入り口（店の格子戸を内側から見たところ、32x36）。"""
    cv = Canvas(32, 36)
    lattice_door(cv, 0, 0, 31, 35, glass="night2", bar="brown1")
    return cv.img


def doormat():
    """戸口のマット（32x12）。"""
    cv = Canvas(32, 12)
    cv.rect(0, 0, 31, 11, OUT)
    cv.rect(1, 1, 30, 10, "green1")
    cv.rect(3, 3, 28, 8, "green0")
    return cv.img


def build(save):
    tiles = {
        "floor_wood_0": floor_wood(0), "floor_wood_1": floor_wood(1),
        "wall_plaster_0": wall_plaster(0), "wall_plaster_1": wall_plaster(1),
        "wall_wainscot": wall_wainscot(), "wall_top_inner": wall_top_inner(),
    }
    out = {}
    for name, img in tiles.items():
        out[name] = save(img, "Interior", "Tiles", f"{name}.png")
    things = {
        "shelf_lamps": shelf_lamps(), "counter": counter(), "workbench": workbench(),
        "grandfather_clock": grandfather_clock(), "hanging_lamp_on": hanging_lamp(True),
        "hanging_lamp_off": hanging_lamp(False), "crate": crate(), "stool": stool(), "rug": rug(),
        "window_inner": window_inner(), "door_inner": door_inner(), "doormat": doormat(),
    }
    for name, img in things.items():
        out[name] = save(img, "Interior", f"{name}.png", clean=True)
    return out
