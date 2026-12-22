using System;
using System.Linq;
using Xunit;
using ZekiExtraPlanets.Logic;

public class FieldTests
{
    private static void Near(V3 want, V3 got, float tol = 0.05f) => Assert.True((want - got).Length < tol, $"{want.X},{want.Y},{want.Z} != {got.X},{got.Y},{got.Z}");

    [Fact]
    public void RingPullsTowardsItsTubeFromEverySide()
    {
        var f = Fields.Make("torus", 8f, 120f, 40f);
        Near(new V3(-8, 0, 0), f.At(new V3(160, 0, 0)));   // outer side
        Near(new V3(8, 0, 0), f.At(new V3(80, 0, 0)));     // in the hole: outwards
        Near(new V3(0, -8, 0), f.At(new V3(0, 40, 120)));  // on top
        Near(new V3(0, 8, 0), f.At(new V3(0, -40, 120)));  // below
    }

    [Fact]
    public void RingDoesNotJumpOnItsAxis()
    {
        var f = Fields.Make("torus", 8f, 120f, 40f);
        Assert.True((f.At(new V3(0.5f, 0, 0)) - f.At(new V3(-0.5f, 0, 0))).Length < 0.1f);
        Assert.Equal(0f, f.At(new V3(0, 0, 0)).Length, 3);
    }

    [Theory]
    [InlineData(1, 0, 0)]
    [InlineData(0, -1, 0)]
    [InlineData(0, 0, 1)]
    public void CubePullsStraightOntoEachFace(int x, int y, int z)
    {
        var f = Fields.Make("wuerfel", 9f, 80f, 0f);
        var n = new V3(x, y, z);
        Near(n * -9f, f.At(n * 80f));
        // still straight half way to the edge
        var off = new V3(y != 0 || z != 0 ? 40 : 0, x != 0 ? 40 : 0, 0);
        Assert.True(V3.Angle(-n, f.At(n * 80f + off)) < 3f);
    }

    [Fact]
    public void CubeTurnsHalfwayOnAnEdge()
    {
        var f = Fields.Make("wuerfel", 9f, 80f, 0f);
        Assert.Equal(45f, V3.Angle(new V3(-1, 0, 0), f.At(new V3(74, 74, 0))), 1);
    }

    [Fact]
    public void ShellPullsInwardOutsideAndOutwardInside()
    {
        var f = Fields.Make("schale", 7f, 130f, 114f);
        Near(new V3(0, -7, 0), f.At(new V3(0, 130, 0)));
        Near(new V3(0, 7, 0), f.At(new V3(0, 114, 0)));
        Assert.True(f.At(new V3(0, 122, 0)).Length < 0.01f);   // floating in the holes
        Assert.True(f.At(new V3(0, 3, 0)).Length < 0.01f);     // and around the little sun
    }

    [Fact]
    public void EveryFieldFadesWithDistanceAndNeverExplodes()
    {
        foreach (var (shape, a, b) in new[] { ("torus", 120f, 40f), ("wuerfel", 80f, 0f), ("schale", 130f, 114f), ("kugel", 100f, 0f) })
        {
            var f = Fields.Make(shape, 8f, a, b);
            Assert.True(f.At(new V3(0, 600, 0)).Length < f.At(new V3(0, 300, 0)).Length);
            for (var i = 0; i < 2000; i++)
            {
                var r = new Random(i);
                var p = new V3((float)r.NextDouble() * 400 - 200, (float)r.NextDouble() * 400 - 200, (float)r.NextDouble() * 400 - 200);
                var g = f.At(p).Length;
                Assert.True(g <= 8.01f && !float.IsNaN(g), shape);
            }
        }
        Assert.False(float.IsNaN(Fields.Make("wuerfel", 8f, 80f, 0f).At(new V3(0, 0, 0)).Length));
        Assert.Throws<ArgumentException>(() => Fields.Make("herz", 1, 1, 1));
    }

    [Fact]
    public void HeartbeatDropsGravityAndGivesItBack()
    {
        Assert.Equal(1f, Pulse.Factor(5f, 40f, 12f, 0.1f));
        Assert.Equal(0.1f, Pulse.Factor(32f, 40f, 12f, 0.1f));
        Assert.Equal(1f, Pulse.Factor(40f, 40f, 12f, 0.1f), 3);
        Assert.Equal(23f, Pulse.UntilBeat(5f, 40f, 12f));
        Assert.Equal(0f, Pulse.UntilBeat(30f, 40f, 12f));
        // no jumps
        for (var t = 0f; t < 80f; t += 0.02f) Assert.True(Math.Abs(Pulse.Factor(t, 40f, 12f, 0.1f) - Pulse.Factor(t + 0.02f, 40f, 12f, 0.1f)) < 0.05f);
    }
}

public class MeteorTargetTests
{
    [Fact]
    public void NeverHitsTheVillageOrTheFarSide()
    {
        var rnd = new Random(1);
        var village = new V3(0.3f, 0.9f, 0.1f);
        for (var i = 0; i < 3000; i++)
        {
            var moon = new V3((float)rnd.NextDouble() - 0.5f, (float)rnd.NextDouble() - 0.5f, (float)rnd.NextDouble() - 0.5f);
            var d = MeteorTarget.Choose(moon, new[] { village }, 50f, 65f, () => (float)rnd.NextDouble());
            if (d == null) continue;
            Assert.True(V3.Angle(d.Value, village) >= 50f);
            Assert.True(V3.Angle(d.Value, moon) <= 65.1f);
            Assert.Equal(1f, d.Value.Length, 3);
        }
    }

    [Fact]
    public void StillFindsATargetRightAboveTheVillage()
    {
        var rnd = new Random(2);
        var village = new V3(0, 1, 0);
        var found = Enumerable.Range(0, 200).Count(_ => MeteorTarget.Choose(village, new[] { village }, 50f, 65f, () => (float)rnd.NextDouble()) != null);
        Assert.Equal(200, found);
    }

    [Fact]
    public void GivesUpWhenEverythingIsProtected() =>
        Assert.Null(MeteorTarget.Choose(new V3(0, 1, 0), new[] { new V3(0, 1, 0) }, 90f, 60f, () => 0.5f));
}

public class MelodyTests
{
    [Fact]
    public void OpensOnTheRightNotes()
    {
        var m = new Melody(0, 2, 1, 4, 3);
        Assert.False(m.Ring(0)); Assert.False(m.Ring(2)); Assert.False(m.Ring(1)); Assert.False(m.Ring(4));
        Assert.Equal(4, m.Progress);
        Assert.True(m.Ring(3));
        Assert.True(m.Complete);
        Assert.False(m.Ring(3));   // only once
    }

    [Fact]
    public void AWrongNoteStartsOverButMayBeANewBeginning()
    {
        var m = new Melody(0, 2, 1, 4, 3);
        m.Ring(0); m.Ring(2);
        m.Ring(4);
        Assert.Equal(0, m.Progress);
        m.Ring(0); m.Ring(2); m.Ring(0);
        Assert.Equal(1, m.Progress);
    }

    [Fact]
    public void RepeatedBeginningsAreNotLost()
    {
        var m = new Melody(0, 0, 1);
        m.Ring(0); m.Ring(0); m.Ring(0);
        Assert.Equal(2, m.Progress);
        Assert.True(m.Ring(1));
    }
}
