using System;

namespace ZekiExtraPlanets.Logic;

/// <summary>The gravity of a body that is not a ball: the acceleration at a point in the body's own coordinates.</summary>
public interface IField
{
    V3 At(V3 p);
}

public static class Fields
{
    public static IField Make(string shape, float gravity, float a, float b) => shape switch
    {
        "torus" => new TorusField(gravity, a, b),
        "wuerfel" => new CubeField(gravity, a),
        "schale" => new ShellField(gravity, a, b),
        "kugel" => new BallField(gravity, a),
        _ => throw new ArgumentException("Unbekannte Form: " + shape),
    };

    /// <summary>Full strength up to the surface, then falling with 1/r like the game's planets.</summary>
    public static float Falloff(float distance, float surface) => distance <= surface ? 1f : surface / distance;

    public static float Smooth(float a, float b, float x)
    {
        var t = Math.Max(0f, Math.Min(1f, (x - a) / (b - a)));
        return t * t * (3f - 2f * t);
    }
}

/// <summary>A planet's usual pull, fading out in its core.</summary>
public class BallField : IField
{
    private readonly float _g, _r;
    public BallField(float gravity, float radius) { _g = gravity; _r = radius; }
    public V3 At(V3 p) => p.Normalized * (-_g * Fields.Falloff(p.Length, _r) * Fields.Smooth(0f, 0.15f * _r, p.Length));
}

/// <summary>
/// A ring around the y axis (major radius R, tube radius r): pulls towards the circle inside the tube, so one can walk
/// all the way round it. On the axis the sideways pulls cancel, so nothing jumps there.
/// </summary>
public class TorusField : IField
{
    private readonly float _g, _ring, _tube;
    public TorusField(float gravity, float ring, float tube) { _g = gravity; _ring = ring; _tube = tube; }

    public V3 At(V3 p)
    {
        var rho = (float)Math.Sqrt(p.X * p.X + p.Z * p.Z);
        var ux = rho < 1e-4f ? 0f : p.X / rho;
        var uz = rho < 1e-4f ? 0f : p.Z / rho;
        var sideways = _ring - rho;
        var d = (float)Math.Sqrt(sideways * sideways + p.Y * p.Y);
        if (d < 1e-4f) return new V3(0f, 0f, 0f);
        var g = _g * Fields.Falloff(d, _tube) * Fields.Smooth(0f, 0.3f * _tube, d);
        // in the middle of the hole every side of the ring pulls equally
        var k = sideways > 0f ? Fields.Smooth(0f, 0.45f * _ring, rho) : 1f;
        return new V3(ux * sideways / d * k * g, -p.Y / d * g, uz * sideways / d * k * g);
    }
}

/// <summary>
/// A cube with rounded edges (the surface |x|^n + |y|^n + |z|^n = R^n): on a face the pull is straight down onto that
/// face, over an edge it turns by 90 degrees.
/// </summary>
public class CubeField : IField
{
    public const int Power = 8;
    private readonly float _g, _r;
    public CubeField(float gravity, float half) { _g = gravity; _r = half; }

    /// <summary>The "radius" of the cube shell through p.</summary>
    public static float Norm(V3 p) => (float)Math.Pow(Math.Pow(Math.Abs(p.X), Power) + Math.Pow(Math.Abs(p.Y), Power) + Math.Pow(Math.Abs(p.Z), Power), 1.0 / Power);

    public V3 At(V3 p)
    {
        var m = Norm(p);
        if (m < 1e-3f) return new V3(0f, 0f, 0f);
        float G(float c) => Math.Sign(c) * (float)Math.Pow(Math.Abs(c) / m, Power - 1);
        // far away a cube pulls like a ball
        var near = new V3(G(p.X), G(p.Y), G(p.Z)).Normalized;
        var up = (near * (1f - Fields.Smooth(1.6f * _r, 3f * _r, m)) + p.Normalized * Fields.Smooth(1.6f * _r, 3f * _r, m)).Normalized;
        return up * (-_g * Fields.Falloff(m, _r) * Fields.Smooth(0f, 0.15f * _r, m));
    }
}

/// <summary>
/// A hollow world: outside one stands on the shell as usual, inside the pull turns round and one stands on its inner
/// side, head towards the centre. In the holes the two meet, so one floats there.
/// </summary>
public class ShellField : IField
{
    /// <summary>Half the width of the zone in which the pull turns round.</summary>
    public const float Turn = 4f;
    private readonly float _g, _outer, _inner;
    public ShellField(float gravity, float outer, float inner) { _g = gravity; _outer = outer; _inner = inner; }

    public V3 At(V3 p)
    {
        var r = p.Length;
        var middle = 0.5f * (_outer + _inner);
        var outside = 2f * Fields.Smooth(middle - Turn, middle + Turn, r) - 1f;
        var g = outside > 0f ? _g * Fields.Falloff(r, _outer) : _g * Fields.Smooth(0.1f * _inner, 0.6f * _inner, r);
        return p.Normalized * (-outside * g);
    }
}

/// <summary>The beat of Scherbenherz: full gravity, then for a while almost none.</summary>
public static class Pulse
{
    /// <summary>Gravity factor at time t: 1 while the heart rests, `low` while it beats, with soft edges.</summary>
    public static float Factor(float t, float period, float beat, float low, float edge = 1.5f)
    {
        var x = t % period;
        if (x < 0f) x += period;
        var start = period - beat;
        if (x < start - edge) return 1f;
        if (x < start) return 1f + (low - 1f) * Fields.Smooth(start - edge, start, x);
        if (x < period - edge) return low;
        return low + (1f - low) * Fields.Smooth(period - edge, period, x);
    }

    /// <summary>Seconds until the next beat starts, 0 while it lasts.</summary>
    public static float UntilBeat(float t, float period, float beat) => Math.Max(0f, period - beat - t % period);
}
