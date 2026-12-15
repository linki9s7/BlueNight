using BlueNight.Core;
using BlueNight.LightShadow;
using BlueNight.Player;
using BlueNight.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Tilemaps;

namespace BlueNight.EditorTools
{
    /// <summary>
    /// 第 2 章「雨の路地」の絵（Tools/Art/ch2_alley.py → ch2_*.png 34 枚＋大きい水たまり）を、ゲームの夜の灯りの下で見るためのシーン。
    /// 並びは見本 Logs/shots/ch2/alley_scene_v1.png（ch2_alley.py の alley_scene()）を再現し、右へ店の裏を足して長くした。
    /// ルリを歩かせて見て回れる。追いかけっこ・会話・音は入れない。
    ///
    /// 座標は見本と同じ「ドット」（左上が原点、下向きが +）で書く。ワールドへは x/16、y は (272 − y)/16。
    /// 石畳の 1 行目（見本の y 144〜160）がワールドの y 7〜8、塀の足元（見本の y 272）が y 0。
    /// </summary>
    public static partial class BlueNightSetup
    {
        const string Chapter2AlleyScenePath = "Assets/001_Scenes/Ch2_AlleyPreview.unity";
        const int AlleyGround = 144;        // 見本の GROUND_Y：壁の足元
        const int AlleyBottom = 272;        // 見本の下の端（タイルの行の終わり）＝ワールドの y 0
        const int AlleyWidth = 800;         // 見本（480）より右へ長く：50 タイル
        const int AlleyNetW = 32, AlleyNetH = 96, AlleyBcWallH = 48;

        [MenuItem("BlueNight/9. 第 2 章 路地の絵を並べたシーンを作成", priority = 28)]
        public static void BuildChapter2AlleyScene()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;

            EnsureProjectConfigured();
            EnsureFolder("Assets/001_Scenes");
            EnsureFolder(TileAssetFolder);
            EnsureFolder("Assets/009_Rendering");
            AssetDatabase.ImportAsset(TexturesRoot, ImportAssetOptions.ImportRecursive | ImportAssetOptions.ForceUpdate);

            var lit = AssetDatabase.LoadAssetAtPath<Material>(SpriteLitMaterialPath);
            var unlit = AssetDatabase.LoadAssetAtPath<Material>(SpriteUnlitMaterialPath);
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // 夜の見え方は第 2 章の試作（Ch2_Proto）と同じ：月明かり・夜のプロファイル・ランタン・暗がりのタイル
            Camera camera = CreateCamera();
            CreateMoonlight();
            CreateVolume();

            var root = new GameObject("Ch2 Alley Preview");
            Tilemap overlay = AlleyGroundTiles(root, lit, unlit);
            AlleyBattingCenter(root, lit);
            AlleyShopBacks(root, lit);
            AlleyProps(root, lit);
            AlleyPeople(root, lit);
            // 傘をさしたルリの見本 8 体＝4 つの向き × 2 か所と、確認用の切り替え（UmbrellaPreview。キー 7＝動かせるルリの傘、6＝膜、5＝雨を切る、4＝見本）
            UmbrellaPreview umbrellaPreview = AlleyUmbrella(root, lit, unlit);
            AlleyColliders(root);

            // 暗がり：灯りの届かない地面を暗くする（試作と同じ仕組み。ここでは影の追いかけっこは無い）
            var world = new GameObject("Shadow World").AddComponent<ShadowWorld>();
            world.Configure(AlleyShadowRows(), overlay, LoadTile("overlay_dark"), LoadTile("overlay_cast_shadow"));

            PlayerController player = CreateRuri(lit, AlleyFoot(236, AlleyGround + 52), withLanternLight: false);
            CreateLanternAndInteractor(player, unlit);
            player.GetComponent<PlayerInteractor>().Lantern.SetAllowPlacing(true);
            CreateNemu(lit, player);
            Umbrella umbrella = AlleyWalkingUmbrella(player, lit);   // 動かせるルリの傘（第 2 章。確認用にフラグなしで出す）

            var follow = camera.gameObject.AddComponent<CameraFollow2D>();
            follow.Configure(player.transform, new Rect(0f, 0f, AlleyWidth / 16f, AlleyBottom / 16f));

            RainEffect rain = AlleyRain(root, lit);   // 雨・軒先のしずく・映りこみ（雨どいの水は AlleyShopBacks で雨どいといっしょに置く）
            rain.SetShelter(umbrella);
            umbrellaPreview.ConfigureWalking(umbrella, rain);

            EditorSceneManager.SaveScene(scene, Chapter2AlleyScenePath);
            Debug.Log($"[BlueNight] {Chapter2AlleyScenePath} を作成しました。再生して、ルリを歩かせて第 2 章の路地の絵を見て回れます。");
        }

        // ------------------------------------------------------------------ 座標

        /// <summary>見本のドット座標（足元の点）→ ワールド座標。</summary>
        static Vector3 AlleyFoot(float x, float footY) => new Vector3(x / 16f, (AlleyBottom - footY) / 16f, 0f);

