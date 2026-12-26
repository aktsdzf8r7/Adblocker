using System.Linq;
using UnityEngine;

namespace ZekiBinaeresMysterium;

/// <summary>
/// The three sisters sing one song on the signalscope. The game starts each signal when it is first heard; this keeps the
/// two voices and the knocking in the same bar, however late one of them joined in.
/// </summary>
public class Sisters : MonoBehaviour
{
    private const float Slack = 0.12f;      // seconds; below that nobody hears it
    private AudioSource[] _voices;
    private float _next;

    public static void Setup(ZekiBinaeresMysterium mod)
    {
        var voices = new[] { ("Schwermut", "ZEKIBM_Klopfen"), ("Stumm", "ZEKIBM_Stimme_Stumm"), ("Zank", "ZEKIBM_Stimme_Zank") }
            .Select(v => mod.NewHorizons.GetPlanet(v.Item1)?.GetComponentsInChildren<AudioSignal>(true).FirstOrDefault(s => s.name == v.Item2)?.GetComponent<AudioSource>())
            .Where(s => s != null).ToArray();
        if (voices.Length < 3) mod.Log($"Nur {voices.Length} von 3 Stimmen gefunden - das Lied ist nicht vollständig.", true);
        new GameObject("ZEKIBM_Schwestern").AddComponent<Sisters>()._voices = voices;
    }

    public void Update()
    {
        if (Time.unscaledTime < _next) return;
        _next = Time.unscaledTime + 0.5f;
        foreach (var v in _voices)
        {
            if (v == null || !v.isPlaying || v.clip == null) continue;
            var length = v.clip.length;
            var wanted = (float)(AudioSettings.dspTime % length);
            var off = Mathf.Abs(v.time - wanted);
            if (Mathf.Min(off, length - off) > Slack) v.time = Mathf.Min(wanted, length - 0.01f);
        }
    }
}
