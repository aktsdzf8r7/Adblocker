using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ZekiBinaeresMysterium.Logic;

namespace ZekiBinaeresMysterium;

/// <summary>
/// Schwermut's rings: what was torn off the third sibling. A sheet with the giant's shadow on it, drawn in two halves (the
/// one behind the giant before its haze, the one in front after it), and around the camera real lumps of iron and dust.
/// New Horizons' own ring from the config stands in for it beyond 50 km and if this one fails.
/// </summary>
public class Rings
{
    private const int Around = 96, Across = 20;     // of one half

    private class Half
    {
        public MeshRenderer Renderer;
        public Mesh Mesh;
        public bool Front;
        public readonly Vector2[] Uv = new Vector2[(Around + 1) * (Across + 1)];
        public readonly Color[] Colors = new Color[(Around + 1) * (Across + 1)];
        public readonly Vector3[] Points = new Vector3[(Around + 1) * (Across + 1)];
    }

    /// <summary>One place in a grid that moves with the camera, and the lump that lies there.</summary>
    private class Lump
    {
        public GameObject Object;
        public MeshCollider Collider;
        public int X, Y;
        public bool There;
        public float Size, Shown = -1f;
        public Vector3 Place, Axis;
        public float Spin;
    }

    private readonly GasGiant _giant;
    private readonly GasData _g;
    private readonly RingData _d;
    private readonly Transform _root;
    private readonly Half[] _halves;
    private readonly Lump[] _big, _small;
    private readonly int _bigSide, _smallSide;
    private readonly Mesh _dust;
    private readonly Transform _dustHolder;
    private readonly Vector3[] _dustBase, _dustQuad;
    private readonly Color[] _dustColors;
    private bool _told;

    public Rings(ZekiBinaeresMysterium mod, GasGiant giant, GasData g, Transform parent, Texture2D picture, Texture2D dust)
    {
        (_giant, _g, _d) = (giant, g, g.ring);
        _root = new GameObject("ZEKIBM_Ring").transform;
        _root.SetParent(parent, false);
        _root.localRotation = Quaternion.FromToRotation(Vector3.up, _d.normal.V.normalized);
        picture.wrapModeU = TextureWrapMode.Clamp;
        picture.anisoLevel = 9;
        _halves = new[] { false, true }.Select(front =>
        {
            var h = new Half { Front = front };
            var t = new List<int>();
            for (var y = 0; y < Across; y++)
            for (var x = 0; x < Around; x++)
            {
                var i = y * (Around + 1) + x;
                t.AddRange(new[] { i, i + Around + 1, i + 1, i + 1, i + Around + 1, i + Around + 2 });
            }
            h.Mesh = new Mesh { name = "ZEKIBM_Ringhälfte", vertices = h.Points, triangles = t.ToArray(), bounds = new Bounds(Vector3.zero, new Vector3(2f, 0.02f, 2f) * _d.outer) };
            h.Mesh.MarkDynamic();
            h.Renderer = giant.Part(front ? "Ring_vorn" : "Ring_hinten", h.Mesh, GasGiant.Paint(picture, front ? GasGiant.GasQueue + 4 : GasGiant.GasQueue - 2), _root);
            return h;
        }).ToArray();

        var rocks = new GameObject("ZEKIBM_Ringbrocken").transform;
        rocks.SetParent(_root, false);
        (_bigSide, _big) = Field(mod, rocks, _d.reach, _d.cell);
        (_smallSide, _small) = Field(mod, rocks, _d.smallReach, _d.smallCell);

        var random = new System.Random(917);
        _dustBase = Enumerable.Range(0, _d.dust).Select(_ => new Vector3((float)random.NextDouble() * _d.dustBox, ((float)random.NextDouble() - 0.5f) * 1.6f * _d.thickness, (float)random.NextDouble() * _d.dustBox)).ToArray();
        _dustQuad = new Vector3[4 * _d.dust];
        _dustColors = new Color[4 * _d.dust];
        _dustHolder = giant.Part("Ringstaub", _dust = GasGiant.Quads(_d.dust), GasGiant.Paint(dust, GasGiant.GasQueue + 5), _root).transform;
        HideOther(mod);
    }

