# 第 2 章 雨と傘（計画 2）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 動かせるルリが、雨の中で傘をさして歩けるようにする。ネムはランタンのふたの上に止まり、傘の下には雨の線が入らず、雨の音が屋根の下と傘の下で変わる。

**Architecture:** 傘（ふち・膜）は、ランタンと同じく、体とは別の絵をルリの子として重ねる（`Player/Umbrella.cs`）。体の絵は「傘を持つ腕」の入った別の組を、フラグが立っている間だけ `PlayerAnimator` が使う。
ネムは `NemuFollower` に「止まる」動きを足す。雨の線を傘で切る判定は Unity に頼らない `Logic/RainShelter.cs` に置いて NUnit で確かめる。音は今の `AmbiencePlayer`・`AreaZone`・`SoundEffects` に足す。
確かめる場所は、路地の確認用のシーン（`Ch2_AlleyPreview.unity`）。本番の場面（どこで傘を拾うか）は計画 4。

**Tech Stack:** Unity 2022.3.62f3（URP 2D）、C#（Logic は .NET 8 で `dotnet test Tools/LogicTests`）、Python / Pillow（絵＝`Tools/Art/`、音＝`Tools/Music/sfx.py`）。

**Spec:** `docs/superpowers/specs/2026-11-10-chapter2-design.md` の 3.2。見た目の決まりは `docs/SPEC.md` 11.1「第 2 章の傘とネム」。

**この計画より前に済んでいること**（やり直さない）：雨の線・はね・水たまりの輪・軒先のしずく・灯りの映りこみ（`Rendering/RainEffect.cs`・`EaveDrips.cs`、確認用のシーンに入っている）。傘をさしたルリの正面の立ち絵 1 枚（`Tools/Art/ruri_umbrella.py`。ユーザーの「良い」済み。膜は 30%）。

**この計画に入れないこと**：傘を拾う場面・台本（計画 4。ストーリー担当と決める）。水たまりの逆さの影の見せ方（計画 4。判定は計画 1 で済み）。父（剛）などの人物の絵（計画 3）。

## Global Constraints

- Unity 2022.3.62f3。画面は 480×270 のまま。絵は 1 ドット＝1/16 ユニット。**絵の縦横は偶数ドット**（`Tools/Art/STYLE.md` 6）。
- 絵は回転・拡大しない。光は左上から。左向きは専用の絵（`flipX` は使わない）。ルリは輪郭線なし＋月明かりのふち。寝ぐせ（猫の耳）をかくさない。
- **絵の手順（`STYLE.md` 1）**：資料を見る → 報告 → ユーザーの OK → 見くらべ → Unity で見てもらう → ユーザーの「良い」。1 つずつ。「良い」が出るまで次の絵に広げない。
- 傘の決まり（仕様書 11.1）：透明なビニール傘。ランタンの側へ傾ける（L1）。膜はルリ・ランタン・ネムより手前で、**不透明度 0.3**。ネムは「雨やどり」（N2）。腕は H1（画面の左がわの手＝本人の右手で、ひじを曲げて胸の前）。
- 前後の重なりは足元の Y で決める。ルリの持ち物はルリの `SortingGroup` の中の番号：体 0、ランタン 1（背中向きは −1）、止まったネム＝ランタン＋1、膜 20、ふち 21。
- 判定は `Assets/002_Scripts/Logic/`（Unity を参照しない）。テストは `Assets/002_Scripts/Tests/EditMode/`。
- **Unity を動かす間、ゲームの音を鳴らさない。音の設定を変えない**（ユーザーとの約束）。音の出来は、書き出した WAV をユーザーに聞いてもらって確かめる。
- 環境音の雨（`ambient_rain`）は確定。作り変えない。
- Unity を使う作業者は一度に 1 体。`python Tools/Bridge/unity_bridge.py`（`refresh` → コンパイルを 25 秒待つ → `logs` → `build ch2alley` → `play` …）。シーンを作り直すと `Assets/009_Rendering/M0_NightProfile.asset` が書き変わるので `git checkout --` で戻す。`ProjectSettings/PackageManagerSettings.asset` には触らない。
- `python Tools/Art/build.py` のあと、画素の変わっていない PNG は `git checkout --` で戻す。新しい絵は `pixel_check.py`。直さない指摘は `REVIEWED` に理由を書く。
- 作業者はコミットしない。親のセッションが点検してから、自分のファイルだけを `git add <パス>` でコミットする。push はしない。
- フラグの名前：`c2_has_umbrella`（立っている間、ルリは傘をさす）。

