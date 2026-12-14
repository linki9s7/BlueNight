"""BlueNight のドット絵を書き出す。

使い方（リポジトリのルートで）:
    python3 Tools/Art/build.py

出力:
    Assets/005_Textures/...      Unity に取り込む素材（1 コマ 1 枚の PNG）
    Tools/Art/preview/*.png      確認用の拡大プレビュー
"""

import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))

import json  # noqa: E402

import ch1_assets  # noqa: E402
import ch1_interior  # noqa: E402
import ch1_more  # noqa: E402
import ch2_alley  # noqa: E402
import ch2_proto  # noqa: E402
import ch2_rain  # noqa: E402
import m1_assets  # noqa: E402
import nemu  # noqa: E402
import npc  # noqa: E402
import kaito  # noqa: E402
import kaito_shadow  # noqa: E402
import kaito_cap  # noqa: E402
import kids  # noqa: E402
import portrait  # noqa: E402
import room  # noqa: E402
import ui_title  # noqa: E402
import ruri  # noqa: E402
import ruri_umbrella  # noqa: E402
from palette import RAMPS, color, hex_to_rgba  # noqa: E402
from pixel_check import clean_corners  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "Assets", "005_Textures")
PREVIEW = os.path.join(ROOT, "Tools", "Art", "preview")

CLEAR = (0, 0, 0, 0)


def from_map(rows, key, width=None):
    width = width or len(rows[0])
    img = Image.new("RGBA", (width, len(rows)), CLEAR)
    px = img.load()
    for y, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"row {y} has width {len(row)}, expected {width}: {row!r}")
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch not in key:
                raise ValueError(f"unknown symbol {ch!r} in row {y}")
            px[x, y] = key[ch]
    return img


CLEANED = {}  # 絵ごとに clean_corners で取ったダブりの数（report/clean_corners.json に記録）


def save(img, *path, clean=False, outline=None):
    """書き出す。clean=True なら輪郭の段差のダブりを取ってから（Tools/Art/STYLE.md）。"""
    full = os.path.join(TEX, *path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if clean:
        img, removed = clean_corners(img, outline)
        CLEANED["/".join(path)] = removed
    img.save(full)
    return img


def upscale(img, scale):
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST)


# ---------------------------------------------------------------- パレット
def build_palette():
    swatch = 8
    ramps = list(RAMPS.values())
    width = max(len(r) for r in ramps)
    img = Image.new("RGBA", (width * swatch, len(ramps) * swatch), CLEAR)
    draw = ImageDraw.Draw(img)
    for y, ramp in enumerate(ramps):
        for x, h in enumerate(ramp):
            draw.rectangle([x * swatch, y * swatch, x * swatch + swatch - 1, y * swatch + swatch - 1], fill=hex_to_rgba(h))
    save(img, "Palette.png")
    return img


# ---------------------------------------------------------------- ルリ
def build_ruri():
    """4 方向（下・上・右・左）。左向きは記号の図を反転してから陰影を付けるので、光は左上のまま（chara.py）。
    輪郭線の無い描き方なので clean_corners はかけない（目のふちの紺を輪郭と見なして消さないように）。"""
    folder = os.path.join(TEX, "Characters", "Ruri")
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            if name.endswith(".png"):
                os.remove(os.path.join(folder, name))  # 以前の「side」などを残さない
    sheets = {}
    for anim in ruri.ANIMS:
        for direction in ("down", "up", "right", "left"):
            imgs = []
            for i, rows in enumerate(ruri.frames(anim, direction)):
                img = save(ruri.to_image(rows), "Characters", "Ruri", f"ruri_{anim}_{direction}_{i}.png")
                imgs.append(img)
                if anim in ruri.NO_SCARF_ANIMS:   # 序章：マフラーを手に取るまでの絵
                    save(ruri.to_image(ruri.without_scarf(rows)), "Characters", "Ruri", f"ruri_noscarf_{anim}_{direction}_{i}.png")
            sheets[(anim, direction)] = imgs
            if anim in ruri.NO_SCARF_ANIMS:       # 序章：タンスで着がえるまでのパジャマ（v0.19）
                for i, rows in enumerate(ruri.frames(anim, direction, "pajama")):
                    save(ruri.to_image(rows), "Characters", "Ruri", f"ruri_pajama_{anim}_{direction}_{i}.png")
    return sheets


# ---------------------------------------------------------------- ネム（蛾）
def build_nemu():
    """ゲーム内のネム（nemu.py）。顔グラフィックも nemu.py で作る。"""
    global NEMU_FACES, NEMU_SPRITES
    out = nemu.build(save)
    NEMU_FACES = out["faces"]
    NEMU_SPRITES = out["sprite"]
    return out["sprite"]["down"]   # ほかのプレビューは正面の 4 コマを使う


