using BlueNight.Core;
using BlueNight.Logic;
using UnityEngine;

namespace BlueNight.Player
{
    /// <summary>
    /// 第 2 章の傘：傘を持っている間（フラグ c2_has_umbrella）、ルリの体の絵に傘の絵を重ねる。
    /// 傘は 3 枚：透明なビニールの膜（半透明）、ふち（骨と縁）、背中を向けたときだけ体の奥に見える柄。
    /// 絵は Tools/Art/ruri_umbrella.py。左右の絵は鏡写しではないので、向きごとに専用の絵と位置を使う（flipX は使わない）。
    ///
    /// 位置：ルリの位置（足元のまん中）から、決まったドット数だけずらした所に、傘の絵の下のまん中を置く。
    /// 体の絵もルリの位置そのものに描かれる（体の位置は格子に丸めていない）ので、傘もルリの位置に「ドットの整数倍」を足すだけにする。
    /// こうすると、体と傘のずれはいつも同じドット数になり、歩いても 1 ドットずつちらつかない（傘だけ丸めると、体とずれてしまう）。
    /// 歩く間：体の歩く絵（ruri_umb_walk_*）は 2 コマに 1 回、上半身（腕・手・柄も）が 1 ドット上がる。傘もそのコマだけ
    /// 同じドット数（UmbrellaLayout.WalkLift）上げて、手と柄がずれないようにする。どのコマかは PlayerAnimator.WalkFrame で読む。
    /// PlayerAnimator が LateUpdate で絵を替えた後に置くため、DefaultExecutionOrder でふつうの部品（0）より後ろにする
    /// （同じフレームのうちに体と傘がそろう）。雨を切る範囲（TryGetShelter）は上下させない。
    /// 音は出さない。
    /// </summary>
    [DefaultExecutionOrder(50)]
    public class Umbrella : MonoBehaviour
    {
        /// <summary>傘を持っているフラグ（第 2 章）。</summary>
        public const string Flag = "c2_has_umbrella";

        const int PixelsPerUnit = 16;
        const int ShelterDepth = 4;            // 傘の真下とみなす地面の前後の幅（足元から上下にこのドット数まで）
        const int CanopyHeight = 8;            // 傘の絵の下から、雨を切る高さまで（ドット）

        [SerializeField] PlayerController holder;
        [SerializeField] PlayerAnimator animator;
        [SerializeField] SpriteRenderer frame;
        [SerializeField] SpriteRenderer film;
        [SerializeField] SpriteRenderer shaft;
        [SerializeField] PlayerAnimator.DirectionalFrames frameSprites = new PlayerAnimator.DirectionalFrames();
        [SerializeField] PlayerAnimator.DirectionalFrames filmSprites = new PlayerAnimator.DirectionalFrames();
        [SerializeField] PlayerAnimator.DirectionalFrames shaftSprites = new PlayerAnimator.DirectionalFrames();
        // 初めの値は UmbrellaLayout（ruri_umbrella.py の LAYOUT の写し）
        [SerializeField, Tooltip("正面：足元のまん中から、傘の絵の下のまん中まで（ドット。右・上）")] Vector2Int offsetDown = UmbrellaLayout.Down.Canopy;
        [SerializeField] Vector2Int offsetUp = UmbrellaLayout.Up.Canopy;
        [SerializeField] Vector2Int offsetLeft = UmbrellaLayout.Left.Canopy;
        [SerializeField] Vector2Int offsetRight = UmbrellaLayout.Right.Canopy;
        [SerializeField, Range(0f, 1f)] float filmAlpha = UmbrellaLayout.FilmAlpha;

        bool? forced;
        bool? bodyHeld;     // 体の絵に最後に伝えた Held（まだ伝えていなければ null）

        /// <summary>膜の不透明度（毎フレーム、膜の色に反映する）。</summary>
        public float FilmAlpha
        {
            get => filmAlpha;
            set => filmAlpha = value;
        }

        /// <summary>傘をさしているか。確認用に ForceHeld で決めていればそれ、無ければフラグ。</summary>
        public bool Held => forced ?? GameFlags.Has(Flag);

        public void Configure(PlayerController owner, PlayerAnimator animator, SpriteRenderer frame, SpriteRenderer film,
            SpriteRenderer shaft, PlayerAnimator.DirectionalFrames frameSprites, PlayerAnimator.DirectionalFrames filmSprites,
            PlayerAnimator.DirectionalFrames shaftSprites, Vector2Int offsetDown, Vector2Int offsetUp, Vector2Int offsetLeft,
            Vector2Int offsetRight, float filmAlpha = UmbrellaLayout.FilmAlpha)
        {
            holder = owner;
            this.animator = animator;
            this.frame = frame;
            this.film = film;
            this.shaft = shaft;
            this.frameSprites = frameSprites ?? new PlayerAnimator.DirectionalFrames();
            this.filmSprites = filmSprites ?? new PlayerAnimator.DirectionalFrames();
            this.shaftSprites = shaftSprites ?? new PlayerAnimator.DirectionalFrames();
            this.offsetDown = offsetDown;
            this.offsetUp = offsetUp;
            this.offsetLeft = offsetLeft;
            this.offsetRight = offsetRight;
            FilmAlpha = filmAlpha;
            // ルリの SortingGroup の中での前後：柄は体の奥、膜とふちは体の手前（ふちが膜の上）
            if (film != null) film.sortingOrder = UmbrellaLayout.FilmOrder;
            if (frame != null) frame.sortingOrder = UmbrellaLayout.FrameOrder;
            if (shaft != null) shaft.sortingOrder = UmbrellaLayout.ShaftOrder;
            Hide();
        }

