"""Quick clay-table render of the sculpts. usage: preview.py out.png full|face names..."""
import bpy, pickle, sys, math, numpy as np
out, mode, *names = sys.argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
m = bpy.data.materials.new('m'); m.use_nodes = True
a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .75
m.node_tree.links.new(a.outputs[0], b.inputs[0])
for i, n in enumerate(names):
    d = pickle.load(open(f'/tmp/cache/{n}.pkl', 'rb'))
    for l in d['layers']:
        if l['tag'] in ('boots',) and n == 'Pim': continue
        if l['tag'] == 'bare' and n == 'Keeper': continue
        me = bpy.data.meshes.new('x'); me.from_pydata(l['v'].tolist(), [], l['t'].tolist()); me.materials.append(m)
        c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[l['c'], np.ones(len(l['c']))].astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(l['n'].tolist())
        o = bpy.data.objects.new('x', me); S.collection.objects.link(o)
        if mode == 'face': o.location = (i * .42 - d['J']['head'][0], -d['J']['head'][1], 1.5 - d['J']['head'][2])
        else: o.location = (i * 1.0, 0, 0)
n = len(names); cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
w = (n - 1) * (.42 if mode == 'face' else 1.0) / 2
from mathutils import Vector
p, t = (Vector((w + .35, -2.6, 1.68)), Vector((w, 0, 1.55))) if mode == 'face' else (Vector((w + 1.4, -7, 2.3)), Vector((w, 0, .85)))
co.location = p; co.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); cam.lens = 60 if mode == 'face' else 62
for loc, e, c in (((-3, -4, 5), 420, (1, .85, .65)), ((4, 1, 3), 260, (.6, .8, 1)), ((2, -5, 1), 60, (1, 1, 1))):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.color = c; l.size = 1.2; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (Vector((w, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o)
S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.12, .12, .13, 1)
S.render.engine = 'CYCLES'; S.cycles.samples = 12; S.cycles.use_denoising = True; S.view_settings.view_transform = 'AgX'
S.render.resolution_x, S.render.resolution_y = 1500, (560 if mode == 'face' else 800); S.render.filepath = out
bpy.ops.render.render(write_still=True)
