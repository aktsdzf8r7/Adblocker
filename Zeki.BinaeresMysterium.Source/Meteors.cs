using HarmonyLib;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// Zank's volcanoes never stop spitting at Stumm: every stone gets a fresh target on the side of Stumm that faces Zank,
/// never the city. New Horizons builds the launchers. When the last ash has come over, it smothers the volcanoes.
/// </summary>
public class MeteorAim : MonoBehaviour
{
    public static MeteorAim Instance;

    private readonly List<MeteorLauncher> _launchers = new();
    private OWRigidbody _target;
    private Transform _sector;
    private MeteorData _data;
    private V3[] _keepOut;
    private bool _smothered;

    private class Flight
    {
        public MeteorController Meteor;
        /// <summary>The direction it is going to, in Stumm's coordinates.</summary>
        public Vector3 Goal;
        /// <summary>Close to its target: from here it just flies on until it hits.</summary>
        public bool Falling;
        public float Start;
    }

    private readonly List<Flight> _flights = new();

    public static void Setup(ZekiBinaeresMysterium mod, Placements data)
    {
        Instance = null;
        var m = data.meteors;
        var from = mod.NewHorizons.GetPlanet(m.body);
        var target = mod.NewHorizons.GetPlanet(m.target);
        if (from == null || target == null)
        {
            mod.Log("Zank oder Stumm fehlt - die Vulkane bleiben ohne Ziel.", true);
            return;
        }
        var aim = from.AddComponent<MeteorAim>();
        aim._launchers.AddRange(from.GetComponentsInChildren<MeteorLauncher>(true).Where(l => m.launchers.Contains(l.name)));
        aim._target = target.GetAttachedOWRigidbody();
        aim._sector = ModelPlacer.Sector(mod, m.target);
        aim._data = m;
        aim._keepOut = new[] { new V3(m.city.x, m.city.y, m.city.z) };
        Instance = aim;
        mod.Log($"{aim._launchers.Count} von {m.launchers.Length} Vulkanen zielen auf Stumm.", aim._launchers.Count < m.launchers.Length);
    }

    public bool Owns(MeteorLauncher launcher) => _launchers.Contains(launcher);

    /// <summary>After a launcher has fired: send its newest stone to a fresh target.</summary>
    public void OnLaunched(MeteorLauncher launcher)
    {
        var meteor = launcher._launchedMeteors?.LastOrDefault();
        if (meteor == null || meteor.isSuspended || _flights.Any(f => f.Meteor == meteor && Time.time - f.Start < 1f)) return;
        _flights.RemoveAll(f => f.Meteor == meteor);
        var toZank = _target.transform.InverseTransformPoint(launcher.transform.position);
        var d = MeteorTarget.Choose(new V3(toZank.x, toZank.y, toZank.z), _keepOut, _data.keepOut, 62f, () => Random.value);
        if (d is not { } dir) return;   // then it simply falls back
        _flights.Add(new Flight { Meteor = meteor, Goal = new Vector3(dir.X, dir.Y, dir.Z), Start = Time.time });
    }

