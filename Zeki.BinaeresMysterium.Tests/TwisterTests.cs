using System;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class TwisterTests
{
    // as in tools/mysterium_sturm.py: throw speeds of the small ones and of the great one
    private const float Core = 122f, Gravity = 13f;

    [Fact]
    public void ThePullGrowsTowardsTheFunnelAndEndsAtItsReach()
    {
        Assert.Equal(0f, Twister.Pull(6f + 42f, 6f, 42f, 0f));
        for (var off = 6f; off < 48f; off += 1f) Assert.True(Twister.Pull(off, 6f, 42f, 0f) >= Twister.Pull(off + 1f, 6f, 42f, 0f));
        Assert.Equal(1f, Twister.Pull(3f, 6f, 42f, 0f));
        Assert.Equal(0f, Twister.Pull(3f, 26f, 48f, 0.72f));        // the great one is calm inside
    }

    [Fact]
    public void ItGripsAtTheFunnelOnly()
    {
        Assert.True(Twister.Grips(5f, 2f, 6f, 240f, 0f));
        Assert.False(Twister.Grips(12f, 2f, 6f, 240f, 0f));
        Assert.False(Twister.Grips(5f, 200f, 6f, 240f, 0f));
        Assert.False(Twister.Grips(10f, 2f, 26f, 600f, 0.72f));     // Distel's camp
        Assert.True(Twister.Grips(24f, 2f, 26f, 600f, 0.72f));      // its wall
        Assert.False(Twister.Grips(40f, 2f, 26f, 600f, 0.72f));
    }

    [Fact]
    public void ItNeverLeavesItsGrounds()
    {
        for (var which = 1; which < 6; which++)
        for (var t = 0f; t < 1400f; t += 1f)
        {
            var (x, z) = Twister.Wander(t, 20f, 80f, which);
            Assert.True(Math.Sqrt(x * x + z * z) <= 20.01);
            var (x2, z2) = Twister.Wander(t + 1f, 20f, 80f, which);
            Assert.True(Math.Sqrt((x2 - x) * (x2 - x) + (z2 - z) * (z2 - z)) * 2.13 < 6f);      // metres per second: slower than one runs
        }
    }

    /// <summary>The flight after a throw, straight up and down, with New Horizons' "linear" gravity and the gas that catches.</summary>
    [Theory]
    [InlineData(58f, 80f)]
    [InlineData(68f, 120f)]
    [InlineData(85f, 200f)]
    public void ItThrowsFarButTheGasCatches(float thrown, float least)
    {
        float r = Core + 10f, up = thrown * Twister.ThrowUp, high = 0f, time = 0f;
        const float dt = 0.02f;
        while (r > Core && time < 300f)
        {
            var most = Twister.FallSpeed(r - Core);
            var push = -up > most ? Math.Min((-up - most) * 4f, 60f) : 0f;
            up += (push - Gravity * Core / r) * dt;
            r += up * dt;
            high = Math.Max(high, r - Core);
            time += dt;
        }
        Assert.True(high > least, $"{high} m");
        Assert.True(time < 60f, $"{time} s");
        Assert.InRange(-up, 5f, 15f);
    }
}
