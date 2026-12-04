# Look recipes for custom shots

Starting values for light, lens, camera move, surface, grade and toon looks, re-expressed from the MIT
blender-skills repo (see `../UPSTREAM`, licence in `../licenses/blender-skills-MIT.txt`) and converted to
Blender 5.x EEVEE. Every value is a first guess: render `--preview` at a few frames and adjust.
Snippets assume `from common import *` after `reset_scene(a)`. Property names below were checked in Blender 5.2.

EEVEE 5.x has no Bloom, SSR or GTAO checkboxes. Glow is emission plus the compositor Glare node.
Reflections and AO come from `s.eevee.use_raytracing` and `s.eevee.ray_tracing_options`
(e.g. `trace_max_roughness`). Shadows are per light (`use_shadow`, `shadow_soft_size`, area `size`).

## Light rigs

Energies are relative to the key. Our `three_point()` key is 900 W at about 7.5 m from the origin; scale
energy with distance squared, as `three_point(scale)` does. Elevation is above the subject, azimuth is
measured from the camera side.

| Rig | Mood | Key | Fill | Rim / accent | Other |
|-----|------|-----|------|--------------|-------|
| Three-point studio | clean, neutral | area ~1 m, 45 deg up, 30 deg side, 5500K | area ~2 m, opposite side, 30% of key, 5500K | behind at 135 deg, 60% of key, 3200K | fill 1/2 to 1/4 of key is the usual range |
| Product hero | premium, sculpted | large area ~2 m (softbox) | none or world only | two rims left and right behind, for edges | gradient or seamless backdrop, 85 mm f/2.8 |
| Turntable | honest, inspectable | area parented to the camera | neutral world | subtle, behind | mid-grey background, 360 deg over 120 frames |
| Golden hour | warm, nostalgic | sun 3000K, 5 deg above horizon | sky at strength 0.3 | none | haze density 0.01 |
| Single bare bulb | tense, isolated | point 2800K, visible emissive bulb | none | none | hard shadows |
| Moonlight window | lonely, cold | none | world at 0.1 | area 8000K through the opening | interior near black |
| Fluorescent corridor | sterile dread | area 1.2 x 0.1 m tubes, 6500K, every 3 m | none or 5% | none | haze 0.03, flicker |
| Screen glow | late night | low area, 5000K tinted green | none | none | emissive screen face |

Every light needs a reason (a visible fixture or a logical source). Avoid flat light with no direction.

```python
# product hero: big soft key, two edge rims behind, subject at the origin
area_light("Key", (2.1, -3.7, 4.2), 900, 2.0)
area_light("RimL", (-3.0, 3.0, 2.5), 500, 0.5)
area_light("RimR", (3.0, 3.0, 2.5), 500, 0.5)
```

`area_light` returns the object; spot and point lights use `bpy.data.lights.new(name, "SPOT" | "POINT")`
plus `look_at(obj, target)` from common.

## Colour temperature

| Source | Kelvin | Reads as |
|--------|--------|----------|
| Candle | 1800 | orange |
| Bare bulb | 2800 | warm |
| Tungsten | 3200 | warm white |
| Screen glow | 5000 | slightly warm white |
| Daylight | 5500 | neutral |
| Overcast | 6500 | cool white |
| Moonlight | 8000+ | blue |

```python
key = area_light("Key", (4, -4, 5), 900, 4)
key.data.use_temperature, key.data.temperature = True, 5500
```

The temperature multiplies the light colour. Under the Standard view a 3200K key turns a brand-coloured
surface orange, so light brand-coloured subjects at 5500 to 6500K and put warm or cool only on rims
and background. Warm interior against cold exterior is the classic tension pairing.

## Volumetric haze

World volume: a Principled Volume in the world node tree, linked to World Output `Volume`.
Density 0.01 is a subtle haze, 0.03 a smoky room, 0.1 heavy fog. Anisotropy 0.3 to 0.8 makes light
shafts visible when looking toward the light.

