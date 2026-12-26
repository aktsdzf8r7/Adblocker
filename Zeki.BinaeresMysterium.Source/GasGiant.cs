using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// Schwermut's gas: see-through shells all the way down to the core, wisps that drift past the camera, haze above the
/// clouds, a glowing rim in space and lamps on the guide buoys that shine through it all.
/// </summary>
public class GasGiant : MonoBehaviour
{
    private const int Beside = 8;           // shells drawn above and below the camera; more would be invisible
    private const int Segments = 48, Rings = 24;
    private const int RimAround = 96, RimFront = 20, RimBack = 13;
    public const int GasQueue = 2900;       // after everything solid, before glass, cockpit displays and the like

    private GasData _d;
    private List<float> _radii;
    private MeshRenderer[] _shells;
    private readonly List<(MeshRenderer renderer, Mesh mesh, float radius, float alpha)> _haze = new();
    private Vector3[] _hazeDirections;
    private Color[] _hazeColors;
    private Mesh _wisps, _rim, _lamps;
    private Transform _wispHolder, _rimHolder, _lampHolder;
    private Vector3[] _wispBase;
    private float[] _wispSize;
    private Vector3[] _buoys;
    private bool[] _side;       // those that lead to the listening stations have a warm light
    private Material[] _glows = System.Array.Empty<Material>();
    private Transform _sun;
    private bool _linear;
    private float _flash, _nextFlash;
    private Storm _storm;
    private Rings _rings;
    private Tornado[] _tornadoes = System.Array.Empty<Tornado>();
    private float _clear;       // 1: the camera is in the eye of the storm
    private MeshRenderer[] _mist;
    private float[] _mistRadii;

    /// <summary>1: the third sister has been answered and Schwermut has gone quiet: thin gas, no tornadoes. See Heart.</summary>
    public static float Calm { get; private set; }
    public static bool Quiet;

    public float FlashNow => _flash;

    public static void Setup(ZekiBinaeresMysterium mod, Placements data)
    {
        var d = data.gas;
        var planet = d == null ? null : mod.NewHorizons.GetPlanet(d.body);
        if (planet == null)
        {
            mod.Log("Schwermut fehlt - kein Nebel.", true);
            return;
        }
        Calm = 0f;
        Quiet = false;
        var g = planet.AddComponent<GasGiant>();
        g._d = d;
        g._linear = QualitySettings.activeColorSpace == ColorSpace.Linear;
        g._sun = GameObject.Find("Sun_Body")?.transform;
        g._buoys = data.props.Where(p => p.body == d.body && p.model == "boje").Select(p => p.position.V + p.rotation.Q * Vector3.up * (3.55f * p.scale)).ToArray();
        g._side = data.props.Where(p => p.body == d.body && p.model == "boje").Select(p => p.name.Contains("Seitenboje")).ToArray();
        g._glows = data.materials.Where(m => m.Value.kind == "leuchten").Select(m => ModelPlacer.Resolve(mod, m.Key)).ToArray();
        var folder = mod.ModHelper.Manifest.ModFolderPath;
        g.Build(Picture(folder, d.gasTexture), Picture(folder, d.hazeTexture), Picture(folder, d.wispTexture), Picture(folder, d.lampTexture));
        // each on its own: without the storm there is still the fog
        mod.Guard("Sturm", () =>
        {
            g._storm = new Storm(g, d, g.transform, Picture(folder, d.storm.discTexture), Picture(folder, d.storm.veilTexture), Picture(folder, d.storm.wallTexture), Picture(folder, d.gasTexture));
            StormWind.Setup(mod, planet, d);
        });
        mod.Guard("Tornados", () =>
        {
            Texture2D wall = Picture(folder, d.storm.wallTexture), wisp = Picture(folder, d.wispTexture);
            g._tornadoes = Enumerable.Range(0, d.tornadoes.Length).Select(i => new Tornado(mod, g, d, i, g.transform, wall, wisp)).ToArray();
            TornadoWind.Setup(planet, g._tornadoes, d.cloud + 100f);
        });
        mod.Guard("Ringe", () => g._rings = new Rings(mod, g, d, g.transform, Picture(folder, d.ring.texture), Picture(folder, d.wispTexture)));
        // New Horizons lets the autopilot stop at twice the range of the giant's gravity, far behind the twins
        var frame = planet.transform.Find("RFVolume")?.GetComponent<ReferenceFrameVolume>()?._referenceFrame;
        if (frame != null) frame._autopilotArrivalDistance = d.arrival;
        else mod.Log("Schwermuts Zielmarke nicht gefunden - der Autopilot hält zu weit draußen.", true);
        mod.Log($"Schwermut: {g._radii.Count} Gasschichten, {g._buoys.Length} Lotsenbojen.");
    }

