using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using Zeki.Gemeinsam;

namespace ZekiBinaeresMysterium;

/// <summary>Reads the binary meshes of tools/netz.py.</summary>
public static class ModelLoader
{
    public class Model
    {
        public Mesh Mesh;
        public string[] MaterialSlots;
    }

    private static readonly Dictionary<string, Model> Cache = new();

    public static Model Load(string path)
    {
        if (Cache.TryGetValue(path, out var cached) && cached.Mesh != null) return cached;
        return Cache[path] = Read(path);
    }

    private static Model Read(string path)
    {
        using var r = new BinaryReader(File.OpenRead(path));
        if (new string(r.ReadChars(4)) != "NETZ") throw new InvalidDataException(path);
        int count = r.ReadInt32(), slots = r.ReadInt32();
        float[] Floats(int n)
        {
            var f = new float[n];
            Buffer.BlockCopy(r.ReadBytes(n * 4), 0, f, 0, n * 4);
            return f;
        }
        Vector3[] Vectors(float[] f)
        {
            var v = new Vector3[count];
            for (var i = 0; i < count; i++) v[i] = new Vector3(f[3 * i], f[3 * i + 1], f[3 * i + 2]);
            return v;
        }
        var mesh = new Mesh { name = Path.GetFileNameWithoutExtension(path) };
        if (count > 65000) mesh.indexFormat = IndexFormat.UInt32;
        mesh.vertices = Vectors(Floats(count * 3));
        mesh.normals = Vectors(Floats(count * 3));
        var t = Floats(count * 2);
        var uv = new Vector2[count];
        for (var i = 0; i < count; i++) uv[i] = new Vector2(t[2 * i], t[2 * i + 1]);
        mesh.uv = uv;
        mesh.subMeshCount = slots;
        var names = new string[slots];
        for (var s = 0; s < slots; s++)
        {
            names[s] = System.Text.Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));
            var size = r.ReadInt32();
            var tri = new int[size];
            Buffer.BlockCopy(r.ReadBytes(size * 4), 0, tri, 0, size * 4);
            mesh.SetTriangles(tri, s);
        }
        mesh.RecalculateBounds();
        mesh.RecalculateTangents();
        return new Model { Mesh = mesh, MaterialSlots = names };
    }
}

/// <summary>Puts the models and lights of placements.json onto the bodies New Horizons has built.</summary>
public static class ModelPlacer
{
    public const string Templates = "Sector/ZEKIBM_Materialvorlagen";
    private static readonly Dictionary<string, Material> Materials = new();
    private static readonly Dictionary<string, Texture2D> Textures = new();
    private static readonly Dictionary<string, Transform> DetailRoots = new();
    private static Placements _data;

    public static void PlaceAll(ZekiBinaeresMysterium mod, Placements data)
    {
        _data = data;
        Materials.Clear();
        DetailRoots.Clear();
        var count = 0;
        foreach (var p in data.props)
        {
            try
            {
                var parent = Sector(mod, p.body);
                if (parent == null)
                {
                    mod.Log($"Modell {p.name ?? p.model}: {p.body} nicht gefunden.", true);
                    continue;
                }
                if (p.detail) parent = DetailRoot(parent, p.body);
                var go = Build(mod, p.model, p.name, parent, p.position.V, p.rotation.Q, p.scale, p.collider, p.slots);
                if (go == null) continue;
                if (p.hidden) go.GetComponent<MeshRenderer>().enabled = false;
                if (p.spin != 0f) go.AddComponent<Spinner>().DegreesPerSecond = p.spin;
                Behaviours.Attach(go, p);
                go.SetActive(true);
                count++;
            }
            catch (Exception e)
            {
                mod.Log($"Modell {p.name ?? p.model} konnte nicht platziert werden: {e}", true);
            }
        }
        foreach (var l in data.lights)
        {
            var parent = Sector(mod, l.body);
            if (parent == null) continue;
            var go = new GameObject(l.name ?? "ZEKIBM_Licht");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = l.position.V;
            var light = go.AddComponent<Light>();
            light.type = LightType.Point;
            light.range = l.range;
            light.intensity = l.intensity;
            light.color = new Color(l.color.x, l.color.y, l.color.z);
            light.shadows = LightShadows.None;
            if (l.stage > 0) go.AddComponent<ShipLamp>().Stage = l.stage;
        }
        mod.Log($"{count} von {data.props.Count} Modellen platziert.");
    }

    public static Transform Sector(ZekiBinaeresMysterium mod, string body)
    {
        var go = mod.NewHorizons.GetPlanet(body);
        return go == null ? null : go.transform.Find("Sector") ?? go.transform;
    }

    private static Transform DetailRoot(Transform sector, string body)
    {
        if (DetailRoots.TryGetValue(body, out var known) && known != null) return known;
        var root = new GameObject("ZEKIBM_Details").transform;
        root.SetParent(sector, false);
        sector.gameObject.AddComponent<DetailCulling>().Root = root.gameObject;
        DetailRoots[body] = root;
        return root;
    }

