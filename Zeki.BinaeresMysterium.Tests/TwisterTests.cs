using System;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class TwisterTests
{
    // as in tools/mysterium_sturm.py: throw speeds of the small ones and of the great one
    private const float Core = 122f, Gravity = 13f, Tall = 6919f;

    [Fact]
    public void TheColumnReachesTheCloudsAndWidens()
    {
        Assert.Equal(1f, Twister.Aloft(6000f, Tall));
        Assert.Equal(0f, Twister.Aloft(Tall, Tall));
        for (var h = 40f; h < 6800f; h += 40f) Assert.True(Twister.Funnel(h + 40f, 11f, 340f, Tall) > Twister.Funnel(h, 11f, 340f, Tall));
        Assert.InRange(Twister.Funnel(150f, 11f, 340f, Tall), 18f, 40f);
        Assert.InRange(Twister.Funnel(3500f, 11f, 340f, Tall), 180f, 240f);
    }

    [Fact]
    public void ItBendsButNeverBreaks()
    {
        for (var which = 1; which < 6; which++)
        for (var t = 0f; t < 60f; t += 7f)
        for (var h = 0f; h < 6900f; h += 5f)
        {
            var (a, b) = (Twister.Sway(h, t, which), Twister.Sway(h + 5f, t, which));
            Assert.True(Math.Abs(a.x) <= 42f && Math.Abs(a.z) <= 42f);
            Assert.True(Math.Sqrt((a.x - b.x) * (a.x - b.x) + (a.z - b.z) * (a.z - b.z)) < 4f, $"{h}");
        }
        Assert.Equal(0f, Twister.Sway(0f, 5f, 1).x);
    }

    [Theory]
    [InlineData(0f)]
    [InlineData(150f)]
    [InlineData(6919f)]
    public void ItsRingsCoverTheWholeStretchCloselyAtTheCamera(float eye)
    {
        Assert.Equal(-9f, Twister.Rung(0f, -9f, eye, Tall), 0);
        Assert.Equal(Tall, Twister.Rung(1f, -9f, eye, Tall), 0);
        var nearest = 1e9f;
        for (var i = 0; i < 40; i++)
        {
            Assert.True(Twister.Rung((i + 1) / 40f, -9f, eye, Tall) > Twister.Rung(i / 40f, -9f, eye, Tall));
            nearest = Math.Min(nearest, Math.Abs(Twister.Rung(i / 40f, -9f, eye, Tall) - eye));
        }
        Assert.True(nearest < 8f);
    }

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
        Assert.True(Twister.Grips(150f, 4000f, 160f, Tall, 0f));     // at every height
        Assert.False(Twister.Grips(150f, 6800f, 160f, Tall, 0f));    // but not where it melts into the clouds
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
    [InlineData(76f, 140f)]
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
