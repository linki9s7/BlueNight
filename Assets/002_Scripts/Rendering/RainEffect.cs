using System;
using BlueNight.Logic;
using BlueNight.Player;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 第 2 章の雨：画面（カメラの映す範囲）に降る細い線と、地面のはね、水たまりの雨の輪。
    /// 絵は Tools/Art/ch2_rain.py（Effects/fx_rain_*）。
    ///
    /// 降り方：線 1 本ずつに「着く点」を決め、そこへ向かって上から落とす（見下ろしなので、着く点＝地面の上のどこか）。
    /// 着いたら、歩ける地面の上ならはねを出して、新しい着く点で降り直す（線は使い回し。最大 200 本ほど）。
    /// 位置はワールドの 1 ドット（1/16）にそろえ、横のずれは「下へ slope ドット進むごとに 1 ドット」で、線の絵の傾きと同じ。
    /// 絵は回転・拡大しない。色は Sprite-Lit の灯り（月明かり・ランタン・防犯灯）で付く。
    /// ただし降る線は暗がりのタイル（地面だけを暗くする）より手前にあるので、灯りだけでは暗がりでも見えすぎる。
    /// そこで、場面の点の灯り（Point Light 2D）からの近さで線の不透明度を 3 段に分ける（灯りの中 1／ふち／暗がり darkAlpha）。
    /// 半透明は同じ 1 ドットの格子の上で重ねるだけ（Tools/Art/STYLE.md 6）。
    /// 水たまりの雨の輪は、暗がりのタイルより手前に描く（奥だと暗がりに沈んで見えなかった）。濃さは降る線と同じ 3 段。
    /// 降り方は 1 つ（ユーザーが「B と C の間」に決めた。2026-12-13。数字はシーンを作る側 AlleyRain）。
    /// ルリが傘をさしている間は、傘の真下に落ちる線を傘より下では見せず、そのはねも出さない（SetShelter）。
    /// 音は出さない。
    ///
    /// Update の順番：傘の向き（ルリの Facing）は PlayerController の Update で変わる。Update どうしの順番は Unity が決めてくれないので、
    /// DefaultExecutionOrder でふつうの部品（0）より後ろにして、振り向いたフレームのうちに新しい向きの傘で線を切る。
    /// 傘の無いシーンでは順番が変わっても同じ：この Update が読むのは自分の乱数・時間・カメラ（LateUpdate で動く）・灯りだけ。
    /// </summary>
    [DefaultExecutionOrder(100)]
    public class RainEffect : MonoBehaviour
    {
        const int PixelsPerUnit = 16;
        const int MaxLines = 200;
        const int MaxSplashes = 96;
        const int MaxRipples = 16;
        const float FallTime = 0.25f;                                // 1 本が見えている時間（秒）。落ちる長さ＝速さ×この時間
        static readonly float[] SplashFrameTime = { 0.05f, 0.05f, 0.06f };
        static readonly float[] RippleFrameTime = { 0.10f, 0.12f, 0.12f, 0.14f };

        /// <summary>雨の降り方。</summary>
        [Serializable]
        public class Style
        {
            public int lineCount = 150;
            public Sprite[] lines;                                   // 長さ違いの線（どれも同じ傾き）
            public int slope = 3;                                    // 下へ slope ドットで横へ 1 ドット
            public float pixelsPerSecond = 250f;
            [Range(0f, 1f)] public float darkAlpha = 0.68f;           // 暗がりでの不透明度
            [Range(0f, 1f)] public float splashChance = 0.8f;
            public float rippleInterval = 0.9f;                       // 水たまり 1 つに輪が出るおおよその間隔（秒）
        }

        /// <summary>水たまり：ワールドのドット座標の四角（左下と大きさ）。large なら大きい輪。</summary>
        [Serializable]
        public struct Puddle
        {
            public RectInt rect;
            public bool large;
        }

        [SerializeField] Style style = new Style();
        [SerializeField] bool raining = true;
        [SerializeField] Material material;
        [SerializeField] Sprite[] splashFrames = new Sprite[0];
        [SerializeField] Sprite[] rippleLarge = new Sprite[0];
        [SerializeField] Sprite[] rippleSmall = new Sprite[0];
        [SerializeField] RectInt[] splashAreas = new RectInt[0];      // はねを出してよい地面（ワールドのドット座標）
        [SerializeField] RectInt[] noSplashAreas = new RectInt[0];    // その中でも出さない所（軒下の乾いた石畳など）
        [SerializeField] Puddle[] puddles = new Puddle[0];
        [SerializeField] int lineOrder = 900;                         // 降る線：すべての手前
        [SerializeField] int groundOrder = -92;                       // はね：水たまり（-95）より手前、暗がり（-90）・人物より奥
        [SerializeField] int rippleOrder = -89;                       // 雨の輪：暗がり（-90）より手前、人物より奥

        struct Drop
        {
            public int landX, landY, sprite;
            public float age, life, fall;
        }

        struct Anim
        {
            public bool active;
            public int x, y, frame;
            public float time;
            public bool large;
        }

        Drop[] drops;
        SpriteRenderer[] lineRenderers, splashRenderers, rippleRenderers;
        Anim[] splashes, ripples;
        float[] puddleTimers;
        Camera cam;
        Light2D[] lights = new Light2D[0];
        const float LightReach = 0.75f;                               // 灯りの外の半径のうち、雨が光って見える割合
        System.Random random = new System.Random(20261213);
        [SerializeField] Umbrella umbrella;
        RainShelter shelter;                                          // このフレームの傘の範囲（Update の始めに聞く）

        public bool Raining => raining;

        /// <summary>false なら傘を無視して降らせる（確認用に、傘で切る／切らないを見比べる）。</summary>
        public bool ShelterEnabled { get; set; } = true;

        /// <summary>この傘の下には線を入れない（null で傘なし）。</summary>
        public void SetShelter(Umbrella umbrella) => this.umbrella = umbrella;

        public void Configure(Style rainStyle, Material litMaterial, Sprite[] splash, Sprite[] large, Sprite[] small,
            RectInt[] groundAreas, RectInt[] dryAreas, Puddle[] puddleSpots)
        {
            style = rainStyle;
            material = litMaterial;
            splashFrames = splash;
            rippleLarge = large;
            rippleSmall = small;
            splashAreas = groundAreas;
            noSplashAreas = dryAreas;
            puddles = puddleSpots;
        }

        void Awake()
        {
            drops = new Drop[MaxLines];
            lineRenderers = MakePool("Rain Line", MaxLines, lineOrder);
            splashRenderers = MakePool("Rain Splash", MaxSplashes, groundOrder);
            rippleRenderers = MakePool("Rain Ripple", MaxRipples, rippleOrder);
            splashes = new Anim[MaxSplashes];
            ripples = new Anim[MaxRipples];
            puddleTimers = new float[puddles.Length];
        }

        void Start()
        {
            cam = Camera.main;
            lights = Array.FindAll(FindObjectsOfType<Light2D>(), l => l.lightType == Light2D.LightType.Point);
            SetRaining(raining);
        }

        SpriteRenderer[] MakePool(string name, int count, int order)
        {
            var parent = new GameObject(name + "s").transform;
            parent.SetParent(transform, false);
            var pool = new SpriteRenderer[count];
            for (int i = 0; i < count; i++)
            {
                var go = new GameObject(name);
                go.transform.SetParent(parent, false);
                var r = go.AddComponent<SpriteRenderer>();
                if (material != null)
                    r.sharedMaterial = material;
                r.sortingOrder = order;
                r.enabled = false;
                pool[i] = r;
            }
            return pool;
        }

        /// <summary>雨を降らせる／止める（止めると、降っている線・はね・輪も消す）。</summary>
        public void SetRaining(bool on)
        {
            raining = on;
            if (lineRenderers == null)
                return;
            foreach (var r in lineRenderers) r.enabled = false;
            foreach (var r in splashRenderers) r.enabled = false;
            foreach (var r in rippleRenderers) r.enabled = false;
            for (int i = 0; i < splashes.Length; i++) splashes[i].active = false;
            for (int i = 0; i < ripples.Length; i++) ripples[i].active = false;
            if (!Raining)
                return;

            int count = Mathf.Min(style.lineCount, MaxLines);
            for (int i = 0; i < count; i++)
            {
                Respawn(i, style);
                drops[i].age = (float)random.NextDouble() * drops[i].life;   // 始めからばらばらの高さに
            }
            for (int i = 0; i < puddleTimers.Length; i++)
                puddleTimers[i] = (float)random.NextDouble() * style.rippleInterval;
        }

        RectInt View()
        {
            // カメラの映す範囲（480x270 ドット）を、ワールドのドット座標で
            Vector3 c = cam != null ? cam.transform.position : transform.position;
            float halfH = cam != null ? cam.orthographicSize : 270f / 32f;
            float halfW = halfH * 480f / 270f;
            int x0 = Mathf.FloorToInt((c.x - halfW) * PixelsPerUnit), y0 = Mathf.FloorToInt((c.y - halfH) * PixelsPerUnit);
            return new RectInt(x0, y0, Mathf.CeilToInt(halfW * 2f * PixelsPerUnit), Mathf.CeilToInt(halfH * 2f * PixelsPerUnit));
        }

        void Respawn(int i, Style style)
        {
            RectInt v = View();
            ref Drop d = ref drops[i];
            d.landX = v.xMin - 8 + random.Next(v.width + 16);
            d.landY = v.yMin - 4 + random.Next(v.height + 4);
            d.sprite = style.lines.Length > 0 ? random.Next(style.lines.Length) : 0;
            d.fall = style.pixelsPerSecond * FallTime;
            d.life = FallTime;
            d.age = 0f;
        }

        void Update()
        {
            if (!Raining)
                return;
            float dt = Time.deltaTime;
            int count = Mathf.Min(style.lineCount, MaxLines);
            // 傘はこのフレームの位置で 1 回だけ聞く（傘なし・切りかえで無効・さしていないなら、今までどおり）
            bool sheltered = umbrella != null && ShelterEnabled && umbrella.TryGetShelter(out shelter);

            for (int i = 0; i < count; i++)
            {
                ref Drop d = ref drops[i];
                d.age += dt;
                if (d.age >= d.life)
                {
                    // 傘の下に着いた線（最後まで見えなかった線）は、はねも出さない。乱数を引く順は傘があっても同じ
                    if (random.NextDouble() < style.splashChance && CanSplash(d.landX, d.landY)
                        && !(sheltered && Hidden(d.landX, d.landY, 0)))
                        StartSplash(d.landX, d.landY);
                    Respawn(i, style);
                }
                // まだ落ちる高さ（ドット）。横のずれは下へ slope ドットごとに 1 ドット（線の絵と同じ傾き）
                int up = Mathf.RoundToInt(d.fall * (1f - d.age / d.life));
                var r = lineRenderers[i];
                if (sheltered && Hidden(d.landX, d.landY, up))
                {
                    r.enabled = false;                                    // 傘より下：傘にさえぎられて見えない
                    continue;
                }
                int x = d.landX - up / Mathf.Max(1, style.slope);
                int y = d.landY + up;
                r.sprite = style.lines.Length > 0 ? style.lines[d.sprite] : null;
                PlaceBottomRight(r, x, y);
                r.color = new Color(1f, 1f, 1f, Alpha(x, y, style));
                r.enabled = true;
            }
            for (int i = count; i < MaxLines; i++)
                lineRenderers[i].enabled = false;

            UpdateRipples(style, dt);
            Animate(splashes, splashRenderers, dt, SplashFrameTime, false);
            Animate(ripples, rippleRenderers, dt, RippleFrameTime, true);
        }

        void UpdateRipples(Style style, float dt)
        {
            for (int p = 0; p < puddles.Length; p++)
            {
                puddleTimers[p] -= dt;
                if (puddleTimers[p] > 0f)
                    continue;
                puddleTimers[p] = style.rippleInterval * (0.5f + (float)random.NextDouble());
                var pd = puddles[p];
                var frames = pd.large ? rippleLarge : rippleSmall;
                if (frames.Length == 0)
                    continue;
                int w = (int)frames[0].rect.width, h = (int)frames[0].rect.height;
                int x = pd.rect.xMin + random.Next(Mathf.Max(1, pd.rect.width - w + 1));
                int y = pd.rect.yMin + random.Next(Mathf.Max(1, pd.rect.height - h + 1));
                Begin(ripples, x, y, pd.large);
            }
        }

        /// <summary>(landX, landY) に落ちる線の、下の端が地面から up ドットの所にあるとき、傘にかくれるか。</summary>
        bool Hidden(int landX, int landY, int up) =>
            shelter.Covers(landX, landY) && up < shelter.HiddenBelowUp(landY);

        bool CanSplash(int x, int y)
        {
            var p = new Vector2Int(x, y);
            foreach (var a in noSplashAreas)
                if (a.Contains(p)) return false;
            foreach (var p2 in puddles)
                if (p2.rect.Contains(p)) return false;                 // 水たまりの上は輪のほうで見せる
            foreach (var a in splashAreas)
                if (a.Contains(p)) return true;
            return false;
        }

        void StartSplash(int x, int y) => Begin(splashes, x, y, false);

        static void Begin(Anim[] pool, int x, int y, bool large)
        {
            for (int i = 0; i < pool.Length; i++)
            {
                if (pool[i].active)
                    continue;
                pool[i] = new Anim { active = true, x = x, y = y, frame = 0, time = 0f, large = large };
                return;
            }
        }

        void Animate(Anim[] pool, SpriteRenderer[] renderers, float dt, float[] frameTime, bool ripple)
        {
            for (int i = 0; i < pool.Length; i++)
            {
                ref Anim a = ref pool[i];
                var r = renderers[i];
                if (!a.active)
                {
                    r.enabled = false;
                    continue;
                }
                a.time += dt;
                while (a.frame < frameTime.Length && a.time >= frameTime[a.frame])
                {
                    a.time -= frameTime[a.frame];
                    a.frame++;
                }
                var frames = ripple ? (a.large ? rippleLarge : rippleSmall) : splashFrames;
                if (a.frame >= frameTime.Length || a.frame >= frames.Length)
                {
                    a.active = false;
                    r.enabled = false;
                    continue;
                }
                r.sprite = frames[a.frame];
                if (ripple)
                    PlaceBottomLeft(r, a.x, a.y);                         // 輪：四角の左下
                else
                    PlaceBottomLeft(r, a.x - (int)r.sprite.rect.width / 2, a.y);   // はね：真ん中の下が着いた点
                r.color = new Color(1f, 1f, 1f, Alpha(a.x, a.y, style));
                r.enabled = true;
            }
        }

        /// <summary>その点の明るさの段：点の灯りの近くほど不透明（3 段。なめらかには変えない）。</summary>
        float Alpha(int x, int y, Style style)
        {
            int level = 0;
            foreach (var l in lights)
            {
                if (l == null || !l.isActiveAndEnabled || l.intensity <= 0f)
                    continue;
                Vector3 p = l.transform.position * PixelsPerUnit;
                float reach = l.pointLightOuterRadius * PixelsPerUnit * LightReach;
                float d = new Vector2(x - p.x, y - p.y).magnitude / Mathf.Max(1f, reach);
                if (d < 0.5f) { level = 2; break; }
                if (d < 1f) level = 1;
            }
            return level == 2 ? 1f : level == 1 ? (1f + style.darkAlpha) * 0.5f : style.darkAlpha;
        }

        /// <summary>絵の右下の画素を、ワールドのドット (x, y) に置く。</summary>
        static void PlaceBottomRight(SpriteRenderer r, int x, int y)
        {
            if (r.sprite == null)
                return;
            PlaceBottomLeft(r, x - (int)r.sprite.rect.width + 1, y);
        }

        /// <summary>絵の左下の角を、ワールドのドット (x, y) の角に合わせる（ピボットの位置に関係なく 1 ドットの格子にのる）。</summary>
        static void PlaceBottomLeft(SpriteRenderer r, int x, int y)
        {
            if (r.sprite == null)
                return;
            Vector2 pivot = r.sprite.pivot;
            r.transform.position = new Vector3((x + pivot.x) / PixelsPerUnit, (y + pivot.y) / PixelsPerUnit, 0f);
        }
    }
}
