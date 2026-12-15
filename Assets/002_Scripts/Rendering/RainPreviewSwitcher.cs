using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 確認用シーン（Ch2_AlleyPreview）だけの部品：雨と、ぬれた石畳の映りこみを、再生中に入れたり消したりして見比べる。
    /// 本番のシーンには置かない。
    /// キー 0＝雨あり／なし（始まりは雨あり）、9＝映りこみあり／なし（始まりはあり）。切り替えた時だけ、画面の左上に 2 秒ほど小さく出す。
    /// ブリッジからは invoke BlueNight.Rendering.RainPreviewSwitcher.RainOn（RainOff / DripsOnly / ReflectionsOn / ReflectionsOff / ToggleFreeze）。
    /// ToggleFreeze は雨・しずく・雨どいの水の動きをその場で止める（形を 1 ドットずつ確かめて撮るため）。
    /// </summary>
    public class RainPreviewSwitcher : MonoBehaviour
    {
        const float LabelTime = 2f;
        static RainPreviewSwitcher instance;

        [SerializeField] RainEffect rain;
        [SerializeField] Font font;
        [SerializeField] Behaviour[] moving = new Behaviour[0];     // 止める時に止める部品（雨・しずく・雨どいの水）
        [SerializeField] GameObject[] reflections = new GameObject[0];
        Text label;
        float labelTimer;
        bool frozen;

        public void Configure(RainEffect target, Font labelFont, Behaviour[] animated, GameObject[] wetReflections)
        {
            rain = target;
            font = labelFont;
            moving = animated;
            reflections = wetReflections;
        }

        void Awake()
        {
            instance = this;
            BuildLabel();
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
                if (keyboard.digit0Key.wasPressedThisFrame || keyboard.numpad0Key.wasPressedThisFrame)
                    SetRain(!rain.Raining);
                else if (keyboard.digit9Key.wasPressedThisFrame || keyboard.numpad9Key.wasPressedThisFrame)
                    SetReflections(!ReflectionsShown);
            }
            if (labelTimer > 0f)
            {
                labelTimer -= Time.unscaledDeltaTime;
                if (labelTimer <= 0f)
                    label.gameObject.SetActive(false);
            }
        }

        bool ReflectionsShown => reflections.Length > 0 && reflections[0] != null && reflections[0].activeSelf;

        void SetRain(bool on)
        {
            if (rain == null)
                return;
            rain.SetRaining(on);
            foreach (var b in moving)
                if (b != null && b != rain && !(b is RainEffect))
                    b.gameObject.SetActive(on);                         // しずく・雨どいの水も雨といっしょに
            Show();
        }

        void SetReflections(bool on)
        {
            foreach (var r in reflections)
                if (r != null)
                    r.SetActive(on);
            Show();
        }

        void Show()
        {
            if (label == null)
                return;
            label.text = $"雨：{(rain != null && rain.Raining ? "あり" : "なし")}　映りこみ：{(ReflectionsShown ? "あり" : "なし")}（0 / 9）";
            label.gameObject.SetActive(true);
            labelTimer = LabelTime;
        }

        // ブリッジ（invoke）から呼ぶ
        public static string RainOn() => Call(s => s.SetRain(true));
        public static string RainOff() => Call(s => s.SetRain(false));
        /// <summary>確かめ用：降る線・はね・輪だけを止め、しずくと雨どいの水は残す（小さい物の形を見るため）。</summary>
        public static string DripsOnly() => Call(s =>
        {
            s.rain.SetRaining(false);
            foreach (var b in s.moving)
                if (b != null && !(b is RainEffect))
                    b.gameObject.SetActive(true);
        });
        public static string ReflectionsOn() => Call(s => s.SetReflections(true));
        public static string ReflectionsOff() => Call(s => s.SetReflections(false));

        /// <summary>雨・しずく・雨どいの水の動きを止める／また動かす（絵はその場に残る）。</summary>
        public static string ToggleFreeze() => Call(s =>
        {
            s.frozen = !s.frozen;
            foreach (var b in s.moving)
                if (b != null)
                    b.enabled = !s.frozen;
        });

        static string Call(System.Action<RainPreviewSwitcher> action)
        {
            if (instance == null)
                return "RainPreviewSwitcher がありません（Ch2_AlleyPreview を再生中か確認）";
            action(instance);
            return $"rain={(instance.rain != null && instance.rain.Raining)} reflections={instance.ReflectionsShown} frozen={instance.frozen}";
        }

        // 画面の左上に小さく出す（「見渡す」の表示と同じ、480×270 の整数倍の UI）。切り替えた時だけ 2 秒
        void BuildLabel()
        {
            var canvasGo = new GameObject("Rain Preview Canvas");
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 1040;
            canvasGo.AddComponent<CanvasScaler>();
            var pixelCanvas = canvasGo.AddComponent<PixelPerfectCanvas>();

            var go = new GameObject("Rain Label", typeof(RectTransform));
            go.transform.SetParent(pixelCanvas.Frame, false);
            var rect = (RectTransform)go.transform;
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = new Vector2(8f, -6f);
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
