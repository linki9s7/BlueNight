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
    /// やり直し（設計書 3.1。桜井氏 #116「リトライは迅速に」）：
    /// - 逃げられたとき・R を押したとき：**追いかけっこが始まる直前**に戻す。置いた光はそのまま、影は最初のマスへ、
    ///   ルリは影に気づかれる前にいた所へ（準備を全部やり直させない）。
    /// - R を長押し、または追いかけっこが始まる前の R：いちばん最初（光も消え、ランタンは手に、ルリは入口）に戻す。
    /// 逃げられたとき：止まる・ゆっくり・カメラが抜け道へ → 影が消える → 抜け道に印・ネムの一言 → 暗転して戻る。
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
        [SerializeField, Tooltip("追いかけっこを始めてからこの秒数捕まえられずにいたら、ネムがやり直しをすすめる")] float hintAfterSeconds = 60f;
        [SerializeField, Tooltip("ネムの一言を出すのは、逃げられた最初の何回か")] int escapeLinesTimes = 2;
        [SerializeField, Tooltip("R をこの秒数押し続けると、いちばん最初からやり直す")] float fullResetHold = 0.6f;
        [SerializeField, Tooltip("捕まえた瞬間に画面を止める秒数（ヒットストップ）")] float captureStop = 0.1f;
        [SerializeField, Tooltip("ルリが影からこれだけ離れている所を「気づかれる前の所」として覚える（気づく距離に足す）")] float safeMargin = 0.75f;

        public int EscapeCount { get; private set; }
        /// <summary>逃げられた回数＋追いかけっこが始まってからやり直した回数。</summary>
        public int Attempts { get; private set; }

        bool started;
        bool solved;
        bool chasing;
        Vector3 playerStart;
        Facing playerFacing;
        Vector3 safePosition;
        Facing safeFacing;
        float chaseSeconds;
        bool hintShown;
        bool pausedHere;
        bool resetDown;
        float resetHeld;

        // 追いかけっこが始まった瞬間の光
        bool[] chaseSwitches = new bool[0];
        LanternState chaseLantern = LanternState.Carried;
        Vector3 chaseLanternFoot;
        LanternHook chaseLanternHook;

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
                playerStart = safePosition = player.transform.position;
                playerFacing = safeFacing = player.Facing;
                UpdateCaptureLines();
            }
            if (!CanAct)
            {
                resetDown = false;
                return;
            }

            // 影に気づかれる前の所を覚えておく（やり直しでルリを戻す所）
            if (shadow.IsWaiting && Vector2.Distance(player.transform.position, shadow.transform.position) > shadow.NoticeDistance + safeMargin)
            {
                safePosition = player.transform.position;
                safeFacing = player.Facing;
            }

            if (UpdateResetButton())
                return;

            if (chasing)
                chaseSeconds += Time.deltaTime;
            if (!hintShown && chaseSeconds >= hintAfterSeconds && hintLines.Length > 0 && DialogueRunner.Instance != null)
            {
                hintShown = true;
                DialogueRunner.Instance.Play(hintLines);
            }
        }

        /// <summary>R：離したら「追いかけっこの直前」へ。押し続けたら「いちばん最初」へ。</summary>
        bool UpdateResetButton()
        {
            if (GameInput.ResetPressed)
            {
                resetDown = true;
                resetHeld = 0f;
            }
            if (!resetDown)
                return false;
            if (GameInput.ResetHeld)
            {
                resetHeld += Time.unscaledDeltaTime;
                if (resetHeld < fullResetHold)
                    return false;
                resetDown = false;
                return TryReset(full: true);
            }
            resetDown = false;
            return TryReset(full: false);
        }

        /// <summary>やり直し・ヒントを受けつけてよいか（捕まえたあと・演出中・会話中・見渡している間は受けつけない）。</summary>
        bool CanAct => !solved && !IsBusy && !DialogueRunner.IsBusy && !GamePause.IsPaused;

        /// <summary>
        /// やり直す。full でなければ追いかけっこの直前へ（まだ始まっていなければ、戻す所が無いので最初へ）。受けつけたら true。
        /// </summary>
        public bool TryReset(bool full = false)
        {
            if (!started || !CanAct)
                return false;
            if (chasing)
                CountAttempt();
            StartCoroutine(ManualReset(full || !chasing));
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

        void OnChaseStarted()
        {
            chasing = true;
            chaseSwitches = new bool[switches.Length];
            for (int i = 0; i < switches.Length; i++)
                chaseSwitches[i] = switches[i] != null && switches[i].IsOn;
            chaseLantern = lantern != null ? lantern.State : LanternState.Carried;
            chaseLanternFoot = lantern != null ? lantern.PlacedFoot : Vector3.zero;
            chaseLanternHook = lantern != null ? lantern.Hook : null;
        }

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

        IEnumerator ManualReset(bool full)
        {
            IsBusy = true;
            player.InputEnabled = false;
            SoundEffects.Play("menu_close");
            yield return FadeAndRestore(full);
            IsBusy = false;
            player.InputEnabled = true;
        }

        IEnumerator EscapeScene(Cell cell)
        {
            IsBusy = true;
            player.InputEnabled = false;
            bool talk = EscapeCount < escapeLinesTimes;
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

            // 3. 逃げた抜け道に印・ネムの一言（水たまりの道から逃げられたなら、その理由を言う）
            var marker = FindMarker(cell);
            if (marker != null)
                marker.ShowEscaped(6f);
            var lines = byReflection && reflectionEscapeLines.Length > 0 ? reflectionEscapeLines : escapeLines;
            if (!skipped && talk && lines.Length > 0 && DialogueRunner.Instance != null && !DialogueRunner.IsBusy)
            {
                bool closed = false;
                DialogueRunner.Instance.Play(lines, () => closed = true);
                while (!closed)
                    yield return null;
                player.InputEnabled = false; // 会話が閉じると操作が戻るので、演出中は止め直す
            }

            // 4. 暗転して、追いかけっこの直前に戻る
            yield return FadeAndRestore(full: false);
            if (camera != null)
                camera.LookBack(0.2f);
            IsBusy = false;
            player.InputEnabled = true;
        }

        IEnumerator FadeAndRestore(bool full)
        {
            // 暗転している間は、影も止める（止めないと、止まったルリのとなりへ来て捕まったり、抜け道に着いたりする）
            pausedHere = true;
            GamePause.IsPaused = true;
            var fader = ScreenFader.Get();
            yield return fader.FadeOut(0.35f);
            Restore(full);
            yield return new WaitForSecondsRealtime(0.1f);
            // 戻した光が、待っている影のマスを照らしている：戻ったとたんにまた逃げ出すので、いちばん最初からにする
            var world = ShadowWorld.Instance;
            if (!full && world != null && world.Grid != null && !world.Grid.IsDark(shadow.StartCell))
            {
                Restore(full: true);
                yield return new WaitForSecondsRealtime(0.1f);
            }
            yield return fader.FadeIn(0.35f);
            GamePause.IsPaused = false;
            pausedHere = false;
        }

        void Restore(bool full)
        {
            if (full)
            {
                if (lantern != null && !lantern.IsCarried)
                    lantern.TakeBack();
                foreach (var light in switches)
                    if (light != null)
                        light.ResetToInitial();
            }
            else
            {
                RestoreChaseLights();
            }
            shadow.ResetTo(shadow.StartCell);
            chasing = false;

            Vector3 position = full ? playerStart : safePosition;
            player.transform.position = position;
            if (player.TryGetComponent<Rigidbody2D>(out var body))
            {
                body.position = position;
                body.velocity = Vector2.zero;
            }
            player.Face(full ? playerFacing : safeFacing);
            if (full)
            {
                safePosition = playerStart;
                safeFacing = playerFacing;
            }
            foreach (var nemu in FindObjectsOfType<NemuFollower>())
                nemu.SnapToTarget();          // ネムもルリのそばへ（飛んで戻ってくると、戻ったことが分かりにくい）
            var camera = CameraFollow2D.Instance;
            if (camera != null)
            {
                camera.LookBack(-1f);
                camera.SnapToTarget();
            }

            chaseSeconds = 0f;
            hintShown = false;
        }

        /// <summary>光を、追いかけっこが始まった瞬間の状態に戻す（追いかけている間に動かした分を戻す）。</summary>
        void RestoreChaseLights()
        {
            for (int i = 0; i < switches.Length && i < chaseSwitches.Length; i++)
                if (switches[i] != null)
                    switches[i].Set(chaseSwitches[i]);
            if (lantern == null)
                return;
            if (!lantern.IsCarried)
                lantern.TakeBack();
            if (chaseLantern == LanternState.Placed)
                lantern.PlaceAt(chaseLanternFoot);
            else if (chaseLantern == LanternState.Hung && chaseLanternHook != null)
                lantern.HangOn(chaseLanternHook);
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
