using UnityEngine;

namespace BlueNight.Player
{
    /// <summary>
    /// 相棒の蛾・ネム。ルリの肩の後ろあたりを、ふわふわ揺れながらついてくる。
    /// ルリの子（ルリの SortingGroup の中）に置き、ルリと一緒に前後が決まる。
    /// 向きはルリに少し遅れて合わせる（正面・背中・横。左向きは専用の絵で、flipX は使わない）。
    ///
    /// 第 2 章：ルリが傘をさしている間は飛ばずに止まる（ユーザーの案）。
    /// ランタンを手に持っていればランタンのふたの上、持っていなければルリの体（ride。絵が無い間は今までどおり飛ぶ）。
    /// 止まる位置は「止まる先の今の位置 + ドットの整数倍」。格子には丸めない（ランタンも体も丸めていないので、一緒に動く）。
    ///
    /// 動かす順番：ランタンは LateUpdate で手元へ動き、背中向きの前後の番号も決める。
    /// ネムはそのあとで読まないと、ルリが振り向いたコマにふたの位置が 1 コマ遅れる。
    /// LateUpdate どうしの順番は Unity が決めてくれないので、DefaultExecutionOrder でランタン（0）より後ろにする。
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    [DefaultExecutionOrder(100)]
    public class NemuFollower : MonoBehaviour
    {
        const float PixelsPerUnit = 16f;
        const float PerchReach = 2f / PixelsPerUnit;   // 止まる先までこの距離（2 ドット）に来たら、止まる絵に替える
        const float TwitchLength = 0.15f;              // 触角がぴくっと動く長さ（秒）
        const float TwitchIntervalMin = 3f;
        const float TwitchIntervalMax = 5f;
        const float ApproachSmoothFor = 0.6f;          // 止まる先へ向かうとき、はじめにゆっくり寄る時間（秒）。これで届かなければまっすぐ追う
        const float CatchUpSpeedMin = 10f;             // まっすぐ追う速さの下限（ワールド単位／秒）。ルリの走る速さの 2 倍のほうが速ければそちら

        enum Perch { None, Lid, Ride }

        [SerializeField] PlayerController target;
        [SerializeField] Vector2 offset = new Vector2(-0.7f, 1.9f);
        [SerializeField] float smoothTime = 0.35f;
        [SerializeField] float bobAmplitude = 0.15f;
        [SerializeField] float bobFrequency = 1.6f;
        [SerializeField] PlayerAnimator.DirectionalFrames flapFrames;
        [SerializeField] float flapFps = 10f;
        [SerializeField] float turnDelay = 0.2f;

        [Header("止まる（第 2 章の傘）")]
        [SerializeField] Umbrella umbrella;
        [SerializeField] Lantern lantern;
        [SerializeField] PlayerAnimator.DirectionalFrames lidFrames;
        [SerializeField, Tooltip("ランタンの絵の下のまん中から、ネムの絵の下のまん中まで（ドット。右・上）")] Vector2Int lidOffsetDown;
        [SerializeField] Vector2Int lidOffsetUp;
        [SerializeField, Tooltip("右向き。左向きは x を反対にして使う")] Vector2Int lidOffsetSide;
        [SerializeField, Tooltip("ランタンが手に無い間、ルリの体に止まる絵（空なら飛ぶ）")] PlayerAnimator.DirectionalFrames rideFrames;
        [SerializeField, Tooltip("ルリの位置（足元のまん中）から、ネムの絵の下のまん中まで（ドット。右・上）")] Vector2Int rideOffsetDown;
        [SerializeField] Vector2Int rideOffsetUp;
        [SerializeField, Tooltip("右向き。左向きは x を反対にして使う")] Vector2Int rideOffsetSide;

        SpriteRenderer spriteRenderer;
        SpriteRenderer lanternRenderer;
        Vector3 position;   // 親（ルリ）が動いても遅れてついてくるよう、ワールド座標を自分で持つ
        Vector3 velocity;
        float time;
        Facing facing = Facing.Down;
        float turnTimer;

        Perch perch = Perch.None;   // 今向かっている（または止まっている）先
        bool perched;               // 止まる先に着いて、止まる絵になっているか
        float twitchWait;           // 次に触角が動くまで（秒）
        float twitchLeft;           // 触角が動いている残り（秒）
        float approachTime;         // 止まる先へ向かい始めてからの時間（秒）

        public void Configure(PlayerController follow, PlayerAnimator.DirectionalFrames frames)
        {
            target = follow;
            flapFrames = frames;
        }

