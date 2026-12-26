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
    public HeartData heart;
    public KrumeData krume;
    public EdelweissData edelweiss;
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
    /// <summary>Only its collider counts, nobody sees it.</summary>
    public bool hidden;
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
    /// <summary>Lamps of the Edelweiss: the stage that wakes them, see ShipLamp.</summary>
    public int stage;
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

/// <summary>The sleeping ship, see Edelweiss.</summary>
public class EdelweissData
{
    public string body;
    /// <summary>Name of the computer that is only there once the ship is awake.</summary>
    public string message;
    public string wokenFact;
    /// <summary>What the three plates sound like, from the stern to the bridge (hertz).</summary>
    public float[] tones;
    /// <summary>How bright its lamps are while it sleeps.</summary>
    public float asleep = 0.2f;
}

/// <summary>What the flower on Krume sings, see Flower.</summary>
public class KrumeData
{
    /// <summary>Notes of the children's song: when (in beats, 16 to a line) and which tone (hertz).</summary>
    public float[] beats, tones;
    /// <summary>Seconds of one beat.</summary>
    public float beat;
    /// <summary>After this many watched sunsets it stays open.</summary>
    public int sunsets;
}

/// <summary>The third sister's answer and the chamber that opens to it, see Heart.</summary>
public class HeartData
{
    /// <summary>The plates (0..4) that make her answer, first to last, and the tones of all five.</summary>
    public int[] song;
    public float[] tones;
    /// <summary>The splinters' own gravity: metres it reaches, m/s².</summary>
    public float pullRadius, pull;
    public string openFact, calmFact, signFact;
}

/// <summary>Schwermut's fog, see GasGiant. The numbers come from tools/mysterium_gas.py.</summary>
public class GasData
{
    public string body;
    /// <summary>Radius of the clouds and of the lowest shell, spacing of the shells near the core and further out, width of one picture.</summary>
    public float cloud, core, fine, coarse, tile;
    /// <summary>Metres after which a third of the light is left: near the core, in the gas, for the buoys' lamps.</summary>
    public float sightCore, sight, lampSight;
    /// <summary>Fog around the camera: nearest and furthest layer, their number, and how far one sees in it near the core and in the gas.</summary>
    public float mistFirst, mistLast, mistCore, mist;
    public int mistLayers;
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
    public StormData storm;
    public RingData ring;
    public TornadoData[] tornadoes = System.Array.Empty<TornadoData>();
}

/// <summary>Schwermut's storm, see Storm. The numbers come from tools/mysterium_sturm.py.</summary>
public class StormData
{
    public Vec axis = new();
    /// <summary>Distances from the axis: edge of the clouds, eye, top of the wall around it; height of that wall.</summary>
    public float radius, eye, wall, height;
    /// <summary>The clear shaft: its radius at the clouds and at its lower end, where it ends, and where the wind lets go.</summary>
    public float shaftTop, shaftBottom, bottom, end;
    /// <summary>Radius of its lowest end, the great tornado that stands on the core.</summary>
    public float foot;
    /// <summary>Speed of the wind around the eye and down through it, strongest push in m/s².</summary>
    public float windWall, windEye, windMax;
    public float sight, spin;
    public string discTexture, veilTexture, wallTexture;
}

/// <summary>One of the tornadoes that stand on Schwermut's core, see Tornado.</summary>
public class TornadoData
{
    public Vec axis = new();
    /// <summary>It roams this many degrees around its place, once around in about `period` seconds.</summary>
    public float wander, period;
    /// <summary>Radius of the funnel on the ground and at its upper end, its height, and how far from the funnel it pulls.</summary>
    public float foot, top, tall, reach;
    /// <summary>Speed of the throw in m/s, seconds it holds on before, degrees per second.</summary>
    public float throwSpeed, hold, spin;
    /// <summary>Share of the funnel in which it is calm; 0: none.</summary>
    public float calm;
    public int debris;
    public string fact;
}

/// <summary>Schwermut's rings, see Rings.</summary>
public class RingData
{
    public Vec normal = new();
    public float inner, outer, tilesAround, thickness;
    public float[] color, density;
    public string[] rocks;
    /// <summary>Lumps: width of the cells they lie in and how far they are drawn, big and small ones.</summary>
    public float cell, reach, smallCell, smallReach;
    public int dust;
    public float dustBox;
    public string texture, farName, fact;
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
