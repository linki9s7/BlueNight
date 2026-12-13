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
            AlleyColliders(root);

            // 暗がり：灯りの届かない地面を暗くする（試作と同じ仕組み。ここでは影の追いかけっこは無い）
            var world = new GameObject("Shadow World").AddComponent<ShadowWorld>();
            world.Configure(AlleyShadowRows(), overlay, LoadTile("overlay_dark"), LoadTile("overlay_cast_shadow"));

            PlayerController player = CreateRuri(lit, AlleyFoot(236, AlleyGround + 52), withLanternLight: false);
            CreateLanternAndInteractor(player, unlit);
            player.GetComponent<PlayerInteractor>().Lantern.SetAllowPlacing(true);
            CreateNemu(lit, player);

            var follow = camera.gameObject.AddComponent<CameraFollow2D>();
            follow.Configure(player.transform, new Rect(0f, 0f, AlleyWidth / 16f, AlleyBottom / 16f));

            AlleyRain(root, lit);   // 雨（案 A・B・C・B と C の間をキー 1/2/3/4/0 で切り替えて見比べる試作）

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
        static void AlleyShopBacks(GameObject root, Material lit)
        {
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
                    AlleyPutTopLeft(group, "Props/ch2_downpipe", 288 + 40, AlleyGround - 80, lit, 1);
                if (i == 5)   // 右へ足した裏口：右の角に雨どい
                    AlleyPutTopLeft(group, "Props/ch2_downpipe", x + w - 6, AlleyGround - 80, lit, 1);
                if (i == 8)   // モルタルの裏：ガスのメーター
                    AlleyPutTopLeft(group, "Props/ch2_gas_pipes", x + 6, AlleyGround - 30, lit, 1);
                if (i == 5)
                {
                    // 裏口の小さな灯り（絵の左上から 38, 50.5 ドット）：弱い暖色
                    var light = CreatePointLight(group, "Back Door Light", Vector3.zero, Hex("#ffc98a"), 0.9f, 3f);
                    light.transform.position = AlleyFoot(x + 38.5f, AlleyGround - h + 51f);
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

        // ------------------------------------------------------------------ 海斗・落ちた帽子

        static void AlleyPeople(GameObject root, Material lit)
        {
            var people = new GameObject("Characters");
            people.transform.SetParent(root.transform, false);

            // 海斗：的の壁（x 128〜161）の前に、後ろ向きで立つ（見本と同じ位置）
            CreateLoopWithFootShadow(people, "Kaito (idle up)", "Characters/Kaito/kaito_idle_up_", AlleyFoot(152, AlleyGround + 30), lit, 3f);

            // 大きい水たまりに落ちた帽子：kaito_cap.py の LAYOUT。P＝水たまりの左上、帽子の左上＝P + (20, 2)
            int px = 600, py = AlleyGround + 44;
            AlleyPutTopLeft(people, "Props/ch2_puddle_2", px, py, lit, -95);
            AlleyPutTopLeft(people, "Characters/Kaito/kaito_cap_puddle", px + 20, py + 2, lit, -94);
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

        // ------------------------------------------------------------------ 雨（試作：案 A・B・C を見比べる）

        /// <summary>
        /// 雨（Tools/Art/ch2_rain.py の fx_rain_*）と、案を切り替える確認用の部品。数字は Logs/ch2_work/rain/rain_v1.py の見本と同じ。
        /// 色は 1 色（淡い水色）で、色合いは灯りで付く。darkAlpha は暗がりでの見え方（A ほぼ見えない／B うっすら／C はっきり）の調整（RainEffect の説明）。
        /// はねは石畳の上だけ（軒下の乾いた石は除く）。水たまりには雨の輪。
        /// </summary>
        static void AlleyRain(GameObject root, Material lit)
        {
            Sprite[] Lines(string key, params int[] lengths)
            {
                var list = new Sprite[lengths.Length];
                for (int i = 0; i < lengths.Length; i++)
                    list[i] = LoadSprite($"{TexturesRoot}/Effects/fx_rain_{key}_{lengths[i]}.png");
                return list;
            }
            Sprite[] Frames(string prefix, int count)
            {
                var list = new Sprite[count];
                for (int i = 0; i < count; i++)
                    list[i] = LoadSprite($"{TexturesRoot}/Effects/{prefix}{i}.png");
                return list;
            }

            var styles = new[]
            {
                new RainEffect.Style { label = "A まばらで静か", lineCount = 55, lines = Lines("a", 4, 5), slope = 4, pixelsPerSecond = 160f,
                    darkAlpha = 0.25f, splashChance = 0.6f, rippleInterval = 1.6f },
                new RainEffect.Style { label = "B ふつう", lineCount = 110, lines = Lines("b", 5, 6), slope = 3, pixelsPerSecond = 220f,
                    darkAlpha = 0.5f, splashChance = 0.8f, rippleInterval = 0.9f },
                new RainEffect.Style { label = "C やや強め", lineCount = 190, lines = Lines("c", 6, 7), slope = 2, pixelsPerSecond = 280f,
                    darkAlpha = 0.85f, splashChance = 1f, rippleInterval = 0.5f },
                // B と C の間（ユーザーが B か C で迷っているので足した）。傾きは B と同じ 3：1（5：2 は短い線では段がふぞろいになる）
                new RainEffect.Style { label = "B と C の間", lineCount = 150, lines = Lines("b", 6, 7), slope = 3, pixelsPerSecond = 250f,
                    darkAlpha = 0.68f, splashChance = 0.9f, rippleInterval = 0.7f },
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
            rain.Configure(styles, 1, lit, Frames("fx_rain_splash_", 3), Frames("fx_rain_ripple_", 4), Frames("fx_rain_ripple_s_", 4),
                ground, dry, puddles);

            var switcher = new GameObject("Rain Preview Switcher").AddComponent<RainPreviewSwitcher>();
            switcher.transform.SetParent(root.transform, false);
            switcher.Configure(rain, AssetDatabase.LoadAssetAtPath<Font>(DialogueFontPath));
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