    private static Texture2D Picture(string folder, string file)
    {
        var t = new Texture2D(2, 2, TextureFormat.RGBA32, true) { name = file, wrapMode = TextureWrapMode.Repeat, anisoLevel = 4 };
        t.LoadImage(File.ReadAllBytes(Path.Combine(folder, file)));
        return t;
    }

    public static Material Paint(Texture2D picture, int queue) =>
        new(Shader.Find("Sprites/Default")) { name = "ZEKIBM_Gas", mainTexture = picture, renderQueue = queue };

    public MeshRenderer Part(string name, Mesh mesh, Material material, Transform parent)
    {
        var go = new GameObject("ZEKIBM_" + name);
        go.transform.SetParent(parent, false);
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = material;
        r.shadowCastingMode = ShadowCastingMode.Off;
        r.receiveShadows = false;
        r.lightProbeUsage = LightProbeUsage.Off;
        r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        return r;
    }

    /// <summary>A unit sphere whose picture repeats `tiles` times around it. The poles, where the picture pinches, are see-through.</summary>
    private static Mesh Sphere(int tiles)
    {
        var v = new List<Vector3>();
        var uv = new List<Vector2>();
        var c = new List<Color>();
        for (var y = 0; y <= Rings; y++)
        for (var x = 0; x <= Segments; x++)
        {
            float lat = Mathf.PI * y / Rings, lon = 2f * Mathf.PI * x / Segments;
            v.Add(new Vector3(Mathf.Sin(lat) * Mathf.Cos(lon), -Mathf.Cos(lat), Mathf.Sin(lat) * Mathf.Sin(lon)));
            uv.Add(new Vector2((float)x / Segments * tiles, (float)y / Rings * Mathf.Max(1f, Mathf.Round(tiles * 0.5f))));
            c.Add(new Color(1f, 1f, 1f, Gas.Smooth(0.02f, 0.3f, Mathf.Sin(lat))));
        }
        var t = new List<int>();
        for (var y = 0; y < Rings; y++)
        for (var x = 0; x < Segments; x++)
        {
            var i = y * (Segments + 1) + x;
            t.AddRange(new[] { i, i + Segments + 1, i + 1, i + 1, i + Segments + 1, i + Segments + 2 });
        }
        var m = new Mesh { name = "ZEKIBM_Gasschicht" };
        m.SetVertices(v);
        m.SetUVs(0, uv);
        m.SetColors(c);
        m.SetTriangles(t, 0);
        m.RecalculateBounds();
        return m;
    }

    public static Mesh Quads(int n)
    {
        var m = new Mesh { name = "ZEKIBM_Schwaden" };
        m.MarkDynamic();
        m.vertices = new Vector3[4 * n];
        var uv = new Vector2[4 * n];
        var t = new int[6 * n];
        for (var i = 0; i < n; i++)
        {
            int k = 4 * i, j = 6 * i;
            uv[k + 1] = Vector2.right;
            uv[k + 2] = Vector2.one;
            uv[k + 3] = Vector2.up;
            t[j] = k; t[j + 1] = k + 2; t[j + 2] = k + 1; t[j + 3] = k; t[j + 4] = k + 3; t[j + 5] = k + 2;
        }
        m.uv = uv;
        m.triangles = t;
        return m;
    }

