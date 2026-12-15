"""海斗の帽子が水たまりに落ちる場面の絵（第 2 章）。build.py から呼ぶ。

ユーザーが案 C を選んだ（2026-12-13。見せた画像 Logs/shots/ch2/kaito_cap_fall_v1.png）：
落ちた帽子は山を上に、つばは右手前。手前のふちに細い逆さの像を 1 行。試作は Logs/ch2_work/chars/cap_fall_v1.py。
仕上げの見せる画像は Logs/ch2_work/chars/cap_fall_v2.py → Logs/shots/ch2/kaito_cap_fall_v2.png・.gif。

描き方：輪郭線なし・光は左上（月明かり）・半透明なし。帽子の色は kaito.py の帽子と同じ（red0/red1/red2、白いベルト tee3）。
空中の 1 枚目（kaito_cap_fall_0）は、kaito.py が描く頭の上の帽子から画素をそのまま取り出す（ゲームの中の帽子と同じ画素）。

資料（cap_fall_v1.py の頭に詳しく）：置いた帽子は丸い山＋てっぺんのボタン＋平たいつば、つばの下は暗い。
水に浮く物のまわりの雨の輪は、物のところで切れる。逆さの像は手前のふちに細く出るだけ。

書き出す絵（Assets/005_Textures/ の下）
| ファイル | 大きさ | 役割 |
| --- | --- | --- |
| Characters/Kaito/kaito_cap_fall_0.png | 14x6 | 浮く：頭の上の帽子と同じ画素（後ろ向き。白いベルトと穴が手前） |
| Characters/Kaito/kaito_cap_fall_1.png | 14x8 | 傾く：時計回りに 25° ほど。ベルトの白が右下がり、つばの先が右下にのぞく |
| Characters/Kaito/kaito_cap_fall_2.png | 14x8 | 向きが変わる：落ちた形（つばは右）になり、まだ傾いてつばの先が上がっている |
| Characters/Kaito/kaito_cap_fall_3.png | 14x8 | 水の上：落ちた形（つばは右手前）で、水面の少し上 |
| Characters/Kaito/kaito_cap_puddle.png | 14x10 | 落ちた帽子（案 C）：水ぎわの光・つばの下の暗い水・手前の逆さの像を含む |
| Effects/fx_cap_splash_0〜2.png | 28x16 | 着水のしぶきと輪だけ（帽子は含まない。帽子と重なる画素は空けてあるので、前後の順はどちらでもよい） |
| Props/ch2_puddle_2.png（ch2_alley.py） | 40x16 | 帽子が落ちる大きめの水たまり |

大きさはどれも縦横とも偶数（2026-12-13 に直した。決まり「動かす演出の絵・重ねる絵は、縦横を偶数ドットにする」）。
奇数だと、取り込みの基準（Characters は足元まんなか、Effects は真ん中）が半ドットの位置になり、Unity の画面で
1 列ずれたり 1 ドット欠けたりした（kaito_cap_puddle 13x9 のつばの右先 (12, 5) が消えていた）。
描いた画素は変えず、右の列・下の行に透明を足しただけなので、絵の左上の位置（下の合わせ方の数字）は変わらない。

雨の輪（落ちたあとのくり返し）は、雨の仕組み（Rendering/RainEffect.cs）が水たまりに出す輪（Effects/fx_rain_ripple_*、ch2_rain.py）を使う。
ch2_puddle_2 では、帽子にかからない左の水面だけに出る設定（BlueNightSetup.Chapter2Alley.cs の AlleyRain）。
初めは第 1 章の fx_ripple_0〜3 を使う案だったが、第 2 章の水の色では最後のコマが見えなかったので使わない
（下の LAYOUT["ripple"]・TIMING["wait"・"ripple"] は v2 の見せる画像 cap_fall_v2.py を作り直すためだけに残してある）。

合わせ方（ドット。どれも絵の左上の点どうし。K＝海斗の絵 16x35 の左上、P＝水たまり ch2_puddle_2 の左上）
  P = K + (12, 27)                       水たまり：海斗の足元の右ななめ前（下の LAYOUT["puddle"]）
  kaito_cap_puddle  = P + (20, 2)        落ちた帽子（水ぎわの行 = 帽子の絵の 7 行目 → 水たまりの 9 行目）
  fx_cap_splash_*   = P + (14, -3)       しぶき（= 落ちた帽子の左上 + (-6, -5)）
  kaito_cap_fall_0  = K + (2, -4)        頭の上の帽子（K + (2, 1)）から 5 ドット浮く。髪の先とは 1 ドットあく
  kaito_cap_fall_1  = K + (12, 3)
  kaito_cap_fall_2  = K + (20, 13)
  kaito_cap_fall_3  = K + (30, 24)
Unity は絵の中心（または足元）が基準なので、C# では「左上のずれ＋絵の大きさの半分」を PPU 16 で割って使う。

コマの順と長さの目安（秒）
  0.8  立つ（kaito_idle_down_* 帽子あり。影が重なる瞬間まで）
  0.25 fall_0（ここで海斗は kaito_nocap_idle_down_* に替わる。帽子が一瞬止まって見える「ふわっ」）
  0.12 fall_1 → 0.12 fall_2 → 0.10 fall_3
  0.08 splash_0（帽子は kaito_cap_puddle に替わる）→ 0.10 splash_1 → 0.14 splash_2
  そのあと kaito_cap_puddle のまま（雨の輪は RainEffect が出す）
Unity の確認用シーン（Ch2_AlleyPreview、キー 8）で再生する部品 Rendering/CapFallPreview.cs に、LAYOUT と TIMING と同じ値を書いてある。
どちらかを変えたら、もう片方も同じに直すこと。
"""

