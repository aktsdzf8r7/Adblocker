using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// Krume, the easter egg: an asteroid with one flower. The sun sets there once a minute; whoever watches with the flower hears
/// it sing one line of the children's song each time, and after the third it has company.
/// </summary>
public class Flower : MonoBehaviour
{
    private const float Close = 16f;
    /// <summary>0 shut .. 1 wide open; the petals follow it.</summary>
    public static float Open { get; private set; }
    private static KrumeData _data;
    private readonly Dusk _dusk = new();
    private Transform _sun;
    private Light _light;
    private float _start = -99f;
    private int _seen, _note, _last;

    public static void Setup(Placements data) => (_data, Open) = (data.krume, 0f);

    public void Start()
    {
        _sun = GameObject.Find("Sun_Body")?.transform;
        var lamp = new GameObject("ZEKIBM_Bluetenlicht");
        lamp.transform.SetParent(transform, false);
        lamp.transform.localPosition = Vector3.up * 1.3f;
        _light = lamp.AddComponent<Light>();
        _light.type = LightType.Point;
        _light.range = 7f;
        _light.color = new Color(1f, 0.72f, 0.45f);
    }

    public void Update()
    {
        var player = Locator.GetPlayerTransform();
        if (_sun == null || player == null) return;
        var height = Vector3.Dot(transform.up, (_sun.position - transform.position).normalized);
        var watched = (player.position - transform.position).sqrMagnitude < Close * Close;
        var happy = _seen >= _data.sunsets;
        // whoever has watched long enough finds it open for good
        Open = Mathf.MoveTowards(Open, happy ? 1f : Dusk.Open(height), Time.deltaTime * 0.35f);
        _light.intensity = (happy ? 1.3f : 0.7f) * Open * (1f + 0.08f * Mathf.Sin(Time.time * 2.3f));
        if (_dusk.Step(height) && watched) Sing();
        while (_note < _last && Time.time >= _start + (_data.beats[_note] - _data.beats[First(_note)]) * _data.beat)
        {
            Tones.PlayAt(transform, _data.tones[_note], 0.5f, 3f);
            _note++;
        }
    }

    /// <summary>The first note of the line this note is in: a line has 16 beats.</summary>
    private static int First(int note)
    {
        var line = (int)(_data.beats[note] / 16f);
        while (note > 0 && (int)(_data.beats[note - 1] / 16f) == line) note--;
        return note;
    }

    private void Sing()
    {
        var line = _seen % 3;
        _seen++;
        _note = _data.beats.TakeWhile(b => (int)(b / 16f) < line).Count();
        _last = _data.beats.TakeWhile(b => (int)(b / 16f) <= line).Count();
        _start = Time.time + 1f;
        if (_seen == _data.sunsets) ZekiBinaeresMysterium.Notify("DREI SONNENUNTERGÄNGE GESEHEN. DIE BLUME IST NICHT MEHR ALLEIN.", 9f);
    }
}

/// <summary>A petal is placed wide open, along its own z axis; this folds it up around its foot.</summary>
public class Petal : MonoBehaviour
{
    /// <summary>The first seven are the outer ones, the others stand steeper.</summary>
    public int Index;
    private Quaternion _open;

    public void Start() => _open = transform.localRotation;

    public void Update()
    {
        var inner = Index >= 7;
        var sway = 1.5f * Mathf.Sin(Time.time * 0.9f + Index * 1.7f);
        transform.localRotation = _open * Quaternion.Euler(-Mathf.Lerp(inner ? 30f : 58f, 0f, Mathf.SmoothStep(0f, 1f, Flower.Open)) + sway, 0f, 0f);
    }
}

/// <summary>The box with three holes. Something lives in it: when somebody stands close by, it hops.</summary>
public class SheepBox : MonoBehaviour
{
    private const float Close = 4f;
    private Vector3 _rest;
    private Quaternion _turn;
    private float _next, _hop = 9f;
    private int _landed;

    public void Start() => (_rest, _turn, _next) = (transform.localPosition, transform.localRotation, Time.time + 2f);

    public void Update()
    {
        if (_hop < 1f)
        {
            // two small hops
            _hop = Mathf.Min(1f, _hop + Time.deltaTime / 0.7f);
            var up = Mathf.Abs(Mathf.Sin(_hop * Mathf.PI * 2f));
            transform.localPosition = _rest + _turn * Vector3.up * (0.06f * up);
            transform.localRotation = _turn * Quaternion.Euler(0f, 0f, 3.5f * Mathf.Sin(_hop * Mathf.PI * 2f));
            if ((int)(_hop * 2f) <= _landed) return;
            _landed++;
            Tones.PlayAt(transform, 92f, 0.5f, 0.35f);
            return;
        }
        if (Time.time < _next) return;
        var player = Locator.GetPlayerTransform();
        if (player == null || (player.position - transform.position).sqrMagnitude > Close * Close) return;
        (_hop, _landed, _next) = (0f, 0, Time.time + Random.Range(4f, 9f));
    }
}
