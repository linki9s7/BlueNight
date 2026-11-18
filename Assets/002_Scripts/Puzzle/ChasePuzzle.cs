using System.Collections;
using BlueNight.Audio;
using BlueNight.Core;
using BlueNight.Dialogue;
using BlueNight.Interaction;
using BlueNight.LightShadow;
using BlueNight.Logic;
using BlueNight.Player;
using BlueNight.Rendering;
using BlueNight.Shadows;
using UnityEngine;

namespace BlueNight.Puzzle
{
    /// <summary>
    /// 第 2 章の追いかけっこ 1 つぶん。やり直しと「逃げられた」演出、手ごたえ（追いつめた・捕まえた）をまとめる。
    ///
    /// やり直し（設計書 3.1。ユーザーの決定）：逃げられたとき・R を押したときは、**全部いちばん最初に戻す**
    /// （ランタンはルリの手に、門灯は最初の状態に、影は最初のマスに、ルリは最初の場所に）。
    /// ただし、煩わしくならないように、**一度出したセリフはくり返さない**（逃げられたときの一言・ヒント）。
    /// 逃げられたとき：止まる・ゆっくり・カメラが抜け道へ → 影が消える → 抜け道に印・（初めてなら）ネムの一言 → 暗転して戻る。
    /// </summary>
    public class ChasePuzzle : MonoBehaviour
    {
        /// <summary>演出中。やり直し・見渡すを受けつけない。</summary>
        public static bool IsBusy { get; private set; }

        [SerializeField] RunawayShadow shadow;
        [SerializeField] PlayerController player;
        [SerializeField] Lantern lantern;
        [SerializeField] LightSwitch[] switches = new LightSwitch[0];
        [SerializeField] ExitMarker[] exits = new ExitMarker[0];
        [SerializeField] DialogueLine[] escapeLines = new DialogueLine[0];
        [SerializeField] DialogueLine[] hintLines = new DialogueLine[0];
        [SerializeField, Tooltip("水たまりの逆さの影で開いた抜け道から逃げられたときの一言（なぜ逃げられたかを伝える）")]
        DialogueLine[] reflectionEscapeLines = new DialogueLine[0];
        [SerializeField, Tooltip("捕まえたときのセリフ（やり直した回数が 1 回以上）")] DialogueLine[] captureLines = new DialogueLine[0];
        [SerializeField, Tooltip("一度も逃げられず・やり直さずに捕まえたときのセリフ（褒める）")] DialogueLine[] firstTryCaptureLines = new DialogueLine[0];
        [SerializeField, Tooltip("追いつめた瞬間に影の上に出す小さな光")] Sprite[] corneredEffect = new Sprite[0];
        [SerializeField] Material effectMaterial;
        [SerializeField, Tooltip("追いかけっこを始めてからこの秒数捕まえられずにいたら、ネムがやり直しをすすめる（1 度だけ）")] float hintAfterSeconds = 60f;
        [SerializeField, Tooltip("捕まえた瞬間に画面を止める秒数（ヒットストップ）")] float captureStop = 0.1f;

        public int EscapeCount { get; private set; }
        /// <summary>逃げられた回数＋追いかけっこが始まってからやり直した回数。</summary>
        public int Attempts { get; private set; }

        bool started;
        bool solved;
        bool chasing;
        Vector3 playerStart;
        Facing playerFacing;
        float chaseSeconds;
        bool pausedHere;
        // 一度出したセリフはくり返さない
        bool escapeLineShown;
        bool reflectionLineShown;
        bool hintShown;

        public void Configure(RunawayShadow chaseShadow, PlayerController ruri, Lantern ruriLantern, LightSwitch[] lights,
            ExitMarker[] exitMarkers, DialogueLine[] onEscape, DialogueLine[] hint)
        {
            shadow = chaseShadow;
            player = ruri;
            lantern = ruriLantern;
            switches = lights;
            exits = exitMarkers;
            escapeLines = onEscape;
            hintLines = hint;
        }

        /// <summary>手ごたえ：逃げた理由の一言、捕まえたときのセリフ（ふつう・一回で）、追いつめた瞬間の光。</summary>
        public void ConfigureFeel(DialogueLine[] onReflectionEscape, DialogueLine[] onCapture, DialogueLine[] onFirstTryCapture,
            Sprite[] corneredFrames, Material material)
        {
            reflectionEscapeLines = onReflectionEscape;
            captureLines = onCapture;
            firstTryCaptureLines = onFirstTryCapture;
            corneredEffect = corneredFrames;
            effectMaterial = material;
        }

