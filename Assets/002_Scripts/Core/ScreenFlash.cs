using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace BlueNight.Core
{
    /// <summary>
    /// 画面を一瞬だけ白く光らせる（影を捕まえた瞬間の手ごたえ）。一時停止に左右されない時間で動く。
    /// 暗転（ScreenFader：1000）より下、ゲーム画面より上。
    /// </summary>
    public class ScreenFlash : MonoBehaviour
    {
        static ScreenFlash instance;

        Image cover;
        Coroutine running;

        /// <summary>alpha の明るさで光らせ、seconds 秒で消す。シーンに無ければ作る。</summary>
        public static void Play(float alpha, float seconds)
        {
            if (instance == null)
                instance = new GameObject("Screen Flash").AddComponent<ScreenFlash>();
            instance.Begin(alpha, seconds);
        }

        void Awake()
        {
            var canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 900;
            var go = new GameObject("Cover", typeof(RectTransform));
            go.transform.SetParent(transform, false);
            var rect = (RectTransform)go.transform;
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = rect.offsetMax = Vector2.zero;
            cover = go.AddComponent<Image>();
            cover.color = new Color(0.86f, 0.93f, 1f, 0f);   // 月明かりの白（真っ白にしない）
            cover.raycastTarget = false;
        }

        void OnDestroy()
        {
            if (instance == this)
                instance = null;
        }

        void Begin(float alpha, float seconds)
        {
            if (running != null)
                StopCoroutine(running);
            running = StartCoroutine(Fade(alpha, seconds));
        }

        IEnumerator Fade(float alpha, float seconds)
        {
            var c = cover.color;
            for (float t = 0f; t < seconds; t += Time.unscaledDeltaTime)
            {
                c.a = Mathf.Lerp(alpha, 0f, t / seconds);
                cover.color = c;
                yield return null;
            }
            c.a = 0f;
            cover.color = c;
            running = null;
        }
    }
}