        /// <summary>絵を、見本と同じく左上のドット座標で置く（足元がピボットの絵）。</summary>
        static GameObject AlleyPutTopLeft(GameObject parent, string texture, int left, int top, Material lit, int order = 0)
        {
            var sprite = LoadSprite($"{TexturesRoot}/{texture}.png");
            int w = sprite != null ? (int)sprite.rect.width : 16, h = sprite != null ? (int)sprite.rect.height : 16;
            var go = CreateSpriteObject(parent, System.IO.Path.GetFileName(texture), texture, AlleyFoot(left + w / 2f, top + h), lit);
            go.GetComponent<SpriteRenderer>().sortingOrder = order;
            return go;
        }

        /// <summary>見本の put()：x は絵の真ん中、footY は足元（左上は x − 幅/2 の切り捨て）。</summary>
        static GameObject AlleyPut(GameObject parent, string texture, int x, int footY, Material lit, int order = 0)
        {
            var sprite = LoadSprite($"{TexturesRoot}/{texture}.png");
            int w = sprite != null ? (int)sprite.rect.width : 16, h = sprite != null ? (int)sprite.rect.height : 16;
            return AlleyPutTopLeft(parent, texture, x - w / 2, footY - h, lit, order);
        }

        // ------------------------------------------------------------------ 地面

        static Tilemap AlleyGroundTiles(GameObject root, Material lit, Material unlit)
        {
            var grid = new GameObject("Grid").AddComponent<Grid>();
            grid.transform.SetParent(root.transform, false);
            Tilemap ground = CreateTilemap(grid, "Ground", -100, lit);
            Tilemap overlay = CreateTilemap(grid, "Darkness", -90, unlit);

            var cobble = new Tile[4];
            for (int i = 0; i < 4; i++)
                cobble[i] = LoadTileFrom($"Tiles/ch2_cobble_{i}", $"ch2_cobble_{i}");
            Tile dry = LoadTileFrom("Tiles/ch2_cobble_dry", "ch2_cobble_dry");
            Tile gutter = LoadTileFrom("Tiles/ch2_gutter", "ch2_gutter");

            // 見本と同じ並べ方：ぬれた石畳 4 種を決まった順にまぜ、軒下の前だけ乾いた石、真ん中の行に排水のみぞ
            int[] pattern = { 0, 1, 0, 2, 3, 1, 0, 3, 1, 2, 0, 1, 3 };
            int firstRow = AlleyGround / 16;                     // 見本のタイルの行 9（ワールドの y 7）
            for (int ty = firstRow; ty < AlleyBottom / 16; ty++)
            {
                for (int tx = 0; tx < AlleyWidth / 16; tx++)
                {
                    Tile tile = cobble[pattern[(tx * 5 + ty * 7) % pattern.Length]];
                    bool underEave = tx >= 25 && tx <= 28 || tx >= 38 && tx <= 41;   // 軒下 2 か所の前
                    if (ty == firstRow && underEave)
                        tile = dry;
                    if (ty == firstRow + 4)
                        tile = gutter;
                    ground.SetTile(new Vector3Int(tx, AlleyBottom / 16 - 1 - ty, 0), tile);
                }
            }
            return overlay;
        }

        /// <summary>暗がりの計算に使うマス：石畳は通れる（.）、店・壁と塀は壁（#）。</summary>
        static string[] AlleyShadowRows()
        {
            int width = AlleyWidth / 16;
            var rows = new string[10];
            for (int row = 0; row < rows.Length; row++)
            {
                int y = rows.Length - 1 - row;
                rows[row] = new string(y >= 2 && y <= 7 ? '.' : '#', width);
            }
            return rows;
        }

        // ------------------------------------------------------------------ バッティングセンター（見本の x 0〜288）

        static void AlleyBattingCenter(GameObject root, Material lit)
        {
            var bc = new GameObject("Batting Center");
            bc.transform.SetParent(root.transform, false);
            int wallTop = AlleyGround - AlleyBcWallH;

            // 奥から：網ごしの中 → 網と支柱 → 看板（網の手前） → 裏の壁。ルリは壁より奥へ行けないので、奥の物は番号で後ろに置く
            for (int x = 0; x < 288; x += 96)
                AlleyPutTopLeft(bc, "Buildings/ch2_bc_inside", x, wallTop - 40, lit, -6);
            for (int x = 0; x < 288; x += AlleyNetW)
                AlleyPutTopLeft(bc, "Buildings/ch2_bc_net", x, wallTop - AlleyNetH + 2, lit, -5);
            AlleyPutTopLeft(bc, "Buildings/ch2_bc_net_end", 288, wallTop - AlleyNetH + 2, lit, -5);
            AlleyPutTopLeft(bc, "Props/ch2_bc_sign_off", 40, wallTop - AlleyNetH + 10, lit, -4);

            string[] kinds = { "0", "1", "0", "1", "target", "1", "0", "1", "0" };
            for (int i = 0; i < kinds.Length; i++)
                AlleyPutTopLeft(bc, $"Buildings/ch2_bc_wall_{kinds[i]}", i * AlleyNetW, wallTop, lit);
        }