    /// <summary>An inactive object with the model; the caller activates it.</summary>
    public static GameObject Build(ZekiBinaeresMysterium mod, string modelName, string name, Transform parent, Vector3 position, Quaternion rotation,
        float scale = 1f, bool collider = false, Dictionary<string, string> slots = null)
    {
        var path = Path.Combine(mod.ModHelper.Manifest.ModFolderPath, "assets/models/" + modelName + ".netz");
        if (!File.Exists(path))
        {
            mod.Log($"Modell {path} fehlt.", true);
            return null;
        }
        var model = ModelLoader.Load(path);
        var go = new GameObject(name ?? "ZEKIBM_" + modelName);
        go.SetActive(false);
        go.transform.SetParent(parent, false);
        go.transform.localPosition = position;
        go.transform.localRotation = rotation;
        go.transform.localScale = Vector3.one * scale;
        go.AddComponent<MeshFilter>().sharedMesh = model.Mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterials = model.MaterialSlots
            .Select(s => Resolve(mod, slots != null && slots.TryGetValue(s, out var other) ? other : s)).ToArray();
        renderer.shadowCastingMode = ShadowCastingMode.On;
        if (collider) go.AddComponent<MeshCollider>().sharedMesh = model.Mesh;
        Alterung.Cover(go, mod.ModHelper.Manifest.ModFolderPath, modelName);
        return go;
    }

    public static Material Resolve(ZekiBinaeresMysterium mod, string slot)
    {
        if (Materials.TryGetValue(slot, out var known) && known != null) return known;
        var aged = _data.materials.ContainsKey(slot) ? null : Alterung.Variant(slot, mod.ModHelper.Manifest.ModFolderPath, s => Resolve(mod, s));
        if (aged != null) return Materials[slot] = aged;
        if (!_data.materials.TryGetValue(slot, out var d))
        {
            mod.Log($"Material {slot} ist nicht beschrieben.", true);
            d = new MaterialData();
        }
        var m = (d.nomai >= 0 ? NomaiMaterial(mod, d.nomai) : null) ?? Make(mod, slot, d);
        Materials[slot] = m;
        return m;
    }

    private static Material Make(ZekiBinaeresMysterium mod, string slot, MaterialData d)
    {
        var c = new Color(d.color[0], d.color[1], d.color[2], d.color.Length > 3 ? d.color[3] : 1f);
        if (d.kind is "leuchten" or "glas")
            return new Material(Shader.Find("Sprites/Default") ?? Shader.Find("Standard")) { name = "ZEKIBM_" + slot, color = c };
        var m = new Material(Shader.Find("Standard")) { name = "ZEKIBM_" + slot, color = c };
        if (!string.IsNullOrEmpty(d.texture)) m.mainTexture = LoadTexture(mod, d.texture);
        m.SetFloat("_Glossiness", d.gloss);
        m.SetFloat("_Metallic", d.metal);
        return m;
    }

    private static Texture2D LoadTexture(ZekiBinaeresMysterium mod, string file)
    {
        if (Textures.TryGetValue(file, out var known) && known != null) return known;
        var path = Path.Combine(mod.ModHelper.Manifest.ModFolderPath, file);
        if (!File.Exists(path))
        {
            mod.Log($"Textur {file} fehlt.", true);
            return null;
        }
        var tex = new Texture2D(2, 2, TextureFormat.RGB24, true) { name = file, wrapMode = TextureWrapMode.Repeat, anisoLevel = 4 };
        tex.LoadImage(File.ReadAllBytes(path));
        tex.Compress(true);
        tex.Apply(true, true);   // frees the copy in main memory
        Textures[file] = tex;
        return tex;
    }

    /// <summary>The n-th most used opaque material of the hidden copies of real Nomai buildings on Stumm.</summary>
    private static Material NomaiMaterial(ZekiBinaeresMysterium mod, int rank)
    {
        var body = mod.NewHorizons.GetPlanet("Stumm");
        var root = body == null ? null : body.transform.Find(Templates);
        if (root == null) return null;
        var usage = new Dictionary<Material, float>();
        foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            var size = r.bounds.size;
            var weight = Mathf.Max(1f, size.x * size.y + size.y * size.z + size.x * size.z);
            foreach (var m in r.sharedMaterials)
            {
                if (m == null || m.shader == null || m.renderQueue >= 2450) continue;
                var s = m.shader.name.ToLowerInvariant();
                if (s.Contains("particle") || s.Contains("transparent") || s.Contains("additive") || s.Contains("fog")) continue;
                usage[m] = usage.TryGetValue(m, out var w) ? w + weight : weight;
            }
        }
        var ordered = usage.OrderByDescending(kv => kv.Value).Select(kv => kv.Key).ToList();
        return ordered.Count == 0 ? null : ordered[Mathf.Min(rank, ordered.Count - 1)];
    }
}
