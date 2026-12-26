using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Zeki.Gemeinsam;

/// <summary>
/// The wear and tear of tools/nomai_alter.py in the game: the extra material slots (*Bruch, *Alt, *Patina, *Tot) and the
/// skin of dirt, streaks, cracks and verdigris that lies over a model (assets/models/&lt;model&gt;.alt).
/// Compiled into the DLL of every mod that has Nomai models of its own.
/// </summary>
public static class Alterung
{
    private static readonly Dictionary<string, Mesh> Meshes = new();
    private static readonly Dictionary<string, Material> Materials = new();
    private static readonly Dictionary<string, Texture2D> Textures = new();

    /// <summary>The material of an aged slot, or null when the slot is an ordinary one. resolve gives the material of the slot it derives from.</summary>
    public static Material Variant(string slot, string modFolder, Func<string, Material> resolve)
    {
        if (slot.EndsWith("Alt"))
        {
            var from = resolve(slot.Substring(0, slot.Length - 3));
            var m = new Material(from) { name = slot };
            if (m.HasProperty("_Color")) m.color = Color.Lerp(m.color, m.color * new Color(0.62f, 0.60f, 0.58f), 0.8f);
            return m;
        }
        if (slot.EndsWith("Bruch")) return Matt(slot, Picture(modFolder, "bruch.jpg", false), Color.white, 0.05f, 0f);
        if (slot.EndsWith("Patina")) return Matt(slot, Picture(modFolder, "patina.jpg", false), Color.white, 0.2f, 0.15f);
        if (slot.EndsWith("Tot")) return Matt(slot, null, new Color(0.10f, 0.12f, 0.15f), 0.7f, 0f);
        return null;
    }

    private static Material Matt(string name, Texture2D texture, Color color, float gloss, float metal)
    {
        var m = new Material(Shader.Find("Standard")) { name = name, color = color, mainTexture = texture };
        m.SetFloat("_Glossiness", gloss);
        m.SetFloat("_Metallic", metal);
        return m;
    }

    /// <summary>Lays the skin of a model over the object that shows it. Models without one are left alone.</summary>
    public static void Cover(GameObject model, string modFolder, string modelName)
    {
        var file = Path.Combine(modFolder, "assets/models/" + modelName + ".alt");
        if (!Meshes.TryGetValue(file, out var mesh) || mesh == null)
        {
            if (!File.Exists(file)) return;
            Meshes[file] = mesh = Read(file);
        }
        var go = new GameObject("Alterung");
        go.transform.SetParent(model.transform, false);
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterials = new[]
        {
            Dirt(modFolder, "schmutz_wand.png", new Color(0.020f, 0.016f, 0.012f)),
            Dirt(modFolder, "schmutz_boden.png", new Color(0.020f, 0.016f, 0.012f)),
            Dirt(modFolder, null, new Color(0.012f, 0.010f, 0.008f)),
            Dirt(modFolder, "schmutz_boden.png", new Color(0.045f, 0.085f, 0.065f)),
        };
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        go.AddComponent<SkinFade>();
    }

    private static Material Dirt(string modFolder, string picture, Color color)
    {
        var key = modFolder + picture + color;
        if (Materials.TryGetValue(key, out var known) && known != null) return known;
        // drawn right after the solid things, so fog, glass and glowing clouds stay in front of it
        return Materials[key] = new Material(Shader.Find("Sprites/Default"))
        {
            name = "Zeki_Schmutz", color = color, mainTexture = picture == null ? Texture2D.whiteTexture : Picture(modFolder, picture, true), renderQueue = 2455,
        };
    }

