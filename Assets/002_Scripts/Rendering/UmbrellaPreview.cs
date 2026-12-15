using BlueNight.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 確認用シーン（Ch2_AlleyPreview）だけの部品：傘をさしたルリを、本物の灯り・雨・前後の並びの中で見るための切り替え。本番のシーンには置かない。RainPreviewSwitcher と同じ立場。
    /// 見るものは 2 つ：動かせるルリの傘（Player/Umbrella。ゲームのフラグは立てずに ForceHeld で出す）と、
    /// 立ち姿（正面・左・背中・右の 4 つの向き）の動かない見本 8 体（暗がりに 4 体、防犯灯の下に 4 体。見くらべ用）。
    ///
    /// キー 7＝動かせるルリの傘あり／なし、6＝傘の膜の不透明度を 0.3（B。Unity で見たユーザーの選び、2026-12-15）と 0.5（C。見本での最初の選び）で切り替える
    /// （動かせるルリと見本 8 体の両方）、5＝雨の線を傘で切る／切らない（見くらべ用）、4＝見本 8 体を出す／消す。
    /// 始まりは「傘あり・30%・切る・見本あり」。押した時だけ、画面の左上に 2 秒ほど小さく出す。
    /// ブリッジからは invoke BlueNight.Rendering.UmbrellaPreview.UmbrellaOn（UmbrellaOff / FilmB / FilmC / ClipOn / ClipOff /
    /// Show / Hide＝見本 8 体 / State＝今の状態を返すだけ / SilentFlag＝フラグを Changed なしで立てる・下ろす / Where＝見本の足元の位置 / WalkLeft・WalkRight・WalkUp・WalkDown・WalkStop＝歩かせる /
    /// Pause・Resume＝時間を止めて途中の 1 コマを撮る / Slow＝時間を 1/10 に）。
    ///
    /// 置く位置と並びの番号は Player/UmbrellaLayout から読む（Tools/Art/ruri_umbrella.py の LAYOUT の写し。どちらかを変えたら、もう片方も同じに直すこと）。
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
            public Placement(string layer, Vector2Int offset, int order) : this(layer, offset.x, offset.y, order) { }
            public Vector3 Offset => new Vector3(Dx, Up, 0f) / 16f;
        }

        // ---- 値は UmbrellaLayout（向きごと）。layer：body＝体、shaft＝背中の柄（ルリより奥）、lantern、nemu、film＝膜、frame＝ふち
        // 並べる順（作る子の順）は今までどおり：背中だけ、柄・ネム・ランタンの順で、ほかは ランタン・ネム の順
        public static readonly Placement[] Down = Front(UmbrellaLayout.Down);
        public static readonly Placement[] Up =
        {
            new Placement("body", UmbrellaLayout.Body, UmbrellaLayout.BodyOrder),
            new Placement("shaft", UmbrellaLayout.Shaft, UmbrellaLayout.ShaftOrder),
            new Placement("nemu", UmbrellaLayout.Up.Nemu, UmbrellaLayout.Up.NemuOrder),
            new Placement("lantern", UmbrellaLayout.Up.Lantern, UmbrellaLayout.Up.LanternOrder),
            new Placement("film", UmbrellaLayout.Up.Canopy, UmbrellaLayout.FilmOrder),
            new Placement("frame", UmbrellaLayout.Up.Canopy, UmbrellaLayout.FrameOrder),
        };
        public static readonly Placement[] Right = Front(UmbrellaLayout.Right);
        public static readonly Placement[] Left = Front(UmbrellaLayout.Left);

        /// <summary>正面・横の並び：体、ランタン、ネム、膜、ふち。</summary>
        static Placement[] Front(UmbrellaLayout.Pose p) => new[]
        {
            new Placement("body", UmbrellaLayout.Body, UmbrellaLayout.BodyOrder),
            new Placement("lantern", p.Lantern, p.LanternOrder),
            new Placement("nemu", p.Nemu, p.NemuOrder),
            new Placement("film", p.Canopy, UmbrellaLayout.FilmOrder),
            new Placement("frame", p.Canopy, UmbrellaLayout.FrameOrder),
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

        public const float FilmAlphaC = 0.5f, FilmAlphaB = UmbrellaLayout.FilmAlpha;

        const float LabelTime = 2f;
        static UmbrellaPreview instance;

        [SerializeField] GameObject[] figures = new GameObject[0];
        [SerializeField] SpriteRenderer[] films = new SpriteRenderer[0];
        [SerializeField] Font font;
        [SerializeField, Tooltip("動かせるルリの傘")] BlueNight.Player.Umbrella umbrella;
        [SerializeField, Tooltip("傘で線を切る雨")] RainEffect rain;
        Text label;
        float labelTimer;
        float filmAlpha = FilmAlphaB;

        public void Configure(GameObject[] figureRoots, SpriteRenderer[] filmRenderers, Font labelFont)
        {
            figures = figureRoots;
            films = filmRenderers;
            font = labelFont;
        }

        /// <summary>動かせるルリの傘と、それで線を切る雨（ルリと雨はシーンを作る処理の後のほうで作るので、別に渡す）。</summary>
        public void ConfigureWalking(BlueNight.Player.Umbrella walkingUmbrella, RainEffect rainEffect)
        {
            umbrella = walkingUmbrella;
            rain = rainEffect;
        }

        void Awake()
        {
            instance = this;
            BuildLabel();
            SetFilm(FilmAlphaB, false);
        }

        void Start()
        {
            if (rain != null)
                rain.ShelterEnabled = true;
            if (umbrella != null)
                umbrella.ForceHeld(true);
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
                    SetHeld(!Held);
                else if (keyboard.digit6Key.wasPressedThisFrame || keyboard.numpad6Key.wasPressedThisFrame)
                    SetFilm(filmAlpha > (FilmAlphaB + FilmAlphaC) / 2f ? FilmAlphaB : FilmAlphaC, true);
                else if (keyboard.digit5Key.wasPressedThisFrame || keyboard.numpad5Key.wasPressedThisFrame)
                    SetClip(!Clipped);
                else if (keyboard.digit4Key.wasPressedThisFrame || keyboard.numpad4Key.wasPressedThisFrame)
                    SetShown(!Shown);
            }
            if (labelTimer > 0f)
            {
                labelTimer -= Time.unscaledDeltaTime;
                if (labelTimer <= 0f)
                    label.gameObject.SetActive(false);
            }
        }

        bool Shown => figures.Length > 0 && figures[0] != null && figures[0].activeSelf;
        bool Held => umbrella != null && umbrella.Held;
        bool Clipped => rain != null && rain.ShelterEnabled;

        void SetShown(bool on)
        {
            foreach (var f in figures)
                if (f != null)
                    f.SetActive(on);
            ShowLabel();
        }

        /// <summary>動かせるルリの傘を出す／しまう（ゲームのフラグは立てない。体の絵も一緒に替わる）。</summary>
        void SetHeld(bool on)
        {
            if (umbrella != null)
                umbrella.ForceHeld(on);
            ShowLabel();
        }

        void SetClip(bool on)
        {
            if (rain != null)
                rain.ShelterEnabled = on;
            ShowLabel();
        }

        void SetFilm(float alpha, bool announce)
        {
            filmAlpha = alpha;
            foreach (var r in films)
                if (r != null)
                    r.color = new Color(1f, 1f, 1f, alpha);
            if (umbrella != null)
                umbrella.FilmAlpha = alpha;
            if (announce)
                ShowLabel();
        }

        // ブリッジ（invoke）から呼ぶ
        public static string UmbrellaOn() => Call(p => p.SetHeld(true));
        public static string UmbrellaOff() => Call(p => p.SetHeld(false));
        public static string FilmC() => Call(p => p.SetFilm(FilmAlphaC, true));
        public static string FilmB() => Call(p => p.SetFilm(FilmAlphaB, true));
        public static string ClipOn() => Call(p => p.SetClip(true));
        public static string ClipOff() => Call(p => p.SetClip(false));
        public static string Show() => Call(p => p.SetShown(true));
        public static string Hide() => Call(p => p.SetShown(false));
        public static string State() => Call(p => { });

        /// <summary>
        /// 確認用：見せかけ（ForceHeld）を外して、傘のフラグを Changed を呼ばずに立てる／下ろす（押すたびに反対）。
        /// 「つづきから」でセーブを読む時（GameFlags.Load）と同じ道で、体の絵と傘がそろうかを見る。返事の body は、呼んだ時点（次のフレームの前）の体の絵。
        /// </summary>
        public static string SilentFlag() => Call(p =>
        {
            if (p.umbrella != null)
                p.umbrella.ForceHeld(null);
            var flags = new System.Collections.Generic.List<string>(BlueNight.Core.GameFlags.All);
            if (!flags.Remove(Umbrella.Flag))
                flags.Add(Umbrella.Flag);
            BlueNight.Core.GameFlags.Load(flags);
        }) + $" flag={BlueNight.Core.GameFlags.Has(Umbrella.Flag)} body={BodySprite()}";

        static string BodySprite()
        {
            var player = FindObjectOfType<PlayerController>();
            var r = player != null ? player.GetComponent<SpriteRenderer>() : null;
            return r != null && r.sprite != null ? r.sprite.name : "-";
        }

        // ブリッジから、歩いている途中を撮るために動かせるルリを歩かせる（演出と同じ ScriptedMove。WalkStop で止めて操作に戻す）
        public static string WalkLeft() => Walk(Vector2.left);
        public static string WalkRight() => Walk(Vector2.right);
        public static string WalkUp() => Walk(Vector2.up);
        public static string WalkDown() => Walk(Vector2.down);
        public static string WalkStop() => Walk(null);

        // 歩いている途中の 1 コマを止めて撮る（時間を止める／戻す）。Pause の返事は、その時のルリの位置
        public static string Pause()
        {
            Time.timeScale = 0f;
            var player = FindObjectOfType<BlueNight.Player.PlayerController>();
            return player != null ? $"paused ruri=({player.transform.position.x:0.#####}, {player.transform.position.y:0.#####}) facing={player.Facing}" : "paused";
        }

        public static string Resume()
        {
            Time.timeScale = 1f;
            return "resumed";
        }

        /// <summary>時間を 1/10 にする（ネムが追いつく動きなど、速い動きを何コマも撮るため）。Resume で戻す。</summary>
        public static string Slow()
        {
            Time.timeScale = 0.1f;
            return "slow (x0.1)";
        }

        static string Walk(Vector2? move)
        {
            var player = FindObjectOfType<BlueNight.Player.PlayerController>();
            if (player == null)
                return "ルリがいません（再生中か確認）";
            player.ScriptedMove = move;
            return $"walk={(move.HasValue ? move.Value.ToString() : "stop")} at {player.transform.position}";
        }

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
            return $"umbrella={instance.Held} film={instance.filmAlpha:0.0} clip={instance.Clipped} figures={instance.Shown}";
        }

        void ShowLabel()
        {
            if (label == null)
                return;
            label.text = $"傘：{(Held ? "あり" : "なし")}　膜：{(filmAlpha > (FilmAlphaB + FilmAlphaC) / 2f ? "C 50%" : "B 30%")}\n" +
                $"雨を切る：{(Clipped ? "する" : "しない")}　見本：{(Shown ? "あり" : "なし")}（7 / 6 / 5 / 4）";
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
