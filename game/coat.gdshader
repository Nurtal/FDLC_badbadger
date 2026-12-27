shader_type canvas_item;
// Reteint le manteau rouge des rats selon leur grade. Le rouge du manteau est bien plus
// saturé que le museau, la queue ou le cuir : eux gardent leur couleur.
uniform vec3 coat : source_color = vec3(0.2, 0.35, 0.5);

void fragment() {
	vec4 c = COLOR;
	float red = smoothstep(0.42, 0.58, (c.r - max(c.g, c.b)) / max(c.r, 0.05)) * smoothstep(0.1, 0.2, c.r);
	c.rgb = mix(c.rgb, coat * c.r * 2.3, red);
	COLOR = c;
}
