using System.Collections.Generic;
using UnityEngine;

namespace ZekiISAE;

/// <summary>
/// Puts the ISAE together once New Horizons has built it. Everything hangs below one pivot,
/// "Sector/ISAE_Ausrichtung", which this class turns towards the sun:
///   * the Blender cannon (Models.cs) and its core chamber,
///   * the three walkable modules at the ends of the arms (Blender models, tools/isae_module.py) with the
///     projection pools New Horizons puts into their pits,
///   * the circle of the three focus cannons, which slowly turns around the barrel; each focus cannon is the
///     game's gravity cannon of Ember Twin, shifted so that its launch platform lies where the configs put the
///     deck, inside a Blender emitter frame,
///   * red energy tethers from the focus emitters to the lens of the main cannon; a tether goes out when its
///     phase coupler is cut,
///   * the interstellar probe in its cradle between the claws (Blender model),
///   * the Samenkern, the Pulskern and the roots (SeedSystem, Seed.cs).
/// </summary>
public static class GameProps
{
    public const string PivotPath = "Sector/ISAE_Ausrichtung";
    public static readonly (string letter, string greek)[] Focus = { ("A", "Alpha"), ("B", "Beta"), ("C", "Gamma") };
    private const string PlatformCollider = "Structure_NOM_GravityCannon/Structure_NOM_GravityCannon_LaunchuingPlatform_Collider";
    private const string PlatformModel = "Structure_NOM_GravityCannon/Structure_NOM_GravityCannon_LaunchingPlatform";

    public static Transform Isae, Pivot, FocusCircle;
    public static readonly List<Transform> FocusCannons = new();
    public static GameObject Probe;
    /// <summary>The nose of the probe model in its own frame (it flies along it).</summary>
    public static Vector3 ProbeAxis = Vector3.up;

    public static void Setup(ZekiISAE mod)
    {
        FocusCannons.Clear();
        Probe = null;
        Physics.SyncTransforms();
        var isae = mod.NewHorizons.GetPlanet(ZekiISAE.IsaeName);
        Isae = isae == null ? null : isae.transform;
        Pivot = Isae == null ? null : Isae.Find(PivotPath);
        if (Pivot == null)
        {
            mod.Log("Drehpunkt der Aussendungseinheit nicht gefunden.", true);
            return;
        }
        FocusCircle = Pivot.Find("ISAE_Fokuskreis");
        foreach (var (_, greek) in Focus)
        {
            var focus = FocusCircle == null ? null : FocusCircle.Find("Fokus_" + greek);
            if (focus == null) continue;
            FocusCannons.Add(focus);
            AlignPlatform(mod, focus, greek);
        }
        PrepareProbe(mod);
        Pivot.gameObject.AddComponent<SunAim>();
        if (FocusCircle != null) FocusCircle.gameObject.AddComponent<FocusOrbit>();
        Pivot.gameObject.AddComponent<Tethers>();
        CanonBramble.Setup(mod, Isae);
        SeedSystem.Setup(mod);
    }

    /// <summary>A named point from placements.json (frame of the pivot) in world space.</summary>
    public static Vector3 Point(string name)
    {
        if (Pivot == null) return Vector3.zero;
        return ModelPlacer.Data.points != null && ModelPlacer.Data.points.TryGetValue(name, out var p) ? Pivot.TransformPoint(p.ToVector()) : Pivot.position;
    }

    public static Vector3 LocalPoint(string name, Vector3 fallback) =>
        ModelPlacer.Data.points != null && ModelPlacer.Data.points.TryGetValue(name, out var p) ? p.ToVector() : fallback;

    public static Vector3 AxisWorld() => Pivot != null ? Pivot.up : Vector3.up;

    /// <summary>The probe in its cradle (Blender model, nose along +y) gets its blue light, which breathes slowly.</summary>
    private static void PrepareProbe(ZekiISAE mod)
    {
        var probe = Pivot.Find("Interstellare_Sonde");
        if (probe == null)
        {
            mod.Log("Interstellare Sonde nicht gefunden.", true);
            return;
        }
        Probe = probe.gameObject;
        ProbeAxis = Vector3.up;
        var lamp = new GameObject("Sondenlicht");   // a child: the endings hang their own light on the probe itself
        lamp.transform.SetParent(probe, false);
        var light = lamp.AddComponent<Light>();
        light.type = LightType.Point;
        light.color = new Color(0.4f, 0.72f, 1f);
        light.range = 55f;
        light.shadows = LightShadows.None;
        lamp.AddComponent<Breathing>();
    }

    // ------------------------------------------------------------------------------------------ focus cannons
    /// <summary>Shift the gravity cannon so that the top of its launch platform is at the focus cannon's origin.</summary>
    private static void AlignPlatform(ZekiISAE mod, Transform focus, string greek)
    {
        var structure = focus.Find($"Fokuskanone_{greek}_Struktur");
        if (structure == null) return;
        var bounds = new List<Bounds>();
        var colliderRoot = structure.Find(PlatformCollider);
        if (colliderRoot != null)
            foreach (var c in colliderRoot.GetComponentsInChildren<Collider>(true))
                if (c.enabled && c.gameObject.activeInHierarchy && c.bounds.size.sqrMagnitude > 0.01f) bounds.Add(c.bounds);
        var modelRoot = structure.Find(PlatformModel);
        if (bounds.Count == 0 && modelRoot != null)
            foreach (var r in modelRoot.GetComponentsInChildren<Renderer>(true))
                if (r.bounds.size.sqrMagnitude > 0.01f) bounds.Add(r.bounds);
        if (bounds.Count == 0)
        {
            mod.Log($"Startplattform von Fokuskanone {greek} nicht gefunden - Kanone bleibt, wo sie ist.", true);
            return;
        }
        var min = Vector3.positiveInfinity;
        var max = Vector3.negativeInfinity;
        foreach (var b in bounds)
            for (var i = 0; i < 8; i++)
            {
                var corner = new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z);
                var local = focus.InverseTransformPoint(corner);
                min = Vector3.Min(min, local);
                max = Vector3.Max(max, local);
            }
        var top = new Vector3((min.x + max.x) / 2f, max.y, (min.z + max.z) / 2f);
        structure.localPosition -= top;
        mod.Log($"Fokuskanone {greek}: Plattform {max.x - min.x:0.0} x {max.z - min.z:0.0} m, um {top} verschoben.");
    }

    /// <summary>Is the player far enough away that the structure may move without pulling the floor away?</summary>
    public static bool PlayerFar(Transform t, float distance = 1600f)
    {
        var player = Locator.GetPlayerTransform();
        return player == null || Vector3.Distance(player.position, t.position) > distance;
    }
}

