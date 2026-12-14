using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 確認用シーン（Ch2_AlleyPreview）だけの部品：傘をさしたルリの立ち姿（正面・左・背中・右の 4 つの向き）を、本物の灯り・雨・前後の並びの中で見るための
    /// 動かない 8 体（暗がりに 4 体、防犯灯の下に 4 体）を出したり消したりする。本番のシーンには置かない。RainPreviewSwitcher と同じ立場。
    ///
    /// キー 7＝8 体を出す／消す（始まりは出ている）、6＝傘の膜の不透明度を 0.3（B。Unity で見たユーザーの選び、2026-12-15）と 0.5（C。見本での最初の選び）で切り替える。
    /// 押した時だけ、画面の左上に 2 秒ほど小さく出す。
    /// ブリッジからは invoke BlueNight.Rendering.UmbrellaPreview.Show（Hide / FilmC / FilmB / State＝今の状態を返すだけ / Where＝足元の位置）。
    ///
    /// 置く位置と並びの番号は Tools/Art/ruri_umbrella.py の LAYOUT と同じ値（どちらかを変えたら、もう片方も同じに直すこと）。
    /// どれも「足元のまん中から右へ何ドット・上へ何ドット」と、ルリの SortingGroup の中の並びの番号。
    /// 絵はどれも足元まんなか（下のふちのまんなか）が基準で縦横が偶数なので、足元からドット単位でずらすだけで 1 ドットの格子に乗る。
    /// </summary>
    public class UmbrellaPreview : MonoBehaviour
    {
        /// <summary>1 枚の絵の置き方：足元のまん中から右へ dx・上へ up ドット、並びの番号 order。</summary>
        public readonly struct Placement
        {
            public readonly string Layer;
            public readonly int Dx, Up, Order;
            public Placement(string layer, int dx, int up, int order) { Layer = layer; Dx = dx; Up = up; Order = order; }
            public Vector3 Offset => new Vector3(Dx, Up, 0f) / 16f;
        }

        // ---- ruri_umbrella.py の LAYOUT と同じ（向きごと）。layer：body＝体、shaft＝背中の柄（ルリより奥）、lantern、nemu、film＝膜、frame＝ふち
        public static readonly Placement[] Down =
        {
            new Placement("body", 0, 0, 0), new Placement("lantern", 7, 6, 1), new Placement("nemu", 9, 13, 2),
            new Placement("film", 9, 25, 20), new Placement("frame", 9, 25, 21),
        };
        public static readonly Placement[] Up =
        {
            new Placement("body", 0, 0, 0), new Placement("shaft", 0, 0, -1), new Placement("nemu", -9, 13, -2),
            new Placement("lantern", -7, 6, -3), new Placement("film", -8, 25, 20), new Placement("frame", -8, 25, 21),
        };
        public static readonly Placement[] Right =
        {
            new Placement("body", 0, 0, 0), new Placement("lantern", 6, 6, 1), new Placement("nemu", 10, 13, 2),
            new Placement("film", 8, 25, 20), new Placement("frame", 8, 25, 21),
        };
        public static readonly Placement[] Left =
        {
            new Placement("body", 0, 0, 0), new Placement("lantern", -6, 6, 1), new Placement("nemu", -10, 13, 2),
            new Placement("film", -7, 25, 20), new Placement("frame", -7, 25, 21),
        };

        /// <summary>向き（down / up / right / left）の置き方。</summary>
        public static Placement[] Layout(string direction)
        {
            switch (direction)
            {
                case "up": return Up;
                case "right": return Right;
                case "left": return Left;
                default: return Down;
            }
        }

        public const float FilmAlphaC = 0.5f, FilmAlphaB = 0.3f;

        const float LabelTime = 2f;
        static UmbrellaPreview instance;

        [SerializeField] GameObject[] figures = new GameObject[0];
        [SerializeField] SpriteRenderer[] films = new SpriteRenderer[0];
        [SerializeField] Font font;
        Text label;
        float labelTimer;
        float filmAlpha = FilmAlphaB;

        public void Configure(GameObject[] figureRoots, SpriteRenderer[] filmRenderers, Font labelFont)
        {
            figures = figureRoots;
            films = filmRenderers;
            font = labelFont;
        }

        void Awake()
        {
            instance = this;
            BuildLabel();
            SetFilm(FilmAlphaB, false);
        }

        void OnDestroy()
        {
            if (instance == this)
                instance = null;
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard != null)
            {
                if (keyboard.digit7Key.wasPressedThisFrame || keyboard.numpad7Key.wasPressedThisFrame)
                    SetShown(!Shown);
                else if (keyboard.digit6Key.wasPressedThisFrame || keyboard.numpad6Key.wasPressedThisFrame)
                    SetFilm(filmAlpha > (FilmAlphaB + FilmAlphaC) / 2f ? FilmAlphaB : FilmAlphaC, true);
            }
            if (labelTimer > 0f)
            {
                labelTimer -= Time.unscaledDeltaTime;
                if (labelTimer <= 0f)
                    label.gameObject.SetActive(false);
            }
        }

        bool Shown => figures.Length > 0 && figures[0] != null && figures[0].activeSelf;

        void SetShown(bool on)
        {
            foreach (var f in figures)
                if (f != null)
                    f.SetActive(on);
            ShowLabel();
        }

        void SetFilm(float alpha, bool announce)
        {
            filmAlpha = alpha;
            foreach (var r in films)
                if (r != null)
                    r.color = new Color(1f, 1f, 1f, alpha);
            if (announce)
                ShowLabel();
        }

        // ブリッジ（invoke）から呼ぶ
        public static string Show() => Call(p => p.SetShown(true));
        public static string Hide() => Call(p => p.SetShown(false));
        public static string FilmC() => Call(p => p.SetFilm(FilmAlphaC, true));
        public static string FilmB() => Call(p => p.SetFilm(FilmAlphaB, true));
        public static string State() => Call(p => { });

        /// <summary>撮った画面（480x270）の中の、8 体の足元のドットの位置を返す（見本の絵と 1 ドットずつ見くらべるため）。</summary>
        public static string Where()
        {
            if (instance == null)
                return "UmbrellaPreview がありません（Ch2_AlleyPreview を再生中か確認）";
            var cam = Camera.main;
            if (cam == null)
                return "Main Camera がありません";
            var parts = new System.Collections.Generic.List<string>();
            foreach (var f in instance.figures)
            {
                if (f == null)
                    continue;
                Vector3 d = (f.transform.position - cam.transform.position) * 16f;
                parts.Add($"{f.name}: foot=({240f + d.x:0.##}, {135f - d.y:0.##})");
            }
            return $"camera=({cam.transform.position.x:0.####}, {cam.transform.position.y:0.####}) " + string.Join(" / ", parts);
        }

        static string Call(System.Action<UmbrellaPreview> action)
        {
            if (instance == null)
                return "UmbrellaPreview がありません（Ch2_AlleyPreview を再生中か確認）";
            action(instance);
            return $"shown={instance.Shown} film={instance.filmAlpha:0.0}";
        }

        void ShowLabel()
        {
            if (label == null)
                return;
            label.text = $"傘のルリ：{(Shown ? "あり" : "なし")}　膜：{(filmAlpha > (FilmAlphaB + FilmAlphaC) / 2f ? "C 50%" : "B 30%")}（7 / 6）";
            label.gameObject.SetActive(true);
            labelTimer = LabelTime;
        }

        // 画面の左上に小さく出す。雨（y −6）・帽子（y −26）の表示と重ならないよう、そのさらに 1 行下
        void BuildLabel()
        {
            var canvasGo = new GameObject("Umbrella Preview Canvas");
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 1042;
            canvasGo.AddComponent<CanvasScaler>();
            var pixelCanvas = canvasGo.AddComponent<PixelPerfectCanvas>();

            var go = new GameObject("Umbrella Label", typeof(RectTransform));
            go.transform.SetParent(pixelCanvas.Frame, false);
            var rect = (RectTransform)go.transform;
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = new Vector2(8f, -46f);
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
