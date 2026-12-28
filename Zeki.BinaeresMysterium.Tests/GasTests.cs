using System;
using System.Collections.Generic;
using System.Linq;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class GasTests
{
    // as in tools/mysterium_gas.py
    private const float Core = 176f, Cloud = 7000f, Fine = 38f, Coarse = 115f, SightCore = 210f, Sight = 105f, Box = 460f;
    private const float MistFirst = 15f, MistLast = 260f, MistCore = 125f, MistSight = 72f;
    private static readonly List<float> Radii = Gas.Shells(Core, Cloud, Fine, Coarse);

    /// <summary>Share of light that still comes through on the straight radial way from `from` to `to`, camera at `from`.</summary>
    private static double Through(float from, float to)
    {
        double left = 1;
        for (var i = 0; i < Radii.Count; i++)
        {
            if (Radii[i] <= Math.Min(from, to) || Radii[i] >= Math.Max(from, to)) continue;
            var spacing = i + 1 < Radii.Count ? Radii[i + 1] - Radii[i] : Radii[i] - Radii[i - 1];
            left *= 1 - Gas.ShellAlpha(spacing, Gas.Sight(Radii[i], Core, Cloud, SightCore, Sight), Radii[i] - from);
        }
        return left * ThroughMist(Math.Abs(to - from), from);
    }

    /// <summary>The fog around the camera alone: what one sees along a shell, where none of them lies in between.</summary>
    private static double ThroughMist(float distance, float r)
    {
        var radii = Gas.Mist(MistFirst, MistLast, 13);
        return radii.Select((x, i) => x < distance ? 1.0 - Gas.MistAlpha(x, i == 0 ? 0f : radii[i - 1], Gas.Sight(r, Core, Cloud, MistCore, MistSight)) : 1.0).Aggregate(1.0, (a, b) => a * b);
    }

    [Fact]
    public void ShellsFillTheGiantWithoutGaps()
    {
        Assert.Equal(Core, Radii[0]);
        Assert.InRange(Radii.Last(), Cloud - 200f, Cloud - 40f);
        for (var i = 1; i < Radii.Count; i++) Assert.InRange(Radii[i] - Radii[i - 1], Fine - 0.01f, Coarse + 0.01f);
        Assert.InRange(Radii.Count, 40, 90);
    }

    [Theory]
    [InlineData(1500f)]
    [InlineData(3333f)]
    [InlineData(6400f)]
    public void DeepInTheGasNothingIsSeenAfterAFewHundredMetres(float r)
    {
        Assert.True(Through(r, r - 300f) < 0.03);
        Assert.True(Through(r, r + 300f) < 0.03);
        Assert.True(Through(r, r - 25f) > 0.5);        // but not blind either
    }

    [Fact]
    public void TheCoreAppearsInTimeToLand()
    {
        Assert.True(Through(700f, 135f) < 0.02);       // still hidden
        Assert.InRange(Through(230f, 135f), 0.2, 0.7);     // 95 m above the ground: there it is, in the haze
        Assert.True(Through(135f, 600f) < 0.02);       // from the ground there is no sky
    }

    [Fact]
    public void TheFogIsJustAsThickSideways()
    {
        Assert.InRange(ThroughMist(300f, 3000f), 0.0, 0.05);
        Assert.InRange(ThroughMist(40f, 3000f), 0.45, 0.8);
        Assert.InRange(ThroughMist(45f, 125f), 0.6, 0.9);       // on the core one sees the next lamps
        Assert.Equal(1.0, ThroughMist(14f, 125f));              // and rooms are clear
        var radii = Gas.Mist(MistFirst, MistLast, 13);
        for (var i = 1; i < 13; i++) Assert.True(Gas.MistAlpha(radii[i], radii[i - 1], MistSight) < 0.62, "one layer must not look like a wall");
        Assert.Equal(MistLast, radii[12], 1);
    }

    [Fact]
    public void PassingAShellNeverFlickers()
    {
        for (var d = -200f; d < 200f; d += 1f)
            Assert.InRange(Math.Abs(Gas.ShellAlpha(Coarse, Sight, d) - Gas.ShellAlpha(Coarse, Sight, d + 1f)), 0f, 0.012f);
        Assert.Equal(0f, Gas.ShellAlpha(Coarse, Sight, 0f));
    }

    [Theory]
    [InlineData(0f, 0f)]
    [InlineData(5f, 6321f)]
    [InlineData(639.9f, -6555.5f)]
    [InlineData(-120345f, 4000f)]
    public void WispsStayAroundTheCamera(float x, float camera)
    {
        var w = Gas.Wrap(x, camera, Box);
        Assert.InRange(w - camera, -Box / 2f - 0.01f, Box / 2f + 0.01f);
        Assert.Equal(0.0, Math.IEEERemainder(w - x, Box), 1);
    }

    [Fact]
    public void WispsAreInvisibleWhereTheyJumpAndInsideRooms()
    {
        Assert.Equal(0f, Gas.WispFade(Box / 2f, Box));
        Assert.Equal(0f, Gas.WispFade(27f, Box));
        Assert.Equal(1f, Gas.WispFade(150f, Box), 2);
    }

    [Fact]
    public void TheRimFadesOutWithoutAnEdge()
    {
        Assert.Equal(1f, Gas.Rim(1f, 1.5f));
        Assert.Equal(0f, Gas.Rim(1.5f, 1.5f));
        for (var b = 1f; b < 1.5f; b += 0.01f) Assert.True(Gas.Rim(b + 0.01f, 1.5f) <= Gas.Rim(b, 1.5f));
        // from very far the plane radius is the radius itself, close up it is larger
        Assert.Equal(7000f, Gas.PlaneRadius(7000f, 5e6f), 0);
        Assert.True(Gas.PlaneRadius(7000f, 12000f) > 8000f);
    }

    [Fact]
    public void TheRimIsEquallyStrongOnBothSidesOfThePlanetsEdge()
    {
        Assert.Equal(Gas.Rim(1f, 1.5f), Gas.RimFront(1f));
        Assert.Equal(0f, Gas.RimFront(0.5f));
        Assert.Equal(20000f - 7040f, Gas.NearSide(0f, 7040f, 20000f), 1);        // straight ahead
        Assert.InRange(Gas.NearSide(7000f, 7040f, 20000f), 17900f, 18735f);      // along the edge
    }

    [Fact]
    public void NightReachesTheUpperGasOnly()
    {
        Assert.Equal(1f, Gas.UnderSun(300f, Cloud, -1f));
        Assert.Equal(1f, Gas.UnderSun(Cloud, Cloud, 1f), 2);
        Assert.InRange(Gas.UnderSun(Cloud, Cloud, -1f), 0.4f, 0.5f);
    }

    [Fact]
    public void KnocksTwiceThenRests()
    {
        Assert.Equal(1f, Gas.Knock(0f), 2);
        Assert.Equal(1f, Gas.Knock(0.45f), 2);
        Assert.True(Gas.Knock(0.4f) < 0.15f && Gas.Knock(2f) < 0.01f);
    }
}
