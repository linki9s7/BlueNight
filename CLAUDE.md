# BlueNight — Claude 向けメモ

`docs/HANDOFF.md` は、2026-10-27 にクラウドから PC へ移したときの引き継ぎ書（ストーリー担当のセッションの持ち物）。道具の入れ方、絵の記法、曲で重視することは今も参考になる。状況・次の作業・ブランチ名は古い（今のブランチは `claude/m2-chapter1`）ので、今の状態は下の「現在の状況」と、`docs/SPEC.md` の変更履歴・`git log` で確かめる。

ドット絵・見下ろし型のストーリーアドベンチャー。逃げ出した「影」をランタンの光で追いつめ、
影が抱えていた「言えなかった言葉」を持ち主に届ける。仕様・決定事項・進捗は `docs/SPEC.md` にある。長いので、作業に関わる節と 11.1（決定事項）を読んでから始める。

## ユーザーとのやり取り

- 日本語で、専門用語を避けてわかりやすく説明する。
- 決定事項は `docs/SPEC.md` の 11.1 にまとめてある。変更するときは仕様書も更新する。
- ドット絵と音楽は Claude が制作する（ユーザーの決定）。仕上がりはプレビュー画像・試聴ファイルで確認してもらう。

## 構成

| 場所 | 内容 |
| --- | --- |
| `Assets/002_Scripts/Logic/` | 光と影のグリッド・マップ定義。**Unity 非依存**（`BlueNight.Logic.asmdef`、noEngineReferences） |
| `Assets/002_Scripts/Tests/EditMode/` | Logic の NUnit テスト（追いかけっこのシミュレーションを含む） |
| `Assets/002_Scripts/{Core,Player,Interaction,LightShadow,RunawayShadow,Dialogue,Rendering,Audio,World,Story,Title}/` | ランタイム（Assembly-CSharp）。World＝エリアの移動、Story＝演出の台本、Title＝タイトル画面 |
| `Assets/002_Scripts/Editor/` | メニュー **BlueNight**（M0／M1 シーン・第 1 章の素材を並べたシーンの自動生成）、テクスチャ・フォントの取り込み規則 |
| `Tools/Art/` | ドット絵生成（Python / Pillow）。`python Tools/Art/build.py` → `Assets/005_Textures/` と `Tools/Art/preview/`。点検は `pixel_check.py`。描き方のルールは `Tools/Art/STYLE.md`（絵を描く・直す前に読む。ユーザーと決めた手順と、点検で数える項目が書いてある） |
| `Tools/Music/` | 作曲（MIDI → FluidSynth → 仕上げ）。`python Tools/Music/build_bgm.py`、`ambience.py`、`check_loops.py`。全曲の一覧とルールは `Tools/Music/designs/bgm_plan.md` |

- 名前空間は `BlueNight.*`。クラス名と同じ名前空間は作らない（例：逃げた影は `BlueNight.Shadows.RunawayShadow`）。
- マップは `M1Map.Rows`（ASCII）が唯一の定義。シーン生成・テスト・プレビュー画像がすべてここを読む。
- シーンは手作業ではなくエディタスクリプトで生成する（再現できるように）。

## 確認方法（Unity 2022.3.62f3）

Unity エディタでプロジェクトを開いたままだとバッチモードは使えない（プロジェクトがロックされる）。
実行前にユーザーに Unity を閉じてもらうか、エディタ上での確認をお願いする。

```
# コンパイル確認＋EditMode テスト（Windows の例。パスは環境に合わせる）
"C:\Program Files\Unity\Hub\Editor\2022.3.62f3\Editor\Unity.exe" -batchmode -nographics -projectPath . ^
  -runTests -testPlatform EditMode -testResults Logs/test-results.xml -logFile Logs/unity.log

# M1 シーンの生成
"...\Unity.exe" -batchmode -nographics -projectPath . -executeMethod BlueNight.EditorTools.BlueNightSetup.BuildM1Scene -quit -logFile Logs/unity.log
```

コンパイルエラーは `Logs/unity.log` の `error CS` を探す。

**Unity を開いたままでの確認（v0.17〜）**：`Assets/002_Scripts/Editor/BlueNightBridge.cs` が `Temp/BlueNightBridge/` の命令を受け取る
（Unity 6 の公式 CLI 連携は 2022.3 では使えないための代わり）。メニューを押さなくても、シーンの作り直し・再生・撮影ができる。

