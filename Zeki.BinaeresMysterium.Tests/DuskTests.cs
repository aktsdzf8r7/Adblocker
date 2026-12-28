using System;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class DuskTests
{
    [Fact]
    public void OneSunsetPerTurn()
    {
        var dusk = new Dusk();
        var n = 0;
        for (var t = 0f; t < 300f; t += 0.016f)       // five turns of a minute, starting at night
            if (dusk.Step((float)-Math.Cos(t / 60f * 2 * Math.PI) * 0.98f)) n++;
        Assert.Equal(5, n);
    }

    [Fact]
    public void ArrivingAtNightIsNoSunset()
    {
        var dusk = new Dusk();
        Assert.False(dusk.Step(-0.5f));
        Assert.False(dusk.Step(0.05f));     // hops over the horizon do not count
        Assert.False(dusk.Step(-0.05f));
    }

    [Fact]
    public void TheFlowerIsWidestAtSunsetAndShutAtNight()
    {
        Assert.Equal(1f, Dusk.Open(0f), 2);
        Assert.Equal(0f, Dusk.Open(-0.6f), 2);
        Assert.InRange(Dusk.Open(0.8f), 0.5f, 0.6f);
        for (var h = -1f; h < 1f; h += 0.01f) Assert.InRange(Math.Abs(Dusk.Open(h + 0.01f) - Dusk.Open(h)), 0f, 0.08f);
    }
}