        void OnEnable()
        {
            if (shadow == null)
                return;
            shadow.ReachedExit += OnReachedExit;
            shadow.Captured += OnCaptured;
            shadow.Noticed += OnChaseStarted;
            shadow.Cornered += OnCornered;
            shadow.AlertChanged += OnAlertChanged;
        }

        void OnDisable()
        {
            if (shadow != null)
            {
                shadow.ReachedExit -= OnReachedExit;
                shadow.Captured -= OnCaptured;
                shadow.Noticed -= OnChaseStarted;
                shadow.Cornered -= OnCornered;
                shadow.AlertChanged -= OnAlertChanged;
            }
            Time.timeScale = 1f;
            IsBusy = false;
            if (pausedHere)
                GamePause.IsPaused = false;
            pausedHere = false;
        }

        void Update()
        {
            if (!started)
            {
                started = true;
                playerStart = player.transform.position;
                playerFacing = player.Facing;
                UpdateCaptureLines();
            }
            if (!CanAct)
                return;

            if (GameInput.ResetPressed && TryReset())
                return;

            if (chasing)
                chaseSeconds += Time.deltaTime;
            if (!hintShown && chaseSeconds >= hintAfterSeconds && hintLines.Length > 0 && DialogueRunner.Instance != null)
            {
                hintShown = true;
                DialogueRunner.Instance.Play(hintLines);
            }
        }

        /// <summary>やり直し・ヒントを受けつけてよいか（捕まえたあと・演出中・会話中・見渡している間は受けつけない）。</summary>
        bool CanAct => !solved && !IsBusy && !DialogueRunner.IsBusy && !GamePause.IsPaused;

        /// <summary>やり直しボタン（R）：全部いちばん最初に戻す。受けつけたら true。</summary>
        public bool TryReset()
        {
            if (!started || !CanAct)
                return false;
            if (chasing)
                CountAttempt();
            StartCoroutine(ManualReset());
            return true;
        }

        void CountAttempt()
        {
            Attempts++;
            UpdateCaptureLines();
        }

        void UpdateCaptureLines()
        {
            var lines = Attempts == 0 && firstTryCaptureLines.Length > 0 ? firstTryCaptureLines : captureLines;
            if (lines.Length > 0)
                shadow.SetCaptureLines(lines);
        }

        // ------------------------------------------------------------------ 追いかけっこの始まり・手ごたえ

        void OnChaseStarted() => chasing = true;

        // 気づく一歩手前：影がルリのほうを向く。小さな気配の音で知らせる
        void OnAlertChanged(bool alert)
        {
            if (alert && !IsBusy)
                SoundEffects.Play("shadow_presence", 0.7f);
        }

        // 「もう逃げ場はないだろ」の瞬間：影の上で小さく光り、音が鳴る（影は自分でびくっと震える）
        void OnCornered()
        {
            OneShotEffect.Spawn(corneredEffect, shadow.transform.position + new Vector3(0f, 1.6f, 0f), 12f, effectMaterial);
            SoundEffects.Play("decide");
        }

        // 捕まえた瞬間：ほんの一瞬止めて、白く光らせる（影の絵・音・ネムのセリフは影の側で出る）
        void OnCaptured()
        {
            solved = true;
            chasing = false;
            StartCoroutine(CaptureImpact());
        }

        IEnumerator CaptureImpact()
        {
            ScreenFlash.Play(0.45f, 0.22f);
            Time.timeScale = 0f;
            yield return new WaitForSecondsRealtime(captureStop);
            Time.timeScale = 1f;
        }

        // ------------------------------------------------------------------ 逃げられた・やり直し

        void OnReachedExit(Cell cell)
        {
            if (!IsBusy)
                StartCoroutine(EscapeScene(cell));
        }

        IEnumerator ManualReset()
        {
            IsBusy = true;
            player.InputEnabled = false;
            SoundEffects.Play("menu_close");
            yield return FadeAndRestore();
            IsBusy = false;
            player.InputEnabled = true;
        }

