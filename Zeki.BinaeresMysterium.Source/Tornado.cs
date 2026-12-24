using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// A tornado on Schwermut's core: a swaying funnel of the giant's own gas, dust that it draws in over the ground, lumps of
/// iron that it whirls around. The great storm's lower end is one of them; its funnel is the shaft that Storm draws.
/// </summary>
public class Tornado
{
    private const int Around = 26, Steps = 22, Dust = 44;
    private static readonly (string name, float wide, float turn, float tiles, float tone, float alpha)[] Skins =
        { ("Tornadokern", 0.72f, 1.5f, 1f, 0.22f, 1f), ("Tornado", 1f, 1f, 2f, 1.20f, 1f), ("Tornadoschleier", 1.34f, 0.62f, 1f, 1.45f, 0.6f) };

    private class Skin
    {
        public MeshRenderer Renderer;
        public Mesh Mesh;
        public readonly Vector3[] Points = new Vector3[(Around + 1) * (Steps + 1)];
        public readonly Color[] Colors = new Color[(Around + 1) * (Steps + 1)];
    }

    public readonly TornadoData Data;
    /// <summary>Where it stands, in the frame of the planet, and the height of the ground there.</summary>
    public Vector3 Axis { get; private set; }
    public float Ground { get; private set; }

    private readonly GasGiant _giant;
    private readonly GasData _g;
    private readonly int _which;
    private readonly Vector3 _home;
    private readonly Transform _root, _planet;
    private readonly List<Skin> _skins = new();
    private readonly MeshRenderer _dustRenderer;
    private readonly Mesh _dust;
    private readonly Vector3[] _dustQuad = new Vector3[4 * Dust];
    private readonly Color[] _dustColors = new Color[4 * Dust];
    private readonly GameObject[] _debris;
    private float _angle, _nextGround;
    private bool _grounded;

