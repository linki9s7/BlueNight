using System;
using BlueNight.Core;
using BlueNight.Dialogue;
using BlueNight.LightShadow;
using BlueNight.Logic;
using BlueNight.Rendering;
using UnityEngine;

namespace BlueNight.Shadows
{
    /// <summary>
    /// 持ち主から逃げ出した影。暗いマスだけを通ってルリから逃げる。
    /// 追いつめて触れると捕まえられ、持ち主の「言えなかった言葉」を話す。
    /// 返却フラグが立つと、持ち主のもとへ帰っていく。
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    public class RunawayShadow : MonoBehaviour
    {
        enum State { Waiting, Fleeing, AtExit, ExitEscaping, Speaking, Following, Returning, Escaping, Gone }

        [SerializeField] Transform player;
        [SerializeField] Transform owner;
        [SerializeField, Tooltip("移動の速さ（マス/秒）。ルリの小走りより速くして、輪の路地では逃げ切れるようにする")] float speed = 6.5f;
        [SerializeField, Tooltip("逃げ方を考えるときに想定するルリの速さ（マス/秒）")] float assumedPlayerSpeed = 6f;
        [SerializeField] float touchDistance = 1.05f;
        [SerializeField, Tooltip("その場でゆらゆらしているとき")] Sprite[] frames = Array.Empty<Sprite>();
        [SerializeField] float fps = 6f;
        [Header("動き（任意）")]
        [SerializeField] Sprite[] moveDown = Array.Empty<Sprite>();
        [SerializeField] Sprite[] moveUp = Array.Empty<Sprite>();
        [SerializeField] Sprite[] moveLeft = Array.Empty<Sprite>();
        [SerializeField] Sprite[] moveRight = Array.Empty<Sprite>();
        [SerializeField] float moveFps = 10f;
        [SerializeField, Tooltip("ルリが近づいたとき、びくっとする")] Sprite[] surprised = Array.Empty<Sprite>();
        [SerializeField] float surpriseDistance = 2.5f;
        [SerializeField] float surpriseCooldown = 5f;
        [SerializeField, Tooltip("捕まったとき、じたばたして光る")] Sprite[] caught = Array.Empty<Sprite>();
        [SerializeField] Sprite[] captureEffect = Array.Empty<Sprite>();
        [SerializeField] Sprite[] returnEffect = Array.Empty<Sprite>();
        [SerializeField] Material effectMaterial;
        [SerializeField] DialogueLine[] captureLines = Array.Empty<DialogueLine>();
        [SerializeField] string capturedFlag = "shadow_captured";
        [SerializeField] string returnedFlag = "shadow_returned";
        [SerializeField, Tooltip("触れると捕まらずに逃げていく（第 1 章の路地その 1：塀を越えて奥の路地へ）")] bool escapeOnTouch;
        [Header("第 2 章")]
        [SerializeField, Tooltip("開いた抜け道（E）を目指す（ShadowGrid.ChaseStep）。第 1 章の影は false のまま")] bool useExits;
        [SerializeField, Tooltip("ルリが近づくか、光が当たるまで、その場で待つ（作戦を立てる時間）")] bool waitUntilNoticed;
        [SerializeField] float noticeDistance = 4f;
        [SerializeField, Tooltip("向きが変わるマスで止まる秒数（海斗の影：投げる前の間）。0 で止まらない")] float cornerPause;
        [SerializeField, Tooltip("角で止まっている間のコマ（次に進む向きごと。止まる時間をかけて 1 回だけ進める）。空なら待機のコマのまま")]
        Sprite[] cornerDown = Array.Empty<Sprite>();
        [SerializeField] Sprite[] cornerUp = Array.Empty<Sprite>();
        [SerializeField] Sprite[] cornerLeft = Array.Empty<Sprite>();
        [SerializeField] Sprite[] cornerRight = Array.Empty<Sprite>();
        [SerializeField, Tooltip("気づく距離より、この分だけ手前でルリのほうを向く（気づく一歩手前の合図）")] float alertMargin = 2f;
        [SerializeField, Tooltip("追いつめられた合図を出す、ルリとの距離")] float corneredDistance = 6f;

        SpriteRenderer spriteRenderer;
        ShadowWorld world;
        State state = State.Fleeing;
        Cell current;
        Cell startCell;
        Cell lastStep;
        float pauseTimer;
        Vector2 cornerDirection;
        Action exitFinished;
        bool alert;
        bool cornered;
        bool corneredFired;
        float corneredShiver;
        Cell target;
        float animTime;
        Vector3 followVelocity;
        Vector3 lastPosition;
        Vector2 moveDirection = Vector2.down;
        Sprite[] oneShot;
        float oneShotTime;
        float surpriseTimer;

        /// <summary>ルリが近づいて、びくっとしたとき（音を鳴らすのに使う）。</summary>
        public event Action Surprised;
        /// <summary>捕まったとき。</summary>
        public event Action Captured;
        /// <summary>触れたのに逃げられたとき（escapeOnTouch）。</summary>
        public event Action Escaped;
        /// <summary>開いた抜け道に着いたとき（第 2 章）。影はそこで止まり、ChasePuzzle が EscapeThroughExit を呼ぶ。</summary>
        public event Action<Cell> ReachedExit;
        /// <summary>待っている影が、気づく一歩手前でルリのほうを向いた（true）／向くのをやめた（false）。</summary>
        public event Action<bool> AlertChanged;
        /// <summary>待っていた影が気づいて、追いかけっこが始まったとき。</summary>
        public event Action Noticed;
        /// <summary>もう逃げ場が無くなったとき（追いかけっこ 1 回につき 1 度）。</summary>
        public event Action Cornered;

        /// <summary>触れると捕まらずに逃げていく影にする。逃げたら capturedFlag を立てる。</summary>
        public void SetEscapeOnTouch(bool escape) => escapeOnTouch = escape;

        public bool IsFleeing => state == State.Fleeing;
        public bool IsSpeaking => state == State.Speaking;
        public bool IsGone => state == State.Gone || state == State.Returning;
        public bool IsWaiting => state == State.Waiting;
        public bool IsCornered => cornered;
        public float NoticeDistance => noticeDistance;

        /// <summary>捕まえたときのセリフを替える（少ない回数で捕まえたら、ネムが褒める）。</summary>
        public void SetCaptureLines(DialogueLine[] lines) => captureLines = lines;
        public Cell StartCell => startCell;

        /// <summary>第 2 章の影にする（抜け道を目指す・待つ・角で止まる）。</summary>
        public void ConfigureChapter2(bool exits, bool wait, float notice, float pauseAtCorners)
        {
            useExits = exits;
            waitUntilNoticed = wait;
            noticeDistance = notice;
            cornerPause = pauseAtCorners;
        }

        /// <summary>角で止まっている間のコマ（海斗の影：投げる前の間）。渡さなければ今までどおり。</summary>
        public void ConfigureCornerFrames(Sprite[] down, Sprite[] up, Sprite[] left, Sprite[] right)
        {
            cornerDown = down;
            cornerUp = up;
            cornerLeft = left;
            cornerRight = right;
        }

        static readonly Vector3 FootOffset = new Vector3(0f, -0.45f, 0f); // マスの中心 → 足元

        public void Configure(Transform playerTransform, Transform ownerTransform, Sprite[] animationFrames,
            DialogueLine[] linesOnCapture, string flagOnCapture, string flagOnReturn)
        {
            player = playerTransform;
            owner = ownerTransform;
            frames = animationFrames;
            captureLines = linesOnCapture;
            capturedFlag = flagOnCapture;
            returnedFlag = flagOnReturn;
        }

        /// <summary>動きと演出のコマ（無くても動く：その場合は frames だけで再生する）。</summary>
        public void ConfigureAnimations(Sprite[] down, Sprite[] up, Sprite[] left, Sprite[] right,
            Sprite[] surprisedFrames, Sprite[] caughtFrames, Sprite[] captureFx, Sprite[] returnFx, Material fxMaterial)
        {
            moveDown = down;
            moveUp = up;
            moveLeft = left;
            moveRight = right;
            surprised = surprisedFrames;
            caught = caughtFrames;
            captureEffect = captureFx;
            returnEffect = returnFx;
            effectMaterial = fxMaterial;
        }

        void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            lastPosition = transform.position;
        }

