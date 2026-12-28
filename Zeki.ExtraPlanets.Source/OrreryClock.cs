using System.Linq;
using UnityEngine;

namespace ZekiExtraPlanets;

/// <summary>
/// The orrery on Winzling: one little globe per new world. A globe wakes up once the player has been on its world (ship
/// log); when all of them are awake, the stone in the middle does too.
/// </summary>
public static class Orrery
{
    private static OrreryData _data;

    public static void Setup(ZekiExtraPlanets mod, Placements data) => _data = data.orrery;

    public static bool Known(int index)
    {
        var log = Locator.GetShipLogManager();
        return _data != null && log != null && index < _data.facts.Length && log.IsFactRevealed(_data.facts[index]);
    }

    public static bool All => _data != null && Enumerable.Range(0, _data.facts.Length).All(Known);

    public static string DoneFact => _data?.doneFact;
}

public class OrreryGlobe : MonoBehaviour
{
    public int Index;
    private bool _known;
    private float _next, _up;
    private Vector3 _place;

    public void Start()
    {
        _place = transform.localPosition;
        transform.localScale *= 0.55f;
    }

    public void Update()
    {
        if (Time.time > _next)
        {
            _next = Time.time + 2f;
            _known = Orrery.Known(Index);
        }
        if (!_known) return;
        // awake: grows to full size, floats and turns
        if (_up < 1f)
        {
            var before = Mathf.Lerp(0.55f, 1f, _up);
            _up = Mathf.Min(1f, _up + Time.deltaTime);
            transform.localScale *= Mathf.Lerp(0.55f, 1f, _up) / before;
        }
        transform.localPosition = _place + transform.localRotation * Vector3.up * (0.06f * Mathf.Sin(Time.time * 1.3f + Index));
        transform.Rotate(Vector3.up, 25f * Time.deltaTime, Space.Self);
    }
}

public class OrreryHeart : MonoBehaviour
{
    private Light _light;
    private bool _done;
    private float _next;

    public void Start()
    {
        _light = gameObject.AddComponent<Light>();
        _light.type = LightType.Point;
        _light.range = 14f;
        _light.color = new Color(1f, 0.82f, 0.45f);
        _light.intensity = 0f;
    }

    public void Update()
    {
        if (_done)
        {
            _light.intensity = Mathf.MoveTowards(_light.intensity, 2.4f, Time.deltaTime);
            transform.Rotate(Vector3.up, 40f * Time.deltaTime, Space.Self);
            return;
        }
        if (Time.time < _next) return;
        _next = Time.time + 1f;
        var player = Locator.GetPlayerTransform();
        if (player == null || (player.position - transform.position).sqrMagnitude > 15f * 15f || !Orrery.All) return;
        _done = true;
        ZekiExtraPlanets.Notify("ALLE WELTEN AUF QUARZ' LISTE GEFUNDEN", 8f);
        ZekiExtraPlanets.Reveal(Orrery.DoneFact);
        foreach (var f in new[] { 523f, 659f, 784f, 1047f }) Tones.PlayAt(transform, f, 0.35f, 4f);
    }
}