        /// <summary>傘をさしている間に止まる先（ランタンのふた・ルリの体）を決める。rideFrames が空なら、ランタンが手に無い間は飛ぶ。</summary>
        public void ConfigurePerch(Umbrella umbrella, Lantern lantern, PlayerAnimator.DirectionalFrames lidFrames,
            Vector2Int lidOffsetDown, Vector2Int lidOffsetUp, Vector2Int lidOffsetSide,
            PlayerAnimator.DirectionalFrames rideFrames, Vector2Int rideOffsetDown, Vector2Int rideOffsetUp, Vector2Int rideOffsetSide)
        {
            this.umbrella = umbrella;
            this.lantern = lantern;
            this.lidFrames = lidFrames;
            this.lidOffsetDown = lidOffsetDown;
            this.lidOffsetUp = lidOffsetUp;
            this.lidOffsetSide = lidOffsetSide;
            this.rideFrames = rideFrames;
            this.rideOffsetDown = rideOffsetDown;
            this.rideOffsetUp = rideOffsetUp;
            this.rideOffsetSide = rideOffsetSide;
            lanternRenderer = lantern != null ? lantern.GetComponent<SpriteRenderer>() : null;
        }

        void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            position = transform.position;
            if (lantern != null && lanternRenderer == null)
                lanternRenderer = lantern.GetComponent<SpriteRenderer>();
        }

        /// <summary>エリアを移動したとき、ルリのそばへすぐ移す（止まる条件のときは、止まる位置へ直接）。</summary>
        public void SnapToTarget()
        {
            if (target == null)
                return;

            perch = PerchNow();
            if (perch != Perch.None)
            {
                // ランタンはまだ新しい手元へ動いていないことがあるが、このコマの LateUpdate で置き直す（描かれる前）
                BeginPerch(Seat(perch, target.Facing));
                ShowPerched();
                return;
            }

            perched = false;
            position = target.transform.position + (Vector3)offset;
            transform.position = position;
            velocity = Vector3.zero;
            facing = target.Facing;
        }

        void LateUpdate()
        {
            if (target == null)
                return;

            time += Time.deltaTime;

            // 止まる先が変わったら（傘を閉じた・ランタンを掛けた・取った）、いったん飛んで向かい直す
            Perch now = PerchNow();
            if (now != perch)
            {
                perch = now;
                perched = false;
                approachTime = 0f;   // 新しく向かい始める
            }

            if (perch == Perch.None)
            {
                Fly();
                return;
            }

            Vector3 seat = Seat(perch, target.Facing);
            if (!perched)
            {
                // 飛ぶ絵のまま止まる先へ向かい、2 ドット以内に来たら止まる。
                // はじめは今までどおりゆっくり寄る。ルリが歩きつづけると SmoothDamp は後ろを追うだけで届かないので、
                // しばらくして止まれていなければ、ルリより確実に速くまっすぐ飛んで追いつく
                approachTime += Time.deltaTime;
                if (approachTime <= ApproachSmoothFor)
                {
                    position = Vector3.SmoothDamp(position, seat, ref velocity, smoothTime);
                }
                else
                {
                    float speed = Mathf.Max(CatchUpSpeedMin, target.RunSpeed * 2f);
                    Vector3 from = position;
                    Vector2 xy = Vector2.MoveTowards(position, seat, speed * Time.deltaTime);
                    position = new Vector3(xy.x, xy.y, seat.z);
                    // 途中で傘を閉じたときに、飛ぶ動きへなめらかにつながるよう速さを持っておく
                    velocity = Time.deltaTime > 0f ? (position - from) / Time.deltaTime : Vector3.zero;
                }
                if ((position - seat).sqrMagnitude > PerchReach * PerchReach)
                {
                    transform.position = position;
                    TurnLate();
                    ShowFlying();
                    return;
                }
                BeginPerch(seat);
            }

            // 止まっている間：毎コマ、止まる先の今の位置に置く（ランタンの揺れと一緒に動く）。向きは同じコマで合わせる
            position = seat;
            transform.position = seat;
            ShowPerched();
        }

        // ---------------------------------------------------------------- 飛ぶ（今までどおり）

        void Fly()
        {
            // ルリの向きの反対側（背中側）に回り込む
            float side = target.Facing == Facing.Left ? -offset.x : offset.x;
            Vector3 goal = target.transform.position + new Vector3(side, offset.y + Mathf.Sin(time * bobFrequency * Mathf.PI * 2f) * bobAmplitude, 0f);
            position = Vector3.SmoothDamp(position, goal, ref velocity, smoothTime);
            transform.position = position;

            TurnLate();
            ShowFlying();
        }

