using System.Collections.Generic;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// The storm over the place where the third sibling fell into Schwermut. From outside: a disc of cloud arms that rises to a
/// wall around a dark eye, a veil that races above it, lightning in the wall. Inside: a clear shaft with a turning wall that
/// leads down to the core, where it stands as the greatest of the tornadoes (see Tornado). GasGiant calls Show() every frame. The wind is in StormWind.
/// </summary>
public class Storm
{
    private const int Around = 96, Steps = 36;              // the disc
    private const int TubeAround = 48, TubeSteps = 56;      // the shaft
    private const float Seam = 10f;                         // the shaft begins just below the clouds

    private class Layer
    {
        public MeshRenderer Renderer;
        public Mesh Mesh;
        public Vector3[] Points, Normals;
        public float[] Alpha, Haze;
        public Color[] Colors;
        public float Speed, Angle, Tone;
    }

    private readonly GasGiant _giant;
    private readonly GasData _g;
    private readonly StormData _d;
    private readonly Vector3 _axis;
    private readonly Quaternion _upright;
    private readonly Transform _root;
    private readonly List<Layer> _discs = new(), _tubes = new();
    private readonly Layer _sky, _depth;
    private int _turn;
    private float _flash, _nextFlash, _flashAngle;

    public Storm(GasGiant giant, GasData g, Transform parent, Texture2D disc, Texture2D veil, Texture2D wall, Texture2D gas)
    {
        (_giant, _g, _d) = (giant, g, g.storm);
        _axis = _d.axis.V.normalized;
        _upright = Quaternion.FromToRotation(Vector3.up, _axis);
        _root = new GameObject("ZEKIBM_Sturm").transform;
        _root.SetParent(parent, false);
        disc.wrapModeV = veil.wrapModeV = TextureWrapMode.Clamp;
        _discs.Add(Disc("Sturmwolken", disc, 0f, 1f, _d.spin, 1.12f));
        _discs.Add(Disc("Sturmschleier", veil, 75f, 1f, _d.spin * 1.9f, 1.3f));
        // everything turns the same way, so that the arms trail behind
        var way = Mathf.Sign(_d.spin);
        _tubes.Add(Tube("Sturmdunkel", Texture2D.whiteTexture, 1.22f, 0f, 1f, 0.42f));       // no gaps to the gas outside
        _tubes.Add(Tube("Sturmwand", wall, 1.10f, 5f * way, 3f, 0.72f));
        _tubes.Add(Tube("Sturmwandschleier", wall, 0.98f, 9f * way, 2f, 1.05f));
        _sky = Cap("Sturmhimmel", gas, _g.cloud - 290f);
        _depth = Cap("Sturmgrund", Texture2D.whiteTexture, _d.end + 60f);
    }

    private Layer Make(string name, Texture2D picture, Mesh mesh, int queue, float speed, float tone)
    {
        mesh.name = "ZEKIBM_" + name;
        mesh.MarkDynamic();
        mesh.RecalculateBounds();
        return new Layer
        {
            Renderer = _giant.Part(name, mesh, GasGiant.Paint(picture, queue), _root), Mesh = mesh, Points = mesh.vertices, Normals = mesh.normals,
            Colors = new Color[mesh.vertexCount], Alpha = new float[mesh.vertexCount], Speed = speed, Tone = tone
        };
    }

    private static int[] Grid(int rows, int columns)
    {
        var t = new List<int>();
        for (var y = 0; y < rows; y++)
        for (var x = 0; x < columns; x++)
        {
            var i = y * (columns + 1) + x;
            t.AddRange(new[] { i, i + columns + 1, i + 1, i + 1, i + columns + 1, i + columns + 2 });
        }
        return t.ToArray();
    }

    private float Top(float off) => _g.cloud + Whirl.Height(off, _d.eye, _d.wall, _d.radius, _d.height);

