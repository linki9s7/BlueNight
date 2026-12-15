"""傘をさしたルリ（第 2 章の雨の路地）の立ち姿 4 つの向き（正面・背中・右・左）と、ランタンのふたにとまったネム。build.py から呼ぶ。

ユーザーが選んだ形（正面は 2026-12-14、ほかの向きは 2026-12-15。見くらべの絵は Logs/ch2_work/umbrella/ の v1〜v6 と Logs/shots/ch2/umbrella_v*.png）：
- 傘は L1：透明なビニール傘を、ランタンの側へ 14 度ほど傾けてさす。3 回目に 2 ドット上げた高さ。
  正面・右向きは画面右へ、背中・左向きは画面左へ傾ける（ランタンがその側にあるため）。
- 膜は C：左上が明るい膜（fluff2）と、右下の膜（stone6）。絵は不透明な画素だけで描き、Unity の SpriteRenderer の色で 30% に透かす（見本では 50% を選んだが、Unity で見たユーザーが 30% に決めた。2026-12-15）。
- 正面の腕は H1「ひじを曲げて胸の前」：二の腕は袖の下にたれ、ひじは体の横、短い前腕で胸のまんなか（マフラーの左）の手へ。
  手は 2x2（左上が明るい肌）。手の下に白い J の持ち手（右に暗いふち）。柄は手の右上からあごの下の髪を通ってネムの後ろへ抜け、傘の頂点へ。
- 背中は U1：傘を持つ腕はひじを曲げて手を胸の前へ（手は体に隠れて見えない。腕が短く見える）。柄はルリより奥の別の絵で、
  体と頭の向こうを通り、頭の左（ランタンの側）で頭の外へ出て頂点へ。ネムは背中を見せてとまる（オオミズアオが本当にとまる形。
  羽を平たく開き、前羽の前のふちの赤茶の帯が「へ」の字。頭は丸い毛のかたまりで、目とほおは見えない）。
- 左右：傘を持つ手は奥の手で、体に隠れて見えない。柄は胸の前から鼻の前を真上へ上がり、ネムの後ろを通って頂点へ（顔には重ねない）。
  ネムは S1「横顔」：ルリと同じ向きに前を向く（丸い頭と 1 つの目、触角は前と後ろへ 1 本ずつ、羽は後ろへ下ろす。頭は飛ぶ絵と同じ＝直し案 B）。
  はじめは S2「ななめ」（顔をこちらへ向ける）を入れたが、Unity で見たユーザーが「横を向いた時はネムも横を向く」形を望んだ（2026-12-15）。
- ネムは N2「雨やどり」：雨のあいだは飛ばずに、ランタンのふたの上に止まる。正面は羽を肩から下ろし、こちらを向いて顔（大きな目・触角）を見せる。

手の決まり：
- 傘：正面と背中は本人の右手（正面では画面の左、背中では画面の右）。横向きは奥の手（右向きも左向きも）。
- ランタン：今のゲームと同じ位置（Lantern.cs の handOffsetDown／Up／Side）。正面と背中は本人の左手、横向きは手前の手。
  横向きのゲームの絵は左向きが右向きの鏡写しなので、横向きでは左右の手が厳密には入れ替わる（4 方向のゲームの約束どおり、見た目は鏡写し）。

資料：ビニール傘の写真（骨 8 本・透明な膜・ふちの白い光・柄は細い芯で持ち手は J）、とまっているオオミズアオ（Actias aliena）の写真
（羽は淡い黄緑で大きく開く・前羽の前のふちの赤茶の帯が一直線・白い毛の体・黄色い羽毛の触角・尾は 2 本そろって下へ）。
実物のオオミズアオはとまると背中を見せるが、正面では「こちらを向いて顔を見せる」、左右では「横顔を見せる」形にしている（ユーザーが了承した、わざとの違い）。

描き方：輪郭線なし・光は左上（月明かり）。ルリの体は ruri.py の立ち絵（ruri.frames("idle", 向き)[0]）に、腕・手・持ち手・柄だけを描き足す。
顔・目・2 つの寝ぐせ（猫の耳のような髪。チャームポイント）は変えない（傘の骨・ふち・水滴は、目と寝ぐせのまわりには置いていない）。
半透明はネムの羽の膜（215、飛ぶ絵と同じ）だけ。
左向きは専用の絵（flipX は使わない）：ルリの体は ruri.py の左向き（図を反転してから陰影を付ける）、ネムも図を反転してから陰影を付け、
傘は鏡写しの位置で形を作り直した物。どれも光は左上のまま（右向きの絵をそのまま反転した物とは、陰影の画素が違う）。

書き出す絵（Assets/005_Textures/Characters/ の下。どれも足元まんなか＝絵の下のふちのまんなかが基準で、縦横は偶数）。{d} は down／up／right／left
| ファイル | 大きさ | 役割 |
| --- | --- | --- |
| Ruri/ruri_umb_idle_{d}_0.png | 16x32 | ルリの体（正面は H1 の腕・手・J・体にかかる柄、背中は U1 の腕、横は体にかかる柄）。ふつうのルリの絵と同じ大きさ・同じ基準 |
| Ruri/ruri_umb_walk_{d}_{0..3}.png | 16x32 | 歩く 4 コマ。脚と上下はふつうの歩き（ruri_walk_*）と同じ、腕・手・J・柄は振らずに上半身と一緒に上がる。傘は WALK_LIFT だけ上げて重ねる |
| Ruri/ruri_umb_shaft_up_0.png | 16x32 | 背中だけ：ルリより奥に置く柄（体と同じ大きさ・同じ位置） |
| Ruri/ruri_umb_frame_{d}_0.png | 22x16（背中は 20x16） | 傘のふち・骨・頂点・水滴と、膜の下に見える柄（不透明） |
| Ruri/ruri_umb_film_{d}_0.png | 22x16（背中は 20x16） | 傘の膜（不透明な画素だけ。Unity で色の不透明度 0.3） |
| Nemu/nemu_perch_{d}_0.png | 10x12 | ランタンにとまったネム（羽の膜は 215） |

合わせ方は下の LAYOUT（足元のまん中から右へ何ドット・上へ何ドット、ルリの SortingGroup の中の並びの番号）。
ランタン（Props/lantern.png 8x12）は今のゲームの絵と位置をそのまま使う（Lantern.cs の handOffset を 1 ドットに丸めた位置）。
傘はどの向きでもルリの頭より手前（膜 20・ふち 21）。背中だけ、ランタンとネムと柄がルリより奥。
歩くあいだは、コマごとに傘（膜・ふち・背中の柄）を WALK_LIFT のドット数だけ上げる（体の上半身と同じだけ。下の「歩く絵」）。
"""