    public void FixedUpdate()
    {
        if (AshStream.Finished && !_smothered)
        {
            _smothered = true;
            foreach (var l in _launchers) l.enabled = false;
        }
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
            var ash = AshStream.StummLevel(_data.targetRadius);
            if (height < ash - MeteorTarget.Near || Time.time - f.Start > 40f)
            {
                f.Meteor.Suspend();
                _flights.RemoveAt(i);
                continue;
            }
            // the ash sinks: aim at where its surface is now, otherwise the stones would stop above it
            var goal = _target.transform.TransformPoint(f.Goal * ash);
            var way = goal - pos;
            f.Falling |= way.magnitude < MeteorTarget.Near;
            if (f.Falling) continue;
            // straight up out of the volcano first, then a gentle turn onto the target
            var turn = Mathf.Clamp01((Time.time - f.Start - 0.4f) / 1.8f);
            var want = _target.GetPointVelocity(goal) + way.normalized * _data.speed;
            body.SetVelocity(Vector3.Lerp(body.GetVelocity(), want, turn * turn));
        }
    }

    /// <summary>Called when any meteor hits something: ours leave a glowing crater on Stumm for a while.</summary>
    public void OnImpact(MeteorController meteor, GameObject hit, Vector3 point)
    {
        var i = _flights.FindIndex(f => f.Meteor == meteor);
        if (i < 0) return;
        _flights.RemoveAt(i);
        if (hit == null || hit.GetAttachedOWRigidbody() != _target) return;
        var up = _target.transform.InverseTransformPoint(point).normalized;
        var size = Random.Range(0.8f, 1.3f);
        var a = Vector3.Cross(up, Mathf.Abs(up.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
        var b = Vector3.Cross(up, a);
        var bed = Measure(up, a, b, 5f * size);
        var ash = AshStream.StummLevel(0f);
        // a stone at a steep or jagged rock leaves nothing that could lie there
        if (!bed.Holds && Height(up) > ash + 0.3f) return;
        var go = ModelPlacer.Build(ZekiBinaeresMysterium.Instance, "einschlag", "ZEKIBM_Einschlag", _sector, Vector3.zero, Quaternion.identity, size);
        if (go == null) return;
        go.AddComponent<Scorch>().Lay(_target.transform, bed, up, a, b);
        go.SetActive(true);
    }

    /// <summary>The rock below the ash, in the middle and around it.</summary>
    private CraterBed Measure(Vector3 up, Vector3 a, Vector3 b, float radius)
    {
        var heights = new float[CraterBed.Around + 1];
        heights[0] = Height(up);
        for (var i = 0; i < CraterBed.Around; i++)
            heights[i + 1] = Height((up * _data.targetRadius + (a * CraterBed.Cos(i) + b * CraterBed.Sin(i)) * radius).normalized);
        return new CraterBed(heights, radius);
    }

    /// <summary>How far from Stumm's centre the ground without its ash lies in this direction, NaN if nothing is there.</summary>
    private float Height(Vector3 dir)
    {
        const float top = 270f, deep = 150f;
        var best = float.NaN;
        var from = _target.transform.TransformPoint(dir * top);
        foreach (var hit in Physics.RaycastAll(from, -_target.transform.TransformDirection(dir), top - deep, OWLayerMask.groundMask, QueryTriggerInteraction.Ignore))
        {
            if (AshStream.IsAsh(hit.collider) || hit.collider.GetAttachedOWRigidbody() != _target) continue;
            var h = top - hit.distance;
            if (float.IsNaN(best) || h > best) best = h;
        }
        return best;
    }
}

/// <summary>
/// The crater of a stone glows, cools down and sinks away. It lies on the ash and goes down with it, until rock carries it.
/// </summary>
public class Scorch : MonoBehaviour
{
    private const float Life = 60f;
    private float _start, _sunk, _spin;
    private Material _glow;
    private Color _color;
    private Transform _planet;
    private CraterBed _bed;
    private Vector3 _up, _slope;

    /// <summary>up: where it lies, a and b: the axes of the measuring; all in the planet's coordinates.</summary>
    public void Lay(Transform planet, CraterBed bed, Vector3 up, Vector3 a, Vector3 b)
    {
        _planet = planet;
        _bed = bed;
        _up = up;
        _slope = a * bed.SlopeA + b * bed.SlopeB;
        _spin = Random.value * 360f;
        Settle();
    }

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
        if (t > 0.8f) _sunk += Time.deltaTime * 0.12f;
        Settle();
        if (t > 1f) Destroy(gameObject);
    }

    private void Settle()
    {
        var ash = AshStream.StummLevel(0f);
        var normal = (_up - _slope * _bed.Tilt(ash)).normalized;
        transform.position = _planet.TransformPoint(_up * _bed.Height(ash) - normal * _sunk);
        transform.rotation = _planet.rotation * Quaternion.FromToRotation(Vector3.up, normal) * Quaternion.Euler(0f, _spin, 0f);
    }
}

[HarmonyPatch(typeof(MeteorLauncher), "LaunchMeteor")]
public static class LaunchPatch
{
    [HarmonyPostfix]
    public static void Postfix(MeteorLauncher __instance)
    {
        var aim = MeteorAim.Instance;
        if (aim != null && aim.Owns(__instance)) ZekiBinaeresMysterium.Instance.Guard("Meteorziel", () => aim.OnLaunched(__instance));
    }
}

[HarmonyPatch(typeof(MeteorController), "Impact")]
public static class ImpactPatch
{
    [HarmonyPostfix]
    public static void Postfix(MeteorController __instance, GameObject hitObject, Vector3 impactPoint)
    {
        var aim = MeteorAim.Instance;
        if (aim != null) ZekiBinaeresMysterium.Instance.Guard("Einschlag", () => aim.OnImpact(__instance, hitObject, impactPoint));
    }
}