    private Layer Disc(string name, Texture2D picture, float lift, float tiles, float speed, float tone)
    {
        int n = (Steps + 1) * (Around + 1), i = 0;
        var (v, normals, uv, alpha) = (new Vector3[n], new Vector3[n], new Vector2[n], new float[n]);
        for (var y = 0; y <= Steps; y++)
        {
            // rings close together at the wall, where it is steep
            var s = (float)y / Steps;
            var off = _d.radius * (0.55f * s + 0.45f * s * s);
            float r = Top(off) + lift * (0.15f + 0.85f * Gas.Smooth(_d.eye, _d.wall, off)), a = off / _g.cloud, slope = (Top(off + 8f) - Top(off - 8f)) / 16f;
            for (var x = 0; x <= Around; x++, i++)
            {
                var b = 2f * Mathf.PI * x / Around;
                var side = new Vector3(Mathf.Cos(b), 0f, Mathf.Sin(b));
                var up = side * Mathf.Sin(a) + Vector3.up * Mathf.Cos(a);
                v[i] = up * r;
                normals[i] = (up - (side * Mathf.Cos(a) - Vector3.up * Mathf.Sin(a)) * slope).normalized;
                uv[i] = new Vector2((float)x / Around * tiles, Mathf.Clamp(off / _d.radius, 0.002f, 0.998f));
                alpha[i] = 1f - Gas.Smooth(0.94f, 1f, off / _d.radius);
            }
        }
        var layer = Make(name, picture, new Mesh { vertices = v, normals = normals, uv = uv, triangles = Grid(Steps, Around) }, GasGiant.GasQueue, speed, tone);
        layer.Alpha = alpha;
        // it is drawn over the lower haze of the giant: what of that haze lies above each point has to be mixed in by hand
        layer.Haze = new float[n];
        for (i = 0; i < n; i++)
        {
            var through = 1f;
            foreach (var h in _g.haze)
                if (h < 430f) through *= 1f - 0.72f * Gas.HazeAlpha(h, _g.hazeScale, _g.hazeStrength) * (1f - Gas.Smooth(h - 60f, h + 60f, v[i].magnitude - _g.cloud));
            layer.Haze[i] = 1f - through;
        }
        return layer;
    }

    private float Shaft(float r) => Whirl.Shaft(r, _d.bottom, _g.cloud, _d.shaftBottom, _d.shaftTop, _d.foot, _d.end);

    private Layer Tube(string name, Texture2D picture, float wide, float speed, float tiles, float tone)
    {
        int n = (TubeSteps + 1) * (TubeAround + 1), i = 0;
        var (v, uv) = (new Vector3[n], new Vector2[n]);
        float run = 0f, last = _d.end - 4f;       // up along the wall in turns of the picture: as wide as high everywhere
        for (var y = 0; y <= TubeSteps; y++)
        {
            // steps close together near the core, where one stands right beside the wall
            var r = Mathf.Lerp(_d.end - 4f, _g.cloud - Seam, Mathf.Pow((float)y / TubeSteps, 2.4f));
            run += (r - last) * tiles / (2f * Mathf.PI * Shaft(0.5f * (r + last)));
            last = r;
            for (var x = 0; x <= TubeAround; x++, i++)
            {
                var b = 2f * Mathf.PI * x / TubeAround;
                v[i] = new Vector3(Mathf.Cos(b) * Shaft(r) * wide, r, Mathf.Sin(b) * Shaft(r) * wide);
                uv[i] = new Vector2((float)x / TubeAround * tiles, run * 0.6f);
            }
        }
        return Make(name, picture, new Mesh { vertices = v, normals = new Vector3[n], uv = uv, triangles = Grid(TubeSteps, TubeAround) }, GasGiant.GasQueue, speed, tone);
    }

    /// <summary>Daylight at the upper end of the shaft, darkness at the lower one.</summary>
    private Layer Cap(string name, Texture2D picture, float r)
    {
        var v = new Vector3[TubeAround + 2];
        var uv = new Vector2[TubeAround + 2];
        var t = new int[TubeAround * 3];
        uv[0] = Vector2.one * 0.5f;
        v[0] = Vector3.up * r;
        for (var x = 0; x <= TubeAround; x++)
        {
            var b = 2f * Mathf.PI * x / TubeAround;
            v[x + 1] = new Vector3(Mathf.Cos(b) * Shaft(r) * 1.12f, r, Mathf.Sin(b) * Shaft(r) * 1.12f);
            uv[x + 1] = new Vector2(0.5f + 0.35f * Mathf.Cos(b), 0.5f + 0.35f * Mathf.Sin(b));
            if (x < TubeAround) (t[3 * x], t[3 * x + 1], t[3 * x + 2]) = (0, x + 1, x + 2);
        }
        return Make(name, picture, new Mesh { vertices = v, normals = new Vector3[v.Length], uv = uv, triangles = t }, GasGiant.GasQueue, 0f, 1f);
    }