from PIL import Image

import nemu
import ruri
from chara import P, render

CLEAR = (0, 0, 0, 0)

FILM_ALPHA = 0.30   # 膜の不透明度（Unity の SpriteRenderer の色）。ユーザーが Unity で見て 50% から変えた（2026-12-15）

# 置き方：(足元のまん中から右へ何ドット, 上へ何ドット, 並びの番号)。マイナスは左／奥。
# 絵の基準は足元まんなか（絵の下のふちのまんなか）なので、Unity では「足元 + (右, 上) / 16」に置けばよい。
# 足元＝ルリの絵 16x32 の左上 R から (8, 32)。カッコの中は、これまでの書き方（R からの絵の左上）。
LAYOUT = {
    "down": {
        "body": (0, 0, 0),
        "lantern": (7, 6, 1),       # R + (11, 14)。Lantern.cs の handOffsetDown (0.42, 0.35)
        "nemu": (9, 13, 2),         # R + (12, 7)
        "film": (9, 25, 20),        # R + (6, -9)
        "frame": (9, 25, 21),       # R + (6, -9)
    },
    "up": {
        "body": (0, 0, 0),
        "shaft": (0, 0, -1),        # R + (0, 0)。体より奥
        "nemu": (-9, 13, -2),       # R + (-6, 7)
        "lantern": (-7, 6, -3),     # R + (-3, 14)。handOffsetUp (-0.42, 0.4)。今のゲームでも背中はルリより奥
        "film": (-8, 25, 20),       # R + (-10, -9)
        "frame": (-8, 25, 21),      # R + (-10, -9)
    },
    "right": {
        "body": (0, 0, 0),
        # 右向きは傘の手（RC）が胸の前に出るので、ランタンとネムを前へ 2 ドット（6→8、10→12。ユーザー「RCでいい」2026-12-16）。
        # 傘なしのランタンの位置（Lantern.cs の handOffsetSide (0.4, 0.35)＝6 ドット）とは別の値になった。
        "lantern": (8, 6, 1),       # R + (12, 14)
        "nemu": (12, 13, 2),        # R + (15, 7)
        "film": (8, 25, 20),        # R + (5, -9)
        "frame": (8, 25, 21),       # R + (5, -9)
    },
    "left": {
        "body": (0, 0, 0),
        "lantern": (-6, 6, 1),      # R + (-2, 14)。handOffsetSide の左 (-0.4, 0.35)
        "nemu": (-10, 13, 2),       # R + (-7, 7)
        "film": (-7, 25, 20),       # R + (-10, -9)
        "frame": (-7, 25, 21),      # R + (-10, -9)
    },
}


