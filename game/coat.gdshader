shader_type canvas_item;
// Reteint le manteau rouge : distingue les mutins en attendant leurs propres dessins.
uniform vec3 coat : source_color = vec3(0.2, 0.35, 0.5);

void fragment() {
	vec4 c = COLOR;
	float red = smoothstep(0.12, 0.3, c.r - max(c.g, c.b));
	c.rgb = mix(c.rgb, coat * c.r * 1.5, red);
	COLOR = c;
}