```
python Tools/Bridge/unity_bridge.py refresh            # 変更の取り込み（スクリプトはコンパイル）
python Tools/Bridge/unity_bridge.py build gallery      # gallery / m1 / title / ch1 / ch2proto / ch2alley
python Tools/Bridge/unity_bridge.py play               # stop で停止
python Tools/Bridge/unity_bridge.py move 6 -6          # 再生中のルリを移動。face down/up/left/right で向き
python Tools/Bridge/unity_bridge.py capture Logs/shots/a.png --scale 2
python Tools/Bridge/unity_bridge.py logs               # 警告・エラー
python Tools/Bridge/unity_bridge.py screen Logs/shots/b.png   # 会話ウィンドウ（UI）ごと撮る。capture は UI が写らない
python Tools/Bridge/unity_bridge.py state              # 通しの確認：エリア・会話の文・フラグ（next／skip／interact／cell も）
```

**セリフを足したり変えたりしたら、会話ウィンドウを実際に出して確かめる**（ユーザーとの約束）。文字数を数えるだけでは足りない
（DotGothic16 は行の間隔が広く、数えて収まっていても表示ではみ出したことがある）。`say`（名前<TAB>本文。顔も出すなら 名前<TAB>本文<TAB>0<TAB>顔の名前、例 `kaito_smile`）でウィンドウに出し、`screen` で撮る。顔の一覧はシーンを作るときに集めるので、顔を足したらシーンを作り直す。
暗転と重なる場面（回想・章のタイトル）も見る。会話ウィンドウは暗転（ScreenFader）より手前に出る。

新しい C# を足した直後は、Unity のウィンドウが前に出るまでコンパイルされないことがある（その場合は Unity を一度前に出す）。
シーンを作るメニュー（2・3・4・6）は、メニュー 1 の設定（2D Renderer・足元の Y で前後を並べる）が済んでいなければ先に実行する。

`python Tools/Art/build.py` は Pillow の版が違うと、画素が同じでもファイルが書き変わることがある。画素の変わっていない PNG は元に戻してからコミットする。

Unity が無い環境（クラウドなど）では `sh Tools/CodeCheck/check.sh` で、Unity の参照 DLL（NuGet の Unity3D.SDK 2021.1）と
URP・Input System・UI の代用品（`Tools/CodeCheck/Stubs.cs`）を使って、型まで含めたコンパイルを確かめられる（Logic のテストは別に `dotnet test`）。

## 現在の状況（2026-12-15 時点。最新は `docs/SPEC.md` の変更履歴と `git log`）

- M0（2D 環境）：完了。M1（光と影のプロトタイプ）：**ユーザーが遊んで確認済み（「めっちゃ面白かった」）**。
- BGM 8 曲＋スティンガー＋環境音 4 種＋効果音（`Assets/006_Audio/SE/`、`se_manifest.json`、一覧は `Tools/Music/designs/se_plan.md`）は制作済み。
  Unity 側の再生も実装済み（`Assets/002_Scripts/Audio/`：`MusicDirector`・`ChaseMusic`・`AmbiencePlayer`・`SoundEffects`・`AreaZone`・`PlayerAreaSounds`、仕様書 8.8）。M1 と素材を並べたシーンに入っている。AudioMixer は使わない。
- ドット絵（第 1 章分）：商店街の建物・小物・タイル（`ch1_assets.py`）、人物と影（`npc.py`）、顔グラフィック 48×48（`portrait.py`）、UI・タイトル（`ui_title.py`）、ランタン屋の中（`ch1_interior.py`）、ルリの家（`room.py`）を制作済み。建物は横に並べるとき輪郭を 1 ドット重ねる。第 1 章のシーンに配置済み。全体の一覧と残りは `Tools/Art/art_plan.md`。第 1 章の素材は Unity のメニュー「BlueNight > 4. 第 1 章の素材を並べたシーンを作成」（`BlueNightSetup.Gallery.cs` → `Assets/001_Scenes/Ch1_ArtGallery.unity`）で並べて確認できる。
- M2（第 1 章の本番版）：序章と第 1 章は、会話・演出まで入り、タイトルの「はじめから」から最後まで通して遊べる。計画は `docs/M2_PLAN.md`。
  物語の設計図と台本 `docs/STORY.md`・人物のプロフィール `docs/CHARACTERS.md` は、ストーリー担当のセッションの持ち物（小さな共有の修正以外は触らない）。セリフを書くときは CHARACTERS.md の話し方と STORY.md 19 節の約束に合わせ、文字数は `python Tools/Story/count_lines.py` で確かめる。
