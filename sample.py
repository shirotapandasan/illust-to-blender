# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a small, original penguin, an editable .blend and four true camera views.

Run from a separate Blender process. All meshes, colors and materials are made
here. No source image, addon, network access or system Python is needed.
"""
import argparse
import html
import math
import re
import sys
from pathlib import Path
from math import cos, sin, pi, tau, radians
import bpy
from mathutils import Vector


def rgb(code):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", code):
        raise ValueError("色は #ED6C45 のような6桁で指定してください。")
    def linear(x):
        x /= 255
        return x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return tuple(map(linear, bytes.fromhex(code[1:]))) + (1.0,)


def paint(name, base, shadow=None, highlight=None, *, ink=False):
    """Give the panels a soft light side, a short transition and a block of shadow."""
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgb(base)
    mat.use_nodes = True
    graph = mat.node_tree
    graph.nodes.clear()
    link = graph.links.new

    def make(kind, x, y):
        n = graph.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    em = make("Emission", 100, 100)
    em.inputs["Color"].default_value = rgb(base)
    out = make("OutputMaterial", 590, 100)
    normal = make("NewGeometry", -970, 100)
    if shadow:
        dot = make("VectorMath", -730, 100)
        dot.operation = "DOT_PRODUCT"
        # Rotate light with the camera on a turntable to keep each view readable.
        convert = make("VectorTransform", -970, -230)
        convert.vector_type = "NORMAL"
        convert.convert_from = "WORLD"
        convert.convert_to = "CAMERA"
        link(normal.outputs["Normal"], convert.inputs["Vector"])
        dot.inputs[1].default_value = (-.40, .59, -.70)
        link(convert.outputs[0], dot.inputs[0])
        remap = make("MapRange", -530, 100)
        remap.inputs[1].default_value = -1
        remap.inputs[2].default_value = 1
        link(dot.outputs["Value"], remap.inputs[0])
        ramp = make("ValToRGB", -270, 100)
        ramp.color_ramp.interpolation = "LINEAR"
        c = rgb(base)
        high = rgb(highlight or base)
        low = rgb(shadow)
        stops = [(0.0, low), (.51, low), (.524, c), (.79, c), (.99, high)]
        ramp.color_ramp.elements.remove(ramp.color_ramp.elements[-1])
        for i, (pos, color) in enumerate(stops):
            el = ramp.color_ramp.elements.new(pos) if i else ramp.color_ramp.elements[0]
            el.position, el.color = pos, color
        link(remap.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], em.inputs[0])
    if ink:
        blank = make("BsdfTransparent", 80, -80)
        side = make("MixShader", 370, 140)
        link(normal.outputs["Backfacing"], side.inputs[0])
        link(blank.outputs[0], side.inputs[1])
        link(em.outputs[0], side.inputs[2])
        link(side.outputs[0], out.inputs[0])
    else:
        link(em.outputs[0], out.inputs[0])
    return mat


def obj_from_parts(name, points, faces, mat, parent):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    if mesh.validate():
        raise ValueError(f"面の作成に失敗しました。{name}")
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    return ob


def signed(x, power):
    return math.copysign(abs(x) ** power, x)


class Penguin:
    def __init__(self, scarf):
        self.root = bpy.data.objects.new("Futaba | ふたばペンギン", None)
        bpy.context.collection.objects.link(self.root)
        self.ink = paint("ふちどり", "#182839", ink=True)
        self.coat = paint("青緑の羽", "#205462", "#15344A", "#407886")
        self.back = paint("翼としっぽ", "#1B4557", "#142D40", "#366174")
        self.cream = paint("クリーム色の羽", "#FFF6DF", "#ECDBC6", "#FFFEF4")
        self.gold = paint("くちばしと足", "#FFB537", "#ED782C", "#FFDD7E")
        self.eye = paint("つぶらな目", "#172635", "#101724", "#293C47")
        self.white = paint("目の光", "#FFFFFF")
        self.pink = paint("ほっぺ", "#FFB39B", "#F39782", "#FFBFA7")
        self.leaf = paint("ふたば", "#90C952", "#499859", "#C6E978")
        self.stem = paint("葉のすじ", "#398761", "#22644C", "#5BB175")
        low = "#" + "".join(f"{round(c * q):02x}" for c, q in zip(
            bytes.fromhex(scarf[1:]), (.79, .63, .65)))
        high = "#" + "".join(f"{round(c + (255-c)*.18):02x}" for c in bytes.fromhex(scarf[1:]))
        self.scarf = paint("マフラー", scarf, low, high)
        self.thread = paint("二本の白い線", "#FFF4CC", "#F3DDA2", "#FFFFEE")

    def piece(self, name, points, faces, mat, width=0):
        ob = obj_from_parts(name, points, faces, mat, self.root)
        if width:
            outer = [v.co + v.normal * width for v in ob.data.vertices]
            shell = obj_from_parts("Ink." + name, outer, faces, self.ink, ob)
            shell.hide_set(True)
            shell.visible_shadow = False
        return ob

    def orb(self, name, center, radii, mat, width=.009, tilt=0, yaw=0, pear=0,
            exponent=1, segments=56, latitudes=32):
        """Ellipsoids with local origins for easy editing."""
        points, faces = [], []
        for j in range(1, latitudes):
            b = pi * (j/latitudes - .5)
            scale = cos(b) ** exponent * (1 - pear * sin(b))
            for i in range(segments):
                a = tau * i / segments
                points.append((radii[0]*scale*cos(a), radii[1]*scale*sin(a),
                               radii[2]*signed(sin(b), exponent)))
                if j > 1:
                    k, n = (j-2)*segments+i, (j-2)*segments+(i+1)%segments
                    faces.append((k, n, n+segments, k+segments))
        tail = len(points)
        points.extend([(0, 0, -radii[2]), (0, 0, radii[2])])
        last = (latitudes-2)*segments
        for i in range(segments):
            n = (i+1)%segments
            faces.extend([(tail, n, i), (tail+1, last+i, last+n)])
        ob = self.piece(name, points, faces, mat, width)
        ob.location = center
        ob.rotation_euler = (0, radians(tilt), radians(yaw))
        return ob

    @staticmethod
    def skin(x, z, rx=.79, ry=.658, rz=.631, center=1.494, pear=.115, y=0):
        """Depth of the curved face or belly at the requested front-view point."""
        t = (z - center) / rz
        return y - ry * math.sqrt(max(0, (1 - t*t)*(1-pear*t)**2 - (x/rx)**2))

    def patch(self, name, center_z, edge, skin, mat):
        # A fine, curved patch. The outline closes on the actual volume, not a flat card.
        steps, n = 28, 128
        coords, faces = [(0, skin(0, center_z)-.003, center_z)], []
        for j in range(1, steps+1):
            for i in range(n):
                x, dz = edge(tau*i/n)
                x, z = x*j/steps, center_z+dz*j/steps
                coords.append((x, skin(x, z)-.004, z))
                k, k2 = 1+(j-1)*n+i, 1+(j-1)*n+(i+1)%n
                faces.append((0, k, k2) if j == 1 else (k-n, k, k2, k2-n))
        return self.piece(name, coords, faces, mat)

    def build(self):
        self.orb("頭", (0, 0, 1.494), (.79, .658, .631), self.coat, .013,
                 pear=.115, segments=112, latitudes=64)
        self.orb("体", (0, .015, .641), (.59, .49, .56), self.coat, .011,
                 pear=.16, segments=88, latitudes=52)
        self.patch("白いお腹", .578, lambda a:(.455*cos(a), .468*sin(a)),
                   lambda x,z:self.skin(x,z,.59,.49,.56,.641,.16,.015), self.cream)

        def mask(a):
            u, v = cos(a), sin(a)
            # A shallow notch above the beak and two rounded lobes above the eyes.
            return .688*u, .435*v - .133*max(0,v)*math.exp(-((u/.225)**2)) + .056*v*v*u*u
        self.patch("顔の白い模様", 1.409, mask, self.skin, self.cream)
        for sign, side in [(-1, "R"), (1, "L")]:
            x, z = sign*.298, 1.461
            y = self.skin(x,z)-.009
            self.orb("目."+side, (x,y,z), (.082,.038,.109), self.eye, 0, yaw=sign*20)
            for j, (dx,dz,size) in enumerate([(-.019,.040,.022),(.016,-.026,.010)]):
                self.orb(f"目の光{j}.{side}", (x+dx,y-.032+dx*sign*.35,z+dz),
                         (size,.008,size), self.white, 0, yaw=sign*20,segments=24,latitudes=16)
            x, z = sign*.454, 1.31
            self.orb("頬."+side,(x,self.skin(x,z)-.007,z),
                     (.108,.024,.052), self.pink, 0, yaw=sign*31)
            self.orb("足."+side,(sign*.269,-.112,.123),
                     (.211,.315,.116),self.gold,.010, yaw=sign*11, exponent=.87)
            self.orb("翼."+side, (sign*.59,-.002,.665),
                     (.165,.206,.353), self.back, .010, tilt=-sign*27, pear=-.21)
        self.orb("しっぽ",(0,.454,.387),(.225,.237,.167),self.back,.009)
        self.orb("くちばしの下",(0,-.688,1.30),(.093,.084,.056),self.gold,.006)
        self.orb("くちばし",(0,-.689,1.354),(.128,.133,.061),self.gold,.008)
        self.accessories()

    def accessories(self):
        self.orb("マフラーの巻き布",(0,0,.978),(.625,.536,.159),
                 self.scarf,.011,tilt=-2,exponent=.78)
        end = self.orb("マフラーの垂れ端",(.466,-.438,.696),(.123,.072,.255),
                       self.scarf,.009,tilt=-14,yaw=20,exponent=.48,latitudes=72)
        end.data.materials.append(self.thread)
        for f in end.data.polygons:
            if -.206 < f.center.z < -.181 or -.164 < f.center.z < -.145:
                f.material_index = 1
        self.orb("結び目",(.403,-.441,.931),(.158,.119,.135),self.scarf,.009,tilt=-20)
        self.orb("芽の茎",(0,.004,2.145),(.033,.033,.101),self.stem,.006,tilt=4)
        for sign, side in [(-1,"R"),(1,"L")]:
            angle, length = sign * (64 if sign<0 else 50), (.177 if sign<0 else .208)
            direction = Vector((sin(radians(angle)),0,cos(radians(angle))))
            origin = Vector((0,0,2.168))
            self.orb("ふたば."+side,origin+direction*length,
                     (.09,.054,length+.009),self.leaf,.008,tilt=angle,pear=-.19)
            self.orb("葉のすじ."+side,origin+direction*length*.85+Vector((0,-.048,0)),
                     (.010,.011,length*.65),self.stem,0,tilt=angle,segments=24,latitudes=16)


def aim(cam, angle):
    a = radians(angle)
    direction = Vector((sin(a),-cos(a),.052)).normalized()
    cam.location = Vector((0,0,1.221))+direction*7
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()


def setup():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 14
    scene.cycles.max_bounces = 1
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.use_denoising = False
    scene.cycles.use_animated_seed = False
    scene.render.resolution_x = scene.render.resolution_y = 864
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_stamp = False
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("白い背景")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1,1,1,1)
    camera_data = bpy.data.cameras.new("立ち絵")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 2.76
    camera = bpy.data.objects.new("正面カメラ", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    aim(camera, 0)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "MATERIAL"
                space.overlay.show_floor = False
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_location = (0,0,1.22)
                space.region_3d.view_distance = 3.1
    return scene, camera


VIEWS = [(0,"front","正面"), (45,"angle45","斜め45度"), (90,"side","真横"), (180,"back","背面")]


def write_guide(dest, scarf):
    cards = "".join(f'<figure><a href="{name}.png"><img src="{name}.png" alt="{label}"></a>'
                    f'<figcaption>{label}</figcaption></figure>' for _,name,label in VIEWS)
    guide = """<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ふたばペンギンを見比べる</title>