        // ------------------------------------------------------------------ 店の裏（見本の x 288〜。右へ足した）

        /// <summary>店の裏を左から並べる（輪郭を 1 ドット重ねる）。壁に重ねる物は同じ組（SortingGroup）に入れて、壁より手前・ルリより奥に。</summary>
        // AlleyShopBacks が置いた軒（ch2_back_wall_eave の左のドット x）と、灯りの点いた裏口の灯りの x。雨（AlleyRain）が使う
        static readonly System.Collections.Generic.List<int> alleyEaveLefts = new System.Collections.Generic.List<int>();
        static float alleyDoorLightX;

        static void AlleyShopBacks(GameObject root, Material lit)
        {
            alleyEaveLefts.Clear();
            var shops = new GameObject("Shop Backs");
            shops.transform.SetParent(root.transform, false);

            // 消えた照明塔：店の屋根の向こうに立つ（いちばん奥）
            AlleyPut(shops, "Props/ch2_bc_light_off", 300, AlleyGround, lit, -6);

            // 右へ足した平屋の裏の向こうに、奥へ続くトタン屋根を上から見た 1 列（x 508〜800、壁の上のふちの上）
            for (int rx = 508; rx < AlleyWidth; rx += 16)
            {
                var roof = CreateSpriteObject(shops, "ch2_roof_tin", "Tiles/ch2_roof_tin",
                    AlleyFoot(rx + 8, AlleyGround - 80 - 8), lit);   // タイルは中心がピボット
                roof.GetComponent<SpriteRenderer>().sortingOrder = -7;
            }

            string[] order =
            {
                "door", "2f", "eave", "mortar",              // 見本と同じ（x 288〜509）
                "tin", "door", "eave", "tin", "mortar", "door",   // 右へ足した分（x 508〜807。最後は端で切れる）
            };
            int x = 288;
            for (int i = 0; i < order.Length; i++)
            {
                string tex = $"Buildings/ch2_back_wall_{order[i]}";
                var sprite = LoadSprite($"{TexturesRoot}/{tex}.png");
                int w = (int)sprite.rect.width, h = (int)sprite.rect.height;

                var group = new GameObject($"Shop {i} ({order[i]})");
                group.transform.SetParent(shops.transform, false);
                group.transform.position = AlleyFoot(x + w / 2f, AlleyGround);
                group.AddComponent<SortingGroup>();
                AlleyPutTopLeft(group, tex, x, AlleyGround - h, lit);

                if (i == 1)   // 二階建て：非常階段とガスのメーター（見本と同じ位置）
                {
                    AlleyPutTopLeft(group, "Buildings/ch2_fire_escape", x + w - 37, AlleyGround - 78, lit, 1);
                    AlleyPutTopLeft(group, "Props/ch2_gas_pipes", x + 26, AlleyGround - 30, lit, 1);
                }
                if (i == 0)   // 雨どい：見本と同じ、裏口の右
                    AlleyDownpipe(group, 288 + 40, lit);
                if (i == 5)   // 右へ足した裏口：右の角に雨どい
                    AlleyDownpipe(group, x + w - 6, lit);
                if (order[i] == "eave")
                    alleyEaveLefts.Add(x);
                if (i == 8)   // モルタルの裏：ガスのメーター
                    AlleyPutTopLeft(group, "Props/ch2_gas_pipes", x + 6, AlleyGround - 30, lit, 1);
                if (i == 5)
                {
                    // 裏口の小さな灯り（絵の左上から 38, 50.5 ドット）：弱い暖色
                    var light = CreatePointLight(group, "Back Door Light", Vector3.zero, Hex("#ffc98a"), 0.9f, 3f);
                    light.transform.position = AlleyFoot(x + 38.5f, AlleyGround - h + 51f);
                    alleyDoorLightX = x + 38.5f;
                    var source = light.gameObject.AddComponent<GridLightSource>();
                    source.Configure(2f, light);
                }
                x += w - 1;
            }
        }

        // ------------------------------------------------------------------ 小物・水たまり・塀・灯り

