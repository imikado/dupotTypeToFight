class_name HitImpact
extends Node2D

# Étoile d'impact en pixel art, tracée sans image ; elle se libère seule

const FRAME_DURATION := 0.04
const FRAME_COUNT := 4
const COLOR_CORE = Color("ffffff")
const COLOR_MID = Color("ffd23f")
const COLOR_EDGE = Color("e8742c")
const DIRECTIONS = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const DIAGONALS = [Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]

var is_lethal := false
var _time := 0.0
var _frame := 0


func _ready():
	z_index = 1


func _process(delta):
	_time += delta
	var frame := int(_time / FRAME_DURATION)
	if frame >= FRAME_COUNT:
		queue_free()
	elif frame != _frame:
		_frame = frame
		queue_redraw()


func _draw():
	var size := 10 if is_lethal else 7
	match _frame:
		0:
			_draw_diamond(size / 2, COLOR_MID)
			_draw_diamond(size / 2 - 2, COLOR_CORE)
		1:
			_draw_rays(DIRECTIONS, 2, size, COLOR_MID)
			_draw_rays(DIAGONALS, 1, size / 2 + 1, COLOR_MID)
			_draw_diamond(size / 3, COLOR_CORE)
		2:
			_draw_rays(DIRECTIONS, size / 2, size + 1, COLOR_MID)
			_draw_rays(DIAGONALS, size / 3 + 1, size / 2 + 2, COLOR_EDGE)
		3:
			_draw_rays(DIRECTIONS, size, size + 2, COLOR_EDGE)


func _draw_diamond(radius: int, color: Color):
	for row in range(-radius, radius + 1):
		var half := radius - absi(row)
		draw_rect(Rect2(-half, row, half * 2 + 1, 1), color)


# rayons de pixels, de from inclus à to exclu
func _draw_rays(directions: Array, from: int, to: int, color: Color):
	for direction in directions:
		for i in range(from, to):
			draw_rect(Rect2(Vector2(direction * i), Vector2.ONE), color)
