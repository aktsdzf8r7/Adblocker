using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiExtraPlanets.Logic;

namespace ZekiExtraPlanets;

/// <summary>
/// Klingstein: the crystal in the middle plays a melody again and again and the bells light up with it. Whoever rings
/// the bells in that order (by stepping onto their plates) opens the dome.
/// </summary>
public class BellPuzzle : MonoBehaviour
{
    public static readonly Dictionary<int, BellPlate> Bells = new();
    public static Transform MusicBox;
    public static bool Open;

    private static BellPuzzle _instance;
    private BellData _data;
    private Melody _melody;
    private int _note = -1;
    private float _next;
    private float _quietUntil;

    public static void Setup(ZekiExtraPlanets mod, Placements data)
    {
        Open = false;
        if (data.bells == null) return;
        if (MusicBox == null || data.bells.melody.Any(n => !Bells.ContainsKey(n)))
        {
            mod.Log("Klingstein: Glocken oder Spieluhr fehlen - der Dom steht offen.", true);
            Open = true;
            return;
        }
        _instance = MusicBox.gameObject.AddComponent<BellPuzzle>();
        _instance._data = data.bells;
        _instance._melody = new Melody(data.bells.melody);
        _instance._next = Time.time + 5f;
    }

    public static float Tone(int index) => _instance == null ? 440f : _instance._data.tones[index];

    public static void Rung(int index)
    {
        if (_instance == null) return;
        _instance._quietUntil = Time.time + 9f;   // no melody while someone is playing
        _instance._note = -1;
        if (Open) return;
        if (!_instance._melody.Ring(index)) return;
        Open = true;
        ZekiExtraPlanets.Notify("DER DOM VON KLINGSTEIN ÖFFNET SICH", 6f);
        ZekiExtraPlanets.Reveal(_instance._data.solvedFact);
    }

    public void Update()
    {
        if (Open || Time.time < _next || Time.time < _quietUntil) return;
        var player = Locator.GetPlayerTransform();
        if (player == null || (player.position - transform.position).sqrMagnitude > 120f * 120f)
        {
            _next = Time.time + 2f;
            return;
        }
        _note++;
        if (_note >= _melody.Length)
        {
            _note = -1;
            _next = Time.time + 7f;
            return;
        }
        var n = _melody[_note];
        Tones.PlayAt(transform, _data.tones[n], 0.55f);
        if (Bells.TryGetValue(n, out var bell) && bell != null) bell.Flash();
        _next = Time.time + 0.9f;
    }
}

/// <summary>A bell with a plate in front: rings, swings and lights up.</summary>
public class BellPlate : PlayerTrigger
{
    public int Index;
    public Transform Bell;
    private Light _light;
    private Quaternion _rest;
    private float _rung = -99f, _flash = -99f;

    public void Start()
    {
        _rest = Bell.localRotation;
        var go = new GameObject("ZEKIEP_Glockenlicht");
        go.transform.SetParent(Bell, false);
        go.transform.localPosition = Vector3.down * 3f;   // the bell hangs from its origin
        _light = go.AddComponent<Light>();
        _light.type = LightType.Point;
        _light.range = 26f;
        _light.color = Color.HSVToRGB(0.5f + 0.09f * Index, 0.55f, 1f);
        _light.intensity = 0f;
    }

    protected override void OnPlayer()
    {
        if (Time.time - _rung < 0.5f) return;
        _rung = Time.time;
        Flash();
        Tones.PlayAt(transform, BellPuzzle.Tone(Index), 0.8f);
        BellPuzzle.Rung(Index);
    }

    public void Flash() => _flash = Time.time;

    public void Update()
    {
        if (_light != null) _light.intensity = 3.2f * Mathf.Exp(-(Time.time - _flash) * 1.8f);
        var t = Time.time - _rung;
        if (t < 4f) Bell.localRotation = _rest * Quaternion.Euler(Mathf.Sin(t * 7f) * 1.6f * Mathf.Exp(-t), 0f, 0f);
    }
}

/// <summary>One of the crystal leaves that close the dome; hinged at its foot.</summary>
public class DomeLeaf : MonoBehaviour
{
    private Quaternion _closed;
    private float _open;

    public void Start() => _closed = transform.localRotation;

    public void Update()
    {
        if (!BellPuzzle.Open || _open >= 1f) return;
        _open = Mathf.Min(1f, _open + Time.deltaTime / 6f);
        transform.localRotation = _closed * Quaternion.Euler(62f * Mathf.SmoothStep(0f, 1f, _open), 0f, 0f);
    }
}