from PIL import Image, ImageDraw

import kaito
from chara import P

CLEAR = (0, 0, 0, 0)

LAYOUT = {
    "puddle": (12, 27),        # K からの水たまりの左上
    "cap_puddle": (20, 2),     # P から
    "splash": (14, -3),        # P から
    "ripple": (3, 4),          # P から（fx_ripple_*。今は使わない：上の説明）
    "fall": [(2, -4), (12, 3), (20, 13), (30, 24)],   # K から
}
TIMING = {
    "stand": 0.8, "fall": [0.25, 0.12, 0.12, 0.10], "splash": [0.08, 0.10, 0.14],
    "wait": (1.0, 3.0), "ripple": [0.10, 0.12, 0.12, 0.14],   # wait・ripple は今は使わない（上の説明）
}

# ---------------------------------------------------------------- 記号 → 色
# 帽子：L 山の光（red2）  C 山（red1）  D 山の影（red0）  c ボタン（red2）
#       w ベルト（tee3）  v ベルトの影（tee1）  h 穴・内側の暗がり（hair0）
#       B つばの上の面（red1）  b つばのふちの光（red2）  d つばの影・裏（red0）
# 水：  ~ 水ぎわの光（moon1）  - 水ぎわの弱い光（night5）  n 帽子とつばの下の暗い水（night2：水たまりのふちと同じ色）
#       r 逆さの像（red0）
COL = {
    "L": "red2", "C": "red1", "D": "red0", "c": "red2",
    "w": "tee3", "v": "tee1", "h": "hair0",
    "B": "red1", "b": "red2", "d": "red0",
    "~": "moon1", "-": "night5", "n": "night2", "r": "red0",
}

# 落ちた帽子（案 C）。7 行目（~ の行）が水ぎわ。
CAP_PUDDLE = [
    "...LcC.......",   # 丸い山のてっぺんにボタン
    "..LCCCCC.....",
    ".LCCCCCCD....",
    ".LCCCCCDDbb..",   # つばの上の面：ふちに月明かり
    ".CCCCCDDBBBb.",
    ".hCCCDDdBBBBb",   # 左のすその穴（内側の暗がり）
    "wvDDDDddddddd",   # 白いベルトがのぞく。つばの厚み
    "-~-nnnnnnnnn.",   # 水ぎわ：左（光の側）だけ明るい線、右は帽子の影の暗い水
    ".rrrr..nnnn..",   # 手前のふちに映った山の逆さの像（1 行）。右はつばの下の暗い水の続き
]
WATERLINE = 7

