"""第 2 章「雨の路地」の雨の絵。build.py から呼ぶ。

降る線・地面のはね・水たまりの雨の輪・軒先のしずく・雨どいの口の水・ぬれた石畳への灯りの映りこみ。

雨の降り方は決まり（ユーザーが確認用シーンで見て「B と C の間」に決めた。2026-12-13）：
1 画面 150 本・長さ 6〜7 ドット・傾き 下 3：横 1・1 秒に 250 ドット・暗がりでの濃さ 0.68（数字は Unity 側、
BlueNightSetup.Chapter2Alley.cs の AlleyRain）。傾き 5：2 は 6〜7 ドットの線では段の長さがふぞろいになるので、3：1。
試作の案 A・B・C の絵は消した（見本は Logs/ch2_work/rain/rain_v1.py）。

描き方（Tools/Art/STYLE.md）：
- 降る線は幅 1 ドット・明るい 1 色（moon2）。右下がり（上へ行くほど左へずれる）。傾きは絵のほうで描き、Unity では回さない。
  暗がりで暗く・灯りの中で明るく見えるのは、Unity の灯り（Light 2D、Sprite-Lit）に任せる（絵では塗り分けない）。
- はねは 3 コマ：1 点 → 左右上に 2 点 → 左右にもう 1 ドット広がった 2 点。
- 雨の輪は第 2 章の水たまり（ch2_puddle_*：night1・night4・night5・stone5）の上で見えるよう、水より明るい moon の色で描く。
  第 1 章の fx_ripple は最後のコマが night4 で、第 2 章の水と同じ色になって見えなかった。広がるほど色を落とし、
  最後のコマは輪を点線にして消えていくように見せる（半透明は使わない）。
- 軒先のしずく：軒のふちに 1 ドットの粒がぶら下がり、1 か所ずつ 2 ドットにふくらんで落ちる（縦 2 ドットの粒）。
- 雨どいの水：口の太さ（5 ドット）の 1/3〜1/2 ＝ 2 ドットの細い帯が短く落ち、地面で左右に小さく広がる。4 コマのくり返し。
  明るい 1 ドットが帯を下へ流れて、水が動いて見える。
- 映りこみ：Unity では「形のある灯り」（Light 2D の Sprite）の形として使う。灯りは石畳の色に掛け合わさるので、
  明るい石の面だけが明るくなり、暗い目地は暗いまま（写真のとおり）。形は手前へ細くなる縦の帯で、
  行をところどころ不規則に抜き、左右に 1 ドットずつゆらして、はしごやじゅうたんに見えないようにする。
- 色は演出用のパレット（effects）の中だけ。輪郭線は無い（線や点そのものが絵）。

見た写真（Tools/Art/STYLE.md 1。どれも Wikimedia Commons）：
- 夜の雨粒がはっきり見えるのは灯りの下だけで、そこでは短く明るい線や点。雨の線はみな同じ向き（rain_v1 のときの資料）。
- 「Raindrops falling on the roof - Flickr - mededeler.jpg」：屋根のふちに平たいしずくがほぼ等間隔に並び、1 つだけが涙の形にふくらむ。
- 「Water flows steadily from a gray downspout.jpg」：ふつうの雨では、水は口の下のふちに沿った細い帯（口の 1/3〜1/2）で、すぐ地面に着く。
- 「Fukuoka-jō Shiomi-yagura The amaochi …」：しずくは軒のふちの真下、壁から離れた 1 本の帯（雨落ち）に落ちる。
- ぬれた石畳に映る灯り（親のセッションが見た写真）：灯りの映る所だけが手前へ縦に伸びた淡い帯。石の面だけ明るく、目地は暗い。
- しずくが地面に落ちた瞬間のはねは、写真を見ていない（雨のはねと同じ絵を使う）。

書き出す絵（Assets/005_Textures/Effects/）。動かす絵・重ねる絵はどれも縦横を偶数ドットにそろえる（even() の説明）。
| ファイル | 大きさ | 役割 |
| --- | --- | --- |
| fx_rain_line_0 / fx_rain_line_1 | 2x6 / 4x8 | 降る線（長さ 6 / 7、傾き 下 3：横 1）。下の端が絵の右下の 1 ドット |
| fx_rain_splash_0〜2 | 6x2 | 地面のはね（3 コマ）。真ん中の点は左から 3 ドット目 |
| fx_rain_ripple_0〜3 | 16x8 | 大きい水たまりの雨の輪（4 コマ） |
| fx_rain_ripple_s_0〜3 | 10x6 | 小さい水たまりの雨の輪（4 コマ） |
| fx_rain_drip_0〜2 | 2x2 | 軒先のしずく：0 ぶら下がる粒（1 ドット）、1 ふくらんだ粒（2 ドット）、2 落ちる粒（2 ドット） |
| fx_rain_spout_0〜3 | 8x4 | 雨どいの口から落ちる水（4 コマのくり返し）。絵の左上＝雨どいの絵の (1, 78) |
| fx_rain_reflect_lamp | 8x40 | 防犯灯の映りこみの形（Light 2D の Sprite） |
| fx_rain_reflect_door | 6x24 | 裏口の灯りの映りこみの形（同上） |
"""

