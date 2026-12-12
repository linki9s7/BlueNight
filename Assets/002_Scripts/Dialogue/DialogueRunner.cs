using System;
using System.Text;
using BlueNight.Audio;
using BlueNight.Core;
using BlueNight.Player;
using BlueNight.Rendering;
using UnityEngine;
using UnityEngine.UI;

namespace BlueNight.Dialogue
{
    /// <summary>
    /// 画面下の会話ウィンドウ。1 文字ずつ表示し、決定ボタンで進める。
    /// UI は起動時にコードで組み立てる（480x270 基準で拡大）。
    /// 字の量は、ユーザーの希望で『UNREAL LIFE』に寄せた：文字は 12 ドット、1 行 31 字・2 行。
    /// 板の見た目と配置は前のまま（青みのある板と水色のふち、板の中の左に顔 48x48、その右に名前と本文）。
    /// 透ける黒い箱・名前を板の外に出す形は、ユーザーが「見にくい」と言ったのでやめた。
    /// </summary>
    public class DialogueRunner : MonoBehaviour
    {
        public static DialogueRunner Instance { get; private set; }

        /// <summary>会話中は true。プレイヤーの操作や調べるを止めるのに使う。</summary>
        public static bool IsBusy => Instance != null && Instance.lines != null;

        /// <summary>このフレームで会話が閉じた（同じボタン押しで次の会話が始まらないように）。</summary>
        public static bool ClosedThisFrame => Instance != null && Instance.closedFrame == Time.frameCount;

        [SerializeField] Font font;
        [SerializeField] float charactersPerSecond = 28f;
        [SerializeField] Color speakerColor = new Color(0.99f, 0.91f, 0.66f);
        [SerializeField] Color textColor = new Color(0.96f, 0.96f, 1f);
        [SerializeField] Color shadowTextColor = new Color(0.62f, 0.82f, 1f);
        [SerializeField, Tooltip("顔グラフィック（名前 → 絵）")] Face[] faces = Array.Empty<Face>();
        [SerializeField, Tooltip("服で顔を替える（序章のパジャマ・マフラー無し）。上から順に、untilFlag が立つまで使う")]
        FaceOutfit[] outfits = Array.Empty<FaceOutfit>();

        [Serializable]
        public class Face
        {
            public string name;
            public Sprite sprite;
        }

        /// <summary>prefix で始まる顔を、untilFlag が立つまで replacement で始まる顔に替える（例：ruri_ → ruri_pajama_）。替えの絵が無ければそのまま。</summary>
        [Serializable]
        public class FaceOutfit
        {
            public string prefix;
            public string untilFlag;
            public string replacement;
        }

        DialogueLine[] lines;
        string current = string.Empty;   // いま出している文（折り返し済み）
        Action onComplete;
        int index;
        float shown;
        int closedFrame = -1;
        int openedFrame = -1;
        PlayerController player;

        GameObject window;
        Text speakerText;
        Text bodyText;
        Text nextMark;
        Image faceImage;
        RectTransform bodyRect;
        RectTransform speakerRect;
        Vector2 bodyBasePosition;

        // 寸法はどれも 480x270 のドット。板は画面の下。顔は板の中の左、上下の真ん中。名前と本文はその右
        const float BoxLeft = 12f;
        const float BoxBottom = 8f;
        const float BoxWidth = 456f;
        const float BoxHeight = 68f;
        const float FaceSize = 48f;
        const float FaceLeft = 8f;
        const float TextLeft = FaceLeft + FaceSize + 8f;
        // 顔の絵が無いとき（影の声・ト書き・画面の文字）は、顔の場所を空けずに左へ詰める
        const float TextLeftNoFace = 12f;
        // 本文の位置（板の左上から）。名前があるときは名前の欄の下、無いとき（ト書き・画面の文字）は少し上
        const float BodyTopNamed = 21f;
        const float BodyTopUnnamed = 13f;

        // 文字の大きさ（480x270 のドット）。DotGothic16 は 16 ドット用の字なので、12 では 1 ドットの太さが少しふぞろいになる
        const int FontPx = 12;
        // 行の間隔（480x270 のドット）。2 行で箱に収まる
        const float LinePitch = 20f;
        // フォントが持っている行の間隔（字の大きさ 1 あたり。DotGothic16 は 16 の字で約 23.5）
        const float FontPitchPerPx = 23.5f / 16f;

        /// <summary>1 行に入る字数（全角。半角は 0.5 字）と、1 ウィンドウの行数。台本の字数の点検（Tools/Story/count_lines.py）と同じ数にする。</summary>
        public const int CharsPerLine = 31;
        public const int MaxLines = 2;

        public void Configure(Font dialogueFont) => font = dialogueFont;

        public void ConfigureFaces(Face[] faceSprites, FaceOutfit[] outfitRules)
        {
            faces = faceSprites ?? Array.Empty<Face>();
            outfits = outfitRules ?? Array.Empty<FaceOutfit>();
        }

