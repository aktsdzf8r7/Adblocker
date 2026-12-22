using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>A minimal vector, so the logic can be tested without Unity.</summary>
public readonly struct V3
{
    public readonly float X, Y, Z;

    public V3(float x, float y, float z) { X = x; Y = y; Z = z; }

    public static V3 operator +(V3 a, V3 b) => new(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
    public static V3 operator -(V3 a, V3 b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
    public static V3 operator -(V3 a) => new(-a.X, -a.Y, -a.Z);
    public static V3 operator *(V3 a, float k) => new(a.X * k, a.Y * k, a.Z * k);

    public float Length => (float)Math.Sqrt(X * X + Y * Y + Z * Z);
    public V3 Normalized => Length < 1e-6f ? new V3(0f, 0f, 0f) : this * (1f / Length);
    public static float Dot(V3 a, V3 b) => a.X * b.X + a.Y * b.Y + a.Z * b.Z;

    /// <summary>Angle between two directions in degrees.</summary>
    public static float Angle(V3 a, V3 b) =>
        (float)(Math.Acos(Math.Max(-1.0, Math.Min(1.0, Dot(a.Normalized, b.Normalized)))) * 180.0 / Math.PI);
}
