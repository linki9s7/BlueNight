using System.Collections;
using BlueNight.Audio;
using BlueNight.LightShadow;
using BlueNight.Logic;
using BlueNight.Rendering;
using UnityEngine;

namespace BlueNight.Puzzle
{
    /// <summary>
    /// 抜け道（E・e）の印。開いている（暗い）ときは水色にゆらめき、ふさがっている（明るい）ときは薄い灰色になる。
    /// ふさがった瞬間は、小さく光って音が鳴る（判定のある物は、変わったことが分かるように）。
    /// 影に逃げられたら、しばらくぼんやり光る（どこから逃げたかの手がかり）。
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    public class ExitMarker : MonoBehaviour
    {
        static readonly Color OpenColor = new Color(0.62f, 0.82f, 1f, 1f);     // 月明かりの水色（影の縁と同じ系統）
        static readonly Color ClosedColor = new Color(1f, 1f, 1f, 0.3f);

        [SerializeField] Sprite open;
        [SerializeField] Sprite closed;
        [SerializeField] Sprite escaped;
        [SerializeField] Vector2Int cell;
        [SerializeField, Tooltip("ふさがった瞬間に出す小さな光（任意）")] Sprite[] closedEffect = new Sprite[0];
        [SerializeField] Material effectMaterial;

        SpriteRenderer spriteRenderer;
        SpriteRenderer glow;
        ShadowWorld world;
        Coroutine glowing;
        bool started;
        bool isOpen = true;
        bool known;

        public Cell Cell => new Cell(cell.x, cell.y);
        public bool IsOpen => isOpen;

        public void Configure(Cell exitCell, Sprite openSprite, Sprite closedSprite, Sprite escapedSprite)
        {
            cell = new Vector2Int(exitCell.X, exitCell.Y);
            open = openSprite;
            closed = closedSprite;
            escaped = escapedSprite;
        }

        public void ConfigureClosedEffect(Sprite[] frames, Material material)
        {
            closedEffect = frames;
            effectMaterial = material;
        }

        void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            var child = new GameObject("Escaped Glow");
            child.transform.SetParent(transform, false);
            glow = child.AddComponent<SpriteRenderer>();
            glow.sprite = escaped;
            glow.sharedMaterial = spriteRenderer.sharedMaterial;
            glow.sortingOrder = spriteRenderer.sortingOrder + 1;
            glow.enabled = false;
        }

        // ShadowWorld.Instance はその OnEnable で決まる。物どうしの OnEnable の順番は決まっていないので、
        // つなぐのは全員の OnEnable が終わったあとの Start で（OnEnable で取ると、空のままになることがある）
        void Start()
        {
            started = true;
            Subscribe();
        }

        void OnEnable()
        {
            if (started)
                Subscribe();
        }

        void Subscribe()
        {
            world = ShadowWorld.Instance;
            if (world != null)
            {
                world.Recomputed -= Refresh;
                world.Recomputed += Refresh;
            }
            Refresh();
        }

        void OnDisable()
        {
            if (world != null)
                world.Recomputed -= Refresh;
        }

        void Refresh()
        {
            if (spriteRenderer == null || world == null || world.Grid == null || !world.IsReady)
                return;
            bool nowOpen = IsReachable();
            // ふさがった瞬間（やり直しの暗転中は鳴らさない）
            if (known && isOpen && !nowOpen && !ChasePuzzle.IsBusy)
            {
                OneShotEffect.Spawn(closedEffect, transform.position, 12f, effectMaterial);
                SoundEffects.Play("cursor");
            }
            known = true;
            isOpen = nowOpen;
            spriteRenderer.sprite = isOpen ? open : closed;
            if (!isOpen)
                spriteRenderer.color = ClosedColor;
        }

        /// <summary>
        /// 開いている＝抜け道そのものが暗く、となりに影が通れる暗いマスがある。
        /// 抜け道が暗くても、手前が全部照らされていれば影は入れないので、「ふさがっている」と見せる（見た目と判定を合わせる）。
        /// </summary>
        bool IsReachable()
        {
            var grid = world.Grid;
            if (!grid.IsDark(Cell))
                return false;
            foreach (var d in Cell.Directions)
                if (grid.IsDark(Cell + d))
                    return true;
            return false;
        }

        void Update()
        {
            if (!known || !isOpen)
                return;
            // 開いている：水色にゆらめく（ゆっくり、2 段階の明るさ。なめらかに変えるとドットの調子に合わない）
            float pulse = Mathf.Sin(Time.unscaledTime * 3f) > 0f ? 1f : 0.7f;
            spriteRenderer.color = new Color(OpenColor.r, OpenColor.g, OpenColor.b, pulse);
        }

        /// <summary>逃げた印：ぼんやり光らせて、seconds 秒かけて消す（やり直しのあとも残る）。</summary>
        public void ShowEscaped(float seconds)
        {
            if (glowing != null)
                StopCoroutine(glowing);
            glowing = StartCoroutine(Glow(seconds));
        }

        IEnumerator Glow(float seconds)
        {
            glow.enabled = true;
            for (float t = 0f; t < seconds; t += Time.unscaledDeltaTime)
            {
                float pulse = 0.75f + 0.25f * Mathf.Sin(t * 5f);
                glow.color = new Color(1f, 1f, 1f, pulse * (1f - t / seconds));
                yield return null;
            }
            glow.enabled = false;
            glowing = null;
        }
    }
}