        IEnumerator EscapeScene(Cell cell)
        {
            IsBusy = true;
            player.InputEnabled = false;
            bool quick = EscapeCount > 0;
            EscapeCount++;
            CountAttempt();

            var world = ShadowWorld.Instance;
            var camera = CameraFollow2D.Instance;
            // 水たまりの逆さの影で開いた抜け道だったか（暗転で光が変わる前に見ておく）
            bool byReflection = world != null && world.Grid != null && world.Grid.IsReflection(cell);
            if (camera != null && world != null)
                camera.LookAt(world.CellToWorld(cell), 0.35f);

            // 1. 止まる・少しゆっくり（決定ボタンで飛ばせる）
            bool skipped = false;
            Time.timeScale = 0.35f;
            float end = quick ? 0.3f : 0.6f;
            for (float t = 0f; t < end && !skipped; t += Time.unscaledDeltaTime)
            {
                yield return null;
                skipped = GameInput.ConfirmPressed;
            }
            Time.timeScale = 1f;

            // 2. 影が抜け道を越えて消えていく
            if (!skipped)
            {
                bool gone = false;
                SoundEffects.Play("shadow_escape");
                shadow.EscapeThroughExit(() => gone = true);
                while (!gone && !skipped)
                {
                    yield return null;
                    skipped = GameInput.ConfirmPressed;
                }
            }

            // 3. 逃げた抜け道に印・ネムの一言。同じ一言はくり返さない（やり直すたびに同じセリフを聞かせない）。
            //    水たまりの道から逃げられたなら、その理由を言う（これも 1 度だけ）
            var marker = FindMarker(cell);
            if (marker != null)
                marker.ShowEscaped(6f);
            bool reflection = byReflection && reflectionEscapeLines.Length > 0;
            var lines = reflection ? reflectionEscapeLines : escapeLines;
            bool alreadySaid = reflection ? reflectionLineShown : escapeLineShown;
            if (!skipped && !alreadySaid && lines.Length > 0 && DialogueRunner.Instance != null && !DialogueRunner.IsBusy)
            {
                if (reflection) reflectionLineShown = true;
                else escapeLineShown = true;
                bool closed = false;
                DialogueRunner.Instance.Play(lines, () => closed = true);
                while (!closed)
                    yield return null;
                player.InputEnabled = false; // 会話が閉じると操作が戻るので、演出中は止め直す
            }

            // 4. 暗転して、いちばん最初に戻る
            yield return FadeAndRestore();
            if (camera != null)
                camera.LookBack(0.2f);
            IsBusy = false;
            player.InputEnabled = true;
        }

        IEnumerator FadeAndRestore()
        {
            // 暗転している間は、影も止める（止めないと、止まったルリのとなりへ来て捕まったり、抜け道に着いたりする）
            pausedHere = true;
            GamePause.IsPaused = true;
            var fader = ScreenFader.Get();
            yield return fader.FadeOut(0.35f);
            Restore();
            yield return new WaitForSecondsRealtime(0.1f);
            yield return fader.FadeIn(0.35f);
            GamePause.IsPaused = false;
            pausedHere = false;
        }

        /// <summary>全部いちばん最初に戻す：ランタンは手に、門灯は最初の状態に、影は最初のマスに、ルリは最初の場所に。</summary>
        void Restore()
        {
            if (lantern != null && !lantern.IsCarried)
                lantern.TakeBack();
            foreach (var light in switches)
                if (light != null)
                    light.ResetToInitial();
            shadow.ResetTo(shadow.StartCell);
            chasing = false;

            player.transform.position = playerStart;
            if (player.TryGetComponent<Rigidbody2D>(out var body))
            {
                body.position = playerStart;
                body.velocity = Vector2.zero;
            }
            player.Face(playerFacing);
            foreach (var nemu in FindObjectsOfType<NemuFollower>())
                nemu.SnapToTarget();          // ネムもルリのそばへ（飛んで戻ってくると、戻ったことが分かりにくい）
            var camera = CameraFollow2D.Instance;
            if (camera != null)
            {
                camera.LookBack(-1f);
                camera.SnapToTarget();
            }

            chaseSeconds = 0f;
        }

        ExitMarker FindMarker(Cell cell)
        {
            foreach (var marker in exits)
                if (marker != null && marker.Cell == cell)
                    return marker;
            return null;
        }
    }
}