    /// <summary>How clear the air is around the camera (1: in the eye).</summary>
    public float Clear(Vector3 eye)
    {
        var along = Vector3.Dot(eye, _axis);
        if (along <= 0f) return 0f;
        var r = eye.magnitude;
        return Whirl.Clear((eye - _axis * along).magnitude / Shaft(r));
    }

    public void Show(Vector3 eye, float r, bool outside, bool inside, Vector3 sun, float clear)
    {
        // seen from behind the giant there is nothing to draw
        outside &= Vector3.Angle(eye, _axis) < 150f;
        Lightning(outside);
        for (var k = 0; k < _discs.Count; k++)
        {
            var l = _discs[k];
            if (l.Renderer.enabled != outside) l.Renderer.enabled = outside;
            if (!outside) continue;
            Turn(l);
            // between the haze below and the haze above its clouds
            l.Renderer.sortingOrder = -(int)(Mathf.Abs(r - _g.cloud - 430f - 30f * k) / 10f) - 10;
            if (_turn++ % 2 == 0 || _flash > 0.02f) Light(l, eye, sun, k);
        }
        var near = inside && Vector3.Dot(eye, _axis) > 0f && Vector3.Cross(eye, _axis).magnitude < 1500f;
        foreach (var l in _tubes) Wall(l, eye, r, near, sun, clear);
        End(_sky, near && r < _g.cloud - 300f, eye, _giant.Tone(_g.cloud) * (1.75f * Gas.Day(Vector3.Dot(_axis, sun))), 60f, 420f, clear);
        End(_depth, near && r > _d.end + 200f, eye, _giant.Tone(_d.bottom) * 0.35f, 250f, 1300f, clear);
    }

    private void Turn(Layer l)
    {
        l.Angle = (l.Angle + l.Speed * Time.deltaTime) % 360f;
        l.Renderer.transform.localRotation = _upright * Quaternion.AngleAxis(l.Angle, Vector3.up);
    }

    /// <summary>Lightning in the wall around the eye, seen from far out.</summary>
    private void Lightning(bool on)
    {
        _flash *= Mathf.Exp(-Time.deltaTime * 6f);
        if (!on || Time.time < _nextFlash) return;
        if (_nextFlash > 0f) _flash = Random.Range(0.5f, 1f);
        if (Random.value < 0.6f) _flashAngle = Random.Range(0f, 2f * Mathf.PI);
        _nextFlash = Time.time + (Random.value < 0.45f ? Random.Range(0.08f, 0.25f) : Random.Range(2.5f, 9f));
    }

    private void Light(Layer l, Vector3 eye, Vector3 sun, int layer)
    {
        var turn = l.Renderer.transform.localRotation;
        var back = Quaternion.Inverse(turn);
        (eye, sun) = (back * eye, back * sun);
        var tone = _giant.Tone(_g.cloud) * l.Tone;
        var below = 1f - Gas.Smooth(_g.cloud - 40f, _g.cloud + 80f, eye.magnitude);
        var inner = 12 * (Around + 1);      // the rings of points within the wall
        var angle = _flashAngle + l.Angle * Mathf.Deg2Rad;
        var strike = new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * (_d.wall * 1.15f) + Vector3.up * Top(_d.wall);
        for (var i = 0; i < l.Points.Length; i++)
        {
            var p = l.Points[i];
            var up = p.normalized;
            // the slopes catch the light, the giant's own night lies over all of it
            var c = tone * (Gas.Day(Vector3.Dot(up, sun)) * (0.45f + 0.75f * Gas.Day(Vector3.Dot(l.Normals[i], sun) * 1.5f)));
            if (_flash > 0.02f) c = Color.Lerp(c, new Color(0.86f, 0.9f, 1f), _flash * Mathf.Exp(-(p - strike).sqrMagnitude / 270000f));
            c = Color.Lerp(c, _giant.Tone(_g.cloud) * Gas.Day(Vector3.Dot(up, sun)), l.Haze[i] * Gas.Smooth(0f, 1500f, (eye - p).magnitude));
            c = _giant.Vertex(c);
            // melts away in front of the camera, and from below the eye is open
            var a = l.Alpha[i] * Gas.Smooth(20f, layer > 0 ? 500f : 160f, (eye - p).magnitude);
            if (below > 0f && i < inner) a *= 1f - below;
            c.a = a;
            l.Colors[i] = c;
        }
        l.Mesh.colors = l.Colors;
    }