## Review Focus

- **向きを変えた瞬間**：ランタンは向きごとに手の位置へ瞬間に移る。期待：止まったネムと傘も同じコマで移り、1 コマでも元の位置に取り残されない。→ Task 4 Step 4。
- **傘をさしたままランタンを掛ける・置く・取る**：期待：掛ける・置く動きの間も傘が消えない。ネムはルリのほうへ移り、取り戻すとランタンのふたへ戻る。→ Task 4 Step 5、Task 6 Step 3。
- **エリアの移動・やり直し**（`NemuFollower.SnapToTarget`）：期待：止まっているネムは、移動の直後から止まる位置にいる。飛んで追いかけてこない。→ Task 4 Step 5。
- **序章の服と傘のフラグが同時**：期待：傘の絵が勝つ（第 2 章では序章の服のフラグはすべて立っているが、順番に頼らない）。→ Task 2 Step 3。
- **雨が止んでいる・屋根の下**：期待：傘の雨音は鳴らない。傘の絵は出たまま。→ Task 7 Step 4。

> **進み具合（2026-12-15）**：Task 1〜4・6・7（Step 2 以外）は済み（コミット a96414e〜3ae468b。どれも検査を通した）。残りはユーザーの返事が要る所：Task 5 の Step 2 から先（歩く・走る・動作の絵、ネムの触角、置いた時のネム）、Task 7 Step 2（音の候補を聞く）、Task 8（遊んで見てもらう）。
> 作りながら変えた所：傘の見本 8 体は残した（キー 4 で出す／消す。7 は動かせるルリの傘）。歩く絵ができるまで、傘ありの立ち絵を歩き・走りにも使う。確認用のシーンに軒下（Cover 0.5）の場所を置くのは、本番のシーン（計画 4）でいっしょにする。位置と並びの番号は `Player/UmbrellaLayout.cs` に 1 か所。Task 6 Step 3 のうち「フックに掛ける」は、このシーンにフックが無くて試せていない。

---

### Task 1: 傘の下に雨の線を入れない（Logic）

**Files:**
- Create: `Assets/002_Scripts/Logic/RainShelter.cs`
- Test: `Assets/002_Scripts/Tests/EditMode/RainShelterTests.cs`

**Interfaces:**
- Produces: `BlueNight.Logic.RainShelter`（構造体）。`public int Left, Right, FootY, Depth, Top;`（ワールドのドット座標。Y は上が大きい）。
  `public bool Covers(int landX, int landY)`、`public int HiddenBelowUp(int landY)`。

考え方：雨の線は「落ちる地面の点」（`landX`, `landY`）を持つ（`RainEffect.Drop`）。傘の真下の地面（傘の横幅 × 足元の前後 `Depth` ドット）に落ちるはずの線だけを、傘の高さ `Top` で切る。ルリより手前の地面に落ちる線は、傘の手前を通るので切らない。

- [x] **Step 1: テストを書く**

