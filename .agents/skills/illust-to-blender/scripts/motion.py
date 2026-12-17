# SPDX-License-Identifier: GPL-3.0-or-later
"""Check chosen mesh pairs and minimum world Z on evaluated animation frames."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def geometry(item, graph, need_tree):
    ob = item.evaluated_get(graph)
    mesh = ob.to_mesh()
    try:
        vertices = [ob.matrix_world @ p.co for p in mesh.vertices]
        if not vertices or not mesh.polygons:
            raise ValueError(f"面のあるメッシュを指定してください。{item.name}")
        if not all(math.isfinite(c) for v in vertices for c in v):
            raise ValueError(f"頂点座標が不正です。{item.name}")
        tree = None
        if need_tree:
            mesh.calc_loop_triangles()
            tree = BVHTree.FromPolygons(vertices, [tuple(t.vertices) for t in mesh.loop_triangles],
                                        all_triangles=True, epsilon=0.0)
        return tree, min(v.z for v in vertices)
    finally:
        ob.to_mesh_clear()


def main():
    if not bpy.app.background:
        raise RuntimeError("別のBlenderを -b で起動してください。")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", type=Path)
    ap.add_argument("--pair", nargs=2, action="append", default=[], metavar=("A", "B"))
    ap.add_argument("--foot", action="append", default=[], help="足のメッシュ単位で床を確認")
    ap.add_argument("--floor", type=float, default=0.0, help="床のワールドZ。単位はBlenderの座標値")
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--scene")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if a.step < 1 or a.end < a.start or not math.isfinite(a.floor):
        ap.error("範囲、間隔または床の位置を確認してください。")
    if not a.pair and not a.foot:
        ap.error("少なくとも一つの --pair または --foot を指定してください。")
    if any(x == y for x, y in a.pair):
        ap.error("異なる部品のペアを指定してください。")
    model, out = a.model.resolve(), a.out.resolve()
    if out.exists() or not model.is_file() or model.suffix.lower() != ".blend":
        ap.error("既存の .blend と未使用の出力フォルダーを指定してください。")
    original = digest(model)
    bpy.ops.wm.open_mainfile(filepath=str(model), load_ui=False, use_scripts=False)
    if a.scene:
        bpy.context.window.scene = bpy.data.scenes[a.scene]
    scene = bpy.context.scene
    if a.start < scene.frame_start or a.end > scene.frame_end:
        ap.error(f"シーンの範囲は {scene.frame_start} ～ {scene.frame_end} です。")
    targets = {n for pair in a.pair for n in pair}
    names = sorted(targets | set(a.foot))
    for name in names:
        if name not in bpy.context.view_layer.objects or scene.objects[name].type != "MESH":
            ap.error(f"現在のレイヤーにメッシュが見つかりません。{name}")
    frames = list(range(a.start, a.end + 1, a.step))
    if frames[-1] != a.end:
        frames.append(a.end)
    rows = []
    for f in frames:
        scene.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        data = {name: geometry(scene.objects[name], graph, name in targets) for name in names}
        hits = [len(data[x][0].overlap(data[y][0])) for x, y in a.pair]
        low = [data[x][1] - a.floor for x in a.foot]
        rows.append([f, *hits, *low])
    if digest(model) != original:
        raise RuntimeError("入力が作業中に変わりました。判定を保留してください。")
    report = {"input": model.name, "sha256": original, "scene": scene.name, "samples": len(rows),
              "first": frames[0], "last": frames[-1], "step": a.step, "floor_z": a.floor,
              "pairs": [], "feet": [], "units": "Blender units"}
    for i, pair in enumerate(a.pair, 1):
        found = [row[0] for row in rows if row[i]]
        report["pairs"].append({"objects": pair, "samples_with_surface_overlap": len(found),
                                "first_frame": found[0] if found else None,
                                "max_triangle_pairs": max(row[i] for row in rows)})
    for i, foot in enumerate(a.foot, 1 + len(a.pair)):
        lowest = min(rows, key=lambda row: row[i])
        report["feet"].append({"mesh": foot, "minimum_z_minus_floor": lowest[i], "frame": lowest[0]})
    out.mkdir(parents=True, exist_ok=False)
    with (out / "frames.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["frame"] + [f"pair_{i+1}" for i in range(len(a.pair))]
                        + [f"foot_{i+1}" for i in range(len(a.foot))])
        writer.writerows(rows)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("OK", out / "report.json")


if __name__ == "__main__":
    main()
