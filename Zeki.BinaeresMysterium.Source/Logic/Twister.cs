using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The arithmetic of the tornadoes on Schwermut's core. They draw in whatever comes near, whirl it around for a moment and
/// throw it away. "Off" is the distance from the tornado's axis, "h" the height above the ground, both in metres.
/// tools/mysterium_sturm.py does the same sums for the preview.
/// </summary>
public static class Twister
{
    /// <summary>How long a throw takes, and how long afterwards no tornado touches the thrown one again.</summary>
    public const float ThrowTime = 0.8f, Rest = 7f;

    /// <summary>Radius of the funnel: narrow above the ground, where it kicks up a skirt of dust, wide above.</summary>
    public static float Funnel(float h, float foot, float top, float tall) =>
        foot + (top - foot) * (float)Math.Pow(Math.Max(0f, h) / tall, 1.15) + foot * 0.45f * (float)Math.Exp(-Math.Max(0f, h) / 5f);

    /// <summary>Fades out towards the upper end of the tornado.</summary>
    public static float Aloft(float h, float tall) => h < -25f ? 0f : 1f - Gas.Smooth(tall * 0.55f, tall * 0.9f, h);

    /// <summary>Strength of the pull, 0..1: strongest right at the funnel, nothing at `reach` metres from it, nothing in a calm middle.</summary>
    public static float Pull(float off, float funnel, float reach, float calm)
    {
        if (off < funnel) return calm > 0f ? 0f : 1f;
        return 1f - Gas.Smooth(0f, reach, off - funnel);
    }

    /// <summary>Whether the funnel has got hold of something. A tornado with a calm middle grips with its wall only.</summary>
    public static bool Grips(float off, float h, float funnel, float tall, float calm) =>
        h > -25f && h < tall * 0.6f && (calm > 0f ? off > funnel * calm && off < funnel + 4f : off < funnel + 1.5f);

    /// <summary>Upward part of the throw's direction: steep, so that nobody is dragged over the ground.</summary>
    public const float ThrowUp = 0.80f;

    /// <summary>
    /// The thick gas over the core catches whoever was thrown: greatest speed at which one falls at this height. The way down
    /// ends at a speed one survives, from however far up one comes.
    /// </summary>
    public static float FallSpeed(float h) => 9f + 0.17f * Math.Max(0f, h);

    /// <summary>Where a tornado stands, in degrees from its home: it never leaves the circle `wander` around it.</summary>
    public static (float x, float z) Wander(float time, float wander, float period, int which)
    {
        double a = 2 * Math.PI * time / period + which * 1.7, b = 2 * Math.PI * time / (period * 2.618) + which * 0.9;
        return (wander * (float)(0.62 * Math.Sin(a) + 0.36 * Math.Sin(b)) * 0.72f, wander * (float)(0.62 * Math.Cos(a) + 0.36 * Math.Sin(b * 1.7 + 1)) * 0.72f);
    }
}
