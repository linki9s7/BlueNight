using UnityEngine;

namespace BlueNight.Player
{
    /// <summary>
    /// 傘をさしたルリの置き方（第 2 章）。向きごとに「足元のまん中から右へ何ドット・上へ何ドット」と、ルリの SortingGroup の中の並びの番号。
    /// 絵の置き方の元は Tools/Art/ruri_umbrella.py の LAYOUT（と FILM_ALPHA）。ここはその写し。どちらかを変えたら、もう片方も同じに直すこと。
    /// 4 つの向きは左右で同じ形ではない（左は右の鏡写しではない）ので、向きごとに書く。
    /// 使う所：シーンを作る処理（動かせるルリの傘とネムのふたの位置）、UmbrellaPreview（動かない見本 8 体）、Umbrella の初めの値。
    /// 傘をさしている間のランタンの位置は、Lantern がここの Lantern を読んで決める（正面・背中・左は、手の位置を 1 ドットに丸めた値と同じ。右だけ前へ 2 ドット）。
    /// </summary>
    public static class UmbrellaLayout
    {
        /// <summary>1 つの向きの置き方。</summary>
        public readonly struct Pose
        {
            /// <summary>傘の膜とふちの絵の下のまん中。</summary>
            public readonly Vector2Int Canopy;
            /// <summary>ランタンの絵の下のまん中（手の位置を 1 ドットに丸めた所）。</summary>
            public readonly Vector2Int Lantern;
            /// <summary>ふたに止まったネムの絵の下のまん中。</summary>
            public readonly Vector2Int Nemu;
            public readonly int LanternOrder, NemuOrder;

            public Pose(Vector2Int canopy, Vector2Int lantern, Vector2Int nemu, int lanternOrder, int nemuOrder)
            {
                Canopy = canopy;
                Lantern = lantern;
                Nemu = nemu;
                LanternOrder = lanternOrder;
                NemuOrder = nemuOrder;
            }

            /// <summary>ランタンの絵の下のまん中から、ネムの絵の下のまん中まで（ネム − ランタン）。</summary>
            public Vector2Int NemuLid => Nemu - Lantern;
        }

        // ---- ruri_umbrella.py の LAYOUT と同じ。背中だけ、ランタンとネムがルリより奥
        public static readonly Pose Down = new Pose(new Vector2Int(9, 25), new Vector2Int(7, 6), new Vector2Int(9, 13), 1, 2);
        public static readonly Pose Up = new Pose(new Vector2Int(-8, 25), new Vector2Int(-7, 6), new Vector2Int(-9, 13), -3, -2);
        // 右向きは傘の手（RC）が胸の前に出るので、ランタンとネムを前へ 2 ドット（ランタン 6→8、ネム 10→12）。
        // 動かせるルリのランタンも、傘をさしている間はここの Lantern を読む（Lantern.LateUpdate）
        public static readonly Pose Right = new Pose(new Vector2Int(8, 25), new Vector2Int(8, 6), new Vector2Int(12, 13), 1, 2);
        public static readonly Pose Left = new Pose(new Vector2Int(-7, 25), new Vector2Int(-6, 6), new Vector2Int(-10, 13), 1, 2);

        /// <summary>体と柄（背中の絵だけ）の位置＝足元そのもの。</summary>
        public static readonly Vector2Int Body = Vector2Int.zero;
        public static readonly Vector2Int Shaft = Vector2Int.zero;

        // 並びの番号（どの向きでも同じ物）。柄は体の奥、膜とふちは体の手前（ふちが膜の上）
        public const int BodyOrder = 0;
        public const int ShaftOrder = -1;
        public const int FilmOrder = 20;
        public const int FrameOrder = 21;

        /// <summary>膜の不透明度（ruri_umbrella.py の FILM_ALPHA。ユーザーが Unity で見て選んだ 30%）。</summary>
        public const float FilmAlpha = 0.3f;

        // 歩く絵（ruri_umb_walk_{向き}_{0..3}）のコマごとに、上半身と傘（膜・ふち・背中の柄）が上がるドット数。
        // ruri_umbrella.py の WALK_LIFT の写し（変える時は両方）。ふつうのルリの歩き（ruri.py の FRAMES）と同じで、どの向きも同じ。
        // ランタンとネムは、この値では動かさない。
        static readonly int[] WalkLiftDown = { 0, 1, 0, 1 };
        static readonly int[] WalkLiftUp = { 0, 1, 0, 1 };
        static readonly int[] WalkLiftRight = { 0, 1, 0, 1 };
        static readonly int[] WalkLiftLeft = { 0, 1, 0, 1 };

        /// <summary>歩く絵の frame コマ目で、傘を上げるドット数（範囲の外なら 0）。</summary>
        public static int WalkLift(Facing facing, int frame)
        {
            int[] lifts;
            switch (facing)
            {
                case Facing.Up: lifts = WalkLiftUp; break;
                case Facing.Left: lifts = WalkLiftLeft; break;
                case Facing.Right: lifts = WalkLiftRight; break;
                default: lifts = WalkLiftDown; break;
            }
            return frame >= 0 && frame < lifts.Length ? lifts[frame] : 0;
        }

        public static Pose For(Facing facing)
        {
            switch (facing)
            {
                case Facing.Up: return Up;
                case Facing.Left: return Left;
                case Facing.Right: return Right;
                default: return Down;
            }
        }
    }
}