```csharp
static RainShelter Shelter() => new RainShelter { Left = 100, Right = 121, FootY = 40, Depth = 4, Top = 57 };

[Test] public void 傘の真下に落ちる線はかくれる()   => Assert.IsTrue(Shelter().Covers(110, 40));
[Test] public void 前後に 4 ドットまではかくれる()   { Assert.IsTrue(Shelter().Covers(110, 36)); Assert.IsTrue(Shelter().Covers(110, 44)); }
[Test] public void 手前の地面に落ちる線は切らない() => Assert.IsFalse(Shelter().Covers(110, 35));
[Test] public void 奥の地面に落ちる線は切らない()   => Assert.IsFalse(Shelter().Covers(110, 45));
[Test] public void 横にはみ出た線は切らない()       { Assert.IsFalse(Shelter().Covers(99, 40)); Assert.IsFalse(Shelter().Covers(122, 40)); }
[Test] public void 傘の高さから下をかくす()         => Assert.AreEqual(17, Shelter().HiddenBelowUp(40));   // Top − landY
[Test] public void 傘より上に落ちる点なら全部かくす() => Assert.AreEqual(0, Shelter().HiddenBelowUp(60));
```

- [x] **Step 2:** `dotnet test Tools/LogicTests --filter RainShelter` → コンパイルエラーで失敗するのを見る。
- [x] **Step 3:** `RainShelter` を実装する（`HiddenBelowUp` は `Math.Max(0, Top - landY)`）。
- [x] **Step 4:** 同じコマンドで 7 件とも PASS。`dotnet test Tools/LogicTests` 全体も PASS。

### Task 2: 傘を持つ体の絵に着がえる（PlayerAnimator）

**Files:**
- Modify: `Assets/002_Scripts/Player/PlayerAnimator.cs`（`Outfit`・`Dress()`・`PlayAction` の絵の選び方）

**Interfaces:**
- Produces: `public void AddOutfitWhile(string flag, DirectionalFrames idleFrames, DirectionalFrames walkFrames, DirectionalFrames runFrames, DirectionalFrames inspectFrames, DirectionalFrames hangFrames, DirectionalFrames placeFrames)`。
  `flag` が立っている間、その絵を使う。`AddOutfitUntil` の服より優先する。`hang`・`place` が空なら、ふだんの絵を使う。

- [x] **Step 1:** `Outfit` に `whileFlag`・`hang`・`place` を足し、`AddOutfitWhile` を書く。`Dress()` は「`whileFlag` が立っている最初の服 → 無ければ今までの `untilFlag` の順 → 無ければふだんの絵」。`Start()` は `outfits.Length == 0` でも今までどおり何もしない。
- [x] **Step 2:** `sh Tools/CodeCheck/check.sh`（既知の 3 つのエラー以外が出ないこと）。
- [x] **Step 3:** Unity での確かめは Task 6（確認用のシーン）でまとめて行う。そこで「序章の服を足したうえで `c2_has_umbrella` を立てる → 傘の絵になる」を 1 回見る。

### Task 3: 傘の絵を重ねる部品（Umbrella）

**Files:**
- Create: `Assets/002_Scripts/Player/Umbrella.cs`
- Modify: `Assets/002_Scripts/Rendering/RainEffect.cs`（線を切る・はねを出さない）

**Interfaces:**
- Consumes: `RainShelter`（Task 1）、`PlayerController.Facing / IsMoving`、`GameFlags.Has / Changed`。
- Produces:
  - `Umbrella.Flag = "c2_has_umbrella"`、`public bool Held { get; }`、`public void ForceHeld(bool? value)`（確認用。`null` でフラグに従う）。
  - `public void Configure(PlayerController owner, SpriteRenderer frame, SpriteRenderer film, PlayerAnimator.DirectionalFrames frameSprites, PlayerAnimator.DirectionalFrames filmSprites, Vector2Int offsetDown, Vector2Int offsetUp, Vector2Int offsetSide, float filmAlpha = 0.3f)`。オフセットは「足元のまん中から、絵の下のまん中まで」のドット数（正面は `(9, 25)`＝`ruri_umbrella.py` の LAYOUT「傘の左上 = R + (6, -9)」、絵 22×16、足元のまん中 (8, 32) から）。左向きは `offsetSide.x` の符号を返す。
  - `public bool TryGetShelter(out RainShelter shelter)`：`Held` のとき、今の傘の横幅・足元・`Depth = 4`・`Top = 足元 + offset.y + 8` を返す。
  - `RainEffect.SetShelter(Umbrella umbrella)`。