# 歩く絵（ruri_umb_walk_{d}_{0..3}）のコマごとに、上半身と傘（膜・ふち・背中の柄）が上がるドット数。
# ruri.FRAMES の歩きの lift と同じ（walk_frames の assert で確かめる）。足元・ランタン・ネムの位置は変えない。
# 変える時は Assets/002_Scripts/Player/UmbrellaLayout.cs の WalkLift も同じに直す。
WALK_LIFT = {
    "down": (0, 1, 0, 1),
    "up": (0, 1, 0, 1),
    "right": (0, 1, 0, 1),
    "left": (0, 1, 0, 1),
}


def top_left(d, layer, size):
    """LAYOUT の値から、R（ルリの絵の左上）を (0, 0) とした、その絵の左上を出す（見本の画像を組むとき用）。"""
    dx, up, _ = LAYOUT[d][layer]
    w, h = size
    return 8 + dx - w // 2, 32 - up - h


# ---------------------------------------------------------------- ルリの体：正面（H1）
# (x, y, 記号)。y は 16x32 の絵の行。"." は消す。a＝光の側の明るい肌、S＝肌（自動の陰影で右下が影）
ARM_EDITS = (
    [(2, y, ".") for y in range(19, 23)]               # 体の横に下ろした左腕（2 列）を消す
    + [(2, 19, "a"), (2, 20, "a"),                     # 二の腕：袖（18 行）の下にたれる
       (3, 20, "S"),                                   # ひじの角
       (3, 19, "S"), (4, 18, "S"),                     # 短い前腕
       (5, 16, "a"), (6, 16, "S"), (5, 17, "S"), (6, 17, "S")]   # 手（2x2、左上が明るい）
)
HANDLE = [(5, 18), (5, 19), (5, 20)]         # 白い J の縦（stone7）
HANDLE_CURL = [(6, 21), (7, 20)]             # J の曲がり（stone6）
HANDLE_EDGE = [(6, 18), (6, 19), (5, 21)]    # J の右下の暗いふち（stone3。淡い服の上でも白い J が見える）
# 柄（stone4）：手の右上から右上へ。体の絵（x 0〜15）の中の分だけ。続き（x 16〜）は傘のふちの絵に入っている
SHAFT = [(7, 15), (8, 15), (9, 14), (10, 14), (11, 13), (12, 13), (12, 12), (13, 11), (13, 10), (13, 9),
         (14, 8), (14, 7), (14, 6), (15, 5), (15, 4)]