    /// <summary>mask: a grey picture becomes a white one with that much opacity.</summary>
    private static Texture2D Picture(string modFolder, string name, bool mask)
    {
        var file = Path.Combine(modFolder, "assets/textures/" + name);
        if (Textures.TryGetValue(file, out var known) && known != null) return known;
        if (!File.Exists(file)) return null;
        var tex = new Texture2D(2, 2, TextureFormat.RGBA32, true);
        tex.LoadImage(File.ReadAllBytes(file));
        if (mask)
        {
            var grey = tex.GetPixels32();
            for (var i = 0; i < grey.Length; i++) grey[i] = new Color32(255, 255, 255, grey[i].r);
            var white = new Texture2D(tex.width, tex.height, TextureFormat.RGBA32, true);
            white.SetPixels32(grey);
            UnityEngine.Object.Destroy(tex);
            tex = white;
        }
        tex.name = name;
        tex.wrapMode = TextureWrapMode.Repeat;
        tex.anisoLevel = 4;
        tex.Apply(true);
        tex.Compress(true);
        tex.Apply(false, true);
        return Textures[file] = tex;
    }

    /// <summary>The format is described at write_alt in tools/nomai_alter.py.</summary>
    private static Mesh Read(string file)
    {
        using var r = new BinaryReader(File.OpenRead(file));
        if (new string(r.ReadChars(4)) != "ALTR") throw new InvalidDataException(file);
        var positions = new List<Vector3>();
        var uvs = new List<Vector2>();
        var colors = new List<Color32>();
        var parts = new List<int[]>();
        while (r.BaseStream.Position < r.BaseStream.Length)
        {
            int count = r.ReadInt32(), corners = r.ReadInt32(), first = positions.Count;
            var p = Floats(r, count * 3);
            for (var i = 0; i < count; i++) positions.Add(new Vector3(p[3 * i], p[3 * i + 1], p[3 * i + 2]));
            var t = Floats(r, count * 2);
            for (var i = 0; i < count; i++) uvs.Add(new Vector2(t[2 * i], t[2 * i + 1]));
            foreach (var a in r.ReadBytes(count)) colors.Add(new Color32(255, 255, 255, a));
            var index = new int[corners];
            Buffer.BlockCopy(r.ReadBytes(corners * 4), 0, index, 0, corners * 4);
            for (var i = 0; i < corners; i++) index[i] += first;
            parts.Add(index);
        }
        var mesh = new Mesh { name = Path.GetFileName(file) };
        if (positions.Count > 65000) mesh.indexFormat = IndexFormat.UInt32;
        mesh.SetVertices(positions);
        mesh.SetUVs(0, uvs);
        mesh.SetColors(colors);
        mesh.subMeshCount = parts.Count;
        for (var i = 0; i < parts.Count; i++) mesh.SetTriangles(parts[i], i);
        mesh.RecalculateBounds();
        return mesh;
    }

    private static float[] Floats(BinaryReader r, int n)
    {
        var f = new float[n];
        Buffer.BlockCopy(r.ReadBytes(n * 4), 0, f, 0, n * 4);
        return f;
    }
}

/// <summary>Fades the skin of dirt out with the distance: far away it would show through fog and flicker.</summary>
public class SkinFade : MonoBehaviour
{
    private MeshRenderer _renderer;
    private MaterialPropertyBlock _block;
    private float _far, _shown = 1f, _next;

    public void Awake()
    {
        _renderer = GetComponent<MeshRenderer>();
        _block = new MaterialPropertyBlock();
    }

    public void Start() => _far = 70f + _renderer.bounds.extents.magnitude * 5f;

    public void Update()
    {
        if (Time.time < _next) return;
        _next = Time.time + UnityEngine.Random.Range(0.1f, 0.2f);
        var camera = Locator.GetActiveCamera();
        if (camera == null) return;
        var distance = Mathf.Sqrt(_renderer.bounds.SqrDistance(camera.transform.position));
        var show = Mathf.Clamp01(3f - 3f * distance / _far);
        if (Mathf.Abs(show - _shown) < 0.02f && (show > 0f) == _renderer.enabled) return;
        _shown = show;
        _renderer.enabled = show > 0f;
        for (var i = 0; i < _renderer.sharedMaterials.Length; i++)
        {
            var color = _renderer.sharedMaterials[i].color;
            color.a = show;
            _block.SetColor("_Color", color);
            _renderer.SetPropertyBlock(_block, i);
        }
    }
}
