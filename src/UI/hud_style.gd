class_name HudStyle

# Style partagé des panneaux et des touches du HUD.

const PANEL_TEXTURE := preload("res://src/UI/Controls/Shared/hud-panel.png")
const PANEL_MARGIN := 6.0
const PANEL_ALPHA := 0.92


# panneau en 9 morceaux (tools/generate_hud.py)
static func panel(alpha := PANEL_ALPHA) -> StyleBoxTexture:
	var style := StyleBoxTexture.new()
	style.texture = PANEL_TEXTURE
	style.set_texture_margin_all(PANEL_MARGIN)
	style.modulate_color = Color(1, 1, 1, alpha)
	return style


# relief d'une touche : bordure basse plus épaisse et coins arrondis
static func set_key_relief(style: StyleBoxFlat, depth := 2, radius := 2):
	style.border_width_bottom = depth
	style.set_corner_radius_all(radius)


# décalage vertical qui garde la lettre centrée sur la face de la touche
static func face_offset(style: StyleBoxFlat) -> float:
	return (style.border_width_top - style.border_width_bottom) / 2.0