- [x] **Step 1:** `Umbrella` を書く。`LateUpdate` で、`Held` なら 2 枚を出し、向きの絵に替え、`owner` の位置 + オフセット（ドットに丸める）へ置く。`sortingOrder` は膜 20・ふち 21。膜の色は `(1,1,1,filmAlpha)`。`Held` でなければ 2 枚とも消す。歩いている間の上下の揺れは入れない（体の絵のコマで足りる。Task 5 で見て、要れば足す）。
- [x] **Step 2:** `RainEffect.Update`：`umbrella != null && umbrella.TryGetShelter(out s) && s.Covers(d.landX, d.landY)` の線は、`up < s.HiddenBelowUp(d.landY)` の間 `r.enabled = false`。その線が落ちきったときの `StartSplash` も呼ばない。
- [x] **Step 3:** `sh Tools/CodeCheck/check.sh`。Unity での確かめは Task 6。

### Task 4: ネムが止まる（NemuFollower）

**Files:**
- Modify: `Assets/002_Scripts/Player/NemuFollower.cs`、`Assets/002_Scripts/Player/Lantern.cs`（傘をさしている間だけ、背中向きの番号を −1 から −3 に）

**Interfaces:**
- Consumes: `Lantern.IsCarried`、`Lantern` の `transform` と `SpriteRenderer.sortingOrder`、`Umbrella.Held`。
- Produces: `public void ConfigurePerch(Umbrella umbrella, Lantern lantern, PlayerAnimator.DirectionalFrames lidFrames, Vector2Int lidOffsetDown, Vector2Int lidOffsetUp, Vector2Int lidOffsetSide, PlayerAnimator.DirectionalFrames rideFrames, Vector2Int rideOffsetDown, Vector2Int rideOffsetUp, Vector2Int rideOffsetSide)`。
  `lid`＝ランタンのふたの上（ランタンの絵の位置からのドット数。「ランタンの絵の下のまん中から、ネムの絵の下のまん中まで」。正面は `(2, 7)`＝LAYOUT のランタン左上 (11, 14)・8×12 と、ネム左上 (12, 7)・10×12 から。ほかの向きは Task 5 の絵が決まったら LAYOUT から写す）。`ride`＝ランタンが手に無い間、ルリの体に止まる位置（**肩か髪かは、ユーザーの返事待ち**。返事が来るまでは `rideFrames` を空にして、その間は今までどおり飛ぶ）。

- [x] **Step 1:** 止まるかどうか：`umbrella != null && umbrella.Held`。止まる先：`lantern.IsCarried` なら `lid`、そうでなければ `ride`（絵が空なら飛ぶ）。
- [x] **Step 2:** 止まっている間は `SmoothDamp` を使わず、毎コマ「止まる先の今の位置 + オフセット」に置く（ランタンの揺れと一緒に動く）。絵は `lidFrames`／`rideFrames` の向きの 0 コマ目。3〜5 秒に 1 度、0.15 秒だけ 1 コマ目（触角がぴくっと動く。「生きている動き」＝ストーリー担当の意見）。コマが 1 枚しか無ければ 0 コマ目のまま。
- [x] **Step 3:** `sortingOrder`：`lid` のときはランタンの番号 + 1。背中向きは、ランタンを −3、ネムを −2、傘の柄を −1 にする（ユーザーが選んだ背中の見本 U1 の並び。`Lantern.LateUpdate` の −1 を、傘をさしている間だけ −3 にする。体は 0 なので、傘なしの見え方は変わらない）。`ride` のときは、正面・横は 5、背中向きは −5。
- [x] **Step 4:** 向きが変わったコマに、止まる位置も同じコマで変わること（今の「0.2 秒おくれて振り向く」は、飛んでいる間だけ）。
- [x] **Step 5:** 飛ぶ ↔ 止まるの切りかえ：飛ぶ絵のまま止まる先へ `SmoothDamp` し、2 ドット以内に来たら止まる絵に替える。`SnapToTarget()` は、止まる条件のときは止まる位置へ直接置く。
- [x] **Step 6:** `sh Tools/CodeCheck/check.sh`。Unity での確かめは Task 6。