```python
wn = s.world.node_tree
vol = wn.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = 0.01
vol.inputs["Anisotropy"].default_value = 0.5
wn.links.new(vol.outputs[0], wn.nodes["World Output"].inputs["Volume"])
s.eevee.use_volumetric_shadows = True   # shafts need volume shadows
```

Per light, `light.data.volume_factor` scales its haze contribution. `s.eevee.volumetric_end` must reach past
the farthest lit object. Haze lifts blacks and lowers saturation, so it shifts brand colours; keep it off
shots with exact brand swatches. How world volume behaves with `--transparent`: check in Blender 5.x.

## Lens and composition

`camera(lens)` uses a 36 mm sensor; pass the same lens to `fit_distance(..., lens=...)`.

| Intent | Lens | Notes |
|--------|------|-------|
| Establishing | 18 to 28 mm | edges stretch, keep the subject off the frame edge |
| Story, product | 35 to 50 mm | natural; the default, but pick it on purpose |
| Hero, portrait | 85 to 135 mm | compresses depth, flatters shapes |
| Long, surveillance | 150 mm+ | flat space, detached feel |

Depth of field: `cam.data.dof.use_dof = True`, `aperture_fstop = 2.8` for a hero detail,
`focus_object` = the subject. Raise the f-stop when the whole object must read. Do not rack focus mid
shot unless the story asks for it. DoF depends on real scale, so model at real-world size.

Checklist: silhouette reads, headroom and lead room on purpose, horizon level, a foreground, mid and
background plane, no shape touching the frame edge. Check framing at the start, middle and end of a move.

## Camera move to emotion

Map storyboard `shot.camera` to a helper. `key_path` already eases both ends; keep moves slow.

| camera | Emotion | Recipe |
|--------|---------|--------|
| static | purity, product, archviz | one position, no `key_path`; horizon exactly level |
| push | focus, rising tension or dread | `key_path(cam, [far, near], target, s)` along the view axis |
| orbit | showcase | `key_path(cam, orbit(r, h, -30, 30), target, s)`; target stays on the subject |
| crane (push with z rising) | reveal of scale | start low and covered, end high; raise z only |
| handheld | unease, documentary | static or push plus a small noise modifier, below |

Handheld must stay deterministic. Use F-curve noise with a fixed `phase` (the phase is the seed), never
`random` without a seed:

```python
from common import _fcurves   # after key_path; star import skips underscore names
for i, fc in enumerate(_fcurves(cam)):
    n = fc.modifiers.new("NOISE")
    n.scale, n.strength, n.phase = 25, 0.03 if fc.data_path == "location" else 0.004, 7 + i
```

Light flicker uses the same trick on `light.data.energy` with a different phase per fixture.

## Surface values

`material(name, color, metallic, roughness)` covers the first columns; set the rest on
`m.node_tree.nodes["Principled BSDF"].inputs[...]` with these Blender 5.x socket names.

| Surface | Base colour | Metallic | Roughness | Extra |
|---------|-------------|----------|-----------|-------|
| Painted metal, worn | from reference | 0 | 0.5 to 0.7 | edge wear mask on roughness |
| Concrete | grey 0.4 to 0.5, desaturated | 0 | 0.85 to 0.95 | subtle noise bump |
| Oiled wood | warm brown | 0 | 0.4 to 0.6 | `Anisotropic` along the grain |
| Cotton | any | 0 | 0.8 | `Sheen Weight` 0.3, `Subsurface Weight` 0.05 optional |
| Glass | white | 0 | 0.02 to 0.1 | `Transmission Weight` 1, `IOR` 1.45 |

Glass in EEVEE needs `s.eevee.use_raytracing = True` and `m.use_raytrace_refraction = True`.
Paint is a dielectric (metallic 0) even on a metal object. Procedural noise textures are deterministic;
they are fine.

## Grade presets

Our renders use the Standard view so brand colours land exactly. A grade changes every pixel, brand
swatches included, so pick where to grade:

