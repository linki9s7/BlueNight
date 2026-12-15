using System;
using UnityEngine;

namespace BlueNight.Player
{
    /// <summary>
    /// 4 方向のスプライトアニメーション。左向きは専用の絵（形だけ反転し、陰影は左上からの光のまま描き直したもの）を使う。
    /// flipX で反転すると影の位置まで反転して光の向きが逆になるので、反転はしない。
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    public class PlayerAnimator : MonoBehaviour
    {
        [Serializable]
        public class DirectionalFrames
        {
            public Sprite[] down = Array.Empty<Sprite>();
            public Sprite[] up = Array.Empty<Sprite>();
            public Sprite[] right = Array.Empty<Sprite>();
            public Sprite[] left = Array.Empty<Sprite>();

            public Sprite[] For(Facing facing)
            {
                switch (facing)
                {
                    case Facing.Up: return up;
                    case Facing.Left: return left;
                    case Facing.Right: return right;
                    default: return down;
                }
            }
        }

        /// <summary>
        /// ふだんの絵の代わりに使う服。untilFlag の服（序章のパジャマ・マフラー無しのワンピース）は flag が立つまで、
        /// whileFlag の服（第 2 章の傘）は flag が立っている間だけ使う。whileFlag の服のほうを先に見る。
        /// </summary>
        [Serializable]
        public class Outfit
        {
            public string untilFlag;
            public string whileFlag;
            public DirectionalFrames idle = new DirectionalFrames();
            public DirectionalFrames walk = new DirectionalFrames();
            public DirectionalFrames run = new DirectionalFrames();
            public DirectionalFrames inspect = new DirectionalFrames();
            public DirectionalFrames hang = new DirectionalFrames();
            public DirectionalFrames place = new DirectionalFrames();
        }

        /// <summary>1 回だけ再生する動き。</summary>
        public enum Action { None, Inspect, Hang, Place, Grip }

        [SerializeField] PlayerController controller;
        [SerializeField] DirectionalFrames idle = new DirectionalFrames();
        [SerializeField] DirectionalFrames walk = new DirectionalFrames();
        [SerializeField, Tooltip("小走り（無ければ歩きを速く再生する）")] DirectionalFrames run = new DirectionalFrames();
        [SerializeField] DirectionalFrames inspect = new DirectionalFrames();
        [SerializeField] DirectionalFrames hang = new DirectionalFrames();
        [SerializeField] DirectionalFrames place = new DirectionalFrames();
        [SerializeField, Tooltip("マフラーの端を握って、すぐ離す（演出だけで使う）")] DirectionalFrames grip = new DirectionalFrames();
        [Header("服（whileFlag が立っている服が先。無ければ上から順に、untilFlag が立つまでその絵を使う。どれも当てはまらなければ上のふだんの絵）")]
        [SerializeField] Outfit[] outfits = Array.Empty<Outfit>();
        [SerializeField] float idleFps = 3f;
        [SerializeField] float walkFps = 10f;
        [SerializeField] float runFps = 12f;
        [SerializeField] float runFpsScale = 1.5f;
        [SerializeField] float actionFps = 10f;

        SpriteRenderer spriteRenderer;
        float time;
        bool wasMoving;
        bool wasRunning;
        Facing lastFacing;
        Action action;
        float actionTime;

        /// <summary>
        /// 今出している絵が歩きの何コマ目か（0 から）。歩きの絵でなければ −1（立ち・小走りの絵・1 回だけの動き）。
        /// 小走りの絵が無くて歩きを速く再生している間も、歩きのコマとして数える。LateUpdate で絵を替えた時に決まる。
        /// 傘（Umbrella）が、体の上下に合わせて傘を上げるのに使う。
        /// </summary>
        public int WalkFrame { get; private set; } = -1;

        public void Configure(PlayerController owner, DirectionalFrames idleFrames, DirectionalFrames walkFrames,
            DirectionalFrames runFrames = null, DirectionalFrames inspectFrames = null,
            DirectionalFrames hangFrames = null, DirectionalFrames placeFrames = null)
        {
            controller = owner;
            idle = idleFrames;
            walk = walkFrames;
            run = runFrames ?? new DirectionalFrames();
            inspect = inspectFrames ?? new DirectionalFrames();
            hang = hangFrames ?? new DirectionalFrames();
            place = placeFrames ?? new DirectionalFrames();
            // Start のあとで呼ばれたら、ふだんの絵として覚え直して着がえ直す（服の切りかえで古い絵に戻らないように）
            if (baseSaved)
            {
                baseSaved = false;
                SaveBase();
                Dress();
            }
        }

        public void ConfigureGrip(DirectionalFrames gripFrames) => grip = gripFrames ?? new DirectionalFrames();

        /// <summary>序章の服を足す（足した順に使う）。flag が立つまでは、ふだんの絵の代わりにこの絵を使う。</summary>
        public void AddOutfitUntil(string flag, DirectionalFrames idleFrames, DirectionalFrames walkFrames,
            DirectionalFrames runFrames, DirectionalFrames inspectFrames)
        {
            var list = new System.Collections.Generic.List<Outfit>(outfits)
            {
                new Outfit { untilFlag = flag, idle = idleFrames, walk = walkFrames, run = runFrames, inspect = inspectFrames },
            };
            outfits = list.ToArray();
        }

        /// <summary>
        /// flag が立っている間だけ着る服を足す（序章の服より優先する）。空の絵（向きごと）は、ふだんの絵を使う。
        /// 握る動き（Grip）は、いつもふだんの絵。
        /// </summary>
        public void AddOutfitWhile(string flag, DirectionalFrames idleFrames, DirectionalFrames walkFrames,
            DirectionalFrames runFrames, DirectionalFrames inspectFrames, DirectionalFrames hangFrames, DirectionalFrames placeFrames)
        {
            var list = new System.Collections.Generic.List<Outfit>(outfits)
            {
                new Outfit
                {
                    whileFlag = flag,
                    idle = idleFrames ?? new DirectionalFrames(), walk = walkFrames ?? new DirectionalFrames(),
                    run = runFrames ?? new DirectionalFrames(), inspect = inspectFrames ?? new DirectionalFrames(),
                    hang = hangFrames ?? new DirectionalFrames(), place = placeFrames ?? new DirectionalFrames(),
                },
            };
            outfits = list.ToArray();
        }

        /// <summary>
        /// 確認用：flag の「立っている間」の服を、GameFlags に関係なく着る（true）／着ない（false）。null で flag に従う。すぐ着がえる。
        /// </summary>
        public void ForceOutfitWhile(string flag, bool? value)
        {
            if (string.IsNullOrEmpty(flag))
                return;
            if (value.HasValue)
                forcedWhile[flag] = value.Value;
            else
                forcedWhile.Remove(flag);
            if (outfits.Length == 0)
                return;
            SaveBase();
            Dress();
        }

        /// <summary>
        /// 今のフラグで服を選び直す（GameFlags.Changed を通らずにフラグが変わった時用。セーブの読み込みなど）。
        /// Start より前に呼ばれても、ふだんの絵を先に覚えてから選ぶ。服が無ければ何もしない。
        /// </summary>
        public void Redress()
        {
            if (outfits.Length == 0)
                return;
            SaveBase();
            Dress();
        }

        readonly System.Collections.Generic.Dictionary<string, bool> forcedWhile = new System.Collections.Generic.Dictionary<string, bool>();
        DirectionalFrames baseIdle, baseWalk, baseRun, baseInspect, baseHang, basePlace;
        bool baseSaved;

        void Start()
        {
            if (outfits.Length == 0)
                return;
            SaveBase();
            Dress();
            BlueNight.Core.GameFlags.Changed += OnFlag;
        }

        void SaveBase()
        {
            if (baseSaved)
                return;
            baseIdle = idle; baseWalk = walk; baseRun = run; baseInspect = inspect; baseHang = hang; basePlace = place;
            baseSaved = true;
        }

        void OnDestroy() => BlueNight.Core.GameFlags.Changed -= OnFlag;

        void OnFlag(string flag) => Dress();

        bool WhileOn(string flag) =>
            forcedWhile.TryGetValue(flag, out bool forced) ? forced : BlueNight.Core.GameFlags.Has(flag);

        /// <summary>
        /// flag の立っている「間」の服があれば、それを着る（空の絵はふだんの絵で埋める）。
        /// 無ければ、まだ flag の立っていない最初の「まで」の服。どれも当てはまらなければ、ふだんの絵。
        /// </summary>
        void Dress()
        {
            foreach (var outfit in outfits)
            {
                if (!string.IsNullOrEmpty(outfit.whileFlag) && WhileOn(outfit.whileFlag))
                {
                    idle = OrBase(outfit.idle, baseIdle); walk = OrBase(outfit.walk, baseWalk);
                    run = RunOrWalkFaster(outfit.run, outfit.walk, baseRun); inspect = OrBase(outfit.inspect, baseInspect);
                    hang = OrBase(outfit.hang, baseHang); place = OrBase(outfit.place, basePlace);
                    return;
                }
            }
            hang = baseHang; place = basePlace;
            foreach (var outfit in outfits)
            {
                if (!string.IsNullOrEmpty(outfit.untilFlag) && !BlueNight.Core.GameFlags.Has(outfit.untilFlag))
                {
                    idle = outfit.idle; walk = outfit.walk; run = outfit.run; inspect = outfit.inspect;
                    return;
                }
            }
            idle = baseIdle; walk = baseWalk; run = baseRun; inspect = baseInspect;
        }

        /// <summary>向きごとに、服の絵が空ならふだんの絵を使う。</summary>
        static DirectionalFrames OrBase(DirectionalFrames outfit, DirectionalFrames ordinary)
        {
            if (ordinary == null)
                return outfit ?? new DirectionalFrames();
            if (outfit == null)
                return ordinary;
            return new DirectionalFrames
            {
                down = Pick(outfit.down, ordinary.down),
                up = Pick(outfit.up, ordinary.up),
                right = Pick(outfit.right, ordinary.right),
                left = Pick(outfit.left, ordinary.left),
            };
        }

        static Sprite[] Pick(Sprite[] outfit, Sprite[] ordinary) => outfit != null && outfit.Length > 0 ? outfit : ordinary;

        /// <summary>
        /// 服の小走り：服に小走りの絵があればそれ。無くても服に歩く絵があれば、小走りを空にする（＝服の歩く絵を速く再生する）。
        /// ふだんの小走りの絵に替えると、服の絵だけに描いた物（傘の柄など）が走る間だけ消えるため。どちらも無い向きは、ふだんの小走り。
        /// </summary>
        static DirectionalFrames RunOrWalkFaster(DirectionalFrames outfitRun, DirectionalFrames outfitWalk, DirectionalFrames ordinaryRun)
        {
            Sprite[] One(Sprite[] run, Sprite[] walk, Sprite[] ordinary) =>
                run != null && run.Length > 0 ? run : walk != null && walk.Length > 0 ? Array.Empty<Sprite>() : ordinary ?? Array.Empty<Sprite>();
            outfitRun = outfitRun ?? new DirectionalFrames();
            outfitWalk = outfitWalk ?? new DirectionalFrames();
            ordinaryRun = ordinaryRun ?? new DirectionalFrames();
            return new DirectionalFrames
            {
                down = One(outfitRun.down, outfitWalk.down, ordinaryRun.down),
                up = One(outfitRun.up, outfitWalk.up, ordinaryRun.up),
                right = One(outfitRun.right, outfitWalk.right, ordinaryRun.right),
                left = One(outfitRun.left, outfitWalk.left, ordinaryRun.left),
            };
        }

        /// <summary>調べる・ランタンを掛ける・置くの動きを 1 回だけ再生する。歩き出すと止まる。</summary>
        public void PlayAction(Action kind)
        {
            if (FramesOf(kind)?.For(controller != null ? controller.Facing : Facing.Down).Length > 0)
            {
                action = kind;
                actionTime = 0f;
            }
        }

        DirectionalFrames FramesOf(Action kind)
        {
            switch (kind)
            {
                case Action.Inspect: return inspect;
                case Action.Hang: return hang;
                case Action.Place: return place;
                case Action.Grip: return grip;
                default: return null;
            }
        }

        void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            if (controller == null)
                controller = GetComponentInParent<PlayerController>();
        }