        Sprite FindFace(string name)
        {
            if (string.IsNullOrEmpty(name))
                return null;
            foreach (var rule in outfits)
            {
                if (string.IsNullOrEmpty(rule.prefix) || !name.StartsWith(rule.prefix)
                    || string.IsNullOrEmpty(rule.untilFlag) || GameFlags.Has(rule.untilFlag))
                    continue;
                var dressed = FaceNamed(rule.replacement + name.Substring(rule.prefix.Length));
                if (dressed != null)
                    return dressed;
            }
            return FaceNamed(name);
        }

        Sprite FaceNamed(string name)
        {
            foreach (var f in faces)
                if (f.name == name)
                    return f.sprite;
            return null;
        }

        void Awake()
        {
            Instance = this;
            BuildUi();
            window.SetActive(false);
        }

        void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        public void Play(DialogueLine[] dialogue, Action completed = null)
        {
            if (dialogue == null || dialogue.Length == 0)
            {
                completed?.Invoke();
                return;
            }
            if (IsBusy)
                return;

            lines = dialogue;
            onComplete = completed;
            index = 0;
            shown = 0f;
            openedFrame = Time.frameCount;
            window.SetActive(true);

            if (player == null)
                player = FindObjectOfType<PlayerController>();
            if (player != null)
                player.InputEnabled = false;

            ShowLine();
        }

        void Update()
        {
            if (lines == null)
                return;

            var line = lines[index];
            int total = current.Length;
            if (shown < total)
            {
                int before = (int)shown;
                shown = Mathf.Min(total, shown + charactersPerSecond * Time.unscaledDeltaTime);
                bodyText.text = current.Substring(0, (int)shown);
                // 文字送りの音：2 文字に 1 回（空白・句読点では鳴らさない）
                for (int i = before; i < (int)shown; i++)
                    if (i % 2 == 0 && !char.IsWhiteSpace(current[i]) && "、。！？…「」".IndexOf(current[i]) < 0)
                    {
                        SoundEffects.Play("text_blip", line.shadowVoice ? 0.5f : 0.7f, 0.04f);
                        break;
                    }
            }

            bool done = shown >= total;
            nextMark.enabled = done && Mathf.Repeat(Time.unscaledTime, 0.8f) < 0.5f;

            // 影の声は、ことばが不安定に揺れる
            bodyRect.anchoredPosition = line.shadowVoice
                ? bodyBasePosition + new Vector2(Mathf.Round(Mathf.Sin(Time.unscaledTime * 23f)), 0f)  // 1 ドット単位で震える（半ドットはミクセルになる）
                : bodyBasePosition;

            // 会話を開いたボタン押しで 1 行目を飛ばさない
            if (Time.frameCount == openedFrame || !GameInput.ConfirmPressed)
                return;

            if (!done)
            {
                shown = total;
                bodyText.text = current;
                return;
            }

            SoundEffects.Play("decide", 0.6f, 0f);
            index++;
            if (index < lines.Length)
                ShowLine();
            else
                Close();
        }

        // 行の頭に置かない字（句読点・閉じかっこ・小さい字・のばす音）
        const string NoLineHead = "、。，．！？…‥ー」』）ゃゅょっぁぃぅぇぉゎャュョッァィゥェォヮ々";

        /// <summary>
        /// 画面に出す形にする：1 行 CharsPerLine 字で折り返す（台本の改行はそのまま生かす）。
        /// uGUI の Text に任せると、半角の空白の所で早く折れたり、行の頭に「。」が来たりするので、ここで決めてしまう。
        /// 行の頭に置けない字が来たら、前の行の最後の 1 字といっしょに次の行へ送る。
        /// </summary>
        public static string ForDisplay(string text)
        {
            var sb = new StringBuilder(text.Length + 4);
            float width = 0f;
            foreach (char c in text)
            {
                if (c == '\n')
                {
                    sb.Append(c);
                    width = 0f;
                    continue;
                }
                float w = c < 0x80 ? 0.5f : 1f;
                if (width + w > CharsPerLine)
                {
                    if (c == ' ')
                        continue;   // 行の変わり目の空白は出さない
                    char last = sb.Length > 0 ? sb[sb.Length - 1] : '\n';
                    if (NoLineHead.IndexOf(c) >= 0 && last != '\n')
                    {
                        sb.Length--;
                        sb.Append('\n').Append(last);
                        width = last < 0x80 ? 0.5f : 1f;
                    }
                    else
                    {
                        sb.Append('\n');
                        width = 0f;
                    }
                }
                sb.Append(c);
                width += w;
            }
            return sb.ToString();
        }

