shader_type canvas_item;

// Vent : décale les colonnes de pixels entiers, base fixe et sommet mobile.
// La largeur de l'image doit être un multiple de wavelength pour garder le raccord.
uniform float amplitude = 1.0; // pixels
uniform float speed = 1.0; // radians par seconde
uniform float wavelength = 155.0; // pixels

void fragment() {
	float px = floor(UV.x / TEXTURE_PIXEL_SIZE.x);
	float dx = round(sin(TIME * speed + px / wavelength * TAU) * amplitude * (1.0 - UV.y));
	COLOR = texture(TEXTURE, vec2(fract(UV.x + dx * TEXTURE_PIXEL_SIZE.x), UV.y));
}