- メニュー：1 プロジェクト設定、2 M0、3 M1、4 第 1 章の素材、5 音のデータ、6 タイトル画面、7 第 1 章のシーン（`Chapter1Maps` から 5 エリアとルリの家を並べる）、8 第 2 章の追いかけっこの試作、9 第 2 章の路地の絵を並べて歩けるシーン（`Ch2_AlleyPreview.unity`。絵の確認用。音・会話なし。雨が降る）。
- マップ：`Logic/Chapter1Maps.cs`（第 1 章の 5 エリアとルリの家・出入口のつながり）とテスト `Chapter1MapTests`、`Logic/Chapter2ProtoMap.cs`（第 2 章の試作）。ロジックのテストは Unity を開いたままでも `dotnet test Tools/LogicTests` で走る。
- 第 2 章：設計書 `docs/superpowers/specs/2026-11-10-chapter2-design.md`（ユーザー承認済み）と、計画 1（追いかけっこの試作。`Ch2_Proto.unity`）まで済み。人物は海斗の歩く絵と顔グラフィック（`Tools/Art/kaito.py`）、海斗の影（`Tools/Art/kaito_shadow.py`。試作に入れてある。ユーザーの「良い」済み。影は本人＋ふちの大きさが基本で、髪などを大きく伸ばさない）、走る絵（`kaito_run_*`。ユーザーの「良い」済み）まで。正面の顔は丸く見えたので直した（幅を細く、目を内へ、あごをすぼめる。ユーザーの「いいね」済み）。横顔も直した（口は顔の前のふちから短く、鼻を 1 ドット、あごの先に影色を置かない。ユーザーの「入れる」済み。経過は仕様書 11.1）。帽子なしの髪は「薄い」と言われたので、正面の生えぎわを直した（短い前髪を下ろす＝ユーザーの選び「C」。Unity で見て「まあいいか」。生えぎわは切れ目のない 1 本の線にし、こめかみで下げる。横向きも合わせた（ユーザー「直した後の頭でいいよ」）。顔グラフィックも、てっぺんの肌色の帯をなくして短い前髪を 3 房下ろした（案 P1。ゲームに入れた顔へのユーザーの返事はまだ）。仕様書 11.1「海斗の帽子なしの髪」）。帽子が脱げるのは影を届ける瞬間で、水たまりに落ちる（仕様書 11.1）。その絵（`Tools/Art/kaito_cap.py`。置く位置と長さは `LAYOUT`・`TIMING`）は作った（ユーザーの「良い」済み。確認用のシーンで再生中に 8 を押すと動く＝`Rendering/CapFallPreview.cs`。動きもユーザーの「良い」済み。本番の場面には未実装）。舞台は「閉まったバッティングセンターの裏の、雨の路地」で、建物・地面・小物の絵（`Tools/Art/ch2_alley.py` → `ch2_*.png` 34 枚）を足した（ユーザーが確認用のシーンで見て「室外機の位置が前すぎる気がするけどそれ以外はいい感じ」。室外機は壁ぎわへ寄せた。本番のマップには未配置）。雨（`Tools/Art/ch2_rain.py`、`Rendering/RainEffect.cs`・`EaveDrips.cs`）は、量と傾きをユーザーが Unity で見て決めた（線 150 本・6〜7 ドット・傾き 3:1。仕様書 11.1）。地面のはね・水たまりの輪・軒先のしずく・雨どいの水・灯りの映りこみまで確認用のシーンに入っている（再生中に 0＝雨あり／なし、9＝映りこみあり／なし。映りこみはユーザーが「入れる」）。**絵は縦横を偶数ドットにする**（奇数だと取り込みの基準が半ドットにずれ、Unity の画面でドットが欠ける・ずれる。帽子の絵は透明な列・行を足して直した。`Tools/Art/STYLE.md` 6）。傘をさしたルリは、立ち姿の 4 つの向きの絵がある（正面はユーザーの「良い」済み。背中は U1＝ネムも背中、左右ははじめ S2＝ネムがななめにこちらを見る、だったが、Unity で見たユーザーの希望で S1＝ネムも横を向く（横顔）に入れかえた。その横顔が「正面を向いて見える・ルリの方を見ている」と言われ、直し案 A・B・C からユーザーが B（飛ぶ絵と同じ頭。目は前寄り、触角は前と後ろへ 1 本ずつ）を選んで入れた。左向きは目の L 字も反転する（つやを左上に置き直さない。ユーザー「目の L 字が逆向いても同じ向きになってる」。飛んでいるネムの左向きも同じに直した＝`nemu.py` の `EYE_LEFT`。**ネムの左向きの横顔は、目のつやを右上に置く**＝光のきまりの、わざとの例外。光だけなら左上が正しいが、つやが毛と同じ色で見えず、黒目の欠け方が目の向きに見えるため。調べた上でユーザーが「今のまま」）。横顔ぜんたいの「良い」と、背中の返事はまだ）（透明なビニール傘をランタンの側へ傾ける・膜 30%（Unity で見てユーザーが 50% から変更）・画面の左がわの手（本人の右手）でひじを曲げて持つ。**雨のあいだ、ネムは飛ばずにランタンのふたの上に止まる**＝ユーザーの案。仕様書 11.1「第 2 章の傘とネム」。絵は `Tools/Art/ruri_umbrella.py`。確認用のシーンに立ち姿が並んでいて（暗がりと防犯灯の下）、再生中に 7＝出す／消す、6＝膜 30%／50%＝`Rendering/UmbrellaPreview.cs`。正面の 1 枚はユーザーの「良い」済み。作る順番は計画 2 `docs/superpowers/plans/2026-12-15-chapter2-rain-umbrella.md`）。計画 2 は、ユーザーの返事が要らない所まで作った（確認用のシーンだけ。本番の場面はまだ）：動かせるルリが傘をさす（`Player/Umbrella.cs`、体の絵は `PlayerAnimator.AddOutfitWhile`）、傘の下の雨の線を出さない（`Logic/RainShelter.cs`）、ネムがランタンのふたに止まる（`NemuFollower.ConfigurePerch`）。位置と並びの番号は `Player/UmbrellaLayout.cs` の 1 か所（絵の `LAYOUT` の写し。変える時は両方）。確認用のシーンのキーは 7＝動かせるルリの傘あり／なし、6＝膜、5＝雨を傘で切る／切らない、4＝見本 8 体。傘をさして歩く絵（`ruri_umb_walk_*` 16 枚。腕は振らず、上半身が上がるコマは傘も 1 ドット上がる＝`UmbrellaLayout.WalkLift`）も確認用のシーンに入れたが、ユーザーに「正面だけ傘を持つポーズができててほかは全然」と言われた（横と背中の腕が下がったままだった）。**傘は本人の右手、ランタンは本人の左手**。右向きは腕を直した（案 RC＝手前の腕のひじを曲げて胸の前で柄をにぎる。ユーザー「RCでいい」。ランタンとネムは前へ 2 ドット。傘をさしている間のランタンの位置は `Lantern` が `UmbrellaLayout` を読む）。左向き（手前の手でランタン、奥の手で傘）と背中の腕はこれから。残り（ユーザーの返事待ち）：傘の小走り・調べる・掛ける・置く絵（小走りは今、歩く絵を速く出す）、ネムの触角が動く 1 コマ、ランタンを置いた時のネムの居場所、音の候補 8 つを聞いてもらう（`Tools/Music/out/se_candidates/`。ゲームには未収録。「良い」が出た WAV が元＝`Tools/Music/designs/se_plan.md`）、遊んでもらう。ほかの人物の絵・マップと物語の計画は、まだ書いていない。
- 人物以外の素材は、実物の写真と見比べて描き直している途中（手順は `Tools/Art/STYLE.md` 1。済んだものは `docs/SPEC.md` 11.1）。
- ポストエフェクトは 480×270 のまま処理する（ミクセルを作らないため。2 段カメラ構成は採らない、仕様書 7.6）。
- **人物のリデザイン（v0.16）**：ルリは輪郭線なし＋左上の縁に月明かり（`Tools/Art/chara.py`・`ruri.py`）。ぱっつんロング、**猫の耳のような寝ぐせはチャームポイント（消さない）**、大きな青い目と眉、淡い青のルームワンピース。案の比較は `Tools/Art/concept_chars.py`。ネム（`nemu.py`、口は描かない）と町の人（`townsfolk.py`）も同じ描き方で仕上げ済み。これから描く人物も同じ描き方で。
- ドット絵：光はどの向きでも左上から。左向きは専用の絵（`ruri_*_left_*`）で、`flipX` は使わない。新しい絵を足したら `pixel_check.py` でダブり・バンディングを確認し、直さないものは理由を `REVIEWED` に書く。
- 音源：楽器は MuseScore General（MIT）。Salamander Grand Piano はユーザーの判断で不採用（低音がリズムに合わせて「ドシン」と響くのが不快）。クレジットは `docs/CREDITS.md`。
- 環境音は `Tools/Music/sources/` の録音を素材に組み立てる。**雨と波は確定（変えない）**。0 A.D. の素材は使わない（ユーザーの判断）。
- **TODO（ユーザーの依頼・忘れないこと）：虫の声は合成のまま。ローカル環境に切り替えたら、商用利用できる録音（Freesound CC0、Sonniss GDC バンドルなど）に差し替える。**ローカル環境では Sonniss GDC バンドルや Freesound（CC0）でさらに質を上げられる（仕様書 8.6）。素材を足したら `docs/CREDITS.md` と `sources/README.md` に記録する。
