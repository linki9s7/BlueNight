using System;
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
    /// 音は出さない。
    /// </summary>
    public class RainEffect : MonoBehaviour
    {
        const int PixelsPerUnit = 16;
        const int MaxLines = 200;
        const int MaxSplashes = 96;
        const int MaxRipples = 16;
        const float FallTime = 0.25f;                                // 1 本が見えている時間（秒）。落ちる長さ＝速さ×この時間
        static readonly float[] SplashFrameTime = { 0.05f, 0.05f, 0.06f };
        static readonly float[] RippleFrameTime = { 0.10f, 0.12f, 0.12f, 0.14f };

        /// <summary>雨の降り方 1 つ分（案 A・B・C）。</summary>
        [Serializable]
        public class Style
        {
            public string label = "B ふつう";
            public int lineCount = 110;
            public Sprite[] lines;                                   // 長さ違いの線（どれも同じ傾き）
            public int slope = 3;                                    // 下へ slope ドットで横へ 1 ドット
            public float pixelsPerSecond = 220f;
            [Range(0f, 1f)] public float darkAlpha = 0.5f;            // 暗がりでの不透明度（A ほぼ見えない／B うっすら／C はっきり）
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

        [SerializeField] Style[] styles = new Style[0];
        [SerializeField] int styleIndex = 1;
        [SerializeField] Material material;
        [SerializeField] Sprite[] splashFrames = new Sprite[0];
        [SerializeField] Sprite[] rippleLarge = new Sprite[0];
        [SerializeField] Sprite[] rippleSmall = new Sprite[0];
        [SerializeField] RectInt[] splashAreas = new RectInt[0];      // はねを出してよい地面（ワールドのドット座標）
        [SerializeField] RectInt[] noSplashAreas = new RectInt[0];    // その中でも出さない所（軒下の乾いた石畳など）
        [SerializeField] Puddle[] puddles = new Puddle[0];
        [SerializeField] int lineOrder = 900;                         // 降る線：すべての手前
        [SerializeField] int groundOrder = -92;                       // はね・輪：水たまり（-95）より手前、暗がり（-90）・人物より奥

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

        public int StyleIndex => styleIndex;
        public int StyleCount => styles.Length;
        public bool Raining => styleIndex >= 0 && styleIndex < styles.Length;
        public string Label => Raining ? styles[styleIndex].label : "雨なし";

        public void Configure(Style[] rainStyles, int startStyle, Material litMaterial, Sprite[] splash, Sprite[] large, Sprite[] small,
            RectInt[] groundAreas, RectInt[] dryAreas, Puddle[] puddleSpots)
        {
            styles = rainStyles;
            styleIndex = startStyle;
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
            rippleRenderers = MakePool("Rain Ripple", MaxRipples, groundOrder);
            splashes = new Anim[MaxSplashes];
            ripples = new Anim[MaxRipples];
            puddleTimers = new float[puddles.Length];
        }

        void Start()
        {
            cam = Camera.main;
            lights = Array.FindAll(FindObjectsOfType<Light2D>(), l => l.lightType == Light2D.LightType.Point);
            SetStyle(styleIndex);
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

        /// <summary>案を替える。範囲の外（−1 など）なら雨を止める（降っている線・はね・輪も消す）。</summary>
        public void SetStyle(int index)
        {
            styleIndex = index;
            if (lineRenderers == null)
                return;
            foreach (var r in lineRenderers) r.enabled = false;
            foreach (var r in splashRenderers) r.enabled = false;
            foreach (var r in rippleRenderers) r.enabled = false;
            for (int i = 0; i < splashes.Length; i++) splashes[i].active = false;
            for (int i = 0; i < ripples.Length; i++) ripples[i].active = false;
            if (!Raining)
                return;

            var style = styles[styleIndex];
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
            var style = styles[styleIndex];
            float dt = Time.deltaTime;
            int count = Mathf.Min(style.lineCount, MaxLines);

            for (int i = 0; i < count; i++)
            {
                ref Drop d = ref drops[i];
                d.age += dt;
                if (d.age >= d.life)
                {
                    if (random.NextDouble() < style.splashChance && CanSplash(d.landX, d.landY))
                        StartSplash(d.landX, d.landY);
                    Respawn(i, style);
                }
                // まだ落ちる高さ（ドット）。横のずれは下へ slope ドットごとに 1 ドット（線の絵と同じ傾き）
                int up = Mathf.RoundToInt(d.fall * (1f - d.age / d.life));
                int x = d.landX - up / Mathf.Max(1, style.slope);
                int y = d.landY + up;
                var r = lineRenderers[i];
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
                r.color = new Color(1f, 1f, 1f, Alpha(a.x, a.y, styles[styleIndex]));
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
