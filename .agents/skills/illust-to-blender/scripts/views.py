# SPDX-License-Identifier: GPL-3.0-or-later
"""Inspect one or two Blender characters with the same orthographic camera."""
import argparse
from array import array
from fnmatch import fnmatchcase
import hashlib
import html
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def open_scene(path, frame, scene_name, omit):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    if scene_name:
        bpy.context.window.scene = bpy.data.scenes[scene_name]
    scene = bpy.context.scene
    if frame is not None:
        scene.frame_set(frame)
    bpy.context.view_layer.update()
    # An F12-only outline shell may hide the entire face in Workbench.
    # Use the intersection of viewport and render visibility for both fit and draw.
    excluded = []
    for obj in scene.objects:
        if obj.type not in {"MESH", "CURVE", "SURFACE", "META", "FONT", "CURVES"}:
            continue
        if not obj.visible_get() or obj.hide_render or any(fnmatchcase(obj.name, p) for p in omit):
            obj.hide_render = True
            excluded.append(obj.name)
        else:
            for modifier in obj.modifiers:
                if not modifier.show_viewport:
                    modifier.show_render = False
    bpy.context.view_layer.update()
    return scene, excluded


def bounds(scene):
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for ob in scene.objects:
        if ob.type not in {"MESH", "CURVE", "SURFACE", "META", "FONT", "CURVES"}:
            continue
        if ob.hide_render or not ob.visible_get():
            continue
        obj = ob.evaluated_get(graph)
        points.extend(obj.matrix_world @ Vector(p) for p in obj.bound_box)
    if not points:
        raise ValueError("表示中に描画できる形状が見つかりません。シーンと表示設定を確認してください。")
    return points


def framing(points):
    low, high = (Vector(fn(v[k] for v in points) for k in range(3)) for fn in (min, max))
    center = (low + high) * 0.5
    size = 1.13 * max(high.z - low.z, math.hypot(high.x - low.x, high.y - low.y))
    if not math.isfinite(size) or size < 0.0001:
        raise ValueError("モデルの大きさを確認してください。")
    return center, size


def setup(scene, size, pixels, shader):
    camera = bpy.data.cameras.new("Review")
    camera.type = "ORTHO"
    camera.ortho_scale = size
    camera.clip_start = size * 0.01
    camera.clip_end = size * 10
    obj = bpy.data.objects.new("Review", camera)
    scene.collection.objects.link(obj)
    scene.camera = obj
    for mark in scene.timeline_markers:
        mark.camera = None
    render = scene.render
    if shader:
        render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 12
        scene.cycles.use_denoising = False
    else:
        render.engine = "BLENDER_WORKBENCH"
    render.resolution_x = render.resolution_y = pixels
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.use_compositing = render.use_sequencer = render.use_border = False
    render.use_multiview = False
    render.use_stamp = False
    render.use_file_extension = True
    render.film_transparent = True
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.studio_light = "paint.sl"
    shade.show_object_outline = False
    shade.show_shadows = False
    shade.show_cavity = False
    shade.show_specular_highlight = False
    shade.single_color = (0.68, 0.68, 0.68)
    scene.display.render_aa = "8"
    return obj


def silhouette(path):
    img = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = img.size
        values = array("f", [0]) * (w * h * 4)
        img.pixels.foreach_get(values)
        rows = {}
        for y in range(h):
            start = 4 * w * y + 3
            row = values[start:start + 4 * w:4]
            left = next((x for x in range(w) if row[x] >= 0.5), None)
            if left is not None:
                right = next(x for x in reversed(range(w)) if row[x] >= 0.5)
                rows[h - 1 - y] = (left, right)
        if not rows:
            raise ValueError(f"{path.name} に不透明な部分が見つかりません。")
        border = min(min(rows), h - 1 - max(rows), min(l for l, r in rows.values()),
                     w - 1 - max(r for l, r in rows.values()))
        return rows, border
    finally:
        bpy.data.images.remove(img)


def difference(a, b):
    common = a.keys() & b.keys()
    changes = [(abs(a[y][k] - b[y][k]), y, k) for y in common for k in (0, 1)]
    peak = max(changes, default=None)
    return {
        "max_edge_px": peak[0] if peak else None,
        "at_row_from_top": peak[1] if peak and peak[0] else None,
        "side": ("left", "right")[peak[2]] if peak and peak[0] else None,
        "unmatched_rows": len(a.keys() ^ b.keys()),
    }