    public Tornado(ZekiBinaeresMysterium mod, GasGiant giant, GasData g, int which, Transform parent, Texture2D wall, Texture2D wisp)
    {
        (_giant, _g, _which, Data, _planet) = (giant, g, which, g.tornadoes[which], giant.transform);
        _home = Axis = Data.axis.V.normalized;
        Ground = g.storm.end;
        _root = new GameObject("ZEKIBM_Tornado_" + which).transform;
        _root.SetParent(parent, false);
        if (Data.calm <= 0f)
            foreach (var s in Skins)
            {
                var skin = new Skin();
                var uv = new Vector2[skin.Points.Length];
                var t = new List<int>();
                for (var y = 0; y <= Steps; y++)
                for (var x = 0; x <= Around; x++)
                {
                    var i = y * (Around + 1) + x;
                    uv[i] = new Vector2((float)x / Around * s.tiles, (float)y / Steps * 1.4f);
                    if (y < Steps && x < Around) t.AddRange(new[] { i, i + Around + 1, i + 1, i + 1, i + Around + 1, i + Around + 2 });
                }
                skin.Mesh = new Mesh { name = "ZEKIBM_" + s.name, vertices = skin.Points, uv = uv, triangles = t.ToArray() };
                skin.Mesh.MarkDynamic();
                skin.Renderer = giant.Part(s.name, skin.Mesh, GasGiant.Paint(wall, GasGiant.GasQueue), _root);
                _skins.Add(skin);
            }
        _dustRenderer = giant.Part("Tornadostaub", _dust = GasGiant.Quads(Dust), GasGiant.Paint(wisp, GasGiant.GasQueue), _root);
        _debris = Enumerable.Range(0, Data.debris).Select(i =>
            ModelPlacer.Build(mod, g.ring.rocks[i % g.ring.rocks.Length], "ZEKIBM_Tornadobrocken", _root, Vector3.zero, Quaternion.identity, Mathf.Lerp(0.16f, 0.62f, Mathf.Pow(Whirl.Hash(which, i, 1), 2f)))).Where(o => o != null).ToArray();
        // New Horizons has made its sound; it wanders with the tornado
        var sound = giant.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "ZEKIBM_Tornadoklang_" + which);
        if (sound != null)
        {
            sound.SetParent(_root, false);
            sound.localPosition = Vector3.up * 12f;
        }
        else mod.Log($"Tornado {which} hat keinen Ton.", true);
        Move(false);
    }

    /// <summary>Radius of the funnel h metres above the ground.</summary>
    public float Funnel(float h) => Data.calm > 0f
        ? Whirl.Shaft(Ground + h, _g.storm.bottom, _g.cloud, _g.storm.shaftBottom, _g.storm.shaftTop, _g.storm.foot, _g.storm.end)
        : Twister.Funnel(h, Data.foot, Data.top, Data.tall);

    /// <summary>Wanders over the core and follows the ground.</summary>
    public void Move(bool near)
    {
        if (Data.wander > 0f)
        {
            var (x, z) = Twister.Wander(Time.time, Data.wander, Data.period, _which);
            Axis = Quaternion.FromToRotation(Vector3.up, _home) * (Quaternion.Euler(x, 0f, z) * Vector3.up);
        }
        // the great one stands still on level ground, where the wind gauge would be in the way
        if (near && Data.calm <= 0f && Time.time >= _nextGround)
        {
            _nextGround = Time.time + 0.25f;
            var from = _planet.TransformPoint(Axis * 175f);
            if (Physics.Raycast(from, -_planet.TransformDirection(Axis), out var hit, 75f, OWLayerMask.groundMask))
            {
                var ground = 175f - hit.distance;
                Ground = _grounded ? Mathf.Lerp(Ground, ground, 0.35f) : ground;
                _grounded = true;
            }
        }
        _root.localPosition = Axis * Ground;
        _root.localRotation = Quaternion.FromToRotation(Vector3.up, Axis);
    }

    /// <summary>The funnel leans and sways, more the higher up.</summary>
    private Vector3 Sway(float h) => new Vector3(Mathf.Sin(h / 61f - Time.time * 0.9f + _which), 0f, Mathf.Cos(h / 83f - Time.time * 0.7f + _which * 2f)) * (h * 0.09f * Gas.Smooth(0f, 60f, h));

    public void Show(Vector3 eye, float r, bool inside, Transform camera)
    {
        eye = Quaternion.Inverse(_root.localRotation) * (eye - _root.localPosition);
        var on = inside && eye.magnitude < 900f;
        if (_root.gameObject.activeSelf != on) _root.gameObject.SetActive(on);
        if (!on) return;
        _angle = (_angle + Data.spin * Time.deltaTime) % 36000f;
        // seen a bit further than the gas around it: one has to be able to get out of its way
        var reach = Gas.Sight(r, _g.core, _g.cloud, _g.sightCore, _g.sight) * 1.5f;
        for (var k = 0; k < _skins.Count; k++) Funnel(_skins[k], k, eye, reach);
        Whirled(eye, reach);
        Drawn(eye, reach, _root.InverseTransformDirection(camera.right), _root.InverseTransformDirection(camera.up));
    }

    private Color Lit(float r, float tone, float seen)
    {
        var c = Color.Lerp(_giant.Tone(r) * 0.8f, _giant.Tone(r) * tone, seen);
        return _giant.Vertex(Color.Lerp(c, new Color(0.72f, 0.76f, 0.9f), _giant.FlashNow * 0.4f * seen));
    }

    private void Funnel(Skin skin, int k, Vector3 eye, float reach)
    {
        var s = Skins[k];
        for (var y = 0; y <= Steps; y++)
        {
            var share = (float)y / Steps;
            var h = Data.tall * share * Mathf.Sqrt(share) - 4f;
            var centre = Sway(h);
            var wide = Funnel(h) * s.wide;
            var fade = s.alpha * (1f - Gas.Smooth(0.62f, 1f, share)) * (k == 2 ? Gas.Smooth(0f, 0.12f, share) : 1f);
            for (var x = 0; x <= Around; x++)
            {
                var i = y * (Around + 1) + x;
                var b = 2f * Mathf.PI * x / Around + _angle * s.turn * Mathf.Deg2Rad;
                // not quite round
                var w = wide * (1f + 0.10f * Mathf.Sin(3f * b + h * 0.05f) + 0.06f * Mathf.Sin(5f * b - Time.time * 3f));
                var p = skin.Points[i] = centre + new Vector3(Mathf.Cos(b) * w, h, Mathf.Sin(b) * w);
                var far = (p - eye).magnitude;
                var seen = Mathf.Exp(-far / reach);
                var c = Lit(Ground + h, s.tone * (0.85f + 0.5f * share), seen);
                // soft edges: gas, not a pipe
                var edge = Gas.Smooth(0f, k == 0 ? 0.45f : 0.5f, Mathf.Abs(Vector3.Dot(new Vector3(Mathf.Cos(b), 0f, Mathf.Sin(b)), (eye - p) / Mathf.Max(far, 0.01f))));
                c.a = fade * edge * seen * Gas.Smooth(1.5f, 9f, far);
                skin.Colors[i] = c;
            }
            // the seam: exactly the same place
            skin.Points[y * (Around + 1) + Around] = skin.Points[y * (Around + 1)];
        }
        skin.Mesh.vertices = skin.Points;
        skin.Mesh.colors = skin.Colors;
        skin.Mesh.bounds = new Bounds(Vector3.up * Data.tall * 0.5f, Vector3.one * Data.tall * 1.6f);
        // the further one first, all of them after the fog behind them
        skin.Renderer.sortingOrder = Order(eye) + k;
    }

    private static int Order(Vector3 eye) => eye.magnitude > 180f ? -9 : -6;

    /// <summary>Lumps of iron on their way around the funnel.</summary>
    private void Whirled(Vector3 eye, float reach)
    {
        for (var i = 0; i < _debris.Length; i++)
        {
            float a = Whirl.Hash(_which, i, 2), b = Whirl.Hash(_which, i, 3), c = Whirl.Hash(_which, i, 4);
            var h = 2f + 0.16f * Mathf.Min(Data.tall, 260f) * (0.5f + 0.5f * Mathf.Sin(Time.time * (0.35f + 0.4f * b) + 6.3f * a));
            var angle = 6.283f * c + _angle * (0.9f + 0.5f * b) * Mathf.Deg2Rad;
            var w = Funnel(h) * (1.1f + 0.35f * a) + 0.6f;
            var p = (Data.calm > 0f ? Vector3.zero : Sway(h)) + new Vector3(Mathf.Cos(angle) * w, h, Mathf.Sin(angle) * w);
            var on = (p - eye).magnitude < reach * 0.8f;
            if (_debris[i].activeSelf != on) _debris[i].SetActive(on);
            if (!on) continue;
            _debris[i].transform.localPosition = p;
            _debris[i].transform.localRotation = Quaternion.AngleAxis(Time.time * (90f + 160f * a), new Vector3(a - 0.5f, b - 0.4f, c - 0.5f).normalized);
        }
    }

    /// <summary>Dust that runs over the ground towards the funnel and up into it: it shows how far the pull reaches.</summary>
    private void Drawn(Vector3 eye, float reach, Vector3 right, Vector3 up)
    {
        var way = Mathf.Sign(Data.spin);
        for (var i = 0; i < Dust; i++)
        {
            float a = Whirl.Hash(_which, i, 5), b = Whirl.Hash(_which, i, 6);
            var u = (a + Time.time * (0.11f + 0.05f * b)) % 1f;
            var foot = Funnel(0f);
            var off = foot * 1.05f + Data.reach * 0.8f * Mathf.Pow(1f - u, 1.6f);
            var angle = 6.283f * b + way * 5.5f * u * u;
            // follows the bend of the small world
            var p = new Vector3(Mathf.Cos(angle) * off, 1.2f + 9f * Mathf.Pow(u, 5f) - off * off / (2f * Ground), Mathf.Sin(angle) * off);
            var size = Mathf.Lerp(7.5f, 4.5f, u) * (0.7f + 0.6f * b) * Mathf.Clamp(foot / 7f, 0.8f, 1.7f);
            var turn = 6.283f * a + way * Time.time * 0.8f;
            var q = (right * Mathf.Cos(turn) + up * Mathf.Sin(turn)) * size;
            var s = (up * Mathf.Cos(turn) - right * Mathf.Sin(turn)) * (size * 0.6f);
            (_dustQuad[4 * i], _dustQuad[4 * i + 1], _dustQuad[4 * i + 2], _dustQuad[4 * i + 3]) = (p - q - s, p + q - s, p + q + s, p - q + s);
            var far = (p - eye).magnitude;
            var seen = Mathf.Exp(-far / reach);
            var c = Lit(Ground, 1.45f, seen);
            c.a = 0.85f * Mathf.Sin(Mathf.PI * Mathf.Min(u * 1.05f, 1f)) * seen * Gas.Smooth(3f, 14f, far);
            _dustColors[4 * i] = _dustColors[4 * i + 1] = _dustColors[4 * i + 2] = _dustColors[4 * i + 3] = c;
        }
        _dust.vertices = _dustQuad;
        _dust.colors = _dustColors;
        _dust.bounds = new Bounds(Vector3.zero, Vector3.one * (Data.reach + Data.foot) * 4f);
        _dustRenderer.sortingOrder = -1;
    }
}

