using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// What there is to find out on Schwermut: after every blow of the hammer something in the core knocks back. Three listening
/// stations on floating splinters of iron have each caught one of its tones; played in the right order they open the chamber
/// on the far side of the core. Whoever reaches the heart in it calms the whole giant until the loop ends.
/// </summary>
public static class Heart
{
    private static HeartData _data;
    private static Answer _lock;

    /// <summary>The door is open; how many tones it has heard since it last said no.</summary>
    public static bool Open { get; private set; }
    public static int Heard => Open ? _data.song.Length : _lock.Heard;

    public static void Setup(Placements data)
    {
        _data = data.heart;
        _lock = new Answer(_data.song);
        Open = false;
        TideHammer.Struck = -99f;
    }

    public static float Tone(int plate) => _data.tones[plate];

    /// <summary>Which place this tone has in her answer.</summary>
    public static int Place(int plate) => System.Array.IndexOf(_data.song, plate);

    public static IEnumerable<int> Song => _data.song;

    /// <summary>The splinter's own gravity: how far it reaches and how strong it is.</summary>
    public static (float radius, float strength) Pull => (_data.pullRadius, _data.pull);

    public static void Play(int plate, Transform at)
    {
        if (Open) return;
        switch (_lock.Play(plate))
        {
            case Answer.Said.No:
                Tones.PlayAt(at, 58f, 0.8f, 2.5f);
                ZekiBinaeresMysterium.Notify("DREI TÖNE GEHÖRT. DAS WAR NICHT IHRE ANTWORT.");
                break;
            case Answer.Said.Yes:
                Open = true;
                ZekiBinaeresMysterium.Notify("DAS TOR HAT SIE ERKANNT.", 7f);
                ZekiBinaeresMysterium.Reveal(_data.openFact);
                break;
        }
    }

    public static void Reached()
    {
        if (GasGiant.Quiet) return;
        GasGiant.Quiet = true;
        ZekiBinaeresMysterium.Notify("DER HERZSCHLAG WIRD RUHIG. DIE WIRBEL LEGEN SICH. DAS GAS LICHTET SICH.", 10f);
        ZekiBinaeresMysterium.Reveal(_data.calmFact);
    }

    /// <summary>Her sign lights up once her sisters have agreed.</summary>
    public static void SignSeen() => ZekiBinaeresMysterium.Reveal(_data.signFact);
}

/// <summary>A round plate that sounds and shines when one steps on it.</summary>
public abstract class TonePlate : PlayerTrigger
{
    public int Index;
    protected virtual Color Dark => new(0.10f, 0.12f, 0.16f);
    protected virtual Color Bright => new(1f, 0.72f, 0.36f);
    /// <summary>Hertz</summary>
    protected virtual float Pitch => Heart.Tone(Index);
    /// <summary>It never gets darker than this again.</summary>
    protected virtual float Least => 0f;
    private Material[] _glow;
    private Light _light;
    private float _pressed = -99f, _shine;

    public virtual void Start()
    {
        _glow = transform.parent.GetComponent<Renderer>().materials.Where(m => m.name.Contains("Plattenlicht")).ToArray();
        _light = gameObject.AddComponent<Light>();
        _light.type = LightType.Point;
        _light.range = 9f;
        _light.color = Bright;
        _light.intensity = 0f;
        foreach (var m in _glow) m.color = Dark;
    }

    protected override void OnPlayer()
    {
        if (Time.time - _pressed < 0.6f) return;
        _pressed = Time.time;
        Sound(0.8f);
        Stepped();
    }

    protected virtual void Stepped() { }

    protected void Sound(float loud)
    {
        Tones.PlayAt(transform, Pitch, loud, 2.6f);
        _shine = Mathf.Max(_shine, loud / 0.8f);
    }

    public virtual void Update()
    {
        if (_shine <= 0f) return;
        _shine = Mathf.MoveTowards(_shine, Least, Time.deltaTime * 0.55f);
        foreach (var m in _glow) m.color = Color.Lerp(Dark, Bright, _shine);
        _light.intensity = 1.2f * _shine;
    }
}

/// <summary>One of the five plates in front of the chamber.</summary>
public class LockPlate : TonePlate
{
    protected override void Stepped() => Heart.Play(Index, transform);
}

/// <summary>The plate of a listening station: it repeats what the station has caught, by itself after every blow of the hammer.</summary>
public class HeardPlate : TonePlate
{
    private float _answered;

    public override void Update()
    {
        base.Update();
        var blow = TideHammer.Struck;
        if (blow <= _answered || Time.time - blow < 1.2f + 0.75f * Heart.Place(Index)) return;
        _answered = blow;
        Sound(0.45f);
    }
}

/// <summary>The door of the chamber: sinks into the ground once it has heard the answer. Its lamps show how many tones it is holding.</summary>
public class HeartDoor : MonoBehaviour
{
    private const float Depth = 5.7f;
    private static readonly Color Dark = new(0.10f, 0.12f, 0.16f), Bright = new(1f, 0.72f, 0.36f);
    private Material[] _glow;
    private Vector3 _rest;
    private float _sunk, _shine;
    private bool _opening;

    public void Start()
    {
        _rest = transform.localPosition;
        _glow = GetComponent<Renderer>().materials.Where(m => m.name.Contains("Plattenlicht")).ToArray();
    }

