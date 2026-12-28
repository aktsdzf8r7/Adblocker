using System.Collections.Generic;
using System.Linq;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class AshClockTests
{
    private static readonly (float, float)[] Ash = { (0f, 222f), (8f, 222f), (26f, 172f) };
    private static float Level(AshClock c, float minute) => AshClock.Value(c.Curve(Ash), minute);

    [Fact]
    public void TheAshOnZankRisesFasterOnceTheThrottleIsReleased()
    {
        float[][] zank = { new[] { 0f, 177.6f }, new[] { 8f, 177.6f }, new[] { 26f, 200f } };
        var clock = new AshClock(8f, 26f, 6f);
        Assert.Equal(177.6f, clock.Level(zank, 5f), 3);
        Assert.Equal(188.8f, clock.Level(zank, 17f), 3);
        clock.Release(17f);
        Assert.Equal(188.8f, clock.Level(zank, 17f), 3);
        Assert.Equal(200f, clock.Level(zank, 18.6f), 3);
    }

    [Fact]
    public void LeftAloneItEndsFourMinutesAfterTheSupernova()
    {
        var c = new AshClock(8f, 26f, 6f);
        Assert.Equal(22f + 4f, c.Finished);
        Assert.Equal(222f, Level(c, 7.9f), 2);
        Assert.True(Level(c, 22f) > 182f);      // the deep chamber's door is still buried
        Assert.Equal(172f, Level(c, 26f), 2);
    }

    [Theory]
    [InlineData(2f)]
    [InlineData(8f)]
    [InlineData(13.5f)]
    [InlineData(18f)]
    public void ReleasedItIsDoneInTime(float minute)
    {
        var c = new AshClock(8f, 26f, 6f);
        var before = Level(c, minute);
        c.Release(minute);
        Assert.Equal(before, Level(c, minute), 2);      // no jump
        Assert.True(c.Finished <= minute + 3.01f && c.Finished < 22f);
        Assert.Equal(172f, Level(c, c.Finished), 1);
        Assert.Equal(26f, c.At(c.Finished), 2);
    }

    [Fact]
    public void ReleasedCurveNeverRises()
    {
        var c = new AshClock(8f, 26f, 6f);
        c.Release(11.3f);
        var levels = Enumerable.Range(0, 300).Select(i => Level(c, i * 0.1f)).ToList();
        for (var i = 1; i < levels.Count; i++) Assert.True(levels[i] <= levels[i - 1] + 0.001f);
        var times = c.Curve(Ash).Select(k => k.time).ToList();
        Assert.Equal(times.OrderBy(t => t), times);
    }

    [Fact]
    public void TheStreamStartsAtOnceWhenReleasedEarly()
    {
        var c = new AshClock(8f, 26f, 6f);
        (float, float)[] stream = { (0f, 0f), (8f, 0f), (8.5f, 1f), (25.5f, 1f), (26f, 0f) };
        c.Release(3f);
        Assert.Equal(0f, AshClock.Value(c.Curve(stream), 2.9f), 3);
        Assert.True(AshClock.Value(c.Curve(stream), 3.2f) > 0.99f);
        Assert.Equal(0f, AshClock.Value(c.Curve(stream), 7f), 3);
    }

    [Fact]
    public void ASecondReleaseChangesNothing()
    {
        var c = new AshClock(8f, 26f, 6f);
        c.Release(10f);
        var end = c.Finished;
        c.Release(12f);
        Assert.Equal(end, c.Finished);
    }
}

public class AgreementTests
{
    private static readonly int[] Zank = { 1, 0, 1, 1, 0, 0, 1, 0 }, Stumm = { 0, 0, 1, 0, 1, 0, 1, 1 };

    [Fact]
    public void OnlyTheDisagreementsSound()
    {
        var a = new Agreement(Zank, Stumm);
        Assert.False(a.Fits());
        foreach (var i in new[] { 0, 3, 4, 7 }) a.Toggle(i);
        Assert.True(a.Fits());
        a.Toggle(1);
        Assert.False(a.Fits());
        a.Toggle(1);
        Assert.True(a.Fits());
    }

    [Fact]
    public void NeitherSignAloneOpensIt()
    {
        foreach (var sign in new[] { Zank, Stumm })
        {
            var a = new Agreement(Zank, Stumm);
            for (var i = 0; i < 8; i++) if (sign[i] == 1) a.Toggle(i);
            Assert.False(a.Fits());
        }
    }
}

public class TargetTests
{
    [Fact]
    public void StonesHitTheSideFacingZankButNeverTheCity()
    {
        var rnd = new System.Random(4);
        V3 zank = new(1000, 0, 0), city = new(0.8f, 0.4f, 0.4f);
        for (var i = 0; i < 400; i++)
        {
            var d = MeteorTarget.Choose(zank, new[] { city }, 25f, 62f, () => (float)rnd.NextDouble());
            Assert.NotNull(d);
            Assert.True(V3.Angle(d.Value, zank) <= 62.1f);
            Assert.True(V3.Angle(d.Value, city) >= 25f);
        }
    }
}