/// <summary>
/// What the tornadoes do to whoever comes near: draw in, whirl around, throw away. One volume around the core for all of
/// them, because a thrown body must not fall into the next one, and because the gas below catches it again.
/// </summary>
public class TornadoWind : ForceVolume
{
    private enum Phase { Free, Held, Thrown, Falling }

    private class State
    {
        public Phase Phase;
        public Tornado By;
        public float Since;
        public Vector3 Way;
    }

    private const float Radius = 1500f;
    private Tornado[] _all;
    private readonly Dictionary<OWRigidbody, State> _states = new();

    public static void Setup(GameObject planet, Tornado[] all)
    {
        var go = new GameObject("ZEKIBM_Tornadowind") { layer = LayerMask.NameToLayer("BasicEffectVolume") };
        go.SetActive(false);
        go.transform.SetParent(planet.transform, false);
        var sphere = go.AddComponent<SphereCollider>();
        sphere.isTrigger = true;
        sphere.radius = Radius;
        go.AddComponent<OWCollider>();
        go.AddComponent<OWTriggerVolume>();
        var w = go.AddComponent<TornadoWind>();
        w._all = all;
        w._attachedBody = planet.GetComponent<OWRigidbody>();
        // the same layer and rank as the storm's wind: both add to the gravity
        w._layer = 2;
        w._priority = 2;
        w._alignmentPriority = 0;
        w._inheritable = false;
        go.SetActive(true);
    }

