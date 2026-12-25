using System;
using System.Collections.Generic;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The arithmetic of Schwermut's fog. New Horizons' own planet fog is stretched over the whole radius, so on a giant it is
/// far too thin to see. Here the gas is a stack of see-through shells around the core plus drifting wisps around the
/// camera. All lengths in metres, radii from the core's centre. tools/mysterium_gas.py does the same sums for the preview.
/// </summary>
public static class Gas
{
    public static float Smooth(float a, float b, float x)
    {
        var t = Math.Max(0f, Math.Min(1f, (x - a) / (b - a)));
        return t * t * (3f - 2f * t);
    }

    /// <summary>Radii of the shells: close together above the core, wider further out.</summary>
    public static List<float> Shells(float core, float cloud, float fine, float coarse)
    {
        var radii = new List<float>();
        for (var r = core; r < cloud - coarse * 0.4f; r += fine + (coarse - fine) * Smooth(core, core * 3f, r)) radii.Add(r);
        return radii;
    }

    /// <summary>How far one sees at this radius before only a third of the light is left: clearer around the core, so that one can land.</summary>
    public static float Sight(float r, float core, float cloud, float clear, float thick) =>
        clear + (thick - clear) * Smooth(core * 1.3f, core * 4f, r);

    /// <summary>Opacity of one shell that stands for the gas of `spacing` metres. It fades as the camera comes close, so that nothing cuts through the view.</summary>
    public static float ShellAlpha(float spacing, float sight, float cameraToShell) =>
        (1f - (float)Math.Exp(-spacing / sight)) * Smooth(0f, spacing, Math.Abs(cameraToShell));

    /// <summary>
    /// Radii of the fog around the camera. The shells lie level, so along them one would see for hundreds of metres; these
    /// close the view on every side. Many thin layers: none of them may show as a line on the ground.
    /// </summary>
    public static float[] Mist(float first, float last, int count)
    {
        var radii = new float[count];
        for (var i = 0; i < count; i++) radii[i] = first * (float)Math.Pow(last / first, i / (count - 1.0));
        return radii;
    }

    /// <summary>Opacity of one layer of that fog. The rooms of the buildings, smaller than the first layer, stay clear.</summary>
    public static float MistAlpha(float radius, float before, float sight) => 1f - (float)Math.Exp(-(radius - before) / sight);

    /// <summary>Haze above the clouds: opaque below, thin outside.</summary>
    public static float HazeAlpha(float height, float scale, float strength) => strength * (float)Math.Exp(-height / scale);

    /// <summary>A shell seen edge-on would show as a hard line around the planet; `facing` is the cosine between ray and shell.</summary>
    public static float Limb(float facing) => Smooth(0.03f, 0.42f, Math.Abs(facing));

    /// <summary>Sunlight on gas: soft across the terminator, never quite black.</summary>
    public static float Day(float cosSun) => 0.07f + 0.93f * Smooth(-0.35f, 0.75f, cosSun);

    /// <summary>Moves a coordinate by whole boxes until it lies within half a box of the camera.</summary>
    public static float Wrap(float x, float camera, float box)
    {
        var d = (x - camera) % box;
        if (d < -box / 2f) d += box;
        else if (d >= box / 2f) d -= box;
        return camera + d;
    }

    /// <summary>Visibility of a wisp at this distance: none right in front of the eyes (or inside a building), none at the edge of the box.</summary>
    public static float WispFade(float distance, float box) => Smooth(27f, 80f, distance) * (1f - Smooth(box * 0.32f, box * 0.5f, distance));

    /// <summary>Where in the plane through the centre a ray passes that misses the centre by `b`, seen from `distance`.</summary>
    public static float PlaneRadius(float b, float distance) => b / (float)Math.Sqrt(Math.Max(1e-4, 1.0 - (double)b * b / ((double)distance * distance)));

    /// <summary>Glow of the giant's rim, b in cloud radii: strong at the edge, nothing at `end`.</summary>
    public static float Rim(float b, float end) => b <= 1f ? 1f : (float)Math.Exp(-(b - 1f) / (0.27f * (end - 1f))) * (1f - Smooth(1f + (end - 1f) * 0.6f, end, b));

    /// <summary>The rim in front of the planet, so that its edge melts into the haze.</summary>
    public static float RimFront(float b) => (float)Math.Pow(Math.Max(0f, Math.Min(1f, (b - 0.5f) / 0.5f)), 3.6);

    /// <summary>Distance along a ray that misses the centre by `b` to the near side of a sphere.</summary>
    public static float NearSide(float b, float sphere, float distance) =>
        (float)(Math.Sqrt(Math.Max(0.0, (double)distance * distance - (double)b * b)) - Math.Sqrt(Math.Max(0.0, (double)sphere * sphere - (double)b * b)));

    /// <summary>Gas near the clouds is darker on the night side; deep down it is always the same twilight.</summary>
    public static float UnderSun(float r, float cloud, float cosSun) => 1f - 0.6f * Smooth(cloud * 0.5f, cloud, r) * (1f - Day(cosSun));

    /// <summary>The guide buoys knock twice and rest, like the signal.</summary>
    public static float Knock(float seconds)
    {
        var t = seconds % 2.4f;
        if (t < 0f) t += 2.4f;
        return Math.Max((float)Math.Exp(-t * 6f), t < 0.45f ? 0f : (float)Math.Exp(-(t - 0.45f) * 5f));
    }
}
