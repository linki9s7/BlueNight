using BlueNight.Player;
using BlueNight.Rendering;
using UnityEngine;

namespace BlueNight.Audio
{
    /// <summary>
    /// 傘（透明なビニール傘）に当たる雨の音（第 2 章）。ルリに付ける。
    /// 傘をさしていて（Umbrella.Held）、雨が降っていて（RainEffect.Raining）、屋根の外（今いる AreaZone の Cover が 0.5 より小さい）
    /// 間だけ、ループ umbrella_rain の音量を 0.5 秒で 1 へ、そうでなければ 0 へならす。
    /// umbrella_rain が音の一覧（se_manifest.json）にまだ無いあいだは、何も鳴らさない（警告も出さない）。
    /// </summary>
    public class UmbrellaRainSound : MonoBehaviour
    {
        public const string Group = "umbrella_rain";
        const float FadeSeconds = 0.5f;
        const float ShelteredCover = 0.5f;      // これ以上屋根があれば（軒下・屋内）、傘には当たらない

        [SerializeField] Umbrella umbrella;
        [SerializeField] RainEffect rain;
        [SerializeField, Range(0f, 1f)] float volume = 0.8f;

        AudioSource source;
        AudioFade fade = new AudioFade(0f);
        bool absent;                             // 効果音の一覧が読めた上で umbrella_rain が無いと分かった（もう探さない）

        public void Configure(Umbrella heldUmbrella, RainEffect rainEffect)
        {
            umbrella = heldUmbrella;
            rain = rainEffect;
        }

        void Start()
        {
            if (umbrella == null)
                umbrella = GetComponentInChildren<Umbrella>();
            if (rain == null)
                rain = FindObjectOfType<RainEffect>();
        }

        void Update()
        {
            fade.To(Wet() ? 1f : 0f, FadeSeconds);
            fade.Step(Time.unscaledDeltaTime);   // 環境音と同じく、画面を止める演出の間も流れ続ける

            if (source == null)
            {
                if (fade.IsSilent || absent)
                    return;
                if (!SoundEffects.Ready)
                    return;                       // 効果音の係や一覧がまだ用意できていない：次のフレームでまた見る
                if (!SoundEffects.Has(Group))
                {
                    absent = true;                // 一覧が読めた上で無い：もう探さない（黙っておく）
                    return;
                }
                source = SoundEffects.CreateLoop(Group, transform);
                if (source == null)
                    return;
            }
            source.volume = fade.Gain * SoundEffects.LoopVolume(volume);
        }

        bool Wet()
        {
            if (umbrella == null || !umbrella.Held || rain == null || !rain.Raining)
                return false;
            var zone = AreaZone.At(transform.position);
            float cover = zone != null ? zone.Cover : 0f;
            return cover < ShelteredCover;
        }
    }
}
