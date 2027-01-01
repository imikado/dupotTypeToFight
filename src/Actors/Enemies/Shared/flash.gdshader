shader_type canvas_item;

// éclair blanc sur l'ennemi frappé, sa forme reste lisible
void fragment() {
	COLOR.rgb = mix(COLOR.rgb, vec3(1.0), 0.75);
}