### Task 5: 絵（1 つずつ、ユーザーの「良い」で次へ）

**Files:**
- Modify: `Tools/Art/ruri_umbrella.py`、`Tools/Art/pixel_check.py`（`REVIEWED`）
- Create: `Assets/005_Textures/Characters/Ruri/ruri_umb_{idle,walk,run,inspect,hang,place}_{down,up,left,right}_{n}.png`、`ruri_umb_frame_{up,left,right}_0.png`、`ruri_umb_film_{up,left,right}_0.png`、`Assets/005_Textures/Characters/Nemu/nemu_perch_{down,up,left,right}_{0,1}.png`、`nemu_ride_{down,up,left,right}_0.png`

体の絵は、今の `ruri.compose` の各コマに「傘を持つ腕・手・持ち手・柄」を描き足して作る（正面の立ち絵と同じ作り）。コマ数は今のルリと同じ（待機 4・歩き 4・小走り 6・調べる 3・掛ける 5・置く 5、× 4 方向）。

- [x] **Step 1: 後ろ・左・右の立ち絵**。見くらべ（`Logs/ch2_work/umbrella/umbrella_v6.py` で作成中）からユーザーが選ぶ → 本物の絵にする → 確認用のシーンで見てもらう →「良い」。
- [ ] **Step 2: 止まったネムの向きごとの絵と、触角が動く 1 コマ**。同じ手順。
- [ ] **Step 3: 歩き・小走り**（4 方向）。腕は立ち絵と同じ形で、体の上下に合わせる。ランタンは歩くと揺れるので、ネムと傘の見え方を Unity で見てもらう。
- [ ] **Step 4: 調べる・掛ける・置く**（4 方向）。傘を持ったまま、ランタンの手だけが動く。今の掛ける・置くの絵は 24×32 なので、傘のオフセットが合うか確かめる。
- [ ] **Step 5: ランタンが手に無い間のネム**（`nemu_ride_*`）。**肩か髪かをユーザーが決めてから**描く。
- [ ] **各 Step の終わり:** `python Tools/Art/build.py` → 画素の同じ PNG を戻す → `python Tools/Art/pixel_check.py` → LAYOUT に置く位置を書く。

### Task 6: 確認用のシーンで、動かせるルリに入れる

**Files:**
- Modify: `Assets/002_Scripts/Editor/BlueNightSetup.Chapter2Alley.cs`、`Assets/002_Scripts/Rendering/UmbrellaPreview.cs`

**Interfaces:**
- Consumes: Task 2〜5 の全部。

- [x] **Step 1:** シーンを作る処理で、プレイヤーに `Umbrella`（子に膜・ふちの `SpriteRenderer`）を付け、`PlayerAnimator.AddOutfitWhile(Umbrella.Flag, …)`、`NemuFollower.ConfigurePerch(…)`、`RainEffect.SetShelter(…)` をつなぐ。置く位置の数字は `ruri_umbrella.py` の LAYOUT と同じ値を、出どころのコメント付きで書く。
- [x] **Step 2:** `UmbrellaPreview`：立ち姿 2 体はやめて、キー `7`＝動かせるルリの傘あり／なし（`Umbrella.ForceHeld`）、`6`＝膜 30%／50%、`5`＝雨の線を傘で切る／切らない（見くらべ用）。ブリッジ用の静的メソッド `UmbrellaOn / UmbrellaOff / FilmB / FilmC / ClipOn / ClipOff / State`。始まりは「傘あり・30%・切る」。
- [x] **Step 3:** ブリッジで確かめて撮る（`Logs/shots/ch2/`）：4 方向の立ち姿、歩いている途中、向きを変えた直後、ランタンを掛けたあと・置いたあと・取り戻したあと、雨の線を切る／切らないの見くらべ。`logs` に警告・エラーが無いこと。音は鳴らさない。
- [x] **Step 4:** 見本（`Logs/ch2_work/umbrella/`）と Unity の画面を、雨なしで 1 ドットずつ比べる（欠け・ずれが無いこと）。

