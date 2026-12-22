using System;

namespace ZekiExtraPlanets.Logic;

/// <summary>Where on Timber Hearth a meteor of Zündler may land: on the side facing the moon, never near the village.</summary>
public static class MeteorTarget
{
    /// <summary>
    /// A direction from the planet's centre, or null if none was found. toMoon and the protected directions are in the
    /// same coordinates; next() returns random numbers in [0, 1).
    /// </summary>
    public static V3? Choose(V3 toMoon, V3[] keepOut, float keepOutDegrees, float maxDegrees, Func<float> next, int tries = 60)
    {
        toMoon = toMoon.Normalized;
        var side = (Math.Abs(toMoon.Y) < 0.9f ? Cross(toMoon, new V3(0f, 1f, 0f)) : Cross(toMoon, new V3(1f, 0f, 0f))).Normalized;
        var other = Cross(toMoon, side);
        var cosMax = Math.Cos(maxDegrees * Math.PI / 180.0);
        for (var i = 0; i < tries; i++)
        {
            // evenly spread over the cap that can be seen from the moon
            var c = (float)(1.0 - next() * (1.0 - cosMax));
            var s = (float)Math.Sqrt(Math.Max(0.0, 1.0 - c * c));
            var a = next() * 2.0 * Math.PI;
            var d = toMoon * c + side * (s * (float)Math.Cos(a)) + other * (s * (float)Math.Sin(a));
            var ok = true;
            foreach (var k in keepOut) ok &= V3.Angle(d, k) >= keepOutDegrees;
            if (ok) return d;
        }
        return null;
    }

    private static V3 Cross(V3 a, V3 b) => new(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X);
}
