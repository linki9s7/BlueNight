using System;

namespace BlueNight.Logic
{
    /// <summary>
    /// 傘の下に雨の線を入れないための範囲。座標はワールドのドット（1 ドット = 1/16 ユニット）、Y は上が大きい。
    ///
    /// 雨の線は「落ちる地面の点」（landX, landY）を持つ。傘の真下の地面（横は Left〜Right、
    /// 前後は足元 FootY から Depth ドットまで。端も含む）に落ちる線だけを、傘の高さ Top で切る。
    /// それより手前や奥の地面に落ちる線は、傘の前やうしろを通るので切らない。
    /// </summary>
    public struct RainShelter
    {
        public int Left, Right, FootY, Depth, Top;

        /// <summary>この地面の点に落ちる線は、傘にさえぎられるか。</summary>
        public bool Covers(int landX, int landY) =>
            landX >= Left && landX <= Right && landY >= FootY - Depth && landY <= FootY + Depth;

        /// <summary>落ちる点から上へ何ドットぶんの線をかくすか（傘の高さまで。傘より上なら 0）。</summary>
        public int HiddenBelowUp(int landY) => Math.Max(0, Top - landY);
    }
}
