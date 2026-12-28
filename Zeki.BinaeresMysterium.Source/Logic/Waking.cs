namespace ZekiBinaeresMysterium.Logic;

/// <summary>A sleeping ship: its plates only wake it in their order, from the stern to the bridge.</summary>
public class Waking
{
    public enum Said { NotYet, Already, Next, Awake }

    private readonly int _plates;

    public Waking(int plates) => _plates = plates;

    /// <summary>How many parts of the ship are awake.</summary>
    public int Stage { get; private set; }

    public bool Awake => Stage >= _plates;

    public Said Step(int plate)
    {
        if (plate < Stage) return Said.Already;
        if (plate > Stage) return Said.NotYet;
        Stage++;
        return Awake ? Said.Awake : Said.Next;
    }

    /// <summary>
    /// How bright a lamp shines, 0..1. woken: seconds since its part of the ship was switched on (negative: it still sleeps),
    /// blow: seconds since the last blow of the hammer. Old lamps flicker before they burn; those of a ship that is awake
    /// brighten a little with every blow.
    /// </summary>
    public static float Shine(float woken, float blow, float asleep, bool awake)
    {
        if (woken < 0f) return asleep;
        if (woken < 1.6f)
        {
            var on = (int)(woken * 11f) * 7 % 5 < 2 + (int)(woken * 2.2f);
            return on ? asleep + (0.9f - asleep) * (woken / 1.6f) : asleep * 0.5f;
        }
        return awake ? 0.85f + 0.35f * Answer.Beat(blow) : 0.9f;
    }
}
