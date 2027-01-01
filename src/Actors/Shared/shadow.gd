class_name ActorShadow
extends Node2D

# Ombre au sol d'un personnage : une seule ellipse unie, tracée en rangées de pixels

const COLOR = Color(0.01, 0.06, 0.04, 0.35)

@export var width := 24
@export var height := 4


func _draw():
	var radius_y := height / 2.0
	for row in height:
		var t := (row + 0.5 - radius_y) / radius_y
		var half := roundi(width / 2.0 * sqrt(1.0 - t * t))
		draw_rect(Rect2(-half, row - floori(radius_y), half * 2, 1), COLOR)
