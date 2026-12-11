"""M1 プロトタイプ用の素材：ランタン掛け、ランタン、おばあさん（絵は townsfolk.py）、逃げた影、壁、暗がり、調べるアイコン。"""

from PIL import Image, ImageDraw

import townsfolk
from palette import RAMPS, color, hex_to_rgba

CLEAR = (0, 0, 0, 0)

# ---------------------------------------------------------------- おばあさん
# v0.16 のリデザインで townsfolk.py に移した（輪郭線なし・月明かりの縁取り）。


def from_map(rows, key):
    img = Image.new("RGBA", (len(rows[0]), len(rows)), CLEAR)
    px = img.load()
    for y, row in enumerate(rows):
        assert len(row) == len(rows[0]), f"row {y}: {row!r}"
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = key[ch]
    return img


def silhouette(img, wobble=0):
    """持ち主の形をした「逃げた影」。真っ黒の体に、水色にかすかに光るふち。"""
    w, h = img.size
    out = Image.new("RGBA", (w + 2, h + 2), CLEAR)
    src = img.load()
    filled = set()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] > 0:
                # 下半分を左右にゆらして、影らしい不安定さを出す
                dx = wobble if y > h // 2 and (y // 3) % 2 == 0 else 0
                filled.add((x + 1 + dx, y + 1))
    px = out.load()
    body = color("night", 0)
    rim = color("moon", 0)
    rim_soft = color("moon", 1)
    for (x, y) in filled:
        px[x, y] = body
    for y in range(h + 2):
        for x in range(w + 2):
            if (x, y) in filled:
                continue
            neighbors = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
            if any(n in filled for n in neighbors):
                px[x, y] = rim if y < (h + 2) // 2 else rim_soft
    return out


# ---------------------------------------------------------------- 小物
# ランタン掛け（16x34、高さ 1.7 m ほど）：商店街の街灯のような、緑に塗った細い金属の柱（ユーザーが A1 案を承認、2026-11-18）。
# 見た写真：新川銀座商店街・市場通り商店街の街灯（Wikimedia Commons「Shinkawa Ginza ac (6).jpg」
# 「Ichiba Street ac (7).jpg」）。細い塗装の柱、てっぺんの丸い飾り、柱の上から出て先が下に曲がる腕と、
# その下の細い斜めの支え、腕の先のフック、柱の金属の帯、柱に付けた縦長の名札、地面で広がる台。
# ランタンは腕の先のフックに吊るす：ランタンの下の中心が、柱の足元（下の中心）から右へ 6 px・上へ 16 px（LanternHook.hangOffset）。
HOOK = [
    "......OO........",
    ".....OkkO.......",   # てっぺんの丸い飾り
    ".....OGgOOOOO...",
    ".....OGgGGGGGO..",   # 腕（柱の上から右へ）
    ".....OGgOOgOOGO.",
    ".....OGgOgO..OgO",   # 斜めの支え・腕の先が下に曲がる
    ".....OGggO...OiO",
    ".....OGgO...OiO.",   # フック
    ".....OGgO....O..",
    ".....OGgO.......",
    ".....OGgO.......",
    ".....OGgO.......",
    ".....OGgO.......",
    ".....OGgO.......",
    "....OkkssO......",   # 金属の帯
    "....OkkssO......",
    ".....OGgO.......",
    "..OOOOGgO.......",
    ".OwwwOGgO.......",   # 縦長の名札（白地に暗い字）
    ".OwwwOGgO.......",
    ".OwnwOGgO.......",
    ".OwnwOGgO.......",
    ".OwwwOGgO.......",
    ".OwnwOGgO.......",
    ".OwwwOGgO.......",
    ".OwwwOGgO.......",
    "..OOOOGgO.......",
    ".....OGgO.......",
    ".....OGgO.......",
    ".....OGgO.......",
    ".....OGgO.......",
    "....OkkssO......",   # 足元の台（地面で広がる）
    "...OsssSSSO.....",
    "....OOOOOO......",
]
HOOK_KEY = {
    "O": color("night", 1),
    "G": color("green", 2), "g": color("green", 1),   # 柱：光の当たる左側／影の右側
    "k": color("stone", 6), "s": color("stone", 4), "S": color("stone", 3),   # 飾り・帯・台（金属）
    "i": color("stone", 5),                           # フック
    "w": color("stone", 7), "n": color("night", 2),   # 名札と字
}


LANTERN = [  # ガラスは左上が明るい（中心から同心円状に明るくしない）
    "..OOOO..",
    ".O....O.",
    "..OOOO..",
    ".OwwwwO.",
    "OOOOOOOO",
    "OyyYYYYO",
    "OyYYYYYO",
    "OYYYYYYO",
    "OYYYYYYO",
    "OOOOOOOO",
    ".OwwwwO.",
    "..OOOO..",
]
LANTERN_KEY = {
    "O": color("night", 1),
    "w": color("night", 4),
    "Y": color("warm", 5),
    "y": color("warm", 6),
}

PROMPT = [
    ".OOOOO.",
    "OWWWWWO",
    ".OWWWO.",
    "..OWO..",
    "...O...",
]
PROMPT_KEY = {"O": color("night", 1), "W": color("moon", 3)}


def build_wall_top():
    """壁・建物の上面 16x16。"""
    img = Image.new("RGBA", (16, 16), color("night", 3))
    d = ImageDraw.Draw(img)
    for y in (3, 7, 11, 15):
        d.line([0, y, 15, y], fill=color("night", 2))
    for i, y in enumerate((0, 4, 8, 12)):
        off = 0 if i % 2 == 0 else 8
        d.line([(off + 3) % 16, y, (off + 3) % 16, y + 2], fill=color("night", 2))
        d.line([(off + 11) % 16, y, (off + 11) % 16, y + 2], fill=color("night", 2))
    d.line([0, 0, 15, 0], fill=color("night", 4))
    return img


def build_overlay(alpha, rgb_hex):
    r, g, b, _ = hex_to_rgba(rgb_hex)
    return Image.new("RGBA", (16, 16), (r, g, b, alpha))


def build(save):
    """save(img, *path) で書き出す。プレビュー用に画像の辞書を返す。"""
    out = {}
    out["grandma"] = [save(img, "Characters", "Grandma", f"grandma_idle_{i}.png")
                      for i, img in enumerate(townsfolk.haru_frames())]

    base = out["grandma"][0]
    out["shadow"] = [silhouette(base, 0), silhouette(base, 1), silhouette(base, 0), silhouette(base, -1)]
    rim = [RAMPS["moon"][0], RAMPS["moon"][1]]  # 逃げた影は水色のふちが輪郭線
    for i, img in enumerate(out["shadow"]):
        out["shadow"][i] = save(img, "Characters", "Shadows", f"shadow_grandma_{i}.png", clean=True, outline=rim)

    out["hook"] = save(from_map(HOOK, HOOK_KEY), "Props", "hook.png", clean=True)
    out["lantern"] = save(from_map(LANTERN, LANTERN_KEY), "Props", "lantern.png", clean=True)
    out["prompt"] = from_map(PROMPT, PROMPT_KEY)
    save(out["prompt"], "UI", "prompt.png")

    out["wall_top"] = build_wall_top()
    save(out["wall_top"], "Tiles", "wall_top.png")
    out["dark"] = build_overlay(150, "#07070f")
    save(out["dark"], "Tiles", "overlay_dark.png")
    out["cast"] = build_overlay(185, "#0b0f26")
    save(out["cast"], "Tiles", "overlay_cast_shadow.png")
    return out