NEMU_FACES = {}
NEMU_SPRITES = {}


# ---------------------------------------------------------------- 海斗（第 2 章）
def build_kaito():
    """待機・歩き × 4 方向 × 帽子あり（kaito_*）／帽子なし（kaito_nocap_*）。ルリと同じく輪郭線なしなので clean_corners はかけない。"""
    folder = os.path.join(TEX, "Characters", "Kaito")
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            if name.endswith(".png"):
                os.remove(os.path.join(folder, name))   # 名前を変えたときに古い絵を残さない
    return kaito.build(save)


def build_kaito_preview(kaito_sheets, ruri_sheets):
    """行 = 帽子あり・なし × 待機・歩き。左端にルリ（同じ動きの正面）を足元をそろえて置き、続けて 下・上・右・左 の 4 コマずつ。"""
    bg = hex_to_rgba(RAMPS["night"][2])
    pad, gap, cell_h = 2, 6, kaito.H
    rows = [(hat, anim) for hat in kaito.HATS for anim in kaito.ANIMS]
    width = pad + 16 + gap + len(kaito.DIRECTIONS) * (4 * (16 + pad) + gap)
    img = Image.new("RGBA", (width, len(rows) * (cell_h + pad) + pad), bg)
    for r, (hat, anim) in enumerate(rows):
        bottom = pad + r * (cell_h + pad) + cell_h
        ruri_img = ruri_sheets[(anim, "down")][0]
        img.alpha_composite(ruri_img, (pad, bottom - ruri_img.height))
        x = pad + 16 + gap
        for d in kaito.DIRECTIONS:
            for frame in kaito_sheets[(hat, anim, d)]:
                img.alpha_composite(frame, (x, bottom - frame.height))
                x += 16 + pad
            x += gap
    upscale(img, 6).save(os.path.join(PREVIEW, "kaito.png"))


# ---------------------------------------------------------------- タイル（16x16）
# 平らな塗り＋小さな模様。ランダムな点々（ノイズ）で質感を出さない。模様は 2〜3 ドットのかたまりにして、
# 光の当たる左上を明るく、右下を暗くする。

def flat(c):
    return Image.new("RGBA", (16, 16), c)


def pebble(px, x, y, base_ramp_index):
    """2x2 の小石：左上が明るく、右下が暗い。"""
    px[x, y] = color("stone", base_ramp_index + 1)
    px[x + 1, y] = color("stone", base_ramp_index)
    px[x, y + 1] = color("stone", base_ramp_index)
    px[x + 1, y + 1] = color("stone", base_ramp_index - 1)


def tile_road(variant):
    img = flat(color("stone", 2))
    px = img.load()
    for x, y in ([(3, 4), (11, 11)] if variant == 0 else [(12, 3)]):
        pebble(px, x, y, 2)
    if variant == 1:  # 小さなひび（つながった線）
        for x, y in [(3, 8), (4, 8), (5, 9), (6, 9), (7, 10), (8, 10), (8, 11)]:
            px[x, y] = color("stone", 1)
    return img


def tile_road_line():
    img = flat(color("stone", 2))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 7, 13, 8], fill=color("stone", 6))
    px = img.load()
    for x, y in [(9, 8), (10, 8)]:  # すり減った所（かたまり）
        px[x, y] = color("stone", 4)
    pebble(px, 4, 12, 2)
    return img


def tile_sidewalk(variant):
    """歩道の敷石。1 タイル = 1 枚の石板。左上の辺が明るく、右下の目地が暗い。"""
    img = flat(color("stone", 4))
    d = ImageDraw.Draw(img)
    d.line([0, 0, 14, 0], fill=color("stone", 5))
    d.line([0, 0, 0, 14], fill=color("stone", 5))
    d.line([0, 15, 15, 15], fill=color("stone", 3))
    d.line([15, 0, 15, 15], fill=color("stone", 3))
    px = img.load()
    if variant == 1:  # 角の小さな欠け
        for x, y in [(11, 11), (12, 11), (12, 12)]:
            px[x, y] = color("stone", 3)
        px[11, 12] = color("stone", 2)
    else:
        pebble(px, 5, 6, 3)
    return img


def tile_curb():
    img = flat(color("stone", 2))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 6], fill=color("stone", 5))   # 上の面（光が当たる）
    d.line([0, 0, 15, 0], fill=color("stone", 6))
    d.rectangle([0, 7, 15, 9], fill=color("stone", 3))   # 正面
    for x in (5, 13):                                      # 継ぎ目
        d.line([x, 1, x, 6], fill=color("stone", 4))
    pebble(img.load(), 9, 12, 2)
    return img


