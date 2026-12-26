using UnityEngine;

namespace ZekiExtraPlanets;

/// <summary>Gives a placed model what its role in placements.json asks for.</summary>
public static class Behaviours
{
    public static void Attach(GameObject go, PropPlacement p)
    {
        switch (p.role)
        {
            case "pilz":
                var pad = Trigger<BouncePad>(go, p);
                pad.Speed = p.value;
                // the trigger reaches 0.6 m above the cap; whoever stands below the cap is not thrown
                pad.MinHeight = p.triggerHeight + p.triggerRadius - 1.3f;
                pad.Cap = go.transform;
                break;
            case "steg_dunkel": go.AddComponent<ShyWalkway>().WhenLit = false; break;
            case "steg_hell": go.AddComponent<ShyWalkway>().WhenLit = true; break;
            case "scheu": go.AddComponent<ShyGlow>(); break;
            case "herz": go.AddComponent<HeartBeat>(); break;
            case "glocke":
                var bell = Trigger<BellPlate>(go, p);
                bell.Index = p.index;
                bell.Bell = go.transform;
                BellPuzzle.Bells[p.index] = bell;
                break;
            case "spieluhr": BellPuzzle.MusicBox = go.transform; break;
            case "domblatt": go.AddComponent<DomeLeaf>(); break;
            case "globus": go.AddComponent<OrreryGlobe>().Index = p.index; break;
            case "uhrstein": go.AddComponent<OrreryHeart>(); break;
        }
    }

    /// <summary>A trigger for the player as a child of the model.</summary>
    private static T Trigger<T>(GameObject go, PropPlacement p) where T : PlayerTrigger
    {
        var child = new GameObject(go.name + "_Ausloeser") { layer = LayerMask.NameToLayer("BasicEffectVolume") };
        child.transform.SetParent(go.transform, false);
        child.transform.localPosition = Vector3.up * p.triggerHeight;
        var sphere = child.AddComponent<SphereCollider>();
        sphere.isTrigger = true;
        sphere.radius = p.triggerRadius;
        return child.AddComponent<T>();
    }
}

/// <summary>Something that happens when the player comes into a trigger.</summary>
public abstract class PlayerTrigger : MonoBehaviour
{
    protected bool Inside;

    protected abstract void OnPlayer();

    public void OnTriggerEnter(Collider other)
    {
        if (!other.CompareTag("PlayerDetector")) return;
        Inside = true;
        OnPlayer();
    }

    public void OnTriggerExit(Collider other)
    {
        if (other.CompareTag("PlayerDetector")) Inside = false;
    }

    public void OnDisable() => Inside = false;
}

/// <summary>Turns an object around its own up axis.</summary>
public class Spinner : MonoBehaviour
{
    public float DegreesPerSecond;
    public void Update() => transform.Rotate(Vector3.up, DegreesPerSecond * Time.deltaTime, Space.Self);
}

/// <summary>Trees, grass and stones of a body are only there while the player is near.</summary>
public class DetailCulling : MonoBehaviour
{
    private const float Distance = 1600f;
    public GameObject Root;
    private float _next;

    public void Update()
    {
        if (Time.time < _next || Root == null) return;
        _next = Time.time + 0.5f;
        var player = Locator.GetPlayerTransform();
        if (player == null) return;
        var near = (player.position - transform.position).sqrMagnitude < Distance * Distance;
        if (Root.activeSelf != near) Root.SetActive(near);
    }
}

/// <summary>A mushroom of Hüpfling: throws the player up, a little higher with every bounce in a row.</summary>
public class BouncePad : PlayerTrigger
{
    private static int _row;
    private static float _lastBounce = -99f;

    /// <summary>Faster than this the landing would hurt.</summary>
    private const float MaxSpeed = 19f;

    public float Speed = 12f;
    public float MinHeight;
    public Transform Cap;
    private Vector3 _scale;
    private float _hit = -99f;

    public void Start() => _scale = Cap.localScale;

    protected override void OnPlayer() => Bounce();

    private void Bounce()
    {
        if (Time.time - _hit < 0.35f) return;
        var player = Locator.GetPlayerBody();
        var planet = this.GetAttachedOWRigidbody();
        if (player == null || planet == null || PlayerState.IsInsideShip()) return;
        if (Cap.InverseTransformPoint(player.GetPosition()).y < MinHeight) return;
        _row = Time.time - _lastBounce < 14f ? Mathf.Min(_row + 1, 4) : 0;
        _hit = _lastBounce = Time.time;
        var up = transform.up;
        var ground = planet.GetPointVelocity(player.GetPosition());
        var sideways = Vector3.ProjectOnPlane(player.GetVelocity() - ground, up);
        player.SetVelocity(ground + sideways + up * Mathf.Min(MaxSpeed, Speed * (1f + 0.12f * _row)));
        Tones.PlayAt(transform, 150f + 45f * _row, 0.5f, 0.35f);
    }

