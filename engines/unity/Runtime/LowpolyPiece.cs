using System;
using System.Collections.Generic;
using UnityEngine;

namespace Lowpoly
{
    /// <summary>
    /// What one copy of an imported piece can do: show or hide a named node (a roof, a storey), move one (a door, a drawer) and wear other colours. When any of it happens is the game's to say.
    /// The importer fills it in, with the nodes of every level of detail; nothing here allocates per frame.
    /// Colours go through a MaterialPropertyBlock, so every copy shares its materials. A copy without own colours has no block at all, and stays in the SRP batcher.
    /// </summary>
    [ExecuteAlways, DisallowMultipleComponent, AddComponentMenu("Lowpoly/Piece")]
    public sealed class LowpolyPiece : MonoBehaviour
    {
        public enum Motion { None, Turn, Slide }

        [Serializable]
        public sealed class Node
        {
            [Tooltip("Its name in the species: several copies of a part share it")] public string key;
            public Transform transform;
            [Tooltip("May be hidden by the game")] public bool hides;
            public bool shown = true;
            public Motion motion;
            [Tooltip("In the parent's space, as the importer turned it")] public Vector3 axis = Vector3.up;
            [Tooltip("The place at value 0")] public Vector3 origin;
            [Tooltip("Degrees, or metres for a slide")] public float from, to, value;
            [Tooltip("Seconds from one end to the other")] public float seconds = 0.7f;
            [NonSerialized] public float target;
            [NonSerialized] public bool moving;
        }

        /// <summary>Where a colour shows: a material of a renderer, and which of the shader's three slots.</summary>
        [Serializable]
        public struct Wear { public Renderer renderer; public int material; public int index; }

        [Serializable]
        public sealed class Slot
        {
            public string name;
            [Tooltip("What the pictures are drawn in; the light in them is measured against it")] public Color drawn = Color.white;
            public Color color = Color.white;
            public bool own;
            public List<Wear> on = new List<Wear>();
        }

        public string species, basePiece;
        public int seed;
        public List<Node> nodes = new List<Node>();
        public List<Slot> slots = new List<Slot>();
        public Renderer[] renderers = Array.Empty<Renderer>();

        static MaterialPropertyBlock s_block;
        static readonly int[] WantId = { Shader.PropertyToID("_Want0"), Shader.PropertyToID("_Want1"), Shader.PropertyToID("_Want2") };

        void OnEnable() { foreach (var n in nodes) Place(n); Dress(); enabled = true; }

        /// <summary>Shows or hides every node of that name with all that hangs on it. False: there is none.</summary>
        public bool Show(string key, bool on)
        {
            bool any = false;
            foreach (var n in nodes) if (n.key == key && n.transform) { n.shown = on; n.transform.gameObject.SetActive(on); any = true; }
            return any;
        }

        /// <summary>Puts a moving node at a value: degrees, or metres for a slide; held within its range.</summary>
        public bool Set(string key, float value)
        {
            bool any = false;
            foreach (var n in nodes) if (n.key == key && n.motion != Motion.None) { Set(n, value); any = true; }
            return any;
        }

        /// <summary>The same for one node alone.</summary>
        public void Set(Node n, float value) { n.value = n.target = Limit(n, value); n.moving = false; Place(n); }

        /// <summary>Opens or closes, in the node's own time.</summary>
        public bool Open(string key, bool open = true)
        {
            bool any = false;
            foreach (var n in nodes) if (n.key == key && n.motion != Motion.None) { n.target = open ? Far(n) : Limit(n, 0); n.moving = true; any = true; }
            return any;
        }

        /// <summary>Another colour for one slot of this copy. False: it has no such slot.</summary>
        public bool Tint(string slot, Color color) => Colour(slot, color, true);
        public bool ClearTint(string slot) => Colour(slot, default, false);
        bool Colour(string slot, Color c, bool own)
        {
            foreach (var s in slots) if (s.name == slot) { s.own = own; s.color = own ? c : s.drawn; Dress(); return true; }
            return false;
        }

        public static float Far(Node n) => Mathf.Abs(n.from) > Mathf.Abs(n.to) ? n.from : n.to;
        static float Limit(Node n, float v) => Mathf.Clamp(v, Mathf.Min(n.from, n.to), Mathf.Max(n.from, n.to));

        static void Place(Node n)
        {
            if (!n.transform) return;
            if (n.hides && n.transform.gameObject.activeSelf != n.shown) n.transform.gameObject.SetActive(n.shown);
            if (n.motion == Motion.Turn) n.transform.localRotation = Quaternion.AngleAxis(n.value, n.axis);
            else if (n.motion == Motion.Slide) n.transform.localPosition = n.origin + n.axis * n.value;
        }

        void Update()
        {
            if (!Application.isPlaying) return;
            float dt = Time.deltaTime;
            foreach (var n in nodes)
            {
                if (!n.moving) continue;
                n.value = Mathf.MoveTowards(n.value, n.target, Mathf.Abs(n.to - n.from) * dt / Mathf.Max(0.01f, n.seconds)); Place(n);
                if (n.value == n.target) n.moving = false;
            }
        }

        /// <summary>Writes the colours to the renderers. The colour is sent as colour / brightness of the drawn colour, all in display values: the shader's formula wants it so.</summary>
        public void Dress()
        {
            s_block ??= new MaterialPropertyBlock();
            foreach (var r in renderers)
            {
                if (!r) continue;
                for (int m = 0, n = r.sharedMaterials.Length; m < n; m++)
                {
                    s_block.Clear(); bool any = false;
                    foreach (var s in slots)
                    {
                        if (!s.own) continue;
                        foreach (var w in s.on) if (w.renderer == r && w.material == m) { s_block.SetVector(WantId[w.index], Want(s.drawn, s.color)); any = true; }
                    }
                    r.SetPropertyBlock(any ? s_block : null, m);
                }
            }
        }

        public static Vector4 Want(Color drawn, Color c)
        {
            float k = 1 / Mathf.Max(1f / 255, 0.299f * drawn.r + 0.587f * drawn.g + 0.114f * drawn.b);
            return new Vector4(c.r * k, c.g * k, c.b * k, 1);
        }

#if UNITY_EDITOR
        void OnValidate() { UnityEditor.EditorApplication.delayCall += () => { if (this && isActiveAndEnabled) { foreach (var n in nodes) { n.value = Limit(n, n.value); Place(n); } Dress(); } }; }
#endif
    }
}