        /// <summary>向き：ルリが向きを変えてから少し遅れて振り向く（飛んでいる間だけ）。</summary>
        void TurnLate()
        {
            if (target.Facing != facing)
            {
                turnTimer += Time.deltaTime;
                if (turnTimer >= turnDelay)
                {
                    facing = target.Facing;
                    turnTimer = 0f;
                }
            }
            else
            {
                turnTimer = 0f;
            }
        }

        void ShowFlying()
        {
            // ルリの中での前後：ルリがこちらを向いているとネムは背中の向こう（奥）、背中を向けていると手前
            spriteRenderer.sortingOrder = facing == Facing.Down ? -10 : 10;

            var frames = flapFrames != null ? flapFrames.For(facing) : null;
            if (frames != null && frames.Length > 0)
                spriteRenderer.sprite = frames[(int)(time * flapFps) % frames.Length];
        }

        // ---------------------------------------------------------------- 止まる

        /// <summary>今どこに止まるか。傘をさしていなければ、または止まる絵が無ければ飛ぶ。</summary>
        Perch PerchNow()
        {
            if (umbrella == null || !umbrella.Held)
                return Perch.None;
            if (lantern != null && lantern.IsCarried)
                return HasFrames(lidFrames, target.Facing) ? Perch.Lid : Perch.None;
            return HasFrames(rideFrames, target.Facing) ? Perch.Ride : Perch.None;
        }

        /// <summary>止まる位置：止まる先の今の位置 + ドットの整数倍（格子には丸めない）。</summary>
        Vector3 Seat(Perch p, Facing f)
        {
            Vector2Int dots;
            Vector3 from;
            if (p == Perch.Lid)
            {
                dots = OffsetFor(f, lidOffsetDown, lidOffsetUp, lidOffsetSide);
                from = lantern.transform.position;
            }
            else
            {
                dots = OffsetFor(f, rideOffsetDown, rideOffsetUp, rideOffsetSide);
                from = target.transform.position;
            }
            return from + new Vector3(dots.x / PixelsPerUnit, dots.y / PixelsPerUnit, 0f);
        }

        void BeginPerch(Vector3 seat)
        {
            perched = true;
            position = seat;
            transform.position = seat;
            velocity = Vector3.zero;
            turnTimer = 0f;
            twitchLeft = 0f;
            twitchWait = Random.Range(TwitchIntervalMin, TwitchIntervalMax);
        }

        void ShowPerched()
        {
            facing = target.Facing;
            turnTimer = 0f;

            if (perch == Perch.Lid)
            {
                // ふたの上：ランタンのすぐ手前（背中向きは ランタン -3・ネム -2・傘の柄 -1）
                spriteRenderer.sortingOrder = lanternRenderer != null
                    ? lanternRenderer.sortingOrder + 1
                    : (facing == Facing.Up ? -2 : 2);
            }
            else
            {
                spriteRenderer.sortingOrder = facing == Facing.Up ? -5 : 5;
            }

            // 3〜5 秒に 1 度、0.15 秒だけ 1 コマ目（触角がぴくっと動く）
            if (twitchLeft > 0f)
            {
                twitchLeft -= Time.deltaTime;
            }
            else
            {
                twitchWait -= Time.deltaTime;
                if (twitchWait <= 0f)
                {
                    twitchLeft = TwitchLength;
                    twitchWait = Random.Range(TwitchIntervalMin, TwitchIntervalMax);
                }
            }

            var frames = (perch == Perch.Lid ? lidFrames : rideFrames).For(facing);
            if (frames != null && frames.Length > 0)
                spriteRenderer.sprite = frames[twitchLeft > 0f && frames.Length > 1 ? 1 : 0];
        }

        static bool HasFrames(PlayerAnimator.DirectionalFrames frames, Facing f)
        {
            if (frames == null)
                return false;
            var list = frames.For(f);
            return list != null && list.Length > 0;
        }

        static Vector2Int OffsetFor(Facing f, Vector2Int down, Vector2Int up, Vector2Int side)
        {
            switch (f)
            {
                case Facing.Up: return up;
                case Facing.Left: return new Vector2Int(-side.x, side.y);
                case Facing.Right: return side;
                default: return down;
            }
        }
    }
}
