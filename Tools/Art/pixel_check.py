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
    "Characters/Shadows/shadow_kaito_move_right_1": "帯（1 本・3 ドット）：前のこぶしの光るボールが、ふちの色が上（水色）から下（明るい水色）へ切りかわる高さにあるため。陰影の帯ではない",
    "Characters/Shadows/shadow_kaito_move_left_1": "帯（1 本・3 ドット）：前のこぶしの光るボールが、ふちの色が上（水色）から下（明るい水色）へ切りかわる高さにあるため。陰影の帯ではない",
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
    "Home/desk": "机 D3 の仕上げ版（ユーザーが選んだ、2026-12-12）：上棚の本の背のあいだと棚の中の暗い 1 ドットはすき間（形の線）。"
                 "鉛筆立ての赤い点は鉛筆の先。15 色（本の背の色 5 つと鉛筆立て）",
    "Home/kitchen_table": "テーブル T4a（ユーザーが選んだ、2026-12-12）：テーブルクロスの裾の緑の線は柄（形の線）。左の角のそばの 1 ドットは布の折り目。"
                          "光の向き（tee）：垂れたクロスは手前の角が左右に広がる形で、影は右の端に別の色（stone6）で置いている",
    "Faces/": "目・口・めがね・口ひげなどの顔の細部（形の線）は陰影の帯ではない。v0.16 の顔は輪郭線が無いので、"
              "目やめがねのふちの紺が「輪郭の段差」として数えられることがある（ダブりではない）",
    "Characters/Kaito/": "第 2 章の海斗（試作 v8 をユーザーが承認、2026-12-12。輪郭線なし・月明かりの縁取り）。"
                         "バンディング：正面の帽子のベルトとまつげに挟まれた額の 1 行の肌、横向きの腕と胴のあいだにのぞく 1 列のジャージ、"
                         "左向きの斜めに下ろした 1 ドット幅の腕（光の側を明るい肌）、歩幅の脚の段差とボールに接するズボンの影は、形の線。"
                         "浮いた AA 候補：ほお・くつのつや・サポーターの角・ツンツンの髪の先・奥の手は形の細部。"
                         "光の向き：hair の系統は髪と紺のズボン（基本が hair3）、tee は T シャツ・ボール・くつ、skin は顔と腕で共有しているので、"
                         "系統の重心では逆に見える（陰影は chara.py の自動で、部品ごとに右下が影・左上の縁が光）。"
                         "正面の顔（v5 の F8、ユーザーの「いいね」、2026-12-13）：内へ寄せた目のまつげの斜めの線と、口角・ほおの赤み・あごの線に挟まれた肌は"
                         "顔の形の線（帯ではない）。額の右はし（もみあげの横）の影の 1 ドットとほおの赤みは形の細部",
    "Characters/Kaito/kaito_run_": "走る絵（2026-12-13）：上の説明と同じ帯のほかに、正面・後ろ姿のボールの縫い目（ななめ 2 ドット）と球の影、"
                                   "横向きの閉じる形（1・4 コマ目）で体の横のこぶしと T シャツの間にのぞく 1 列のジャージ。どれも形の線",
    "Characters/Kaito/kaito_nocap_run_": "走る絵（2026-12-13）：上の説明と同じ帯のほかに、正面・後ろ姿のボールの縫い目（ななめ 2 ドット）と球の影、"
                                         "横向きの閉じる形（1・4 コマ目）で体の横のこぶしと T シャツの間にのぞく 1 列のジャージ。どれも形の線",
    "Characters/Kaito/kaito_nocap_": "帽子なし正面の生えぎわ（案 C、ユーザーが選んだ、2026-12-14）：前髪の先のあいだから眉の上にのぞく肌と、目のわきの肌は顔の形の線（帯ではない）。"
                                     "浮いた AA 候補：前髪の中間色の毛すじ 2 ドットは髪の房の細部。"
                                     "左向き（2026-12-15、横顔も正面に合わせた）：額の上の前髪の下の縁に並ぶ暗い髪 3 ドットは、生えぎわの線（帯ではない）",
    "Faces/face_kaito": "第 2 章の海斗の顔（目は E2・ばんそうこう無し。ユーザーが選んだ、2026-12-12・13）。"
                        "バンディング：ひとみのこはくの段（i・I・o が斜めに並ぶ）、目の中の肌のすき間、帽子のアジャスターの穴の髪のつや（髪の房のつや）、"
                        "口の中・食いしばった歯の線は形の線。ダブり：上まぶたの角と、しかめ顔の「>」につぶった目の線（目のふちの紺を輪郭と数えている）。"
                        "浮いた AA 候補：耳のふち・えりの角・帽子のつや・髪の先・眉のそば・口角・汗の点は形の細部。"
                        "光の向き：ひとみは上が濃く下が明るい（face_ruri と同じ照り返し）。tee は T シャツがあごの影の下にのぞく形で、陰影の向きではない",
    "Characters/Nemu/": "v0.17（4 方向・丸い頭と大きな目）：前羽の赤茶の帯・目玉模様・おなかの節・目とほおは模様・形。"
                        "光の向き：外へふくらむ細い尾は 1 ドット幅で全部が縁の光になり、下のほうに明るい色が集まる",
    "Faces/face_nemu": "目玉模様の縁・羽の筋・触角の羽毛・前羽の帯は模様。羽のふちの明るい線は光が透けた縁（月明かりの縁取り）で、"
                       "輪郭の内側の帯ではない。光の向き：尾の縁の光が下にある（Characters/Nemu と同じ）",
    "Props/puddle_moon": "光の向き：水面の揺らぎ（明るい線）は映り込みで、陰影ではない",
    "Characters/Kaito/kaito_cap_": "帽子が水たまりに落ちる場面（kaito_cap.py、2026-12-13）：浮いた AA 候補はボタン・つばの先・ベルトの白の端で、形の細部。"
                                   "バンディング（kaito_cap_puddle）：水ぎわの光の線と、その下の手前の逆さの像（1 行）は水面の映り込みで、陰影の帯ではない",
    "Effects/fx_rain_": "雨（ch2_rain.py、2026-12-13）：網点・ノイズの割合は、はね・しずく（離れた 1〜2 点）・雨どいの水の広がりの点と、"
                        "消えかけの雨の輪（最後のコマをわざと点線にした）を数えたもので、面のディザリングではない",
    "Effects/fx_cap_splash_": "着水のしぶき（kaito_cap.py）：光の向き（moon）は、はねた粒の明るい点（moon2）が上、輪（moon1 の粒）が下にあるためで、陰影ではない",
    "Buildings/": "光の向き：建物は屋根・壁・窓・基礎で素材が違い、系統全体の重心では判断できない（部品ごとに左上の光を確認済み）。"
                  "窓の明かりは光源なので陰影の向きとは関係ない。"
                  "庇の瓦の筋（ランタン屋 A2）・『たばこ』の板（おばあちゃんの店 G1）・板張りの継ぎ目（待合所 S1）は形と模様",
    "Props/a_sign": "A 型看板 A1（ユーザーが選んだ、2026-12-11）：枠は 1 ドット幅の部材で、明暗は部材の面の向き。光の向き：黒板とチョークは素材と模様",
    "Props/sign_overhead_temp": "第 2 章の試作の頭の上の看板（前の A 型看板の絵をそのまま残した仮の絵）：黒板のチョークの線は模様",
    "Props/mailbox": "丸ポスト R2（ユーザーが選んだ、2026-12-11）：丸い胴の左 1 列のつやと右 2 列の影は、円柱の明暗。取り出し口の戸は暗い赤の継ぎ目（模様）",
    "Props/pot_plant": "花の 1 ドットは模様（AA ではない）",
    "Tiles/manhole": "ふたの格子は模様",
    "Props/power_pole": "電柱 P1（ユーザーが選んだ、2026-12-11）：柱の明・中・影の 1 列ずつと、腕木の棒・がいしは部材の形。"
                        "光の向き：黒と黄の縦じま（ひざから肩の高さ）・左に吊った変圧器の暗い色・上のがいしの白は模様と素材の色。11 色",
    "Interior/grandfather_clock": "柱時計 C2（ユーザーが選んだ、2026-12-11）：軒・文字盤のふち・ガラス戸の枠は 1 ドットの形の線。"
                                  "振り子は棒（暗い真ちゅう）が円板（明るい）の上にあるので、光の向きでは逆に見える。"
                                  "11 色（木 4・文字盤 2・ガラス 2・真ちゅう 2・輪郭）",
    "Interior/counter": "カウンター K2（ユーザーが選んだ、2026-12-11）：はめ板はくぼんだ板なので、下と右のふちが光を受ける（1 ドットの L 字）。"
                        "天板の前のふちの月明かりと、台輪の 1 行は形の線。光の向き：いちばん明るい brown3 が天板の前のふちに横一列に並ぶため、"
                        "系統の重心では逆に見える。11 色",
    "Interior/workbench": "作業台 W1（ユーザーが選んだ、2026-12-11）：引き出しの板と仕切りの線、ガラスのほや 3 本は形の線。"
                          "取っ手の真ちゅうの点は模様。13 色（緑のマットとスタンドのかさ、万力、ねじ回しの赤が入るため）",
    "Interior/rug": "ラグ R2（ユーザーが選んだ、2026-12-11）：縁取りの帯の内側の 1 ドットの赤い線、メダリオンの菱形の線、四隅の模様、"
                    "短い辺の房は模様",
    "Interior/hanging_lamp": "吊りランプ A3w（ユーザーが選んだ、2026-12-11）：笠は平たい円板で 2 行（上の面と裏）なので、1 行ずつの帯に見える。"
                             "細い針金の枠は輪郭なしの 1 ドットの線。光の向き：笠の白は moon3 で、stone のいちばん明るい色（stone7）は"
                             "笠の右の影の側。いちばん暗い stone3 は左右に広がる針金なので、重心では逆に見える。点いた絵は 11 色",
    "Props/beer_crates": "ビールケース N3（ユーザーが選んだ、2026-12-11）：上の面の王冠の並び・窓からのぞくびんとそのつや・ロゴの文字の"
                         "かたまりは模様で、陰影の帯や AA ではない。光の向き（brown）：びんの暗い色とつやは窓の中の模様",
    "Props/vending": "自動販売機 V2（ユーザーが選んだ、2026-12-11）：見本の窓の 2 ドットの商品・棚の下のボタンの列・上の看板のロゴは模様。"
                     "光の向き（warm）：光るボタンと商品の色で、陰影ではない。14 色",
    "Props/lamp": "街灯 L2（Props/lamp*）・L1（Props/lamp_house*）（ユーザーが選んだ、2026-12-11）：柱は 2 ドット（左が明るい）で、"
                  "柱の形そのもの。腕・吊り金具は 1 ドットの部材。L1 の蛍光灯は 1 行の光る管。"
                  "off の光の向き：消えた玉の灰色と金属の色は素材の色",
    "Props/curve_mirror": "カーブミラー M1（ユーザーが選んだ、2026-12-11）：鏡に映った夜の町（空・家並み・道の白い線）と、オレンジの縁の輪は模様。"
                          "光の向き（stone）：映り込みの道と白い線、注意の板の白で、陰影ではない",
    "Props/trash_bin": "ごみ箱 T1（ユーザーが選んだ、2026-12-11）：ひし形の金網と、縁にかぶせた白い袋の折り返しは模様",
    "Props/bus_sign": "標識 Q1（ユーザーが選んだ、2026-12-12）：丸い板の青い横の帯（2 行。上が明るい）は標識の模様",
    "Props/lantern_stand": "金属の三脚（M2、ユーザーが承認、2026-11-18）：脚・フック・横の支えは 1 ドット幅の線（帯ではない）。"
                           "棒の先・脚の先の黒い点は部品の形（AA ではない）。光の向き（stone）：いちばん暗い色は上の黒い金具と脚の先の黒で、"
                           "陰影ではなく素材の色（脚は左が明るく右が暗い）",
    "Props/gate_lamp": "門柱灯（B3、ユーザーが承認、2026-11-18）：笠の上の面と正面の 1 行ずつ・ガラスの段は形（帯ではない）。"
                       "光の向き（stone）：いちばん暗い色は上の黒っぽい金属のかさと台の輪で、陰影ではなく素材の色（柱は左が明るく右 2 列が影）",
    # 第 2 章の雨の路地（ch2_alley.py、2026-12-13。ユーザーの確認はまだ）
    "Buildings/ch2_bc_net": "防球ネット：網の目のひし形の線は網そのもの（網点・ディザではない）。上のワイヤ・中ほどのロープは 1 ドットの線。"
                            "支柱の鉄骨（左が明るい柱・右が暗い柱・中の斜めの材）は部材の形",
    "Buildings/ch2_bc_net_end": "網の右はしの支柱：鉄骨の左右の柱と斜めの材は部材の形（帯ではない）",
    "Props/ch2_bc_light_off": "消えた照明塔：鉄骨の支柱の柱と斜めの材、丸い灯りの縁は部材の形。光の向き（stone）：いちばん暗い色は枠の鉄で素材の色",
    "Buildings/ch2_bc_inside": "網ごしの中：通路の仕切りの柱・打席の屋根の波・球のレールと白い球は形と模様。光の向き：機械と白い球の明るさは素材の色",
    "Buildings/ch2_bc_wall": "壁の的の白いペンキの線と、ボールの当たった跡（ペンキがはげた灰色のかたまり）は模様",
    "Buildings/ch2_back_wall": "店の裏：面格子の縦の棒・換気扇の格子・トタンの縦の波・ひさしの波板・長いすの板は形と模様",
    "Buildings/ch2_fire_escape": "非常階段：段（明るい踏み面とけこみ）・手すりの縦の棒・斜めの手すりは部材の形",
    "Buildings/ch2_fence_tin": "トタンの塀：縦の波（4 ドットごとの山と谷）とさびの筋は模様",
    "Props/ch2_trash_station": "ごみ置き場：金網の縦の針金と横の桟、袋の結び目は形。光の向き（stone）：いちばん明るい色は白い袋と貼り紙で素材の色",
    "Props/ch2_downpipe": "雨どい：パイプの 3 列（明・中・影）と留め金は円柱の明暗と部材の形",
    "Props/ch2_gas_pipes": "ガスのメーター：管の 2 列（明・影）と横の管は円柱の明暗と部材の形",
    "Props/ch2_bc_sign_off": "消えた看板：カタカナの字・ボールの縫い目・ふちの豆電球は模様。光の向き（red）：赤い字（右）とボールの縫い目（左）は模様の色",
    "Props/ch2_ball": "ボール（5x5）：赤い縫い目の点は模様（ノイズではない）",
    "Props/ch2_push_sign": "スタンド看板：赤い字と、柱・台の明暗は模様と部材の形",
    "Props/ch2_umbrella_lost": "忘れ傘：持ち手の曲がり・たたんだビニールのひだ（明・中・影の縦の筋）は形",
    "Props/ch2_ac_unit": "室外機：羽根の十字の格子と通気の切れ目は模様",
    "Tiles/ch2_": "石畳・みぞ：石の上のふちの光・ぬれたつやの横の筋・目地の水は模様（ノイズではない）。"
                  "光の向き：つやの筋の場所は石ごとに散らしたので、系統の重心では判断できない（石ごとに上のふちが明るい）",
    "Props/ch2_push_planter": "車輪つきの植木鉢：葉のかたまりの明るい点（左上の光）は葉の形（AA ではない）",
    "Props/ch2_puddle": "水たまり：映った空の横の筋は映り込みで、陰影ではない",
    # 第 2 章の傘をさしたルリ（ruri_umbrella.py、2026-12-14。ユーザーが見くらべの絵で L1・膜 C・腕 H1・ネム N2 を選んだ）
    "Characters/Ruri/ruri_umb_idle_down": "傘を持つ体：バンディングの増えた分は、斜めの 1 ドットの柄（stone4）が髪・マフラーのふちと平行に走る所と、"
                                          "ひじで折れた 1 ドット幅の腕（光の側を明るい肌）で、形の線。浮いた AA 候補の増えた分は手の 2x2 の角と J の先。"
                                          "20 色：ルリの 16 色に、傘の持ち手と柄の stone 4 色（白い J・曲がり・暗いふち・柄）が加わるため（持ち物の色）",
    "Characters/Ruri/ruri_umb_frame_down": "傘のふち・骨：ノイズの割合は、膜の上の水滴（moon3 の 1 点）と、とぎれた骨・ふちの 1 ドットの線を数えたもので、面のノイズではない",
    "Characters/Nemu/nemu_perch": "ランタンにとまったネム：光の向き（glow）は、羽のすそ（L＝glow3）にランタンの光が下から当たる絵なので、明るい色が下に集まる（わざと）。"
                                  "帯・浮いた AA 候補は羽の筋と触角の先で、飛ぶ絵（nemu_fly_down）と同じ種類",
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
