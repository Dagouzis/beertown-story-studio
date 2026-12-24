"""Blender 4.5 竖屏渲染器，由 studio.py 调用。场景、动作、镜头均在 blocking.py 调度。"""
import argparse
import json
import sys
from pathlib import Path
from math import radians

import bpy
from mathutils import Vector, Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocking import build, lookup, pose_at


def rgb(code):
    vals = [int(code[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(c/12.92 if c < .04045 else ((c+.055)/1.055)**2.4 for c in vals)


def place(name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def material(code):
    kind, _, hexstr = code.rpartition(":")
    color = rgb(hexstr)
    mat = bpy.data.materials.new(code)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    roughness, metallic, emission = {
        "glass":(.21,.24,.12), "metal":(.38,.43,.043), "skin":(.64,0,.126),
        "hair":(.365,.028,.023), "glow":(.47,0,1.62), "ink":(.91,0,.77),
        "cloth":(.84,0,.035), "stone":(.79,0,.022)
    }.get(kind, (.68,0,.033))
    params = bsdf.inputs
    params["Base Color"].default_value = (*[v*.32 for v in color],1) if kind == 'ink' else (*color,1)
    params["Roughness"].default_value = roughness
    params["Metallic"].default_value = metallic
    params["Specular IOR Level"].default_value = .07 if kind=="ink" else (.21 if roughness>.51 else .43)
    params["Emission Color"].default_value = (*color,1)
    params["Emission Strength"].default_value = emission
    if kind in ("stone","cloth","metal"):
        # 局部坐标使布料和金属纹理随衣袖、道具移动。
        textile = kind=="cloth"
        coord = nodes.new('ShaderNodeTexCoord')
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 82 if textile else 9
        noise.inputs["Detail"].default_value = 2
        link(coord.outputs["Object"], noise.inputs["Vector"])
        mix = nodes.new("ShaderNodeMixRGB")
        strength = .52 if textile else .155
        mix.inputs[1].default_value = (*[x*(1-strength) for x in color],1)
        mix.inputs[2].default_value = (*[x*(1+strength) for x in color],1)
        link(noise.outputs["Fac"], mix.inputs[0])
        link(mix.outputs[0], params["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .19 if textile else .12
        bump.inputs["Distance"].default_value = .008 if textile else .025
        link(noise.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs["Normal"], params["Normal"])
    return mat


def sky(scene):
    world = bpy.data.worlds.new("午后")
    world.use_nodes = True
    scene.world = world
    nodes, link = world.node_tree.nodes, world.node_tree.links.new
    bg = next(n for n in nodes if n.type=="BACKGROUND")
    coord = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    link(coord.outputs["Generated"], separate.inputs[0])
    mapping = nodes.new("ShaderNodeMapRange")
    mapping.inputs["From Min"].default_value = -.08
    mapping.inputs["From Max"].default_value = .956
    link(separate.outputs["Z"], mapping.inputs[0])
    colors = nodes.new("ShaderNodeValToRGB")
    gradient = colors.color_ramp
    gradient.elements[0].color = (.147,1.036,1.133,1)
    gradient.elements.new(.43).color = (.012,.651,.989,1)
    gradient.elements[-1].color = (.005,.203,.654,1)
    link(mapping.outputs[0],colors.inputs[0])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (.447,.535,.657,1)
    link(nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"],mix.inputs[0])
    link(colors.outputs["Color"],mix.inputs[2])
    link(mix.outputs[0], bg.inputs["Color"])
    for pos, power, tint, angle, shadows in [
        ((-12,-9,18),3.42,(1,.863,.677),9,True),
        ((5.7,-10,4),1.15,(1,.865,.774),17,False),
        ((4,9,7),1.86,(.491,.807,1.),12,False)]:
        lamp = bpy.data.lights.new("日光", "SUN")
        lamp.energy, lamp.color, lamp.angle = power, tint, radians(angle)
        lamp.use_shadow = shadows
        light = place("日光", lamp)
        light.location = pos
        light.rotation_euler = Vector(pos).to_track_quat("Z", "Y").to_euler()


def finish(scene):
    # 4.5 的发光阈值在输入插槽。5.x 合成树接口不同，保留直接成像。
    if bpy.app.version >= (5,0,0):
        return
    scene.use_nodes = True
    scene.view_layers[0].use_pass_z = True
    nodes, link = scene.node_tree.nodes, scene.node_tree.links.new
    nodes.clear()
    source = nodes.new("CompositorNodeRLayers")
    out = nodes.new("CompositorNodeComposite")
    # 远处街道的空气透视。深度为无穷大的天空单独保留。
    ramp = nodes.new("CompositorNodeMapRange")
    ramp.inputs[1].default_value, ramp.inputs[2].default_value = 11, 78
    ramp.inputs[3].default_value, ramp.inputs[4].default_value = 0, .48
    ramp.use_clamp = True
    link(source.outputs["Depth"], ramp.inputs[0])
    limit = nodes.new("CompositorNodeMath")
    limit.operation = "LESS_THAN"
    limit.inputs[1].default_value = 248
    link(source.outputs["Depth"],limit.inputs[0])
    alpha = nodes.new("CompositorNodeMath")
    alpha.operation = "MULTIPLY"
    link(limit.outputs[0],alpha.inputs[0])
    link(ramp.outputs[0],alpha.inputs[1])
    haze = nodes.new("CompositorNodeMixRGB")
    haze.inputs[2].default_value = (.19,.48,.65,1)
    link(alpha.outputs[0],haze.inputs[0])
    link(source.outputs["Image"],haze.inputs[1])
    glow = nodes.new("CompositorNodeGlare")
    glow.glare_type, glow.quality = "FOG_GLOW","MEDIUM"
    glow.inputs["Threshold"].default_value = 1.35
    glow.inputs["Strength"].default_value = .136
    glow.inputs["Size"].default_value = .37
    link(haze.outputs[0], glow.inputs["Image"])
    ellipse = nodes.new("CompositorNodeEllipseMask")
    ellipse.inputs["Size"].default_value = (1.04,1.82)
    blur = nodes.new("CompositorNodeBlur")
    blur.filter_type = "FAST_GAUSS"
    w = scene.render.resolution_x * scene.render.resolution_percentage / 100
    blur.inputs["Size"].default_value = (w*.32,w*.52)
    link(ellipse.outputs[0],blur.inputs[0])
    edge = nodes.new("CompositorNodeMapRange")
    edge.inputs[3].default_value,edge.inputs[4].default_value = .56,1.08
    link(blur.outputs[0],edge.inputs[0])
    vignette = nodes.new("CompositorNodeMixRGB")
    vignette.blend_type = "MULTIPLY"
    vignette.inputs[0].default_value = 1.
    link(glow.outputs["Image"],vignette.inputs[1])
    link(edge.outputs[0],vignette.inputs[2])
    link(vignette.outputs[0],out.inputs[0])


def triples(flat):
    return list(zip(*[iter(flat)]*3))


class Set:
    def __init__(self, stage, tl, full=False):
        scene = self.scene = bpy.context.scene
        self.stage = stage
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        r = scene.render
        r.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version < (5,0,0) else "CYCLES"
        if r.engine == "CYCLES":
            scene.cycles.samples = 20 if full else 10
            scene.cycles.use_denoising = True
        else:
            scene.eevee.taa_render_samples = 24 if full else 16
        r.resolution_x, r.resolution_y = tl["width"], tl["height"]
        r.resolution_percentage = 100 if full else 50
        r.fps = tl["fps"]
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.compression = 13
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = -.455
        sky(scene)
        finish(scene)
        self.camera = scene.camera = place("竖屏", bpy.data.cameras.new("9x16"))
        lens = self.camera.data
        lens.sensor_fit, lens.sensor_width = "HORIZONTAL",36
        lens.clip_start, lens.clip_end = .075, 250.
        lens.dof.use_dof = True
        lens.dof.aperture_fstop = .52
        self.camera.rotation_mode = 'QUATERNION'
        self.groups, self.meshes, mats = [], [], {}
        for row in stage.nodes:
            idx=row["parent"]
            self.groups.append(place(row["name"],parent=self.groups[idx] if idx>=0 else None))
        for g in stage.geo.values():
            node, code = g["node"], g["mat"]
            m = bpy.data.meshes.new(code)
            m.from_pydata(triples(g["vertices"]), [], triples(g["triangles"]))
            if g["smooth"]:
                m.polygons.foreach_set("use_smooth", [True]*len(m.polygons))
            m.update()
            if code not in mats:
                mats[code] = material(code)
            m.materials.append(mats[code])
            self.meshes.append((node,place(code,m,self.groups[node])))

    def pose(self, frame):
        changes = {row[0]:row[1:] for row in frame["moves"]}
        invisible = set()
        for i,(obj,node) in enumerate(zip(self.groups,self.stage.nodes)):
            values = changes.get(i)
            if values is None:
                p, r, sc = node["p"],node["r"],node["sc"]
            else:
                p, r, sc = values[:3],values[3:6],values[6:9]
            obj.location, obj.rotation_euler, obj.scale = p,r,sc
            if node["parent"] in invisible or not all(sc):
                invisible.add(i)
        for idx, obj in self.meshes:
            hidden = idx in invisible
            if obj.hide_render != hidden:
                obj.hide_render = hidden
        cam, lens, data = self.camera, self.camera.data, frame["cam"]
        cam.location = data[:3]
        cam.rotation_quaternion = (Vector(data[3:6])-cam.location).to_track_quat('-Z','Y') @ Quaternion((0,0,1),data[7])
        lens.lens, lens.dof.focus_distance = data[6],data[8]

    def still(self, frame, path):
        self.pose(frame)
        self.scene.render.filepath = str(Path(path).resolve())
        bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeline", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    tl = json.loads(args.timeline.read_text(encoding="utf-8-sig"))
    stage = build()
    actions = lookup(tl)
    shot = Set(stage, tl, args.full)
    frames = range(tl["total_frames"]) if args.full else tl["preview_frames"]
    for f in frames:
        shot.still(pose_at(stage, tl, f, actions), args.out / f"frame_{f+1:04d}.png")


if __name__ == "__main__":
    main()
