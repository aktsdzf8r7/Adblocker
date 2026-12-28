using System;
using UnityEngine;
using ZekiExtraPlanets.Logic;

namespace ZekiExtraPlanets;

/// <summary>
/// The gravity of a body that is not a ball (Logic/Fields.cs). It lies over the ordinary gravity New Horizons gives the
/// body (priority 1 beats 0) and hands on the body's own acceleration, so one keeps up with its orbit.
/// </summary>
public class ShapedGravity : ForceVolume
{
    private IField _field;
    private Transform _body;
    private FieldData _data;

    /// <summary>What is left of gravity right now (Scherbenherz).</summary>
    public float Factor { get; private set; } = 1f;

    public static ShapedGravity Beating;

    public static void PlaceAll(ZekiExtraPlanets mod, Placements data)
    {
        Beating = null;
        foreach (var f in data.fields)
        {
            var planet = mod.NewHorizons.GetPlanet(f.body);
            if (planet == null)
            {
                mod.Log($"Schwerkraft: {f.body} nicht gefunden.", true);
                continue;
            }
            var go = new GameObject("ZEKIEP_Schwerkraft") { layer = LayerMask.NameToLayer("BasicEffectVolume") };
            go.SetActive(false);
            go.transform.SetParent(planet.transform, false);
            var sphere = go.AddComponent<SphereCollider>();
            sphere.isTrigger = true;
            sphere.radius = f.reach;
            go.AddComponent<OWCollider>();
            go.AddComponent<OWTriggerVolume>();
            var g = go.AddComponent<ShapedGravity>();
            g._field = Fields.Make(f.shape, f.gravity, f.a, f.b);
            g._body = planet.transform;
            g._data = f;
            g._attachedBody = planet.GetComponent<OWRigidbody>();
            g._layer = 0;
            g._priority = 1;
            g._alignmentPriority = 1;
            g._inheritable = true;
            if (f.period > 0f) Beating = g;
            go.SetActive(true);
        }
    }

    public void FixedUpdate()
    {
        if (_data == null || _data.period <= 0f) return;
        Factor = Pulse.Factor(Time.timeSinceLevelLoad, _data.period, _data.beat, _data.low);
    }

    public override bool GetAffectsAlignment(OWRigidbody targetBody)
    {
        if (_body == null) return false;
        var p = _body.InverseTransformPoint(targetBody.GetWorldCenterOfMass());
        // feet towards the ground near the body, free further out
        return p.magnitude < _data.reach * 0.55f;
    }

    public override Vector3 CalculateForceAccelerationAtPoint(Vector3 worldPos)
    {
        if (_field == null) return Vector3.zero;
        var p = _body.InverseTransformPoint(worldPos);
        var a = _field.At(new V3(p.x, p.y, p.z));
        return _body.TransformDirection(new Vector3(a.X, a.Y, a.Z)) * Factor;
    }

    public override Vector3 CalculateForceAccelerationOnBody(OWRigidbody targetBody) =>
        CalculateForceAccelerationAtPoint(targetBody.GetWorldCenterOfMass());
}

/// <summary>The heart of Scherbenherz swells while it takes gravity away, and warns before.</summary>
public class HeartBeat : MonoBehaviour
{
    private Vector3 _scale;
    private bool _warned;

    public void Start() => _scale = transform.localScale;

    public void Update()
    {
        var g = ShapedGravity.Beating;
        if (g == null) return;
        var beat = 1f - g.Factor;
        var idle = Mathf.Max(0f, Mathf.Sin(Time.time * 2.4f)) * 0.03f;
        transform.localScale = _scale * (1f + idle + beat * (0.12f + 0.05f * Mathf.Sin(Time.time * 9f)));

        var player = Locator.GetPlayerTransform();
        if (player == null || (player.position - transform.position).magnitude > 320f) return;
        if (beat > 0.05f && !_warned)
        {
            _warned = true;
            ZekiExtraPlanets.Notify("DAS HERZ SCHLÄGT: SCHWERKRAFT SETZT AUS");
            Tones.PlayAt(transform, 62f, 1f, 3f);
        }
        if (beat < 0.01f && _warned)
        {
            _warned = false;
            ZekiExtraPlanets.Notify("SCHWERKRAFT KEHRT ZURÜCK", 3f);
        }
    }
}

/// <summary>An updraft of Sausewind: carries the player (not the ship) along a line, up to a certain speed.</summary>
public class Updraft : ForceVolume
{
    private Vector3 _axis;
    private float _speed;

    public static void PlaceAll(ZekiExtraPlanets mod, Placements data)
    {
        foreach (var w in data.winds)
        {
            var planet = mod.NewHorizons.GetPlanet(w.body);
            if (planet == null) continue;
            var span = w.to.V - w.from.V;
            var go = new GameObject("ZEKIEP_Aufwind") { layer = LayerMask.NameToLayer("BasicEffectVolume") };
            go.SetActive(false);
            go.transform.SetParent(planet.transform, false);
            go.transform.localPosition = (w.from.V + w.to.V) * 0.5f;
            go.transform.localRotation = Quaternion.FromToRotation(Vector3.up, span.normalized);
            var capsule = go.AddComponent<CapsuleCollider>();
            capsule.isTrigger = true;
            capsule.radius = w.radius;
            capsule.height = span.magnitude + w.radius;
            go.AddComponent<OWCollider>();
            go.AddComponent<OWTriggerVolume>();
            var u = go.AddComponent<Updraft>();
            u._axis = Vector3.up;
            u._speed = w.speed;
            u._attachedBody = planet.GetComponent<OWRigidbody>();
            // its own layer, so it adds to the gravity instead of replacing it
            u._layer = 2;
            u._priority = 2;
            u._alignmentPriority = 0;
            u._inheritable = false;
            go.SetActive(true);
        }
    }

    public override bool GetAffectsAlignment(OWRigidbody targetBody) => false;

    public override Vector3 CalculateForceAccelerationAtPoint(Vector3 worldPos) => transform.TransformDirection(_axis) * 18f;

    public override Vector3 CalculateForceAccelerationOnBody(OWRigidbody targetBody)
    {
        if (targetBody != Locator.GetPlayerBody()) return Vector3.zero;
        var along = transform.TransformDirection(_axis);
        var pos = targetBody.GetWorldCenterOfMass();
        var v = targetBody.GetVelocity() - _attachedBody.GetPointVelocity(pos);
        var up = Vector3.Dot(v, along);
        // pushes hard while slow, not at all at full speed, and keeps the player near the middle
        var push = Mathf.Clamp((_speed - up) * 2.2f, 0f, 30f);
        var off = Vector3.ProjectOnPlane(transform.position - pos, along);
        return along * push + off * 0.35f - Vector3.ProjectOnPlane(v, along) * 0.25f;
    }
}
