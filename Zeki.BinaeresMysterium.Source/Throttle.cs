using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// The throttle of the tide work in Schwermut's core: eight plates that sound or stay silent, and the hammer that tries
/// the setting. The right one (Logic/Agreement.cs) lets the ash run six times as fast.
/// </summary>
public static class Throttle
{
    private static ThrottleData _data;
    private static Agreement _rule;

    public static void Setup(Placements data)
    {
        _data = data.throttle;
        _rule = new Agreement(_data.zank, _data.stumm);
    }

    public static bool Open => AshStream.Released;

    public static float Tone(int plate) => _data.tones[plate];

    public static bool Toggle(int plate) => _rule.Toggle(plate);

    public static void Strike(Transform at)
    {
        if (Open) return;
        if (!_rule.Fits())
        {
            Tones.PlayAt(at, 65f, 0.9f, 3f);
            ZekiBinaeresMysterium.Notify("DIE DROSSEL HÄLT. DIE PLATTEN PASSEN NICHT ZU DEN ZEICHEN.");
            return;
        }
        foreach (var f in new[] { 110f, 164.8f, 220f }) Tones.PlayAt(at, f, 0.7f, 6f);
        if (AshStream.Instance == null) return;
        AshStream.Instance.Release();
        ZekiBinaeresMysterium.Notify("DIE DROSSEL IST GELÖST. DIE ASCHE STÜRZT.", 8f);
        ZekiBinaeresMysterium.Reveal(_data.solvedFact);
    }
}

/// <summary>One of the eight plates: whoever steps on it turns it over.</summary>
public class SignPlate : PlayerTrigger
{
    public int Index;
    private static readonly Color Dark = new(0.10f, 0.12f, 0.16f), Bright = new(0.55f, 0.88f, 1f);
    private Material[] _glow;
    private Light _light;
    private Transform _plate;
    private Vector3 _rest;
    private float _pressed = -99f, _shine;
    private bool _on;

    public void Start()
    {
        _plate = transform.parent;
        _rest = _plate.localPosition;
        _glow = _plate.GetComponent<Renderer>().materials.Where(m => m.name.Contains("Plattenlicht")).ToArray();
        _light = gameObject.AddComponent<Light>();
        _light.type = LightType.Point;
        _light.range = 9f;
        _light.color = Bright;
        _light.intensity = 0f;
        foreach (var m in _glow) m.color = Dark;
    }

    protected override void OnPlayer()
    {
        if (Throttle.Open || Time.time - _pressed < 0.6f) return;
        _pressed = Time.time;
        _on = Throttle.Toggle(Index);
        Tones.PlayAt(transform, _on ? Throttle.Tone(Index) : 82f, _on ? 0.8f : 0.35f, _on ? 2.6f : 0.8f);
    }

    public void Update()
    {
        var goal = _on ? 1f : 0f;
        if (!Mathf.Approximately(_shine, goal))
        {
            _shine = Mathf.MoveTowards(_shine, goal, Time.deltaTime * 4f);
            foreach (var m in _glow) m.color = Color.Lerp(Dark, Bright, _shine);
            _light.intensity = 1.1f * _shine;
        }
        // it gives way a little under the foot
        var down = Inside ? 0.05f : 0f;
        _plate.localPosition = Vector3.MoveTowards(_plate.localPosition, _rest - _plate.localRotation * Vector3.up * down, Time.deltaTime * 0.25f);
    }
}

/// <summary>The plate in the middle: it drops the hammer.</summary>
public class HammerPlate : PlayerTrigger
{
    private float _struck = -99f;

    protected override void OnPlayer()
    {
        if (Time.time - _struck < 1.5f) return;
        _struck = Time.time;
        TideHammer.Fall();
        Throttle.Strike(transform);
    }
}

/// <summary>
/// The hammer of the tide work: its beat is the knocking on the signalscope. It lifts slowly and falls, faster once the
/// throttle is open, and rests when the last ash has gone.
/// </summary>
public class TideHammer : MonoBehaviour
{
    private static TideHammer _instance;
    /// <summary>When the hammer last hit the anvil (Time.time).</summary>
    public static float Struck = -99f;
    private Vector3 _rest;
    private float _phase;

    public void Start()
    {
        _instance = this;
        _rest = transform.localPosition;
    }

    public static void Fall()
    {
        if (_instance != null) _instance._phase = 0.86f;
    }

    public void Update()
    {
        if (AshStream.Finished && _phase < 0.02f) return;
        var before = _phase;
        _phase += Time.deltaTime / (Throttle.Open ? 1.6f : 6f);
        // up for most of the beat, then down at once
        if (before < 0.96f && _phase >= 0.96f)
        {
            Struck = Time.time;
            Tones.PlayAt(transform, 55f, 0.8f, 2.2f);
        }
        if (_phase >= 1f) _phase -= 1f;
        var lift = _phase < 0.86f ? Mathf.SmoothStep(0f, 1f, _phase / 0.86f) : 1f - Mathf.Pow(Mathf.Clamp01((_phase - 0.86f) / 0.1f), 2f);
        transform.localPosition = _rest + transform.localRotation * Vector3.up * (2.6f * lift);
    }
}

/// <summary>A ring of the tide work: turns faster when the throttle is open and stops when the work is done.</summary>
public class TideRing : MonoBehaviour
{
    public float Speed = 10f;
    private float _now;

    public void Start() => _now = Speed;

    public void Update()
    {
        var want = AshStream.Finished ? 0f : Throttle.Open ? Speed * 9f : Speed;
        _now = Mathf.MoveTowards(_now, want, Time.deltaTime * Mathf.Abs(Speed) * 2f);
        transform.Rotate(Vector3.up, _now * Time.deltaTime, Space.Self);
    }
}