def body(rows=None, lift=0):
    """正面の体（H1）。rows＝ruri の図（無ければ立ち絵）、lift＝上半身が上がっているドット数（歩きの上下）。
    腕・手・J・柄は上半身の物なので、lift だけ上へずらして描く。"""
    rows = [list(r) for r in (rows or ruri.compose("down", "stand", 0))]
    for (x, y, ch) in ARM_EDITS:
        rows[y - lift][x] = ch
    img = ruri.to_image(["".join(r) for r in rows])
    for pts, col in ((SHAFT, "stone4"), (HANDLE, "stone7"), (HANDLE_CURL, "stone6"), (HANDLE_EDGE, "stone3")):
        for (x, y) in pts:
            img.putpixel((x, y - lift), P(col))
    return img


# ---------------------------------------------------------------- ルリの体：背中（U1）と横（S2）
# 背中：傘を持つ右手（画面右、13 列）はひじを曲げて胸の前へ。下ろした腕の 21〜22 行を消し、22 行に袖の影（P）を 1 つ残す。
ARM_EDITS_UP = [(13, 21, "."), (13, 22, "P")]
# 背中の柄（stone4）：胸の前の手（体に隠れる）から、体と頭の向こうを左上へ。ルリより奥の絵（ruri_umb_shaft_up_0）に描く。
# 頭と髪に隠れた所は見えない。頭の外（2 列の 5〜7 行）から先、傘の下の分は傘のふちの絵に入っている
SHAFT_UP = [(2, 5), (2, 6), (2, 7), (3, 8), (3, 9), (4, 10), (4, 11), (5, 12), (5, 13), (6, 14), (6, 15), (7, 16), (7, 17)]
# 左向きの柄（stone4）：奥の手（体に隠れる）から胸の前へ出て、鼻の前を真上へ。顔には重ねない。
# 7 行より上（ネムの後ろと傘の下）は傘のふちの絵に入っている。下の並びは、右向きの以前の柄の鏡写しの位置（15 − x）
SHAFT_LEFT = [(15 - x, y) for (x, y) in [(13, 14), (13, 13), (14, 12), (14, 11), (14, 10), (14, 9), (14, 8), (14, 7)]]

# 右向き（RC。ユーザー「RCでいい」2026-12-16）：手前の腕（本人の右手）で傘を持つ。見くらべは Logs/ch2_work/umbrella/umb_arm_v1.py。
# 下ろした腕（6〜7 列、19〜22 行）を消し、2 ドット幅の二の腕を体の横に下ろして（19〜21 行）、ひじから前腕を斜め前上へ、
# 手（2x2、左上が明るい）を胸の前（11〜12 列、15〜16 行）に。ランタンとネムは LAYOUT で前へ 2 ドット。
ARM_EDITS_RIGHT = (
    [(x, y, "P") for x in (6, 7) for y in range(19, 23)]              # 下ろした腕を消す（下はワンピース）
    + [(6, 19, "S"), (7, 19, "S"), (6, 20, "S"), (7, 20, "S"), (6, 21, "S"), (7, 21, "S"),   # 二の腕
       (8, 20, "S"), (8, 19, "S"), (9, 19, "S"), (9, 18, "S"), (10, 18, "S"), (10, 17, "S")]  # 前腕
    + [(11, 15, "a"), (12, 15, "S"), (11, 16, "S"), (12, 16, "S")]   # 手
)
HANDLE_RIGHT = [(12, 17), (12, 18)]         # 白い J の縦（stone7。下の 1 ドットはランタンに隠れる）
HANDLE_CURL_RIGHT = [(11, 19)]              # J の曲がり（stone6）
HANDLE_EDGE_RIGHT = [(13, 17), (13, 18)]    # J の暗いふち（stone3。ランタンに隠れる）
# 柄（stone4）：手の上からあごの前を通って、鼻の前（14 列）を真上へ。7 行より上は傘のふちの絵に入っている
SHAFT_RIGHT = [(12, 14), (13, 13), (14, 12), (14, 11), (14, 10), (14, 9), (14, 8), (14, 7)]
SHAFT_SIDE = {"right": SHAFT_RIGHT, "left": SHAFT_LEFT}


