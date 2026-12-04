"""Phone or laptop mockup with a screen recording playing on its screen.

blender -b --factory-startup -P device_mockup.py -- --video rec.mp4 --device phone --out clip.mp4
"""
import json
import math
import os
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

# Phone in metres, proportions of a current 6.1 inch phone (71.5 x 147.5 x 8.3 mm)
PW, PT = 0.0715, 0.0083
PR = 0.15 * PW  # plan-view corner radius
BORDER = 0.025 * PW  # black glass between screen and the body edge, bevel included


def args(p):
    p.add_argument("--video", required=True, help="recording to play on the screen, same fps as --fps")
    p.add_argument("--device", choices=["phone", "laptop"], default="phone")
    p.add_argument("--video-start", type=float, default=0.0, help="seconds into the recording at frame 1")
    p.add_argument("--move", choices=["hero", "orbit", "push", "static"], default="hero")
    p.add_argument("--end-fill", type=float, default=0.8, help="hero: screen height / frame height at the end")
    p.add_argument("--body", default="#1d1d22", help="device body colour")
    p.add_argument("--dof", type=float, nargs="?", const=4.0, help="depth of field at this f-stop (4.0)")


def screen_material(a, s):
    img = bpy.data.images.load(os.path.abspath(a.video))
    img.source = "MOVIE"
    m = bpy.data.materials.new("Screen")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 0.2
    bsdf.inputs["Specular IOR Level"].default_value = 0.03  # faint glass, so --env does not tint the UI
    bsdf.inputs["Emission Strength"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.image_user.frame_duration = s.frame_end
    tex.image_user.frame_offset = round(a.video_start * a.fps)
    tex.image_user.use_auto_refresh = True
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    w, h = img.size
    return m, (w / h if h else 9 / 19.5)


def rounded_box(name, size, bevel, mat):
    bpy.ops.mesh.primitive_cube_add()
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments = bevel, 8
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


def screen_plane(width, aspect, mat, parent, loc):
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.object
    o.name = "Screen"
    o.scale = (width, width / aspect, 1)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    o.parent = parent
    o.location = loc
    return o


def rrect(w, h, r, seg=16):
    """Plan-view rounded rectangle outline, counter-clockwise, centred on the origin."""
    pts = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(seg + 1):
            t = math.radians(90 * i + 90 * k / seg)
            pts.append((sx * (w / 2 - r) + r * math.cos(t), sy * (h / 2 - r) + r * math.sin(t)))
    return pts


def mesh_obj(name, bm, mats, parent):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    for poly in me.polygons:
        poly.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40))
    return o


