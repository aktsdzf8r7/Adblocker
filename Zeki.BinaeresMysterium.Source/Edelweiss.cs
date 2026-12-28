using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// The white ship outside the twins. It sleeps; three plates, from the stern to the bridge, wake it part by part. Awake, it sends
/// the message its crew never sent and its lamps answer the hammer. Lasts until the loop ends.
/// </summary>
public static class Edelweiss
{
    private static readonly string[] Parts = { "MASCHINENRAUM", "OBERDECK", "BRÜCKE" };
    private static EdelweissData _data;
    private static Waking _ship;
    private static GameObject _message;
    private static float[] _since;

    public static bool Awake => _ship.Awake;
    public static int Stage => _ship.Stage;
    public static float Asleep => _data.asleep;
    public static float Tone(int plate) => _data.tones[plate];

    /// <summary>Seconds since this part (1..3) was switched on, negative while it sleeps.</summary>
    public static float Woken(int stage) => stage <= _ship.Stage ? Time.time - _since[stage] : -1f;

    public static void Setup(ZekiBinaeresMysterium mod, Placements data)
    {
        _data = data.edelweiss;
        _ship = new Waking(_data.tones.Length);
        _since = new float[_data.tones.Length + 1];
        var body = mod.NewHorizons.GetPlanet(_data.body);
        _message = body == null ? null : body.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == _data.message)?.gameObject;
        if (_message == null) mod.Log("Edelweiß: Der Rechner mit der Nachricht fehlt.", true);
        else _message.SetActive(false);
    }

    public static void Step(int plate, Transform at)
    {
        switch (_ship.Step(plate))
        {
            case Waking.Said.NotYet:
                Tones.PlayAt(at, 61f, 0.7f, 2f);
                ZekiBinaeresMysterium.Notify($"KEIN STROM AUF DIESEM DECK. ZUERST WECKEN: {Parts[_ship.Stage]}.", 7f);
                break;
            case Waking.Said.Next:
                _since[_ship.Stage] = Time.time;
                Tones.PlayAt(at, 46f, 0.8f, 5f);
                ZekiBinaeresMysterium.Notify($"{Parts[plate]} WACH. ALS NÄCHSTES: {Parts[_ship.Stage]}.", 7f);
                break;
            case Waking.Said.Awake:
                _since[_ship.Stage] = Time.time;
                foreach (var tone in _data.tones)
                {
                    Tones.PlayAt(at, tone, 0.6f, 7f);
                    Tones.PlayAt(at, tone * 0.5f, 0.4f, 9f);
                }
                if (_message != null) _message.SetActive(true);
                ZekiBinaeresMysterium.Notify("EDELWEISS WACH. DIE NACHRICHT GEHT HINAUS. SIE STEHT AUF DEM ZWEITEN RECHNER.", 10f);
                ZekiBinaeresMysterium.Reveal(_data.wokenFact);
                break;
        }
    }
}

/// <summary>One of the three plates; once it has done its work it keeps glowing.</summary>
public class ShipPlate : TonePlate
{
    protected override Color Dark => new(0.05f, 0.17f, 0.17f);
    protected override Color Bright => new(0.42f, 0.98f, 0.92f);
    protected override float Pitch => Edelweiss.Tone(Index);
    protected override float Least => Index < Edelweiss.Stage ? 0.8f : 0f;
    protected override void Stepped() => Edelweiss.Step(Index, transform);
}

/// <summary>The lit windows and lines of one part of the ship.</summary>
public class ShipGlow : MonoBehaviour
{
    public int Stage;
    private Material[] _glow;
    private Color[] _colors;
    private float _shown = -1f;

    public void Start()
    {
        _glow = GetComponent<Renderer>().materials.Where(m => m.name.Contains("Bordlicht") && !m.name.Contains("Tot")).ToArray();
        _colors = _glow.Select(m => m.color).ToArray();
    }

    public void Update()
    {
        var shine = Waking.Shine(Edelweiss.Woken(Stage), Time.time - TideHammer.Struck, Edelweiss.Asleep, Edelweiss.Awake);
        if (Mathf.Abs(shine - _shown) < 0.004f) return;
        _shown = shine;
        for (var i = 0; i < _glow.Length; i++) _glow[i].color = new Color(_colors[i].r * shine, _colors[i].g * shine, _colors[i].b * shine, 1f);
    }
}

/// <summary>A lamp aboard.</summary>
public class ShipLamp : MonoBehaviour
{
    public int Stage;
    private Light _light;
    private float _full;

    public void Start()
    {
        _light = GetComponent<Light>();
        _full = _light.intensity;
    }

    public void Update() => _light.intensity = _full * Waking.Shine(Edelweiss.Woken(Stage), Time.time - TideHammer.Struck, Edelweiss.Asleep, Edelweiss.Awake);
}