def body_dir(d, rows=None, lift=0):
    """向き d の体。rows＝ruri の図（無ければ立ち絵 ruri.frames("idle", d)[0]）、lift＝上半身が上がっているドット数。
    左向きは ruri.py の左向きの図（反転してから陰影を付けた物）を使うので、光は左上のまま。
    腕の直しと体にかかる柄は上半身の物なので、lift だけ上へずらす（脚は ruri の図のまま）。"""
    if rows is None:
        rows = ruri.frames("idle", d)[0]
    if d == "down":
        return body(rows, lift)
    rows = [list(r) for r in rows]
    if d == "up":
        for (x, y, ch) in ARM_EDITS_UP:
            rows[y - lift][x] = ch
    if d == "right":
        for (x, y, ch) in ARM_EDITS_RIGHT:
            rows[y - lift][x] = ch
    img = ruri.to_image(["".join(r) for r in rows])
    for (x, y) in SHAFT_SIDE.get(d, []):
        img.putpixel((x, y - lift), P("stone4"))
    if d == "right":
        for pts, col in ((HANDLE_RIGHT, "stone7"), (HANDLE_CURL_RIGHT, "stone6"), (HANDLE_EDGE_RIGHT, "stone3")):
            for (x, y) in pts:
                img.putpixel((x, y - lift), P(col))
    return img


# ---------------------------------------------------------------- 歩く絵（4 コマ）
# 実物の写真（夜の雨の中を歩く人：横・背中）では、傘を持つ腕も荷物の腕も振らない。動くのは脚と体の上下だけで、
# 傘は頭とほぼ一緒に動く（ふちと頭の間がいつも同じ）。そこで：
# - 脚と上下：ふつうのルリの歩き（ruri.FRAMES の ("walk", view)）と同じ 4 コマ・同じ順。
# - 腕・手・J・体にかかる柄：立ち絵のまま振らない。上半身が上がるコマでは、上半身と一緒に上がる。
# - 傘（膜・ふち）と背中の奥の柄：絵はそのまま、置く位置を WALK_LIFT だけ上げる（Unity は Player/UmbrellaLayout.cs の写しを使う）。
#   傘だけ止めると、手と柄が 1 ドットずれるため。ランタンとネムの動きはここでは変えない。
# 上がり幅は LAYOUT の下の WALK_LIFT。


def walk_frames(d):
    """向き d の歩く 4 コマの体（16x32）。"""
    view = "side" if d in ("left", "right") else d
    lifts = tuple(lift for _, lift in ruri.FRAMES[("walk", view)])
    assert lifts == WALK_LIFT[d], (d, lifts)
    return [body_dir(d, rows, lift) for rows, lift in zip(ruri.frames("walk", d), lifts)]


def shaft_up():
    img = Image.new("RGBA", (16, 32), CLEAR)
    for p in SHAFT_UP:
        img.putpixel(p, P("stone4"))
    return img


# ---------------------------------------------------------------- 傘（L1）
# 形は見くらべの v2〜v6（Logs/ch2_work/umbrella/）で作った：ドーム（横 11・縦 6 の半楕円）の点を 14 度回して描き直した物
# （絵を回したのではないので 1 ドット＝1 ドット、光は左上のまま）。ここでは、できあがった画素を図にして持つ。
# 背中・左向きは、回す中心を鏡写しの位置に置き、反対へ 14 度回して作り直した（膜の明るい所は左上のまま）。
# 膜：a＝左上の明るい膜（fluff2）、b＝膜（stone6）
FILM_COL = {"a": "fluff2", "b": "stone6"}
# ふち・骨・頂点・水滴・柄：A＝ふちの光と水滴（moon3）、B＝頂点の上の石突き（stone7）、C＝ふち（stone6）、
# D＝骨（stone3）、E＝柄（stone4。体の絵の柄の続き。膜ごしに見えるので膜より手前のこの絵に入れる）、F＝ふちの右下（stone5）
FRAME_COL = {"A": "moon3", "B": "stone7", "C": "stone6", "D": "stone3", "E": "stone4", "F": "stone5"}

