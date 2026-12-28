using Newtonsoft.Json;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ZekiExtraPlanets;

/// <summary>assets/models/placements.json, written by tools/extraplanets_build.py.</summary>
public class Placements
{
    public Dictionary<string, MaterialData> materials = new();
    public List<PropPlacement> props = new();
    public List<LightPlacement> lights = new();
    public List<FieldData> fields = new();
    public List<WindData> winds = new();
    public MeteorData meteors;
    public BellData bells;
    public OrreryData orrery;

    public static Placements Read(ZekiExtraPlanets mod) =>
        JsonConvert.DeserializeObject<Placements>(File.ReadAllText(Path.Combine(mod.ModHelper.Manifest.ModFolderPath, "assets/models/placements.json")));
}

public class MaterialData
{
    /// <summary>"matt" (lit), "leuchten" (unlit glow) or "glas" (unlit, see-through).</summary>
    public string kind = "matt";
    public float[] color = { 1f, 1f, 1f, 1f };
    /// <summary>Tiling texture or, for terrain, the baked map (relative to the mod folder).</summary>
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
    public float value;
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

public class FieldData
{
    public string body;
    public string shape;
    public float gravity, a, b;
    /// <summary>How far the field reaches.</summary>
    public float reach;
    /// <summary>Scherbenherz: seconds per beat cycle, how long gravity is gone and what is left of it.</summary>
    public float period, beat, low = 1f;
}

public class WindData
{
    public string body;
    public Vec from = new(), to = new();
    public float radius = 6f;
    public float speed = 16f;
}

public class MeteorData
{
    public string body, launcher, target;
    public float speed = 130f;
    public float targetRadius = 254f;
    public float keepOut = 50f;
}

public class BellData
{
    public string body;
    public int[] melody;
    public float[] tones;
    public string openFact, solvedFact;
}

public class OrreryData
{
    public string body;
    public string[] facts;
    public string doneFact;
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