        void ShowLine()
        {
            var line = lines[index];
            shown = 0f;
            speakerText.text = line.speaker;
            speakerText.enabled = !string.IsNullOrEmpty(line.speaker);
            var face = FindFace(line.face);
            faceImage.enabled = face != null;
            faceImage.sprite = face;
            float left = face != null ? TextLeft : TextLeftNoFace;
            speakerRect.anchoredPosition = new Vector2(left, speakerRect.anchoredPosition.y);
            bodyBasePosition = new Vector2(left, speakerText.enabled ? -BodyTopNamed : -BodyTopUnnamed);
            bodyRect.anchoredPosition = bodyBasePosition;
            current = ForDisplay(line.text);
            bodyText.text = string.Empty;
            bodyText.color = line.shadowVoice ? shadowTextColor : textColor;
        }

        void Close()
        {
            lines = null;
            closedFrame = Time.frameCount;
            window.SetActive(false);
            if (player != null)
                player.InputEnabled = true;

            var callback = onComplete;
            onComplete = null;
            callback?.Invoke();
        }

        // ------------------------------------------------------------------ UI

        void BuildUi()
        {
            var canvasGo = new GameObject("Dialogue Canvas");
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            // 暗転（ScreenFader：1000）より手前。回想や章のタイトルは、暗転した画面の上に言葉を出す
            canvas.sortingOrder = 1100;
            canvasGo.AddComponent<CanvasScaler>();
            // 拡大率は 480×270 の整数倍に固定（文字もゲーム画面と同じドットの大きさになる）
            var pixelCanvas = canvasGo.AddComponent<PixelPerfectCanvas>();

            // 会話ウィンドウ全体（板の入れ物）。画面の左下が原点
            window = new GameObject("Window", typeof(RectTransform));
            window.transform.SetParent(pixelCanvas.Frame, false);
            var windowRect = (RectTransform)window.transform;
            windowRect.anchorMin = windowRect.anchorMax = windowRect.pivot = Vector2.zero;
            windowRect.anchoredPosition = Vector2.zero;
            windowRect.sizeDelta = new Vector2(480f, 96f);

            // 板：青みのある板と、明るい水色のふち
            var boxGo = new GameObject("Box", typeof(RectTransform));
            boxGo.transform.SetParent(window.transform, false);
            var boxRect = (RectTransform)boxGo.transform;
            boxRect.anchorMin = boxRect.anchorMax = boxRect.pivot = Vector2.zero;
            boxRect.anchoredPosition = new Vector2(BoxLeft, BoxBottom);
            boxRect.sizeDelta = new Vector2(BoxWidth, BoxHeight);
            var background = boxGo.AddComponent<Image>();
            background.color = new Color(0.03f, 0.04f, 0.1f, 0.88f);
            background.raycastTarget = false;
            var outline = boxGo.AddComponent<Outline>();
            outline.effectColor = new Color(0.62f, 0.82f, 1f, 0.6f);
            outline.effectDistance = new Vector2(1f, -1f);

            var faceGo = new GameObject("Face", typeof(RectTransform));
            faceGo.transform.SetParent(boxGo.transform, false);
            var faceRect = (RectTransform)faceGo.transform;
            faceRect.anchorMin = faceRect.anchorMax = faceRect.pivot = Vector2.zero;
            faceRect.anchoredPosition = new Vector2(FaceLeft, (BoxHeight - FaceSize) / 2f);
            faceRect.sizeDelta = new Vector2(FaceSize, FaceSize);
            faceImage = faceGo.AddComponent<Image>();
            faceImage.raycastTarget = false;
            faceImage.enabled = false;

            speakerText = CreateText("Speaker", boxGo.transform, new Vector2(TextLeft, -4f), new Vector2(200f, 14f), speakerColor);
            speakerRect = (RectTransform)speakerText.transform;

            bodyText = CreateText("Body", boxGo.transform, new Vector2(TextLeft, -BodyTopNamed),
                new Vector2(CharsPerLine * FontPx + 4f, BoxHeight), textColor);
            bodyText.lineSpacing = LinePitch / (FontPitchPerPx * FontPx);
            bodyText.horizontalOverflow = HorizontalWrapMode.Overflow;   // 折り返しは ForDisplay で済ませてある
            bodyRect = (RectTransform)bodyText.transform;
            bodyBasePosition = bodyRect.anchoredPosition;

            // 送りの印：板の中の右下
            nextMark = CreateText("Next", boxGo.transform, new Vector2(BoxWidth - 17f, -BoxHeight + 16f), new Vector2(16f, 14f), speakerColor);
            nextMark.text = "▼";
        }

        Text CreateText(string name, Transform parent, Vector2 position, Vector2 size, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rect = (RectTransform)go.transform;
            // 位置と大きさは、親の左上からの 480x270 のドット
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = position;
            rect.sizeDelta = size;

            var text = go.AddComponent<Text>();
            text.font = font;
            text.fontSize = FontPx;
            text.lineSpacing = 1.05f;
            text.color = color;
            text.alignment = TextAnchor.UpperLeft;
            text.horizontalOverflow = HorizontalWrapMode.Wrap;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            text.raycastTarget = false;
            return text;
        }
    }
}