        void Start()
        {
            world = ShadowWorld.Instance;
            current = world.WorldToCell(transform.position);
            startCell = current;
            target = current;
            transform.position = world.CellToWorld(current) + FootOffset;
            if (waitUntilNoticed)
                state = State.Waiting;
            GameFlags.Changed += OnFlagChanged;
        }

        void OnDestroy()
        {
            GameFlags.Changed -= OnFlagChanged;
        }

        void Update()
        {
            Animate();
            if (GamePause.IsPaused)
                return;
            switch (state)
            {
                case State.Waiting: UpdateWaiting(); break;
                case State.ExitEscaping: UpdateExitEscaping(); break;
                case State.Fleeing: UpdateFleeing(); break;
                case State.Following: UpdateFollowing(); break;
                case State.Returning: UpdateReturning(); break;
                case State.Escaping: UpdateEscaping(); break;
            }
        }

        void Animate()
        {
            Vector3 delta = transform.position - lastPosition;
            lastPosition = transform.position;
            bool moving = delta.sqrMagnitude > 0.000001f;
            if (moving)
                moveDirection = delta;

            // 気づく一歩手前：ルリのほうを向く（向きの絵の 1 コマ目）
            if (state == State.Waiting && alert && player != null && oneShot == null)
            {
                moveDirection = player.position - transform.position;
                var facing = MoveFrames();
                if (facing != null && facing.Length > 0)
                {
                    spriteRenderer.sprite = facing[0];
                    return;
                }
            }

            // びくっ・じたばた（1 回だけ）
            if (oneShot != null)
            {
                oneShotTime += Time.deltaTime;
                int frame = (int)(oneShotTime * 10f);
                if (frame < oneShot.Length)
                {
                    spriteRenderer.sprite = oneShot[frame];
                    return;
                }
                oneShot = null;
            }

            // 角で止まっている間（投げる前の間）：次に進む向きの専用のコマを、止まる時間をかけて 1 回だけ進める
            if (state == State.Fleeing && pauseTimer > 0f && cornerPause > 0f)
            {
                var corner = CornerFrames(cornerDirection);
                if (corner != null && corner.Length > 0)
                {
                    int frame = Mathf.Clamp((int)((1f - pauseTimer / cornerPause) * corner.Length), 0, corner.Length - 1);
                    spriteRenderer.sprite = corner[frame];
                    moveDirection = cornerDirection;
                    return;
                }
            }

            Sprite[] set = moving ? MoveFrames() : frames;
            if (set == null || set.Length == 0)
                set = frames;
            if (set.Length == 0)
                return;
            animTime += Time.deltaTime;
            spriteRenderer.sprite = set[(int)(animTime * (moving ? moveFps : fps)) % set.Length];
        }

