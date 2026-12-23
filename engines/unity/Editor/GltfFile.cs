using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace Lowpoly
{
    /// <summary>JSON as Dictionary, List, string, double, bool and null: enough for the files lp writes, and no package.</summary>
    public sealed class Json
    {
        readonly string _s; int _i;
        Json(string s) { _s = s; }
        public static object Parse(string s) { var j = new Json(s); var v = j.Value(); j.Space(); if (j._i != s.Length) throw j.Bad("text after the end"); return v; }
        public static Dictionary<string, object> Load(string path) { try { return (Dictionary<string, object>)Parse(File.ReadAllText(path)); } catch (Exception e) when (e is FormatException || e is InvalidCastException) { throw new FormatException(path + ": " + e.Message); } }
        FormatException Bad(string what) => new FormatException($"JSON, character {_i}: {what}");
        void Space() { while (_i < _s.Length && char.IsWhiteSpace(_s[_i])) _i++; }
        object Value()
        {
            Space(); if (_i >= _s.Length) throw Bad("it ends too early");
            char c = _s[_i];
            if (c == '{')
            {
                var d = new Dictionary<string, object>(); _i++; Space(); if (_s[_i] == '}') { _i++; return d; }
                while (true) { Space(); string k = Text(); Space(); if (_s[_i++] != ':') throw Bad("a colon is missing"); d[k] = Value(); Space(); char e = _s[_i++]; if (e == '}') return d; if (e != ',') throw Bad("a comma is missing"); }
            }
            if (c == '[')
            {
                var l = new List<object>(); _i++; Space(); if (_s[_i] == ']') { _i++; return l; }
                while (true) { l.Add(Value()); Space(); char e = _s[_i++]; if (e == ']') return l; if (e != ',') throw Bad("a comma is missing"); }
            }
            if (c == '"') return Text();
            foreach (var (w, v) in new (string, object)[] { ("true", true), ("false", false), ("null", null) }) if (string.CompareOrdinal(_s, _i, w, 0, w.Length) == 0) { _i += w.Length; return v; }
            int a = _i; while (_i < _s.Length && "+-.0123456789eE".IndexOf(_s[_i]) >= 0) _i++;
            if (!double.TryParse(_s.Substring(a, _i - a), NumberStyles.Float, CultureInfo.InvariantCulture, out double n)) throw Bad("not a value");
            return n;
        }
        string Text()
        {
            if (_s[_i++] != '"') throw Bad("a quotation mark is missing");
            var b = new StringBuilder();
            while (true)
            {
                char c = _s[_i++]; if (c == '"') return b.ToString(); if (c != '\\') { b.Append(c); continue; }
                c = _s[_i++];
                if (c == 'u') { b.Append((char)Convert.ToInt32(_s.Substring(_i, 4), 16)); _i += 4; } else b.Append(c == 'n' ? '\n' : c == 't' ? '\t' : c == 'r' ? '\r' : c == 'b' ? '\b' : c == 'f' ? '\f' : c);
            }
        }
    }

    /// <summary>Reading what Json gives, with a default for what is missing.</summary>
    public static class JsonRead
    {
        public static object Get(this Dictionary<string, object> d, string k) => d != null && d.TryGetValue(k, out var v) ? v : null;
        public static Dictionary<string, object> Dict(this Dictionary<string, object> d, string k) => d.Get(k) as Dictionary<string, object>;
        public static List<object> List(this Dictionary<string, object> d, string k) => d.Get(k) as List<object> ?? new List<object>();
        public static string Str(this Dictionary<string, object> d, string k, string or = null) => d.Get(k) as string ?? or;
        public static float Num(this Dictionary<string, object> d, string k, float or = 0) => d.Get(k) is double v ? (float)v : or;
        public static bool Yes(this Dictionary<string, object> d, string k, bool or = false) => d.Get(k) is bool v ? v : or;
        public static float[] Nums(this Dictionary<string, object> d, string k) => Nums(d.Get(k));
        public static float[] Nums(object v) { if (!(v is List<object> l)) return null; var a = new float[l.Count]; for (int i = 0; i < a.Length; i++) a[i] = Convert.ToSingle(l[i], CultureInfo.InvariantCulture); return a; }
    }

    /// <summary>
    /// The glTF 2 that lp writes (.gltf with its .bin, or .glb): nodes, triangles, materials' names and extras. glTF is right-handed, Unity left-handed: x is turned round here and nowhere else, so
    /// that a piece's front stays +Z. (x, y, z) becomes (-x, y, z), a turn (x, y, z, w) becomes (x, -y, -z, w), and triangles run the other way.
    /// </summary>
    public sealed class GltfFile
    {
        public readonly Dictionary<string, object> Doc; public readonly string Folder; readonly List<byte[]> _bin = new List<byte[]>();
        public GltfFile(string path)
        {
            Folder = Path.GetDirectoryName(path); var raw = File.ReadAllBytes(path); byte[] chunk = null;
            if (raw.Length > 12 && raw[0] == 'g' && raw[1] == 'l' && raw[2] == 'T' && raw[3] == 'F')
            {
                int n = BitConverter.ToInt32(raw, 12); Doc = (Dictionary<string, object>)Json.Parse(Encoding.UTF8.GetString(raw, 20, n)); int at = 20 + n;
                if (at + 8 <= raw.Length) { chunk = new byte[BitConverter.ToInt32(raw, at)]; Buffer.BlockCopy(raw, at + 8, chunk, 0, chunk.Length); }
            }
            else Doc = Json.Load(path);
            foreach (Dictionary<string, object> b in Doc.List("buffers"))
            {
                string u = b.Str("uri"); const string data = ";base64,";
                _bin.Add(u == null ? chunk : u.StartsWith("data:") ? Convert.FromBase64String(u.Substring(u.IndexOf(data, StringComparison.Ordinal) + data.Length)) : File.ReadAllBytes(Path.Combine(Folder, Uri.UnescapeDataString(u))));
            }
        }

        public static Vector3 Point(float[] v) => v == null ? Vector3.zero : new Vector3(-v[0], v[1], v[2]);
        public static Quaternion Turn(float[] q) => q == null ? Quaternion.identity : new Quaternion(q[0], -q[1], -q[2], q[3]);
        /// <summary>An axis to turn about, as Quaternion.AngleAxis takes it with the file's own angle.</summary>
        public static Vector3 TurnAxis(float[] a) => new Vector3(a[0], -a[1], -a[2]);

        /// <summary>An accessor's numbers, whatever it stores them as.</summary>
        public float[] Read(int accessor, out int wide)
        {
            var a = (Dictionary<string, object>)Doc.List("accessors")[accessor]; var v = (Dictionary<string, object>)Doc.List("bufferViews")[(int)a.Num("bufferView")];
            wide = a.Str("type") switch { "SCALAR" => 1, "VEC2" => 2, "VEC3" => 3, "VEC4" => 4, var t => throw new FormatException("accessor type " + t) };
            int kind = (int)a.Num("componentType"), size = kind == 5126 || kind == 5125 ? 4 : kind == 5123 || kind == 5122 ? 2 : 1, n = (int)a.Num("count"), at = (int)(v.Num("byteOffset") + a.Num("byteOffset")), step = (int)v.Num("byteStride", size * wide);
            bool share = a.Yes("normalized"); var b = _bin[(int)v.Num("buffer")]; var o = new float[n * wide];
            for (int i = 0; i < n; i++) for (int k = 0; k < wide; k++)
            {
                int p = at + i * step + k * size;
                o[i * wide + k] = kind switch { 5126 => BitConverter.ToSingle(b, p), 5125 => BitConverter.ToUInt32(b, p), 5123 => BitConverter.ToUInt16(b, p) / (share ? 65535f : 1), 5121 => b[p] / (share ? 255f : 1), _ => throw new FormatException("component type " + kind) };
            }
            return o;
        }
        int[] Ints(int accessor) { var f = Doc.List("accessors")[accessor] as Dictionary<string, object>; if (f.Num("count") > 16000000) throw new FormatException("too many corners"); var v = Read(accessor, out _); var o = new int[v.Length]; for (int i = 0; i < o.Length; i++) o[i] = (int)v[i]; return o; }

        /// <summary>A mesh, one submesh a primitive; materials: their numbers in the file. ground: keep v as it is stored, and put the place in the file's metres (plus at) into the second uv.</summary>
        public Mesh Mesh(int index, out int[] materials, bool ground = false, Vector3 at = default)
        {
            var g = (Dictionary<string, object>)Doc.List("meshes")[index]; var prims = g.List("primitives"); var P = new List<Vector3>(); var N = new List<Vector3>(); var U = new List<Vector2>(); var W = new List<Vector3>(); var C = new List<Color>(); var T = new List<int[]>(); materials = new int[prims.Count]; bool colour = false;
            for (int k = 0; k < prims.Count; k++)
            {
                var p = (Dictionary<string, object>)prims[k]; var a = p.Dict("attributes"); int o = P.Count; materials[k] = (int)p.Num("material");
                var v = Read((int)a.Num("POSITION"), out _); for (int i = 0; i < v.Length; i += 3) { P.Add(new Vector3(-v[i], v[i + 1], v[i + 2])); W.Add(new Vector3(v[i], v[i + 1], v[i + 2]) + at); }
                int n = P.Count - o; v = a.ContainsKey("NORMAL") ? Read((int)a.Num("NORMAL"), out _) : null; for (int i = 0; i < n; i++) N.Add(v == null ? Vector3.up : new Vector3(-v[3 * i], v[3 * i + 1], v[3 * i + 2]));
                v = a.ContainsKey("TEXCOORD_0") ? Read((int)a.Num("TEXCOORD_0"), out _) : null; for (int i = 0; i < n; i++) U.Add(v == null ? Vector2.zero : new Vector2(v[2 * i], ground ? v[2 * i + 1] : 1 - v[2 * i + 1]));
                int w = 0; v = a.ContainsKey("COLOR_0") ? Read((int)a.Num("COLOR_0"), out w) : null; colour |= v != null; for (int i = 0; i < n; i++) C.Add(v == null ? Color.white : new Color(v[w * i], v[w * i + 1], v[w * i + 2], w > 3 ? v[w * i + 3] : 1));
                var t = p.ContainsKey("indices") ? Ints((int)p.Num("indices")) : null; if (t == null) { t = new int[n]; for (int i = 0; i < n; i++) t[i] = i; }
                for (int i = 0; i < t.Length; i += 3) { int b = t[i + 1]; t[i] += o; t[i + 1] = t[i + 2] + o; t[i + 2] = b + o; }
                T.Add(t);
            }
            var m = new Mesh { name = g.Str("name", "mesh"), indexFormat = P.Count > 65535 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            m.SetVertices(P); m.SetNormals(N); m.SetUVs(0, U); if (ground) m.SetUVs(1, W); if (colour) m.SetColors(C); m.subMeshCount = T.Count; for (int k = 0; k < T.Count; k++) m.SetTriangles(T[k], k, false); m.RecalculateBounds(); return m;
        }
    }
}