# 空中の帽子（手で描く。回した絵をそのまま使うと光の向きまで回ってしまうので、光は左上のまま描く）
# 1：頭から外れて時計回りに 25° ほど傾く。山のてっぺんが右へ、下のふち（ベルトと穴）が右下がりの線になる。
#    つばは後ろ向きのまま、右下にのぞく（かぶっていた時の「右うしろにのぞくつば」と同じ側）。
FALL_1 = [
    "......Lc.....",
    "....LLCCC....",
    "..LLCCCCCC...",
    ".LCCCCCCCCD..",
    ".LCCCCCCCDD..",
    "..DhhCCCCDDd.",
    "...DwwhhDDDdd",
    ".....DwwwDdd.",
]
# 2：落ちながら向きが変わり、落ちた時と同じ「つばは右」の形になる。まだ少し傾いていて、つばの先が 2 ドット上がっている（反時計回りに 10° ほど）。
#    横から見た帽子の形（丸い山＋平たいつば）なので、小さくても帽子と読める。ベルトは左のすそ。
FALL_2 = [
    "...LcC.......",
    "..LCCCCC..bb.",
    ".LCCCCCCDbBBb",
    ".LCCCCCDDBBdd",
    ".CCCCCDDdBdd.",
    ".hCCCDDdd....",
    "wvDDDDdd.....",
]


def _img(rows, colors=COL):
    w = max(len(r) for r in rows)
    im = Image.new("RGBA", (w, len(rows)), CLEAR)
    for y, r in enumerate(rows):
        assert len(r) == w, (y, r)
        for x, ch in enumerate(r):
            if ch != ".":
                im.putpixel((x, y), P(colors[ch]))
    return im


def dry(rows):
    """水の記号を外した、帽子だけの図（空中のコマ）。"""
    return [r.translate(str.maketrans({"~": ".", "-": ".", "n": ".", "r": "."})) for r in rows][:WATERLINE]


def cap_from_head():
    """kaito.py の正面の帽子あり／なしの絵を比べて、頭の上の帽子だけを取り出す（14x6、K + (2, 1) にあった物）。
    穴からのぞいていた髪は、頭がもう無いので内側の暗がり（hair0）。両わきのもみあげ（k）は外し、
    つばの手前の k は つばの色（red0）でうめる。"""
    a = kaito.frames("idle", "down", "cap")[0]
    b = kaito.frames("idle", "down", "nocap")[0]
    out = Image.new("RGBA", (14, 6), CLEAR)
    for y in range(1, 7):
        for x in range(2, 16):
            pa = a.getpixel((x, y))
            if pa[3] == 0:
                continue
            if pa == b.getpixel((x, y)):
                if y == 5:          # 穴の行（髪がのぞいていた所）
                    out.putpixel((x - 2, y - 1), P("hair0"))
                continue
            out.putpixel((x - 2, y - 1), pa)
    out.putpixel((0, 5), CLEAR)        # 左のもみあげ
    out.putpixel((11, 5), P("red0"))   # つばの手前のもみあげ → つば
    return out


# ---------------------------------------------------------------- しぶき（27x16。左上 = 落ちた帽子の左上 + (-6, -5)）
SPLASH_W, SPLASH_H = 27, 16
SPLASH_OFF = (6, 5)   # しぶきの絵の中での、落ちた帽子の左上


def _puddle_water_mask():
    """しぶきの絵の座標で、水たまり ch2_puddle_2 の水（ふちを含む）がある所。輪は水の外に出さない。"""
    import ch2_alley
    rows = ch2_alley.PUDDLE_3
    px, py = LAYOUT["splash"]
    def inside(x, y):
        gx, gy = x + px, y + py
        return 0 <= gy < len(rows) and 0 <= gx < len(rows[0]) and rows[gy][gx] != "."
    return inside