        Sprite[] MoveFrames()
        {
            if (Mathf.Abs(moveDirection.x) > Mathf.Abs(moveDirection.y))
                return moveDirection.x < 0f ? moveLeft : moveRight;
            return moveDirection.y > 0f ? moveUp : moveDown;
        }

        Sprite[] CornerFrames(Vector2 direction)
        {
            if (Mathf.Abs(direction.x) > Mathf.Abs(direction.y))
                return direction.x < 0f ? cornerLeft : cornerRight;
            return direction.y > 0f ? cornerUp : cornerDown;
        }

        void PlayOnce(Sprite[] shot)
        {
            if (shot == null || shot.Length == 0)
                return;
            oneShot = shot;
            oneShotTime = 0f;
        }

        // ------------------------------------------------------------------ 逃げる

        void UpdateWaiting()
        {
            if (DialogueRunner.IsBusy || player == null || !world.IsReady)
                return;
            // ルリが近づくか、光が当たったら気づいて、追いかけっこが始まる
            float distance = Vector2.Distance(transform.position, player.position);
            bool nowAlert = distance <= noticeDistance + alertMargin;
            if (nowAlert != alert)
            {
                alert = nowAlert;
                AlertChanged?.Invoke(alert);
            }
            if (distance > noticeDistance && world.Grid.IsDark(current))
                return;
            alert = false;
            Noticed?.Invoke();
            state = State.Fleeing;
            PlayOnce(surprised);
            surpriseTimer = surpriseCooldown;
            Surprised?.Invoke();
            target = current;
        }

        void UpdateFleeing()
        {
            if (DialogueRunner.IsBusy || player == null || !world.IsReady)
                return;

            if (pauseTimer > 0f)
            {
                pauseTimer -= Time.deltaTime; // 角で一度止まる（投げる前の間）。止まっていても、触れたら捕まる
            }
            else
            {
                Vector3 goal = world.CellToWorld(target) + FootOffset;
                transform.position = Vector3.MoveTowards(transform.position, goal, speed * Time.deltaTime);
                if ((transform.position - goal).sqrMagnitude < 0.0001f)
                    ArriveAtCell();
                if (state != State.Fleeing)
                    return;
            }

            float distance = Vector2.Distance(transform.position, player.position);
            UpdateCornered(distance);
            surpriseTimer -= Time.deltaTime;
            if (distance <= surpriseDistance && surpriseTimer <= 0f)
            {
                PlayOnce(surprised);
                surpriseTimer = surpriseCooldown;
                Surprised?.Invoke();
            }

            if (distance <= touchDistance)
                Capture();
        }

