using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The arithmetic of the tornadoes, which stand on Schwermut's core and reach up to its clouds. They draw in whatever comes near, whirl it around for a moment and
/// throw it away. "Off" is the distance from the tornado's axis, "h" the height above the ground, both in metres.
/// tools/mysterium_sturm.py does the same sums for the preview.
/// </summary>
public static class Twister
{
    /// <summary>How long a throw takes, and how long afterwards no tornado touches the thrown one again.</summary>
    public const float ThrowTime = 0.8f, Rest = 7f;

    /// <summary>Radius of the funnel: narrow above the ground, where it kicks up a skirt of dust, hundreds of metres under the clouds.</summary>
    public static float Funnel(float h, float foot, float top, float tall) =>
        foot + (top - foot) * (float)Math.Pow(Math.Max(0f, h) / tall, 0.8) + foot * 0.45f * (float)Math.Exp(-Math.Max(0f, h) / 5f);

    /// <summary>How far the column bends to the side, in metres: not at all on the ground, slowly and widely higher up.</summary>
    public static (float x, float z) Sway(float h, float time, int which)
    {
        h = Math.Max(0f, h);
        var most = 42f * (1f - (float)Math.Exp(-h * h / (h + 60f) / 420f));
        var turn = h / (61f + 0.06f * h);
        return (most * (float)Math.Sin(turn - time * 0.55f + which), most * (float)Math.Cos(turn * 0.77f - time * 0.43f + which * 2f));
    }

    /// <summary>
    /// The foot roams over the core, the column above it follows by the same number of metres, not by the same angle: under
    /// the clouds it would otherwise sweep along faster than any ship. Share of the foot's direction at this height.
    /// </summary>
    public static float Follows(float h, float ground) => ground / (ground + Math.Max(0f, h));

    /// <summary>How far from the funnel it pulls: further where it is wider.</summary>
    public static float Reach(float reach, float funnel, float foot) => reach + 0.3f * (funnel - foot);

    /// <summary>
    /// Heights of the drawn rings: `t` 0..1 from `low` to `high`, close together at the camera's height. The column is
    /// seven kilometres tall and one stands right beside it.
    /// </summary>
    public static float Rung(float t, float low, float eye, float high)
    {
        eye = Math.Max(low, Math.Min(high, eye));
        double below = Math.Log(1 + (eye - low) / 14.0), above = Math.Log(1 + (high - eye) / 14.0), q = t * (below + above) - below;
        return eye + Math.Sign(q) * 14f * (float)(Math.Exp(Math.Abs(q)) - 1);
    }

    /// <summary>Fades out towards the upper end of the tornado.</summary>
    public static float Aloft(float h, float tall) => h < -25f ? 0f : 1f - Gas.Smooth(tall * 0.96f, tall, h);

    /// <summary>Strength of the pull, 0..1: strongest right at the funnel, nothing at `reach` metres from it, nothing in a calm middle.</summary>
    public static float Pull(float off, float funnel, float reach, float calm)
    {
        if (off < funnel) return calm > 0f ? 0f : 1f;
        return 1f - Gas.Smooth(0f, reach, off - funnel);
    }

    /// <summary>Whether the funnel has got hold of something. A tornado with a calm middle grips with its wall only.</summary>
    public static bool Grips(float off, float h, float funnel, float tall, float calm) =>
        h > -25f && h < tall * 0.97f && (calm > 0f ? off > funnel * calm && off < funnel + 4f : off < funnel + 1.5f);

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
