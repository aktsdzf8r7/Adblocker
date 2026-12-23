using Newtonsoft.Json;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ZekiBinaeresMysterium;

/// <summary>assets/models/placements.json, written by tools/mysterium_build.py.</summary>
public class Placements
{
    public Dictionary<string, MaterialData> materials = new();
    public List<PropPlacement> props = new();
    public List<LightPlacement> lights = new();
    public MeteorData meteors;
    public AshData ash;
    public ThrottleData throttle;
    public GasData gas;
    public string signalBody;

    public static Placements Read(ZekiBinaeresMysterium mod) =>
        JsonConvert.DeserializeObject<Placements>(File.ReadAllText(Path.Combine(mod.ModHelper.Manifest.ModFolderPath, "assets/models/placements.json")));
}

public class MaterialData
{
    /// <summary>"matt" (lit), "leuchten" (unlit glow) or "glas" (unlit, see-through).</summary>
    public string kind = "matt";
    public float[] color = { 1f, 1f, 1f, 1f };
    /// <summary>Tiling texture (relative to the mod folder).</summary>
    public string texture;
    public float gloss = 0.12f;
    public float metal;
    /// <summary>Rank among the most used Nomai materials of the hidden vanilla copies; -1: none.</summary>
    public int nomai = -1;
}

public class PropPlacement
{
    public string model;
    public string name;
    /// <summary>New Horizons name of the body.</summary>
    public string body;
    public Vec position = new();
    public Quat rotation = new();
    public float scale = 1f;
    public bool collider;
    /// <summary>Degrees per second around the prop's own up axis.</summary>
    public float spin;
    /// <summary>Material slots of the model that look different here.</summary>
    public Dictionary<string, string> slots;
    /// <summary>Small things: only there while the player is near the body.</summary>
    public bool detail;
    /// <summary>What the prop does, see Behaviours.Attach.</summary>
    public string role;
    public int index;
    /// <summary>Trigger sphere of the role: height above the prop's origin and radius (unscaled).</summary>
    public float triggerHeight, triggerRadius;
}

public class LightPlacement
{
    public string name;
    public string body;
    public Vec position = new();
    public Vec color = new() { x = 1f, y = 1f, z = 1f };
    public float range = 10f;
    public float intensity = 1f;
}

/// <summary>Zank's volcanoes: all of them throw at the target body.</summary>
public class MeteorData
{
    public string body, target;
    public string[] launchers;
    /// <summary>Direction of the city on the target body, spared within keepOut degrees.</summary>
    public Vec city = new();
    public float speed = 130f;
    public float targetRadius = 210f;
    public float keepOut = 25f;
}

public class AshData
{
    public float start = 8f, end = 26f, speed = 6f;
    /// <summary>The body the ash leaves, whose funnel points at `into`.</summary>
    public string from, into;
    /// <summary>[minute, value]: radius of the ash on both bodies and width of the stream.</summary>
    public float[][] fromRadius, intoRadius, stream;
    public float[] tint = { 0.4f, 0.4f, 0.42f };
    public string doneFact;
}

public class ThrottleData
{
    public string body;
    /// <summary>The signs of Zank and Stumm: eight times light (1) or dark (0).</summary>
    public int[] zank, stumm;
    public float[] tones;
    public string solvedFact;
}

/// <summary>Schwermut's fog, see GasGiant. The numbers come from tools/mysterium_gas.py.</summary>
public class GasData
{
    public string body;
    /// <summary>Radius of the clouds and of the lowest shell, spacing of the shells near the core and further out, width of one picture.</summary>
    public float cloud, core, fine, coarse, tile;
    /// <summary>Metres after which a third of the light is left: near the core, in the gas, for the buoys' lamps.</summary>
    public float sightCore, sight, lampSight;
    public float[] coreColor, deepColor, topColor;
    /// <summary>Haze above the clouds: heights of its shells, height scale, opacity at the clouds.</summary>
    public float[] haze;
    public float hazeScale, hazeStrength;
    /// <summary>Glow around the giant, up to this many cloud radii.</summary>
    public float rimEnd, rimStrength;
    public int wisps;
    public float wispBox, wispStrength, wind;
    /// <summary>Distance from the core at which the autopilot stops.</summary>
    public float arrival;
    public string gasTexture, hazeTexture, wispTexture, lampTexture;
}

public class Vec
{
    public float x, y, z;
    public Vector3 V => new(x, y, z);
}

public class Quat
{
    public float x, y, z, w = 1f;
    public Quaternion Q => new(x, y, z, w);
}
