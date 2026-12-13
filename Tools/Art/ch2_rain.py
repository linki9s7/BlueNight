"""第 2 章「雨の路地」の雨の絵（降る線・地面のはね・水たまりの雨の輪）。build.py から呼ぶ。

いまは「選ぶための試作」：案 A・B・C と「B と C の間」の線をすべて書き出し、Unity の確認用シーン（Ch2_AlleyPreview）で
キーで切り替えて見比べる。選ばれなかった案の線は、あとで消す。案の数字は Logs/ch2_work/rain/rain_v1.py の見本と同じ（ユーザーは B か C に絞った。2026-12-13）。
「B と C の間」の傾きは B と同じ 3：1。5：2 は 5〜7 ドットの線では段の長さが 3・2・… とふぞろいになり、線がゆがんで見えるため。

描き方（Tools/Art/STYLE.md）：
- 降る線は幅 1 ドット・明るい 1 色（moon2）。右下がり（上へ行くほど左へずれる）。傾きは絵のほうで描き、Unity では回さない。
  暗がりで暗く・灯りの中で明るく見えるのは、Unity の灯り（Light 2D、Sprite-Lit）に任せる（絵では塗り分けない）。
- はねは 3 コマ：1 点 → 左右上に 2 点 → 左右にもう 1 ドット広がった 2 点。
- 雨の輪は第 2 章の水たまり（ch2_puddle_*：night1・night4・night5・stone5）の上で見えるよう、水より明るい moon の色で描く。
  第 1 章の fx_ripple は最後のコマが night4 で、第 2 章の水と同じ色になって見えなかった。広がるほど色を落とし、
  最後のコマは輪を点線にして消えていくように見せる（半透明は使わない）。
- 色は演出用のパレット（effects）の中だけ。輪郭線は無い（線や点そのものが絵）。

見た写真（rain_v1 のときの資料。Tools/Art/STYLE.md 1）：夜の雨粒がはっきり見えるのは灯りの下だけで、そこでは短く明るい線や点。
灯りの外ではほぼ見えない。雨の線はみな同じ向き。

書き出す絵（Assets/005_Textures/Effects/）
| ファイル | 大きさ | 役割 |
| --- | --- | --- |
| fx_rain_a_4 / fx_rain_a_5 | 2x4 / 2x6 | 案 A の線（傾き 下 4：横 1） |
| fx_rain_b_5 / fx_rain_b_6 / fx_rain_b_7 | 2x6 / 2x6 / 4x8 | 案 B の線（下 3：横 1）。「B と C の間」は b_6・b_7 を使う |
| fx_rain_c_6 / fx_rain_c_7 | 4x6 / 4x8 | 案 C の線（下 2：横 1） |
| fx_rain_splash_0〜2 | 6x2 | 地面のはね（3 コマ） |
| fx_rain_ripple_0〜3 | 16x8 | 大きい水たまりの雨の輪（4 コマ） |
| fx_rain_ripple_s_0〜3 | 10x6 | 小さい水たまりの雨の輪（4 コマ） |
大きさはどれも偶数にそろえてある（透明な行・列を左と上に足す。even() の説明）。
線の絵は、下の端が絵の右下の 1 ドット。Unity 側（RainEffect）は「着く点」に絵の右下の画素を合わせる。
"""

from PIL import Image

from palette import color

CLEAR = (0, 0, 0, 0)
DROP = color("moon", 2)

# 案ごとの線：(傾き, 長さの一覧)
PLANS = {"a": (4, (4, 5)), "b": (3, (5, 6, 7)), "c": (2, (6, 7))}   # b_7 は「B と C の間」用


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


def make_all():
    out = {}
    for key, (slope, lengths) in PLANS.items():
        for ln in lengths:
            out[f"fx_rain_{key}_{ln}"] = even(rain_line(ln, slope))       # 線の右下の端は絵の右下のまま
    for i, im in enumerate(splash()):
        out[f"fx_rain_splash_{i}"] = even(im)                              # 6x2：真ん中の点は左から 3 ドット目（幅/2）
    for i, im in enumerate(ripple(16, 7, [(1, 0), (3, 1), (5, 2), (7, 3)])):
        out[f"fx_rain_ripple_{i}"] = even(im)
    for i, im in enumerate(ripple(10, 5, [(0, 0), (2, 1), (3, 1), (4, 2)])):
        out[f"fx_rain_ripple_s_{i}"] = even(im)
    return out


def build(save):
    """線と点だけの絵なので clean_corners はかけない。"""
    return {name: save(im, "Effects", f"{name}.png") for name, im in make_all().items()}


if __name__ == "__main__":
    import os

    imgs = make_all()
    sheet = Image.new("RGBA", (16 * len(imgs) + 8, 16), color("night", 1))
    x = 4
    for im in imgs.values():
        sheet.alpha_composite(im, (x, 4))
        x += im.width + 4
    out = os.path.join(os.path.dirname(__file__), "..", "..", "Logs", "shots", "ch2", "rain_assets_v1.png")
    sheet.crop((0, 0, x, 16)).resize((x * 8, 128), Image.NEAREST).save(out)
    print(out)
