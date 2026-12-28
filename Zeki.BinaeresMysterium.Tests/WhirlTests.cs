using System;
using System.Linq;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class WhirlTests
{
    // as in tools/mysterium_sturm.py
    private const float Cloud = 7000f, Radius = 2700f, Eye = 330f, Wall = 620f, High = 560f, Bottom = 1500f, End = 121f, Core = 122f, Inner = 9100f, Outer = 12900f;

    private static float Height(float off) => Whirl.Height(off, Eye, Wall, Radius, High);

    [Fact]
    public void TheEyeIsDeepAndTheWallTowersOverIt()
    {
        Assert.InRange(Height(0f), 10f, 40f);
        Assert.InRange(Height(Wall), 450f, 700f);
        Assert.InRange(Height(Radius), 10f, 60f);
        for (var off = 0f; off < Radius; off += 5f)
        {
            Assert.True(Height(off) > 8f);                                      // never cuts into the clouds
            Assert.True(Math.Abs(Height(off + 5f) - Height(off)) < 16f);        // no steps
        }
    }

    [Fact]
    public void TheAirIsClearInTheEyeOnly()
    {
        Assert.Equal(1f, Whirl.Clear(0f));
        Assert.Equal(0f, Whirl.Clear(1f));
        float Shaft(float r) => Whirl.Shaft(r, Bottom, Cloud, 210f, 330f, 26f, End);
        Assert.InRange(Shaft(Bottom), 209f, 211f);
        Assert.InRange(Shaft(Cloud), 329f, 331f);
        Assert.InRange(Shaft(End), 25f, 27f);
        for (var r = End; r < Cloud; r += 10f) Assert.InRange(Shaft(r + 10f) - Shaft(r), 0f, 3f);      // without a step
    }

    [Fact]
    public void TheWindBlowsAroundTheEyeButNotInItNorOnTheCore()
    {
        Assert.Equal(0f, Whirl.WallWind(0.5f, 5000f, Bottom, Cloud));
        Assert.Equal(1f, Whirl.WallWind(1.5f, 5000f, Bottom, Cloud));
        Assert.Equal(0f, Whirl.WallWind(3.1f, 5000f, Bottom, Cloud));
        Assert.Equal(0f, Whirl.WallWind(1.5f, 900f, Bottom, Cloud));
        Assert.Equal(0f, Whirl.WallWind(1.5f, 8000f, Bottom, Cloud));
    }

    /// <summary>Falls through the eye without doing anything, as StormWind pushes; gravity as New Horizons' "linear" one.</summary>
    [Theory]
    [InlineData(0f)]
    [InlineData(250f)]
    public void WhoeverLetsTheEyeCarryThemArrivesSlowly(float speed)
    {
        float r = Cloud + 400f, time = 0f;
        const float dt = 0.02f;
        while (r > Core && time < 600f)
        {
            var sinking = Whirl.Sinking(r, Bottom, End, Cloud, 75f);
            speed += (13f * 122f / r - Whirl.EyePush(r, Bottom, sinking, speed, 13f)) * dt;
            r -= speed * dt;
            time += dt;
        }
        Assert.InRange(time, 60f, 200f);
        Assert.InRange(speed, 2f, 14f);         // sets one down softly
    }

    [Fact]
    public void TheEyeLetsOneFlyUpAgain()
    {
        // someone climbing from the core at 20 m/s is hardly held back
        for (var r = 125f; r < 600f; r += 5f) Assert.InRange(Whirl.EyePush(r, Bottom, Whirl.Sinking(r, Bottom, End, Cloud, 75f), -20f, 13f), -3f, 0f);
    }

    [Fact]
    public void TheGiantThrowsItsShadowOnTheRing()
    {
        Assert.Equal(1f, Whirl.RingLight(5000f, 0f, Cloud));
        Assert.Equal(1f, Whirl.RingLight(-5000f, 9000f, Cloud));
        Assert.Equal(0.05f, Whirl.RingLight(-9000f, 1000f, Cloud), 3);
    }

    [Fact]
    public void TheLumpsLieWhereTheyAlwaysLie()
    {
        Assert.Equal(Whirl.Hash(61, -44, 3), Whirl.Hash(61, -44, 3));
        var all = (from x in Enumerable.Range(-50, 100) from y in Enumerable.Range(-50, 100) select Whirl.Hash(x, y, 4)).ToList();
        Assert.All(all, h => Assert.InRange(h, 0f, 1f));
        Assert.InRange(all.Average(), 0.48f, 0.52f);
        Assert.True(all.Distinct().Count() > 9900);
        var steps = new[] { 0.2f, 0f, 0.9f, 0.5f };
        Assert.Equal(0f, Whirl.Density(Inner - 1f, Inner, Outer, steps));
        Assert.Equal(0f, Whirl.Density(Outer, Inner, Outer, steps));
        Assert.Equal(0.2f, Whirl.Density(Inner + 1f, Inner, Outer, steps));
        Assert.Equal(0.5f, Whirl.Density(Outer - 1f, Inner, Outer, steps));
    }
}
