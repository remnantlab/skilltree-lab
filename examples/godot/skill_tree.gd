# Draws a skilltree-lab tree.json in Godot 4: put this on a Node2D and set Tree Path.
# Lines come from each node's `needs`, marks from its `shape` and `ratio`.
extends Node2D

const SIDES := {"circle": 0, "triangle": 3, "square": 4, "diamond": 4, "pentagon": 5, "hexagon": 6, "octagon": 8}

@export_file("*.json") var tree_path: String
@export var cell := 64.0          ## pixels in one node width (tree.json's unit)
@export var node_size := 0.35     ## half the mark's longer side, in node widths
@export var line_color := Color(0.55, 0.55, 0.6)
@export var node_color := Color(0.9, 0.9, 0.95)
@export var label_color := Color(0.1, 0.1, 0.15)

var nodes: Dictionary = {}  # label -> the node's dictionary from tree.json


func _ready() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(tree_path))
	for n: Dictionary in data.nodes:
		nodes[n.label] = n
	queue_redraw()


func _draw() -> void:
	for n: Dictionary in nodes.values():
		for need: String in n.needs:
			draw_line(at(nodes[need]), at(n), line_color, cell * 0.06)
	var font := ThemeDB.fallback_font
	for n: Dictionary in nodes.values():
		draw_colored_polygon(outline(n), node_color)
		draw_string(font, at(n) + Vector2(-cell * 0.3, cell * 0.08), n.label,
				HORIZONTAL_ALIGNMENT_CENTER, cell * 0.6, int(cell * 0.22), label_color)


func at(n: Dictionary) -> Vector2:
	return Vector2(n.x, n.y) * cell  # y points down in tree.json and in Godot


func outline(n: Dictionary) -> PackedVector2Array:
	var shape := str(n.shape)
	var sides: int = SIDES[shape] if SIDES.has(shape) else shape.to_int()
	var size := Vector2(n.ratio[0], n.ratio[1]) / maxf(n.ratio[0], n.ratio[1]) * node_size * cell
	var turn := -PI / 2
	var reach := 1.0
	if sides == 0:
		sides = 32
	elif sides % 2 == 0 and shape != "diamond":
		turn += PI / sides            # a flat top, as the preview draws it
		reach = 1.0 / cos(PI / sides)  # flat sides reach as far as a circle would
	var points := PackedVector2Array()
	for i in sides:
		var a := turn + TAU * i / sides
		points.append(at(n) + Vector2(cos(a), sin(a)) * size * reach)
	return points
