"""ドット絵の点検と、輪郭の段差のダブりを取る clean_corners。

使い方（リポジトリのルートで）:
    python3 Tools/Art/pixel_check.py        # Assets/005_Textures の全 PNG を点検し、Tools/Art/report/ に記録する

点検すること（Tools/Art/STYLE.md のルール）
- ダブり（重複ドット）：輪郭線の段差で 2 ドットが重なる所（L 字の角）。clean_corners で取れる数を数える。目安 10 以下。
- バンディング：幅 1 ドットの色の帯が、両側の別の色に挟まれて平行に続く所（輪郭の内側 1 列の影もこれ）。3 ドット以上続くものを数える。
- 浮いたアンチエイリアス：同じ色の仲間が周りに無い、ぽつんとした中間色のドット。
- ディザリング：市松模様のドットの割合。ノイズ：周りに同じ色が無い孤立したドットの割合（面がザラつく原因）。
- 光の向き：同じ系統の色の「暗い色」が「明るい色」より右下にあるか（光はどの向きの絵でも画面の左上から）。
- パレット：マップ・用途ごとの専用パレットだけを使っているか。
"""

import json
import os
import sys
from collections import Counter

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import MAP_PALETTES, OUTLINE_COLORS, RAMPS, hex_to_rgba  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "Assets", "005_Textures")
REPORT = os.path.join(ROOT, "Tools", "Art", "report")
DOUBLES_LIMIT = 10

# 目で確かめて「直さなくてよい」と決めたもの（ファイル名の頭 → 理由）。点検の数字は残し、レポートに理由を並べて書く。
REVIEWED = {
    "Characters/Ruri/": "v0.16（輪郭線なし・月明かりの縁取り）：目・ほおの赤み・天使の輪・前髪のすき間・すそのレース・ギャザーの線は形の細部で、"
                        "陰影の帯や AA ではない。1 ドット幅の腕・脚は、光の側（画面左）を明るい肌、反対側を影の肌にしている",
    "Characters/Ruri/ruri_walk_right": "光の向き（肌・ワンピース）：奥の脚を暗くしているのは奥行き。横向きは背中側に髪がかかるので、"
                                       "ワンピースの縁の光がすその左下だけに出て、系統の重心では逆に見える（形ごとに左上の光を確認済み）",
    "Characters/Ruri/ruri_run_right": "光の向き：walk_right と同じ（奥の脚・腕の振り・背中側の髪）",
    "Characters/Ruri/ruri_idle_right": "光の向き：横向きは背中側に髪がかかり、ワンピースの縁の光がすその左下だけに出る（walk_right と同じ）",
    "Characters/Ruri/ruri_inspect_right": "光の向き：idle_right と同じ",
    "Characters/Ruri/ruri_hang_right": "光の向き：idle_right と同じ",
    "Characters/Ruri/ruri_place_right": "光の向き：idle_right と同じ",
    "Faces/face_ruri": "瞳は上が濃く下が明るい（目の中の照り返し。陰影の向きではない）",
    "Characters/Grandma/": "v0.16（輪郭線なし）：目・ほお・口・組んだ手は形の細部。光の向き（茶）：杖は体の右側（影の側）なので暗い色の 1 ドットの線",
    "Characters/Keeper/": "v0.16（輪郭線なし）：めがね・口ひげ・頭のつやは形の細部。光の向き：縁の月明かりは左の縁に縦に並び、"
                          "影は右下にかたまるので、系統の重心では逆に見える（部品ごとに左上の光を確認済み）",
    "Characters/Cat/": "v0.16（輪郭線なし）：光る目・鼻・白い胸と足先は形の細部",
    "Title/title_bg": "一枚絵：明るい星の十字形・月の欠けの先は模様。光の向きは、月（光源）・星・街灯の光のたまりが入るので系統の重心では判断できない。"
                      "v0.17 の描きこみ：バンディングの帯は、手すりの 2 本の棒・防音壁と床の側面・屋根のふち・空と光の段の境目の網点・"
                      "海のさざ波（どれも形として平行な線）",
    "Title/title_car": "車の光は 3 ドットの光の点（ノイズではない）",
    "UI/": "アイコンの中の絵（ランタン・虫めがね・しおり）は 1 ドットの線の絵で、陰影の帯ではない",
    "Characters/Shadows/": "光の向き：逃げた影の水色のふちは影そのものが光っている色で、陰影ではない",
    "Interior/": "家具の細部（帳面の文字・振り子・ランプのほや・腰かけの脚・壁のひび）は形の線・模様",
    "Interior/shelf_lamps": "品物が何種類も並ぶ棚なので 12 色（ユーザーが 3 回目の案を承認、2026-11-18）。",
    "Effects/": "演出（光の輪・つぶ・波紋・小さな蛾）は点や輪そのものが絵で、陰影ではない",
    "Home/": "ルリの家：窓のカーテン・高架道路の灯り、冷蔵庫の戸の境目と取っ手、ふとんの縫い目、椅子の脚は形の線。"
             "光の向き：机の目覚まし・冷蔵庫の取っ手（左寄りの小物）は陰影ではない",
    "Faces/": "目・口・めがね・口ひげなどの顔の細部（形の線）は陰影の帯ではない。v0.16 の顔は輪郭線が無いので、"
              "目やめがねのふちの紺が「輪郭の段差」として数えられることがある（ダブりではない）",
    "Characters/Nemu/": "v0.17（4 方向・丸い頭と大きな目）：前羽の赤茶の帯・目玉模様・おなかの節・目とほおは模様・形。"
                        "光の向き：外へふくらむ細い尾は 1 ドット幅で全部が縁の光になり、下のほうに明るい色が集まる",
    "Faces/face_nemu": "目玉模様の縁・羽の筋・触角の羽毛・前羽の帯は模様。羽のふちの明るい線は光が透けた縁（月明かりの縁取り）で、"
                       "輪郭の内側の帯ではない。光の向き：尾の縁の光が下にある（Characters/Nemu と同じ）",
    "Props/puddle_moon": "光の向き：水面の揺らぎ（明るい線）は映り込みで、陰影ではない",
    "Buildings/": "光の向き：建物は屋根・壁・窓・基礎で素材が違い、系統全体の重心では判断できない（部品ごとに左上の光を確認済み）。"
                  "窓の明かりは光源なので陰影の向きとは関係ない",
    "Props/a_sign": "黒板のチョークの線は模様",
    "Props/mailbox": "差し入れ口の上の明るい点はつやの模様",
    "Props/pot_plant": "花の 1 ドットは模様（AA ではない）",
    "Tiles/manhole": "ふたの格子は模様",
    "Props/power_pole": "光の向き：足元の黄色と黒の巻き標識はしま模様で、陰影ではない",
    "Props/lantern_stand": "金属の三脚（M2、ユーザーが承認、2026-11-18）：脚・フック・横の支えは 1 ドット幅の線（帯ではない）。"
                           "棒の先・脚の先の黒い点は部品の形（AA ではない）。光の向き（stone）：いちばん暗い色は上の黒い金具と脚の先の黒で、"
                           "陰影ではなく素材の色（脚は左が明るく右が暗い）",
    "Props/gate_lamp": "門柱灯（B3、ユーザーが承認、2026-11-18）：笠の上の面と正面の 1 行ずつ・ガラスの段は形（帯ではない）。"
                       "光の向き（stone）：いちばん暗い色は上の黒っぽい金属のかさと台の輪で、陰影ではなく素材の色（柱は左が明るく右 2 列が影）",
}