FILM = [
    ".........aaa..........",
    ".....aaaaaaaaaa.......",
    "....aaaaaaaaaaaaa.....",
    "..aaaaaaaaaaaaaaaab...",
    ".aaaaaaaaaaaaaaaabb...",
    "aaaaaaaaaaaaaaabbbbb..",
    "aaaaaaaaaaaaaabbbbbbb.",
    "aaaaaaaaaaaaabbbbbbbbb",
    "aaaaaaaaaaabbbbbbbbbbb",
    ".aaaaaaaaabbbbbbbbbbbb",
    ".aaaaaaabbbbbbbbbbbbbb",
    "..aaaaabbbbbbbbbbbbbbb",
    "..aaabbbbbbbbbbbbbbbbb",
    "....bbbbbbbbbbbbbbbbb.",
    "......bbbbbbbbbbbbbb..",
    "........bbbbbbbbbb....",
]
FRAME = [
    ".........AAA.B........",
    ".....AAAA...ABC.......",
    "....A.......DE.CC.....",
    "..AA.......DDED..CC...",
    ".A........D.E.D...C...",
    "A........D..E.A....C..",
    "........D...E.D.....C.",
    "A......D...E...D.....C",
    "A.....D....E...D.....C",
    ".A...A.....E...D.....C",
    ".A........E.....D.A..C",
    "..AD......E.....D.....",
    "..AA......E.....D....F",
    "....C.....D.A...D...F.",
    "......CC.D.......DFF..",
    "........CFFFFFFFFF....",
]

# 背中（画面左へ傾ける。20x16）。柄は頭の左上から頂点へ
FILM_UP = [
    "........aaa.........",
    ".....aaaaaaaaaa.....",
    "...aaaaaaaaaaaaa....",
    ".aaaaaaaaaaaaaaabb..",
    ".aaaaaaaaaaaaaabbbb.",
    "aaaaaaaaaaaaabbbbbbb",
    "aaaaaaaaaaaabbbbbbbb",
    "aaaaaaaaaaabbbbbbbbb",
    "aaaaaaaaabbbbbbbbbbb",
    "aaaaaaaabbbbbbbbbbb.",
    "aaaaaabbbbbbbbbbbbb.",
    "aaaaabbbbbbbbbbbbb..",
    "aaabbbbbbbbbbbbbbb..",
    "aabbbbbbbbbbbbbb....",
    ".bbbbbbbbbbbbb......",
    "..bbbbbbbbbb........",
]
FRAME_UP = [
    "......B.CCC.........",
    ".....ABC...CCCC.....",
    "...AA.ED.......C....",
    ".AA..DEDD.......CC..",
    ".A...D.E.D........C.",
    "A....A.E..D........C",
    "A....D.DE..D........",
    "A...D...E...D......F",
    "A...D...DE...D.....F",
    "A...D...DE....A...F.",
    "AA.D.....DE.......F.",
    "A..D.....DE.....DF..",
    "...D.....D.E....FF..",
    "A..D...A.D.E...F....",
    ".CD.......D.FF......",
    "..CCCCCFFFFF........",
]

# 右向き（画面右へ傾ける。正面より 1 ドット左）。柄は鼻の前から頂点へ
FILM_RIGHT = [
    ".........aaa..........",
    ".....aaaaaaaaaa.......",
    "....aaaaaaaaaaaaa.....",
    "..aaaaaaaaaaaaaaaab...",
    ".aaaaaaaaaaaaaaaabb...",
    "aaaaaaaaaaaaaaabbbbb..",
    "aaaaaaaaaaaaaabbbbbbb.",
    "aaaaaaaaaaaaabbbbbbbbb",
    "aaaaaaaaaaabbbbbbbbbbb",
    ".aaaaaaaaabbbbbbbbbbbb",
    ".aaaaaaabbbbbbbbbbbbbb",
    "..aaaaabbbbbbbbbbbbbbb",
    "..aaabbbbbbbbbbbbbbbbb",
    "....bbbbbbbbbbbbbbbbb.",
    "......bbbbbbbbbbbbbb..",
    "........bbbbbbbbbb....",
]
FRAME_RIGHT = [
    ".........AAA.B........",
    ".....AAAA...ABC.......",
    "....A.......DE.CC.....",
    "..AA.......DDED..CC...",
    ".A........D.E.D...C...",
    "A........D..E.A....C..",
    "........D..ED.D.....C.",
    "A......D...E...D.....C",
    "A.....D...ED...D.....C",
    ".A...A....ED...D.....C",
    ".A.......ED.....D.A..C",
    "..AD......D.....D.....",
    "..AA.....ED.....D....F",
    "....C....ED.A...D...F.",
    "......CC.E.......DFF..",
    "........CEFFFFFFFF....",
]