<style>body{max-width:1080px;margin:4vh auto;padding:0 4vw;background:#f6f4ec;color:#173b43;font:16px/1.7 sans-serif}
h1{font-size:clamp(22px,4vw,34px);margin-bottom:0}main{display:grid;gap:12px;grid-template-columns:1fr 1fr}
figure{margin:0;padding-bottom:.8em;background:white;border-radius:12px;overflow:hidden;text-align:center;font-weight:bold}
img{width:100%;max-height:42vh;object-fit:contain}a{color:#086452}section{padding:16px 20px;background:white;border-left:4px solid #889c43;margin-top:20px}
small{color:#46636b}@media(max-width:520px){main{grid-template-columns:1fr}}</style>
<h1>ふたばペンギンを見比べる</h1><p>同じ立体を四つの角度から撮りました。正面と斜めで、くちばしの厚みや結び目の位置を見てください。</p>
<main>""" + cards + """</main><section>編集するなら同じフォルダーの <b>futaba.blend</b> をBlenderで開いてください。
作業中は簡易表示です。F12で線と影を確認できます。<br>次に頼む例　「元の版を残し、マフラーだけ水色に変えて正面と斜めを見せてください」<br>
<small>マフラーの色　""" + html.escape(scarf) + """　／　この見本はコードから作った静止モデルです。</small></section></html>"""
    (dest/"index.html").write_text(guide,encoding="utf8")
    (dest/"続き.md").write_text(
        "# ふたばペンギン\n\n編集用は futaba.blend、見比べるときは index.html。\n"
        f"\nマフラーは {scarf}。頭の芽、頬とくちばし、結び目の側を保っています。\n"
        "4方向を撮影。次はマフラーの色だけを変えて別の出力先で試せます。動きとVRMは含みません。\n",
        encoding="utf8")


def main():
    if not bpy.app.background:
        raise RuntimeError("別のBlenderを -b で起動してください。")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="work/futaba", type=Path)
    parser.add_argument("--scarf", default="#F36D48", help="マフラーの色を #rrggbb で指定")
    opts = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    rgb(opts.scarf)
    dest = opts.out.resolve()
    if dest.exists():
        raise FileExistsError("すでにある作品は残します。--out で新しい保存先を指定してください。")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model = Penguin(opts.scarf)
    model.build()
    scene, camera = setup()
    bpy.context.view_layer.update()
    dest.mkdir(parents=True, exist_ok=False)
    scene.render.filepath = "//front.png"
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(dest/"futaba.blend")):
        raise RuntimeError("モデルの保存を確認してください。")
    scene.render.use_persistent_data = True
    for angle,filename,_ in VIEWS:
        aim(camera,angle)
        scene.render.filepath = str(dest/(filename+".png"))
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError("描画が終わりませんでした。")
    write_guide(dest,opts.scarf)
    print("OK", dest/"index.html")


if __name__ == "__main__":
    main()