    /// <summary>The wall of the shaft: from inside one sees far along it, from the gas around it only what is near.</summary>
    private void Wall(Layer l, Vector3 eye, float r, bool on, Vector3 sun, float clear)
    {
        if (l.Renderer.enabled != on) l.Renderer.enabled = on;
        if (!on) return;
        Turn(l);
        eye = Quaternion.Inverse(l.Renderer.transform.localRotation) * eye;
        bool veil = l == _tubes[_tubes.Count - 1], dark = l == _tubes[0];
        var reach = Mathf.Lerp(_g.sight * 1.2f, _d.sight, clear);
        var day = Gas.Day(Vector3.Dot(_axis, sun));
        var melt = Mathf.Lerp(12f, 140f, Gas.Smooth(300f, _d.bottom, r));        // near the ground the wall is close and has to be seen
        for (var y = 0; y <= TubeSteps; y++)
        {
            var i = y * (TubeAround + 1);
            var depth = l.Points[i].y;
            // daylight falls in from above
            var tone = _giant.Tone(depth) * (l.Tone * (0.55f + 1.15f * day * Gas.Smooth(_g.cloud * 0.35f, _g.cloud, depth) + 0.45f * (1f - Gas.Smooth(300f, 1800f, depth))));
            var fog = _giant.Tone(depth) * 0.8f;
            tone = Color.Lerp(tone, new Color(0.72f, 0.76f, 0.9f), _giant.FlashNow * 0.45f * Mathf.Exp(-Mathf.Abs(depth - r) / 900f));
            for (var x = 0; x <= TubeAround; x++, i++)
            {
                var far = (l.Points[i] - eye).magnitude;
                var seen = Mathf.Exp(-far / reach);
                var c = _giant.Vertex(Color.Lerp(fog, tone, seen));
                // outside the shaft the gas itself hides it; right in front of the eyes it melts away
                if (dark) seen *= Mathf.Lerp(0.75f, 1f, clear);
                // from outside its edges are soft
                var edge = Mathf.Lerp(Gas.Smooth(0f, 0.55f, Mathf.Abs(Vector3.Dot(new Vector3(l.Points[i].x, 0f, l.Points[i].z).normalized, (eye - l.Points[i]).normalized))), 1f, clear);
                c.a = edge * Mathf.Lerp(seen, veil ? 0.35f + 0.65f * seen : 1f, clear) * Gas.Smooth(melt * 0.1f, melt, far);
                l.Colors[i] = c;
            }
        }
        l.Mesh.colors = l.Colors;
        l.Renderer.sortingOrder = _tubes.IndexOf(l) - 4;
    }

    private void End(Layer l, bool on, Vector3 eye, Color tone, float near, float full, float clear)
    {
        on &= clear > 0.01f;
        if (l.Renderer.enabled != on) l.Renderer.enabled = on;
        if (!on) return;
        l.Renderer.transform.localRotation = _upright;
        l.Renderer.sortingOrder = -5;
        var c = _giant.Vertex(tone);
        c.a = clear * Gas.Smooth(near, full, Mathf.Abs(Vector3.Dot(eye, _axis) - l.Points[0].y));
        l.Colors[0] = c;
        var rim = _giant.Vertex(tone * 0.5f);       // melts into the wall
        rim.a = c.a;
        for (var i = 1; i < l.Colors.Length; i++) l.Colors[i] = rim;
        l.Mesh.colors = l.Colors;
    }
}

