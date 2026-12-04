"""Shared setup for the video-studio-blender shot scripts (Blender 5.x, run with blender -b -P)."""
import argparse
import math
import os
import sys

import bpy


def parse(add_args):
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help=".mp4 for opaque, .webm for alpha (needs --transparent)")
    p.add_argument("--seconds", type=float, default=4.0)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--res", default="1920x1080")
    p.add_argument("--bg", default="#0b0b10", help="background the camera sees when not transparent")
    p.add_argument("--env", default="#808080", help="world colour for light and reflections; keep it neutral")
    p.add_argument("--transparent", action="store_true")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--margin", type=float, default=1.35, help="framing; larger = subject smaller in frame")
    p.add_argument("--preview", action="store_true", help="render one still at the midpoint instead of the clip")
    p.add_argument("--frame", type=int, help="with --preview, render this frame instead of the midpoint")
    add_args(p)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def hex_rgb(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    # sRGB to linear, Blender colour sockets are linear
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def reset_scene(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    w, h = (int(v) for v in a.res.split("x"))
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.fps = a.fps
    s.frame_start, s.frame_end = 1, max(1, round(a.seconds * a.fps))
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = a.samples
    s.view_settings.view_transform = "Standard"  # keeps brand and UI colours exact; AgX desaturates them
    s.render.film_transparent = a.transparent
    s.render.use_motion_blur = True
    world = bpy.data.worlds.new("World")
    s.world = world
    # The camera sees --bg; every other ray (light, reflections) sees --env, so a saturated
    # background colour does not tint the subject.
    nt = world.node_tree
    env = nt.nodes["Background"]
    env.inputs["Color"].default_value = (*hex_rgb(a.env), 1)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*hex_rgb(a.bg), 1)
    # brighter above than below (strength 1 + 0.5 z), so glossy surfaces show a studio gradient
    xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], xyz.inputs[0])
    grad = nt.nodes.new("ShaderNodeMath")
    grad.operation, grad.inputs[1].default_value, grad.inputs[2].default_value = "MULTIPLY_ADD", 0.5, 1.0
    nt.links.new(xyz.outputs["Z"], grad.inputs[0])
    nt.links.new(grad.outputs[0], env.inputs["Strength"])
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(env.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    return s


def material(name, color, metallic=0.0, roughness=0.4, emission=None, strength=1.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = strength
    return m


def area_light(name, loc, energy, size, target=(0, 0, 0)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size = energy, size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    look_at(obj, target)
    return obj


def three_point(scale=1.0):
    area_light("Key", (4 * scale, -4 * scale, 5 * scale), 900 * scale ** 2, 4 * scale)
    area_light("Fill", (-5 * scale, -2 * scale, 2 * scale), 250 * scale ** 2, 6 * scale)
    area_light("Rim", (0, 5 * scale, 4 * scale), 600 * scale ** 2, 3 * scale)


def shadow_catcher(size, loc, normal, sun_dir, env, opacity=0.6, angle_deg=12.0):
    """Plane that renders only the shadow cast on it, as black with alpha, so the shadow survives
    --transparent. EEVEE has no shadow catcher, so the plane is lit by one linked sun and compares
    its lit value to the unshadowed value. Create it after the other lights: they are unlinked from it."""
    from mathutils import Vector
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    plane = bpy.context.object
    plane.name = "ShadowCatcher"
    plane.rotation_euler = Vector(normal).to_track_quat("Z", "Y").to_euler()
    plane.visible_shadow = plane.visible_glossy = plane.visible_diffuse = False
    only = bpy.data.collections.new("CatcherOnly")
    only.objects.link(plane)
    only.collection_objects[0].light_linking.link_state = "EXCLUDE"
    for light in [o for o in bpy.context.scene.objects if o.type == "LIGHT"]:
        light.light_linking.receiver_collection = only
    energy = 10.0  # strong, so the world term in ref below is a small share of the lit value
    sun = bpy.data.objects.new("ShadowSun", bpy.data.lights.new("ShadowSun", "SUN"))
    bpy.context.collection.objects.link(sun)
    sun.data.energy, sun.data.angle = energy, math.radians(angle_deg)
    sun.rotation_euler = Vector(sun_dir).to_track_quat("-Z", "Y").to_euler()
    recv = bpy.data.collections.new("CatcherSun")
    recv.objects.link(plane)
    sun.light_linking.receiver_collection = recv
    # unshadowed value of a white diffuse plane: sun irradiance / pi plus the world (its 1 + 0.5 z
    # gradient averages to 1 on a wall and 1.33 on a floor; the sun keeps that error under 3 %)
    cos = max(0.0, -Vector(sun_dir).normalized().dot(Vector(normal).normalized()))
    ref = energy * cos / math.pi + 0.2126 * env[0] + 0.7152 * env[1] + 0.0722 * env[2]
    m = bpy.data.materials.new("ShadowCatcher")
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = True  # seen from behind, e.g. an orbit round the back, the plane is gone
    nt, nodes = m.node_tree, m.node_tree.nodes
    for n in list(nodes):
        if n.type != "OUTPUT_MATERIAL":
            nodes.remove(n)
    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    to_rgb = nodes.new("ShaderNodeShaderToRGB")
    bw = nodes.new("ShaderNodeRGBToBW")
    alpha = nodes.new("ShaderNodeMapRange")  # lit value ref..0 to alpha 0..opacity
    alpha.inputs["From Min"].default_value, alpha.inputs["From Max"].default_value = ref * 0.97, 0
    alpha.inputs["To Min"].default_value, alpha.inputs["To Max"].default_value = 0, opacity
    black = nodes.new("ShaderNodeEmission")
    black.inputs["Color"].default_value = (0, 0, 0, 1)
    mix = nodes.new("ShaderNodeMixShader")
    nt.links.new(diff.outputs[0], to_rgb.inputs[0])
    nt.links.new(to_rgb.outputs["Color"], bw.inputs[0])
    nt.links.new(bw.outputs[0], alpha.inputs["Value"])
    nt.links.new(alpha.outputs[0], mix.inputs[0])
    nt.links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    nt.links.new(black.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    plane.data.materials.append(m)
    return plane


def look_at(obj, target):
    from mathutils import Vector
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(lens=50):
    data = bpy.data.cameras.new("Camera")
    data.lens = lens
    cam = bpy.data.objects.new("Camera", data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def key_path(cam, points, target, s):
    """Keyframe the camera through points (start..end) with ease-in-out, always looking at target."""
    n = len(points) - 1
    prev = None
    for i, p in enumerate(points):
        f = round(s.frame_start + (s.frame_end - s.frame_start) * i / n)
        cam.location = p
        look_at(cam, target)
        if prev:
            cam.rotation_euler.make_compatible(prev)  # no 360 degree spin when an orbit passes 180
        prev = cam.rotation_euler.copy()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    for fc in _fcurves(cam):
        for k in fc.keyframe_points:
            k.interpolation, k.easing = "BEZIER", "AUTO"


def _fcurves(obj):
    act = obj.animation_data.action
    if hasattr(act, "fcurves"):
        return act.fcurves
    # Blender 5 layered actions
    return [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


def fit_distance(width, height, s, lens=50, margin=1.35):
    """Camera distance at which a width x height object fills the frame with margin (36 mm sensor)."""
    fov_x = 2 * math.atan(18 / lens)
    aspect = s.render.resolution_x / s.render.resolution_y
    fov_y = 2 * math.atan(math.tan(fov_x / 2) / aspect)
    return margin * max(width / 2 / math.tan(fov_x / 2), height / 2 / math.tan(fov_y / 2))


def orbit(radius, height, start_deg, end_deg, steps=3):
    return [(radius * math.sin(math.radians(d)), -radius * math.cos(math.radians(d)), height)
            for d in (start_deg + (end_deg - start_deg) * i / steps for i in range(steps + 1))]


def render(s, a):
    r = s.render
    a.out = os.path.abspath(a.out)  # Blender resolves bare names against its own cwd, not the shell's
    if a.preview:
        s.frame_set(a.frame or (s.frame_start + s.frame_end) // 2)
        r.image_settings.media_type = "IMAGE"
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGBA" if a.transparent else "RGB"
        r.filepath = a.out
        bpy.ops.render.render(write_still=True)
        return
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    if a.transparent:
        r.ffmpeg.format, r.ffmpeg.codec = "WEBM", "WEBM"
        r.image_settings.color_mode = "RGBA"
    else:
        r.ffmpeg.format, r.ffmpeg.codec = "MPEG4", "H264"
        r.image_settings.color_mode = "RGB"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.filepath = a.out
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)
