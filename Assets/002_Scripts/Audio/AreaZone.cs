using System.Collections.Generic;
using UnityEngine;

namespace BlueNight.Audio
{
    /// <summary>
    /// 場所ごとの音の決まり（四角い範囲）。足音の種類（石・木・濡れた路面）と、屋根の下の度合い（Cover）。
    /// Cover：0＝外、0.5＝軒下、1＝屋内。環境音のこもり方と、傘に当たる雨の音（UmbrellaRainSound）が使う。
    /// 範囲が重なったら、あとから置いたものが優先。
    ///
    /// 保存のしかた：前からある bool の indoor はそのまま残し、新しい cover は「まだ決めていない」＝ −1 から始める。
    /// cover が −1 のゾーン（Cover ができる前に保存したシーンのゾーン）は、indoor から 1／0 に読みかえる。
    /// だから、前に作ったシーンは作り直さなくても、前と同じに鳴る。
    /// </summary>
    public class AreaZone : MonoBehaviour
    {
        public static readonly List<AreaZone> All = new List<AreaZone>();

        [SerializeField] Rect area = new Rect(0f, 0f, 10f, 10f);
        [SerializeField, Tooltip("足音のグループ名（step_stone / step_wood / step_wet）")] string footsteps = "step_wood";
        [SerializeField] bool indoor = true;
        [SerializeField, Tooltip("屋根の下の度合い（0＝外、0.5＝軒下、1＝屋内）。−1 は indoor に従う（前に保存したゾーン）")]
        float cover = -1f;

        public string Footsteps => footsteps;
        public float Cover => cover >= 0f ? Mathf.Clamp01(cover) : (indoor ? 1f : 0f);
        public bool Indoor => Cover >= 1f;

        /// <summary>前からの呼び方。屋内なら Cover 1、外なら 0。</summary>
        public void Configure(Rect worldArea, string footstepGroup, bool isIndoor) =>
            Configure(worldArea, footstepGroup, isIndoor ? 1f : 0f);

        public void Configure(Rect worldArea, string footstepGroup, float coverAmount)
        {
            area = worldArea;
            footsteps = footstepGroup;
            cover = Mathf.Clamp01(coverAmount);
            indoor = cover >= 1f;     // bool のほうも合わせておく（読みかえと食いちがわないように）
        }

        public bool Contains(Vector2 position) => area.Contains(position);

        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        public static AreaZone At(Vector2 position)
        {
            for (int i = All.Count - 1; i >= 0; i--)
                if (All[i].Contains(position))
                    return All[i];
            return null;
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(1f, 0.8f, 0.4f, 0.6f);
            Gizmos.DrawWireCube(area.center, area.size);
        }
    }
}
