using System;
using System.Collections.Generic;

namespace ZekiBinaeresMysterium.Logic;

/// <summary>
/// The course of the ash. Left alone it follows the minutes of the loop: nothing until Start, then the stream runs until
/// End, four minutes after the supernova. Once the throttle is released the rest of it passes Speed times as fast.
/// </summary>
public class AshClock
{
    public readonly float Start, End, Speed;
    private float _at = -1f, _from;

    public AshClock(float start, float end, float speed)
    {
        Start = start;
        End = end;
        Speed = speed;
    }

    public bool Released => _at >= 0f;

    /// <summary>Releases the throttle at this minute of the loop. Before Start the waiting time is skipped.</summary>
    public void Release(float minute)
    {
        if (Released) return;
        _from = Math.Min(End, Math.Max(Start, minute));
        _at = minute;
    }

    /// <summary>How far the ash has got (in minutes of its undisturbed course) at a minute of the loop.</summary>
    public float At(float minute) => !Released || minute < _at ? minute : Math.Min(End, _from + (minute - _at) * Speed);

    /// <summary>The minute of the loop in which the last ash has gone.</summary>
    public float Finished => Released ? _at + (End - _from) / Speed : End;

    /// <summary>
    /// A curve given over the undisturbed course as (minute, value) points, turned into one over the minutes of the
    /// loop. Points are joined by straight lines.
    /// </summary>
    public List<(float time, float value)> Curve(IReadOnlyList<(float time, float value)> keys)
    {
        var result = new List<(float, float)>();
        if (!Released)
        {
            result.AddRange(keys);
            return result;
        }
        foreach (var k in keys)
            if (k.time < _at && k.time < _from) result.Add(k);
        // up to this moment the ash lay as it lay; the skipped waiting time changes nothing
        result.Add((_at, Value(keys, Math.Min(_at, _from))));
        if (_from > _at + 0.001f) result.Add((_at + 0.001f, Value(keys, _from)));
        foreach (var k in keys)
            if (k.time > _from) result.Add((_at + (k.time - _from) / Speed, k.value));
        return result;
    }

    /// <summary>How high the ash lies at a minute of the loop, for a curve of [minute, radius] over the undisturbed course.</summary>
    public float Level(float[][] points, float minute)
    {
        var keys = new List<(float, float)>();
        foreach (var p in points) keys.Add((p[0], p[1]));
        return Value(keys, At(minute));
    }

    public static float Value(IReadOnlyList<(float time, float value)> keys, float t)
    {
        if (t <= keys[0].time) return keys[0].value;
        for (var i = 1; i < keys.Count; i++)
        {
            if (t > keys[i].time) continue;
            var (a, b) = (keys[i - 1], keys[i]);
            return a.value + (b.value - a.value) * (t - a.time) / Math.Max(1e-6f, b.time - a.time);
        }
        return keys[keys.Count - 1].value;
    }
}