def build_tiles():
    tiles = {
        "road_0": tile_road(0),
        "road_1": tile_road(1),
        "road_line": tile_road_line(),
        "sidewalk_0": tile_sidewalk(0),
        "sidewalk_1": tile_sidewalk(1),
        "curb": tile_curb(),
    }
    for name, img in tiles.items():
        save(img, "Tiles", f"{name}.png")
    return tiles


# ---------------------------------------------------------------- 小物
# 自動販売機と街灯は ch1_assets.py で作る（描き直した V2・L2・L1。ユーザーが選んだ案、2026-12-11）。


def build_puddle():
    """月が映る水たまり 32x16。地面に置く（ピボットは足元）。"""
    img = Image.new("RGBA", (32, 16), CLEAR)
    d = ImageDraw.Draw(img)
    d.ellipse([0, 2, 31, 15], fill=color("night", 2))
    d.ellipse([2, 3, 29, 14], fill=color("night", 3))
    # 映り込んだ満月（左上寄り）。同心円に明るくせず、平らな丸＋左上の小さなつや
    d.ellipse([7, 4, 14, 9], fill=color("moon", 2))
    for xy in [(9, 4), (10, 4), (8, 5), (9, 5)]:
        d.point(xy, fill=color("moon", 3))
    # 水面の揺らぎ（ふちから離して置く）
    for x0, y in [(4, 8), (9, 11), (16, 10), (21, 9)]:
        d.line([x0, y, x0 + 3, y], fill=color("night", 5))
    return img


def build_props():
    props = {"puddle_moon": build_puddle()}
    for name in props:
        props[name] = save(props[name], "Props", f"{name}.png", clean=True)
    return props