/// <summary>
/// Keeps the cannon (the pivot's +y) pointed at the sun. It only turns while the player is far away, so
/// nobody standing on it has the floor pulled away; the finale overrides the direction.
/// </summary>
public class SunAim : MonoBehaviour
{
    public static SunAim Instance;
    /// <summary>World direction that replaces the sun (finale), or null.</summary>
    public Vector3? Override;
    public float DegreesPerSecond = 1.5f;

    public void Awake() => Instance = this;

    public void Start()
    {
        var target = SunDirection();
        if (target != Vector3.zero) transform.rotation = Quaternion.FromToRotation(transform.up, target) * transform.rotation;
    }

    private Vector3 SunDirection()
    {
        var sun = Locator.GetSunTransform();
        return sun == null ? Vector3.zero : (sun.position - transform.position).normalized;
    }

    public void Update()
    {
        var target = Override ?? SunDirection();
        if (target == Vector3.zero) return;
        if (Override == null && !GameProps.PlayerFar(transform)) return;
        var desired = Quaternion.FromToRotation(transform.up, target) * transform.rotation;
        transform.rotation = Quaternion.RotateTowards(transform.rotation, desired, DegreesPerSecond * Time.deltaTime);
    }
}

/// <summary>The focus cannons circle the barrel - slowly, and only while nobody stands on them.</summary>
public class FocusOrbit : MonoBehaviour
{
    private float _speed;

    public void Update()
    {
        var target = Ending.Current is Finale ? 6f : GameProps.PlayerFar(transform) ? 1.2f : 0f;
        _speed = Mathf.MoveTowards(_speed, target, Time.deltaTime * 0.6f);
        if (_speed != 0f) transform.Rotate(Vector3.up, _speed * Time.deltaTime, Space.Self);
    }
}

/// <summary>Pulsing red energy lines from the focus emitters to the lens of the main cannon.</summary>
public class Tethers : MonoBehaviour
{
    private readonly List<(LineRenderer line, Transform focus, string condition)> _lines = new();
    private Vector3 _emitter;

    public void Start()
    {
        _emitter = GameProps.LocalPoint("fokus_emitter", new Vector3(0f, 113f, 0f));
        var material = new Material(Shader.Find("Sprites/Default") ?? Shader.Find("Standard")) { color = new Color(2.6f, 1.1f, 0.6f, 1f) };
        for (var i = 0; i < GameProps.FocusCannons.Count; i++)
        {
            var go = new GameObject("Energieleitung_" + GameProps.Focus[i].greek);
            go.transform.SetParent(transform, false);
            var line = go.AddComponent<LineRenderer>();
            line.useWorldSpace = true;
            line.positionCount = 24;
            line.sharedMaterial = material;
            line.widthCurve = new AnimationCurve(new Keyframe(0f, 1f), new Keyframe(0.5f, 0.6f), new Keyframe(1f, 1.4f));
            line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(new Color(1f, 0.35f, 0.15f), 0f), new GradientColorKey(new Color(1f, 0.6f, 0.3f), 1f) },
                      new[] { new GradientAlphaKey(0.55f, 0f), new GradientAlphaKey(0.85f, 1f) });
            line.colorGradient = g;
            _lines.Add((line, GameProps.FocusCannons[i], string.Format(ZekiISAE.CouplerCut, GameProps.Focus[i].letter)));
        }
    }

    public void Update()
    {
        var off = PlayerData.GetPersistentCondition(ZekiISAE.Deactivated);
        var lens = GameProps.Point("linse");
        var t = Time.time;
        foreach (var (line, focus, condition) in _lines)
        {
            line.enabled = !off && !PlayerData.GetPersistentCondition(condition) && focus != null;
            if (!line.enabled) continue;
            var from = focus.TransformPoint(_emitter);
            var dir = lens - from;
            var side = Vector3.Cross(dir, transform.up).normalized;
            for (var i = 0; i < line.positionCount; i++)
            {
                var u = i / (float)(line.positionCount - 1);
                var wave = Mathf.Sin(u * 14f - t * 5f) * Mathf.Sin(u * Mathf.PI) * 3.5f;
                line.SetPosition(i, from + dir * u + side * wave);
            }
            line.widthMultiplier = (Ending.Current is Finale ? 9f : 2.2f) * (1f + 0.3f * Mathf.Sin(t * 7f + focus.GetInstanceID()));
        }
    }
}

/// <summary>A light that swells and fades like slow breath.</summary>
public class Breathing : MonoBehaviour
{
    private Light _light;

    public void Awake() => _light = GetComponent<Light>();

    public void Update() => _light.intensity = 1.7f + 0.6f * Mathf.Sin(Time.time * 1.6f);
}
