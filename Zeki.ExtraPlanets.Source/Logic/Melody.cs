namespace ZekiExtraPlanets.Logic;

/// <summary>Listens to the bells of Klingstein: complete once the right notes were rung in a row.</summary>
public class Melody
{
    private readonly int[] _notes;
    public Melody(params int[] notes) => _notes = notes;

    public int Length => _notes.Length;
    public int this[int i] => _notes[i];

    /// <summary>How many notes are right so far.</summary>
    public int Progress { get; private set; }
    public bool Complete { get; private set; }

    /// <summary>Ring a bell. A wrong note starts over, but may itself be the beginning of a new try.</summary>
    public bool Ring(int note)
    {
        if (Complete) return false;
        Progress = Matching(note);
        Complete = Progress == _notes.Length;
        return Complete;
    }

    /// <summary>The longest beginning of the melody that the notes heard so far, plus this one, end with.</summary>
    private int Matching(int note)
    {
        for (var len = Progress + 1; len > 0; len--)
        {
            if (_notes[len - 1] != note) continue;
            var ok = true;
            for (var i = 0; ok && i < len - 1; i++) ok = _notes[i] == _notes[Progress - (len - 1) + i];
            if (ok) return len;
        }
        return 0;
    }
}
