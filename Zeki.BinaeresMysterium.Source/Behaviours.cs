using UnityEngine;

namespace ZekiBinaeresMysterium;

/// <summary>Gives a placed model what its role in placements.json asks for.</summary>
public static class Behaviours
{
    public static void Attach(GameObject go, PropPlacement p)
    {
        switch (p.role)
        {
            case "platte": Trigger<SignPlate>(go, p).Index = p.index; break;
            case "schlagplatte": Trigger<HammerPlate>(go, p); break;
            case "hammer": go.AddComponent<TideHammer>(); break;
            case "ton": Trigger<HeardPlate>(go, p).Index = p.index; break;
            case "schlossplatte": Trigger<LockPlate>(go, p).Index = p.index; break;
            case "herztor": go.AddComponent<HeartDoor>(); break;
            case "herz": Trigger<IronHeart>(go, p); break;
            case "schwesterzeichen": go.AddComponent<SisterSign>().Seeing = p.index == 1; break;
            case "blume": go.AddComponent<Flower>(); break;
            case "bluetenblatt": go.AddComponent<Petal>().Index = p.index; break;
            case "kiste": go.AddComponent<SheepBox>(); break;
            case "bordplatte": Trigger<ShipPlate>(go, p).Index = p.index; break;
            case "bordlicht": go.AddComponent<ShipGlow>().Stage = p.index; break;
            case "scherbe": IronPull.Attach(go, ZekiBinaeresMysterium.Instance.NewHorizons.GetPlanet(p.body).GetComponent<OWRigidbody>()); break;
            case "ring":
                Object.Destroy(go.GetComponent<Spinner>());
                go.AddComponent<TideRing>().Speed = p.spin;
                break;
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

/// <summary>Stones and dead trees of a body are only there while the player is near.</summary>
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
        var clip = AudioClip.Create("ZEKIBM_Ton_" + key, n, 1, Rate, false);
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