        /// <summary>
        /// 追いつめられた：抜け道を目指す影が、もうどこへも動けず（次の 1 歩が今のマス）、ルリが近い。
        /// 合図は 1 回の追いかけっこにつき 1 度。追いつめられている間は、ときどきびくっと震える。
        /// </summary>
        void UpdateCornered(float distance)
        {
            bool stuck = useExits && pauseTimer <= 0f && target == current && world.Grid.IsDark(current);
            cornered = stuck && distance <= corneredDistance;
            if (!cornered)
                return;
            if (!corneredFired)
            {
                corneredFired = true;
                corneredShiver = 0f;
                Cornered?.Invoke();
            }
            corneredShiver -= Time.deltaTime;
            if (corneredShiver <= 0f && oneShot == null)
            {
                PlayOnce(surprised);
                corneredShiver = 0.7f;
            }
        }

        void ArriveAtCell()
        {
            current = target;
            if (useExits && world.Grid.HasEscaped(current))
            {
                state = State.AtExit;
                ReachedExit?.Invoke(current);
                return;
            }
            target = ChooseNext();
            var step = target - current;
            if (step != default(Cell))
            {
                if (cornerPause > 0f && lastStep != default(Cell) && step != lastStep)
                {
                    pauseTimer = cornerPause;
                    cornerDirection = world.CellToWorld(target) - world.CellToWorld(current); // 次に進む向き
                }
                lastStep = step;
            }
            // 向きの絵が無いときだけ、左右を反転して向きを見せる（影には陰影が無いので反転してよい）
            if (target.X != current.X && moveLeft.Length == 0)
                spriteRenderer.flipX = target.X < current.X;
        }

        Cell ChooseNext()
        {
            var grid = world.Grid;
            if (!grid.IsDark(current))
                return grid.StepTowardNearestDark(current); // 光に照らされたら、いちばん近い暗がりへ

            var playerDistances = grid.WalkDistancesFrom(world.WorldToCell(player.position));
            return useExits
                ? grid.ChaseStep(current, playerDistances, speed / assumedPlayerSpeed)
                : grid.FleeStep(current, playerDistances, speed / assumedPlayerSpeed);
        }

        // ------------------------------------------------------------------ 捕まる・ついてくる・帰る

        void Capture()
        {
            if (escapeOnTouch)
            {
                Escape();
                return;
            }
            state = State.Speaking;
            transform.position = player.position + new Vector3(0.9f, 0f, 0f);
            lastPosition = transform.position;
            PlayOnce(caught);
            Captured?.Invoke();
            OneShotEffect.Spawn(captureEffect, transform.position + new Vector3(0f, 1f, 0f), 12f, effectMaterial);
            if (DialogueRunner.Instance != null)
                DialogueRunner.Instance.Play(captureLines, AfterCapture);
            else
                AfterCapture();
        }

        void AfterCapture()
        {
            state = State.Following;
            // エリアを移っても持ち主のところまでついてこられるよう、エリアの子から外す
            transform.SetParent(null, true);
            GameFlags.Set(capturedFlag);
        }

        Vector3 escapeDirection = Vector3.up;

        /// <summary>
        /// 触れたのに逃げられる：びくっとして、近くの低い塀を越えて消え、そのあとで会話（「惜しい！」）
        /// （低い塀の上は暗いので、影は越えられる。高い壁は越えられない）。
        /// 会話を先にすると、逃げる前に逃げた理由を聞くことになる（ユーザーの指摘）。
        /// </summary>
        void Escape()
        {
            state = State.Escaping;
            escapeTime = 0f;
            PlayOnce(surprised);
            Escaped?.Invoke();
            owner = null;
            escapeDirection = Vector3.up;
            if (world != null && world.Map != null)
            {
                foreach (var d in new[] { new Cell(0, 1), new Cell(1, 0), new Cell(-1, 0), new Cell(0, -1),
                                          new Cell(1, 1), new Cell(-1, 1), new Cell(1, -1), new Cell(-1, -1) })
                {
                    if (GridMap.IsLowFence(world.Map.At(current + d)))
                    {
                        escapeDirection = new Vector3(d.X, d.Y, 0f).normalized;
                        break;
                    }
                }
            }
        }

