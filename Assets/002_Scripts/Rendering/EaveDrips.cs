using UnityEngine;

namespace BlueNight.Rendering
{
    /// <summary>
    /// 軒先のしずく（第 2 章の雨）。軒のふちに等間隔に 1 ドットの粒がぶら下がり、1 か所ずつ 2 ドットにふくらんで落ち、
    /// 軒下と道の境目あたりの地面で小さくはねる（写真：屋根のふちのしずくは等間隔に並び、1 つずつ育って落ちる）。
    /// 落ちるのは 1 軒につき一度に 1 つまで。次のしずくまでの間はばらつかせる。
    /// 絵は Tools/Art/ch2_rain.py の fx_rain_drip_0〜2（2x2）と fx_rain_splash_0〜2。
    /// 位置はワールドの 1 ドット（1/16）にそろえる。音は出さない。
    /// </summary>
    public class EaveDrips : MonoBehaviour
    {
        const int PixelsPerUnit = 16;
        const float SwellTime = 0.35f;                               // ふくらんでから落ちるまで
        const float FallTime = 0.4f;                                 // ふちから地面まで（だんだん速く）
        const float RegrowTime = 0.5f;                               // 落ちたあと、次の粒がぶら下がるまで
        static readonly float[] SplashFrameTime = { 0.05f, 0.05f, 0.06f };

        [SerializeField] int[] spotX = new int[0];                    // しずくの出る所（ワールドのドット x）
        [SerializeField] int edgeY;                                   // ふちのすぐ下の行（ワールドのドット y）
        [SerializeField] int landY;                                   // 落ちる所（地面。ワールドのドット y）
        [SerializeField] Sprite bead, swollen, drop;
        [SerializeField] Sprite[] splash = new Sprite[0];
        [SerializeField] Material material;
        [SerializeField] float minInterval = 0.6f, maxInterval = 1.6f; // 次のしずくまで（秒）
        [SerializeField] int dripOrder = 1;                           // 粒：建物・人物より手前
        [SerializeField] int splashOrder = -89;                       // はね：暗がり（-90）より手前、人物より奥

        SpriteRenderer[] beads;
        SpriteRenderer falling, splashRenderer;
        float wait, phaseTime, splashTime;
        int active = -1, phase, splashFrame = -1, splashX;          // phase：0 ふくらむ、1 落ちる
        float[] regrow;

        public void Configure(int[] dripX, int edge, int land, Sprite hanging, Sprite swell, Sprite falling, Sprite[] splashFrames,
            Material litMaterial)
        {
            spotX = dripX;
            edgeY = edge;
            landY = land;
            bead = hanging;
            swollen = swell;
            drop = falling;
            splash = splashFrames;
            material = litMaterial;
        }

        void Awake()
        {
            beads = new SpriteRenderer[spotX.Length];
            regrow = new float[spotX.Length];
            for (int i = 0; i < spotX.Length; i++)
            {
                beads[i] = MakeRenderer("Drip", dripOrder);
                beads[i].sprite = bead;
                Place(beads[i], spotX[i], edgeY - 1);
            }
            falling = MakeRenderer("Falling Drip", dripOrder);
            falling.enabled = false;
            splashRenderer = MakeRenderer("Drip Splash", splashOrder);
            splashRenderer.enabled = false;
            wait = Random.Range(0f, maxInterval);
        }

        SpriteRenderer MakeRenderer(string name, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var r = go.AddComponent<SpriteRenderer>();
            if (material != null)
                r.sharedMaterial = material;
            r.sortingOrder = order;
            return r;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            for (int i = 0; i < regrow.Length; i++)
            {
                if (regrow[i] <= 0f)
                    continue;
                regrow[i] -= dt;
                if (regrow[i] <= 0f)
                    beads[i].enabled = true;
            }

            if (active < 0)
            {
                wait -= dt;
                if (wait <= 0f && spotX.Length > 0)
                {
                    active = Random.Range(0, spotX.Length);
                    if (regrow[active] > 0f)
                        active = -1;                                 // まだ次の粒が育っていない所：また今度
                    else
                    {
                        phase = 0;
                        phaseTime = 0f;
                        beads[active].sprite = swollen;
                    }
                }
            }
            else
            {
                phaseTime += dt;
                if (phase == 0 && phaseTime >= SwellTime)
                {
                    phase = 1;
                    phaseTime = 0f;
                    beads[active].enabled = false;
                    beads[active].sprite = bead;
                    falling.sprite = drop;
                    falling.enabled = true;
                }
                if (phase == 1)
                {
                    float t = Mathf.Clamp01(phaseTime / FallTime);
                    int y = Mathf.RoundToInt(Mathf.Lerp(edgeY - 1, landY, t * t));   // だんだん速く
                    Place(falling, spotX[active], y);
                    if (t >= 1f)
                    {
                        falling.enabled = false;
                        regrow[active] = RegrowTime;
                        splashX = spotX[active];
                        splashFrame = 0;
                        splashTime = 0f;
                        active = -1;
                        wait = Random.Range(minInterval, maxInterval);
                    }
                }
            }

            if (splashFrame >= 0)
            {
                splashTime += dt;
                while (splashFrame < SplashFrameTime.Length && splashTime >= SplashFrameTime[splashFrame])
                {
                    splashTime -= SplashFrameTime[splashFrame];
                    splashFrame++;
                }
                if (splashFrame >= SplashFrameTime.Length || splashFrame >= splash.Length)
                {
                    splashFrame = -1;
                    splashRenderer.enabled = false;
                }
                else
                {
                    splashRenderer.sprite = splash[splashFrame];
                    // はねの絵は 6 ドット幅で、真ん中の点が左から 3 ドット目
                    PlaceCorner(splashRenderer, splashX - (int)splash[splashFrame].rect.width / 2, landY);
                    splashRenderer.enabled = true;
                }
            }
        }

        /// <summary>2x2 の粒の絵を、粒（左の列）の下の端がワールドのドット (x, y) に来るように置く。</summary>
        static void Place(SpriteRenderer r, int x, int y) => PlaceCorner(r, x, y);

        /// <summary>絵の左下の角を、ワールドのドット (x, y) の角に合わせる。</summary>
        static void PlaceCorner(SpriteRenderer r, int x, int y)
        {
            if (r.sprite == null)
                return;
            Vector2 pivot = r.sprite.pivot;
            r.transform.position = new Vector3((x + pivot.x) / PixelsPerUnit, (y + pivot.y) / PixelsPerUnit, 0f);
        }
    }
}