### Task 7: 音

**Files:**
- Modify: `Tools/Music/sfx.py`、`Tools/Music/designs/se_plan.md`、`Assets/006_Audio/SE/se_manifest.json`（書き出しで更新）、`Assets/002_Scripts/Audio/AreaZone.cs`、`AmbiencePlayer.cs`、`PlayerAreaSounds.cs`、`docs/CREDITS.md`（素材を足したとき）
- Create: `Assets/002_Scripts/Audio/UmbrellaRainSound.cs`

**Interfaces:**
- Produces: `AreaZone.Cover`（0＝外、0.5＝軒下、1＝屋内。`Indoor` は `Cover >= 1`）、`AreaZone.Configure(Rect worldArea, string footstepGroup, float cover)`（今の `bool` 版は残して 1／0 に読みかえる）、`AmbiencePlayer.SetCover(float amount, float seconds = 1f)`（`SetIndoor(true)` は `SetCover(1)` と同じ。こもり方は `indoorCutoff`・`indoorDb` を `amount` でならす）。
  音のグループ名：`umbrella_rain`（ループ）、`lantern_place`、`shadow_notice`、`shadow_cornered`、`exit_blocked`、`chase_retry`、`place_denied`。

- [x] **Step 1: 音を作る**（`sfx.py`）。`umbrella_rain`＝ビニールに当たる雨（確定の雨の録音を元に、高い所を残して「ぱたぱた」を足す。つなぎ目の無いループ。`check_loops.py` で確かめる）。`lantern_place`＝ランタン立てを石畳に置く。残り 5 つは設計書 3.4 の使い回しを専用の音に替える。資料の音を聞いて書き出し、`se_plan.md` に作り方を足す。
- [ ] **Step 2: ユーザーに聞いてもらう**。`Tools/Music/out/` の WAV を渡す。「良い」が出たものだけ `Assets/006_Audio/SE/` に入れる。
- [x] **Step 3:** `AreaZone.Cover`・`AmbiencePlayer.SetCover` を足し、`PlayerAreaSounds` が今いる場所の `Cover` を渡す。確認用のシーンの軒下（`alleyEaveLefts` の範囲）に `Cover = 0.5` の `AreaZone` を置く（このシーンには音の部品が無いので、置くだけ。鳴らすのは本番のシーン＝計画 4）。
- [x] **Step 4:** `UmbrellaRainSound`：`SoundEffects.CreateLoop("umbrella_rain", transform)` の音量を、「`Umbrella.Held` かつ 雨が降っている（`RainEffect.Raining`）かつ `Cover < 0.5`」のとき 1、そうでなければ 0 へ、0.5 秒でならす。
- [x] **Step 5:** `sh Tools/CodeCheck/check.sh`。Unity では鳴らさない。本番のシーンに入れたあと（計画 4）、ユーザーに遊んで聞いてもらう。

### Task 8: ユーザーに見てもらう

- [ ] **Step 1:** 確認用のシーンで、傘をさして歩き回ってもらう（キーの説明、音が切ってあるかもしれないことを伝える）。
- [ ] **Step 2:** 聞くこと：傘とネムの見え方（4 方向・歩き）、雨の線を切る／切らないのどちらが良いか、ランタンを置いたあとのネムの居場所。
- [ ] **Step 3:** 返事を `docs/SPEC.md` 11.1 に記録する（版を上げ、変更履歴に 1 行）。`CLAUDE.md` の「現在の状況」も直す。
