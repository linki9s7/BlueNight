"""傘をさしたルリ（第 2 章の雨の路地）の正面・立ち 1 枚と、ランタンのふたにとまったネム。build.py から呼ぶ。

ユーザーが選んだ形（2026-12-14。見くらべの絵は Logs/ch2_work/umbrella/ の v1〜v4 と Logs/shots/ch2/umbrella_v*.png）：
- 傘は L1：透明なビニール傘を、ランタンの側（画面右）へ 14 度ほど傾けてさす。3 回目に 2 ドット上げた高さ。
- 膜は C：左上が明るい膜（fluff2）と、右下の膜（stone6）。絵は不透明な画素だけで描き、Unity の SpriteRenderer の色で 30% に透かす（見本では 50% を選んだが、Unity で見たユーザーが 30% に決めた。2026-12-15）。
- 腕は H1「ひじを曲げて胸の前」：二の腕は袖の下にたれ、ひじは体の横、短い前腕で胸のまんなか（マフラーの左）の手へ。
  手は 2x2（左上が明るい肌）。手の下に白い J の持ち手（右に暗いふち）。柄は手の右上からあごの下の髪を通ってネムの後ろへ抜け、傘の頂点へ。
- ネムは N2「雨やどり」：雨のあいだは飛ばずに、ランタンのふたの上に止まる。羽を肩から下ろし、こちらを向いて顔（大きな目・触角）を見せる。

資料：ビニール傘の写真（骨 8 本・透明な膜・ふちの白い光・柄は細い芯で持ち手は J）、とまっているオオミズアオ（Actias aliena）の写真
（羽は淡い黄緑で大きく開く・前羽の前のふちの赤茶の帯が一直線・白い毛の体・黄色い羽毛の触角・尾は 2 本そろって下へ）。
実物のオオミズアオはとまると背中を見せるが、ここでは「こちらを向いて顔を見せる」形にしている（ユーザーが了承した、わざとの違い）。

描き方：輪郭線なし・光は左上（月明かり）。ルリの体は ruri.py の正面の立ち絵（ruri.compose）に、腕・手・持ち手・柄だけを描き足す。
顔・目・2 つの寝ぐせ（猫の耳のような髪。チャームポイント）は変えない。半透明はネムの羽の膜（215、飛ぶ絵と同じ）だけ。

書き出す絵（Assets/005_Textures/Characters/ の下。どれも足元まんなかが基準で、縦横は偶数）
| ファイル | 大きさ | 役割 |
| --- | --- | --- |
| Ruri/ruri_umb_idle_down_0.png | 16x32 | ルリの体（H1 の腕・手・J・体にかかる柄）。ふつうのルリの絵と同じ大きさ・同じ基準 |
| Ruri/ruri_umb_frame_down_0.png | 22x16 | 傘のふち・骨・頂点・水滴と、体の外の柄（不透明） |
| Ruri/ruri_umb_film_down_0.png | 22x16 | 傘の膜（不透明な画素だけ。Unity で色の不透明度 0.3） |
| Nemu/nemu_perch_down_0.png | 10x12 | ランタンにとまったネム（羽の膜は 215） |

合わせ方（ドット。R＝ルリの絵 16x32 の左上。足元＝R + (8, 32)）。下の LAYOUT と同じ値を Rendering/UmbrellaPreview.cs に書いてある。
  ランタン（Props/lantern.png 8x12）の左上 = R + (11, 14)  → 足元から (+7, 6 上)。Lantern.cs の handOffsetDown (0.42, 0.35) を 1 ドットに丸めた位置
  ネム            の左上 = R + (12, 7)   → 足元から (+9, 13 上)
  傘（ふち・膜）    の左上 = R + (6, -9)   → 足元から (+9, 25 上)
並び（ルリの SortingGroup の中の番号）：体 0 → ランタン 1 → ネム 2 → 膜 20 → ふち 21。
傘はルリの頭より手前（頭の上の右寄りにかぶさる。目と寝ぐせには骨・ふちを置いていない）。
"""

from PIL import Image

import nemu
import ruri
from chara import P, render

CLEAR = (0, 0, 0, 0)

LAYOUT = {
    "lantern": (11, 14),    # R からのランタンの左上
    "nemu": (12, 7),        # R から
    "canopy": (6, -9),      # R から（膜とふちは同じ位置・同じ大きさ）
    "order": {"body": 0, "lantern": 1, "nemu": 2, "film": 20, "frame": 21},
    "film_alpha": 0.5,      # C（ユーザーの選択）。見くらべの B は 0.3
}

# ---------------------------------------------------------------- ルリの体（H1）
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


def body():
    rows = [list(r) for r in ruri.compose("down", "stand", 0)]
    for (x, y, ch) in ARM_EDITS:
        rows[y][x] = ch
    img = ruri.to_image(["".join(r) for r in rows])
    for pts, col in ((SHAFT, "stone4"), (HANDLE, "stone7"), (HANDLE_CURL, "stone6"), (HANDLE_EDGE, "stone3")):
        for p in pts:
            img.putpixel(p, P(col))
    return img


# ---------------------------------------------------------------- 傘（L1）
# 形は見くらべの v2〜v4（Logs/ch2_work/umbrella/）で作った：ドーム（横 11・縦 6 の半楕円）の点を 14 度回して描き直した物
# （絵を回したのではないので 1 ドット＝1 ドット、光は左上のまま）。ここでは、できあがった画素を図にして持つ。
# 膜：a＝左上の明るい膜（fluff2）、b＝膜（stone6）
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
FILM_COL = {"a": "fluff2", "b": "stone6"}
# ふち・骨・頂点・水滴・柄：A＝ふちの光と水滴（moon3）、B＝頂点の上の石突き（stone7）、C＝ふち（stone6）、
# D＝骨（stone3）、E＝柄（stone4。体の絵の柄の続き）、F＝ふちの右下（stone5）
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
FRAME_COL = {"A": "moon3", "B": "stone7", "C": "stone6", "D": "stone3", "E": "stone4", "F": "stone5"}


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
# 記号は nemu.py と同じ：W 前羽、V 後ろ羽と尾、F 白い毛、a 触角、A 触角の先、C 赤茶の帯、E 目、e 目のつや（左上）、b ほおの赤み。
# L はランタンの光が下から当たる羽のふち（glow3）。口は描かない。羽を肩から下ろし、すそはランタンのふたにかかる。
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
PERCH_DIRECT = dict(nemu.SPRITE_DIRECT, L="glow3")


def nemu_perch():
    return nemu.translucent(render(NEMU_PERCH, nemu.SPRITE_MATS, PERCH_DIRECT, nemu.STYLE))


def make_all():
    items = {
        "ruri_umb_idle_down_0": (("Characters", "Ruri"), body()),
        "ruri_umb_frame_down_0": (("Characters", "Ruri"), grid(FRAME, FRAME_COL)),
        "ruri_umb_film_down_0": (("Characters", "Ruri"), grid(FILM, FILM_COL)),
        "nemu_perch_down_0": (("Characters", "Nemu"), nemu_perch()),
    }
    for name, (_, im) in items.items():
        assert im.width % 2 == 0 and im.height % 2 == 0, (name, im.size)   # STYLE.md 6：縦横は偶数
    return items


def build(save):
    """輪郭線が無いので clean_corners はかけない（人物と同じ）。build_ruri が Characters/Ruri を空にするので、それより後に呼ぶ。"""
    return {name: save(im, *folder, f"{name}.png") for name, (folder, im) in make_all().items()}