    private void Build(Texture2D gas, Texture2D haze, Texture2D wisp, Texture2D lamp)
    {
        var random = new System.Random(281);
        Quaternion Turn() => Quaternion.Euler((float)random.NextDouble() * 360f, (float)random.NextDouble() * 360f, (float)random.NextDouble() * 360f);
        var root = new GameObject("ZEKIBM_Gas").transform;
        root.SetParent(transform, false);

        _radii = Gas.Shells(_d.core, _d.cloud, _d.fine, _d.coarse);
        _shells = new MeshRenderer[_radii.Count];
        for (var i = 0; i < _radii.Count; i++)
        {
            var s = Part("Gasschicht_" + i, Sphere(Mathf.Max(2, Mathf.RoundToInt(2f * Mathf.PI * _radii[i] / _d.tile))), Paint(gas, GasQueue), root);
            s.transform.localRotation = Turn();
            s.transform.localScale = Vector3.one * _radii[i];
            s.enabled = false;
            _shells[i] = s;
        }

        _mistRadii = Gas.Mist(_d.mistFirst, _d.mistLast, _d.mistLayers);
        _mist = new MeshRenderer[_mistRadii.Length];
        for (var i = 0; i < _mist.Length; i++)
        {
            // dented all over, so that it does not cut a circle into the ground
            var mesh = Sphere(3);
            var o = new Vector3((float)random.NextDouble(), (float)random.NextDouble(), (float)random.NextDouble()) * 50f;
            mesh.vertices = mesh.vertices.Select(v => v * (0.86f + 0.28f * Mathf.PerlinNoise(o.x + v.x * 2.3f + v.y, o.y + v.z * 2.3f - v.y))).ToArray();
            mesh.colors = mesh.colors.Select(_ => Color.white).ToArray();
            _mist[i] = Part("Dunkel_" + i, mesh, Paint(gas, GasQueue), root);
            _mist[i].transform.localRotation = Turn();
            _mist[i].transform.localScale = Vector3.one * _mistRadii[i];
            _mist[i].enabled = false;
        }

        foreach (var height in _d.haze)
        {
            var mesh = Sphere(1);
            mesh.MarkDynamic();
            _hazeDirections ??= mesh.vertices;
            var h = Part("Dunst_" + height, mesh, Paint(haze, GasQueue), root);
            // turned about the poles only: the bands of the haze follow those of the clouds
            h.transform.localRotation = Quaternion.Euler(0f, (float)random.NextDouble() * 360f, 0f);
            h.transform.localScale = Vector3.one * (_d.cloud + height);
            _haze.Add((h, mesh, _d.cloud + height, Gas.HazeAlpha(height, _d.hazeScale, _d.hazeStrength)));
        }
        _hazeColors = new Color[_hazeDirections.Length];

        _wispBase = Enumerable.Range(0, _d.wisps).Select(_ => new Vector3((float)random.NextDouble(), (float)random.NextDouble(), (float)random.NextDouble()) * _d.wispBox).ToArray();
        _wispSize = Enumerable.Range(0, _d.wisps).Select(_ => 45f + 60f * (float)random.NextDouble()).ToArray();
        _wispHolder = Part("Schwaden", _wisps = Quads(_d.wisps), Paint(wisp, GasQueue + 1), root).transform;
        _lampHolder = Part("Bojenlicht", _lamps = Quads(_buoys.Length), Paint(lamp, GasQueue + 2), root).transform;

        _rim = new Mesh { name = "ZEKIBM_Rand" };
        _rim.MarkDynamic();
        var t = new List<int>();
        for (var y = 0; y < RimFront + RimBack - 1; y++)
        for (var x = 0; x < RimAround; x++)
        {
            var i = y * (RimAround + 1) + x;
            t.AddRange(new[] { i, i + RimAround + 1, i + 1, i + 1, i + RimAround + 1, i + RimAround + 2 });
        }
        _rim.vertices = new Vector3[(RimAround + 1) * (RimFront + RimBack)];
        _rim.triangles = t.ToArray();
        _rimHolder = Part("Rand", _rim, Paint(Texture2D.whiteTexture, GasQueue - 1), root).transform;
    }

    /// <summary>Unity turns material colours into linear light by itself, colours of a mesh it takes as they are.</summary>
    public Color Vertex(Color c) => _linear ? c.linear : c;

