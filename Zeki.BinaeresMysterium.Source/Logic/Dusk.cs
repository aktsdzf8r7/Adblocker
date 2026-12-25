namespace ZekiBinaeresMysterium.Logic;

/// <summary>Counts sunsets. `height` is the sine of the sun's height over the horizon.</summary>
public class Dusk
{
    private bool _day;

    /// <summary>True in the one moment in which the sun goes down after a real day.</summary>
    public bool Step(float height)
    {
        if (height > 0.15f) _day = true;
        if (height > -0.02f || !_day) return false;
        _day = false;
        return true;
    }

    /// <summary>How far the flower opens: shut at night, half open by day, wide open while the sun touches the horizon.</summary>
    public static float Open(float height)
    {
        var day = 0.55f * Gas.Smooth(-0.35f, 0.1f, height);
        var red = Gas.Smooth(-0.42f, -0.12f, height) * (1f - Gas.Smooth(0.12f, 0.45f, height));
        return day > red ? day : red;
    }
}
