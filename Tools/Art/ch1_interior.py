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
    """板張りの床（案 F1、ユーザーが選んだ、2026-12-11）：板は 4 ドット幅で横向き、色は前のまま。
    板の端の継ぎ目を減らして、板が長く見えるようにした（variant 0 は板の線だけ、variant 1 は継ぎ目 1 つと節）。
    資料：Logs/redraw_work/research/floor_wood.md。"""
    cv = Canvas(16, 16)
    cv.rect(0, 0, 15, 15, "brown1")
    for y in (3, 7, 11, 15):
        cv.line(0, y, 15, y, "brown0")
    # 仕上げ版（短い木目を消した。並べると点の格子に見えたため。ユーザーの決定、2026-12-12）：variant 0 は継ぎ目の線だけ
    if variant == 1:
        cv.line(5, 8, 5, 10, "brown0")         # 板の端の継ぎ目 1 つ
        cv.rect(11, 1, 12, 1, "brown0")        # 節（2x1 のかたまり）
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
    """カウンター（案 K2、ユーザーが選んだ、2026-12-11。48x26）：木のまま、実物の作りに寄せた。
    手前に張り出した天板（前のふちに月明かり brown3）、正面ははめ板 3 枚（くぼんだ板：上と左が影、下と右のふちが明るい）、
    右の端は影、下は 1 ドットずつ引っこんだ台輪。上に古いランタン、呼び鈴、開いた帳面（物語の置き場所は前のまま）。
    資料：Logs/redraw_work/research/counter.md。"""
    cv = Canvas(48, 26)
    cv.rect(0, 8, 47, 23, OUT)
    cv.rect(1, 9, 46, 13, "brown2")            # 天板の上面
    cv.line(1, 9, 46, 9, "brown3")             # 天板の前のふち（月明かり）
    cv.rect(1, 15, 46, 22, "brown1")           # 正面
    for x0 in (4, 16, 28):                     # はめ板 3 枚：くぼみは影、下と右のふちが光を受ける
        cv.rect(x0, 16, x0 + 9, 21, "brown0")
        cv.line(x0 + 1, 21, x0 + 9, 21, "brown2")
        cv.line(x0 + 9, 17, x0 + 9, 21, "brown2")
    cv.rect(40, 15, 46, 22, "brown0")          # 右の端の影（3/4 ビュー）
    cv.line(1, 24, 46, 24, OUT)                # 台輪（左右 1 ドットずつ引っこむ）
    cv.line(2, 24, 45, 24, "brown0")
    cv.line(2, 25, 45, 25, OUT)
    # 帳面（開いた白い紙、文字は短い線、まん中に綴じ目）
    cv.stamp(["OOOOOOOOOOOO", "OPPPPlPPPPPO", "OPpppPPpppPO", "OPPPPlPPPPPO", "OOOOOOOOOOOO"],
             {"O": OUT, "P": "stone7", "p": "stone5", "l": "stone5"}, 4, 8)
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
    """作業台（案 W1、ユーザーが選んだ、2026-12-11。32x24）：時計屋の作業机の形。
    左右に引き出し 3 段ずつ（取っ手は真ちゅうの点）、まん中はひざを入れるすき間（上に浅い引き出し）、緑の作業マット。
    上にガラスのほや 3 本（物語の「ガラスのほやが並んでいる」）、ねじ回し、右に万力、左の奥に緑のかさのスタンド。
    資料：Logs/redraw_work/research/workbench.md（新光時計店の作業机、時計職人の作業机の写真）。"""
    cv = Canvas(32, 24)
    cv.rect(0, 6, 31, 22, OUT)
    cv.rect(0, 23, 9, 23, OUT)                 # 足元は左右の引き出しの下だけ
    cv.rect(22, 23, 31, 23, OUT)
    cv.rect(1, 7, 30, 11, "brown2")            # 天板
    cv.rect(9, 8, 22, 10, "green1")            # 緑の作業マット
    # 左の引き出し 3 段
    cv.rect(1, 13, 9, 22, "brown1")
    for y in (16, 19):
        cv.line(1, y, 9, y, OUT)
    cv.dots([(5, 14), (5, 17), (5, 20)], "warm3")
    # ひざのすき間（上に浅い引き出し、奥は暗い）
    cv.rect(10, 13, 21, 14, "brown1")
    cv.dot(15, 13, "warm3")
    cv.rect(11, 16, 20, 21, "night0")
    # 右の引き出し 3 段（右のふちは影）
    cv.rect(22, 13, 30, 22, "brown1")
    for y in (16, 19):
        cv.line(22, y, 30, y, OUT)
    cv.dots([(26, 14), (26, 17), (26, 20)], "warm3")
    cv.rect(29, 13, 30, 22, "brown0")
    # 上の品：ガラスのほや 3 本、ねじ回し、万力
    for x in (9, 14, 19):
        cv.stamp([".OO.", "OghO", "OghO", "OhhO", "OOOO"], {"O": OUT, "g": "moon2", "h": "night5"}, x, 4)
    cv.line(3, 9, 7, 9, "stone6")
    cv.dot(8, 9, "red1")
    cv.stamp(["OOOO", "OVVO", "OOOO"], {"O": OUT, "V": "stone4"}, 24, 6)
    # 左の奥のスタンド（緑のかさ）
    cv.stamp(["...OOOO.", "..OAAAaO", "..OOOOOO", "....O...", "...O....", "..O.....", ".OOO...."],
             {"O": OUT, "A": "green1", "a": "green0"}, 0, 0)
    return cv.img


