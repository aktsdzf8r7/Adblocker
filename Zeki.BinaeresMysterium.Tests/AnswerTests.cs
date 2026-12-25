using System.Linq;
using Xunit;
using ZekiBinaeresMysterium.Logic;

public class AnswerTests
{
    private static readonly int[] Song = { 3, 1, 4 };       // as in tools/mysterium_build.py

    [Fact]
    public void OnlyTheRightOrderOpens()
    {
        var opens = from a in Enumerable.Range(0, 5) from b in Enumerable.Range(0, 5) from c in Enumerable.Range(0, 5)
                    let l = new Answer(Song)
                    where l.Play(a) == Answer.Said.Listening && l.Play(b) == Answer.Said.Listening && l.Play(c) == Answer.Said.Yes
                    select (a, b, c);
        Assert.Equal(new[] { (3, 1, 4) }, opens.ToArray());
    }

    [Fact]
    public void AfterAWrongAnswerItListensAnew()
    {
        var l = new Answer(Song);
        l.Play(3);
        Assert.Equal(1, l.Heard);
        l.Play(1);
        Assert.Equal(Answer.Said.No, l.Play(1));
        Assert.Equal(0, l.Heard);
        l.Play(3);
        l.Play(1);
        Assert.Equal(Answer.Said.Yes, l.Play(4));
    }

    [Fact]
    public void TheHeartBeatsOnceAfterTheBlow()
    {
        Assert.Equal(0f, Answer.Beat(0.5f));
        Assert.Equal(1f, Answer.Beat(1.25f), 2);
        Assert.Equal(0f, Answer.Beat(3f));
        Assert.Equal(0f, Answer.Beat(1e6f));
    }

    [Fact]
    public void TheIronPullsOnTheSplinterOnly()
    {
        Assert.Equal(6f, Answer.Pull(30f, 62f, 6f), 2);
        Assert.Equal(0f, Answer.Pull(62f, 62f, 6f));
    }
}