    public void Update()
    {
        // whoever is still standing in it is thrown again
        if (Inside && Time.time - _hit > 0.6f) Bounce();
        var t = Time.time - _hit;
        if (t > 1.6f) { if (Cap.localScale != _scale) Cap.localScale = _scale; return; }
        var squash = Mathf.Sin(t * 16f) * Mathf.Exp(-t * 3.2f) * 0.16f;
        Cap.localScale = new Vector3(_scale.x * (1f + squash * 0.6f), _scale.y * (1f - squash), _scale.z * (1f + squash * 0.6f));
    }
}

/// <summary>A walkway of Scheuling: solid only while the flashlight is off (or, the golden ones, only while it is on).</summary>
public class ShyWalkway : MonoBehaviour
{
    public bool WhenLit;
    private Collider[] _colliders;
    private Renderer _renderer;
    private Vector3 _scale;
    private float _there = 1f;

    public static bool Lit => Locator.GetFlashlight() is { } lamp && lamp.IsFlashlightOn();

    public void Start()
    {
        _colliders = GetComponents<Collider>();
        _renderer = GetComponent<Renderer>();
        _scale = transform.localScale;
    }

    public void Update()
    {
        var goal = Lit == WhenLit ? 1f : 0f;
        if (Mathf.Approximately(_there, goal)) return;
        _there = Mathf.MoveTowards(_there, goal, Time.deltaTime / (goal > 0f ? 0.25f : 0.45f));
        // it stays solid until it has almost gone, so there is a moment to jump
        foreach (var c in _colliders) c.enabled = _there > 0.25f;
        _renderer.enabled = _there > 0.01f;
        transform.localScale = new Vector3(_scale.x, _scale.y, _scale.z) * Mathf.Lerp(0.15f, 1f, Mathf.Min(1f, _there * 1.6f));
    }
}

/// <summary>Glowing plants of Scheuling: they hide from the flashlight.</summary>
public class ShyGlow : MonoBehaviour
{
    private Vector3 _scale;
    private float _open = 1f;

    public void Start() => _scale = transform.localScale;

    public void Update()
    {
        var player = Locator.GetPlayerTransform();
        if (player == null) return;
        var scared = ShyWalkway.Lit && (player.position - transform.position).sqrMagnitude < 30f * 30f;
        var goal = scared ? 0.35f : 1f;
        if (Mathf.Approximately(_open, goal)) return;
        _open = Mathf.MoveTowards(_open, goal, Time.deltaTime * (scared ? 3f : 0.5f));
        transform.localScale = new Vector3(_scale.x * _open, _scale.y * Mathf.Lerp(0.6f, 1f, _open), _scale.z * _open);
    }
}

/// <summary>Bell-like tones made in code, so the mod needs no sound files.</summary>
public static class Tones
{
    private const int Rate = 44100;
    private static readonly System.Collections.Generic.Dictionary<int, AudioClip> Clips = new();

    public static AudioClip Clip(float frequency, float seconds = 2.6f)
    {
        var key = Mathf.RoundToInt(frequency * 10f) * 100 + Mathf.RoundToInt(seconds * 10f);
        if (Clips.TryGetValue(key, out var known) && known != null) return known;
        var n = (int)(Rate * seconds);
        var data = new float[n];
        // partials of a struck glass bell, the high ones die first
        float[] ratio = { 1f, 2.76f, 5.4f, 8.93f }, loud = { 1f, 0.45f, 0.22f, 0.1f }, decay = { 1.6f, 2.8f, 4.5f, 7f };
        for (var i = 0; i < n; i++)
        {
            var t = i / (float)Rate;
            var s = 0f;
            for (var k = 0; k < ratio.Length; k++)
                if (frequency * ratio[k] < Rate * 0.45f) s += loud[k] * Mathf.Sin(2f * Mathf.PI * frequency * ratio[k] * t) * Mathf.Exp(-decay[k] * t * 2.6f / seconds);
            data[i] = s * 0.45f * Mathf.Min(1f, t * 400f) * Mathf.Min(1f, (seconds - t) * 20f);
        }
        var clip = AudioClip.Create("ZEKIEP_Ton_" + key, n, 1, Rate, false);
        clip.SetData(data, 0);
        Clips[key] = clip;
        return clip;
    }

    public static void PlayAt(Transform where, float frequency, float volume, float seconds = 2.6f)
    {
        var source = where.GetComponent<AudioSource>();
        if (source == null)
        {
            source = where.gameObject.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.spatialBlend = 1f;
            source.dopplerLevel = 0f;
            source.minDistance = 8f;
            source.maxDistance = 90f;
            source.rolloffMode = AudioRolloffMode.Linear;
        }
        source.PlayOneShot(Clip(frequency, seconds), volume);
    }
}
