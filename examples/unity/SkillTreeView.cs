using System.Collections.Generic;
using UnityEngine;

// Draws a skilltree-lab tree.json in Unity: add to an empty GameObject, drop tree.json into Tree File
// and give it a line material (Sprites/Default works). Lines come from each node's `needs`,
// outlines from its `shape` and `ratio`.
public class SkillTreeView : MonoBehaviour
{
    [System.Serializable] class TreeFile { public Node[] nodes; }

    [System.Serializable]
    class Node
    {
        public string label, shape;
        public float x, y;
        public float[] ratio;
        public int cost;
        public string[] needs;
        public bool need_all;
    }

    static readonly Dictionary<string, int> Sides = new Dictionary<string, int>
    {
        {"circle", 0}, {"triangle", 3}, {"square", 4}, {"diamond", 4}, {"pentagon", 5}, {"hexagon", 6}, {"octagon", 8},
    };

    public TextAsset treeFile;
    public Material lineMaterial;
    public float cell = 1f;        // world units in one node width (tree.json's unit)
    public float nodeSize = 0.35f; // half the outline's longer side, in node widths
    public Color lineColor = Color.gray;
    public Color nodeColor = Color.white;

    void Start()
    {
        var tree = JsonUtility.FromJson<TreeFile>(treeFile.text);
        var byLabel = new Dictionary<string, Node>();
        foreach (var n in tree.nodes) byLabel[n.label] = n;
        foreach (var n in tree.nodes)
        {
            foreach (var need in n.needs)
                Line($"line {need}-{n.label}", false, lineColor, At(byLabel[need]), At(n));
            Line($"node {n.label}", true, nodeColor, Outline(n));
        }
    }

    Vector3 At(Node n) => new Vector3(n.x, -n.y) * cell; // tree.json's y points down, Unity's up

    Vector3[] Outline(Node n)
    {
        int sides = Sides.TryGetValue(n.shape, out var s) ? s : int.Parse(n.shape);
        float longer = Mathf.Max(n.ratio[0], n.ratio[1]);
        var size = new Vector2(n.ratio[0], n.ratio[1]) / longer * nodeSize * cell;
        float turn = Mathf.PI / 2, reach = 1f;
        if (sides == 0) sides = 32;
        else if (sides % 2 == 0 && n.shape != "diamond")
        {
            turn += Mathf.PI / sides;           // a flat top, as the preview draws it
            reach = 1f / Mathf.Cos(Mathf.PI / sides); // flat sides reach as far as a circle would
        }
        var points = new Vector3[sides];
        for (int i = 0; i < sides; i++)
        {
            float a = turn + 2 * Mathf.PI * i / sides;
            points[i] = At(n) + new Vector3(Mathf.Cos(a) * size.x, Mathf.Sin(a) * size.y) * reach;
        }
        return points;
    }

    void Line(string name, bool loop, Color color, params Vector3[] points)
    {
        var line = new GameObject(name).AddComponent<LineRenderer>();
        line.transform.SetParent(transform, false);
        line.useWorldSpace = false;
        line.loop = loop;
        line.positionCount = points.Length;
        line.SetPositions(points);
        line.widthMultiplier = 0.06f * cell;
        line.material = lineMaterial;
        line.startColor = line.endColor = color;
    }
}
