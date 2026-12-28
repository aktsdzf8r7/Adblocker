namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The lock of the heart chamber: it opens to the three tones with which the third sister answers every blow of the hammer, in
/// the order in which they leave the core. It listens to three tones, then it decides and begins anew.
/// </summary>
public class Answer
{
    public enum Said { Listening, No, Yes }

    private readonly int[] _song;
    private readonly int[] _heard;

    public Answer(int[] song) => (_song, _heard) = (song, new int[song.Length]);

    /// <summary>How many tones it has heard since it last decided.</summary>
    public int Heard { get; private set; }

    public Said Play(int tone)
    {
        _heard[Heard++] = tone;
        if (Heard < _song.Length) return Said.Listening;
        Heard = 0;
        for (var i = 0; i < _song.Length; i++)
            if (_heard[i] != _song[i]) return Said.No;
        return Said.Yes;
    }

    /// <summary>
    /// The heart beats once for every blow of the hammer, a little later: 0..1, `since` seconds after the blow.
    /// </summary>
    public static float Beat(float since) => since < 1.1f ? 0f : Gas.Smooth(1.1f, 1.25f, since) * (1f - Gas.Smooth(1.25f, 2.6f, since));

    /// <summary>
    /// Pull of a splinter's iron in m/s², `off` metres from its middle: strong enough to walk where the giant's own gravity is
    /// almost nothing, gone before one is far away.
    /// </summary>
    public static float Pull(float off, float radius, float strength) => strength * (1f - Gas.Smooth(radius * 0.72f, radius, off));
}
