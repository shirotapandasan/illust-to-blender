# SPDX-License-Identifier: GPL-3.0-or-later
"""Run via Blender -b --factory-startup --disable-autoexec -P tests/smoke.py -- NEW_DIR."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / ".agents" / "skills" / "illust-to-blender" / "scripts"


def run(script, *args, failure=None):
    proc = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--disable-autoexec",
                           "-t", "2", "--python-exit-code", "1", "-P", str(SCRIPTS / script),
                           "--", *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    msg = proc.stdout.decode("utf8", "replace")
    if failure is None:
        assert proc.returncode == 0, msg[-2500:]
    else:
        assert proc.returncode != 0 and failure in msg, msg[-2500:]


def saved(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report(folder):
    return json.loads((folder / "report.json").read_text(encoding="utf8"))


def exercise_sample(root):
    """Build both colorways and check that the underlying model was preserved."""
    orange, blue = root / "見本 オレンジ", root / "見本 水色"
    run(ROOT / "sample.py", "--out", orange)
    initial = saved(orange / "futaba.blend")
    run(ROOT / "sample.py", "--out", orange, failure="FileExistsError")
    run(ROOT / "sample.py", "--out", root / "bad", "--scarf", "?", failure="ValueError")
    assert not (root / "bad").exists() and saved(orange / "futaba.blend") == initial
    run(ROOT / "sample.py", "--out", blue, "--scarf", "#46B8DA")

    def inspect(path):
        views = ["front.png", "angle45.png", "side.png", "back.png"]
        page = (path / "index.html").read_text(encoding="utf8")
        assert (path / "続き.md").is_file()
        for file in views:
            assert f'src="{file}"' in page and (path / file).stat().st_size > 10000
        assert len({saved(path / file) for file in views}) == len(views)
        bpy.ops.wm.open_mainfile(filepath=str(path / "futaba.blend"), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        assert scene.camera.data.type == "ORTHO"
        assert not bpy.data.libraries
        assert not [im for im in bpy.data.images if im.source == "FILE" and im.filepath]
        meshes = [o for o in scene.objects if o.type == "MESH"]
        assert len(meshes) >= 18
        # Compare geometry and transformations, not filenames or preview thumbnails.
        signature = hashlib.sha256()
        for item in sorted(meshes, key=lambda x: x.name):
            signature.update(item.name.encode())
            signature.update(repr([list(row) for row in item.matrix_world]).encode())
            signature.update(repr([tuple(v.co) for v in item.data.vertices]).encode())
        colors = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
        return signature.hexdigest(), colors

    shape_a, materials_a = inspect(orange)
    shape_b, materials_b = inspect(blue)
    assert shape_a == shape_b
    assert materials_a.keys() == materials_b.keys()
    assert [n for n in materials_a if materials_a[n] != materials_b[n]] == ["マフラー"]
    assert saved(orange / "front.png") != saved(blue / "front.png")
    assert saved(orange / "futaba.blend") == initial
    print("Sample passed: four views, reload, one material changed, inputs preserved.")


def main():
    assert bpy.app.background
    root = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    root.mkdir(parents=True, exist_ok=False)
    # Only test geometry. There are no external images, models or downloads.
    for tag, depth in [("A", .3), ("B", .5)]:
        data = {"parts": [{"name": "Body", "rings": [[0, .18, .15, 0, 0], [.2, .36, depth, 0, 0],
                         [.4, .28, .14, 0, 0], [.65, .1, .05, 0, 0]], "color": "#397b88",
                         "shadow": "#14415a"}, {"name": "Tip", "center": [0, 0, .7],
                         "radii": [.08, .07, .08], "color": "#fbba49"}]}
        path = root / (tag + ".json")
        path.write_text(json.dumps(data), encoding="utf8")
        run("shape.py", path, root / tag)
        assert (root / tag / "front.png").stat().st_size > 2000
    a, b = (root / tag / "draft.blend" for tag in "AB")
    initial = (saved(a), saved(b))
    run("shape.py", root / "A.json", root / "A", failure="FileExistsError")
    data["parts"][0]["rings"].reverse()
    invalid = root / "invalid.json"
    invalid.write_text(json.dumps(data), encoding="utf8")
    run("shape.py", invalid, root / "invalid", failure="ValueError")
    assert not (root / "invalid").exists()
    target = root / "角度の比較"
    run("views.py", a, "--compare", b, "--label-a", "薄い案", "--label-b", "厚い案 <2>",
        "--out", target, "--size", 256)
    page = (target / "index.html").read_text(encoding="utf8")
    assert "薄い案" in page and "厚い案 &lt;2&gt;" in page
    rows = report(target)["views"]
    assert len(rows) == 10
    assert all(min(row["margins"]) > 0 for row in rows)
    assert len(list(target.glob("*.png"))) == 20 and (target / "index.html").is_file()
    by_angle = {row["angle"]: row["difference"]["max_edge_px"] for row in rows if row["mode"] == "clay"}
    assert by_angle[0] <= 1 and by_angle[45] > 1 and by_angle[90] > by_angle[45], by_angle
    run("views.py", a, "--out", target, failure="FileExistsError")
    run("views.py", a, "--compare", b, "--angles", 0, 45, "--mode", "shader",
        "--out", root / "tone", "--size", 256)
    assert len(list((root / "tone").glob("*.png"))) == 4
    assert all(min(row["margins"]) > 0 for row in report(root / "tone")["views"])
    assert (saved(a), saved(b)) == initial
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 5
    bpy.ops.mesh.primitive_cube_add(size=1)
    bpy.context.object.name = "Fixed"
    bpy.ops.mesh.primitive_cube_add(size=.8)
    moving = bpy.context.object
    moving.name = "Moving"
    for f, x in ((1, 2), (3, .65), (5, 2)):
        moving.location = (x, .12, .15)
        moving.keyframe_insert(data_path="location", frame=f)
    bpy.ops.mesh.primitive_cube_add(size=10)
    bpy.context.object.name = "HiddenShell"
    bpy.context.object.hide_set(True)
    scene.frame_set(1)
    model = root / "test.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(model))
    before = saved(model)
    run("views.py", model, "--out", root / "fit", "--angles", 0, "--mode", "clay", "--size", 192)
    fit = report(root / "fit")
    assert "HiddenShell" in fit["inputs"]["A"]["excluded"]
    assert min(fit["views"][0]["margins"]) > 0
    run("motion.py", model, "--pair", "Fixed", "Moving", "--foot", "Moving", "--floor", 0,
        "--start", 1, "--end", 5, "--step", 2, "--out", root / "move")
    mot = report(root / "move")
    assert mot["samples"] == 3 and mot["pairs"][0]["first_frame"] == 3
    assert mot["pairs"][0]["samples_with_surface_overlap"] == 1
    assert abs(mot["feet"][0]["minimum_z_minus_floor"] + .25) < 1e-5
    run("motion.py", model, "--foot", "Moving", "--start", 1, "--end", 5,
        "--step", 3, "--out", root / "end")
    assert report(root / "end")["samples"] == 3
    assert saved(model) == before
    exercise_sample(root)
    print("PASS", bpy.app.version_string, by_angle, root)


if __name__ == "__main__":
    main()
