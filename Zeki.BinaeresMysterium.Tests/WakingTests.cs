using System.Linq;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class WakingTests
{
    [Fact]
    public void OnlyFromTheSternToTheBridge()
    {
        var ship = new Waking(3);
        Assert.Equal(Waking.Said.NotYet, ship.Step(2));
        Assert.Equal(Waking.Said.NotYet, ship.Step(1));
        Assert.Equal(0, ship.Stage);
        Assert.Equal(Waking.Said.Next, ship.Step(0));
        Assert.Equal(Waking.Said.Already, ship.Step(0));
        Assert.Equal(Waking.Said.NotYet, ship.Step(2));
        Assert.Equal(Waking.Said.Next, ship.Step(1));
        Assert.False(ship.Awake);
        Assert.Equal(Waking.Said.Awake, ship.Step(2));
        Assert.True(ship.Awake);
        Assert.All(new[] { 0, 1, 2 }, p => Assert.Equal(Waking.Said.Already, ship.Step(p)));
    }

    [Fact]
    public void AsleepItGlowsFaintlyAndDoesNotCareForTheHammer() =>
        Assert.All(Enumerable.Range(0, 60), k => Assert.Equal(0.22f, Waking.Shine(-1f, k * 0.1f, 0.22f, false)));

    [Fact]
    public void LampsFlickerThenBurn()
    {
        var start = Enumerable.Range(0, 160).Select(k => Waking.Shine(k * 0.01f, 9f, 0.22f, false)).ToArray();
        Assert.Contains(start, s => s < 0.22f);
        Assert.Contains(start, s => s > 0.6f);
        Assert.All(start, s => Assert.InRange(s, 0f, 1f));
        Assert.Equal(0.9f, Waking.Shine(2f, 1.25f, 0.22f, false), 3);
    }

    [Fact]
    public void AwakeItsLampsAnswerEveryBlow()
    {
        Assert.Equal(0.85f, Waking.Shine(30f, 0.5f, 0.22f, true), 3);
        Assert.True(Waking.Shine(30f, 1.25f, 0.22f, true) > 1.15f);
        Assert.Equal(0.85f, Waking.Shine(30f, 5f, 0.22f, true), 3);
    }
}
