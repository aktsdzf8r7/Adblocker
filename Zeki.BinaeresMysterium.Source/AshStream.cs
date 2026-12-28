using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// The ash that runs from Stumm to Zank. New Horizons builds the ash spheres and the stream; here their curves come from
/// one AshClock, so all three stay in step and can be sped up together. The stream also gets its grey colour here,
/// because New Horizons leaves the sand funnel yellow.
/// </summary>
public class AshStream : MonoBehaviour
{
    public static AshStream Instance;

    private ZekiBinaeresMysterium _mod;
    private AshData _data;
    private AshClock _clock;
    private SandLevelController _from, _into;
    private MonoBehaviour _funnel;
    private float _next, _giveUp;
    private bool _finished;
    /// <summary>The glow out of Zank's rifts: each light, how far it is from the middle, how bright it is.</summary>
    private List<(Light light, float height, float full)> _rifts;

    public static void Setup(ZekiBinaeresMysterium mod, Placements data)
    {
        Instance = null;
        var a = data.ash;
        var from = mod.NewHorizons.GetPlanet(a.from);
        var into = mod.NewHorizons.GetPlanet(a.into);
        if (from == null || into == null)
        {
            mod.Log("Stumm oder Zank fehlt - kein Aschestrahl.", true);
            return;
        }
        var s = from.AddComponent<AshStream>();
        s._mod = mod;
        s._data = a;
        s._clock = new AshClock(a.start, a.end, a.speed);
        s._from = from.GetComponentInChildren<SandLevelController>(true);
        s._into = into.GetComponentInChildren<SandLevelController>(true);
        s._funnel = FindFunnel(from);
        s._rifts = into.GetComponentsInChildren<Light>(true).Where(l => l.name == "ZEKIBM_Rissglut")
            .Select(l => (l, Vector3.Distance(l.transform.position, into.transform.position), l.intensity)).ToList();
        s._giveUp = Time.time + 20f;
        if (s._from == null || s._into == null) mod.Log("Eine der beiden Aschekugeln fehlt.", true);
        s.Apply();
        Instance = s;
    }

    /// <summary>Whether all ash has gone over to Zank.</summary>
    public static bool Finished => Instance != null && Instance._finished;

    public static bool Released => Instance != null && Instance._clock.Released;

    /// <summary>How high the ash lies on Stumm right now; the fallback if there is none.</summary>
    public static float StummLevel(float fallback) => Instance != null && Instance._from != null ? Instance._from.transform.localScale.x / 2f : fallback;

    /// <summary>Whether this collider belongs to the ash on Stumm.</summary>
    public static bool IsAsh(Component c) => Instance != null && Instance._from != null && c.transform.IsChildOf(Instance._from.transform);

    public void Release()
    {
        if (_clock.Released) return;
        _clock.Release(TimeLoop.GetMinutesElapsed());
        Apply();
        _mod.Log($"Die Drossel ist gelöst: letzte Asche in Minute {_clock.Finished:0.0} statt {_data.end:0}.");
    }

    public void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + 0.5f;
        if (_funnel == null && Time.time < _giveUp)
        {
            // the stream's body detaches from the planet and is switched on a moment after the system has loaded
            _funnel = FindFunnel(gameObject);
            if (_funnel != null) Apply();
            else if (Time.time > _giveUp - 0.6f) _mod.Log("Der Aschestrahl wurde nicht gefunden.", true);
        }
        // where ash lies over the lava it does not shine any more
        var ash = _clock.Level(_data.intoRadius, TimeLoop.GetMinutesElapsed());
        foreach (var (light, height, full) in _rifts)
            if (light != null) light.intensity = full * Mathf.Clamp01((height - ash) / 4f);
        if (_finished || TimeLoop.GetMinutesElapsed() < _clock.Finished) return;
        _finished = true;
        ZekiBinaeresMysterium.Notify("DIE LETZTE ASCHE HAT STUMM VERLASSEN");
        ZekiBinaeresMysterium.Reveal(_data.doneFact);
    }

    private void Apply()
    {
        if (_from != null) _from._scaleCurve = Curve(_data.fromRadius, 2f);
        if (_into != null) _into._scaleCurve = Curve(_data.intoRadius, 2f);
        if (_funnel == null) return;
        // FunnelController belongs to New Horizons, which this DLL does not reference
        var field = _funnel.GetType().GetField("scaleCurve");
        if (field == null) _mod.Log("Der Aschestrahl hat keine Kurve mehr (neue Version von New Horizons?).", true);
        else field.SetValue(_funnel, Curve(_data.stream, 1f));
        Tint(_funnel.gameObject);
    }

    /// <summary>The curve over the minutes of the loop with straight lines between its points.</summary>
    private AnimationCurve Curve(float[][] points, float factor)
    {
        var keys = _clock.Curve(points.Select(p => (p[0], p[1] * factor)).ToList());
        var frames = new List<Keyframe>();
        for (var i = 0; i < keys.Count; i++)
        {
            float Slope(int a, int b) => a < 0 || b >= keys.Count ? 0f : (keys[b].value - keys[a].value) / Mathf.Max(1e-5f, keys[b].time - keys[a].time);
            frames.Add(new Keyframe(keys[i].time, keys[i].value, Slope(i - 1, i), Slope(i, i + 1)));
        }
        return new AnimationCurve(frames.ToArray());
    }

    private static MonoBehaviour FindFunnel(GameObject planet)
    {
        var name = planet.name.Replace("_Body", "") + "Funnel_Body";
        static MonoBehaviour Controller(GameObject go) => go == null ? null : go.GetComponents<MonoBehaviour>().FirstOrDefault(m => m != null && m.GetType().Name == "FunnelController");
        var child = planet.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == name);
        return Controller(child == null ? null : child.gameObject) ?? Controller(GameObject.Find(name));
    }

    private void Tint(GameObject funnel)
    {
        var grey = new Color(_data.tint[0], _data.tint[1], _data.tint[2]);
        foreach (var r in funnel.GetComponentsInChildren<Renderer>(true))
        {
            foreach (var m in r.materials)
            {
                foreach (var name in new[] { "_Color", "_TintColor", "_FogColor" })
                    if (m.HasProperty(name)) m.SetColor(name, new Color(grey.r, grey.g, grey.b, m.GetColor(name).a));
            }
        }
        foreach (var p in funnel.GetComponentsInChildren<ParticleSystem>(true))
        {
            var main = p.main;
            main.startColor = new Color(grey.r, grey.g, grey.b, 0.8f);
        }
    }
}