    public void Update()
    {
        _shine = Mathf.MoveTowards(_shine, Heart.Heard / 3f, Time.deltaTime * 1.5f);
        foreach (var m in _glow) m.color = Color.Lerp(Dark, Bright, _shine);
        if (!Heart.Open || _sunk >= 1f) return;
        if (!_opening)
        {
            _opening = true;
            foreach (var plate in Heart.Song) Tones.PlayAt(transform, Heart.Tone(plate), 0.6f, 6f);
            Tones.PlayAt(transform, 41f, 0.9f, 6f);
        }
        _sunk = Mathf.MoveTowards(_sunk, 1f, Time.deltaTime / 6f);
        // iron on iron: it trembles while it moves
        var shake = _sunk < 1f ? 0.012f * Mathf.Sin(Time.time * 47f) : 0f;
        transform.localPosition = _rest + transform.localRotation * new Vector3(shake, -Depth * Mathf.SmoothStep(0f, 1f, _sunk), 0f);
    }
}

/// <summary>The heart: iron that beats a moment after every blow of the hammer. Whoever comes close answers it.</summary>
public class IronHeart : PlayerTrigger
{
    private Transform _body;
    private Material[] _glow;
    private Color[] _colors;
    private Light _light;
    private float _answered;

    public void Start()
    {
        _body = transform.parent;
        _glow = _body.GetComponent<Renderer>().materials.Where(m => m.name.Contains("Herzlicht")).ToArray();
        _colors = _glow.Select(m => m.color).ToArray();
        _light = gameObject.AddComponent<Light>();
        _light.type = LightType.Point;
        _light.range = 26f;
    }

    protected override void OnPlayer()
    {
        if (!GasGiant.Quiet)
            foreach (var plate in Heart.Song) Tones.PlayAt(transform, Heart.Tone(plate) * 0.5f, 0.6f, 8f);
        Heart.Reached();
    }

    public void Update()
    {
        var since = Time.time - TideHammer.Struck;
        var beat = Answer.Beat(since);
        // restless and red before, slow and golden once she has been answered
        var calm = GasGiant.Calm;
        var shine = Mathf.Lerp(0.45f + 0.75f * beat + 0.08f * Mathf.Sin(Time.time * 9f), 0.95f + 0.25f * beat, calm);
        for (var i = 0; i < _glow.Length; i++) _glow[i].color = Color.Lerp(_colors[i], new Color(1f, 0.86f, 0.55f), calm) * shine;
        _light.color = Color.Lerp(new Color(1f, 0.42f, 0.18f), new Color(1f, 0.84f, 0.56f), calm);
        _light.intensity = 1.5f * shine;
        _body.localScale = Vector3.one * (1f + 0.045f * beat);
        if (TideHammer.Struck <= _answered || since < 1.1f) return;
        _answered = TideHammer.Struck;
        Tones.PlayAt(transform, 73f, 0.7f, 2.4f);
        if (GasGiant.Quiet)
            foreach (var plate in Heart.Song) Tones.PlayAt(transform, Heart.Tone(plate), 0.16f, 5f);
    }
}

/// <summary>The sign of the third sister: blind (index 0) until her sisters have agreed, then with the eyes in which they differ (index 1).</summary>
public class SisterSign : MonoBehaviour
{
    public bool Seeing;
    private Renderer _renderer;
    private bool _seen;

    public void Start() => _renderer = GetComponent<Renderer>();

    public void Update()
    {
        var on = Seeing == Throttle.Open;
        if (_renderer.enabled != on) _renderer.enabled = on;
        if (!Seeing || !on || _seen) return;
        var player = Locator.GetPlayerTransform();
        if (player == null || (player.position - transform.position).sqrMagnitude > 14f * 14f || !Heart.Open) return;
        _seen = true;
        Heart.SignSeen();
    }
}

/// <summary>
/// The iron of a splinter still pulls a little: Schwermut's own gravity is too weak out there to walk. Adds to the giant's
/// gravity, in the same direction.
/// </summary>
public class IronPull : ForceVolume
{
    private float _radius, _strength;

    public static void Attach(GameObject splinter, OWRigidbody body)
    {
        var go = new GameObject("ZEKIBM_Eisenzug") { layer = LayerMask.NameToLayer("BasicEffectVolume") };
        go.SetActive(false);
        go.transform.SetParent(splinter.transform, false);
        var sphere = go.AddComponent<SphereCollider>();
        sphere.isTrigger = true;
        sphere.radius = Heart.Pull.radius;
        go.AddComponent<OWCollider>();
        go.AddComponent<OWTriggerVolume>();
        var w = go.AddComponent<IronPull>();
        (w._radius, w._strength) = Heart.Pull;
        w._attachedBody = body;
        w._layer = 2;
        w._priority = 2;
        w._alignmentPriority = 0;
        w._inheritable = false;
        go.SetActive(true);
    }

    public override bool GetAffectsAlignment(OWRigidbody targetBody) => false;

    public override Vector3 CalculateForceAccelerationAtPoint(Vector3 worldPos) =>
        -transform.up * Answer.Pull((worldPos - transform.position).magnitude, _radius, _strength);

    public override Vector3 CalculateForceAccelerationOnBody(OWRigidbody targetBody) => CalculateForceAccelerationAtPoint(targetBody.GetWorldCenterOfMass());
}