        void LateUpdate()
        {
            if (controller == null)
                return;

            bool moving = controller.IsMoving;
            bool running = moving && controller.IsRunning;
            Facing facing = controller.Facing;

            if (action != Action.None)
            {
                if (moving)
                {
                    action = Action.None;
                }
                else
                {
                    Sprite[] actionFrames = FramesOf(action).For(facing);
                    actionTime += Time.deltaTime;
                    int frame = (int)(actionTime * actionFps);
                    if (frame < actionFrames.Length)
                    {
                        spriteRenderer.sprite = actionFrames[frame];
                        WalkFrame = -1;
                        return;
                    }
                    action = Action.None;
                    time = 0f;
                }
            }

            // 歩き出し・立ち止まり・走り出し・振り向きのときは 1 コマ目から再生する
            if (moving != wasMoving || running != wasRunning || facing != lastFacing)
                time = 0f;
            wasMoving = moving;
            wasRunning = running;
            lastFacing = facing;

            Sprite[] runFrames = run.For(facing);
            bool useRun = running && runFrames != null && runFrames.Length > 0;
            Sprite[] frames = useRun ? runFrames : (moving ? walk : idle).For(facing);
            if (frames == null || frames.Length == 0)
            {
                WalkFrame = -1;
                return;
            }

            float fps = useRun ? runFps : moving ? walkFps * (running ? runFpsScale : 1f) : idleFps;
            time += Time.deltaTime;
            int index = (int)(time * fps) % frames.Length;

            spriteRenderer.sprite = frames[index];
            WalkFrame = moving && !useRun ? index : -1;
        }
    }
}
