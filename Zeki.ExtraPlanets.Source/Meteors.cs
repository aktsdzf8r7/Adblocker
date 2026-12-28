using HarmonyLib;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiExtraPlanets.Logic;

namespace ZekiExtraPlanets;

/// <summary>
/// The Große Esse, Zündler's biggest volcano, spits its meteors at Timber Hearth: at a random spot on the side facing the
/// moon, never near the village. New Horizons builds the launcher; here its meteors get their target.
/// </summary>
public class MeteorAim : MonoBehaviour
{
    public static MeteorAim Instance;

    private MeteorLauncher _launcher;
    private OWRigidbody _target;
    private Transform _sector;
    private MeteorData _data;
    private V3[] _keepOut;

    private class Flight
    {
        public MeteorController Meteor;
        /// <summary>Where it is going, in Timber Hearth's coordinates.</summary>
        public Vector3 Goal;
        public float Start;
    }

    private readonly List<Flight> _flights = new();

    public static void Setup(ZekiExtraPlanets mod, Placements data)
    {
        Instance = null;
        var m = data.meteors;
        if (m == null) return;
        var moon = mod.NewHorizons.GetPlanet(m.body);
        var launcher = moon == null ? null : moon.GetComponentsInChildren<MeteorLauncher>(true).FirstOrDefault(l => l.name == m.launcher);
        var hearth = Locator.GetAstroObject(AstroObject.Name.TimberHearth);
        if (launcher == null || hearth == null)
        {
            mod.Log("Die Große Esse oder Timber Hearth fehlt - keine Meteore.", true);
            return;
        }
        var aim = launcher.gameObject.AddComponent<MeteorAim>();
        aim._launcher = launcher;
        aim._target = hearth.GetOWRigidbody();
        aim._sector = hearth.GetRootSector() == null ? hearth.transform : hearth.GetRootSector().transform;
        aim._data = m;
        var village = hearth.transform.Find("Sector_TH/Sector_Village");
        var keep = village == null ? Vector3.up : hearth.transform.InverseTransformPoint(village.position);
        // the village's sector may sit in the planet's centre; then its own objects tell where it is
        if (keep.magnitude < 50f && village != null)
        {
            var sum = village.GetComponentsInChildren<Renderer>(true).Aggregate(Vector3.zero, (s, r) => s + hearth.transform.InverseTransformPoint(r.bounds.center).normalized);
            if (sum.sqrMagnitude > 0.01f) keep = sum;
        }
        aim._keepOut = new[] { new V3(keep.x, keep.y, keep.z) };
        Instance = aim;
        mod.Log($"Zündler zielt auf Timber Hearth (Dorf bei {keep.normalized}, geschützt).");
    }

    public bool Owns(MeteorLauncher launcher) => launcher == _launcher;

    /// <summary>After the launcher has fired: send the newest meteor to a fresh target.</summary>
    public void OnLaunched()
    {
        var meteor = _launcher._launchedMeteors?.LastOrDefault();
        if (meteor == null || meteor.isSuspended || _flights.Any(f => f.Meteor == meteor && Time.time - f.Start < 1f)) return;
        _flights.RemoveAll(f => f.Meteor == meteor);
        var toMoon = _target.transform.InverseTransformPoint(_launcher.transform.position);
        var d = MeteorTarget.Choose(new V3(toMoon.x, toMoon.y, toMoon.z), _keepOut, _data.keepOut, 62f, () => Random.value);
        if (d is not { } dir) return;   // then it simply falls back onto the moon
        _flights.Add(new Flight { Meteor = meteor, Goal = new Vector3(dir.X, dir.Y, dir.Z) * _data.targetRadius, Start = Time.time });
    }

    public void FixedUpdate()
    {
        for (var i = _flights.Count - 1; i >= 0; i--)
        {
            var f = _flights[i];
            if (f.Meteor == null || f.Meteor.isSuspended || f.Meteor.hasImpacted)
            {
                _flights.RemoveAt(i);
                continue;
            }
            var body = f.Meteor.owRigidbody;
            var pos = body.GetPosition();
            var height = (pos - _target.GetPosition()).magnitude;
            // past the ground without hitting it (the terrain has no colliders while nobody is there), or lost
            if (height < _data.targetRadius * 0.85f || Time.time - f.Start > 40f)
            {
                f.Meteor.Suspend();
                _flights.RemoveAt(i);
                continue;
            }
            var goal = _target.transform.TransformPoint(f.Goal);
            var way = goal - pos;
            // straight up out of the volcano first, then a gentle turn onto the target
            var turn = Mathf.Clamp01((Time.time - f.Start - 0.4f) / 1.8f);
            var want = _target.GetPointVelocity(goal) + way.normalized * _data.speed;
            body.SetVelocity(Vector3.Lerp(body.GetVelocity(), want, turn * turn));
        }
    }

    /// <summary>Called when any meteor hits something: ours leave a glowing crater on Timber Hearth for a while.</summary>
    public void OnImpact(MeteorController meteor, GameObject hit, Vector3 point)
    {
        var i = _flights.FindIndex(f => f.Meteor == meteor);
        if (i < 0) return;
        _flights.RemoveAt(i);
        if (hit == null || hit.GetAttachedOWRigidbody() != _target) return;
        var local = _sector.InverseTransformPoint(point);
        var up = _target.transform.InverseTransformPoint(point).normalized;
        var world = _target.transform.TransformDirection(up);
        var go = ModelPlacer.Build(ZekiExtraPlanets.Instance, "einschlag", "ZEKIEP_Einschlag", _sector, local,
            Quaternion.Inverse(_sector.rotation) * Quaternion.FromToRotation(Vector3.up, world) * Quaternion.Euler(0f, Random.value * 360f, 0f), Random.Range(0.8f, 1.3f));
        if (go == null) return;
        go.AddComponent<Scorch>();
        go.SetActive(true);
    }
}

/// <summary>A meteor's crater glows, cools down and sinks away.</summary>
public class Scorch : MonoBehaviour
{
    private const float Life = 60f;
    private float _start;
    private Material _glow;
    private Color _color;

    public void Start()
    {
        _start = Time.time;
        var r = GetComponent<Renderer>();
        var mats = r.materials;   // own copies
        _glow = mats.FirstOrDefault(m => m.name.Contains("Lava"));
        if (_glow != null) _color = _glow.color;
    }

    public void Update()
    {
        var t = (Time.time - _start) / Life;
        if (_glow != null) _glow.color = Color.Lerp(_color, new Color(0.05f, 0.03f, 0.03f, 1f), Mathf.Clamp01(t * 2f));
        if (t > 0.8f) transform.position -= transform.up * Time.deltaTime * 0.12f;
        if (t > 1f) Destroy(gameObject);
    }
}

[HarmonyPatch(typeof(MeteorLauncher), "LaunchMeteor")]
public static class LaunchPatch
{
    [HarmonyPostfix]
    public static void Postfix(MeteorLauncher __instance)
    {
        var aim = MeteorAim.Instance;
        if (aim != null && aim.Owns(__instance)) ZekiExtraPlanets.Instance.Guard("Meteorziel", aim.OnLaunched);
    }
}

[HarmonyPatch(typeof(MeteorController), "Impact")]
public static class ImpactPatch
{
    [HarmonyPostfix]
    public static void Postfix(MeteorController __instance, GameObject hitObject, Vector3 impactPoint)
    {
        var aim = MeteorAim.Instance;
        if (aim != null) ZekiExtraPlanets.Instance.Guard("Einschlag", () => aim.OnImpact(__instance, hitObject, impactPoint));
    }
}
