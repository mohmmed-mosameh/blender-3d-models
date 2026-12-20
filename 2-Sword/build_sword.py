"""
سكربت بناء سيف ثلاثي الأبعاد (النشاط الثاني) - Blender Python (bpy)
سيف مدبب واقف داخل صينية ذهبية، بغرفة خشبية، مع لوح زجاجي خلفه.
يعمل بوضع الخلفية (Background) عبر سطر الأوامر، ويحفظ .blend ويصدّر PNG تلقائيًا.
"""

import bpy
import bmesh
import math
import os

OUT_DIR = r"C:\Users\moh\Desktop\ثلاثي الابعاد\تصميم ثلاثي الابعاد2"
BLEND_PATH = os.path.join(OUT_DIR, "Sword_Final.blend")
PNG_PATH = os.path.join(OUT_DIR, "Sword_Final.png")

# ============================================================
# تنظيف المشهد
# ============================================================
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

clear_scene()

# ============================================================
# المواد
# ============================================================
def new_material(name, base_color, roughness=0.5, metallic=0.0, transmission=0.0, ior=1.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    return mat

def apply_mat(obj, mat):
    obj.data.materials.append(mat)

def make_noise_material(name, color_a, color_b, roughness=0.5, scale=8.0, bump_strength=0.1, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    for n in list(nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nodes.remove(n)
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    ramp = nodes.new("ShaderNodeValToRGB")
    bump = nodes.new("ShaderNodeBump")

    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 4.0
    ramp.color_ramp.elements[0].position = 0.4
    ramp.color_ramp.elements[0].color = color_a
    ramp.color_ramp.elements[1].position = 0.6
    ramp.color_ramp.elements[1].color = color_b
    bump.inputs['Strength'].default_value = bump_strength

    links.new(tex_coord.outputs['Generated'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    return mat

def make_plank_material():
    """جدار/أرضية من ألواح خشب رأسية"""
    mat = bpy.data.materials.new("Planks")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    for n in list(nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nodes.remove(n)
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nodes.new("ShaderNodeTexCoord")
    brick = nodes.new("ShaderNodeTexBrick")
    noise = nodes.new("ShaderNodeTexNoise")
    bump = nodes.new("ShaderNodeBump")

    brick.inputs['Scale'].default_value = 6.0
    brick.inputs['Mortar Size'].default_value = 0.006
    brick.inputs['Color1'].default_value = (0.32, 0.19, 0.10, 1)
    brick.inputs['Color2'].default_value = (0.26, 0.15, 0.08, 1)
    brick.inputs['Mortar'].default_value = (0.10, 0.06, 0.03, 1)
    brick.offset = 0.0

    noise.inputs['Scale'].default_value = 40.0
    noise.inputs['Detail'].default_value = 3.0
    bump.inputs['Strength'].default_value = 0.08

    links.new(tex_coord.outputs['Generated'], brick.inputs['Vector'])
    links.new(tex_coord.outputs['Generated'], noise.inputs['Vector'])
    links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.55
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    return mat

blade_mat  = new_material("Blade",  (0.80, 0.81, 0.83, 1), roughness=0.35, metallic=0.15)
gold_mat   = new_material("Gold",   (0.85, 0.62, 0.15, 1), roughness=0.30, metallic=0.85)
gem_mat    = new_material("Gem",    (0.65, 0.03, 0.03, 1), roughness=0.1, metallic=0.0)
grip_mat   = make_noise_material("Grip", (0.85, 0.85, 0.84, 1), (0.72, 0.72, 0.70, 1),
                                  roughness=0.45, scale=25.0, bump_strength=0.08)
tray_mat   = new_material("Tray",   (0.80, 0.55, 0.08, 1), roughness=0.35, metallic=0.7)
glass_mat  = new_material("Glass",  (0.9, 0.95, 1.0, 1), roughness=0.03, transmission=1.0)
plank_mat  = make_plank_material()

# ============================================================
# النصل (Blade) - مقطع عرضي ماسي منخفض التفاصيل (Low-poly) ينتهي برأس مدبب
# ============================================================
def build_blade():
    stations = [
        (0.00, 0.030, 0.017),
        (0.28, 0.027, 0.015),
        (0.34, 0.021, 0.011),
        (0.42, 0.012, 0.006),
    ]
    tip_z = 0.52

    mesh = bpy.data.meshes.new("Blade")
    bm = bmesh.new()

    rings = []
    for (zz, hw, ht) in stations:
        left = bm.verts.new((-hw, 0.0, zz))
        front = bm.verts.new((0.0, ht, zz))
        right = bm.verts.new((hw, 0.0, zz))
        back = bm.verts.new((0.0, -ht, zz))
        rings.append((left, front, right, back))

    tip = bm.verts.new((0.0, 0.0, tip_z))

    l0, f0, r0, b0 = rings[0]
    bm.faces.new((l0, f0, r0, b0))

    for i in range(len(rings) - 1):
        l1, f1, r1, b1 = rings[i]
        l2, f2, r2, b2 = rings[i + 1]
        bm.faces.new((l1, f1, f2, l2))
        bm.faces.new((f1, r1, r2, f2))
        bm.faces.new((r1, b1, b2, r2))
        bm.faces.new((b1, l1, l2, b2))

    l, f, r, b = rings[-1]
    bm.faces.new((l, f, tip))
    bm.faces.new((f, r, tip))
    bm.faces.new((r, b, tip))
    bm.faces.new((b, l, tip))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Blade", mesh)
    bpy.context.collection.objects.link(obj)
    apply_mat(obj, blade_mat)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_add(type='BEVEL')
    obj.modifiers[-1].width = 0.0012
    obj.modifiers[-1].segments = 2
    return obj

# ============================================================
# المقبض الذهبي (Guard) على شكل جناحين مائلين + جوهرة حمراء بالمنتصف
# ============================================================
def build_guard():
    parts = []

    # قطعة واحدة متصلة وناعمة (Loft) بمقطع بيضاوي متدرج السماكة بدل مكعبات منفصلة
    stations = [
        (-0.062, 0.004, 0.003, -0.004),
        (-0.045, 0.009, 0.006, -0.010),
        (-0.020, 0.013, 0.009, -0.006),
        ( 0.000, 0.016, 0.012,  0.000),
        ( 0.020, 0.013, 0.009, -0.006),
        ( 0.045, 0.009, 0.006, -0.010),
        ( 0.062, 0.004, 0.003, -0.004),
    ]

    mesh = bpy.data.meshes.new("Guard")
    bm = bmesh.new()
    rings = []
    for (x, ty, tz, cz) in stations:
        front = bm.verts.new((x, ty, cz))
        top = bm.verts.new((x, 0.0, cz + tz))
        back = bm.verts.new((x, -ty, cz))
        bottom = bm.verts.new((x, 0.0, cz - tz))
        rings.append((front, top, back, bottom))

    x0, ty0, tz0, cz0 = stations[0]
    tip_left = bm.verts.new((x0 - 0.010, 0.0, cz0))
    xN, tyN, tzN, czN = stations[-1]
    tip_right = bm.verts.new((xN + 0.010, 0.0, czN))

    f, t, k, d = rings[0]
    bm.faces.new((t, f, tip_left))
    bm.faces.new((f, d, tip_left))
    bm.faces.new((d, k, tip_left))
    bm.faces.new((k, t, tip_left))

    for i in range(len(rings) - 1):
        f1, t1, k1, d1 = rings[i]
        f2, t2, k2, d2 = rings[i + 1]
        bm.faces.new((f1, t1, t2, f2))
        bm.faces.new((t1, k1, k2, t2))
        bm.faces.new((k1, d1, d2, k2))
        bm.faces.new((d1, f1, f2, d2))

    f, t, k, d = rings[-1]
    bm.faces.new((f, t, tip_right))
    bm.faces.new((d, f, tip_right))
    bm.faces.new((k, d, tip_right))
    bm.faces.new((t, k, tip_right))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    guard = bpy.data.objects.new("Guard", mesh)
    bpy.context.collection.objects.link(guard)
    apply_mat(guard, gold_mat)
    bpy.context.view_layer.objects.active = guard
    guard.select_set(True)
    bpy.ops.object.shade_smooth()
    parts.append(guard)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.014, location=(0, -0.017, 0.004))
    gem = bpy.context.object
    gem.name = "Guard_Gem"
    apply_mat(gem, gem_mat)
    parts.append(gem)

    return parts

# ============================================================
# المقبض (Grip) + قاعدة القبضة الذهبية (Pommel)
# ============================================================
GRIP_LEN = 0.20
POMMEL_H = 0.05

def build_grip():
    z_top = -0.01
    z_bottom = z_top - GRIP_LEN
    bpy.ops.mesh.primitive_cylinder_add(radius=0.013, depth=GRIP_LEN, location=(0, 0, (z_top + z_bottom) / 2))
    grip = bpy.context.object
    grip.name = "Grip"
    bpy.ops.object.modifier_add(type='BEVEL')
    grip.modifiers[-1].width = 0.002
    apply_mat(grip, grip_mat)
    return grip, z_bottom

def build_pommel(z_top):
    z_bottom = z_top - POMMEL_H
    bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.013, depth=POMMEL_H,
                                     location=(0, 0, (z_top + z_bottom) / 2))
    pommel = bpy.context.object
    pommel.name = "Pommel"
    bpy.ops.object.modifier_add(type='BEVEL')
    pommel.modifiers[-1].width = 0.002
    apply_mat(pommel, gold_mat)
    return pommel, z_bottom

# ============================================================
# صينية ذهبية مجوّفة (Boolean) يقف فيها السيف
# ============================================================
def build_tray():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.025))
    outer = bpy.context.object
    outer.name = "Tray_Outer"
    outer.scale = (0.26, 0.26, 0.05)
    bpy.ops.object.transform_apply(scale=True)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.045))
    cutter = bpy.context.object
    cutter.scale = (0.22, 0.22, 0.06)
    bpy.ops.object.transform_apply(scale=True)

    mod = outer.modifiers.new(name="Boolean", type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.context.view_layer.objects.active = outer
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    bpy.ops.object.modifier_add(type='BEVEL')
    outer.modifiers[-1].width = 0.003
    outer.data.materials.clear()
    outer.data.materials.append(tray_mat)
    for poly in outer.data.polygons:
        poly.material_index = 0
    outer.name = "Tray"
    return outer

# ============================================================
# تجميع السيف كاملاً ورفعه ليقف داخل الصينية
# ============================================================
build_tray()
TRAY_FLOOR_Z = 0.015

blade = build_blade()
guard_parts = build_guard()
grip, grip_bottom_z = build_grip()
pommel, pommel_bottom_z = build_pommel(grip_bottom_z)

SWORD_LIFT = TRAY_FLOOR_Z - pommel_bottom_z
for obj in [blade, grip, pommel] + guard_parts:
    obj.location.z += SWORD_LIFT

# ============================================================
# الغرفة الخشبية (أرضية + جدارين)
# ============================================================
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Floor"
apply_mat(floor, plank_mat)

bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0.9, 0.9))
back_wall = bpy.context.object
back_wall.name = "Back_Wall"
back_wall.rotation_euler = (math.radians(90), 0, 0)
apply_mat(back_wall, plank_mat)

