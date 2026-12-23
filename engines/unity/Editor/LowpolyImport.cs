using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lowpoly
{
    /// <summary>
    /// Brings what lp exports into a URP project. Copy an export folder, or one of scn_bundle.py, under Assets; then
    ///   LowpolyImport.Species("Assets/.../x.scn.json")      a prefab for each variant, in a folder Prefabs beside it, with its materials and one file of meshes
    ///   LowpolyImport.Ground("Assets/.../x.ground.json")    a prefab: chunks, water, collider, and the blended material
    ///   LowpolyImport.Bundle("Assets/.../x.bundle.json")    all of these, and the scene's places in the open scene, under one object
    /// or the menu Assets > Lowpoly on the selected file. Running it again updates the prefabs in place. Needs no glTF package.
    /// </summary>
    public static class LowpolyImport
    {
        const string PieceShader = "Lowpoly/Piece", GroundShader = "Lowpoly/Ground";

        [MenuItem("Assets/Lowpoly/Import (species, ground or bundle)", true)]
        static bool Can() => Selection.assetGUIDs.Length == 1 && Kind(AssetDatabase.GUIDToAssetPath(Selection.assetGUIDs[0])) != null;
        [MenuItem("Assets/Lowpoly/Import (species, ground or bundle)")]
        static void Run()
        {
            string p = AssetDatabase.GUIDToAssetPath(Selection.assetGUIDs[0]), k = Kind(p);
            if (k == "bundle") { var g = Bundle(p); Undo.RegisterCreatedObjectUndo(g, "Import bundle"); Selection.activeObject = g; } else if (k == "ground") Selection.activeObject = Ground(p); else Selection.objects = Species(p).Values.Cast<UnityEngine.Object>().ToArray();
        }
        static string Kind(string p) => p.EndsWith(".bundle.json") ? "bundle" : p.EndsWith(".ground.json") ? "ground" : p.EndsWith(".scn.json") ? "species" : null;

        static string Join(string folder, string file)
        {
            string p = (folder + "/" + file).Replace('\\', '/');
            if (file.Contains("..") || Path.IsPathRooted(file)) throw new ArgumentException(p + ": a file outside its export folder"); return p;
        }
        static string FolderOf(string p) => Path.GetDirectoryName(p).Replace('\\', '/');
        static string MakeFolder(string parent, string name) { string p = parent + "/" + name; if (!AssetDatabase.IsValidFolder(p)) AssetDatabase.CreateFolder(parent, name); return p; }
        static Shader Find(string name) => Shader.Find(name) ?? throw new InvalidOperationException($"The shader {name} is missing: copy the plugin's engines/unity/Shaders too.");

        // ------------------------------------------------------------------ pictures and materials
        /// <summary>A picture with the settings its use asks for. colour: drawn in display values; else plain numbers (masks, heights, noise).</summary>
        public static Texture2D Picture(string path, bool colour, float cutoff = 0)
        {
            var t = AssetImporter.GetAtPath(path) as TextureImporter;
            if (!t) { AssetDatabase.ImportAsset(path); t = AssetImporter.GetAtPath(path) as TextureImporter; if (!t) throw new FileNotFoundException(path + ": no such picture under Assets"); }
            var form = colour ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Uncompressed;
            if (t.sRGBTexture != colour || t.wrapMode != TextureWrapMode.Repeat || t.alphaIsTransparency || t.anisoLevel != 8 || !t.mipmapEnabled || t.textureCompression != form || t.mipMapsPreserveCoverage != cutoff > 0)
            {
                t.textureType = TextureImporterType.Default; t.sRGBTexture = colour; t.wrapMode = TextureWrapMode.Repeat; t.filterMode = FilterMode.Bilinear; t.anisoLevel = 8; t.mipmapEnabled = true; t.alphaIsTransparency = false; t.textureCompression = form;
                t.mipMapsPreserveCoverage = cutoff > 0; t.alphaTestReferenceValue = cutoff > 0 ? cutoff : 0.5f; t.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        static Material Keep(string path, Shader shader)
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(path); if (m) { m.shader = shader; return m; }
            m = new Material(shader); AssetDatabase.CreateAsset(m, path); return m;
        }

        sealed class Look { public Material material; public List<(string slot, Color drawn, int index)> slots = new List<(string, Color, int)>(); }

        static Color Hex(string s) => ColorUtility.TryParseHtmlString(s, out var c) ? c : throw new FormatException("not a colour: " + s);

        /// <summary>One material of a glTF file, as an asset beside the prefabs; the same one for every file that names it. uri: another picture for it (a texture set), or null.</summary>
        static Look Wear(Dictionary<string, object> doc, int index, string folder, string into, Dictionary<string, Look> kept, string tail, string uri)
        {
            var m = (Dictionary<string, object>)doc.List("materials")[index]; string name = m.Str("name", "material") + tail; if (kept.TryGetValue(name, out var had)) return had;
            var look = new Look(); kept[name] = look; var pbr = m.Dict("pbrMetallicRoughness"); var e = m.Dict("extras").Dict("lowpoly"); string alpha = m.Str("alphaMode", "OPAQUE"); float cut = alpha == "MASK" ? m.Num("alphaCutoff", 0.5f) : 0;
            if (uri == null && pbr.Dict("baseColorTexture") is Dictionary<string, object> b) { var t = (Dictionary<string, object>)doc.List("textures")[(int)b.Num("index")]; uri = ((Dictionary<string, object>)doc.List("images")[(int)t.Num("source")]).Str("uri"); }
            var a = look.material = Keep(into + "/" + name + ".mat", Find(PieceShader)); a.SetTexture("_BaseMap", uri == null ? null : Picture(Join(folder, uri), true, cut)); a.SetFloat("_Cutoff", cut); a.SetFloat("_Cull", m.Yes("doubleSided") ? 0 : 2); a.doubleSidedGI = m.Yes("doubleSided"); a.enableInstancing = true;
            var f = pbr.Nums("baseColorFactor"); a.SetColor("_BaseColor", f == null ? Color.white : new Color(Mathf.LinearToGammaSpace(f[0]), Mathf.LinearToGammaSpace(f[1]), Mathf.LinearToGammaSpace(f[2]), f[3]));
            bool glass = alpha == "BLEND"; a.SetFloat("_SrcBlend", (float)(glass ? BlendMode.SrcAlpha : BlendMode.One)); a.SetFloat("_DstBlend", (float)(glass ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero)); a.SetFloat("_ZWrite", glass ? 0 : 1); a.SetShaderPassEnabled("ShadowCaster", !glass);       // the sun comes in through clear panes
            a.renderQueue = (int)(glass ? RenderQueue.Transparent : cut > 0 ? RenderQueue.AlphaTest : RenderQueue.Geometry); a.SetOverrideTag("RenderType", glass ? "Transparent" : cut > 0 ? "TransparentCutout" : "Opaque");
            string mask = e.Str("tint_mask"); if (mask != null) { if (tail != "" && File.Exists(Join(folder, Path.ChangeExtension(uri, null) + "_tint.png"))) mask = Path.ChangeExtension(uri, null) + "_tint.png"; a.SetTexture("_TintMask", Picture(Join(folder, mask), false)); }
            if (e.Dict("tints") is Dictionary<string, object> T) foreach (var kv in T)
            {
                int i = look.slots.Count; if (i > 2) { Debug.LogWarning($"{name}: more than 3 tint slots, {kv.Key} is left out"); break; }
                var s = (Dictionary<string, object>)kv.Value; string c = s.Str("channel", "all"); a.SetVector("_Pick" + i, c == "r" ? new Vector4(1, 0, 0, 0) : c == "g" ? new Vector4(0, 1, 0, 0) : c == "b" ? new Vector4(0, 0, 1, 0) : new Vector4(0, 0, 0, 1)); a.SetVector("_Want" + i, Vector4.zero); look.slots.Add((kv.Key, Hex(s.Str("color")), i));
            }
            EditorUtility.SetDirty(a); return look;
        }

        // ------------------------------------------------------------------ species
        public static string KeyOf(string basePiece, int seed) => basePiece + "|" + seed;

        /// <summary>Every variant of a species as a prefab: {KeyOf(base, seed): prefab}. set: one of its texture sets, or null.</summary>
        public static Dictionary<string, GameObject> Species(string sidecar, string set = null)
        {
            var d = Json.Load(sidecar); string folder = FolderOf(sidecar), slug = d.Str("slug") ?? Path.GetFileName(sidecar).Replace(".scn.json", ""), tail = set == null ? "" : "_" + set, into = MakeFolder(folder, "Prefabs"); var made = new Dictionary<string, GameObject>(); var kept = new Dictionary<string, Look>(); var meshes = new List<Mesh>();
            string meshPath = into + "/" + slug + tail + ".meshes.asset"; var store = Store(meshPath); var swaps = set == null ? null : d.Dict("files").Dict("sets").Get(set); var names = d.Dict("materials"); if (set != null && swaps == null) throw new ArgumentException($"{slug} has no texture set {set}");
            string Swap(string material)                                                  // the set's picture for a material of the file, or null: its own
            {
                if (swaps is string one) return one; if (!(swaps is Dictionary<string, object> S)) return null;
                foreach (var kv in names) if (((Dictionary<string, object>)kv.Value).Str("name") == material) return S.Str(kv.Key); return null;
            }
            foreach (Dictionary<string, object> v in d.List("variants"))
            {
                var files = v.List("files").Cast<string>().ToList(); string stem = Path.GetFileNameWithoutExtension(files[0]); var root = new GameObject(stem + tail);
                try
                {
                    var piece = root.AddComponent<LowpolyPiece>(); piece.species = slug; piece.basePiece = v.Str("base"); piece.seed = (int)v.Num("seed"); var steps = new List<Renderer[]>();
                    for (int l = 0; l < files.Count; l++)
                    {
                        var g = new GltfFile(Join(folder, files[l])); var host = files.Count > 1 ? Child(root.transform, "lod" + l) : root.transform; Build(g, host, piece, l == 0, stem + (l > 0 ? "_lod" + l : ""), meshes, i => Wear(g.Doc, i, folder, into, kept, tail, set == null ? null : Swap(((Dictionary<string, object>)g.Doc.List("materials")[i]).Str("name")))); steps.Add(host.GetComponentsInChildren<Renderer>(true));
                    }
                    piece.renderers = root.GetComponentsInChildren<Renderer>(true);
                    if (steps.Count > 1) { var lod = root.AddComponent<LODGroup>(); lod.SetLODs(steps.Select((r, l) => new LOD(l + 1 == steps.Count ? 0.02f : 0.25f / (1 + l * 2), r)).ToArray()); lod.RecalculateBounds(); }
                    foreach (var m in meshes) if (!AssetDatabase.Contains(m)) AssetDatabase.AddObjectToAsset(m, store);
                    made[KeyOf(piece.basePiece, piece.seed)] = PrefabUtility.SaveAsPrefabAsset(root, into + "/" + root.name + ".prefab");
                }
                finally { UnityEngine.Object.DestroyImmediate(root); }
            }
            EditorUtility.SetDirty(store); AssetDatabase.SaveAssets(); return made;
        }

        /// <summary>The file that holds a species' meshes: emptied, not replaced, so that it keeps its identity.</summary>
        static ScriptableObject Store(string path)
        {
            var s = AssetDatabase.LoadAssetAtPath<MeshStore>(path); if (!s) { s = ScriptableObject.CreateInstance<MeshStore>(); AssetDatabase.CreateAsset(s, path); }
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(path)) if (o is Mesh) UnityEngine.Object.DestroyImmediate(o, true); return s;
        }

        static Transform Child(Transform parent, string name) { var t = new GameObject(name).transform; t.SetParent(parent, false); return t; }

        static void Build(GltfFile g, Transform host, LowpolyPiece piece, bool full, string stem, List<Mesh> meshes, Func<int, Look> wear)
        {
            var nodes = g.Doc.List("nodes").Cast<Dictionary<string, object>>().ToList(); var roots = ((Dictionary<string, object>)g.Doc.List("scenes")[(int)g.Doc.Num("scene")]).Nums("nodes");
            foreach (float r in roots) Put((int)r, host, Vector3.zero);
            void Put(int i, Transform parent, Vector3 mirror)
            {
                var n = nodes[i]; string name = n.Str("name", "node"); var t = Child(parent, name); var e = n.Dict("extras"); if (e.Dict("lowpoly") is Dictionary<string, object> inner && !e.ContainsKey("of")) e = inner;
                t.localPosition = GltfFile.Point(n.Nums("translation")); t.localRotation = GltfFile.Turn(n.Nums("rotation")); var s = n.Nums("scale"); if (s != null) t.localScale = new Vector3(s[0], s[1], s[2]);
                if (n.ContainsKey("mesh"))
                {
                    var m = g.Mesh((int)n.Num("mesh"), out var mats); m.name = stem + "." + name; meshes.Add(m); t.gameObject.AddComponent<MeshFilter>().sharedMesh = m; var r = t.gameObject.AddComponent<MeshRenderer>(); var looks = mats.Select(wear).ToArray(); r.sharedMaterials = looks.Select(l => l.material).ToArray();
                    for (int k = 0; k < looks.Length; k++) foreach (var (slot, drawn, index) in looks[k].slots) { var S = piece.slots.Find(x => x.name == slot); if (S == null) piece.slots.Add(S = new LowpolyPiece.Slot { name = slot, drawn = drawn, color = drawn }); S.on.Add(new LowpolyPiece.Wear { renderer = r, material = k, index = index }); }
                }
                // every level of detail has the nodes: one of them alone would leave a hidden roof or an open door as it was in the others
                if (e != null && e.Str("of") is string key && (e.Yes("hide") || !e.Yes("shown", true) || e.Str("move") != null))
                {
                    string move = e.Str("move"); var q = new LowpolyPiece.Node { key = key, transform = t, hides = e.Yes("hide") || !e.Yes("shown", true), shown = e.Yes("shown", true), seconds = e.Dict("motion").Num("open_s", 0.7f) };
                    if (move != null) { var ax = e.Nums("axis"); var range = e.Nums("range"); q.motion = move == "slide" ? LowpolyPiece.Motion.Slide : LowpolyPiece.Motion.Turn; q.axis = move == "slide" ? GltfFile.Point(ax) : GltfFile.TurnAxis(ax); q.from = range[0]; q.to = range[1]; q.value = e.Num("state"); q.origin = t.localPosition - (move == "slide" ? q.axis * q.value : Vector3.zero); }
                    piece.nodes.Add(q); if (!q.shown) t.gameObject.SetActive(false);
                }
                if (full && e != null) Solid(t, name, e, stem, meshes);
                foreach (float c in n.Nums("children") ?? Array.Empty<float>()) Put((int)c, t, mirror);
            }
        }

        /// <summary>A collider for what the export marks: collide.box, collide.cylinder, collide.mesh (rubble, a floor with holes), and walk, the floors and ramps one stands on.</summary>
        static void Solid(Transform t, string name, Dictionary<string, object> e, string stem, List<Mesh> meshes)
        {
            if (name.StartsWith("collide.mesh"))
            {
                var m = new Mesh { name = stem + "." + name }; m.SetVertices(e.List("points").Select(p => GltfFile.Point(JsonRead.Nums(p))).ToList()); m.SetTriangles(e.List("triangles").Select(q => JsonRead.Nums(q)).SelectMany(q => new[] { (int)q[0], (int)q[2], (int)q[1] }).ToArray(), 0); m.RecalculateNormals(); meshes.Add(m); t.gameObject.AddComponent<MeshCollider>().sharedMesh = m; return;
            }
            var s = e.Nums("size"); if (s == null) return; var size = new Vector3(s[0], s[1], s[2]);
            if (name.StartsWith("collide.box")) t.gameObject.AddComponent<BoxCollider>().size = size;
            else if (name.StartsWith("collide.cylinder")) { var P = new List<Vector2>(); for (int i = 0; i < 10; i++) { float a = i * Mathf.PI / 5; P.Add(new Vector2(Mathf.Cos(a) * size.x / 2, Mathf.Sin(a) * size.z / 2)); } var c = t.gameObject.AddComponent<MeshCollider>(); var m = Prism(P, size.y); m.name = stem + "." + name; meshes.Add(m); c.sharedMesh = m; c.convex = true; }
            else if (name.StartsWith("walk"))
            {
                // the outline is in the piece's own x and z, not about the mark
                var P = Ring(e.Get("polygon"), t.localPosition); var H = e.List("holes").Select(h => Ring(h, t.localPosition)).Where(h => h.Count > 2).ToList(); float w = size.x * size.z;
                if (P.Count < 3 || H.Count == 0 && Mathf.Abs(Mathf.Abs(Area(P)) - w) < 1e-3f * w) { var b = t.gameObject.AddComponent<BoxCollider>(); b.size = new Vector3(size.x, 0.1f, size.z); b.center = new Vector3(0, -0.05f, 0); return; }
                var T = Triangles(P, H, out var all); var m = new Mesh { name = stem + "." + name }; m.SetVertices(all.Select(p => new Vector3(p.x, 0, p.y)).ToList()); m.SetTriangles(T, 0); m.RecalculateNormals(); meshes.Add(m); t.gameObject.AddComponent<MeshCollider>().sharedMesh = m;
            }
        }

        static List<Vector2> Ring(object polygon, Vector3 at) => polygon is List<object> l ? l.Select(p => JsonRead.Nums(p)).Select(p => new Vector2(-p[0] - at.x, p[1] - at.z)).ToList() : new List<Vector2>();
        static float Area(List<Vector2> P) { float a = 0; for (int i = 0; i < P.Count; i++) { var p = P[i]; var q = P[(i + 1) % P.Count]; a += p.x * q.y - q.x * p.y; } return a / 2; }
        static float Side(Vector2 a, Vector2 b, Vector2 c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);

        /// <summary>A flat area with holes as triangles that look up: each hole is joined to the rim by a cut, then ears are taken off.</summary>
        public static int[] Triangles(List<Vector2> rim, List<List<Vector2>> holes, out List<Vector2> corners)
        {
            var L = Area(rim) < 0 ? Enumerable.Reverse(rim).ToList() : rim.ToList();
            foreach (var h0 in holes.OrderByDescending(h => h.Max(p => p.x)))
            {
                var h = Area(h0) > 0 ? Enumerable.Reverse(h0).ToList() : h0; int bi = 0, bj = 0; float best = float.MaxValue;
                for (int i = 0; i < L.Count; i++) for (int j = 0; j < h.Count; j++) { float d = (L[i] - h[j]).sqrMagnitude; if (d < best && Free(L[i], h[j], L, h)) { best = d; bi = i; bj = j; } }
                var cut = new List<Vector2>(); for (int k = 0; k <= h.Count; k++) cut.Add(h[(bj + k) % h.Count]); cut.Add(L[bi]); L.InsertRange(bi + 1, cut);
            }
            corners = L; var I = Enumerable.Range(0, L.Count).ToList(); var T = new List<int>(); int turns = 0;
            for (int i = 0; I.Count > 2 && turns <= I.Count;)
            {
                int n = I.Count, a = I[(i + n - 1) % n], b = I[i % n], c = I[(i + 1) % n]; float s = Side(L[a], L[b], L[c]); bool flat = Mathf.Abs(s) < 1e-7f;
                bool ear = flat || s > 0 && !I.Any(k => k != a && k != b && k != c && L[k] != L[a] && L[k] != L[b] && L[k] != L[c] && Side(L[a], L[b], L[k]) >= 0 && Side(L[b], L[c], L[k]) >= 0 && Side(L[c], L[a], L[k]) >= 0);
                if (ear) { if (!flat) { T.Add(a); T.Add(c); T.Add(b); } I.RemoveAt(i % n); turns = 0; if (I.Count > 0) i %= I.Count; } else { i = (i + 1) % n; turns++; }
            }
            return T.ToArray();
        }
        static bool Free(Vector2 a, Vector2 b, params List<Vector2>[] rings)
        {
            foreach (var r in rings) for (int i = 0; i < r.Count; i++) { var p = r[i]; var q = r[(i + 1) % r.Count]; if (p == a || q == a || p == b || q == b) continue; if (Side(a, b, p) * Side(a, b, q) < 0 && Side(p, q, a) * Side(p, q, b) < 0) return false; }
            return true;
        }
        static Mesh Prism(List<Vector2> P, float h)
        {
            var V = new List<Vector3>(); var T = new List<int>(); int n = P.Count; foreach (float y in new[] { -h / 2, h / 2 }) foreach (var p in P) V.Add(new Vector3(p.x, y, p.y));
            for (int i = 0; i < n; i++) { int j = (i + 1) % n; T.AddRange(new[] { i, i + n, j, j, i + n, j + n }); if (i > 1) T.AddRange(new[] { 0, i - 1, i, n, n + i, n + i - 1 }); }
            var m = new Mesh(); m.SetVertices(V); m.SetTriangles(T, 0); m.RecalculateNormals(); return m;
        }

        // ------------------------------------------------------------------ ground
        public static GameObject Ground(string sidecar)
        {
            var d = Json.Load(sidecar); if (d.Str("kind") != "patch") throw new ArgumentException(sidecar + ": the pieces of an edge kit are single files; this takes a patch");
            string folder = FolderOf(sidecar), slug = Path.GetFileName(sidecar).Replace(".ground.json", ""), into = MakeFolder(folder, "Prefabs"); var L = d.List("layers").Cast<Dictionary<string, object>>().ToList(); var b = d.Dict("blend"); var drift = d.Dict("drift"); var noise = d.Dict("noise"); var lean = noise.Nums("lean");
            var a = Keep(into + "/" + slug + ".ground.mat", Find(GroundShader)); var tile = new Vector4(4, 4, 4, 4);
            for (int i = 0; i < L.Count; i++) { tile[i] = L[i].Num("tile_m", 4); a.SetTexture("_Layer" + i, Picture(Join(folder, L[i].Str("picture")), true)); if (i > 0) a.SetTexture("_Height" + i, L[i].Str("height") is string h ? Picture(Join(folder, h), false) : null); }
            a.SetTexture("_Noise", Picture(Join(folder, noise.Str("picture")), false)); a.SetTexture("_Drift", Picture(Join(folder, drift.Str("picture")), false)); a.SetVector("_Tile", tile); a.SetVector("_Blend", new Vector4(b.Num("s"), b.Num("k"), b.Num("m"), drift.Num("amount"))); a.SetVector("_Reach", new Vector4(noise.Num("tile_m", 16), drift.Num("tile_m", 64), d.Num("wet", 0.68f), 0)); a.SetVector("_Lean", new Vector4(lean[0], lean[1], 0, 0)); a.SetFloat("_Layers", L.Count); EditorUtility.SetDirty(a);

            var g = new GltfFile(Join(folder, slug + (File.Exists(Join(folder, slug + ".gltf")) ? ".gltf" : ".glb"))); var store = Store(into + "/" + slug + ".meshes.asset"); var root = new GameObject(slug); var meshes = new List<Mesh>(); var kept = new Dictionary<string, Look>();
            try
            {
                var nodes = g.Doc.List("nodes").Cast<Dictionary<string, object>>().ToList(); var o = nodes[0].Nums("translation"); var at = o == null ? Vector3.zero : new Vector3(o[0], o[1], o[2]);
                foreach (var n in nodes.Skip(1))
                {
                    if (!n.ContainsKey("mesh")) continue; string name = n.Str("name"); bool water = name.StartsWith("water."); var m = g.Mesh((int)n.Num("mesh"), out var mats, !water, at); m.name = slug + "." + name; meshes.Add(m);
                    var t = Child(root.transform, name); t.localPosition = GltfFile.Point(new[] { at.x, at.y, at.z }); t.gameObject.AddComponent<MeshFilter>().sharedMesh = m; var r = t.gameObject.AddComponent<MeshRenderer>(); r.sharedMaterial = water ? Wear(g.Doc, mats[0], folder, into, kept, "", null).material : a; if (water) r.shadowCastingMode = ShadowCastingMode.Off;
                }
                string cp = Join(folder, slug + ".collide" + (File.Exists(Join(folder, slug + ".collide.gltf")) ? ".gltf" : ".glb"));
                if (File.Exists(cp))
                {
                    var c = new GltfFile(cp); foreach (var n in c.Doc.List("nodes").Cast<Dictionary<string, object>>()) if (n.Str("name") == "collide" && n.ContainsKey("mesh")) { var m = c.Mesh((int)n.Num("mesh"), out _); m.name = slug + ".collide"; meshes.Add(m); var t = Child(root.transform, "collide"); t.localPosition = GltfFile.Point(new[] { at.x, at.y, at.z }); t.gameObject.AddComponent<MeshCollider>().sharedMesh = m; }
                }
                foreach (var m in meshes) AssetDatabase.AddObjectToAsset(m, store); EditorUtility.SetDirty(store); AssetDatabase.SaveAssets(); return PrefabUtility.SaveAsPrefabAsset(root, into + "/" + slug + ".prefab");
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
        }

        // ------------------------------------------------------------------ scenes
        /// <summary>Imports what a bundle names and sets its places in the open scene, under one object with the bundle's name.</summary>
        public static GameObject Bundle(string bundle)
        {
            var d = Json.Load(bundle); string folder = FolderOf(bundle); var root = new GameObject(d.Str("name", "Lowpoly")); var have = new Dictionary<string, Dictionary<string, GameObject>>(); var files = d.Dict("species");
            if (d.Str("ground") is string ground) ((GameObject)PrefabUtility.InstantiatePrefab(Ground(Join(folder, ground)))).transform.SetParent(root.transform, false);
            if (d.Dict("floor") is Dictionary<string, object> f) Floor(f, folder, root.transform, Path.GetFileName(bundle).Replace(".bundle.json", ""));
            foreach (var p in d.List("places").Cast<Dictionary<string, object>>())
            {
                string key = p.Str("species"), set = p.Str("set"), all = key + "|" + set; if (!have.TryGetValue(all, out var made)) have[all] = made = Species(Join(folder, files.Str(key)), set);
                if (!made.TryGetValue(KeyOf(p.Str("base"), (int)p.Num("seed")), out var prefab)) { Debug.LogError($"{p.Str("id")}: {key} has no base {p.Str("base")} with seed {p.Num("seed")}"); continue; }
                var o = (GameObject)PrefabUtility.InstantiatePrefab(prefab); o.name = p.Str("id"); var t = o.transform; t.SetParent(root.transform, false); t.localPosition = GltfFile.Point(p.Nums("pos")); t.localRotation = GltfFile.Turn(p.Nums("q")); var s = p.Get("scale") is double one ? new[] { (float)one, (float)one, (float)one } : p.Nums("scale"); t.localScale = new Vector3(s[0], s[1], s[2]);
                var piece = o.GetComponent<LowpolyPiece>(); foreach (string h in p.List("hide").Cast<string>()) foreach (var n in piece.nodes) if (n.key == h || n.transform.name == "hide." + h) { n.shown = false; n.transform.gameObject.SetActive(false); }
                foreach (var kv in p.Dict("state") ?? new Dictionary<string, object>()) foreach (var n in piece.nodes) if (n.transform.name == "move." + kv.Key) piece.Set(n, Convert.ToSingle(kv.Value));
                foreach (var kv in p.Dict("tint") ?? new Dictionary<string, object>()) piece.Tint(kv.Key, Hex((string)kv.Value));
                PrefabUtility.RecordPrefabInstancePropertyModifications(piece); foreach (var n in piece.nodes) if (n.transform) { PrefabUtility.RecordPrefabInstancePropertyModifications(n.transform); PrefabUtility.RecordPrefabInstancePropertyModifications(n.transform.gameObject); }
            }
            return root;
        }

        static void Floor(Dictionary<string, object> f, string folder, Transform parent, string slug)
        {
            var size = f.Nums("size_m"); var tile = f.Nums("tile_m"); string into = MakeFolder(folder, "Prefabs"); float x = size[0] / 2, z = size[1] / 2; var a = Keep(into + "/" + slug + ".floor.mat", Find(PieceShader)); a.SetTexture("_BaseMap", Picture(Join(folder, f.Str("picture")), true)); a.SetFloat("_Cutoff", 0); EditorUtility.SetDirty(a);
            var m = new Mesh { name = slug + ".floor" }; m.SetVertices(new[] { new Vector3(x, 0, -z), new Vector3(-x, 0, -z), new Vector3(-x, 0, z), new Vector3(x, 0, z) }); m.SetNormals(Enumerable.Repeat(Vector3.up, 4).ToArray()); m.SetUVs(0, new[] { new Vector2(-x / tile[0], 1 + z / tile[1]), new Vector2(x / tile[0], 1 + z / tile[1]), new Vector2(x / tile[0], 1 - z / tile[1]), new Vector2(-x / tile[0], 1 - z / tile[1]) }); m.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0); m.RecalculateBounds();
            var store = Store(into + "/" + slug + ".floor.asset"); AssetDatabase.AddObjectToAsset(m, store); var t = Child(parent, "floor"); t.gameObject.AddComponent<MeshFilter>().sharedMesh = m; t.gameObject.AddComponent<MeshRenderer>().sharedMaterial = a; var c = t.gameObject.AddComponent<BoxCollider>(); c.center = new Vector3(0, -0.05f, 0); c.size = new Vector3(size[0], 0.1f, size[1]);
        }
    }
}