def write_page(out, report):
    labels_by_tag = [f"{k}　{html.escape(v['label'])}" for k, v in report["inputs"].items()]
    items = []
    for r in report["views"]:
        filenames = r["files"]
        title = f"{r['angle']}°　" + {"clay": "単色", "material": "材質色", "texture": "テクスチャ", "shader": "材質の陰影（Cycles）"}[r["mode"]]
        note = "端に接しています。画角を確認してください。" if min(r["margins"]) == 0 else ""
        if "difference" in r:
            diff = r["difference"]
            peak = diff["max_edge_px"]
            note += (f"外形の最大差 {peak}px" if peak is not None else "共通の行なし")
            note += f"　片方だけに形がある行 {diff['unmatched_rows']}"
        images = "".join(f'<figure><a href="{name}"><img src="{name}" alt="{tag} {title}"></a><figcaption>{tag}</figcaption></figure>'
                         for tag, name in zip(labels_by_tag, filenames))
        items.append(f'<article><h2>{title}</h2><div>{images}</div><p>{note}</p></article>')
    labels = "　／　".join(f"{k}　{html.escape(v['label'])} ／ {html.escape(v['file'])}（{v['frame']}コマ目）"
                          for k, v in report["inputs"].items())
    page = """<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>角度を合わせて見比べる</title>
<style>*{box-sizing:border-box}body{max-width:1180px;margin:auto;padding:3%;background:#f6f5f0;color:#183d37;font:16px/1.7 sans-serif;overflow-wrap:anywhere}
h1{font-size:clamp(24px,4vw,36px)}h2{font-size:20px;margin:0}article{margin:22px 0;background:white;padding:2%;border-radius:16px}
div{display:flex;gap:6px}figure{margin:0;min-width:0;flex:1;text-align:center}img{width:100%;max-width:620px;display:block;margin:auto;background:#dde7e4}
figcaption{font-weight:bold}p{margin:.4rem 0}a:focus-visible{outline:3px solid #bb673e}</style>
<h1>角度を合わせて見比べる</h1><p>""" + labels + """</p>
<p>同じ平行投影で撮った作業表示です。画像を押すと拡大できます。最終の陰影や線は元のシーンを開いて描画してください。</p>
<p>外形差は両方に形がある行の左右端を比べます。目の形や模様、絵に似ているかの判定は含みません。</p>
""" + "\n".join(items) + "</html>"
    (out / "index.html").write_text(page, encoding="utf-8")


def main():
    if not bpy.app.background:
        raise RuntimeError("別のBlenderを -b で起動してください。")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", type=Path)
    ap.add_argument("--compare", type=Path)
    ap.add_argument("--label-a", help="画面でAに付ける名前")
    ap.add_argument("--label-b", help="画面でBに付ける名前")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--scene", help="両方で同じ名前のシーンを選択")
    ap.add_argument("--omit", action="append", default=[], help="除外する物の名前。例: --omit 'Floor*'")
    ap.add_argument("--frame", type=int)
    ap.add_argument("--yaw", type=float, default=0, help="正面の補正角。前が−Yなら0、+Yなら180")
    ap.add_argument("--angles", nargs="+", type=int, default=[0, 45, -45, 90, 180])
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--mode", choices=("both", "clay", "material", "texture", "shader"), default="both")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not 128 <= args.size <= 2048 or not math.isfinite(args.yaw):
        ap.error("画像サイズを128～2048、正面の補正角は有限の値にしてください。")
    if len(set(args.angles)) != len(args.angles) or any(abs(a) > 360 for a in args.angles):
        ap.error("角度は−360から360の間で重複なく指定してください。")
    out = args.out.resolve()
    if out.exists():
        raise FileExistsError("既存の出力を守るため、新しい保存先を指定してください。")
    paths = {"A": args.model.resolve()}
    if args.compare:
        paths["B"] = args.compare.resolve()
    modes = ["clay", "material"] if args.mode == "both" else [args.mode]
    report = {"blender": bpy.app.version_string, "resolution": args.size, "yaw": args.yaw,
              "inputs": {}, "views": []}
    points = []
    for tag, path in paths.items():
        if not path.is_file() or path.suffix.lower() != ".blend":
            raise ValueError(f"読み込む .blend を確認してください。{path.name}")
        s, excluded = open_scene(path, args.frame, args.scene, args.omit)
        points.extend(bounds(s))
        label = (args.label_a if tag == "A" else args.label_b) or path.parent.name or path.stem
        report["inputs"][tag] = {"file": path.name, "label": label, "sha256": sha(path), "scene": s.name,
                                 "frame": s.frame_current, "excluded": excluded}
    if len({v["frame"] for v in report["inputs"].values()}) > 1:
        raise ValueError("保存時のコマが違います。--frame で比較するコマをそろえてください。")
    center, scale = framing(points)
    out.mkdir(parents=True, exist_ok=False)
    report.update(center=list(center), ortho_scale=scale)
    records, edges = {}, {}
    for tag, path in paths.items():
        scene, _ = open_scene(path, args.frame, args.scene, args.omit)
        cam = setup(scene, scale, args.size, args.mode == "shader")
        for angle in args.angles:
            a = math.radians(angle + args.yaw)
            pos = Vector((math.sin(a), -math.cos(a), 0))
            cam.location = center + pos * scale * 2
            cam.rotation_euler = (-pos).to_track_quat("-Z", "Y").to_euler()
            for mode in modes:
                scene.display.shading.color_type = {"clay": "SINGLE", "material": "MATERIAL",
                                                    "texture": "TEXTURE", "shader": "MATERIAL"}[mode]
                path_png = out / f"{tag}_{mode}_{angle:+04d}.png"
                scene.render.filepath = str(path_png)
                bpy.ops.render.render(write_still=True)
                outline, margin = silhouette(path_png)
                key = (angle, mode)
                if tag == "A":
                    records[key] = {"angle": angle, "mode": mode, "files": [], "margins": []}
                    edges[key] = outline
                else:
                    records[key]["difference"] = difference(edges[key], outline)
                records[key]["files"].append(path_png.name)
                records[key]["margins"].append(margin)
        if sha(path) != report["inputs"][tag]["sha256"]:
            raise RuntimeError("作業中に読み込み元が変わりました。判定を保留してください。")
    report["views"] = list(records.values())
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    write_page(out, report)
    print("OK", out / "index.html")


if __name__ == "__main__":
    main()