        static void AlleyProps(GameObject root, Material lit)
        {
            var props = new GameObject("Props");
            props.transform.SetParent(root.transform, false);
            int g = AlleyGround;

            // 見本と同じ位置
            Collide(AlleyPut(props, "Props/ch2_ac_unit_stack", 470, g + 6, lit), 1.2f, 0.5f);
            Collide(AlleyPut(props, "Props/ch2_ac_unit", 330, g + 6, lit), 1.1f, 0.5f);
            Collide(AlleyPut(props, "Props/ch2_trash_station", 248, g + 10, lit), 2f, 0.6f);
            AlleyPut(props, "Props/ch2_umbrella_lost", 420, g + 2, lit);
            AlleyPut(props, "Props/ch2_ball", 128, g + 6, lit);
            Collide(AlleyPut(props, "Props/ch2_push_planter", 92, g + 58, lit), 1.1f, 0.4f);
            Collide(AlleyPut(props, "Props/ch2_push_sign", 360, g + 74, lit), 0.8f, 0.3f);
            AlleyPut(props, "Props/ch2_puddle_1", 196, g + 46, lit, -95);   // 水たまりは地面（-100）と暗がり（-90）のあいだ
            AlleyPut(props, "Props/ch2_puddle_0", 420, g + 90, lit, -95);

            // 右へ足した分
            Collide(AlleyPut(props, "Props/ch2_ac_unit", 532, g + 6, lit), 1.1f, 0.5f);          // トタンの裏の前
            Collide(AlleyPut(props, "Props/ch2_ac_unit_stack", 690, g + 6, lit), 1.2f, 0.5f);     // トタンの物置の前
            AlleyPut(props, "Props/ch2_umbrella_lost", 652, g + 2, lit);                            // 2 つ目の軒下
            AlleyPut(props, "Props/ch2_puddle_1", 560, g + 72, lit, -95);
            AlleyPut(props, "Props/ch2_puddle_0", 742, g + 58, lit, -95);
            AlleyPut(props, "Props/ch2_puddle_0", 120, g + 84, lit, -95);

            // 南の端：トタンの塀（1 か所だけ、めくれたすき間＝抜け道）
            const int fenceTop = 240;   // 見本の H − 30（画面の高さ 270 − 30）。塀の足元は 272＝ワールドの y 0
            for (int i = 0, xx = 0; xx < AlleyWidth; i++, xx += 32)
                AlleyPutTopLeft(props, i == 9 ? "Buildings/ch2_fence_tin_gap" : "Buildings/ch2_fence_tin", xx, fenceTop, lit);

            // 防犯灯（第 1 章の家の前の L1。点いている）：ぬれた石畳の光り方を見るため。柱が絵の真ん中より 3 ドット左なので右へずらす
            var lamp = AlleyPut(props, "Props/lamp_house", 448, g + 22, lit);
            lamp.transform.position += HouseLampShift;
            Collide(lamp, 0.5f, 0.3f);
            var lampLight = CreatePointLight(lamp, "Lamp Light", new Vector3(3f / 16f, 2.59f, 0f), Hex("#d0dcff"), 1.0f, 4.5f);
            var lampSource = lamp.AddComponent<GridLightSource>();
            lampSource.Configure(3f, lampLight);
        }

        static void Collide(GameObject go, float width, float height) => AddFootCollider(go, new Vector2(width, height));

        // ------------------------------------------------------------------ 海斗・帽子が落ちる動き

        static void AlleyPeople(GameObject root, Material lit)
        {
            var people = new GameObject("Characters");
            people.transform.SetParent(root.transform, false);

            // 海斗：的の壁（x 128〜161）の前に、後ろ向きで立つ（見本と同じ位置）
            CreateLoopWithFootShadow(people, "Kaito (idle up)", "Characters/Kaito/kaito_idle_up_", AlleyFoot(152, AlleyGround + 30), lit, 3f);

            AlleyCapFall(root, people, lit);
        }

        /// <summary>
        /// 帽子が水たまりに落ちる動き（確認用。キー 8 で再生、CapFallPreview）。置き方は kaito_cap.py の LAYOUT（CapFallPreview にも同じ値）：
        /// K＝正面の海斗の絵の左上、水たまりの左上 P＝K + (12, 27)、落ちた帽子の左上＝P + (20, 2)、しぶきの左上＝P + (14, −3)。
        /// 大きい水たまりはこれまでと同じ左上 (600, G + 44) なので、K＝(588, G + 17)。
        /// 落ちた帽子・しぶき・空中の帽子は、ほかの小物（ボール・忘れ傘）と同じく暗がりのタイルより手前（並び 0、足元の Y で前後）。
        /// 空中の帽子は海斗の足元の 1 ドット手前で並べる（SortingGroup）ので、頭の上にある時も海斗より手前に描かれる。
        /// </summary>
        static void AlleyCapFall(GameObject root, GameObject people, Material lit)
        {
            int kx = 588, ky = AlleyGround + 17;
            int px = kx + CapFallPreview.PuddleFromKaito.x, py = ky + CapFallPreview.PuddleFromKaito.y;
            AlleyPutTopLeft(people, "Props/ch2_puddle_2", px, py, lit, -95);

            var kaito = CreateLoopWithFootShadow(people, "Kaito (cap fall)", "Characters/Kaito/kaito_idle_down_", AlleyFoot(kx + 8, ky + 35), lit, 3f);

            var c = CapFallPreview.CapPuddleFromPuddle;
            var fallen = AlleyPutTopLeft(people, "Characters/Kaito/kaito_cap_puddle", px + c.x, py + c.y, lit, 0);
            fallen.name = "Kaito Cap (in puddle)";

            // しぶき：Effects の絵は真ん中が基準（28x16）
            var sp = CapFallPreview.SplashFromPuddle;
            var splash = CreateSpriteObject(people, "Kaito Cap Splash", "Effects/fx_cap_splash_0", AlleyFoot(px + sp.x + 14, py + sp.y + 8), lit);

            // 空中の帽子：並びの基準を海斗の足元の 1 ドット手前に置いた SortingGroup の子（位置は CapFallPreview が段ごとに置く）
            var flight = new GameObject("Kaito Cap (flying)");
            flight.transform.SetParent(people.transform, false);
            flight.transform.position = AlleyFoot(kx + 8, ky + 36);
            flight.AddComponent<SortingGroup>();
            var flying = CreateSpriteObject(flight, "Cap", "Characters/Kaito/kaito_cap_fall_0", flight.transform.position, lit);

            var preview = new GameObject("Cap Fall Preview").AddComponent<CapFallPreview>();
            preview.transform.SetParent(root.transform, false);
            var fall = new Sprite[4];
            for (int i = 0; i < fall.Length; i++)
                fall[i] = LoadSprite($"{TexturesRoot}/Characters/Kaito/kaito_cap_fall_{i}.png");
            preview.Configure(kaito.GetComponent<SpriteRenderer>(), LoadFrames($"{TexturesRoot}/Characters/Kaito/kaito_idle_down_"),
                LoadFrames($"{TexturesRoot}/Characters/Kaito/kaito_nocap_idle_down_"), 3f, fall,
                LoadSprite($"{TexturesRoot}/Characters/Kaito/kaito_cap_puddle.png"), AlleyFrames("fx_cap_splash_", 3),
                flying.GetComponent<SpriteRenderer>(), fallen.GetComponent<SpriteRenderer>(), splash.GetComponent<SpriteRenderer>(),
                AssetDatabase.LoadAssetAtPath<Font>(DialogueFontPath));
        }

