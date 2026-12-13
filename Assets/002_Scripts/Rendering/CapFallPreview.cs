using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 確認用シーン（Ch2_AlleyPreview）だけの部品：海斗の帽子が水たまりに落ちる動きを、見るために再生する。
    /// 本番のシーンには置かない（本番は影を届ける瞬間の演出で、会話・音といっしょに作る）。RainPreviewSwitcher と同じ立場。
    ///
    /// シーンが始まった時は「帽子をかぶって立っている」で待つ。キー 8 で最初から再生（押した時に左上へ 2 秒ほど表示）。
    /// ブリッジからは invoke BlueNight.Rendering.CapFallPreview.Play（Rewind＝最初に戻す / Next / Hold0〜Hold8 / State＝今の段を返すだけ）。
    /// Hold の番号＝段：0 立つ、1 浮く、2 傾く、3 向きが変わる、4 水の上、5〜7 しぶき、8 落ちた後。Next は止めたまま次の段へ。
    ///
    /// 置く位置と長さは Tools/Art/kaito_cap.py の LAYOUT・TIMING と同じ値（どちらかを変えたら、もう片方も同じに直すこと）。
    /// 位置は「海斗の絵（16x35）の左上 K」からのドット。絵はどれも縦横が偶数なので、基準（足元まんなか／真ん中）が 1 ドットの格子に乗る。
    /// 雨の輪は RainEffect が水たまりの左の水面に出している物を使う（ここでは出さない）。
    /// </summary>
    public class CapFallPreview : MonoBehaviour
    {
        // ---- kaito_cap.py の TIMING と同じ（秒）
        const float StandTime = 0.8f;
        static readonly float[] FallTimes = { 0.25f, 0.12f, 0.12f, 0.10f };
        static readonly float[] SplashTimes = { 0.08f, 0.10f, 0.14f };

        // ---- kaito_cap.py の LAYOUT と同じ（ドット。K＝海斗の絵の左上、P＝水たまり ch2_puddle_2 の左上）
        public static readonly Vector2Int PuddleFromKaito = new Vector2Int(12, 27);
        public static readonly Vector2Int CapPuddleFromPuddle = new Vector2Int(20, 2);
        public static readonly Vector2Int SplashFromPuddle = new Vector2Int(14, -3);
        static readonly Vector2Int[] FallFromKaito = { new Vector2Int(2, -4), new Vector2Int(12, 3), new Vector2Int(20, 13), new Vector2Int(30, 24) };

        public const int LastStage = 8;
        const float LabelTime = 2f;
        const float PixelsPerUnit = 16f;
        static CapFallPreview instance;

        [SerializeField] SpriteRenderer kaito;                    // 正面の海斗（SimpleSpriteAnimator つき）
        [SerializeField] Sprite[] capIdle = new Sprite[0];         // kaito_idle_down_*
        [SerializeField] Sprite[] nocapIdle = new Sprite[0];       // kaito_nocap_idle_down_*
        [SerializeField] float idleFps = 3f;
        [SerializeField] Sprite[] fall = new Sprite[0];            // kaito_cap_fall_0〜3
        [SerializeField] Sprite capInPuddle;                      // kaito_cap_puddle
        [SerializeField] Sprite[] splash = new Sprite[0];          // fx_cap_splash_0〜2
        [SerializeField] SpriteRenderer flying;                   // 空中の帽子（SortingGroup の子。並びは海斗の足元のすぐ手前）
        [SerializeField] SpriteRenderer fallen;                   // 落ちた帽子
        [SerializeField] SpriteRenderer splashRenderer;           // しぶき
        [SerializeField] Font font;

        Vector3 kaitoTopLeft;      // ワールド座標の、海斗の絵の左上
        SimpleSpriteAnimator kaitoAnimator;
        int stage;
        float timer;
        bool playing;
        Text label;
        float labelTimer;

        public void Configure(SpriteRenderer kaitoRenderer, Sprite[] withCap, Sprite[] withoutCap, float fps, Sprite[] fallFrames,
            Sprite fallenCap, Sprite[] splashFrames, SpriteRenderer flyingRenderer, SpriteRenderer fallenRenderer,
            SpriteRenderer splashRendererTarget, Font labelFont)
        {
            kaito = kaitoRenderer;
            capIdle = withCap;
            nocapIdle = withoutCap;
            idleFps = fps;
            fall = fallFrames;
            capInPuddle = fallenCap;
            splash = splashFrames;
            flying = flyingRenderer;
            fallen = fallenRenderer;
            splashRenderer = splashRendererTarget;
            font = labelFont;
        }

        void Awake()
        {
            instance = this;
            kaitoAnimator = kaito.GetComponent<SimpleSpriteAnimator>();
            // 海斗の絵は足元まんなかが基準（16x35）：左上＝足元 −(8, −35) ドット
            kaitoTopLeft = kaito.transform.position + new Vector3(-8f, 35f, 0f) / PixelsPerUnit;
            BuildLabel();
            ResetToStand();
        }

        void OnDestroy()
        {
            if (instance == this)
                instance = null;
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard != null && (keyboard.digit8Key.wasPressedThisFrame || keyboard.numpad8Key.wasPressedThisFrame))
            {
                StartPlaying();
                ShowLabel();
            }
            if (labelTimer > 0f)
            {
                labelTimer -= Time.unscaledDeltaTime;
                if (labelTimer <= 0f)
                    label.gameObject.SetActive(false);
            }
            if (!playing)
                return;
            timer += Time.deltaTime;
            while (playing && timer >= Duration(stage))
            {
                timer -= Duration(stage);
                ShowStage(stage + 1);
                if (stage >= LastStage)
                    playing = false;
            }
        }

        static float Duration(int s)
        {
            if (s == 0) return StandTime;
            if (s <= 4) return FallTimes[s - 1];
            if (s <= 7) return SplashTimes[s - 5];
            return float.PositiveInfinity;
        }

        void ResetToStand()
        {
            playing = false;
            timer = 0f;
            ShowStage(0);
        }

        void StartPlaying()
        {
            ResetToStand();
            playing = true;
            ShowStage(0);   // 再生中は立つ段から海斗を 1 コマ目で止める（帽子なしの絵に替わる時に頭が 1 ドット動かないように）
        }

        /// <summary>段 s の見た目にする（0 立つ、1〜4 空中、5〜7 しぶき、8 落ちた後）。</summary>
        void ShowStage(int s)
        {
            stage = Mathf.Clamp(s, 0, LastStage);
            bool hasCap = stage == 0;
            // 再生中（立つ段も）としぶきが終わるまでは、海斗を 1 コマ目で止める。待っている時と落ちた後は、ふつうに待機の動き
            bool still = (stage >= 1 && stage <= 7) || (stage == 0 && playing);
            if (kaitoAnimator != null)
            {
                kaitoAnimator.Configure(hasCap ? capIdle : nocapIdle, idleFps);
                kaitoAnimator.enabled = !still;
            }
            if (still || kaitoAnimator == null)
                kaito.sprite = (hasCap ? capIdle : nocapIdle)[0];
            else if (!kaitoAnimator.enabled)
                kaito.sprite = (hasCap ? capIdle : nocapIdle)[0];

            flying.enabled = stage >= 1 && stage <= 4;
            if (flying.enabled)
            {
                var sprite = fall[stage - 1];
                flying.sprite = sprite;
                Vector2Int tl = FallFromKaito[stage - 1];
                // Characters の絵は足元まんなかが基準
                flying.transform.position = kaitoTopLeft + new Vector3(tl.x + sprite.rect.width / 2f, -(tl.y + sprite.rect.height), 0f) / PixelsPerUnit;
            }
            fallen.enabled = stage >= 5;
            splashRenderer.enabled = stage >= 5 && stage <= 7;
            if (splashRenderer.enabled)
                splashRenderer.sprite = splash[stage - 5];
        }

        // ---- ブリッジ（invoke）から呼ぶ
        public static string Play() => Call(p => { p.StartPlaying(); p.ShowLabel(); });
        /// <summary>最初（帽子をかぶって立っている）に戻して待つ。名前を Reset にしないのは、Unity が部品を足した時に呼ぶ Reset と重なるため。</summary>
        public static string Rewind() => Call(p => p.ResetToStand());
        public static string State() => Call(p => { });
        public static string Next() => Call(p => { p.playing = false; p.ShowStage(p.stage + 1); });
        public static string Hold0() => Hold(0);
        public static string Hold1() => Hold(1);
        public static string Hold2() => Hold(2);
        public static string Hold3() => Hold(3);
        public static string Hold4() => Hold(4);
        public static string Hold5() => Hold(5);
        public static string Hold6() => Hold(6);
        public static string Hold7() => Hold(7);
        public static string Hold8() => Hold(8);

        static string Hold(int s) => Call(p => { p.playing = false; p.timer = 0f; p.ShowStage(s); });

        static string Call(System.Action<CapFallPreview> action)
        {
            if (instance == null)
                return "CapFallPreview がありません（Ch2_AlleyPreview を再生中か確認）";
            action(instance);
            return $"stage={instance.stage} playing={instance.playing}";
        }

        void ShowLabel()
        {
            if (label == null)
                return;
            label.text = "帽子が落ちる（8）";
            label.gameObject.SetActive(true);
            labelTimer = LabelTime;
        }

        // 画面の左上に小さく出す。雨の切り替えの表示（RainPreviewSwitcher、y −6）と重ならないよう、その 1 行下
        void BuildLabel()
        {
            var canvasGo = new GameObject("Cap Fall Preview Canvas");
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 1041;
            canvasGo.AddComponent<CanvasScaler>();
            var pixelCanvas = canvasGo.AddComponent<PixelPerfectCanvas>();

            var go = new GameObject("Cap Fall Label", typeof(RectTransform));
            go.transform.SetParent(pixelCanvas.Frame, false);
            var rect = (RectTransform)go.transform;
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = new Vector2(8f, -26f);
            rect.sizeDelta = new Vector2(300f, 20f);
            label = go.AddComponent<Text>();
            label.font = font;
            label.fontSize = 16;
            label.color = new Color(0.86f, 0.93f, 1f, 1f);
            label.alignment = TextAnchor.UpperLeft;
            label.raycastTarget = false;
            label.horizontalOverflow = HorizontalWrapMode.Overflow;
            label.verticalOverflow = VerticalWrapMode.Overflow;
            var outline = go.AddComponent<Outline>();
            outline.effectColor = new Color(0.03f, 0.04f, 0.1f, 0.9f);
            outline.effectDistance = new Vector2(1f, -1f);
            go.SetActive(false);
        }
    }
}
