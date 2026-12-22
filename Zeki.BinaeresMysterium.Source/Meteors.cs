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
        /// <summary>Where it is going, in Stumm's coordinates.</summary>
        public Vector3 Goal;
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
        _flights.Add(new Flight { Meteor = meteor, Goal = new Vector3(dir.X, dir.Y, dir.Z) * _data.targetRadius, Start = Time.time });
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

    /// <summary>Called when any meteor hits something: ours leave a glowing crater on Stumm for a while.</summary>
    public void OnImpact(MeteorController meteor, GameObject hit, Vector3 point)
    {
        var i = _flights.FindIndex(f => f.Meteor == meteor);
        if (i < 0) return;
        _flights.RemoveAt(i);
        if (hit == null || hit.GetAttachedOWRigidbody() != _target) return;
        var local = _sector.InverseTransformPoint(point);
        var up = _target.transform.InverseTransformPoint(point).normalized;
        var world = _target.transform.TransformDirection(up);
        var go = ModelPlacer.Build(ZekiBinaeresMysterium.Instance, "einschlag", "ZEKIBM_Einschlag", _sector, local,
            Quaternion.Inverse(_sector.rotation) * Quaternion.FromToRotation(Vector3.up, world) * Quaternion.Euler(0f, Random.value * 360f, 0f), Random.Range(0.8f, 1.3f));
        if (go == null) return;
        go.AddComponent<Scorch>();
        go.SetActive(true);
    }
}

/// <summary>The crater of a stone glows, cools down and sinks away.</summary>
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
