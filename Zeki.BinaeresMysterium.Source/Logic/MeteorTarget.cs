using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>Where on Stumm a stone of Zank may land: on the side facing Zank, never near the city.</summary>
public static class MeteorTarget
{
    /// <summary>
    /// This close to its target (metres) a stone is no longer steered. Steered to the end it would turn round at the
    /// target and hang there. The same distance below the ash it has missed the ground and is taken away.
    /// </summary>
    public const float Near = 14f;

    /// <summary>
    /// A direction from the planet's centre, or null if none was found. toZank and the protected directions are in the
    /// same coordinates; next() returns random numbers in [0, 1).
    /// </summary>
    public static V3? Choose(V3 toZank, V3[] keepOut, float keepOutDegrees, float maxDegrees, Func<float> next, int tries = 60)
    {
        toZank = toZank.Normalized;
        var side = (Math.Abs(toZank.Y) < 0.9f ? Cross(toZank, new V3(0f, 1f, 0f)) : Cross(toZank, new V3(1f, 0f, 0f))).Normalized;
        var other = Cross(toZank, side);
        var cosMax = Math.Cos(maxDegrees * Math.PI / 180.0);
        for (var i = 0; i < tries; i++)
        {
            // evenly spread over the cap that can be seen from Zank
            var c = (float)(1.0 - next() * (1.0 - cosMax));
            var s = (float)Math.Sqrt(Math.Max(0.0, 1.0 - c * c));
            var a = next() * 2.0 * Math.PI;
            var d = toZank * c + side * (s * (float)Math.Cos(a)) + other * (s * (float)Math.Sin(a));
            var ok = true;
            foreach (var k in keepOut) ok &= V3.Angle(d, k) >= keepOutDegrees;
            if (ok) return d;
        }
        return null;
    }

    private static V3 Cross(V3 a, V3 b) => new(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X);
}