        // ------------------------------------------------------------------ 傘をさしたルリ（確認用の見本）

        /// <summary>
        /// 傘をさしたルリ（Tools/Art/ruri_umbrella.py）の立ち姿 4 つの向きの、動かない見本 8 体。どれも雨の中（軒下ではない）で、足元は G + 56。
        /// 防犯灯の下：正面 x 432 の右に 左 468 → 背中 504 → 右 540（36 ドットおき）。
        /// 暗がり：正面 x 310 はそのまま。その右は防犯灯の組と防犯灯の光にぶつかるので、左・背中・右の 3 体は、灯りの無い右の端
        /// （裏口の灯りより右）に 左 656 → 背中 692 → 右 728 と並べる。
        /// 手にはふだんと同じランタン（同じ灯りと、暗がりを晴らす光の源）と、ふたの上にとまったネム。
        /// 置き方は UmbrellaLayout（ruri_umbrella.py の LAYOUT の写し）を UmbrellaPreview.Layout が並べた物。1 体ずつ SortingGroup にまとめ、足元の Y で前後を決める
        /// （ふだんのルリと同じ。並び 0 なので暗がりのタイル −90 より手前）。中の並びは向きごと（背中だけ、柄 −1・ネム −2・ランタン −3 がルリより奥）。
        /// 当たりは足元の小さな四角だけ（ルリが横まで歩いて行って、ふだんの絵と見くらべられるように）。
        /// </summary>
        static UmbrellaPreview AlleyUmbrella(GameObject root, Material lit, Material unlit)
        {
            var group = new GameObject("Umbrella Ruri (preview)");
            group.transform.SetParent(root.transform, false);
            int g = AlleyGround;
            var places = new (string name, int x, string dir)[]
            {
                ("Umbrella Ruri (dark)", 310, "down"),
                ("Umbrella Ruri (dark, left)", 656, "left"),
                ("Umbrella Ruri (dark, up)", 692, "up"),
                ("Umbrella Ruri (dark, right)", 728, "right"),
                ("Umbrella Ruri (lamp)", 432, "down"),
                ("Umbrella Ruri (lamp, left)", 468, "left"),
                ("Umbrella Ruri (lamp, up)", 504, "up"),
                ("Umbrella Ruri (lamp, right)", 540, "right"),
            };
            var figures = new GameObject[places.Length];
            var films = new SpriteRenderer[places.Length];
            for (int i = 0; i < places.Length; i++)
                figures[i] = AlleyUmbrellaFigure(group, places[i].name, AlleyFoot(places[i].x, g + 56), places[i].dir, lit, unlit, out films[i]);
            var preview = new GameObject("Umbrella Preview").AddComponent<UmbrellaPreview>();
            preview.transform.SetParent(root.transform, false);
            preview.Configure(figures, films, AssetDatabase.LoadAssetAtPath<Font>(DialogueFontPath));
            return preview;
        }

