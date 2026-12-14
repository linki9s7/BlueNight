using BlueNight.Player;
using UnityEngine;

namespace BlueNight.Audio
{
    /// <summary>
    /// ルリの足音（歩き・小走りの歩幅に合わせて）と、屋根の下に入ったときの環境音のこもり（今いる AreaZone の Cover を渡す）。
    /// 足音の種類は AreaZone で決まる（どこにも入っていなければ石畳）。
    /// </summary>
    [RequireComponent(typeof(PlayerController))]
    public class PlayerAreaSounds : MonoBehaviour
    {
        [SerializeField] string outdoorFootsteps = "step_stone";
        [SerializeField] float walkInterval = 0.36f;
        [SerializeField] float runInterval = 0.24f;
        [SerializeField, Range(0f, 1f)] float footstepVolume = 0.7f;

        PlayerController controller;
        float timer;
        float lastCover;   // 0＝外。どこのゾーンにも入っていなければ外

        void Awake() => controller = GetComponent<PlayerController>();

        void Update()
        {
            var zone = AreaZone.At(transform.position);
            float cover = zone != null ? zone.Cover : 0f;
            if (cover != lastCover && AmbiencePlayer.Instance != null)
                AmbiencePlayer.Instance.SetCover(cover);
            lastCover = cover;

            if (!controller.IsMoving)
            {
                timer = 0.12f;  // 歩き出しの 1 歩目はすぐに
                return;
            }
            timer -= Time.deltaTime;
            if (timer > 0f)
                return;
            timer = controller.IsRunning ? runInterval : walkInterval;
            SoundEffects.Play(zone != null ? zone.Footsteps : outdoorFootsteps, footstepVolume * (controller.IsRunning ? 1.1f : 1f), 0.05f);
        }
    }
}