def splash_frames():
    """着水のしぶき 3 コマ。帽子は含まない（帽子の画素と重なる所は空ける）。
    0：低い王冠の形に粒がはねる＋水ぎわのすぐ外に明るい輪（moon2）
    1：粒が外へ落ちる＋輪が広がる（night5）
    2：輪がさらに広がって、とぎれとぎれに消える（night5 を 3 列おきに欠く）。粒は水面に落ちて点が残る"""
    inside = _puddle_water_mask()
    cap = _img(CAP_PUDDLE)
    ox, oy = SPLASH_OFF
    wl = oy + WATERLINE            # 水ぎわの行
    L, R = ox - 1, ox + 13         # 帽子の左右のすぐ外
    specs = [
        ([(L - 1, wl - 1, R + 1, wl + 2)], "moon2", 0,
         {"moon1": [(L - 1, wl - 3), (L - 2, wl - 5), (R + 1, wl - 3), (R + 2, wl - 5), (ox + 6, wl - 10)],
          "moon2": [(L - 2, wl - 4), (R + 1, wl - 4)]}),
        ([(L - 3, wl - 2, R + 2, wl + 3)], "night5", 0,
         {"moon1": [(L - 4, wl - 3), (R + 3, wl - 3), (ox + 6, wl - 8)]}),
        ([(L - 5, wl - 3, R + 4, wl + 4)], "night5", 3,
         {"moon1": [(L - 5, wl), (R + 4, wl)]}),
    ]
    frames = []
    for boxes, col, gaps, drops in specs:
        im = Image.new("RGBA", (SPLASH_W, SPLASH_H), CLEAR)
        ring = Image.new("RGBA", im.size, CLEAR)
        for box in boxes:
            ImageDraw.Draw(ring).ellipse(box, outline=P(col))
        for y in range(SPLASH_H):
            for x in range(SPLASH_W):
                if ring.getpixel((x, y))[3] and inside(x, y) and not (gaps and x % gaps == 0):
                    im.putpixel((x, y), P(col))
        for c, pts in drops.items():
            for (x, y) in pts:
                if 0 <= x < SPLASH_W and 0 <= y < SPLASH_H:
                    im.putpixel((x, y), P(c))
        # 帽子（水ぎわ・像を含む）と重なる画素は空ける
        for y in range(cap.height):
            for x in range(cap.width):
                if cap.getpixel((x, y))[3]:
                    im.putpixel((ox + x, oy + y), CLEAR)
        frames.append(im)
    return frames


def even(im):
    """縦横を偶数にする：右の列・下の行に透明を足す（描いた画素と左上の位置は変えない）。"""
    w, h = im.width + im.width % 2, im.height + im.height % 2
    if (w, h) == im.size:
        return im
    out = Image.new("RGBA", (w, h), CLEAR)
    out.paste(im, (0, 0))
    return out


def make_all():
    """名前 → (フォルダ, 絵)。どれも縦横を偶数にしてから書き出す（even）。"""
    items = {}
    fall = [cap_from_head(), _img(FALL_1), _img(FALL_2), _img(dry(CAP_PUDDLE))]
    for i, im in enumerate(fall):
        items[f"kaito_cap_fall_{i}"] = (("Characters", "Kaito"), even(im))
    items["kaito_cap_puddle"] = (("Characters", "Kaito"), even(_img(CAP_PUDDLE)))
    for i, im in enumerate(splash_frames()):
        items[f"fx_cap_splash_{i}"] = (("Effects",), even(im))
    return items


def build(save):
    """輪郭線が無いので clean_corners はかけない（人物と同じ）。"""
    out = {}
    for name, (folder, im) in make_all().items():
        out[name] = save(im, *folder, f"{name}.png")
    return out