        /// <summary>
        /// 動かせるルリに傘を持たせる（Player/Umbrella）。傘の 3 枚（膜・ふち・背中の柄）はルリの子＝ルリの SortingGroup の中で、見本と同じ lit の材質。
        /// 体の絵は「傘を持っている間」の服（PlayerAnimator.AddOutfitWhile）、ネムはランタンのふたに止まる（NemuFollower.ConfigurePerch）。
        /// 確認用のシーンなのでフラグ（Umbrella.Flag）は立てず、再生のはじめに UmbrellaPreview が ForceHeld(true) で出す。
        /// </summary>
        static Umbrella AlleyWalkingUmbrella(PlayerController player, Material lit)
        {
            var umbrellaGo = new GameObject("Umbrella");
            umbrellaGo.transform.SetParent(player.transform, false);
            umbrellaGo.transform.localPosition = Vector3.zero;
            Vector3 foot = player.transform.position;
            var film = CreateSpriteObject(umbrellaGo, "Umbrella Film", "Characters/Ruri/ruri_umb_film_down_0", foot, lit).GetComponent<SpriteRenderer>();
            var frame = CreateSpriteObject(umbrellaGo, "Umbrella Frame", "Characters/Ruri/ruri_umb_frame_down_0", foot, lit).GetComponent<SpriteRenderer>();
            var shaft = CreateSpriteObject(umbrellaGo, "Umbrella Shaft (behind)", "Characters/Ruri/ruri_umb_shaft_up_0", foot, lit).GetComponent<SpriteRenderer>();

            var animator = player.GetComponent<PlayerAnimator>();
            var umbrella = umbrellaGo.AddComponent<Umbrella>();
            // 傘の絵の下のまん中の位置＝ルリの足元のまん中から右・上へのドット数。値は UmbrellaLayout
            // （Tools/Art/ruri_umbrella.py の LAYOUT の film / frame の位置の写し。見本の UmbrellaPreview も同じ表を読む）
            umbrella.Configure(player, animator, frame, film, shaft,
                LoadDirectionalFrames("umb_frame"), LoadDirectionalFrames("umb_film"),
                new PlayerAnimator.DirectionalFrames { up = LoadFrames($"{TexturesRoot}/Characters/Ruri/ruri_umb_shaft_up_") },   // 柄は背中の絵だけ
                offsetDown: UmbrellaLayout.Down.Canopy, offsetUp: UmbrellaLayout.Up.Canopy,
                offsetLeft: UmbrellaLayout.Left.Canopy, offsetRight: UmbrellaLayout.Right.Canopy, filmAlpha: UmbrellaLayout.FilmAlpha);

            // 傘を持つ体の絵：立ち姿（umb_idle）と歩く 4 コマ（umb_walk。上半身が上がるコマは Umbrella が傘も同じだけ上げる）。
            // 小走りの絵はまだ無いので空＝走る間は傘の歩く絵を速く再生する（PlayerAnimator が、服に歩く絵があれば
            // ふだんの小走りの絵に替えない。替えると体の絵に描いた柄が消える）。調べる・掛ける・置くは空＝ふだんの絵
            animator.AddOutfitWhile(Umbrella.Flag, LoadDirectionalFrames("umb_idle"), LoadDirectionalFrames("umb_walk"),
                new PlayerAnimator.DirectionalFrames(),
                new PlayerAnimator.DirectionalFrames(), new PlayerAnimator.DirectionalFrames(), new PlayerAnimator.DirectionalFrames());

            // ランタン：背中向きで傘をさしている間は、柄とネムより奥に
            Lantern lantern = player.GetComponent<PlayerInteractor>().Lantern;
            lantern.ConfigureUmbrella(umbrella);

            // ネム：傘の間はランタンのふたの上。ふたの位置＝ランタンの絵の下のまん中から右・上へのドット数
            // （UmbrellaLayout の Nemu − Lantern：正面 (2,7)、背中 (−2,7)、横 (4,7)。左は NemuFollower が右の x を反対にして使う）。
            // ランタンが手に無い間にルリの体に止まる絵（ride）はまだ決まっていない（ユーザーの返事待ち）ので空＝その間は飛ぶ
            var nemu = player.GetComponentInChildren<NemuFollower>();
            nemu.ConfigurePerch(umbrella, lantern, LoadDirectionalFrames("perch", "Nemu/nemu"),
                UmbrellaLayout.Down.NemuLid, UmbrellaLayout.Up.NemuLid, UmbrellaLayout.Right.NemuLid,
                new PlayerAnimator.DirectionalFrames(), Vector2Int.zero, Vector2Int.zero, Vector2Int.zero);
            return umbrella;
        }

        static GameObject AlleyUmbrellaFigure(GameObject parent, string name, Vector3 foot, string dir, Material lit, Material unlit, out SpriteRenderer film)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            go.transform.position = foot;
            go.AddComponent<SortingGroup>();
            AddFootCollider(go, new Vector2(0.6f, 0.3f));