# ---------------------------------------------------------------- プレビュー
def build_previews(palette, sheets, nemu, tiles, props):
    os.makedirs(PREVIEW, exist_ok=True)
    upscale(palette, 6).save(os.path.join(PREVIEW, "palette.png"))

    # ルリ全コマ一覧（行 = アニメ×向き、列 = コマ）。待機・歩きと、それ以外の動きで 2 枚に分ける
    def frame_sheet(items, scale, name):
        cell = max(img.width for _, imgs in items for img in imgs)
        cols = max(len(v) for _, v in items)
        pad = 4
        sheet = Image.new("RGBA", (cols * (cell + pad) + pad, len(items) * (32 + pad) + pad), hex_to_rgba(RAMPS["night"][2]))
        for r, (_, imgs) in enumerate(items):
            for c, img in enumerate(imgs):
                sheet.alpha_composite(img, (pad + c * (cell + pad) + (cell - img.width) // 2, pad + r * (32 + pad)))
        upscale(sheet, scale).save(os.path.join(PREVIEW, name))

    basic = [(k, v) for k, v in sheets.items() if k[0] in ("idle", "walk")]
    actions = [(k, v) for k, v in sheets.items() if k[0] not in ("idle", "walk")]
    frame_sheet(basic, 8, "ruri_frames.png")
    frame_sheet(actions, 5, "ruri_actions.png")

    # 夜の地面に並べた全体の見え方
    scene = Image.new("RGBA", (160, 90), CLEAR)
    names = ["sidewalk_0", "sidewalk_1"]
    for ty in range(6):
        for tx in range(10):
            if ty == 3:
                tile = tiles["curb"]
            elif ty > 3:
                tile = tiles["road_line"] if ty == 5 and tx % 2 == 0 else tiles["road_0" if (tx + ty) % 3 else "road_1"]
            else:
                tile = tiles[names[(tx * 7 + ty * 3) % 2]]
            scene.alpha_composite(tile, (tx * 16, ty * 16))
    scene.alpha_composite(props["puddle_moon"], (96, 30))
    scene.alpha_composite(props["lamp"], (20, 2))
    scene.alpha_composite(props["vending"], (126, 16))
    scene.alpha_composite(sheets[("idle", "down")][0], (60, 18))
    scene.alpha_composite(sheets[("walk", "right")][0], (80, 20))
    scene.alpha_composite(sheets[("walk", "left")][0], (100, 20))
    scene.alpha_composite(sheets[("idle", "up")][0], (40, 22))
    scene.alpha_composite(nemu[1], (52, 10))
    # 月明かりの青で暗く沈め、街灯の周りだけ明るくした簡易プレビュー
    tint = Image.new("RGBA", scene.size, (40, 55, 120, 120))
    lit = Image.alpha_composite(scene, tint)
    upscale(lit, 6).save(os.path.join(PREVIEW, "scene_mock.png"))


def read_m1_map():
    """C# 側の M1Map.Rows（Assets/002_Scripts/Logic/GridMap.cs）を読み取る。マップの定義は 1 か所だけにする。"""
    return read_map_rows("GridMap.cs", "public static readonly string[] Rows")


def read_map_rows(file, marker):
    """C# のマップの定義（文字の行の配列）を読み取る。"""
    import re
    src = open(os.path.join(ROOT, "Assets", "002_Scripts", "Logic", file), encoding="utf-8").read()
    block = src[src.index(marker):]
    block = block[: block.index("};")]
    return re.findall(r'"([^"]+)"', block)


# ルリの家の家具の置き場所（マップの X に合わせる。左上のマス・絵）。Unity の BlueNightSetup.FurnishRoom と同じ
ROOM_FURNITURE = [
    ((1, 3), "desk"), ((9, 3), "sink"), ((12, 3), "fridge"), ((10, 6), "kitchen_table"),
    ((15, 3), "shoe_cabinet"), ((16, 6), "chair_scarf"),
]


def build_room_preview(home):
    """ルリの家：絵の一覧と、マップ（Chapter1Maps.RoomRows）どおりに組んだ見え方。"""
    bg = hex_to_rgba(RAMPS["night"][2])
    upscale(contact_sheet(list(home.values()), bg, max_w=300), 4).save(os.path.join(PREVIEW, "room_parts.png"))
    rows = read_map_rows("Chapter1Maps.cs", "public static readonly string[] RoomRows")
    h, w = len(rows), len(rows[0])
    img = Image.new("RGBA", (w * 16, h * 16), hex_to_rgba(RAMPS["night"][0]))
    for ty, row in enumerate(rows):
        for tx, ch in enumerate(row):
            pos = (tx * 16, ty * 16)
            if ch == "#":
                inner = 0 < tx < w - 1 and ty < h - 1
                tile = "home_wall_0" if ty == 1 and inner else "home_wall_base" if ty == 2 and inner else None
                if tile:
                    img.alpha_composite(home[tile], pos)
                else:
                    img.paste(hex_to_rgba(RAMPS["night"][2]), (pos[0], pos[1], pos[0] + 16, pos[1] + 16))
                continue
            tile = room.floor_tile(tx, ty)
            img.alpha_composite(home[tile], pos)

    def put(name, tx, ty, w_tiles=None):
        sp = home[name]
        img.alpha_composite(sp, (tx * 16 + (w_tiles * 16 - sp.width) // 2 if w_tiles else tx * 16, ty * 16 + 16 - sp.height))

    img.alpha_composite(home["window_bay"], (4 * 16 + 8, 16 + 2))
    img.alpha_composite(home["futon"], (1 * 16 + 8, 6 * 16 + 4))
    for (tx, ty), name in ROOM_FURNITURE:
        put(name, tx, ty, max(1, home[name].width // 16))
    lit = Image.alpha_composite(img, Image.new("RGBA", img.size, (30, 45, 110, 60)))
    glow(lit, 88, 60, 50, (150, 190, 255), 0.25)    # 窓からの月明かり
    upscale(lit, 4).save(os.path.join(PREVIEW, "room.png"))


def build_m1_preview(tiles, props, m1, sheets, nemu):
    rows = read_m1_map()
    h, w = len(rows), len(rows[0])
    img = Image.new("RGBA", (w * 16, h * 16), CLEAR)
    alley = set(",HS")
    for ty, row in enumerate(rows):
        for tx, ch in enumerate(row):
            pos = (tx * 16, ty * 16)
            if ch == "#":
                img.alpha_composite(m1["wall_top"], pos)
            elif ch in alley:
                img.alpha_composite(tiles["road_1" if (tx * 3 + ty) % 7 == 0 else "road_0"], pos)
            else:
                img.alpha_composite(tiles["sidewalk_1" if (tx * 5 + ty * 3) % 6 == 0 else "sidewalk_0"], pos)
    # 暗い路地（入口以外）を暗がりで覆う：ゲームでは光の計算で決まる。ここでは目安。
    for ty, row in enumerate(rows):
        for tx, ch in enumerate(row):
            if ch in alley and not (ty == h - 1 - 5):
                img.alpha_composite(m1["dark"], (tx * 16, ty * 16))

    def place(sprite, tx, ty, dx=0, dy=0):
        x = tx * 16 + 8 - sprite.width // 2 + dx
        y = ty * 16 + 16 - sprite.height + dy
        img.alpha_composite(sprite, (x, y))

    for ty, row in enumerate(rows):
        for tx, ch in enumerate(row):
            if ch == "L":
                place(props["lamp"], tx, ty)
            elif ch in "Hh":
                place(m1["hook"], tx, ty)
            elif ch == "V":
                place(props["vending"], tx, ty)
            elif ch == "G":
                place(m1["grandma"][0], tx, ty)
            elif ch == "S":
                place(m1["shadow"][0], tx, ty)
            elif ch == "P":
                place(sheets[("idle", "up")][0], tx, ty)
                place(m1["lantern"], tx, ty, dx=-6, dy=-8)
                place(nemu[1], tx, ty, dx=-12, dy=-24)
    tint = Image.new("RGBA", img.size, (40, 55, 120, 110))
    upscale(Image.alpha_composite(img, tint), 3).save(os.path.join(PREVIEW, "m1_map.png"))

    chars = Image.new("RGBA", (120, 40), hex_to_rgba(RAMPS["night"][2]))
    for i, frame in enumerate(m1["grandma"] + m1["shadow"][:2]):
        chars.alpha_composite(frame, (4 + i * 20, 6))
    chars.alpha_composite(m1["hook"], (86, 4))      # 34 px の高さ（A1 の柱）が 40 px の中に収まるように
    chars.alpha_composite(m1["lantern"], (104, 14))
    chars.alpha_composite(m1["prompt"], (104, 4))
    upscale(chars, 8).save(os.path.join(PREVIEW, "m1_characters.png"))


def contact_sheet(images, bg, pad=4, max_w=360):
    """画像を左から並べ、幅を超えたら折り返す（下そろえ）。"""
    rows, row, w = [], [], pad
    for img in images:
        if row and w + img.width + pad > max_w:
            rows.append(row)
            row, w = [], pad
        row.append(img)
        w += img.width + pad
    rows.append(row)
    width = max(sum(i.width + pad for i in r) + pad for r in rows)
    height = sum(max(i.height for i in r) + pad for r in rows) + pad
    sheet = Image.new("RGBA", (width, height), bg)
    y = pad
    for r in rows:
        rh = max(i.height for i in r)
        x = pad
        for img in r:
            sheet.alpha_composite(img, (x, y + rh - img.height))
            x += img.width + pad
        y += rh + pad
    return sheet


def glow(img, cx, cy, radius, rgb, strength):
    """プレビュー用の簡単な明かり（ゲームでは Light 2D が受け持つ）。ドットの格子のまま、距離で段階的に明るくする。"""
    px = img.load()
    for y in range(max(0, cy - radius), min(img.height, cy + radius)):
        for x in range(max(0, cx - radius), min(img.width, cx + radius)):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / radius
            if d >= 1:
                continue
            k = strength * (1 - d) ** 1.5
            r, g, b, a = px[x, y]
            px[x, y] = (min(255, int(r + rgb[0] * k)), min(255, int(g + rgb[1] * k)), min(255, int(b + rgb[2] * k)), a)


def build_ch1_preview(tiles, props, ch1, sheets, nemu, m1):
    os.makedirs(PREVIEW, exist_ok=True)
    bg = hex_to_rgba(RAMPS["night"][2])
    parts = [ch1[k] for k in ("lamp_shop", "grandma_shop", "shutter_shop_0", "shutter_shop_1", "house", "bus_shelter")]
    upscale(contact_sheet(parts, bg, max_w=420), 3).save(os.path.join(PREVIEW, "ch1_buildings.png"))
    small = [ch1[k] for k in ("bus_sign", "mailbox", "bench", "power_pole", "curve_mirror", "trash_bin", "pot_plant",
                              "beer_crates", "a_sign", "bicycle", "extinguisher_box")]
    small += [ch1[k] for k in ("crosswalk_0", "manhole", "drain_0", "drain_1", "block_wall", "block_wall_top", "weeds")]
    upscale(contact_sheet(small, bg, max_w=260), 5).save(os.path.join(PREVIEW, "ch1_props.png"))

    scene, ground_y = ch1_street_scene(tiles, props, ch1)

    def put(img, x, foot_y):
        scene.alpha_composite(img, (x - img.width // 2, foot_y - img.height))

    put(m1["grandma"][0], 318, ground_y + 26)
    put(sheets[("idle", "right")][0], 262, ground_y + 40)
    put(m1["lantern"], 270, ground_y + 30)
    put(nemu[1], 252, ground_y + 6)
    upscale(light_ch1_street(scene, ground_y), 2).save(os.path.join(PREVIEW, "ch1_street.png"))


CH1_GROUND_Y = 112  # 商店街の一画面で、建物の足元の高さ


def ch1_street_scene(tiles, props, ch1):
    """商店街の一画面（480x270）。人物は置かない（人物の案を並べて見比べるときにも使う）。"""
    W, H = 480, 270
    scene = Image.new("RGBA", (W, H), hex_to_rgba(RAMPS["night"][1]))
    ground_y = CH1_GROUND_Y  # 建物の足元
    for ty in range(ground_y // 16, (H + 15) // 16):
        for tx in range(W // 16):
            y = ty * 16
            if y < ground_y + 48:
                t = tiles["sidewalk_1" if (tx * 5 + ty * 3) % 7 == 0 else "sidewalk_0"]
            elif y == ground_y + 48:
                t = tiles["curb"]
            elif y < ground_y + 128:
                if 18 <= tx <= 20:
                    t = ch1["crosswalk_1" if (tx + ty) % 3 == 0 else "crosswalk_0"]
                elif y == ground_y + 96 and tx % 2 == 0:
                    t = tiles["road_line"]
                elif (tx, ty) == (8, 12):
                    t = ch1["manhole"]
                else:
                    t = tiles["road_1" if (tx * 3 + ty) % 7 == 0 else "road_0"]
            else:
                t = ch1[f"drain_{tx % 2}"] if y == ground_y + 128 else ch1["block_wall"]
            scene.alpha_composite(t, (tx * 16, y))
    for tx in (3, 11, 25):
        scene.alpha_composite(ch1["weeds"], (tx * 16, ground_y + 16))
    # 奥の屋根（暗いシルエット）
    x = 0
    for name in ("house", "shutter_shop_0", "lamp_shop", "grandma_shop", "shutter_shop_1", "house"):
        img = ch1[name]
        scene.alpha_composite(img, (x, ground_y - img.height))
        x += img.width - 1  # 輪郭を 1 ドット重ねる
    scene.alpha_composite(ch1["bus_shelter"], (436 - 48, ground_y + 30 - 48))

    def put(img, x, foot_y):
        scene.alpha_composite(img, (x - img.width // 2, foot_y - img.height))

    put(ch1["power_pole"], 132, ground_y + 40)
    put(ch1["lamp"], 250, ground_y + 44)
    put(ch1["vending"], 466 - 8, ground_y + 6)
    put(ch1["mailbox"], 224, ground_y + 22)
    put(ch1["bus_sign"], 452, ground_y + 44)
    put(ch1["pot_plant"], 300, ground_y + 8)
    put(ch1["a_sign"], 352, ground_y + 12)
    put(ch1["bicycle"], 52, ground_y + 14)
    put(ch1["trash_bin"], 92, ground_y + 10)
    put(ch1["extinguisher_box"], 164, ground_y - 2)
    put(ch1["curve_mirror"], 20, ground_y + 46)
    put(props["puddle_moon"], 200, ground_y + 104)
    return scene, ground_y


def light_ch1_street(scene, ground_y):
    """月明かりで沈め、灯りのまわりを明るくする（簡易）。"""
    lit = Image.alpha_composite(scene, Image.new("RGBA", scene.size, (30, 45, 110, 100)))
    glow(lit, 250, ground_y - 4, 70, (255, 190, 110), 0.55)
    glow(lit, 270, ground_y + 20, 34, (255, 180, 100), 0.45)
    glow(lit, 458, ground_y - 20, 40, (150, 200, 255), 0.35)
    glow(lit, 249, ground_y - 22, 46, (255, 170, 90), 0.35)  # おばあさんの店の窓
    return lit


def build_ch1_rest_preview(more, interior, sheets, nemu_sprites, people, props):
    """第 1 章の残り：おばあさんの影の動き・演出・環境の動き・ランプ屋の中。"""
    bg = hex_to_rgba(RAMPS["night"][2])
    gs = more["grandma_shadow"]
    rows = [gs[d] for d in ("down", "up", "right", "left")] + [gs["surprised"], gs["caught"]]
    width = max(sum(i.width + 3 for i in r) for r in rows) + 3
    img = Image.new("RGBA", (width, len(rows) * 38 + 3), bg)
    for r, frames in enumerate(rows):
        x = 3
        for f in frames:
            img.alpha_composite(f, (x, 3 + r * 38 + (36 - f.height)))
            x += f.width + 3
    upscale(img, 5).save(os.path.join(PREVIEW, "ch1_shadow_moves.png"))

    fx = (more["fx_capture"] + more["fx_return"] + more["fx_sparkle"] + more["fx_ripple"] + more["fx_moths"]
          + more["grandma_doze"] + [more["foot_shadow"], props["lamp"], props["lamp_dim"], props["lamp_off"]])
    upscale(contact_sheet(fx, bg, max_w=260), 5).save(os.path.join(PREVIEW, "ch1_fx.png"))

    # ランプ屋の中（15x10 タイル）
    room = Image.new("RGBA", (240, 160), hex_to_rgba(RAMPS["night"][0]))
    for tx in range(15):
        room.alpha_composite(interior["wall_top_inner"], (tx * 16, 0))
        room.alpha_composite(interior["wall_plaster_1" if tx % 5 == 2 else "wall_plaster_0"], (tx * 16, 16))
        room.alpha_composite(interior["wall_plaster_0"], (tx * 16, 32))
        room.alpha_composite(interior["wall_wainscot"], (tx * 16, 48))
        for ty in range(4, 10):
            room.alpha_composite(interior["floor_wood_1" if (tx * 3 + ty) % 5 == 0 else "floor_wood_0"], (tx * 16, ty * 16))

    def put(sprite, x, foot):
        room.alpha_composite(sprite, (x - sprite.width // 2, foot - sprite.height))

    put(interior["window_inner"], 120, 44)
    put(interior["shelf_lamps"], 28, 64)
    put(interior["shelf_lamps"], 62, 64)
    put(interior["grandfather_clock"], 200, 36)   # 壁に掛ける（ゲームの足元 y 7.75 = 上から 36）
    put(interior["shelf_lamps"], 176, 64)
    put(interior["rug"], 120, 124)
    put(interior["workbench"], 44, 112)
    put(interior["stool"], 44, 126)
    put(interior["crate"], 214, 96)
    put(interior["crate"], 222, 110)
    put(interior["counter"], 168, 108)
    put(interior["doormat"], 120, 160)
    put(people["keeper"][0], 188, 92)
    put(sheets[("idle", "up")][0], 128, 132)
    put(nemu_sprites[0], 160, 76)
    # 吊りランプ：ゲームと同じ位置（消えたのが x 4.5、点いたのが x 9.25。足元 y 8.125 = 上から 30）
    put(interior["hanging_lamp_off"], 72, 30)
    put(interior["hanging_lamp_on"], 148, 30)
    lit = Image.alpha_composite(room, Image.new("RGBA", room.size, (30, 45, 110, 70)))
    glow(lit, 164, 84, 40, (255, 190, 110), 0.5)
    glow(lit, 148, 22, 30, (255, 190, 110), 0.35)   # 点いたランプの炎（足元から約 0.53 マス上）
    upscale(lit, 3).save(os.path.join(PREVIEW, "ch1_lamp_shop_inside.png"))


def build_nemu_preview(sprites):
    """ネムの顔グラフィック（全表情）と、ゲーム内の 4 方向 × 4 コマ（行 = 向き）。"""
    bg = hex_to_rgba(RAMPS["night"][2])
    faces = [NEMU_FACES[e] for e in nemu.EXPRESSIONS]
    rows = nemu.DIRECTIONS
    img = Image.new("RGBA", (4 + len(faces) * 52, 56 + len(rows) * 28), bg)
    for k, f in enumerate(faces):
        img.alpha_composite(f, (4 + 52 * k, 4))
    for r, direction in enumerate(rows):
        for k, sp in enumerate(NEMU_SPRITES[direction]):
            img.alpha_composite(sp, (4 + 26 * k, 56 + 28 * r))
    upscale(img, 5).save(os.path.join(PREVIEW, "nemu.png"))


def build_npc_preview(people, m1, sheets):
    bg = hex_to_rgba(RAMPS["night"][2])
    row1 = people["keeper"] + m1["grandma"] + people["cat"] + people["cat_shadow"]
    upscale(contact_sheet(row1, bg, max_w=400), 6).save(os.path.join(PREVIEW, "ch1_people.png"))
    rows = []
    for anim in ("idle", "walk"):
        for d in ("down", "up", "right", "left"):
            rows += [sheets[(anim, d)][0]] + people["ruri_shadow"][(anim, d)]
    upscale(contact_sheet(rows, bg, max_w=96), 5).save(os.path.join(PREVIEW, "ruri_shadow_frames.png"))


def build_ui_title_preview(ui, title, faces):
    bg = hex_to_rgba(RAMPS["night"][2])
    upscale(contact_sheet(list(ui.values()), bg, max_w=200), 6).save(os.path.join(PREVIEW, "ui_parts.png"))
    # タイトル：車の光を高架の上に置き、ロゴを重ねた見え方
    img = title["bg"].copy()
    deck_y = title["deck_y"]
    for x in (40, 128, 210, 300, 420):
        img.alpha_composite(title["car_head"], (x, deck_y(x) + 1))
    for x in (84, 170, 260, 370):
        img.alpha_composite(title["car_tail"], (x, deck_y(x) + 4))
    img.alpha_composite(title["logo"], (36, 52))
    upscale(img, 2).save(os.path.join(PREVIEW, "title.png"))
    # 会話ウィンドウの見え方（9 スライスを手で広げる）
    scene = Image.open(os.path.join(PREVIEW, "ch1_street.png")).resize((480, 270), Image.NEAREST).convert("RGBA")
    win = nine_slice(ui["window"], 4, 456, 64)
    scene.alpha_composite(win, (12, 196))
    scene.alpha_composite(faces["ruri_normal"], (20, 204))
    tab = nine_slice(ui["name_tab"], 4, 40, 12)
    scene.alpha_composite(tab, (76, 190))
    scene.alpha_composite(ui["next_0"], (452, 250))
    scene.alpha_composite(ui["icon_talk"], (311, 92))
    upscale(scene, 2).save(os.path.join(PREVIEW, "dialogue_mock.png"))


def nine_slice(img, b, w, h):
    """9 スライス（ふち b ドット）を w x h に広げる。中と辺は繰り返しではなく引き伸ばし（1 色なのでドットは変わらない）。"""
    out = Image.new("RGBA", (w, h), CLEAR)
    sw, sh = img.size
    cols = [(0, b, 0, b), (b, sw - b, b, w - b), (sw - b, sw, w - b, w)]
    rows = [(0, b, 0, b), (b, sh - b, b, h - b), (sh - b, sh, h - b, h)]
    for (sx0, sx1, dx0, dx1) in cols:
        for (sy0, sy1, dy0, dy1) in rows:
            piece = img.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.NEAREST)
            out.alpha_composite(piece, (dx0, dy0))
    return out


def main():
    palette = build_palette()
    sheets = build_ruri()
    nemu = build_nemu()
    kaito_sheets = build_kaito()   # 第 2 章の海斗
    kaito_shadow.build(save)       # 第 2 章：海斗の影（逃げた影）
    kaito_cap.build(save)          # 第 2 章：海斗の帽子が水たまりに落ちる場面（帽子・しぶき）
    ruri_umbrella.build(save)      # 第 2 章：傘をさしたルリ（正面の立ち 1 枚）とランタンにとまったネム。build_ruri より後（Characters/Ruri を空にするため）
    tiles = build_tiles()
    props = build_props()
    m1 = m1_assets.build(save)
    ch1 = ch1_assets.build(save)
    props.update({k: ch1[k] for k in ("lamp", "lamp_dim", "lamp_off", "lamp_house", "lamp_house_dim", "lamp_house_off",
                                      "vending")})   # プレビューも新しい街灯・自販機で
    people = npc.build(save)
    more = ch1_more.build(save)
    interior = ch1_interior.build(save)
    home = room.build(save)
    kids.build(save)   # 回想 1 の 8 歳のルリとミオ
    ch2_proto.build(save)   # 第 2 章の試作：門灯・ランタン立て
    alley = ch2_alley.build(save)   # 第 2 章：雨の路地（バッティングセンターの裏）の建物・地面・小物
    ch2_rain.build(save)   # 第 2 章：雨（「B と C の間」に決定。降る線・はね・水たまりの輪・軒先のしずく・雨どいの水・ぬれた石畳の映りこみ）
    faces = portrait.build(save)
    faces.update({f"nemu_{k}": v for k, v in NEMU_FACES.items()})
    ui = ui_title.build_ui(save)
    title = ui_title.build_title(save)
    os.makedirs(os.path.join(ROOT, "Tools", "Art", "report"), exist_ok=True)
    with open(os.path.join(ROOT, "Tools", "Art", "report", "clean_corners.json"), "w", encoding="utf-8") as f:
        json.dump(dict(sorted(CLEANED.items())), f, ensure_ascii=False, indent=1)
    build_previews(palette, sheets, nemu, tiles, props)
    build_m1_preview(tiles, props, m1, sheets, nemu)
    build_ch1_preview(tiles, props, ch1, sheets, nemu, m1)
    build_npc_preview(people, m1, sheets)
    build_nemu_preview(nemu)
    build_kaito_preview(kaito_sheets, sheets)
    build_ch1_rest_preview(more, interior, sheets, nemu, people, props)
    upscale(contact_sheet(list(faces.values()), hex_to_rgba(RAMPS["night"][2]), max_w=320), 4).save(
        os.path.join(PREVIEW, "faces.png"))
    build_ui_title_preview(ui, title, faces)
    build_room_preview(home)
    ch2_alley.build_preview(alley)   # preview/ch2_alley.png
    print("done")


if __name__ == "__main__":
    main()