bpy.ops.mesh.primitive_plane_add(size=3, location=(-0.9, 0, 0.9))
side_wall = bpy.context.object
side_wall.name = "Side_Wall"
side_wall.rotation_euler = (math.radians(90), 0, math.radians(90))
apply_mat(side_wall, plank_mat)

# ============================================================
# لوح زجاجي خلف السيف (فاترينة عرض)
# ============================================================
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.05, 0.25, 0.35))
glass = bpy.context.object
glass.name = "Display_Glass"
glass.scale = (0.5, 0.01, 0.42)
bpy.ops.object.transform_apply(scale=True)
glass.rotation_euler = (0, 0, math.radians(-6))
apply_mat(glass, glass_mat)

# ============================================================
# الإضاءة
# ============================================================
bpy.ops.object.light_add(type='AREA', location=(0.6, -0.7, 1.1))
key = bpy.context.object
key.name = "Key_Light"
key.data.energy = 9
key.data.size = 0.8
key.rotation_euler = (math.radians(55), 0, math.radians(35))

bpy.ops.object.light_add(type='AREA', location=(-0.7, -0.3, 0.9))
fill = bpy.context.object
fill.name = "Fill_Light"
fill.data.energy = 3.5
fill.data.size = 1.0
fill.rotation_euler = (math.radians(60), 0, math.radians(-50))