            film = null;
            foreach (var p in UmbrellaPreview.Layout(dir))
            {
                string texture, partName;
                Material material = lit;
                switch (p.Layer)
                {
                    case "body": texture = $"Characters/Ruri/ruri_umb_idle_{dir}_0"; partName = "Body"; break;
                    case "shaft": texture = $"Characters/Ruri/ruri_umb_shaft_{dir}_0"; partName = "Umbrella Shaft (behind)"; break;
                    // ランタン：ふだん持っているランタンと同じ絵・同じ灯り（ガラスは月明かりに左右されない unlit）
                    case "lantern": texture = "Props/lantern"; partName = "Lantern"; material = unlit; break;
                    case "nemu": texture = $"Characters/Nemu/nemu_perch_{dir}_0"; partName = "Nemu (perched)"; break;
                    case "film": texture = $"Characters/Ruri/ruri_umb_film_{dir}_0"; partName = "Umbrella Film"; break;
                    default: texture = $"Characters/Ruri/ruri_umb_frame_{dir}_0"; partName = "Umbrella Frame"; break;
                }
                var part = CreateSpriteObject(go, partName, texture, foot + p.Offset, material);
                var r = part.GetComponent<SpriteRenderer>();
                r.sortingOrder = p.Order;
                if (p.Layer == "lantern")
                {
                    var light = CreatePointLight(part, "Lantern Light", new Vector3(0f, 0.4f, 0f), Hex("#ffb866"), 1.15f, BlueNight.Logic.M1Map.LanternRadius);
                    part.AddComponent<GridLightSource>().Configure(BlueNight.Logic.M1Map.LanternRadius, light);
                }
                else if (p.Layer == "film")
                {
                    r.color = new Color(1f, 1f, 1f, UmbrellaLayout.FilmAlpha);
                    film = r;
                }
            }
            return go;
        }

        // ------------------------------------------------------------------ 当たり判定

        static void AlleyColliders(GameObject root)
        {
            var edges = new GameObject("Alley Edges");
            edges.transform.SetParent(root.transform, false);
            float w = AlleyWidth / 16f, wallFoot = (AlleyBottom - AlleyGround) / 16f;
            // 建物・壁（足元から上）。ルリは壁の足元より手前（下）だけを歩く
            AddWall(edges, "Buildings", new Vector2(w / 2f, wallFoot + 1f), new Vector2(w + 2f, 2f));
            // 南の塀：足元（y 0）から 1.75 まで。ルリの足が塀の上のふちのあたりで止まり、塀がルリの手前に重なる
            AddWall(edges, "Fence", new Vector2(w / 2f, -0.125f), new Vector2(w + 2f, 3.75f));   // y −2〜1.75
            AddWall(edges, "Left", new Vector2(-0.5f, wallFoot / 2f), new Vector2(1f, wallFoot + 2f));
            AddWall(edges, "Right", new Vector2(w + 0.5f, wallFoot / 2f), new Vector2(1f, wallFoot + 2f));
        }

        // ------------------------------------------------------------------ 雨（ユーザーが「B と C の間」に決めた。2026-12-13）

        /// <summary>
        /// 雨どい（左上 x, 壁の上 G − 80）と、その下の口から落ちる水（fx_rain_spout_0〜3、4 コマのくり返し）。
        /// 水の絵の左上＝雨どいの絵の (1, 78)：口の下のふちのすぐ下から 3 行落ち、4 行目（地面）で左右に広がる。
        /// </summary>
        static void AlleyDownpipe(GameObject group, int left, Material lit)
        {
            AlleyPutTopLeft(group, "Props/ch2_downpipe", left, AlleyGround - 80, lit, 1);
            var water = AlleyPutTopLeft(group, "Effects/fx_rain_spout_0", left + 1, AlleyGround - 80 + 78, lit, 2);
            water.name = "Downpipe Water";
            water.AddComponent<SimpleSpriteAnimator>().Configure(AlleyFrames("fx_rain_spout_", 4), 8f);
        }

        static Sprite[] AlleyFrames(string prefix, int count)
        {
            var list = new Sprite[count];
            for (int i = 0; i < count; i++)
                list[i] = LoadSprite($"{TexturesRoot}/Effects/{prefix}{i}.png");
            return list;
        }

        /// <summary>
        /// 雨（Tools/Art/ch2_rain.py の fx_rain_*）と、軒先のしずく、灯りの映りこみ、確認用の切り替え（キー 0 で雨、9 で映りこみ）。
        /// 雨の数字はユーザーが決めた「B と C の間」：150 本・長さ 6〜7・傾き 3：1・1 秒 250 ドット・暗がりでの濃さ 0.68。
        /// 色は 1 色（淡い水色）で、色合いは灯りで付く（RainEffect の説明）。はねは石畳の上だけ（軒下の乾いた石は除く）。水たまりには雨の輪。
        /// </summary>
        static RainEffect AlleyRain(GameObject root, Material lit)
        {
            var style = new RainEffect.Style
            {
                lineCount = 150, lines = AlleyFrames("fx_rain_line_", 2), slope = 3, pixelsPerSecond = 250f,
                darkAlpha = 0.68f, splashChance = 0.9f, rippleInterval = 0.7f,
            };

            int groundTop = AlleyBottom - AlleyGround;        // 石畳の上のふち（ワールドのドット 128）
            int fenceTop = AlleyBottom - 240;                 // 塀の上のふち（32）
            var ground = new[] { new RectInt(0, fenceTop, AlleyWidth, groundTop - fenceTop) };
            var dry = new[] { new RectInt(25 * 16, groundTop - 16, 64, 16), new RectInt(38 * 16, groundTop - 16, 64, 16) };   // 軒下の乾いた石畳
            int g = AlleyGround;
            var puddles = new[]
            {
                AlleyPuddle("Props/ch2_puddle_1", 196, g + 46, true),
                AlleyPuddle("Props/ch2_puddle_0", 420, g + 90, false),
                AlleyPuddle("Props/ch2_puddle_1", 560, g + 72, true),
                AlleyPuddle("Props/ch2_puddle_0", 742, g + 58, false),
                AlleyPuddle("Props/ch2_puddle_0", 120, g + 84, false),
                // 帽子の落ちた大きい水たまり（左上 600, g + 44、40x16）：帽子（右寄り）にかからない左の水面だけ
                new RainEffect.Puddle { rect = new RectInt(602, AlleyBottom - (g + 44) - 16 + 2, 18, 12), large = true },
            };

            var rainGo = new GameObject("Rain");
            rainGo.transform.SetParent(root.transform, false);
            var rain = rainGo.AddComponent<RainEffect>();
            rain.Configure(style, lit, AlleyFrames("fx_rain_splash_", 3), AlleyFrames("fx_rain_ripple_", 4), AlleyFrames("fx_rain_ripple_s_", 4),
                ground, dry, puddles);

            // 軒先のしずく：軒（64 ドット幅）のふちに 8 ドットおき 7 か所。ふちの輪郭は絵の 46 行目（ROOF_H + 14）、
            // そのすぐ下の行（ワールドのドット 160）にぶら下がり、軒下の乾いた石畳と道の境目（ワールドの 111）に落ちる
            var behaviours = new System.Collections.Generic.List<Behaviour> { rain };
            int edgeY = AlleyBottom - (AlleyGround - 80 + 47) - 1;
            int landY = groundTop - 16 - 1;
            foreach (int left in alleyEaveLefts)
            {
                var spots = new int[7];
                for (int k = 0; k < spots.Length; k++)
                    spots[k] = left + 7 + 8 * k;
                var drips = new GameObject($"Eave Drips ({left})").AddComponent<EaveDrips>();
                drips.transform.SetParent(rainGo.transform, false);
                drips.Configure(spots, edgeY, landY, LoadSprite($"{TexturesRoot}/Effects/fx_rain_drip_0.png"),
                    LoadSprite($"{TexturesRoot}/Effects/fx_rain_drip_1.png"), LoadSprite($"{TexturesRoot}/Effects/fx_rain_drip_2.png"),
                    AlleyFrames("fx_rain_splash_", 3), lit);
                behaviours.Add(drips);
            }
            foreach (var spout in root.GetComponentsInChildren<SimpleSpriteAnimator>())
                if (spout.name == "Downpipe Water")
                    behaviours.Add(spout);

            // 灯りの映りこみ（ぬれた石畳）：形のある灯り（Light 2D の Sprite）。石畳の色に掛け合わさるので、明るい石の面だけが明るくなり、目地は暗いまま。
            // 防犯灯（灯りの x ≈ 454）の足元から手前へ 40 ドット、灯りの点いた裏口の前の地面に 24 ドット
            var reflections = new[]
            {
                AlleyReflection(rainGo, "Wet Reflection (lamp)", "fx_rain_reflect_lamp", 454f, g + 22 - 2 + 20, Hex("#d0dcff"), 0.9f),
                AlleyReflection(rainGo, "Wet Reflection (door)", "fx_rain_reflect_door", alleyDoorLightX + 0.5f, g + 2 + 12, Hex("#ffc98a"), 0.8f),
            };

            var switcher = new GameObject("Rain Preview Switcher").AddComponent<RainPreviewSwitcher>();
            switcher.transform.SetParent(root.transform, false);
            switcher.Configure(rain, AssetDatabase.LoadAssetAtPath<Font>(DialogueFontPath), behaviours.ToArray(), reflections);
            return rain;
        }

        /// <summary>映りこみの灯り：絵（8x40 など）の真ん中を、見本のドット座標 (x, centerY) に置く。</summary>
        static GameObject AlleyReflection(GameObject parent, string name, string texture, float x, float centerY, Color color, float intensity)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            go.transform.position = AlleyFoot(x, centerY);
            var light = go.AddComponent<UnityEngine.Rendering.Universal.Light2D>();
            light.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Sprite;
            light.lightCookieSprite = LoadSprite($"{TexturesRoot}/Effects/{texture}.png");
            light.color = color;
            light.intensity = intensity;
            return go;
        }

        /// <summary>AlleyPut と同じ置き方の水たまりの、水面の四角（ワールドのドット座標。ふちを 1〜2 ドット内側へ）。</summary>
        static RainEffect.Puddle AlleyPuddle(string texture, int x, int footY, bool large)
        {
            var sprite = LoadSprite($"{TexturesRoot}/{texture}.png");
            int w = (int)sprite.rect.width, h = (int)sprite.rect.height;
            int left = x - w / 2, bottom = AlleyBottom - footY;
            return new RainEffect.Puddle { rect = new RectInt(left + 2, bottom + 1, w - 4, h - 2), large = large };
        }
    }
}
