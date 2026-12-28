using System;
using System.Linq;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class CraterTests
{
    private const float R = 5f;

    /// <summary>Rock as a plane with these slopes, plus extra height at single places.</summary>
    private static float[] Rock(float middle, float a = 0f, float b = 0f, params (int, float)[] extra)
    {
        var h = new float[CraterBed.Around + 1];
        h[0] = middle;
        for (var i = 0; i < CraterBed.Around; i++) h[i + 1] = middle + R * (a * CraterBed.Cos(i) + b * CraterBed.Sin(i));
        foreach (var (i, more) in extra) h[i] += more;
        return h;
    }

    [Fact]
    public void ItSinksWithTheAshAndStaysOnTheRock()
    {
        var bed = new CraterBed(Rock(195f), R);
        Assert.True(bed.Holds);
        Assert.Equal(222f, bed.Height(222f), 3);
        Assert.Equal(200f, bed.Height(200f), 3);
        Assert.Equal(195f, bed.Height(180f), 3);
    }

    [Fact]
    public void ItsRimNeverRisesAboveAshAndRock()
    {
        var bed = new CraterBed(Rock(195f, 0.3f, -0.4f), R);
        Assert.True(bed.Holds);
        for (var ash = 205f; ash > 185f; ash -= 0.1f)
            for (var i = 0; i < CraterBed.Around; i++)
            {
                var slope = R * (0.3f * CraterBed.Cos(i) - 0.4f * CraterBed.Sin(i));
                var rim = bed.Height(ash) + bed.Tilt(ash) * slope;
                Assert.True(rim <= Math.Max(ash, 195f + slope) + 0.01f, $"{rim} at {ash}");
            }
        Assert.Equal(0f, bed.Tilt(222f));
        Assert.Equal(1f, bed.Tilt(190f));
    }

    [Fact]
    public void SteepJaggedOrUnknownRockDoesNotHoldIt()
    {
        foreach (var h in new[] { Rock(195f, 1.2f), Rock(195f, 0f, 0f, (2, 5f)), Rock(195f, 0f, 0f, (0, float.NaN)) })
        {
            var bed = new CraterBed(h, R);
            Assert.False(bed.Holds);
            Assert.Equal(180f, bed.Height(180f), 3);      // goes down with the ash, below the rock
            Assert.Equal(0f, bed.Tilt(180f));
        }
    }

    [Theory]
    [InlineData(222f)]
    [InlineData(197f)]
    [InlineData(171f)]
    public void AStoneReachesTheAshAtAnyLevel(float ash)
    {
        // the steering of MeteorAim.FixedUpdate: 130 m/s, 60 steps a second
        var goal = new V3(0.6f, 0.8f, 0f) * ash;
        var pos = new V3(840f, 40f, 0f);
        var dir = new V3(0f, 0f, 0f);
        var falling = false;
        for (var i = 0; i < 40 * 60; i++)
        {
            var way = goal + pos * -1f;
            falling |= way.Length < MeteorTarget.Near;
            if (!falling) dir = way.Normalized;
            pos += dir * (130f / 60f);
            if (pos.Length <= ash) return;
        }
        Assert.Fail("It hangs in the air.");
    }
}