        float escapeTime;
        const float EscapeStartle = 0.45f;   // びくっとしてから逃げ出すまで

        void UpdateEscaping()
        {
            escapeTime += Time.deltaTime;
            if (escapeTime < EscapeStartle)
                return;
            transform.position += escapeDirection * (2.8f * Time.deltaTime);
            var c = spriteRenderer.color;
            c.a = Mathf.MoveTowards(c.a, 0f, Time.deltaTime * 0.9f);
            spriteRenderer.color = c;
            if (c.a > 0f)
                return;
            state = State.Gone;
            spriteRenderer.enabled = false;
            if (DialogueRunner.Instance != null)
                DialogueRunner.Instance.Play(captureLines, AfterEscape);
            else
                AfterEscape();
        }

        void AfterEscape()
        {
            GameFlags.Set(capturedFlag);
            gameObject.SetActive(false);
        }

        // ------------------------------------------------------------------ 第 2 章：抜け道から逃げる・やり直し

        /// <summary>抜け道の外側へ消えていく（会話もフラグも無い）。消えたら finished。</summary>
        public void EscapeThroughExit(Action finished)
        {
            exitFinished = finished;
            state = State.ExitEscaping;
            escapeTime = 0f;
            PlayOnce(surprised);
            escapeDirection = Vector3.up;
            foreach (var d in Cell.Directions)
            {
                // 通れるとなりの反対側が、抜け道の外
                if (world.Grid.IsBlocked(current + d))
                    continue;
                escapeDirection = new Vector3(-d.X, -d.Y, 0f);
                break;
            }
        }

        void UpdateExitEscaping()
        {
            escapeTime += Time.deltaTime;
            if (escapeTime < EscapeStartle)
                return;
            transform.position += escapeDirection * (2.8f * Time.deltaTime);
            var c = spriteRenderer.color;
            c.a = Mathf.MoveTowards(c.a, 0f, Time.deltaTime * 0.9f);
            spriteRenderer.color = c;
            if (c.a > 0f)
                return;
            state = State.Gone;
            spriteRenderer.enabled = false;
            var done = exitFinished;
            exitFinished = null;
            done?.Invoke();
        }

        /// <summary>やり直し：見える・不透明・（待つ影なら）待つ状態で、cell に置き直す。</summary>
        public void ResetTo(Cell cell)
        {
            state = waitUntilNoticed ? State.Waiting : State.Fleeing;
            current = cell;
            target = cell;
            lastStep = default(Cell);
            pauseTimer = 0f;
            surpriseTimer = 0f;
            alert = false;
            cornered = false;
            corneredFired = false;
            oneShot = null;
            exitFinished = null;
            transform.position = world.CellToWorld(cell) + FootOffset;
            spriteRenderer.enabled = true;
            var c = spriteRenderer.color;
            c.a = 1f;
            spriteRenderer.color = c;
        }

        void UpdateFollowing()
        {
            if (player == null)
                return;
            // ルリの少し後ろを、ゆっくりついてくる。エリアを移ったら（遠く離れたら）すぐそばへ
            Vector3 goal = player.position + new Vector3(-0.9f, 0.1f, 0f);
            if ((goal - transform.position).sqrMagnitude > 36f)
            {
                transform.position = goal;
                followVelocity = Vector3.zero;
            }
            transform.position = Vector3.SmoothDamp(transform.position, goal, ref followVelocity, 0.4f);
        }

        void OnFlagChanged(string flag)
        {
            if (flag == returnedFlag && (state == State.Following || state == State.Speaking))
                state = State.Returning;
        }

        void UpdateReturning()
        {
            // 持ち主の足元へ帰る。持ち主がいない（逃げていく）ときは、塀を越えて上へ
            Vector3 goal = owner != null ? owner.position : transform.position + escapeDirection;
            transform.position = Vector3.MoveTowards(transform.position, goal, 2.5f * Time.deltaTime);

            var c = spriteRenderer.color;
            c.a = Mathf.MoveTowards(c.a, 0f, Time.deltaTime * 0.6f);
            spriteRenderer.color = c;

            if (c.a <= 0f)
            {
                if (owner != null)
                    OneShotEffect.Spawn(returnEffect, owner.position + new Vector3(0f, 1f, 0f), 8f, effectMaterial);
                state = State.Gone;
                gameObject.SetActive(false);
            }
        }
    }
}
