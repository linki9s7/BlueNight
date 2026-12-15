using BlueNight.Core;
using BlueNight.Interaction;
using BlueNight.LightShadow;
using UnityEngine;
using UnityEngine.Rendering;

namespace BlueNight.Player
{
    /// <summary>
    /// ルリのランタン。持っている間はルリの手元で光り、ランタン掛けに掛けるとその場に光を固定する。
    /// ランタン立て（第 1 章の終わりにハルからもらう）があれば、地面にも置ける（第 2 章）。
    /// </summary>
    public enum LanternState { Carried, Hung, Placed }

    public class Lantern : MonoBehaviour
    {
        /// <summary>ランタン立てをもらったフラグ（第 1 章 9.8）。</summary>
        public const string StandFlag = "c1_got_lantern_stand";

        [SerializeField] PlayerController holder;
        [SerializeField] SpriteRenderer spriteRenderer;
        [SerializeField] GridLightSource lightSource;
        [SerializeField] Vector2 handOffsetDown = new Vector2(0.42f, 0.35f);
        [SerializeField] Vector2 handOffsetUp = new Vector2(-0.42f, 0.4f);
        [SerializeField] Vector2 handOffsetSide = new Vector2(0.4f, 0.35f);
        [SerializeField] float swingAmplitude = 0.04f;
        [SerializeField, Tooltip("ランタン立てのフラグが無くても置ける（試作シーン）")] bool allowPlacing;
        [SerializeField, Tooltip("地面に置いたときだけ見せるランタン立て（ランタンの子。ランタンは立てのフックに吊るす）")] SpriteRenderer stand;
        [SerializeField, Tooltip("立ての足元から、ランタンを吊るす所（ランタンの足元）までのずれ（ワールド単位）")] Vector2 hangOffset = new Vector2(0f, 6f / 16f);
        [SerializeField, Tooltip("置いたときだけ有効にする SortingGroup。ランタンと立てを 1 つの物として足元の Y で並べ、中では立てを奥に描く（奥の脚がランタンの後ろを通る）")] SortingGroup placedGroup;

        public LanternHook Hook { get; private set; }
        public LanternState State { get; private set; } = LanternState.Carried;
        public bool IsCarried => State == LanternState.Carried;
        public bool CanPlace => allowPlacing || GameFlags.Has(StandFlag);

        public void SetAllowPlacing(bool allow) => allowPlacing = allow;

        public void ConfigureStand(SpriteRenderer standRenderer, Vector2 hang, SortingGroup group = null)
        {
            stand = standRenderer;
            hangOffset = hang;
            placedGroup = group;
            if (stand != null)
            {
                stand.enabled = false;
                stand.sortingOrder = 0;    // グループの中では、立てはランタン（1）より奥
            }
            if (placedGroup != null)
            {
                placedGroup.sortingOrder = 0;
                placedGroup.enabled = false;
            }
        }

        void ShowStand(bool show)
        {
            if (stand != null)
                stand.enabled = show;
            // 置いている間だけ、ランタンと立てを 1 つのグループにする（持つ・掛けるは今までどおり）
            if (placedGroup != null)
                placedGroup.enabled = show;
        }

        float swingTime;
        [SerializeField, Tooltip("傘（第 2 章）。さしている間は、背中向きのランタンを傘の柄とネムより奥にする")] Umbrella umbrella;

        public void ConfigureUmbrella(Umbrella umbrella) => this.umbrella = umbrella;

        public void Configure(PlayerController owner, SpriteRenderer sprite, GridLightSource source)
        {
            holder = owner;
            spriteRenderer = sprite;
            lightSource = source;
        }

        void Start()
        {
            if (lightSource != null && holder != null)
                lightSource.Anchor = holder.transform;
        }

        public void HangOn(LanternHook hook)
        {
            Hook = hook;
            State = LanternState.Hung;
            ShowStand(false);
            // 掛けたランタンは、自分の足元の Y で前後が決まる（ルリの SortingGroup から出す）
            transform.SetParent(null, true);
            transform.position = hook.HangPoint;
            spriteRenderer.sortingOrder = 0;
            spriteRenderer.flipX = false;
            if (lightSource != null)
                lightSource.Anchor = hook.transform;
        }

        /// <summary>地面に置く（foot：置く所の足元のワールド座標）。光はその場所に固定される。</summary>
        public void PlaceAt(Vector3 foot)
        {
            Hook = null;
            State = LanternState.Placed;
            // 置いたランタンは、自分の足元の Y で前後が決まる（ルリの SortingGroup から出す）
            transform.SetParent(null, true);
            transform.position = foot + (stand != null ? (Vector3)hangOffset : Vector3.zero); // ランタン立てのフックに吊るす
            ShowStand(true);
            spriteRenderer.sortingOrder = 1;   // SortingGroup の中で、立て（0）より手前
            spriteRenderer.flipX = false;
            if (lightSource != null)
                lightSource.Anchor = transform;
        }

        public void TakeBack()
        {
            Hook = null;
            State = LanternState.Carried;
            ShowStand(false);
            // 持っている間はルリの子にして、ルリと一緒に前後を決める（下の sortingOrder はルリの中での前後）
            if (holder != null)
                transform.SetParent(holder.transform, true);
            if (lightSource != null && holder != null)
                lightSource.Anchor = holder.transform;
        }

        void LateUpdate()
        {
            if (!IsCarried || holder == null)
                return;

            Vector2 offset;
            switch (holder.Facing)
            {
                case Facing.Up: offset = handOffsetUp; break;
                case Facing.Left: offset = new Vector2(-handOffsetSide.x, handOffsetSide.y); break;
                case Facing.Right: offset = handOffsetSide; break;
                default: offset = handOffsetDown; break;
            }

            // 傘をさしている間だけ、手元のずれを UmbrellaLayout の整数ドットにする（傘の絵はこの位置に合わせて描いた）。
            // 体と傘は「ルリの位置 + 整数ドット」なので、ランタンも合わせないとルリの位置の端数で 1 ドット横にずれる。
            // 正面・背中・左は、上の手の位置を 1 ドットに丸めた値と同じ。右だけ、傘の手が胸の前に出るので前へ 2 ドット。
            // 傘なしは今までどおり（これまでの章はこの位置で確かめ済み）。
            if (umbrella != null && umbrella.Held)
                offset = (Vector2)UmbrellaLayout.For(holder.Facing).Lantern / 16f;

            // 歩いているときだけ、手元で小さく揺れる
            if (holder.IsMoving)
                swingTime += Time.deltaTime * (holder.IsRunning ? 14f : 9f);
            offset.y += Mathf.Sin(swingTime) * swingAmplitude;

            transform.position = holder.transform.position + (Vector3)offset;
            // 背中を向けているときはランタンが体の向こう側になる。
            // 傘をさしている間は、奥から ランタン（-3）・ふたに止まるネム（-2）・傘の柄（-1）・体（0）の順
            bool umbrellaHeld = umbrella != null && umbrella.Held;
            spriteRenderer.sortingOrder = holder.Facing == Facing.Up ? (umbrellaHeld ? -3 : -1) : 1;
        }
    }
}