# 左向き（画面左へ傾ける）。右向きの鏡写しの位置で形を作り直した物で、膜の明るい所・ふちの光は左上のまま。右の 1 列は空き（縦横を偶数に）
FILM_LEFT = [
    ".........aaa..........",
    "......aaaaaaaaaa......",
    "....aaaaaaaaaaaaa.....",
    "..aaaaaaaaaaaaaaabb...",
    "..aaaaaaaaaaaaaabbbb..",
    ".aaaaaaaaaaaaabbbbbbb.",
    "aaaaaaaaaaaaabbbbbbbb.",
    "aaaaaaaaaaabbbbbbbbbb.",
    "aaaaaaaaaabbbbbbbbbbb.",
    "aaaaaaaabbbbbbbbbbbb..",
    "aaaaaaabbbbbbbbbbbbb..",
    "aaaaaabbbbbbbbbbbbb...",
    "aaaabbbbbbbbbbbbbbb...",
    "aaabbbbbbbbbbbbbb.....",
    "..bbbbbbbbbbbbb.......",
    "...bbbbbbbbbb.........",
]
FRAME_LEFT = [
    ".......B.CCC..........",
    "......ABC...CCCC......",
    "....AA.ED.......C.....",
    "..AA..DEDD.......CC...",
    "..A...D.E.D........C..",
    ".A....A.E..D........C.",
    "A.....D.DE..D.........",
    "A....D...E...D......F.",
    "A....D...E....D.....F.",
    "A....D...DE....A...F..",
    "A.A.D.....E........F..",
    "A...D.....DE.....DF...",
    "....D.....DE.....FF...",
    "AA..D...A.DE....F.....",
    "..CD.......E.FF.......",
    "...CCCCCFFFEF.........",
]

CANOPY = {
    "down": (FILM, FRAME),
    "up": (FILM_UP, FRAME_UP),
    "right": (FILM_RIGHT, FRAME_RIGHT),
    "left": (FILM_LEFT, FRAME_LEFT),
}


def grid(rows, colors):
    w = len(rows[0])
    img = Image.new("RGBA", (w, len(rows)), CLEAR)
    for y, r in enumerate(rows):
        assert len(r) == w, (y, r)
        for x, ch in enumerate(r):
            if ch != ".":
                img.putpixel((x, y), P(colors[ch]))
    return img