- Frame with brand swatches, logos, UI or text: no Blender grade. Grade only the background layer in
  HyperFrames and keep brand elements above it.
- Pure 3D atmosphere with no exact colours: grade in the compositor, or switch the view to AgX.
  The upstream realistic pairing is AgX with a Medium Contrast look; check the look name in Blender 5.x.

Fix exposure before any creative move. Starting values for Color Balance (Lift/Gamma/Gain):

| Look | Moves |
|------|-------|
| Neutral product | `Exposure` only |
| Cinematic cool | Color Lift (0.97, 1.0, 1.03) for cyan shadows, Color Gain (1.03, 1.0, 0.97) for warm highlights |
| Horror sick | Hue Saturation `Saturation` 0.6, green-pushed lift; crush shadows without clipping |
| Neon night | magenta and cyan emission, Glare `Bloom`, kept small |
| Archviz clean | soft contrast, whites stay neutral |

Compositor in Blender 5: a `CompositorNodeTree` node group with a Group Output, set as
`s.compositing_node_group`.

```python
ng = bpy.data.node_groups.new("Grade", "CompositorNodeTree")
ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl, glare = ng.nodes.new("CompositorNodeRLayers"), ng.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Bloom"        # or "Fog Glow" for a soft halo
glare.inputs["Threshold"].default_value = 1.0        # only emission above 1 glows
cb = ng.nodes.new("CompositorNodeColorBalance")
cb.inputs["Color Lift"].default_value = (0.97, 1.0, 1.03, 1)
out = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
ng.links.new(glare.outputs["Image"], cb.inputs["Image"])
ng.links.new(cb.outputs["Image"], out.inputs[0])
s.compositing_node_group = ng
```

With Threshold 1.0, keep brand-coloured surfaces at emission strength 1 or below so they do not bloom,
and give glowing accents strength 3 to 10.

## NPR and toon

Toon fill: a white Principled BSDF goes through Shader to RGB, a constant ColorRamp splits light from
shadow, and the ramp stops hold the colours, so the lit band is the exact brand colour.

```python
m = material("Toon", (1, 1, 1), roughness=1.0)
nt, n = m.node_tree, m.node_tree.nodes
s2r, ramp, em = n.new("ShaderNodeShaderToRGB"), n.new("ShaderNodeValToRGB"), n.new("ShaderNodeEmission")
ramp.color_ramp.interpolation = "CONSTANT"
ramp.color_ramp.elements[1].position = 0.5          # light threshold; tune on preview
ramp.color_ramp.elements[0].color = (*(c * 0.45 for c in brand), 1)
ramp.color_ramp.elements[1].color = (*brand, 1)      # brand = hex_rgb("#...")
nt.links.new(n["Principled BSDF"].outputs[0], s2r.inputs[0])
nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs[0], n["Material Output"].inputs["Surface"])
```

Add a third ramp stop for three bands. Toon reads best with one key light and a dark `--env`; a full
`three_point()` lights everything into one band.

Outline, inverted hull: a Solidify modifier pushed outward, normals flipped, and a black material with
backface culling on the hull only.

```python
ink = material("Ink", (0, 0, 0), roughness=1.0)
ink.use_backface_culling = True
obj.data.materials.append(ink)                     # slot after the toon material
sol = obj.modifiers.new("Outline", "SOLIDIFY")
sol.thickness, sol.use_flip_normals, sol.material_offset = -0.03, True, 1
```

Other outline options: Freestyle (most control, slowest) and a compositor edge filter (fast, post only).

Rim in the shader: Fresnel (IOR 2.0) into a ColorRamp, multiplied by a warm rim colour, added to the
toon emission with an Add Shader. For toon set `s.eevee.use_raytracing = False` (reflections break the
flat look) and use hard shadows: small area `size`, or `shadow_soft_size = 0` on point and spot lights.
Glare `Bloom` on emissive accents replaces the old Bloom checkbox.