bpy.ops.object.light_add(type='AREA', location=(0.3, 0.5, 1.3))
rim = bpy.context.object
rim.name = "Rim_Light"
rim.data.energy = 7
rim.data.size = 0.6
rim.rotation_euler = (math.radians(120), 0, math.radians(20))

world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.30, 0.24, 0.18, 1)
bg.inputs[1].default_value = 0.5

# ============================================================
# الكاميرا
# ============================================================
bpy.ops.object.camera_add(location=(0.15, -1.35, 0.55), rotation=(math.radians(78), 0, math.radians(8)))
cam = bpy.context.object
cam.name = "MainCamera"
cam.data.lens = 32

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0.35), radius=0.03)
focus_target = bpy.context.object
cam.data.dof.use_dof = True
cam.data.dof.focus_object = focus_target
cam.data.dof.aperture_fstop = 3.5

bpy.context.scene.camera = cam

# ============================================================
# إعدادات الرندر + الحفظ + التصدير
# ============================================================
scene = bpy.context.scene
scene.view_settings.view_transform = 'Standard'
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 150
scene.cycles.use_denoising = True
scene.render.resolution_x = 1080
scene.render.resolution_y = 1350
scene.render.filepath = PNG_PATH
scene.render.image_settings.file_format = 'PNG'

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

print("=== تم بناء السيف والمشهد + حفظ الملف + تصدير الصورة بنجاح ===")
print("BLEND:", BLEND_PATH)
print("PNG:", PNG_PATH)