        /// <summary>
        /// 確認用：フラグに関係なく傘をさす（true）／ささない（false）。null でフラグに従う。
        /// 体の絵（傘を持つ服）も同じように切りかえる。
        /// </summary>
        public void ForceHeld(bool? value)
        {
            forced = value;
            if (animator != null)
                animator.ForceOutfitWhile(Flag, value);
        }

        /// <summary>傘の真下に雨の線を入れない範囲（ワールドのドット）。傘をさしていなければ false。</summary>
        public bool TryGetShelter(out RainShelter shelter)
        {
            shelter = default;
            if (holder == null || !Held)
                return false;
            Sprite canopy = First(frameSprites.For(holder.Facing));
            if (canopy == null)
                return false;
            Vector2Int offset = OffsetFor(holder.Facing);
            Vector3 p = holder.transform.position;
            int footX = Mathf.RoundToInt(p.x * PixelsPerUnit);
            int footY = Mathf.RoundToInt(p.y * PixelsPerUnit);
            int width = (int)canopy.rect.width;
            int left = footX + offset.x - width / 2;            // 絵の下のまん中から、いちばん左の列へ（幅は偶数）
            shelter = new RainShelter
            {
                Left = left,
                Right = left + width - 1,
                FootY = footY,
                Depth = ShelterDepth,
                Top = footY + offset.y + CanopyHeight,
            };
            return true;
        }

        // 体の絵（傘を持つ服かどうか）を、傘と同じ Held にそろえる。
        // フラグはセーブの読み込み（GameFlags.Load。Changed を呼ばない）でも変わり、それは AreaManager の Start の中なので、
        // PlayerAnimator の Start（ここで服を選ぶ）より後になることがある。そこで、傘のほうで Held の変わり目（最初のフレームも）を見て、
        // 体に服を選び直させる。Update はどの LateUpdate よりも先なので、PlayerAnimator がこのフレームの絵を選ぶ前に間に合う。
        // 変わらないフレームは bool をくらべるだけ。
        void Update() => SyncBody();

        void SyncBody()
        {
            bool held = Held;
            if (bodyHeld == held)
                return;
            bodyHeld = held;
            if (animator != null)
                animator.Redress();
        }

        // 体の絵は PlayerAnimator が LateUpdate で替え、ルリの位置は物理（補間）が Update より前に動かす。
        // 傘は、その両方が済んだ所に合わせればよいので LateUpdate で置く（DefaultExecutionOrder で PlayerAnimator より後）。
        void LateUpdate()
        {
            SyncBody();     // Update の後で変わった時の念のため（ふつうは Update で済んでいて、何もしない）
            if (holder == null || !Held)
            {
                Hide();
                return;
            }

            Facing facing = holder.Facing;
            Vector3 foot = holder.transform.position;
            Vector2Int offset = OffsetFor(facing);
            // 歩く絵で上半身が上がっているコマは、傘と背中の柄も同じドット数だけ上げる
            int lift = animator != null ? UmbrellaLayout.WalkLift(facing, animator.WalkFrame) : 0;
            Vector3 up = new Vector3(0f, (float)lift / PixelsPerUnit, 0f);
            Vector3 canopyAt = foot + new Vector3((float)offset.x / PixelsPerUnit, (float)offset.y / PixelsPerUnit, 0f) + up;

            Show(film, First(filmSprites.For(facing)), canopyAt);
            Show(frame, First(frameSprites.For(facing)), canopyAt);
            Show(shaft, First(shaftSprites.For(facing)), foot + up);       // 柄は体と同じ位置（背中の絵だけにある）
            if (film != null)
                film.color = new Color(1f, 1f, 1f, FilmAlpha);
        }

        Vector2Int OffsetFor(Facing facing)
        {
            switch (facing)
            {
                case Facing.Up: return offsetUp;
                case Facing.Left: return offsetLeft;
                case Facing.Right: return offsetRight;
                default: return offsetDown;
            }
        }

        static Sprite First(Sprite[] sprites) => sprites != null && sprites.Length > 0 ? sprites[0] : null;

        static void Show(SpriteRenderer r, Sprite sprite, Vector3 position)
        {
            if (r == null)
                return;
            if (sprite == null)
            {
                r.enabled = false;
                return;
            }
            r.sprite = sprite;
            r.transform.position = position;
            r.enabled = true;
        }

        void Hide()
        {
            if (frame != null) frame.enabled = false;
            if (film != null) film.enabled = false;
            if (shaft != null) shaft.enabled = false;
        }
    }
}