from PIL import Image

from palette import color

CLEAR = (0, 0, 0, 0)
DROP = color("moon", 2)

SLOPE = 3            # 下 3：横 1
LENGTHS = (6, 7)     # fx_rain_line_0, fx_rain_line_1


def _segments(length, slope, phase):
    """線を下から見たときの、同じ列に並ぶドットの数の並び。"""
    cols = [(i + phase) // slope for i in range(length)]
    return [cols.count(c) for c in sorted(set(cols))]


def _best_phase(length, slope):
    """段の長さがいちばんそろう位置（ずらし）を選ぶ。端に 1 ドットだけの段が出ると、線が「かぎ」に見えるため。
    段の無いまっすぐな線は傾いて見えないので避ける。そろい方が同じなら、いちばん短い段が長い方、次に上下で対称な方。"""
    def score(ph):
        seg = _segments(length, slope, ph)
        return (len(seg) == 1, max(seg) - min(seg), -min(seg), seg != seg[::-1])   # まっすぐ（段なし）は選ばない
    return min(range(slope), key=score)


def rain_line(length, slope):
    """幅 1 ドットの線。右下の端から上へ length ドット、slope ドットごとに 1 ドット左へ（段の位置は _best_phase）。"""
    phase = _best_phase(length, slope)
    w = (length - 1 + phase) // slope + 1
    im = Image.new("RGBA", (w, length), CLEAR)
    for i in range(length):
        im.putpixel((w - 1 - (i + phase) // slope, length - 1 - i), DROP)
    return im


def from_rows(rows, colors):
    h, w = len(rows), len(rows[0])
    im = Image.new("RGBA", (w, h), CLEAR)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), colors[ch])
    return im


def splash():
    c = {"a": color("moon", 2), "b": color("moon", 1), "c": color("moon", 0)}
    return [
        from_rows([".....", "..a.."], c),
        from_rows([".b.b.", "....."], c),
        from_rows([".....", "c...c"], c),
    ]


def ring(w, h, rx, ry, dashed=False):
    """(w x h) の中心に、横の半径 rx・縦の半径 ry の楕円の輪（1 ドット）。dashed なら 1 ドットおきに抜く。"""
    cx, cy = (w - 1) / 2, (h - 1) / 2

    def inside(x, y):
        return ((x - cx) / (rx + 0.5)) ** 2 + ((y - cy) / (ry + 0.5)) ** 2 <= 1.0

    pts = []
    for y in range(h):
        for x in range(w):
            if inside(x, y) and not all(inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                pts.append((x, y))
    if dashed:
        pts = [(x, y) for (x, y) in pts if x % 2 == 0]
    return pts


def ripple(w, h, radii):
    """4 コマの雨の輪。radii＝各コマの (rx, ry)。色は広がるほど落とし、最後は点線。"""
    cols = [color("moon", 2), color("moon", 1), color("moon", 1), color("moon", 0)]
    out = []
    for i, (rx, ry) in enumerate(radii):
        im = Image.new("RGBA", (w, h), CLEAR)
        for p in ring(w, h, rx, ry, dashed=(i == 3)):
            im.putpixel(p, cols[i])
        out.append(im)
    return out


def even(im, side="left"):
    """幅と高さを偶数にそろえる（透明な列を左か右、行を上に足す）。
    Unity の取り込みは Effects を「真ん中が基準」にするので、奇数の大きさだと基準が半ドットにずれ、
    動かしたときに線が 1 ドットずれた形（かぎの形）で描かれた（確認用シーンで見つけた。2026-12-13）。"""
    w, h = im.size
    out = Image.new("RGBA", (w + w % 2, h + h % 2), CLEAR)
    out.alpha_composite(im, (w % 2 if side == "left" else 0, h % 2))
    return out


def drips():
    """軒先のしずく（2x2）。粒は左の列に置く（Unity 側は絵の左下をふちの下の点に合わせる）。"""
    c = {"a": color("moon", 1), "b": color("moon", 2)}
    return [
        from_rows(["a.", ".."], c),      # 0 ぶら下がる粒（ふちのすぐ下に 1 ドット）
        from_rows(["a.", "b."], c),      # 1 ふくらんだ粒（下に光が集まる）
        from_rows(["b.", "a."], c),      # 2 落ちる粒（上が明るい）
    ]


def spout():
    """雨どいの口から落ちる水（8x4、4 コマ）。2 ドットの帯（列 3・4）が 3 行落ち、4 行目で左右に広がる。
    明るい 1 ドット（L）が帯を下へ流れる。広がりは 2 つの形を交互に。"""
    c = {"L": color("moon", 2), "M": color("moon", 1), "D": color("moon", 0)}
    return [
        from_rows(["...LM...", "...MM...", "...MM...", "..D..D.."], c),
        from_rows(["...MM...", "...ML...", "...MM...", ".D....D."], c),
        from_rows(["...MM...", "...MM...", "...LM...", "..D..D.."], c),
        from_rows(["...MM...", "...MM...", "...MM...", ".D.DD.D."], c),
    ]


def reflection(w, h, top_half, bottom_half, seed):
    """映りこみの形：上（灯りの足元）が太く、手前（下）へ細くなる縦の帯。
    行をところどころ不規則に抜き（手前ほど多く）、行ごとに左右へ 1 ドットゆらす（水面のゆらぎ。はしご・じゅうたんに見せない）。"""
    import random
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), CLEAR)
    cx = w // 2
    for y in range(h):
        if y > 1 and rnd.random() < (0.15 if y < h // 2 else 0.35):   # 抜けは不規則に（等間隔に抜くと、はしごに見える）
            continue
        half = round(top_half + (bottom_half - top_half) * y / (h - 1))
        shift = rnd.choice((-1, 0, 0, 1))
        for x in range(cx - half + shift, cx + half + shift):
            if 0 <= x < w:
                im.putpixel((x, y), color("moon", 3))
    return im


def make_all():
    out = {}
    for i, ln in enumerate(LENGTHS):
        out[f"fx_rain_line_{i}"] = even(rain_line(ln, SLOPE))             # 線の右下の端は絵の右下のまま
    for i, im in enumerate(splash()):
        out[f"fx_rain_splash_{i}"] = even(im)                              # 6x2：真ん中の点は左から 3 ドット目（幅/2）
    for i, im in enumerate(ripple(16, 7, [(1, 0), (3, 1), (5, 2), (7, 3)])):
        out[f"fx_rain_ripple_{i}"] = even(im)
    for i, im in enumerate(ripple(10, 5, [(0, 0), (2, 1), (3, 1), (4, 2)])):
        out[f"fx_rain_ripple_s_{i}"] = even(im)
    for i, im in enumerate(drips()):
        out[f"fx_rain_drip_{i}"] = im
    for i, im in enumerate(spout()):
        out[f"fx_rain_spout_{i}"] = im
    out["fx_rain_reflect_lamp"] = reflection(8, 40, 3, 1, "lamp")
    out["fx_rain_reflect_door"] = reflection(6, 24, 2, 1, "door")
    return out


def build(save):
    """線と点だけの絵なので clean_corners はかけない。"""
    return {name: save(im, "Effects", f"{name}.png") for name, im in make_all().items()}


if __name__ == "__main__":
    import os

    imgs = make_all()
    sheet = Image.new("RGBA", (16 * len(imgs) + 8, 48), color("night", 1))
    x = 4
    for im in imgs.values():
        sheet.alpha_composite(im, (x, 4))
        x += im.width + 4
    out = os.path.join(os.path.dirname(__file__), "..", "..", "Logs", "shots", "ch2", "rain_assets_v2.png")
    sheet.crop((0, 0, x, 48)).resize((x * 8, 384), Image.NEAREST).save(out)
    print(out)