/// <summary>
/// The storm's wind: around the eye it tears everything along with it and inwards, in the eye it carries it down, slower
/// and slower, until it sets it down on the core.
/// </summary>
public class StormWind : ForceVolume
{
    private StormData _d;
    private float _cloud;
    private Vector3 _axis;

    public static void Setup(ZekiBinaeresMysterium mod, GameObject planet, GasData g)
    {
        var d = g.storm;
        var axis = d.axis.V.normalized;
        float low = d.end - 100f, high = g.cloud + 800f, radius = 3.1f * d.shaftTop;
        var go = new GameObject("ZEKIBM_Sturmwind") { layer = LayerMask.NameToLayer("BasicEffectVolume") };
        go.SetActive(false);
        go.transform.SetParent(planet.transform, false);
        go.transform.localPosition = axis * ((low + high) * 0.5f);
        go.transform.localRotation = Quaternion.FromToRotation(Vector3.up, axis);
        var capsule = go.AddComponent<CapsuleCollider>();
        capsule.isTrigger = true;
        capsule.radius = radius;
        capsule.height = high - low;
        go.AddComponent<OWCollider>();
        go.AddComponent<OWTriggerVolume>();
        var w = go.AddComponent<StormWind>();
        (w._d, w._cloud, w._axis) = (d, g.cloud, axis);
        w._attachedBody = planet.GetComponent<OWRigidbody>();
        // its own layer, so it adds to the gravity instead of replacing it
        w._layer = 2;
        w._priority = 2;
        w._alignmentPriority = 0;
        w._inheritable = false;
        go.SetActive(true);
    }

    public override bool GetAffectsAlignment(OWRigidbody targetBody) => false;

    public override Vector3 CalculateForceAccelerationAtPoint(Vector3 worldPos) => Push(worldPos, Vector3.zero);

    public override Vector3 CalculateForceAccelerationOnBody(OWRigidbody targetBody)
    {
        var pos = targetBody.GetWorldCenterOfMass();
        return Push(pos, targetBody.GetVelocity() - _attachedBody.GetPointVelocity(pos));
    }

    /// <summary>Pushes towards the wind's velocity: hard while it is far from it, not at all when it is reached.</summary>
    private Vector3 Push(Vector3 worldPos, Vector3 velocity)
    {
        var planet = _attachedBody.transform;
        var p = planet.InverseTransformPoint(worldPos);
        var v = planet.InverseTransformDirection(velocity);
        var along = Vector3.Dot(p, _axis);
        if (along <= 0f) return Vector3.zero;
        var off = p - _axis * along;
        var r = p.magnitude;
        var share = off.magnitude / Whirl.Shaft(r, _d.bottom, _cloud, _d.shaftBottom, _d.shaftTop, _d.foot, _d.end);
        var outward = off.magnitude > 1f ? off.normalized : Vector3.zero;
        var push = Vector3.zero;
        var wall = Whirl.WallWind(share, r, _d.bottom, _cloud);
        if (wall > 0f)
        {
            // the way the clouds turn
            var wind = Vector3.Cross(_axis, outward) * (_d.windWall * Mathf.Sign(_d.spin)) - outward * (_d.windWall * 0.35f);
            push += Vector3.ClampMagnitude((wind - v) * 0.5f, _d.windMax) * wall;
        }
        var sinking = Whirl.Sinking(r, _d.bottom, _d.end, _cloud, _d.windEye);
        var eye = 1f - Gas.Smooth(0.8f, 1.1f, share);
        if (sinking > 0f && eye > 0f)
        {
            var side = Vector3.ProjectOnPlane(v, _axis);
            // the narrow funnel keeps to its middle what falls; whoever stands on the ground goes where they like
            var aloft = Gas.Smooth(_d.end + 4f, _d.end + 25f, r);
            var hold = 3f + 9f * (1f - Gas.Smooth(_d.bottom * 0.6f, _d.bottom, r));
            push += (_axis * Whirl.EyePush(r, _d.bottom, sinking, -Vector3.Dot(v, _axis), _d.windMax) - (side * 0.25f + outward * (share * share * hold)) * aloft) * eye;
        }
        return planet.TransformDirection(push);
    }
}
