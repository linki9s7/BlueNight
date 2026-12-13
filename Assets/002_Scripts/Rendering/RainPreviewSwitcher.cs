using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 確認用シーン（Ch2_AlleyPreview）だけの部品：雨の案を再生中に切り替えて見比べる。本番のシーンには置かない。
    /// キー 1＝A、2＝B、3＝C、4＝B と C の間、0＝雨なし。画面の左上に「雨：B ふつう」と小さく出す。
    /// ブリッジからは invoke BlueNight.Rendering.RainPreviewSwitcher.UseA（UseB / UseC / UseBC / UseNone）。
    /// ToggleFreeze で雨の動きを止めて撮れる（線の形を 1 ドットずつ確かめるため）。
    /// 雨の案が決まったら、この部品と選ばれなかった案は消す。
    /// </summary>
    public class RainPreviewSwitcher : MonoBehaviour
    {
        static RainPreviewSwitcher instance;

        [SerializeField] RainEffect rain;
        [SerializeField] Font font;
        Text label;

        public void Configure(RainEffect target, Font labelFont)
        {
            rain = target;
            font = labelFont;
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

        void Start() => Refresh();

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard == null)
                return;
            if (keyboard.digit1Key.wasPressedThisFrame || keyboard.numpad1Key.wasPressedThisFrame) Use(0);
            else if (keyboard.digit2Key.wasPressedThisFrame || keyboard.numpad2Key.wasPressedThisFrame) Use(1);
            else if (keyboard.digit3Key.wasPressedThisFrame || keyboard.numpad3Key.wasPressedThisFrame) Use(2);
            else if (keyboard.digit4Key.wasPressedThisFrame || keyboard.numpad4Key.wasPressedThisFrame) Use(3);
            else if (keyboard.digit0Key.wasPressedThisFrame || keyboard.numpad0Key.wasPressedThisFrame) Use(-1);
        }

        void Use(int index)
        {
            if (rain == null)
                return;
            rain.SetStyle(index);
            Refresh();
        }

        void Refresh()
        {
            if (label != null && rain != null)
                label.text = "雨：" + rain.Label + "（1/2/3/4/0 で切り替え）";
        }

        // ブリッジ（invoke）から呼ぶ
        public static string UseA() => UseFromBridge(0);
        public static string UseB() => UseFromBridge(1);
        public static string UseC() => UseFromBridge(2);
        public static string UseBC() => UseFromBridge(3);
        public static string UseNone() => UseFromBridge(-1);

        /// <summary>撮影の確かめ用：雨の動きを止める／また動かす（線はその場に残る）。</summary>
        public static string ToggleFreeze()
        {
            if (instance == null || instance.rain == null)
                return "RainPreviewSwitcher がありません";
            instance.rain.enabled = !instance.rain.enabled;
            return instance.rain.enabled ? "moving" : "frozen";
        }

        static string UseFromBridge(int index)
        {
            if (instance == null)
                return "RainPreviewSwitcher がありません（Ch2_AlleyPreview を再生中か確認）";
            instance.Use(index);
            return instance.rain != null ? instance.rain.Label : "no rain";
        }

        // 画面の左上に小さく出す（「見渡す」の表示と同じ、480×270 の整数倍の UI）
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
        }
    }
}