def reviewed_note(rel):
    return " ／ ".join(note for prefix, note in REVIEWED.items() if rel.startswith(prefix))


RAMP_OF = {}
for _ramp, _colors in RAMPS.items():
    for _i, _h in enumerate(_colors):
        RAMP_OF[hex_to_rgba(_h)[:3]] = (_ramp, _i)


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


class Grid:
    def __init__(self, img, outline=None):
        self.img = img.convert("RGBA")
        self.w, self.h = self.img.size
        self.px = self.img.load()
        outline = OUTLINE_COLORS if outline is None else outline
        self.outline = {hex_to_rgba(c)[:3] for c in outline}

    def color(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            r, g, b, a = self.px[x, y]
            return None if a == 0 else (r, g, b)
        return None

    def is_outline(self, x, y):
        c = self.color(x, y)
        return c is not None and c in self.outline


# ---------------------------------------------------------------- ダブりと clean_corners

def _arm(g, x, y, dx, dy):
    n = 0
    while g.is_outline(x + dx * (n + 1), y + dy * (n + 1)):
        n += 1
    return n


def find_double(g, x, y):
    """(x, y) が輪郭の L 字の角（段差のダブり）なら True。長い辺どうしの直角の角（箱の角）は意図した角として残す。"""
    if not g.is_outline(x, y):
        return False
    hs = [d for d in (-1, 1) if g.is_outline(x + d, y)]
    vs = [d for d in (-1, 1) if g.is_outline(x, y + d)]
    if len(hs) != 1 or len(vs) != 1:
        return False
    dx, dy = hs[0], vs[0]
    if g.is_outline(x + dx, y + dy):
        return False  # 2x2 のかたまりは別扱い
    if _arm(g, x, y, dx, 0) >= 3 and _arm(g, x, y, 0, dy) >= 3:
        return False
    return True


def clean_corners(img, outline=None):
    """輪郭の段差のダブりを取る。取った点は、周りで多い色（外側なら透明、内側なら塗りの色）で埋める。(新しい画像, 取った数) を返す。"""
    g = Grid(img.convert("RGBA").copy(), outline)
    removed = 0
    changed = True
    while changed:
        changed = False
        for y in range(g.h):
            for x in range(g.w):
                if not find_double(g, x, y):
                    continue
                around = []
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < g.w and 0 <= ny < g.h and not g.is_outline(nx, ny):
                        around.append(g.px[nx, ny] if g.px[nx, ny][3] else (0, 0, 0, 0))
                    elif not (0 <= nx < g.w and 0 <= ny < g.h):
                        around.append((0, 0, 0, 0))
                g.px[x, y] = Counter(around).most_common(1)[0][0] if around else (0, 0, 0, 0)
                removed += 1
                changed = True
    return g.img, removed


def count_doubles(img, outline=None):
    return clean_corners(img, outline)[1]


# ---------------------------------------------------------------- そのほかの点検

def banding(g):
    """
    バンディング：幅 1 ドットの帯が別の 2 色に挟まれて 3 ドット以上続き、
    (a) 輪郭線に沿っている（輪郭の内側 1 列の影など）か、(b) 段差になって斜めに続いている所。
    箱の棚板のような、輪郭に接しないまっすぐな線は「線」として数えない。(帯の数, ドット数, 帯の色の例)
    """
    marked, touches_outline = set(), set()
    for y in range(g.h):
        for x in range(g.w):
            b = g.color(x, y)
            if b is None or b in g.outline:
                continue
            for dx, dy in ((1, 0), (0, 1)):
                a, c = g.color(x + dx, y + dy), g.color(x - dx, y - dy)
                if a is None or c is None:
                    continue
                if a != b and c != b and a != c:
                    marked.add((x, y))
                    if a in g.outline or c in g.outline:
                        touches_outline.add((x, y))
    seen, segments, pixels, colors = set(), 0, 0, Counter()
    for p in marked:
        if p in seen:
            continue
        stack, comp = [p], []
        seen.add(p)
        while stack:
            q = stack.pop()
            comp.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    r = (q[0] + dx, q[1] + dy)
                    if r in marked and r not in seen and g.color(*r) == g.color(*p):
                        seen.add(r)
                        stack.append(r)
        xs, ys = {q[0] for q in comp}, {q[1] for q in comp}
        stepped = len(xs) > 1 and len(ys) > 1
        along_outline = sum(1 for q in comp if q in touches_outline) >= 3
        if len(comp) >= 3 and (stepped or along_outline):
            segments += 1
            pixels += len(comp)
            colors["#%02x%02x%02x" % g.color(*p)] += len(comp)
    return segments, pixels, [c for c, _ in colors.most_common(3)]


def isolated(g):
    """(浮いたアンチエイリアスの候補, ノイズの点) の数。"""
    floating = noise = 0
    for y in range(g.h):
        for x in range(g.w):
            c = g.color(x, y)
            if c is None or c in g.outline:
                continue
            n8 = [g.color(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            if c in n8:
                continue
            noise += 1
            n4 = [k for k in (g.color(x - 1, y), g.color(x + 1, y), g.color(x, y - 1), g.color(x, y + 1)) if k is not None]
            if len(set(n4)) >= 2:
                lums = [luminance(k) for k in n4]
                if min(lums) < luminance(c) < max(lums):
                    floating += 1
    return floating, noise


def dithering(g):
    count = opaque = 0
    for y in range(g.h):
        for x in range(g.w):
            c = g.color(x, y)
            if c is None:
                continue
            opaque += 1
            n4 = {g.color(x - 1, y), g.color(x + 1, y), g.color(x, y - 1), g.color(x, y + 1)}
            d4 = {g.color(x - 1, y - 1), g.color(x + 1, y - 1), g.color(x - 1, y + 1), g.color(x + 1, y + 1)}
            if len(n4) == 1 and None not in n4 and c not in n4 and d4 == {c}:
                count += 1
    return count, opaque


def light_direction(g):
    """系統ごとに「いちばん暗い色の重心 − いちばん明るい色の重心」。右下（+x, +y）を向いていれば左上からの光と合う。"""
    by_ramp = {}
    for y in range(g.h):
        for x in range(g.w):
            c = g.color(x, y)
            if c is None or c in g.outline or c not in RAMP_OF:
                continue
            ramp, i = RAMP_OF[c]
            by_ramp.setdefault(ramp, {}).setdefault(i, []).append((x, y))
    result = {}
    for ramp, levels in by_ramp.items():
        if len(levels) < 2:
            continue
        dark, light = levels[min(levels)], levels[max(levels)]
        if len(dark) < 3 or len(light) < 3:
            continue
        dx = sum(p[0] for p in dark) / len(dark) - sum(p[0] for p in light) / len(light)
        dy = sum(p[1] for p in dark) / len(dark) - sum(p[1] for p in light) / len(light)
        result[ramp] = (round(dx, 1), round(dy, 1))
    return result


def palette_violations(g, allowed):
    allowed = {hex_to_rgba(h)[:3] for h in allowed}
    used = {g.color(x, y) for y in range(g.h) for x in range(g.w)} - {None}
    return sorted("#%02x%02x%02x" % c for c in used - allowed), len(used)


def group_of(rel):
    if rel.startswith(("Characters", "Faces")):
        return "characters"
    if rel.startswith("UI"):
        return "ui"
    if rel.startswith("Title"):
        return "title"
    if rel.startswith("Interior"):
        return "lamp_shop"
    if rel.startswith("Home"):
        return "ruri_home"
    if rel.startswith("Effects"):
        return "effects"
    if rel.startswith(("Tiles", "Props", "Buildings")):
        return "street_night"
    return None


def check_image(path):
    rel = os.path.relpath(path, TEX).replace(os.sep, "/")
    # 逃げた影は、水色のふちが輪郭線
    outline = [RAMPS["moon"][0], RAMPS["moon"][1]] if "/Shadows/" in f"/{rel}" else None
    g = Grid(Image.open(path), outline)
    group = group_of(rel)
    bad, ncolors = palette_violations(g, MAP_PALETTES[group]) if group else ([], 0)
    bands, band_px, band_colors = banding(g)
    floating, noise = isolated(g)
    dither, opaque = dithering(g)
    light = light_direction(g)
    wrong_light = {r: v for r, v in light.items() if v[0] < -0.5 or v[1] < -0.5}
    return {
        "file": rel, "group": group, "colors": ncolors, "offPalette": bad,
        "doubles": count_doubles(g.img, outline), "banding": bands, "bandingPixels": band_px, "bandingColors": band_colors,
        "floatingAA": floating, "noisePercent": round(100 * noise / max(1, opaque), 1),
        "ditherPercent": round(100 * dither / max(1, opaque), 1), "lightWrong": wrong_light,
        "reviewed": reviewed_note(rel),
    }


def main():
    rows = []
    for base, _, files in os.walk(TEX):
        for name in sorted(files):
            if name.endswith(".png") and name != "Palette.png":
                rows.append(check_image(os.path.join(base, name)))
    rows.sort(key=lambda r: r["file"])
    os.makedirs(REPORT, exist_ok=True)
    with open(os.path.join(REPORT, "pixel_report.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    lines = ["# ドット絵の点検結果", "", "`python3 Tools/Art/pixel_check.py` で更新する。ダブりの目安は 10 以下。", "",
             "数字は機械的な候補。目で確かめて直さないと決めたものは「確認済み」に理由を書く（`REVIEWED`）。", "",
             "| 絵 | 色数 | パレット外 | ダブり | バンディング（帯/ドット） | 浮いた AA 候補 | ノイズ % | 網点 % | 光の向きが逆の系統 | 確認済み |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append(f"| {r['file']} | {r['colors']} | {len(r['offPalette']) or ''} | {r['doubles']}"
                     f"{' ⚠' if r['doubles'] > DOUBLES_LIMIT else ''} | {r['banding']}/{r['bandingPixels']} | {r['floatingAA']} | "
                     f"{r['noisePercent']} | {r['ditherPercent']} | {', '.join(r['lightWrong']) or ''} | {r['reviewed']} |")
    with open(os.path.join(REPORT, "pixel_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    keys = ["doubles", "banding", "floatingAA"]
    total = {k: sum(r[k] for r in rows) for k in keys}
    over = [r["file"] for r in rows if r["doubles"] > DOUBLES_LIMIT]
    print(f"{len(rows)} 枚：ダブり合計 {total['doubles']}（目安超え {len(over)} 枚）、バンディング {total['banding']} 帯、"
          f"浮いた AA 候補 {total['floatingAA']}、パレット外 {sum(1 for r in rows if r['offPalette'])} 枚、"
          f"光の向きが逆 {sum(1 for r in rows if r['lightWrong'])} 枚"
          f"（うち確認済みの絵 {sum(1 for r in rows if r['reviewed'] and (r['banding'] or r['floatingAA'] or r['lightWrong']))} 枚）")
    return rows


if __name__ == "__main__":
    main()
