using System;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The arithmetic of Schwermut's storm and rings. "Off" is the distance from the storm's axis, "r" the distance from the
/// giant's centre, both in metres. tools/mysterium_sturm.py does the same sums for the preview.
/// </summary>
public static class Whirl
{
    /// <summary>Height of the storm's cloud top above the giant's clouds: low in the eye, a towering wall around it, flat towards the edge.</summary>
    public static float Height(float off, float eye, float wall, float radius, float height)
    {
        var inner = Gas.Smooth(eye, wall, off);
        var outer = (float)Math.Exp(-Math.Max(0f, off - wall) / 520f);
        return 25f + height * inner * (0.86f * outer + 0.14f) * (1f - 0.75f * Gas.Smooth(radius * 0.6f, radius, off));
    }

    /// <summary>Radius of the clear shaft under the eye. Below `bottom` it narrows to the tornado that stands on the core, `foot` wide.</summary>
    public static float Shaft(float r, float bottom, float cloud, float low, float top, float foot, float ground) => r < bottom
        ? foot + (low - foot) * (float)Math.Pow(Math.Max(0f, r - ground) / (bottom - ground), 1.3)
        : low + (top - low) * Gas.Smooth(bottom, cloud, r);

    /// <summary>1 in the clear air of the eye, 0 in the gas around it. `share`: distance from the axis in shaft radii.</summary>
    public static float Clear(float share) => 1f - Gas.Smooth(0.72f, 1f, share);

    /// <summary>Strength of the wind in the wall: none in the eye, most right beside it, none three shafts out, none near the core or far above the clouds.</summary>
    public static float WallWind(float share, float r, float bottom, float cloud) =>
        Gas.Smooth(0.85f, 1.25f, share) * (1f - Gas.Smooth(1.9f, 3f, share)) * Gas.Smooth(bottom, bottom + 600f, r) * (1f - Gas.Smooth(cloud + 250f, cloud + 700f, r));

    /// <summary>
    /// How fast the eye carries whoever is in it down: at full speed through the shaft, slower and slower through the
    /// funnel, and gently onto the core. 0 where it does not carry at all.
    /// </summary>
    public static float Sinking(float r, float bottom, float end, float cloud, float speed)
    {
        if (r <= end || r >= cloud + 500f) return 0f;
        return 4f + 18f * Gas.Smooth(end + 6f, end + 330f, r) + (speed - 22f) * Gas.Smooth(bottom * 0.75f, bottom + 1100f, r);
    }

    /// <summary>
    /// The eye's push along the axis, in m/s²; `falling` is the speed downwards. Low down it can hold against the core's
    /// gravity, and it hardly presses whoever wants to fly up again.
    /// </summary>
    public static float EyePush(float r, float bottom, float sinking, float falling, float most)
    {
        var low = 1f - Gas.Smooth(500f, 1100f, r);
        var push = (falling - sinking) * (0.5f + 2f * low);
        return Math.Max(-most * 1.3f + (most * 1.3f - 2f) * (1f - Gas.Smooth(bottom * 0.4f, bottom, r)), Math.Min(most * 0.7f + 24f * low, push));
    }

    /// <summary>Sunlight at a point of the ring: `along` its distance towards the sun, `off` its distance from the line sun - giant.</summary>
    public static float RingLight(float along, float off, float cloud) => along >= 0f ? 1f : 0.05f + 0.95f * Gas.Smooth(cloud - 250f, cloud + 550f, off);

    /// <summary>Always the same number between 0 and 1 for a cell of the ring.</summary>
    public static float Hash(int x, int y, int k)
    {
        unchecked
        {
            var h = (uint)x * 374761393u + (uint)y * 668265263u + (uint)k * 2246822519u;
            h = (h ^ (h >> 13)) * 1274126177u;
            h ^= h >> 16;
            return (h & 0xffffff) / 16777216f;
        }
    }

    /// <summary>How full the ring is at this distance from the centre, from the coarse list of placements.json.</summary>
    public static float Density(float off, float inner, float outer, float[] steps)
    {
        var u = (off - inner) / (outer - inner);
        return u <= 0f || u >= 1f ? 0f : steps[(int)(u * steps.Length)];
    }
}
