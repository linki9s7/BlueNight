"""第 2 章の試作で、ランタンと見間違えないための小物：門灯（点いている・消えている）とランタン立て。

門柱灯：タイル張りの門柱の上の小さな灯り（暖色。案 B3、下のコメント）。
ランタン立て：たたむと小さくなる金属の三脚（案 M2、下のコメント）。
光はどの絵も左上から（STYLE.md 5）。輪郭は 1 ドットの紺。
"""
from build import from_map
from palette import color

# 門柱灯（16x28、足元がピボット）：細いタイル張りの門柱の上の小さな灯り（ユーザーが B3 を承認、2026-11-18）。
# 見た写真：建材サーチ「門柱・門袖を照らす『門柱灯』とは」 https://kenzai-search.jp/column/articles/CYJuXfHf
# - 柱：細長いタイル張り（縦の目地 2 本、横の目地は列ごとに半分ずらす）、少し張り出した平らな笠。表札・インターホンは無し。
# - 灯り：小さな太鼓形。黒っぽい金属のかさ（上）と台の輪（下）に光るガラスがはさまる。柱の幅の約半分。
# - 灯りの色は暖色（白い案と並べて、ユーザーが暖色を選んだ）。
# 1 ドット ≈ 5 cm：柱 10 ドット幅（50 cm）、笠まで 22 ドット（110 cm）、全体 28 ドット。
GATE_LAMP = [
    "......OOOO......",
    ".....OmmMMO.....",   # 金属のかさ
    ".....OGggkO.....",   # ガラス（つやは左上）
    ".....OgggkO.....",
    ".....OggkkO.....",
    ".....OmmMMO.....",   # 台の輪
    "..OOOOOOOOOOOO..",
    "..OccccccccCCO..",   # 笠（上の面）
    "..OppppppppPPO..",
    "..OOOOOOOOOOOO..",
    "...OppjppJPPO...",   # 柱：タイルの目地（右 2 列は影の面）
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjjjJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OjjjppJJJO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjjjJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OppjppJPPO...",
    "...OOOOOOOOOO...",
]


def gate_lamp(on):
    key = {
        "O": color("night", 1),
        "m": color("stone", 3), "M": color("stone", 2),        # 金属のかさ・台（黒っぽい）。左が明るい
        "c": color("stone", 6), "C": color("stone", 5),        # 笠の上の面
        "p": color("stone", 5), "P": color("stone", 4),        # 柱の面（左は明るく、右 2 列は影）
        "j": color("stone", 4), "J": color("stone", 3),        # 目地（明るい面／影の面）
    }
    if on:   # 暖色の灯り（ユーザーが選んだ色）
        key.update({"G": color("warm", 6), "g": color("warm", 5), "k": color("warm", 4)})
    else:    # 消えている：くもったガラス
        key.update({"G": color("stone", 6), "g": color("stone", 5), "k": color("stone", 4)})
    return from_map(GATE_LAMP, key)


# ランタン立て（16x24、足元がピボット）：たたむと小さくなる、銀色の金属の三脚。
# 実物の折りたたみ式の金属の三脚ランタンスタンドの写真を見て描いた（ユーザーが M2 を承認、2026-11-18。木はやめて、たたむと小さくなる金属に）。
# 黒い頭の金具から 3 本の脚が広がり、まん中のフックにランタンを吊るす。脚の先と横の支えは黒。
# 奥の脚（足先が高い所＝奥）はランタンの後ろを通るので、ランタン立てはランタンより奥に描く（Lantern の SortingGroup）。
# ランタンの吊るす位置：足元の中心から (0, 6) ドット（Lantern.hangOffset）。
LANTERN_STAND = [
    ".......OO.......",
    "......OstO......",   # 頭の金具の上の棒の先
    ".....OkkKKO.....",   # 頭の金具（黒）
    ".....OKKKKO.....",
    "....OSOtsOsO....",   # フック（まん中）・脚の付け根
    "....OSOtsOsO....",
    "....OSOtOOsO....",
    "....OSOtOOsO....",
    "...OSOOtO.OsO...",   # 左の脚（光の側）・奥の脚・右の脚（影の側）
    "...OSOOtO.OsO...",
    "...OSOOtO.OsO...",
    "...OSOOtO.OsO...",
    "..OSO.OtO..OsO..",
    "..OSO.OtO..OsO..",
    "..OSO.OtO..OsO..",
    "..OSO.OtO..OsO..",
    ".OSO..OtO...OsO.",
    ".OSkkkkkkkkkksO.",   # 横の支え（黒）
    ".OSO..OtO...OsO.",
    ".OSO..OKO...OsO.",   # 奥の脚の足先（黒）
    "OSO....O.....OsO",
    "OSO..........OsO",
    "OKO..........OKO",   # 手前の脚の足先（黒）
    ".O............O.",
]
LANTERN_STAND_KEY = {
    "O": color("night", 1),
    "K": color("stone", 2), "k": color("stone", 3),                          # 黒い金具（k は光の当たる左の面）
    "S": color("stone", 6), "s": color("stone", 5), "t": color("stone", 4),  # 銀の脚：明るい／中間／影
}


def build(save):
    out = {
        "gate_lamp_on": save(gate_lamp(True), "Props", "gate_lamp_on.png", clean=True),
        "gate_lamp_off": save(gate_lamp(False), "Props", "gate_lamp_off.png", clean=True),
        "lantern_stand": save(from_map(LANTERN_STAND, LANTERN_STAND_KEY), "Props", "lantern_stand.png", clean=True),
    }
    return out
