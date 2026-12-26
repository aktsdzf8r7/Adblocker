using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The throttle's rule: where Zank and Stumm agree the plate stays silent, where they differ it sounds. Only when every
/// plate is set that way does the hammer release the ash; it never says how many are right.
/// </summary>
public class Agreement
{
    private readonly bool[] _want, _set;

    public Agreement(int[] zank, int[] stumm)
    {
        if (zank.Length != stumm.Length) throw new ArgumentException("Beide Zeichen brauchen gleich viele Stellen.");
        _want = new bool[zank.Length];
        _set = new bool[zank.Length];
        for (var i = 0; i < zank.Length; i++) _want[i] = zank[i] != stumm[i];
    }

    public int Length => _set.Length;
    public bool this[int plate] => _set[plate];

    /// <summary>Turns a plate over and says whether it sounds now.</summary>
    public bool Toggle(int plate) => _set[plate] = !_set[plate];

    /// <summary>The hammer falls: do all plates fit?</summary>
    public bool Fits()
    {
        for (var i = 0; i < _set.Length; i++)
            if (_set[i] != _want[i]) return false;
        return true;
    }
}
