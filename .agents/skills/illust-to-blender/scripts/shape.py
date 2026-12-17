# SPDX-License-Identifier: GPL-3.0-or-later
"""Build editable sections from an agent's measurements in a fresh Blender process."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

import bpy


def finite(value):
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 10000:
        raise ValueError("寸法には有限の数値を使ってください。")
    return float(value)


def vector(values, length):
    if not isinstance(values, list) or len(values) != length:
        raise ValueError(f"数値は{length}個ずつ指定します。")
    return tuple(map(finite, values))


def color(code):
    if not isinstance(code, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", code):
        raise ValueError("色は #rrggbb で指定します。")
    def linear(b):
        c = b / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (*map(linear, bytes.fromhex(code[1:])), 1.0)


def surface(name, light, shade, cut):
    """Two tones in world space. No lighting rig or external nodes required."""
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color(light)
    mat.use_nodes = True
    graph = mat.node_tree
    graph.nodes.clear()
    def node(kind, x, y=0):
        n = graph.nodes.new("ShaderNode" + kind)
        n.location = x, y
        return n
    link = graph.links.new
    normal = node("NewGeometry", -770)
    dot = node("VectorMath", -550)
    dot.operation = "DOT_PRODUCT"
    link(normal.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = (-0.42, -0.64, 0.64)
    step = node("Math", -310)
    step.operation = "GREATER_THAN"
    link(dot.outputs["Value"], step.inputs[0])
    step.inputs[1].default_value = finite(cut)
    mix = node("MixRGB", -100)
    mix.inputs[1].default_value = color(shade)
    mix.inputs[2].default_value = color(light)
    link(step.outputs[0], mix.inputs[0])
    ink = node("Emission", 125)
    link(mix.outputs[0], ink.inputs["Color"])
    link(ink.outputs[0], node("OutputMaterial", 360).inputs["Surface"])
    return mat


def smooth_sections(rows, steps):
    """Monotone cubic interpolation, preserving measured rows and their extrema."""
    if type(steps) is not int or not 1 <= steps <= 10:
        raise ValueError("断面の間を補う分割数は1～10です。")
    if steps == 1:
        return rows
    slopes = [[(b[k] - a[k]) / (b[0] - a[0]) for k in range(1, 5)]
              for a, b in zip(rows, rows[1:])]
    tangents = [slopes[0]]
    for a, b in zip(slopes, slopes[1:]):
        tangents.append([2 * x * y / (x + y) if x * y > 0 else 0 for x, y in zip(a, b)])
    tangents.append(slopes[-1])
    result = []
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        dz = b[0] - a[0]
        for i in range(steps):
            t = i / steps
            q = t * t * (3 - 2 * t)
            values = [a[0] + dz * t]
            for left, right, m, n in zip(a[1:], b[1:], tangents[j], tangents[j+1]):
                v = left + q * (right - left) + dz * t * (1-t) * ((1-t) * m - t * n)
                values.append(v)
            result.append(values)
    result.append(rows[-1])
    return result


def sections(part):
    # z, width radius, depth radius, center x, center y
    if "rings" in part:
        if "center" in part or "radii" in part:
            raise ValueError("輪の列と楕円体は別々の部品にしてください。")
        raw = part["rings"]
        if not isinstance(raw, list) or not 2 <= len(raw) <= 256:
            raise ValueError("断面は2～256段です。")
        rows = [vector(r, 5) for r in raw]
    else:
        x, y, z = vector(part["center"], 3)
        rx, ry, rz = vector(part["radii"], 3)
        if min(rx, ry, rz) <= 0:
            raise ValueError("半径は正の値にしてください。")
        rows = []
        for j in range(1, 24):
            angle = math.pi * j / 24
            rows.append((z - rz * math.cos(angle), rx * math.sin(angle),
                         ry * math.sin(angle), x, y))
        # Preserve the exact height with small, flat end rings.
        rows.insert(0, (z - rz, rx * 0.001, ry * 0.001, x, y))
        rows.append((z + rz, rx * 0.001, ry * 0.001, x, y))
    if any(min(r[1:3]) <= 0 for r in rows) or any(a[0] >= b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("輪の半径は正の値で、高さが低い順に並べます。")
    return smooth_sections(rows, part.get("smooth_steps", 4 if "rings" in part else 1))


def loft(part, rows, n):
    name = part["name"]
    points, faces = [], []
    for j, (z, rx, ry, x, y) in enumerate(rows):
        for i in range(n):
            a = math.tau * i / n
            points.append((x + rx * math.cos(a), y + ry * math.sin(a), z))
            if j:
                p, q = (j - 1) * n + i, (j - 1) * n + (i + 1) % n
                faces.append((p, q, q + n, p + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(points) - n, len(points)))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    if mesh.validate():
        raise ValueError(f"断面の接続を確認してください。{name}")
    for polygon in mesh.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(surface(name, part["color"], part.get("shadow", part["color"]),
                                  part.get("cut", 0.08)))


def main():
    if not bpy.app.background:
        raise RuntimeError("作業中の画面を保護するため、別のBlenderを -b で起動してください。")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("spec", type=Path)
    ap.add_argument("dest", type=Path, help="新しく作るフォルダー")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    parts = json.loads(args.spec.read_text(encoding="utf-8-sig"))["parts"]
    if not isinstance(parts, list) or not 1 <= len(parts) <= 200:
        raise ValueError("部品を1～200個指定してください。")
    names = [p["name"] for p in parts]
    if any(not isinstance(n, str) or not n.strip() or len(n.encode()) > 60 for n in names):
        raise ValueError("部品には短い名前を付けてください。")
    if len(set(names)) != len(names):
        raise ValueError("部品名が重複しています。")
    prepared = []
    for p in parts:
        if set(p) - {"name", "rings", "center", "radii", "color", "shadow", "cut", "segments", "smooth_steps"}:
            raise ValueError(f"不明な指定があります。{p['name']}")
        count = p.get("segments", 48)
        if type(count) is not int or not 8 <= count <= 128:
            raise ValueError("輪の分割数は8～128です。")
        color(p["color"])
        color(p.get("shadow", p["color"]))
        finite(p.get("cut", 0.08))
        prepared.append((p, sections(p), count))
    if sum(len(rows) * n for _, rows, n in prepared) > 2000000:
        raise ValueError("仮形は200万点以下に抑えてください。")
    dest = args.dest.resolve()
    if dest.exists():
        raise FileExistsError("保存先は未使用のフォルダー名にしてください。")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for item in prepared:
        loft(*item)
    s = bpy.context.scene
    bpy.context.view_layer.update()
    vertices = [v.co for ob in s.objects for v in ob.data.vertices]
    lo = [min(v[i] for v in vertices) for i in range(3)]
    hi = [max(v[i] for v in vertices) for i in range(3)]
    scale = max(hi[0] - lo[0], hi[2] - lo[2]) * 1.16
    lens = bpy.data.cameras.new("Front")
    lens.type = "ORTHO"
    lens.ortho_scale = scale
    lens.clip_start = max(0.00001, scale * 0.001)
    lens.clip_end = 10 * scale + hi[1] - lo[1] + 1
    camera = bpy.data.objects.new("Front", lens)
    s.collection.objects.link(camera)
    camera.location = ((lo[0] + hi[0]) / 2, lo[1] - scale * 2, (lo[2] + hi[2]) / 2)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    s.camera = camera
    s.render.engine = "CYCLES"
    s.cycles.samples = 12
    s.cycles.use_denoising = False
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 768
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.filepath = "//front.png"
    s.view_settings.view_transform = "Standard"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.shading.color_type = "MATERIAL"
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_floor = False
    dest.mkdir(parents=True, exist_ok=False)
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(dest / "draft.blend")):
        raise RuntimeError("保存できませんでした。")
    bpy.ops.render.render(write_still=True)
    if not (dest / "front.png").is_file():
        raise RuntimeError("正面画の出力先を確認してください。")
    print("OK", dest, len(parts), "parts")


if __name__ == "__main__":
    main()