    /// <summary>The ring of New Horizons lies in the same place; this one replaces it as long as one is near.</summary>
    private void HideOther(ZekiBinaeresMysterium mod)
    {
        var other = _giant.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == _d.farName);
        if (other != null) other.gameObject.SetActive(false);
        else mod.Log("Der Ring von New Horizons fehlt - aus der Ferne hat Schwermut keine Ringe.", true);
    }

    private (int, Lump[]) Field(ZekiBinaeresMysterium mod, Transform parent, float reach, float cell)
    {
        var side = 2 * Mathf.CeilToInt(reach / cell) + 1;
        var lumps = new Lump[side * side];
        for (var i = 0; i < lumps.Length; i++)
        {
            var go = ModelPlacer.Build(mod, _d.rocks[i % _d.rocks.Length], "ZEKIBM_Ringbrocken", parent, Vector3.zero, Quaternion.identity, 1f, true);
            if (go == null) throw new System.InvalidOperationException("Ringbrocken fehlen");
            lumps[i] = new Lump { Object = go, Collider = go.GetComponent<MeshCollider>(), X = int.MinValue };
        }
        return (side, lumps);
    }

    public void Show(Vector3 eyeOnPlanet, Vector3 sunOnPlanet, bool map, Transform camera)
    {
        var back = Quaternion.Inverse(_root.localRotation);
        Vector3 eye = back * eyeOnPlanet, sun = back * sunOnPlanet;
        var off = new Vector2(eye.x, eye.z).magnitude;
        var within = Gas.Smooth(_d.inner - 500f, _d.inner + 100f, off) * (1f - Gas.Smooth(_d.outer - 100f, _d.outer + 500f, off));
        foreach (var h in _halves) Sheet(h, eye, sun, map, within);

        var near = !map && within > 0f && Mathf.Abs(eye.y) < _d.reach;
        Scatter(_big, _bigSide, _d.cell, _d.reach, near, eye, 0, 2.2f, 17f, 0.9f);
        Scatter(_small, _smallSide, _d.smallCell, _d.smallReach, near && Mathf.Abs(eye.y) < _d.smallReach, eye, 50, 0.18f, 0.95f, 0.8f);
        Dust(near && Mathf.Abs(eye.y) < _d.dustBox * 0.5f, eye, sun, camera);

        if (_told || map || within < 0.9f || Mathf.Abs(eye.y) > 400f) return;
        _told = true;
        ZekiBinaeresMysterium.Reveal(_d.fact);
    }

    private void Sheet(Half h, Vector3 eye, Vector3 sun, bool map, float within)
    {
        // the halves follow the camera around the giant, their picture stays where it is
        var towards = Mathf.Atan2(eye.z, eye.x) + (h.Front ? 0f : Mathf.PI);
        // close by, the lumps and the dust take over from the sheet
        var alpha = map ? 1f : 1f - 0.86f * within * (1f - Gas.Smooth(30f, 420f, Mathf.Abs(eye.y)));
        var tone = new Color(_d.color[0], _d.color[1], _d.color[2]);
        var i = 0;
        for (var y = 0; y <= Across; y++)
        {
            var u = (float)y / Across;
            var r = Mathf.Lerp(_d.inner, _d.outer, u);
            for (var x = 0; x <= Around; x++, i++)
            {
                var a = towards + Mathf.PI * ((float)x / Around - 0.5f);
                var p = new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                h.Points[i] = p;
                h.Uv[i] = new Vector2(u, a / (2f * Mathf.PI) * _d.tilesAround);
                var along = Vector3.Dot(p, sun);
                var c = _giant.Vertex(tone * Whirl.RingLight(along, (p - sun * along).magnitude, _g.cloud));
                c.a = alpha;
                h.Colors[i] = c;
            }
        }
        h.Mesh.vertices = h.Points;
        h.Mesh.uv = h.Uv;
        h.Mesh.colors = h.Colors;
        // whoever looks out of the haze has all of the ring behind it
        h.Renderer.sortingOrder = h.Front && (map || eye.magnitude > _d.inner) ? 0 : -5000;
    }

    private void Scatter(Lump[] lumps, int side, float cell, float reach, bool on, Vector3 eye, int seed, float least, float most, float often)
    {
        int cx = Mathf.RoundToInt(eye.x / cell), cy = Mathf.RoundToInt(eye.z / cell);
        for (var i = 0; i < lumps.Length; i++)
        {
            var l = lumps[i];
            if (!on)
            {
                if (l.Object.activeSelf) l.Object.SetActive(false);
                continue;
            }
            // every cell of the ring has its own place in the array, so moving on by one cell changes one row only
            int x = cx + Around0(i % side - cx, side), y = cy + Around0(i / side - cy, side);
            if (l.X != x || l.Y != y) Lay(l, x, y, cell, seed, least, most, often);
            var far = (l.Place - eye).magnitude;
            // grows out of the haze instead of popping up; in steps, and only solid once it has its full size
            var shown = l.There ? Mathf.Ceil(8f * (1f - Gas.Smooth(reach * 0.62f, reach * 0.95f, far))) / 8f : 0f;
            if (l.Object.activeSelf != shown > 0f) l.Object.SetActive(shown > 0f);
            if (shown <= 0f) continue;
            if (!Mathf.Approximately(l.Shown, shown)) l.Object.transform.localScale = Vector3.one * (l.Size * (l.Shown = shown));
            var solid = shown >= 1f && far < reach * 0.55f;
            if (l.Collider.enabled != solid) l.Collider.enabled = solid;
            // whoever lands on one stands still with it
            if (far > 90f) l.Object.transform.Rotate(l.Axis, l.Spin * Gas.Smooth(90f, 220f, far) * Time.deltaTime, Space.Self);
        }
    }

    /// <summary>x, moved by whole rows until it lies within half a row of 0.</summary>
    private static int Around0(int x, int side) => ((x + side / 2) % side + side) % side - side / 2;

    private void Lay(Lump l, int x, int y, float cell, int seed, float least, float most, float often)
    {
        (l.X, l.Y, l.Shown) = (x, y, -1f);
        float H(int k) => Whirl.Hash(x, y, seed + k);
        l.Place = new Vector3((x + (H(0) - 0.5f) * 0.8f) * cell, (H(1) + H(2) - 1f) * _d.thickness, (y + (H(3) - 0.5f) * 0.8f) * cell);
        l.There = H(4) < often * Whirl.Density(new Vector2(l.Place.x, l.Place.z).magnitude, _d.inner, _d.outer, _d.density);
        l.Size = least + (most - least) * Mathf.Pow(H(5), 3f);     // many small ones, few huge ones
        l.Axis = new Vector3(H(6) - 0.5f, H(7) - 0.5f, H(8) - 0.5f).normalized;
        l.Spin = (H(9) - 0.5f) * 14f / Mathf.Sqrt(l.Size);
        l.Object.transform.localPosition = l.Place;
        l.Object.transform.localRotation = Quaternion.Euler(H(10) * 360f, H(11) * 360f, H(12) * 360f);
    }

    private void Dust(bool on, Vector3 eye, Vector3 sun, Transform camera)
    {
        if (_dustHolder.gameObject.activeSelf != on) _dustHolder.gameObject.SetActive(on);
        if (!on) return;
        Vector3 right = _root.InverseTransformDirection(camera.right), up = _root.InverseTransformDirection(camera.up);
        var along = Vector3.Dot(eye, sun);
        var tone = new Color(_d.color[0], _d.color[1], _d.color[2]) * (0.8f * Whirl.RingLight(along, (eye - sun * along).magnitude, _g.cloud));
        var strength = 0.17f * Whirl.Density(new Vector2(eye.x, eye.z).magnitude, _d.inner, _d.outer, _d.density);
        for (var i = 0; i < _dustBase.Length; i++)
        {
            var q = new Vector3(Gas.Wrap(_dustBase[i].x, eye.x, _d.dustBox), _dustBase[i].y, Gas.Wrap(_dustBase[i].z, eye.z, _d.dustBox)) - eye;
            float turn = i * 2.4f, size = 40f + 45f * (i % 9) / 8f;
            var a = (right * Mathf.Cos(turn) + up * Mathf.Sin(turn)) * size;
            var b = (up * Mathf.Cos(turn) - right * Mathf.Sin(turn)) * (size * 0.6f);
            (_dustQuad[4 * i], _dustQuad[4 * i + 1], _dustQuad[4 * i + 2], _dustQuad[4 * i + 3]) = (q - a - b, q + a - b, q + a + b, q - a + b);
            var c = _giant.Vertex(tone);
            c.a = strength * Gas.WispFade(q.magnitude, _d.dustBox);
            _dustColors[4 * i] = _dustColors[4 * i + 1] = _dustColors[4 * i + 2] = _dustColors[4 * i + 3] = c;
        }
        _dustHolder.localPosition = eye;
        _dust.vertices = _dustQuad;
        _dust.colors = _dustColors;
        _dust.bounds = new Bounds(Vector3.zero, Vector3.one * _d.dustBox * 2f);
    }
}
