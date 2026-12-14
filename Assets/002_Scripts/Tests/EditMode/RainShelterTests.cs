using BlueNight.Logic;
using NUnit.Framework;

namespace BlueNight.Tests
{
    /// <summary>第 2 章：傘の下に雨の線を入れない（RainShelter）。</summary>
    public class RainShelterTests
    {
        /// <summary>横 100〜121、足元 y = 40、前後 4 ドット、傘の高さ 57。</summary>
        static RainShelter Shelter() => new RainShelter { Left = 100, Right = 121, FootY = 40, Depth = 4, Top = 57 };

        [Test] public void 傘の真下に落ちる線はかくれる()   => Assert.IsTrue(Shelter().Covers(110, 40));
        [Test] public void 前後に4ドットまではかくれる()     { Assert.IsTrue(Shelter().Covers(110, 36)); Assert.IsTrue(Shelter().Covers(110, 44)); }
        [Test] public void 手前の地面に落ちる線は切らない() => Assert.IsFalse(Shelter().Covers(110, 35));
        [Test] public void 奥の地面に落ちる線は切らない()   => Assert.IsFalse(Shelter().Covers(110, 45));
        [Test] public void 横にはみ出た線は切らない()       { Assert.IsFalse(Shelter().Covers(99, 40)); Assert.IsFalse(Shelter().Covers(122, 40)); }
        [Test] public void 傘の高さから下をかくす()         => Assert.AreEqual(17, Shelter().HiddenBelowUp(40));   // Top − landY
        [Test] public void 傘より上に落ちる点ならかくさない() => Assert.AreEqual(0, Shelter().HiddenBelowUp(60));
    }
}