    public Color Tone(float r)
    {
        Color C(float[] c) => new(c[0], c[1], c[2]);
        var deep = Color.Lerp(C(_d.coreColor), C(_d.deepColor), Gas.Smooth(_d.core, _d.core * 4f, r));
        return Color.Lerp(deep, C(_d.topColor), Gas.Smooth(_d.cloud * 0.45f, _d.cloud, r));
    }

    public void LateUpdate()
    {
        var camera = Locator.GetActiveCamera();
        if (camera == null) return;
        var eye = transform.InverseTransformPoint(camera.transform.position);
        var r = eye.magnitude;
        var map = PlayerState.InMapView();
        var inside = !map && r < _d.cloud + 150f;
        var outside = !map && r > _d.cloud - 400f && r < 48000f;
        var sun = _sun == null ? Vector3.up : transform.InverseTransformPoint(_sun.position).normalized;

        Calm = Mathf.MoveTowards(Calm, Quiet ? 1f : 0f, Time.deltaTime / 14f);
        Flash(inside);
        _clear = _storm != null && inside ? _storm.Clear(eye) : 0f;
        var cosSun = Vector3.Dot(eye.normalized, sun);
        Shells(eye, r, inside, cosSun);
        Mist(eye, r, inside, cosSun);
        Haze(eye, outside, sun);
        Rim(eye, r, outside, sun);
        Wisps(camera.transform, eye, r, !map && r < _d.cloud + 900f, cosSun);
        Lamps(camera.transform, eye, r, !map && r < 40000f);
        _storm?.Show(eye, r, outside, inside, sun, _clear);
        foreach (var t in _tornadoes)
        {
            t.Move(r < 1600f, r - _d.storm.end);
            t.Show(eye, r, inside, camera.transform);
        }
        _rings?.Show(eye, sun, map, camera.transform);
        // everything that glows is painted before the gas, so that the gas covers it
        foreach (var m in _glows)
            if (m != null) m.renderQueue = inside ? 2480 : 3000;
    }

    /// <summary>Sheet lightning somewhere in the gas.</summary>
    private void Flash(bool inside)
    {
        _flash *= Mathf.Exp(-Time.deltaTime * 5f);
        if (!inside || Time.time < _nextFlash) return;
        if (_nextFlash > 0f) _flash = Random.Range(0.35f, 1f);
        _nextFlash = Time.time + (Random.value < 0.35f ? Random.Range(0.12f, 0.3f) : Random.Range(5f, 15f));
    }

    private void Shells(Vector3 eye, float r, bool inside, float cosSun)
    {
        var next = _radii.FindIndex(x => x > r);
        if (next < 0) next = _radii.Count;
        for (var i = 0; i < _shells.Length; i++)
        {
            var on = inside && i >= next - Beside && i < next + Beside;
            if (_shells[i].enabled != on) _shells[i].enabled = on;
            if (!on) continue;
            var spacing = i + 1 < _radii.Count ? _radii[i + 1] - _radii[i] : _radii[i] - _radii[i - 1];
            var c = Color.Lerp(Tone(_radii[i]) * Gas.UnderSun(_radii[i], _d.cloud, cosSun), new Color(0.72f, 0.76f, 0.9f), _flash * 0.3f);
            c.a = Gas.ShellAlpha(spacing, Gas.Sight(_radii[i], _d.core, _d.cloud, _d.sightCore, _d.sight), _radii[i] - r) * (1f - 0.95f * _clear) * (1f - 0.88f * Calm);
            _shells[i].sharedMaterial.color = c;
            // the far ones first
            _shells[i].sortingOrder = -(int)(Mathf.Abs(_radii[i] - r) / 10f) - 10;
            _shells[i].transform.Rotate(Vector3.up, (i % 2 == 0 ? 0.25f : -0.18f) * Time.deltaTime, Space.Self);
        }
    }

