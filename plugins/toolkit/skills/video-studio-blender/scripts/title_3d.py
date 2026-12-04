"""Extruded 3D title (product name, logo wordmark) with a camera reveal.

blender -b --factory-startup -P title_3d.py -- --text "Acme" --font /path/font.ttf --out title.mp4
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402


def args(p):
    p.add_argument("--text", required=True)
    p.add_argument("--font", help="TTF/OTF/TTC path; Blender's built-in font has no Hangul")
    p.add_argument("--color", default="#e8e8ee")
    p.add_argument("--accent", default="#4c7dff", help="rim light colour")
    p.add_argument("--metallic", type=float, default=0.9)
    p.add_argument("--glow", type=float, default=0.0, help="emission strength in --color; 0.3 to 0.5 keeps a bright brand colour bright")
    p.add_argument("--move", choices=["reveal", "orbit", "static"], default="reveal")


def main():
    a = c.parse(args)
    s = c.reset_scene(a)
    curve = bpy.data.curves.new("Title", "FONT")
    curve.body = a.text
    if a.font:
        curve.font = bpy.data.fonts.load(os.path.abspath(a.font))
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.08, 0.012, 4
    title = bpy.data.objects.new("Title", curve)
    bpy.context.collection.objects.link(title)
    title.rotation_euler = (1.5708, 0, 0)  # face the camera on -Y
    col = c.hex_rgb(a.color)
    title.data.materials.append(c.material("Title", col, metallic=a.metallic, roughness=0.25,
                                           emission=col if a.glow else None, strength=a.glow))
    bpy.context.view_layer.update()
    w, h = title.dimensions.x, title.dimensions.y

    c.three_point(scale=max(1.0, w / 2))
    rim = bpy.data.objects["Rim"].data
    rim.color = c.hex_rgb(a.accent)
    rim.energy *= 2
    cam = c.camera(lens=50)
    dist = c.fit_distance(w, h, s, margin=a.margin + 0.15)
    if a.move == "reveal":
        points = [(-0.35 * dist, -dist * 1.6, -0.25 * dist), (0, -dist, 0)]
    elif a.move == "orbit":
        points = c.orbit(dist, 0.05 * dist, -25, 25)
    else:
        points = [(0, -dist, 0)] * 2
    c.key_path(cam, points, (0, 0, 0), s)
    c.render(s, a)


main()