# 柱時計（案 C2、ユーザーが選んだ、2026-12-11。10x22、壁に掛ける）。資料：Logs/redraw_work/research/clock.md
# （精工舎のゼンマイ式の振り子の掛け時計の写真：上の軒、箱の幅いっぱいの丸い白い文字盤、ガラス戸の中の真ちゅうの丸い振り子、
# 下の帯と小さな台。縦横はおよそ 1:2）。日本の柱時計は床に立てず壁に掛けるので、床に立つ大きな箱の形をやめた。
# 針は 3 時 12 分。記号：O 輪郭、K 針、H 軒の上の面（月明かり）、L 左の柱（明）、C 箱、D 右の影、W/w 文字盤（明/影）、
# G/g ガラス（暗/つや）、R 振り子の棒、B/b 振り子の円板（明/暗）。
CLOCK = [
    "...OOOO...",
    ".OOOOOOOO.",
    "OHHHHCCCDO",
    "OOOOOOOOOO",
    "OCCOOOCCDO",
    "OCOWWWOCDO",
    "OOWWWKWODO",
    "OOWWKKWODO",
    "OOWWWWwODO",
    "OCOwwwOCDO",
    "OCCOOOCCDO",
    "OOOOOOOOOO",
    "OLgGRGGCDO",
    "OLgGRGGCDO",
    "OLGGRGGCDO",
    "OLGBBbGCDO",
    "OLGBbbGCDO",
    "OOOOOOOOOO",
    "OHHHCCCCDO",
    "OOOOOOOOOO",
    "..OCCCDO..",
    "...OOOO...",
]


def grandfather_clock():
    """柱時計（10x22）：壁に掛ける振り子時計。白い丸い文字盤、ガラス戸の中の真ちゅうの振り子。"""
    cv = Canvas(10, 22)
    cv.stamp(CLOCK, {"O": OUT, "K": OUT, "H": "brown3", "L": "brown2", "C": "brown1", "D": "brown0",
                     "W": "stone7", "w": "stone6", "G": "night2", "g": "night3", "R": "warm3", "B": "warm4",
                     "b": "warm3"}, 0, 0)
    return cv.img


# 吊りランプ（案 A3w、ユーザーが選んだ、2026-12-11。14x18）。資料：Logs/redraw_work/research/lamp.md。
# 白い平たい笠（2 行）と短い煙突、笠の下に丸いほや、赤むらさきのガラスの油つぼ。まわりの細い針金の枠（輪郭なし）が
# 笠のふちから下りて、油つぼの下の小皿で閉じる。点くと明るくなるのは笠の裏とほやだけ（笠の上と煙突は消えたときのまま）。
# 笠の白は moon3（lamp_shop に足した）。記号：O 輪郭、C/c 煙突のガラス、W/w 笠の上（明/右）、U/u 笠の裏、
# G/g ほや、X 炎、F/f 油つぼ、Z 針金の枠。
HANGING_LAMP = [
    "......O.......",
    ".....OOOO.....",
    ".....OCcO.....",
    ".OOOOOCcOOOOO.",
    "OWWWWWWWWwwwwO",
    "OUUUUUUUUUUuuO",
    ".OOOOOOOOOOOO.",
    ".Z...OGgO...Z.",
    ".Z..OGGggO..Z.",
    ".Z..OGXggO..Z.",
    ".Z..OGgggO..Z.",
    ".Z...OggO...Z.",
    ".Z..OOOOOO..Z.",
    ".Z..OFFffO..Z.",
    ".Z..OFfffO..Z.",
    "..Z..OOOO..Z..",
    "...Z......Z...",
    "....ZZZZZZ....",
]


def hanging_lamp(on):
    """天井から下がるランプ（14x18）。"""
    key = {"O": OUT, "W": "moon3", "w": "stone7", "C": "stone6", "c": "stone5", "F": "red1", "f": "red0",
           "Z": "stone3"}
    if on:
        key.update({"U": "warm5", "u": "warm4", "G": "warm5", "g": "warm5", "X": "warm6"})
    else:
        key.update({"U": "stone5", "u": "stone5", "G": "stone4", "g": "night4", "X": "night4"})  # G：ほやの左のつや
    cv = Canvas(14, 18)
    cv.stamp(HANGING_LAMP, key, 0, 0)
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
    """床の敷物（案 R2、ユーザーが選んだ、2026-12-11。48x24）：前の赤いラグのまま、房を短い辺（左右）だけに移し、
    まん中にメダリオン（菱形の模様）を 1 つ、四隅に小さな模様。実物のじゅうたんは房が短い辺にだけある。
    資料：Logs/redraw_work/research/rug.md。"""
    cv = Canvas(48, 24)
    cv.rect(2, 0, 45, 23, "red0")
    cv.rect(4, 2, 43, 21, "stone6")            # 縁取りの帯（2 ドット）
    cv.rect(6, 4, 41, 19, "red0")
    cv.rect(7, 5, 40, 18, "red1")              # 赤い地
    cv.stamp([                                 # メダリオン（13x9）
        "......d......",
        "....ddcdd....",
        "..ddcYYYcdd..",
        "ddcYYdddYYcdd",
        "dcYYddYddYYcd",
        "ddcYYdddYYcdd",
        "..ddcYYYcdd..",
        "....ddcdd....",
        "......d......",
    ], {"d": "red0", "c": "stone6", "Y": "warm3"}, 17, 7)
    for cx in (9, 38):                         # 四隅の模様
        for cy in (7, 16):
            cv.rect(cx, cy, cx + 1, cy, "stone6")
    for y in range(1, 23, 2):                  # 房（短い辺だけ）
        cv.dots([(0, y), (1, y), (46, y), (47, y)], "stone6")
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
