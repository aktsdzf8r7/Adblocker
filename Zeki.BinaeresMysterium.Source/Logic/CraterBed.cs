using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// What a crater on Stumm lies on. The ash sinks, so a crater in it must sink along; where rock comes out of the ash, the
/// crater settles on it and takes on its slope. All heights are distances from the planet's centre.
/// </summary>
public class CraterBed
{
    /// <summary>How many places around the middle are measured.</summary>
    public const int Around = 6;
    /// <summary>How deep the model reaches into the ground: smaller gaps below its rim do not show.</summary>
    private const float Skirt = 0.4f;
    /// <summary>Rock steeper (rise per metre) or rougher (metres) than this carries no crater.</summary>
    private const float Steepest = 0.8f, Roughest = 1.0f;

    /// <summary>Whether the rock below is known and even enough to carry the crater.</summary>
    public readonly bool Holds;
    /// <summary>Height of the crater's middle on bare rock.</summary>
    public readonly float Rock;
    /// <summary>Slope of the rock along the first and the second measuring axis, rise per metre.</summary>
    public readonly float SlopeA, SlopeB;
    private readonly float _rise;

    /// <summary>heights: the middle, then the places around it at equal angles; NaN where no rock was found.</summary>
    public CraterBed(float[] heights, float radius)
    {
        var mean = 0f;
        foreach (var h in heights)
        {
            if (float.IsNaN(h)) return;
            mean += h / heights.Length;
        }
        for (var i = 0; i < Around; i++)
        {
            SlopeA += heights[i + 1] * Cos(i) * 2f / (Around * radius);
            SlopeB += heights[i + 1] * Sin(i) * 2f / (Around * radius);
        }
        var gap = mean - heights[0];
        var bump = -gap;
        for (var i = 0; i < Around; i++)
        {
            var off = mean + radius * (SlopeA * Cos(i) + SlopeB * Sin(i)) - heights[i + 1];
            gap = Math.Max(gap, off);
            bump = Math.Max(bump, -off);
        }
        var slope = (float)Math.Sqrt(SlopeA * SlopeA + SlopeB * SlopeB);
        _rise = slope * radius;
        Rock = mean - Math.Max(0f, gap - Skirt);
        Holds = slope <= Steepest && gap <= Roughest && bump <= Roughest;
    }

    public static float Cos(int i) => (float)Math.Cos(i * 2.0 * Math.PI / Around);
    public static float Sin(int i) => (float)Math.Sin(i * 2.0 * Math.PI / Around);

    /// <summary>
    /// Height of the crater at this level of the ash. On rock that cannot carry it, it goes down with the ash. While it
    /// tilts it turns about the line where ash and rock meet, so no part of it hangs above both.
    /// </summary>
    public float Height(float ash) => !Holds ? ash : ash <= Rock ? Rock : ash - (ash - Rock) * Tilt(ash);

    /// <summary>How far it has taken on the slope of the rock, 0 to 1. It begins when the ash uncovers its upper rim.</summary>
    public float Tilt(float ash)
    {
        if (!Holds || ash >= Rock + _rise) return 0f;
        return ash <= Rock ? 1f : 1f - (ash - Rock) / _rise;
    }
}