# ---------------------------------------------------------------- ランタンにとまったネム（N2「雨やどり」）
# 記号は nemu.py と同じ：W 前羽、V 後ろ羽と尾、F 白い毛、f 毛の影、a 触角、A 触角の先、C 赤茶の帯、y 黄、E 目、e 目のつや（左上）、b ほおの赤み。
# L はランタンの光が下から当たる羽のふち（glow3）。口は描かない。羽を肩から下ろし、すそはランタンのふたにかかる。
# 正面：こちらを向いて顔を見せる
NEMU_PERCH = [
    "A........A",
    ".a.FFFF.a.",
    "..aFFFFa..",
    ".FFFFFFFF.",
    ".FeEFFeEF.",
    ".FEEFFEEF.",
    ".CbFFFFbC.",
    "CCWFFFFWCC",
    "LWWWFFWWWL",
    "LWWWWWWWWL",
    ".LWWWWWWL.",
    "..LLVVLL..",
]
# 背中（U1。ルリと同じ向き）：羽を平たく開き、赤茶の帯が「へ」の字。頭は丸い毛のかたまり。触角は外へ
NEMU_PERCH_UP = [
    "A........A",
    ".a......a.",
    "..aFFFFa..",
    "..FFFFFF..",
    ".CFFFFFFC.",
    "CWCFFFFCWC",
    "WWWCffCWWW",
    "WyWWFFWWyW",
    "LWWWffWWWL",
    "LVWWFFWWVL",
    ".LVVffVVL.",
    "..LV..VL..",
]
# 右向き（S1「横顔」）：ルリと同じ向きに前を向く。丸い頭と 1 つの目、触角は前へ。羽はマントのように後ろ（左）へ下ろす。
# はじめは S2「ななめ」（顔をこちらへ向け、両目が見える）だったが、Unity で見たユーザーの希望で横顔にした（2026-12-15）。
# S2 の図は Logs/ch2_work/umbrella/umbrella_v6.py の "N3" と、このファイルの履歴にある。
# 横顔のはじめの図（目が頭のまん中）は、ユーザーに「正面を向いてる？ルリの方を見てない？」と言われた。
# 直し案 A・B・C（Logs/ch2_work/umbrella/nemu_side_v2.py）からユーザーが B を選んだ：
# 飛ぶ絵の右向き（nemu.sprite_side）と同じ頭。目は前から 2 ドット、ほおは目の下、触角は前と後ろへ 1 本ずつ。
NEMU_PERCH_RIGHT = [
    ".A.....aaA",
    "..a...a...",
    "...aFFFF..",
    "...FFFFFF.",
    "..CFFeEFF.",
    ".CWFFEEFF.",
    "CWWfFbFFF.",
    "WWWWfFFF..",
    "WWWWWFFf..",
    "LWWWWWFf..",
    ".LWWWWW...",
    "..LLVVL...",
]


def mirror_rows(rows):
    """左向きの図：右向きの図を反転してから陰影を付ける（光は左上のまま。ruri.py の左向きと同じやり方）。
    目は反転したまま（つやは右上の「Ee」）にする。つや（moon3）は白い毛にとけて見えず、黒目は L 字に見えるので、
    つやを左上に置き直すと L 字が右向きと同じ向きのままになり、ルリの方をふり返って見えた
    （ユーザー「目の L 字が逆向いても同じ向きになってる」2026-12-16）。黒目の太い側が進む向きに来るのが正しい。"""
    return [r[::-1] for r in rows]


NEMU_ROWS = {
    "down": NEMU_PERCH,
    "up": NEMU_PERCH_UP,
    "right": NEMU_PERCH_RIGHT,
    "left": mirror_rows(NEMU_PERCH_RIGHT),
}
PERCH_DIRECT = dict(nemu.SPRITE_DIRECT, L="glow3")


def nemu_perch(d="down"):
    return nemu.translucent(render(NEMU_ROWS[d], nemu.SPRITE_MATS, PERCH_DIRECT, nemu.STYLE))


DIRS = ("down", "up", "right", "left")


def make_all():
    items = {}
    for d in DIRS:
        film, frame = CANOPY[d]
        items[f"ruri_umb_idle_{d}_0"] = (("Characters", "Ruri"), body_dir(d))
        for i, im in enumerate(walk_frames(d)):
            items[f"ruri_umb_walk_{d}_{i}"] = (("Characters", "Ruri"), im)
        if d == "up":
            items["ruri_umb_shaft_up_0"] = (("Characters", "Ruri"), shaft_up())
        items[f"ruri_umb_frame_{d}_0"] = (("Characters", "Ruri"), grid(frame, FRAME_COL))
        items[f"ruri_umb_film_{d}_0"] = (("Characters", "Ruri"), grid(film, FILM_COL))
        items[f"nemu_perch_{d}_0"] = (("Characters", "Nemu"), nemu_perch(d))
    for name, (_, im) in items.items():
        assert im.width % 2 == 0 and im.height % 2 == 0, (name, im.size)   # STYLE.md 6：縦横は偶数
    return items


def build(save):
    """輪郭線が無いので clean_corners はかけない（人物と同じ）。build_ruri が Characters/Ruri を空にするので、それより後に呼ぶ。"""
    return {name: save(im, *folder, f"{name}.png") for name, (folder, im) in make_all().items()}
