class_name RunDust
extends Node2D

# Poussière au départ d'une ruée : quelques pixels clairs qui partent en arrière

const DURATION := 0.25
const COLOR = Color("d8d2b0")
# par grain : position de départ, déplacement total, côté en pixels
const GRAINS = [
	[Vector2(-6, -1), Vector2(-10, -3), 2],
	[Vector2(-2, 0), Vector2(-7, -6), 1],
	[Vector2(-10, 0), Vector2(-8, -1), 2],
	[Vector2(2, -1), Vector2(-9, -2), 1],
	[Vector2(-5, -2), Vector2(-4, -7), 1],
]

var _time := 0.0


func _process(delta):
	_time += delta
	if _time >= DURATION:
		queue_free()
	else:
		queue_redraw()


func _draw():
	var t := _time / DURATION
	for grain in GRAINS:
		var at: Vector2 = (grain[0] + grain[1] * t).round()
		draw_rect(Rect2(at, Vector2.ONE * grain[2]), Color(COLOR, 1.0 - t))