    /// <summary>The fog around the camera. It is what makes the gas thick in every direction.</summary>
    private void Mist(Vector3 eye, float r, bool inside, float cosSun)
    {
        var sight = Gas.Sight(r, _d.core, _d.cloud, _d.mistCore, _d.mist);
        // thins out as one comes up through the clouds, so that nothing jumps there
        var most = (1f - _clear) * (1f - 0.93f * Calm) * (1f - Gas.Smooth(_d.cloud - 40f, _d.cloud + 140f, r));
        var on = inside && most > 0.01f;
        var tone = Color.Lerp(Tone(r) * Gas.UnderSun(r, _d.cloud, cosSun), new Color(0.72f, 0.76f, 0.9f), _flash * 0.3f);
        for (var i = 0; i < _mist.Length; i++)
        {
            if (_mist[i].enabled != on) _mist[i].enabled = on;
            if (!on) continue;
            var t = _mist[i].transform;
            t.localPosition = eye;
            t.Rotate(Vector3.up, (i % 2 == 0 ? 1.1f : -0.8f) * Time.deltaTime, Space.Self);
            // billows: neighbouring layers a little lighter and darker
            var c = tone * (1f + 0.07f * Mathf.Sin(i * 2.1f + Time.time * 0.13f));
            c.a = most * Gas.MistAlpha(_mistRadii[i], i == 0 ? 0f : _mistRadii[i - 1], sight);
            _mist[i].sharedMaterial.color = c;
            _mist[i].sortingOrder = -(int)(_mistRadii[i] / 10f) - 10;
        }
    }

    private void Haze(Vector3 eye, bool outside, Vector3 sun)
    {
        var top = Tone(_d.cloud);
        for (var k = 0; k < _haze.Count; k++)
        {
            var (renderer, mesh, radius, alpha) = _haze[k];
            if (renderer.enabled != outside) renderer.enabled = outside;
            if (!outside) continue;
            // the higher the haze, the faster it drifts
            renderer.transform.Rotate(Vector3.up, (0.03f + 0.02f * k) * Time.deltaTime, Space.Self);
            var turn = renderer.transform.localRotation;
            var a = alpha * Gas.Smooth(0f, 220f, Mathf.Abs(eye.magnitude - radius));
            for (var i = 0; i < _hazeDirections.Length; i++)
            {
                var n = turn * _hazeDirections[i];
                var ray = (eye - n * radius).normalized;
                var c = Vertex(top * Gas.Day(Vector3.Dot(n, sun)));
                c.a = a * Gas.Limb(Vector3.Dot(n, ray));
                _hazeColors[i] = c;
            }
            mesh.colors = _hazeColors;
            renderer.sortingOrder = -(int)(Mathf.Abs(eye.magnitude - radius) / 10f) - 10;
        }
    }

    private Vector3[] _rimPoints;
    private Color[] _rimColors;