    public override bool GetAffectsAlignment(OWRigidbody targetBody) => false;

    public override Vector3 CalculateForceAccelerationAtPoint(Vector3 worldPos) => Vector3.zero;

    public override Vector3 CalculateForceAccelerationOnBody(OWRigidbody targetBody)
    {
        var planet = _attachedBody.transform;
        var at = targetBody.GetWorldCenterOfMass();
        var p = planet.InverseTransformPoint(at);
        var v = planet.InverseTransformDirection(targetBody.GetVelocity() - _attachedBody.GetPointVelocity(at));
        if (!_states.TryGetValue(targetBody, out var s)) _states[targetBody] = s = new State();
        return planet.TransformDirection(Push(targetBody, s, p, v));
    }

    private Vector3 Push(OWRigidbody body, State s, Vector3 p, Vector3 v)
    {
        var time = Time.fixedTime - s.Since;
        if (s.Phase == Phase.Held)
        {
            var (off, h) = Place(s.By, p);
            var out_ = off.normalized;
            var d = s.By.Data;
            var around = Vector3.Cross(s.By.Axis, out_) * Mathf.Sign(d.spin);
            if (time < d.hold)
            {
                // once around, faster and faster, on the funnel's skin
                var speed = Mathf.Lerp(16f, 38f, time / d.hold);
                var wish = around * speed + s.By.Axis * 11f + out_ * ((s.By.Funnel(h) + 1f - off.magnitude) * 3f) - out_ * (speed * speed / Mathf.Max(6f, off.magnitude) * 0.1f);
                return Vector3.ClampMagnitude((wish - v) * 6f, 80f);
            }
            (s.Phase, s.Since) = (Phase.Thrown, Time.fixedTime);
            s.Way = (s.By.Axis * Twister.ThrowUp + (out_ * 0.8f + around * 0.6f) * Mathf.Sqrt(1f - Twister.ThrowUp * Twister.ThrowUp)).normalized;
            if (ReferenceEquals(body, Locator.GetPlayerBody()) || PlayerState.IsInsideShip() && ReferenceEquals(body, Locator.GetShipBody()))
                ZekiBinaeresMysterium.Reveal(d.fact);
            time = 0f;
        }
        if (s.Phase == Phase.Thrown)
        {
            if (time < Twister.ThrowTime) return Vector3.ClampMagnitude((s.Way * s.By.Data.throwSpeed - v) * 7f, 150f);
            s.Phase = Phase.Falling;
        }
        var push = Vector3.zero;
        if (s.Phase == Phase.Falling)
        {
            // the thick gas over the core catches what was thrown
            var up = p.normalized;
            var falling = -Vector3.Dot(v, up);
            var most = Twister.FallSpeed(p.magnitude - s.By.Ground);
            if (falling > most) push += up * Mathf.Min((falling - most) * 4f, 60f);
            if (time < Twister.Rest) return push;
            if (time > 6f * Twister.Rest || v.sqrMagnitude < 4f) s.Phase = Phase.Free;
        }
        foreach (var t in _all)
        {
            if (Vector3.Dot(p, t.Axis) <= 0f) continue;
            var (off, h) = Place(t, p);
            var d = t.Data;
            var (share, funnel, distance) = (Twister.Aloft(h, d.tall), t.Funnel(h), off.magnitude);
            if (share <= 0f || distance > funnel + d.reach) continue;
            if (Twister.Grips(distance, h, funnel, d.tall, d.calm))
            {
                (s.Phase, s.By, s.Since) = (Phase.Held, t, Time.fixedTime);
                return push;
            }
            var pull = share * Twister.Pull(distance, funnel, d.reach, d.calm);
            if (pull <= 0f || distance < 0.5f) continue;
            var outward = off / distance;
            // lifts off the ground what stands close by; whoever turns back early gets away
            push += (-outward * 13f + Vector3.Cross(t.Axis, outward) * (6f * Mathf.Sign(d.spin)) + t.Axis * (15f * pull * pull)) * pull;
        }
        return push;
    }

    private static (Vector3 off, float h) Place(Tornado t, Vector3 p)
    {
        var along = Vector3.Dot(p, t.Axis);
        return (p - t.Axis * along, along - t.Ground);
    }
}