def slab(name, w, h, t, r, mats, parent, bevel=0.0, loc=(0, 0, 0), seg=16):
    """Rounded-rectangle slab, thickness along Z. Faces get material 0 on the sides, 1 on +Z, 2 on -Z."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, -t / 2)) for x, y in rrect(w, h, r, seg)])
    top = bmesh.ops.extrude_face_region(bm, geom=[face])["geom"]
    bmesh.ops.translate(bm, vec=(0, 0, t), verts=[v for v in top if isinstance(v, bmesh.types.BMVert)])
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.5 else 2 if f.normal.z < -0.5 else 0
    o = mesh_obj(name, bm, mats, parent)
    o.location = loc
    if bevel:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 4, "ANGLE"
        mod.material, mod.harden_normals = 0, True
    return o


def cylinder(name, radius, depth, mats, parent, loc):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=radius, radius2=radius, depth=depth)
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 1 if abs(f.normal.z) > 0.5 else 0
    o = mesh_obj(name, bm, mats, parent)
    o.location = loc
    return o


def phone(scr, aspect, body):
    """Generic slab phone: metal frame, black glass front, frosted back, buttons, camera module."""
    rig = bpy.data.objects.new("Phone", None)  # animate this; children stand upright facing -Y
    bpy.context.collection.objects.link(rig)
    holder = bpy.data.objects.new("PhoneBody", None)
    bpy.context.collection.objects.link(holder)
    holder.parent, holder.rotation_euler = rig, (math.pi / 2, 0, 0)
    base = body.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
    metal = c.material("Frame", [0.55 * b + 0.45 * 0.32 for b in base[:3]], metallic=1.0, roughness=0.35)
    glass = c.material("Glass", (0.003, 0.003, 0.004), roughness=0.04)
    lens = c.material("Lens", (0.002, 0.002, 0.003), roughness=0.02)
    lens.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    sw = PW - 2 * BORDER
    sh = sw / aspect
    ph = sh + 2 * BORDER
    slab("Shell", PW, ph, PT, PR, [metal, glass, body], holder, bevel=0.0006)
    # screen: rounded rectangle just above the front glass, UVs span its bounding box
    bm = bmesh.new()
    pts = rrect(sw, sh, PR - BORDER)
    face = bm.faces.new([bm.verts.new((x, y, PT / 2 + 0.00005)) for x, y in pts])
    uv = bm.loops.layers.uv.new()
    for loop in face.loops:
        loop[uv].uv = (loop.vert.co.x / sw + 0.5, loop.vert.co.y / sh + 0.5)
    screen = mesh_obj("Screen", bm, [scr], holder)
    # buttons on the frame: action and volume on the left, side button on the right
    top = ph / 2
    for name, x, y0, length in (("Action", -1, 0.17, 0.045), ("VolUp", -1, 0.26, 0.07),
                                ("VolDown", -1, 0.36, 0.07), ("Side", 1, 0.25, 0.11)):
        bl = length * ph
        slab(name, 0.0016, bl, 0.0034, 0.0007, [metal, metal, metal], holder,
             loc=(x * PW / 2, top - y0 * ph - bl / 2, 0), seg=6)
    # camera module on the back, top left as seen from behind (+X in the phone's own frame)
    size = 0.42 * PW
    cx, cy = PW / 2 - 0.035 * PW - size / 2, top - 0.035 * PW - size / 2
    slab("CameraPlate", size, size, 0.0014, 0.28 * size, [metal, body, body], holder, bevel=0.0004,
         loc=(cx, cy, -PT / 2 - 0.0005))
    for i, (dx, dy) in enumerate(((-0.24, 0.24), (-0.24, -0.24), (0.25, 0.0))):
        x, y = cx + dx * size, cy + dy * size
        cylinder(f"Ring{i}", 0.165 * size, 0.0016, [metal, metal], holder, (x, y, -PT / 2 - 0.0015))
        cylinder(f"Lens{i}", 0.125 * size, 0.0016, [lens, lens], holder, (x, y, -PT / 2 - 0.0017))
    cylinder("Flash", 0.04 * size, 0.0003, [metal, c.material("Flash", (0.3, 0.29, 0.25), roughness=0.5)],
             holder, (cx + 0.25 * size, cy + 0.3 * size, -PT / 2 - 0.0014))
    return rig, screen, (sw, sh, PR - BORDER), (PW, ph)


def laptop(scr, aspect, body):
    sw = 1.6
    sh = sw / aspect
    tilt = math.radians(80)  # lid leans back 10 degrees from upright
    lid = rounded_box("Lid", (sw + 0.08, sh + 0.08, 0.025), 0.02, body)
    screen = screen_plane(sw, aspect, scr, lid, (0, 0, 0.0131))
    lid.rotation_euler = (tilt, 0, 0)
    hinge_y, hinge_z = -(sh / 2 + 0.04) * math.cos(tilt), -(sh / 2 + 0.04) * math.sin(tilt)
    base = rounded_box("Base", (sw + 0.12, 1.1, 0.04), 0.02, body)
    base.location = (0, hinge_y - 0.55, hinge_z - 0.02)
    return lid, (0, -0.3, -0.15), (sw + 0.12, sh + 0.5), 0.45, hinge_z - 0.041, (screen, sw, sh)


def studio(size):
    """Product lighting scaled to the subject: a big soft key, a fill, two strip rims for the frame."""
    for name, loc, energy, sx, sy in (("Key", (-2.2, -2.6, 2.0), 130, 1.6, 1.6),
                                      ("Fill", (2.8, -2.2, 0.4), 35, 2.5, 2.5),
                                      ("RimL", (-2.4, 1.6, 0.6), 90, 0.35, 3.5),
                                      ("RimR", (2.4, 1.6, 0.6), 90, 0.35, 3.5),
                                      ("Top", (0.0, -0.4, 3.0), 45, 2.0, 0.8)):
        o = c.area_light(name, tuple(v * size for v in loc), energy * size ** 2, sx * size)
        o.data.shape, o.data.size_y = "RECTANGLE", sy * size


def spring(u):
    """Damped spring from 1 to 0 over u in 0..1: already moving at u 0, crosses zero near u 0.6,
    overshoots a few percent, and is exactly 0 from u 1."""
    a, b = 2.6, 3.6

    def g(x):
        return math.exp(-a * x) * (math.cos(b * x) + a / b * math.sin(b * x))

    u0 = 0.1  # skip the spring's resting start so frame 1 is already in motion
    fade = min(1.0, max(0.0, (u - 0.7) / 0.3))
    return g(u0 + (1 - u0) * u) / g(u0) * (1 - fade * fade * (3 - 2 * fade))


def end_distance(a, s, cam, sw, sh):
    """Camera distance at which the frontal screen is --end-fill of the frame height and at most 92 % of its width."""
    lens = cam.data.lens
    fov_y = 2 * math.atan(36 / 2 / lens * min(1, s.render.resolution_y / s.render.resolution_x))
    fov_x = 2 * math.atan(36 / 2 / lens * min(1, s.render.resolution_x / s.render.resolution_y))
    return max(sh / a.end_fill / 2 / math.tan(fov_y / 2), sw / 0.92 / 2 / math.tan(fov_x / 2))


def handoff(a, s, cam, screen, sw, sh, rs, z, end):
    """Write <out>.handoff.json: the screen rectangle on the last frame, in output pixels."""
    s.frame_set(s.frame_end)
    w, h = s.render.resolution_x, s.render.resolution_y
    pts = [world_to_camera_view(s, cam, screen.matrix_world @ Vector((x * sw / 2, y * sh / 2, z)))
           for x in (-1, 1) for y in (-1, 1)]
    xs, ys = [p.x * w for p in pts], [(1 - p.y) * h for p in pts]
    rect = {"x": round(min(xs), 2), "y": round(min(ys), 2), "w": round(max(xs) - min(xs), 2),
            "h": round(max(ys) - min(ys), 2)}
    rect["corner_radius_px"] = round(rs / sw * rect["w"], 2)
    rect["frame"] = s.frame_end
    rect["settle_frame"] = end  # the move stops here; the last 0.5 s holds
    with open(os.path.abspath(a.out) + ".handoff.json", "w") as fh:
        json.dump(rect, fh)
    print("handoff", rect)


def laptop_hero(a, s, cam, screen, sw, sh):
    """The laptop stays put; the camera swings in from the side and above and ends on the screen's normal,
    so the tilted lid reads as a flat rectangle for the last 0.5 s."""
    bpy.context.view_layer.update()
    centre = screen.matrix_world @ Vector((0, 0, 0))
    n = (screen.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    el0 = math.asin(n.z)
    d = end_distance(a, s, cam, sw, sh)
    end = s.frame_end - round(0.5 * s.render.fps)
    for f in range(s.frame_start, s.frame_end + 1):
        k = spring(min(1.0, (f - s.frame_start) / max(1, end - s.frame_start)))
        az, el = math.radians(30) * k, el0 + math.radians(8) * k
        cam.location = centre + d * (1 + 0.45 * k) * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        c.look_at(cam, centre)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    for fc in c._fcurves(cam):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    handoff(a, s, cam, screen, sw, sh, 0.0, 0.0, end)


def hero(a, s, rig, cam, screen, sw, sh, rs):
    """Camera fixed head-on; the phone turns in from yaw/tilt while the camera settles in to --end-fill."""
    d = end_distance(a, s, cam, sw, sh)
    d += PT / 2 + 0.00005  # camera distance to the screen surface, not the phone centre
    end = s.frame_end - round(0.5 * s.render.fps)
    for f in range(s.frame_start, s.frame_end + 1):
        k = spring(min(1.0, (f - s.frame_start) / max(1, end - s.frame_start)))
        rig.rotation_euler = (math.radians(-12) * k, math.radians(5) * k, math.radians(36) * k)
        rig.location = (0, 0, -0.08 * sh * k)
        cam.location = (0, -d * (1 + 0.45 * k), 0)
        rig.keyframe_insert("rotation_euler", frame=f)
        rig.keyframe_insert("location", frame=f)
        cam.keyframe_insert("location", frame=f)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    for o in (rig, cam):
        for fc in c._fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    handoff(a, s, cam, screen, sw, sh, rs, PT / 2 + 0.00005, end)


def main():
    a = c.parse(args)
    s = c.reset_scene(a)
    scr, aspect = screen_material(a, s)
    body = c.material("Body", c.hex_rgb(a.body), metallic=0.0, roughness=0.32)
    cam = c.camera(lens=50)
    if a.device == "phone":
        rig, screen, (sw, sh, rs), (w, h) = phone(scr, aspect, body)
        target, lift, floor = (0, 0, 0), 0.0, None
        studio(h)
        cam.data.clip_start = 0.01
        # wall behind the phone catches its shadow, cast down and to the right
        c.shadow_catcher(40 * h, (0, 0.3 * h, 0), (0, -1, 0), (0.2, 1.0, -0.6), c.hex_rgb(a.env),
                         opacity=0.4, angle_deg=20)
    else:
        rig, target, (w, h), lift, floor, lscreen = laptop(scr, aspect, body)
        body.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.85
        c.three_point(scale=max(1.0, w, h))
        c.shadow_catcher(40 * w, (0, 0, floor), (0, 0, 1), (0.3, 0.4, -1.0), c.hex_rgb(a.env))
    if a.dof:
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = a.dof
        cam.data.dof.focus_object = screen if a.device == "phone" else rig
    if a.move == "hero" and a.device == "phone":
        cam.data.lens = 70
        hero(a, s, rig, cam, screen, sw, sh, rs)
    elif a.move == "hero":
        laptop_hero(a, s, cam, *lscreen)
    else:
        dist = c.fit_distance(w, h, s, margin=a.margin)
        z = target[2] + lift * dist
        if a.move == "orbit":
            points = [(x, y + target[1], z) for x, y, _ in c.orbit(dist, 0, -28, 22)]
        elif a.move == "push":
            points = [(0.15 * dist, target[1] - dist * 1.2, z), (0, target[1] - dist * 0.85, z)]
        else:
            points = [(0, target[1] - dist, z)] * 2
        c.key_path(cam, points, target, s)
    c.render(s, a)


main()