    /// <summary>
    /// Rings around the line of sight: the inner ones lie on the clouds and thicken towards the planet's edge, the outer
    /// ones stand in the plane behind it and fade out into space. Both have the same strength where they meet.
    /// </summary>
    private void Rim(Vector3 eye, float r, bool outside, Vector3 sun)
    {
        var strength = _d.rimStrength * Gas.Smooth(_d.cloud * 1.06f, _d.cloud * 1.3f, r) * (1f - Gas.Smooth(34000f, 47000f, r));
        var on = outside && strength > 0.001f;
        if (_rimHolder.gameObject.activeSelf != on) _rimHolder.gameObject.SetActive(on);
        if (!on) return;
        _rimPoints ??= new Vector3[(RimAround + 1) * (RimFront + RimBack)];
        _rimColors ??= new Color[_rimPoints.Length];
        var axis = eye.normalized;
        var side = Vector3.Cross(axis, Mathf.Abs(axis.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
        var other = Vector3.Cross(axis, side);
        var tone = Tone(_d.cloud) * 1.15f;
        var end = Mathf.Min(_d.rimEnd, 0.96f * r / _d.cloud);
        for (var y = 0; y < RimFront + RimBack; y++)
        {
            var front = y < RimFront;
            var b = front ? Mathf.Sin(Mathf.PI / 180f * Mathf.Lerp(30f, 90f, (float)y / (RimFront - 1))) : Mathf.Lerp(1f, end, (float)(y - RimFront) / (RimBack - 1));
            float along = 0f, plane;
            if (front)
            {
                var way = Gas.NearSide(b * _d.cloud, _d.cloud + 40f, r);
                var sin = b * _d.cloud / r;
                plane = way * sin;
                along = r - way * Mathf.Sqrt(1f - sin * sin);
            }
            else plane = Gas.PlaneRadius(b * _d.cloud, r);
            var alpha = strength * (front ? Gas.RimFront(b) : Gas.Rim(b, end));
            for (var x = 0; x <= RimAround; x++)
            {
                var a = 2f * Mathf.PI * x / RimAround;
                var n = side * Mathf.Cos(a) + other * Mathf.Sin(a);
                var i = y * (RimAround + 1) + x;
                _rimPoints[i] = axis * along + n * plane;
                var c = Vertex(tone * Gas.Day(Vector3.Dot(front ? _rimPoints[i].normalized : n, sun)));
                c.a = alpha;
                _rimColors[i] = c;
            }
        }
        _rim.vertices = _rimPoints;
        _rim.colors = _rimColors;
        _rim.bounds = new Bounds(Vector3.zero, Vector3.one * 1e5f);
    }

    private Vector3[] _quad;
    private Color[] _quadColors;

    private void Wisps(Transform camera, Vector3 eye, float r, bool on, float cosSun)
    {
        if (_wispHolder.gameObject.activeSelf != on) _wispHolder.gameObject.SetActive(on);
        if (!on) return;
        var n = _wispBase.Length;
        _quad ??= new Vector3[4 * n];
        _quadColors ??= new Color[4 * n];
        var right = transform.InverseTransformDirection(camera.right);
        var up = transform.InverseTransformDirection(camera.up);
        // always the same way: turned with the camera's place, hours of wind would jump
        var wind = new Vector3(0.8f, 0.12f, 0.58f) * (_d.wind * Time.time);
        var strength = _d.wispStrength * Mathf.Lerp(0.55f, 1f, Gas.Smooth(_d.core, _d.core * 2.5f, r)) * (1f - Gas.Smooth(_d.cloud + 350f, _d.cloud + 900f, r)) * (1f - 0.7f * _clear) * (1f - 0.8f * Calm);
        var tone = Color.Lerp(Tone(r) * (1.3f * Gas.UnderSun(r, _d.cloud, cosSun)), new Color(0.72f, 0.76f, 0.9f), _flash * 0.35f);
        for (var i = 0; i < n; i++)
        {
            var p = _wispBase[i] + wind * (0.6f + 0.8f * (i % 7) / 7f);
            // relative to the camera: exact however far out it is
            var q = new Vector3(Gas.Wrap(p.x, eye.x, _d.wispBox), Gas.Wrap(p.y, eye.y, _d.wispBox), Gas.Wrap(p.z, eye.z, _d.wispBox)) - eye;
            var turn = i * 2.4f + Time.time * 0.02f * (i % 2 == 0 ? 1f : -1f);
            var a = (right * Mathf.Cos(turn) + up * Mathf.Sin(turn)) * _wispSize[i];
            var b = (up * Mathf.Cos(turn) - right * Mathf.Sin(turn)) * _wispSize[i] * 0.7f;
            _quad[4 * i] = q - a - b;
            _quad[4 * i + 1] = q + a - b;
            _quad[4 * i + 2] = q + a + b;
            _quad[4 * i + 3] = q - a + b;
            var c = Vertex(tone * (0.8f + 0.4f * (i % 5) / 4f));
            c.a = strength * Gas.WispFade(q.magnitude, _d.wispBox);
            _quadColors[4 * i] = _quadColors[4 * i + 1] = _quadColors[4 * i + 2] = _quadColors[4 * i + 3] = c;
        }
        _wispHolder.localPosition = eye;
        _wisps.vertices = _quad;
        _wisps.colors = _quadColors;
        _wisps.bounds = new Bounds(Vector3.zero, Vector3.one * _d.wispBox * 2f);
    }

    private Vector3[] _lampQuad;
    private Color[] _lampColors;

    /// <summary>The buoys' lamps reach much further through the gas than anything else. The first one is a beacon above the clouds, seen from far out.</summary>
    private void Lamps(Transform camera, Vector3 eye, float r, bool on)
    {
        if (_lampHolder.gameObject.activeSelf != on) _lampHolder.gameObject.SetActive(on);
        if (!on || _buoys.Length == 0) return;
        _lampQuad ??= new Vector3[4 * _buoys.Length];
        _lampColors ??= new Color[4 * _buoys.Length];
        var right = transform.InverseTransformDirection(camera.right);
        var up = transform.InverseTransformDirection(camera.up);
        for (var i = 0; i < _buoys.Length; i++)
        {
            var q = _buoys[i] - eye;
            var d = q.magnitude;
            var beacon = i == 0 && r > _d.cloud;
            var pulse = 0.45f + 0.55f * Gas.Knock(Time.time - i * 0.12f);     // the light runs down into the gas
            var size = beacon ? Mathf.Max(60f, d * 0.022f) : Mathf.Lerp(9f, 45f, Gas.Smooth(20f, 260f, d));
            var a = right * size;
            var b = up * size;
            _lampQuad[4 * i] = q - a - b;
            _lampQuad[4 * i + 1] = q + a - b;
            _lampQuad[4 * i + 2] = q + a + b;
            _lampQuad[4 * i + 3] = q - a + b;
            var c = Vertex(_side[i] ? new Color(1f, 0.72f, 0.36f) : new Color(0.66f, 0.84f, 1f));
            c.a = pulse * (beacon ? 1f - Gas.Smooth(26000f, 40000f, d) : Mathf.Exp(-d / _d.lampSight)) * (inside(d) ? 0.5f : 1f);
            _lampColors[4 * i] = _lampColors[4 * i + 1] = _lampColors[4 * i + 2] = _lampColors[4 * i + 3] = c;
        }
        _lampHolder.localPosition = eye;
        _lamps.vertices = _lampQuad;
        _lamps.colors = _lampColors;
        _lamps.bounds = new Bounds(Vector3.zero, Vector3.one * 1e5f);

        static bool inside(float d) => d < 25f;
    }
}

/// <summary>
/// New Horizons switches the sun's light off beyond 50 km. This lamp takes over for whoever is further out, with the same
/// colour, a bit weaker, and stays dark under Schwermut's clouds just like the sun does.
/// </summary>
public class FarSun : MonoBehaviour
{
    private Light _sun, _own;
    private Transform _giant;
    private float _clouds;

    public static void Setup(ZekiBinaeresMysterium mod, Placements data)
    {
        var sun = GameObject.Find("Sun_Body/Sector_SUN/Effects_SUN/SunLight")?.GetComponent<Light>();
        if (sun == null)
        {
            mod.Log("Sonnenlicht nicht gefunden - weit draußen bleibt es dunkel.", true);
            return;
        }
        var go = new GameObject("ZEKIBM_FerneSonne");
        go.transform.SetParent(sun.transform.root, false);
        var f = go.AddComponent<FarSun>();
        f._sun = sun;
        f._giant = mod.NewHorizons.GetPlanet(data.gas.body)?.transform;
        f._clouds = data.gas.cloud;
        var l = f._own = go.AddComponent<Light>();
        l.type = LightType.Directional;
        l.cullingMask = sun.cullingMask;
        l.shadows = LightShadows.Soft;
        l.shadowStrength = 1f;
        l.shadowBias = sun.shadowBias;
        l.shadowNormalBias = sun.shadowNormalBias;
        l.enabled = false;
    }

    public void LateUpdate()
    {
        var camera = Locator.GetActiveCamera();
        if (camera == null || _sun == null) return;
        var eye = camera.transform.position;
        var way = eye - _sun.transform.position;
        var light = PlayerState.InMapView() || _sun.enabled ? 0f : 1f;
        if (_giant != null) light *= Gas.Smooth(_clouds - 250f, _clouds, (eye - _giant.position).magnitude);
        _own.enabled = light > 0.001f && _sun.gameObject.activeInHierarchy;
        if (!_own.enabled) return;
        _own.color = _sun.color;
        _own.intensity = _sun.intensity * 0.85f * light;
        transform.rotation = Quaternion.LookRotation(way);
    }
}
